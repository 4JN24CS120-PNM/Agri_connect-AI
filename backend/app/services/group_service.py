from datetime import datetime, timezone
from typing import List
from fastapi import HTTPException
from sqlalchemy.orm import Session
from app.models.models import FarmerGroup, GroupMember, GroupContribution, User, Notification

class GroupSellingService:
    @staticmethod
    def create_group(db: Session, leader_id: int, data: dict) -> FarmerGroup:
        group = FarmerGroup(
            name=data["name"],
            leader_id=leader_id,
            registration_number=data.get("registration_number", "FPO-KA-2026"),
            district=data.get("district", "Kolar"),
            state=data.get("state", "Karnataka"),
            bank_account_or_upi=data.get("bank_account_or_upi", "fpo@upi"),
            total_members=1,
            description=data.get("description", "Farmer Producer Group for collective direct selling.")
        )
        db.add(group)
        db.flush()

        # Add leader as first member
        leader_member = GroupMember(
            group_id=group.id,
            farmer_id=leader_id,
            role="LEADER"
        )
        db.add(leader_member)
        db.commit()
        db.refresh(group)
        return group

    @staticmethod
    def join_group(db: Session, group_id: int, farmer_id: int) -> GroupMember:
        group = db.query(FarmerGroup).filter(FarmerGroup.id == group_id).first()
        if not group:
            raise HTTPException(status_code=404, detail="Farmer group not found")

        existing = db.query(GroupMember).filter(GroupMember.group_id == group_id, GroupMember.farmer_id == farmer_id).first()
        if existing:
            return existing

        member = GroupMember(
            group_id=group_id,
            farmer_id=farmer_id,
            role="MEMBER"
        )
        db.add(member)
        group.total_members += 1
        db.commit()
        db.refresh(member)
        return member

    @staticmethod
    def add_contribution(db: Session, group_id: int, farmer_id: int, data: dict) -> GroupContribution:
        group = db.query(FarmerGroup).filter(FarmerGroup.id == group_id).first()
        if not group:
            raise HTTPException(status_code=404, detail="Farmer group not found")

        contrib = GroupContribution(
            group_id=group_id,
            farmer_id=farmer_id,
            crop_name=data["crop_name"],
            quantity=float(data["quantity"]),
            unit=data.get("unit", "quintal"),
            agreed_base_price=float(data["agreed_base_price"]),
            payout_status="PENDING",
            settled_amount=0.0
        )
        db.add(contrib)
        db.commit()
        db.refresh(contrib)
        return contrib

    @staticmethod
    def settle_group_revenue(db: Session, group_id: int, total_realized_revenue: float) -> List[GroupContribution]:
        """
        Fair transparent collective settlement:
        Calculates each farmer's proportional share based on their contributed quantity.
        """
        group = db.query(FarmerGroup).filter(FarmerGroup.id == group_id).first()
        if not group:
            raise HTTPException(status_code=404, detail="Farmer group not found")

        contributions = db.query(GroupContribution).filter(
            GroupContribution.group_id == group_id,
            GroupContribution.payout_status == "PENDING"
        ).all()

        if not contributions:
            raise HTTPException(status_code=400, detail="No pending contributions to settle")

        total_quantity = sum(c.quantity for c in contributions)
        if total_quantity <= 0:
            raise HTTPException(status_code=400, detail="Total contributed quantity is zero")

        now = datetime.now(timezone.utc)
        for contrib in contributions:
            share_ratio = contrib.quantity / total_quantity
            payout = round(total_realized_revenue * share_ratio, 2)
            contrib.settled_amount = payout
            contrib.payout_status = "SETTLED"
            contrib.settlement_date = now

            # Send notification to farmer
            notif = Notification(
                user_id=contrib.farmer_id,
                title="Collective Pool Settlement Received! 💰",
                message=f"Group '{group.name}' settled {contrib.crop_name}. Your share of ₹{payout} for {contrib.quantity} {contrib.unit} has been credited.",
                notification_type="TRANSACTION",
                link="/farmer/groups"
            )
            db.add(notif)

        db.commit()
        return contributions
