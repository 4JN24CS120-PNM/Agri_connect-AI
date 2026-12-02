from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models.models import RewardsLedger, Notification

class RewardsService:
    @staticmethod
    def get_farmer_balance(db: Session, farmer_id: int) -> int:
        total = db.query(func.coalesce(func.sum(RewardsLedger.points), 0)).filter(
            RewardsLedger.farmer_id == farmer_id
        ).scalar()
        return int(total)

    @staticmethod
    def award_points_once(
        db: Session,
        farmer_id: int,
        points: int,
        activity_type: str,
        reference_id: str,
        description: str
    ) -> bool:
        # Check if already awarded for this reference_id and activity_type
        existing = db.query(RewardsLedger).filter(
            RewardsLedger.farmer_id == farmer_id,
            RewardsLedger.activity_type == activity_type,
            RewardsLedger.reference_id == reference_id
        ).first()

        if existing:
            return False  # Already awarded

        ledger_entry = RewardsLedger(
            farmer_id=farmer_id,
            points=points,
            activity_type=activity_type,
            reference_id=reference_id,
            description=description
        )
        db.add(ledger_entry)
        db.flush()

        # Create notification
        note = Notification(
            user_id=farmer_id,
            title="Reward Points Credited! 🏆",
            message=f"You earned +{points} AgriConnect Loyalty Points for {description}.",
            notification_type="REWARD_EARNED",
            link="/farmer/rewards"
        )
        db.add(note)
        return True

    @staticmethod
    def redeem_points(
        db: Session,
        farmer_id: int,
        points_to_redeem: int,
        reference_id: str,
        description: str
    ) -> bool:
        current_balance = RewardsService.get_farmer_balance(db, farmer_id)
        if current_balance < points_to_redeem:
            return False

        ledger_entry = RewardsLedger(
            farmer_id=farmer_id,
            points=-abs(points_to_redeem),
            activity_type="REDEEMED",
            reference_id=reference_id,
            description=description
        )
        db.add(ledger_entry)
        return True
