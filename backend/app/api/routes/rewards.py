from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.db.database import get_db
from app.core.permissions import require_farmer
from app.models.models import User, RewardsLedger
from app.schemas.schemas import RewardsSummaryResponse, RewardLedgerResponse
from app.services.rewards_service import RewardsService

router = APIRouter(prefix="/rewards", tags=["Loyalty & Rewards"])

@router.get("/summary", response_model=RewardsSummaryResponse)
def get_rewards_summary(
    current_user: User = Depends(require_farmer),
    db: Session = Depends(get_db)
):
    ledger = db.query(RewardsLedger).filter(
        RewardsLedger.farmer_id == current_user.id
    ).order_by(RewardsLedger.created_at.desc()).all()

    total_earned = sum(l.points for l in ledger if l.points > 0)
    redeemed = abs(sum(l.points for l in ledger if l.points < 0))
    available = RewardsService.get_farmer_balance(db, current_user.id)

    history_data = [
        {
            "id": l.id,
            "points": l.points,
            "activity_type": l.activity_type,
            "reference_id": l.reference_id,
            "description": l.description,
            "created_at": l.created_at.isoformat()
        }
        for l in ledger
    ]

    return RewardsSummaryResponse(
        farmer_id=current_user.id,
        total_points=total_earned,
        available_points=available,
        redeemed_points=redeemed,
        history=history_data
    )

@router.get("/history")
def get_rewards_history(
    current_user: User = Depends(require_farmer),
    db: Session = Depends(get_db)
):
    ledger = db.query(RewardsLedger).filter(
        RewardsLedger.farmer_id == current_user.id
    ).order_by(RewardsLedger.created_at.desc()).all()

    return [
        {
            "id": l.id,
            "points": l.points,
            "activity_type": l.activity_type,
            "reference_id": l.reference_id,
            "description": l.description,
            "created_at": l.created_at
        }
        for l in ledger
    ]
