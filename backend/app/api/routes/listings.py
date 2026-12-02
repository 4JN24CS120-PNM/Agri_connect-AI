import os
import shutil
import uuid
from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import desc, func
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.permissions import get_current_user, require_farmer
from app.db.database import get_db
from app.models.models import Bid, CropListing, Notification, User
from app.schemas.schemas import CropListingCreate, CropListingResponse, CropListingUpdate
from app.services.bidding_service import serialize_bid
from app.services.rewards_service import RewardsService

router = APIRouter(prefix="/listings", tags=["Crop Listings"])


def _serialize_listing(db: Session, l: CropListing) -> CropListingResponse:
    active_bids = [b for b in l.bids if b.status == "ACTIVE"]
    if active_bids:
        top = max(active_bids, key=lambda b: b.bid_amount)
        highest_bid = float(top.bid_amount)
        highest_bid_id = top.id
    else:
        highest_val = (
            db.query(func.max(Bid.bid_amount))
            .filter(Bid.listing_id == l.id, Bid.status.in_(["ACTIVE", "ACCEPTED"]))
            .scalar()
        )
        highest_bid = float(highest_val) if highest_val is not None else 0.0
        highest_bid_id = None

    return CropListingResponse(
        id=l.id,
        farmer_id=l.farmer_id,
        farmer_name=l.farmer.name if l.farmer else "Farmer",
        farmer_mobile=l.farmer.mobile if l.farmer else "",
        crop_name=l.crop_name,
        category=l.category,
        quantity=l.quantity,
        remaining_quantity=l.remaining_quantity if l.remaining_quantity is not None else l.quantity,
        allow_partial_sales=bool(l.allow_partial_sales),
        unit=l.unit,
        quality=l.quality,
        expected_price=l.expected_price,
        minimum_price=l.minimum_price,
        harvest_date=l.harvest_date,
        bidding_end_at=l.bidding_end_at,
        description=l.description,
        location=l.location,
        status=l.status,
        image_url=l.image_url,
        current_highest_bid=highest_bid,
        highest_bid_id=highest_bid_id,
        total_bids_count=len(l.bids),
        created_at=l.created_at,
        updated_at=l.updated_at,
    )


@router.get("", response_model=List[CropListingResponse])
def get_listings(
    crop_name: Optional[str] = None,
    category: Optional[str] = None,
    location: Optional[str] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    status_filter: Optional[str] = "OPEN",
    farmer_id: Optional[int] = None,
    limit: int = 50,
    offset: int = 0,
    db: Session = Depends(get_db),
):
    query = db.query(CropListing)
    if status_filter and status_filter.upper() != "ALL":
        sf = status_filter.upper()
        if sf == "OPEN":
            query = query.filter(CropListing.status.in_(["OPEN", "PARTIALLY_SOLD"]))
        else:
            query = query.filter(CropListing.status == sf)
    if farmer_id:
        query = query.filter(CropListing.farmer_id == farmer_id)
    if crop_name:
        query = query.filter(CropListing.crop_name.ilike(f"%{crop_name}%"))
    if category and category.lower() != "all":
        query = query.filter(CropListing.category.ilike(f"%{category}%"))
    if location:
        query = query.filter(CropListing.location.ilike(f"%{location}%"))
    if min_price is not None:
        query = query.filter(CropListing.expected_price >= min_price)
    if max_price is not None:
        query = query.filter(CropListing.expected_price <= max_price)

    listings = query.order_by(desc(CropListing.created_at)).offset(offset).limit(limit).all()
    return [_serialize_listing(db, l) for l in listings]


