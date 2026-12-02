from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.core.permissions import require_buyer
from app.models.models import User, Bid, Transaction, CropListing
from app.services.wallet_service import WalletService

router = APIRouter(prefix="/buyers", tags=["Buyers"])

@router.get("/dashboard")
def get_buyer_dashboard(
    current_user: User = Depends(require_buyer),
    db: Session = Depends(get_db)
):
    wallet = WalletService.get_or_create_wallet(db, current_user.id)

    total_bids = db.query(Bid).filter(Bid.buyer_id == current_user.id).count()
    active_bids = db.query(Bid).filter(Bid.buyer_id == current_user.id, Bid.status == "ACTIVE").count()
    accepted_bids = db.query(Bid).filter(Bid.buyer_id == current_user.id, Bid.status == "ACCEPTED").count()

    recent_bids = db.query(Bid).filter(
        Bid.buyer_id == current_user.id
    ).order_by(Bid.created_at.desc()).limit(10).all()

    bids_data = []
    for b in recent_bids:
        bids_data.append({
            "id": b.id,
            "listing_id": b.listing_id,
            "crop_name": b.listing.crop_name if b.listing else "Crop Produce",
            "listing_status": b.listing.status if b.listing else "UNKNOWN",
            "farmer_name": b.listing.farmer.name if (b.listing and b.listing.farmer) else "Farmer",
            "bid_amount": b.bid_amount,
            "requested_quantity": b.requested_quantity,
            "total_bid_amount": b.total_bid_amount,
            "status": b.status,
            "created_at": b.created_at
        })

    recent_transactions = db.query(Transaction).filter(
        Transaction.buyer_id == current_user.id
    ).order_by(Transaction.created_at.desc()).limit(5).all()

    tx_data = [
        {
            "id": t.id,
            "listing_id": t.listing_id,
            "crop_name": t.listing.crop_name if t.listing else "Crop Produce",
            "quantity": t.quantity,
            "agreed_price": t.agreed_price,
            "total_amount": t.total_amount,
            "payment_status": t.payment_status,
            "receipt_number": t.receipt_number,
            "created_at": t.created_at
        }
        for t in recent_transactions
    ]

    return {
        "buyer": {
            "id": current_user.id,
            "name": current_user.name,
            "business_name": current_user.buyer_profile.business_name if current_user.buyer_profile else current_user.name,
            "gst_number": current_user.buyer_profile.gst_number if current_user.buyer_profile else "",
            "business_type": current_user.buyer_profile.business_type if current_user.buyer_profile else "Wholesaler",
            "preferred_crops": current_user.buyer_profile.preferred_crops if current_user.buyer_profile else "",
            "required_quantities": current_user.buyer_profile.required_quantities if current_user.buyer_profile else "",
            "purchasing_capacity": current_user.buyer_profile.purchasing_capacity if current_user.buyer_profile else "",
            "delivery_locations": current_user.buyer_profile.delivery_locations if current_user.buyer_profile else "",
            "verification_status": current_user.buyer_profile.verification_status if current_user.buyer_profile else "PENDING",
            "location": current_user.location,
            "preferred_language": current_user.preferred_language
        },
        "stats": {
            "wallet_balance": wallet.balance,
            "total_bids": total_bids,
            "active_bids": active_bids,
            "accepted_bids": accepted_bids
        },
        "recent_bids": bids_data,
        "recent_transactions": tx_data
    }
