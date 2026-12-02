import random
from datetime import datetime, timezone, timedelta
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from app.models.models import Transaction, HandoverProtection, Notification, User, CropListing, Bid, WalletAccount, WalletTransaction
from app.services.rewards_service import RewardsService

class ProtectionService:
    @staticmethod
    def generate_otp() -> str:
        return f"{random.randint(100000, 999999)}"

    @staticmethod
    def get_or_create_handover(db: Session, transaction_id: int) -> HandoverProtection:
        handover = db.query(HandoverProtection).filter(HandoverProtection.transaction_id == transaction_id).first()
        if handover:
            return handover

        transaction = db.query(Transaction).filter(Transaction.id == transaction_id).first()
        if not transaction:
            raise HTTPException(status_code=404, detail="Transaction not found")

        now = datetime.now(timezone.utc)
        pickup_time = (now + timedelta(hours=4)).strftime("%Y-%m-%d %H:%M")
        deadline_time = (now + timedelta(hours=28)).strftime("%Y-%m-%d %H:%M")  # 24h grace period
        otp = ProtectionService.generate_otp()
        qr_token = f"HANDOVER-TX-{transaction.id}-{random.randint(1000, 9999)}"
        penalty = round(transaction.total_amount * 0.05, 2)  # 5% commitment penalty

        handover = HandoverProtection(
            transaction_id=transaction.id,
            pickup_time=pickup_time,
            grace_period_hours=24,
            deadline_time=deadline_time,
            otp_code=otp,
            qr_token=qr_token,
            status="PENDING_PICKUP",
            penalty_deposit_amount=penalty,
            notes="Buyer must present OTP upon physical produce inspection and collection."
        )
        db.add(handover)
        db.commit()
        db.refresh(handover)
        return handover

    @staticmethod
    def verify_handover_otp(db: Session, transaction_id: int, otp_code: str, verified_by_user_id: int) -> HandoverProtection:
        handover = db.query(HandoverProtection).filter(HandoverProtection.transaction_id == transaction_id).first()
        if not handover:
            raise HTTPException(status_code=404, detail="Handover record not found")

        if handover.status == "VERIFIED_COMPLETED":
            return handover

        if handover.otp_code != otp_code.strip():
            raise HTTPException(status_code=400, detail="Invalid OTP code. Please enter the 6-digit code shown on the buyer's screen.")

        handover.status = "VERIFIED_COMPLETED"
        handover.notes = f"Verified successfully at {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}."

        transaction = db.query(Transaction).filter(Transaction.id == transaction_id).first()
        if transaction:
            from app.services.order_service import _sync_transaction_completion

            transaction.delivery_status = "DELIVERED"
            transaction.delivery_confirmed_at = datetime.now(timezone.utc)
            if transaction.order_confirmation_status == "PENDING_BUYER_CONFIRMATION":
                transaction.order_confirmation_status = "CONFIRMED"
                transaction.buyer_confirmed_at = datetime.now(timezone.utc)
            _sync_transaction_completion(transaction)

            # Award completion rewards to farmer once delivered
            RewardsService.award_points_once(
                db=db,
                farmer_id=transaction.farmer_id,
                activity_type="TRANSACTION_COMPLETED",
                reference_id=str(transaction.id),
                points=100,
                description=f"Produce handover verified for {transaction.listing.crop_name if transaction.listing else 'Crop'} (Receipt: {transaction.receipt_number})"
            )

            # Notifications to farmer & buyer
            farmer_notif = Notification(
                user_id=transaction.farmer_id,
                title="Crop Handover Confirmed! 🎉",
                message=f"Buyer verified handover for {transaction.quantity} {transaction.unit or 'quintal'} produce. Order status: {transaction.transaction_status}.",
                notification_type="TRANSACTION",
                link="/farmer/transactions"
            )
            buyer_notif = Notification(
                user_id=transaction.buyer_id,
                title="Produce Handover Successful",
                message=f"Pickup verified for receipt {transaction.receipt_number}. Status: {transaction.transaction_status}.",
                notification_type="TRANSACTION",
                link="/buyer/transactions"
            )
            db.add_all([farmer_notif, buyer_notif])

        db.commit()
        db.refresh(handover)
        return handover

    @staticmethod
    def report_buyer_no_show(db: Session, transaction_id: int, reason: str, reported_by_user_id: int) -> HandoverProtection:
        handover = db.query(HandoverProtection).filter(HandoverProtection.transaction_id == transaction_id).first()
        if not handover:
            raise HTTPException(status_code=404, detail="Handover record not found")

        if handover.status == "VERIFIED_COMPLETED":
            raise HTTPException(status_code=400, detail="Cannot report no-show for an already completed handover.")

        transaction = db.query(Transaction).filter(Transaction.id == transaction_id).first()
        if not transaction:
            raise HTTPException(status_code=404, detail="Transaction not found")

        handover.status = "NO_SHOW_REPORTED"
        handover.no_show_reported_at = datetime.now(timezone.utc)
        handover.no_show_reason = reason
        handover.backup_buyer_notified = True

        # Credit penalty deposit to farmer wallet / record compensation
        penalty_amount = handover.penalty_deposit_amount
        wallet = db.query(WalletAccount).filter(WalletAccount.buyer_id == transaction.farmer_id).first()
        if not wallet:
            # Create a wallet account for the farmer if not present
            wallet = WalletAccount(buyer_id=transaction.farmer_id, balance=0.0)
            db.add(wallet)
            db.flush()

        wallet.balance += penalty_amount
        w_tx = WalletTransaction(
            wallet_id=wallet.id,
            amount=penalty_amount,
            transaction_type="CREDIT",
            reference_id=f"PENALTY-COMPENSATION-{transaction.id}",
            description=f"Farmer compensation for Buyer No-Show on Receipt #{transaction.receipt_number} (5% deposit forfeit)",
            status="SUCCESS",
            is_demo_payment=True
        )
        db.add(w_tx)

        # Reopen or notify runner-up bidder
        runner_up_bid = (
            db.query(Bid)
            .filter(Bid.listing_id == transaction.listing_id, Bid.id != transaction.accepted_bid_id, Bid.status == "ACTIVE")
            .order_by(Bid.bid_amount.desc())
            .first()
        )

        if runner_up_bid:
            runner_up_notif = Notification(
                user_id=runner_up_bid.buyer_id,
                title="Immediate Offer: Crop Relisted!",
                message=f"The primary buyer failed to pickup {transaction.listing.crop_name}. Your active bid of ₹{runner_up_bid.bid_amount} is now the top offer!",
                notification_type="LISTING",
                link=f"/listings/{transaction.listing_id}"
            )
            db.add(runner_up_notif)

        # Notify farmer and buyer
        farmer_notif = Notification(
            user_id=transaction.farmer_id,
            title="Buyer No-Show Recorded & Compensation Credited",
            message=f"Buyer no-show claim processed. ₹{penalty_amount} deposit compensation credited to your account. Backup buyers alerted.",
            notification_type="DISPUTE",
            link="/farmer/transactions"
        )
        buyer_notif = Notification(
            user_id=transaction.buyer_id,
            title="Warning: Failed Pickup & Deposit Forfeited",
            message=f"Farmer reported no-show for {transaction.receipt_number}. A 5% penalty (₹{penalty_amount}) was debited to compensate the farmer.",
            notification_type="DISPUTE",
            link="/buyer/transactions"
        )
        db.add_all([farmer_notif, buyer_notif])

        transaction.transaction_status = "Cancelled - Buyer No Show"
        db.commit()
        db.refresh(handover)
        return handover