@router.post("", response_model=CropListingResponse)
def create_listing(
    listing_data: CropListingCreate,
    current_user: User = Depends(require_farmer),
    db: Session = Depends(get_db),
):
    listing = CropListing(
        farmer_id=current_user.id,
        crop_name=listing_data.crop_name,
        category=listing_data.category,
        quantity=listing_data.quantity,
        remaining_quantity=listing_data.quantity,
        allow_partial_sales=bool(listing_data.allow_partial_sales),
        unit=listing_data.unit,
        quality=listing_data.quality,
        expected_price=listing_data.expected_price,
        minimum_price=listing_data.minimum_price,
        harvest_date=listing_data.harvest_date or "2026-11-30",
        bidding_end_at=listing_data.bidding_end_at,
        description=listing_data.description,
        location=listing_data.location or current_user.location,
        status="OPEN",
        image_url=listing_data.image_url or "/images/crops/tomato.jpg",
    )
    db.add(listing)
    db.flush()

    RewardsService.award_points_once(
        db=db,
        farmer_id=current_user.id,
        points=20,
        activity_type="LISTING_PUBLISHED",
        reference_id=str(listing.id),
        description=f"Published new crop listing: {listing.crop_name} ({listing.quantity} {listing.unit})",
    )

    note = Notification(
        user_id=current_user.id,
        title="Crop Listing Live! 🚀",
        message=f"Your {listing.crop_name} produce ({listing.quantity} {listing.unit}) is now live for competitive buyer bidding.",
        notification_type="SYSTEM",
        link=f"/farmer/bidding/{listing.id}",
    )
    db.add(note)

    db.commit()
    db.refresh(listing)
    return _serialize_listing(db, listing)


@router.get("/{id}/auction")
def get_farmer_auction_detail(
    id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    role = (current_user.role or "").upper()
    if role not in ("FARMER", "ADMIN"):
        raise HTTPException(
            status_code=403,
            detail="Access denied: only the listing farmer can view this auction",
        )

    listing = db.query(CropListing).filter(CropListing.id == id).first()
    if not listing:
        raise HTTPException(status_code=404, detail="Auction not found")

    if listing.farmer_id != current_user.id and role != "ADMIN":
        raise HTTPException(
            status_code=403,
            detail="Access denied: you do not own this auction",
        )

    bids = (
        db.query(Bid)
        .filter(Bid.listing_id == listing.id)
        .order_by(Bid.bid_amount.desc(), Bid.created_at.desc())
        .all()
    )
    highest_val = max(
        (float(b.bid_amount) for b in bids if b.status == "ACTIVE"),
        default=0.0,
    )
    serialized_bids = [serialize_bid(b, highest_val) for b in bids]
    return {
        "listing": _serialize_listing(db, listing),
        "bids": serialized_bids,
        "total_bids": len(serialized_bids),
    }


@router.get("/{id}", response_model=CropListingResponse)
def get_listing_detail(id: int, db: Session = Depends(get_db)):
    listing = db.query(CropListing).filter(CropListing.id == id).first()
    if not listing:
        raise HTTPException(status_code=404, detail="Crop listing not found")
    return _serialize_listing(db, listing)


@router.put("/{id}", response_model=CropListingResponse)
def update_listing(
    id: int,
    update_data: CropListingUpdate,
    current_user: User = Depends(require_farmer),
    db: Session = Depends(get_db),
):
    listing = db.query(CropListing).filter(CropListing.id == id).first()
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")

    if listing.farmer_id != current_user.id and current_user.role != "ADMIN":
        raise HTTPException(status_code=403, detail="You can only edit your own listings")

    data = update_data.model_dump(exclude_unset=True)
    for field, val in data.items():
        setattr(listing, field, val)
    if "quantity" in data and listing.remaining_quantity is not None:
        listing.remaining_quantity = min(float(data["quantity"]), float(listing.remaining_quantity))

    listing.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(listing)
    return _serialize_listing(db, listing)


@router.delete("/{id}")
def delete_listing(
    id: int,
    current_user: User = Depends(require_farmer),
    db: Session = Depends(get_db),
):
    listing = db.query(CropListing).filter(CropListing.id == id).first()
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")

    if listing.farmer_id != current_user.id and current_user.role != "ADMIN":
        raise HTTPException(status_code=403, detail="You can only delete your own listings")

    if listing.status == "CLOSED":
        raise HTTPException(status_code=400, detail="Cannot delete a closed listing with confirmed transactions")

    listing.status = "CANCELLED"
    db.commit()
    return {"success": True, "message": "Crop listing marked as cancelled"}


@router.post("/upload-image")
async def upload_crop_image(
    file: UploadFile = File(...),
    current_user: User = Depends(require_farmer),
):
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Only image files are allowed")

    upload_folder = settings.UPLOAD_DIR
    os.makedirs(upload_folder, exist_ok=True)

    ext = os.path.splitext(file.filename)[1] or ".jpg"
    unique_filename = f"crop_{uuid.uuid4().hex[:10]}{ext}"
    file_path = os.path.join(upload_folder, unique_filename)

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    return {"image_url": f"/uploads/{unique_filename}", "filename": unique_filename}
