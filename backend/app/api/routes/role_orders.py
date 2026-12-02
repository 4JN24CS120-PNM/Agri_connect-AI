from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.permissions import require_buyer, require_farmer
from app.db.database import get_db
from app.models.models import Bid, CropListing, User
from app.schemas.schemas import BidResponse, TransactionResponse
from app.services.bidding_service import BiddingService, serialize_bid, serialize_transaction
from app.services.order_service import OrderLifecycleService

router = APIRouter(tags=["Role-Specific Bids & Orders"])


@router.get("/farmer/bids", response_model=List[BidResponse])
@router.get("/farmers/bids", response_model=List[BidResponse])
def get_farmer_bids(
    current_user: User = Depends(require_farmer),
    db: Session = Depends(get_db),
):
    listings = db.query(CropListing).filter(CropListing.farmer_id == current_user.id).all()
    if not listings:
        return []
    listing_ids = [l.id for l in listings]
    bids = (
        db.query(Bid)
        .filter(Bid.listing_id.in_(listing_ids))
        .order_by(Bid.created_at.desc())
        .all()
    )
    highest_by_listing = {l_id: BiddingService.get_highest_bid(db, l_id) for l_id in listing_ids}
    return [BidResponse(**serialize_bid(b, highest_by_listing.get(b.listing_id))) for b in bids]


@router.get("/farmer/orders", response_model=List[TransactionResponse])
@router.get("/farmers/orders", response_model=List[TransactionResponse])
def get_farmer_orders(
    current_user: User = Depends(require_farmer),
    db: Session = Depends(get_db),
):
    txs = OrderLifecycleService.list_orders_for_farmer(db, current_user.id)
    return [TransactionResponse(**serialize_transaction(t)) for t in txs]


@router.get("/buyer/orders", response_model=List[TransactionResponse])
@router.get("/buyers/orders", response_model=List[TransactionResponse])
def get_buyer_orders(
    current_user: User = Depends(require_buyer),
    db: Session = Depends(get_db),
):
    txs = OrderLifecycleService.list_orders_for_buyer(db, current_user.id)
    return [TransactionResponse(**serialize_transaction(t)) for t in txs]
