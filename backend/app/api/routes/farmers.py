from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.db.database import get_db
from app.core.permissions import require_farmer
from app.models.models import User, CropListing, Bid, Transaction, Notification
from app.services.rewards_service import RewardsService

router = APIRouter(prefix="/farmers", tags=["Farmers"])

@router.get("/dashboard")
def get_farmer_dashboard(
    current_user: User = Depends(require_farmer),
    db: Session = Depends(get_db)
):
    # Active listings count
    active_listings_count = db.query(CropListing).filter(
        CropListing.farmer_id == current_user.id,
        CropListing.status == "OPEN"
    ).count()

    # Total listings count
    total_listings_count = db.query(CropListing).filter(
        CropListing.farmer_id == current_user.id
    ).count()

    # Total bids received across all farmer listings
    total_bids_received = db.query(Bid).join(CropListing).filter(
        CropListing.farmer_id == current_user.id
    ).count()

    # Completed transactions count
    completed_transactions = db.query(Transaction).filter(
        Transaction.farmer_id == current_user.id
    ).count()

    # Reward points
    total_rewards = RewardsService.get_farmer_balance(db, current_user.id)

    # Recent listings
    listings = db.query(CropListing).filter(
        CropListing.farmer_id == current_user.id
    ).order_by(CropListing.created_at.desc()).limit(10).all()

    recent_listings_data = []
    for l in listings:
        highest_bid = db.query(func.max(Bid.bid_amount)).filter(
            Bid.listing_id == l.id,
            Bid.status.in_(["ACTIVE", "ACCEPTED"])
        ).scalar() or 0.0

        bids_count = db.query(Bid).filter(Bid.listing_id == l.id).count()

        recent_listings_data.append({
            "id": l.id,
            "crop_name": l.crop_name,
            "category": l.category,
            "quantity": l.quantity,
            "unit": l.unit,
            "quality": l.quality,
            "expected_price": l.expected_price,
            "minimum_price": l.minimum_price,
            "highest_bid": float(highest_bid),
            "bids_count": bids_count,
            "status": l.status,
            "image_url": l.image_url,
            "location": l.location,
            "harvest_date": l.harvest_date,
            "created_at": l.created_at
        })

    # Recent notifications
    notifications = db.query(Notification).filter(
        Notification.user_id == current_user.id
    ).order_by(Notification.created_at.desc()).limit(5).all()

    return {
        "farmer": {
            "id": current_user.id,
            "name": current_user.name,
            "mobile": current_user.mobile,
            "location": current_user.location,
            "preferred_language": current_user.preferred_language,
            "farm_size_acres": current_user.farmer_profile.farm_size_acres if current_user.farmer_profile else None,
            "land_unit": current_user.farmer_profile.land_unit if current_user.farmer_profile else "acres",
            "primary_crops": current_user.farmer_profile.primary_crops if current_user.farmer_profile else "",
            "farm_name": current_user.farmer_profile.farm_name if current_user.farmer_profile else ""
        },
        "stats": {
            "active_listings": active_listings_count,
            "total_listings": total_listings_count,
            "total_bids_received": total_bids_received,
            "completed_transactions": completed_transactions,
            "reward_points": total_rewards
        },
        "recent_listings": recent_listings_data,
        "recent_notifications": [
            {
                "id": n.id,
                "title": n.title,
                "message": n.message,
                "type": n.notification_type,
                "is_read": n.is_read,
                "link": n.link,
                "created_at": n.created_at
            }
            for n in notifications
        ]
    }
