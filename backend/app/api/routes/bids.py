from typing import Any, Dict, List
from fastapi import APIRouter, Body, Depends, HTTPException
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.core.permissions import get_current_user, require_buyer, require_farmer
from app.db.database import get_db
from app.models.models import Bid, CropListing, User
from app.schemas.schemas import (
    BidAcceptRequest,
    BidCreate,
    BidRejectRequest,
    BidResponse,
    TransactionResponse,
)
from app.services.bidding_service import (
    BiddingService,
    serialize_bid,
    serialize_transaction,
)
from app.sockets.sio import broadcast_bid_accepted, broadcast_new_bid

router = APIRouter(prefix="/bids", tags=["Bids & Real-Time Auction"])


@router.post("", response_model=BidResponse)
async def submit_bid(
    bid_data: BidCreate,
    current_user: User = Depends(require_buyer),
    db: Session = Depends(get_db),
):
    bid = BiddingService.place_bid(db, current_user, bid_data)
    highest_val = BiddingService.get_highest_bid(db, bid.listing_id)
    bid_payload = serialize_bid(bid, highest_val)

    socket_payload = {
        **bid_payload,
        "created_at": bid.created_at.isoformat() if bid.created_at else None,
        "updated_at": bid.updated_at.isoformat() if bid.updated_at else None,
    }
    await broadcast_new_bid(bid.listing_id, socket_payload)

    return BidResponse(**bid_payload)


@router.post("/{id}/accept", response_model=TransactionResponse)
async def accept_bid(
    id: int,
    req: BidAcceptRequest = Body(default_factory=BidAcceptRequest),
    current_user: User = Depends(require_farmer),
    db: Session = Depends(get_db),
):
    transaction = BiddingService.accept_bid(
        db=db,
        farmer=current_user,
        bid_id=id,
        notes=req.notes,
        partial_quantity=req.partial_quantity,
        pickup_location=req.pickup_location,
        confirmation_hours=req.confirmation_hours,
    )

    tx_payload = serialize_transaction(transaction)
    socket_payload = {
        **tx_payload,
        "confirmation_deadline": (
            transaction.confirmation_deadline.isoformat() if transaction.confirmation_deadline else None
        ),
        "created_at": transaction.created_at.isoformat() if transaction.created_at else None,
        "updated_at": transaction.updated_at.isoformat() if transaction.updated_at else None,
    }
    await broadcast_bid_accepted(transaction.listing_id, socket_payload)

    return TransactionResponse(**tx_payload)


@router.post("/{id}/reject", response_model=BidResponse)
def reject_bid(
    id: int,
    req: BidRejectRequest = Body(default_factory=BidRejectRequest),
    current_user: User = Depends(require_farmer),
    db: Session = Depends(get_db),
):
    bid = BiddingService.reject_bid(
        db=db,
        farmer=current_user,
        bid_id=id,
        reason=req.reason or "Farmer selected another offer",
    )
    highest_val = BiddingService.get_highest_bid(db, bid.listing_id)
    return BidResponse(**serialize_bid(bid, highest_val))


@router.get("/received", response_model=List[BidResponse])
def get_farmer_received_bids(
    current_user: User = Depends(require_farmer),
    db: Session = Depends(get_db),
):
    """Fetch every individual bid received across all listings owned by the signed-in farmer."""
    my_listings = db.query(CropListing).filter(CropListing.farmer_id == current_user.id).all()
    if not my_listings:
        return []
    listing_ids = [l.id for l in my_listings]
    bids = (
        db.query(Bid)
        .filter(Bid.listing_id.in_(listing_ids))
        .order_by(desc(Bid.created_at))
        .all()
    )
    highest_by_listing: Dict[int, float] = {}
    for l_id in listing_ids:
        highest_by_listing[l_id] = BiddingService.get_highest_bid(db, l_id)
    return [BidResponse(**serialize_bid(b, highest_by_listing.get(b.listing_id))) for b in bids]


@router.get("/listing/{listing_id}/compare")
def compare_listing_bids(
    listing_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    return BiddingService.compare_listing_bids(db, listing_id, current_user)


@router.get("/listing/{listing_id}", response_model=List[BidResponse])
def get_listing_bids(listing_id: int, db: Session = Depends(get_db)):
    bids = (
        db.query(Bid)
        .filter(Bid.listing_id == listing_id)
        .order_by(Bid.bid_amount.desc())
        .all()
    )
    highest_val = max((b.bid_amount for b in bids if b.status == "ACTIVE"), default=0.0)
    return [BidResponse(**serialize_bid(b, highest_val)) for b in bids]


@router.get("/my-bids", response_model=List[BidResponse])
def get_my_bids(
    current_user: User = Depends(require_buyer),
    db: Session = Depends(get_db),
):
    bids = (
        db.query(Bid)
        .filter(Bid.buyer_id == current_user.id)
        .order_by(Bid.created_at.desc())
        .all()
    )
    highest_cache: Dict[int, float] = {}
    res: List[BidResponse] = []
    for b in bids:
        if b.listing_id not in highest_cache:
            highest_cache[b.listing_id] = BiddingService.get_highest_bid(db, b.listing_id)
        res.append(BidResponse(**serialize_bid(b, highest_cache[b.listing_id])))
    return res
