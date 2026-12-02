from datetime import datetime, timedelta, timezone
from typing import List, Optional
from fastapi import HTTPException
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.models import (
    CropListing,
    HandoverProtection,
    Notification,
    RewardsLedger,
    Transaction,
    User,
    WalletAccount,
    WalletTransaction,
)


def _sync_transaction_completion(tx: Transaction) -> None:
    """
    Recompute high-level transaction_status from decoupled payment_status,
    order_confirmation_status, and delivery_status.
    An order becomes 'Completed' ONLY when BOTH payment and delivery conditions are met.
    """
    if tx.order_confirmation_status in ("CANCELLED", "EXPIRED") or tx.delivery_status == "CANCELLED":
        tx.transaction_status = "Cancelled"
        return

    is_paid = tx.payment_status in ("Paid", "Paid (Demo)")
    is_delivered = tx.delivery_status == "DELIVERED"

    if is_paid and is_delivered:
        tx.transaction_status = "Completed"
    elif is_delivered and not is_paid:
        tx.transaction_status = "Delivered - Awaiting Payment"
    elif is_paid and not is_delivered:
        tx.transaction_status = "Paid (Demo) - Awaiting Delivery" if tx.is_demo_payment else "Paid - Awaiting Delivery"
    elif tx.order_confirmation_status == "PENDING_BUYER_CONFIRMATION":
        tx.transaction_status = "Pending Buyer Confirmation"
    elif tx.order_confirmation_status == "RESCHEDULE_REQUESTED":
        tx.transaction_status = "Pickup Reschedule Requested"
    elif tx.delivery_status in ("SCHEDULED", "HANDOVER_VERIFIED", "IN_TRANSIT"):
        tx.transaction_status = "Confirmed - In Fulfillment"
    else:
        tx.transaction_status = "Confirmed"


class OrderLifecycleService:
    @staticmethod
    def list_orders_for_farmer(db: Session, farmer_id: int) -> List[Transaction]:
        return (
            db.query(Transaction)
            .filter(Transaction.farmer_id == farmer_id)
            .order_by(desc(Transaction.created_at))
            .all()
        )

    @staticmethod
    def list_orders_for_buyer(db: Session, buyer_id: int) -> List[Transaction]:
        return (
            db.query(Transaction)
            .filter(Transaction.buyer_id == buyer_id)
            .order_by(desc(Transaction.created_at))
            .all()
        )

    @staticmethod
    def confirm_order_by_buyer(
        db: Session,
        transaction_id: int,
        buyer_id: int,
        pickup_date: Optional[str] = None,
        transport_arrangement: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> Transaction:
        tx = db.query(Transaction).filter(Transaction.id == transaction_id).first()
        if not tx:
            raise HTTPException(status_code=404, detail="Order not found")
        if tx.buyer_id != buyer_id:
            raise HTTPException(status_code=403, detail="Only the assigned buyer can confirm this order")
        if tx.order_confirmation_status in ("CANCELLED", "EXPIRED"):
            raise HTTPException(status_code=400, detail=f"Cannot confirm an order in status {tx.order_confirmation_status}")

        now = datetime.now(timezone.utc)
        if tx.confirmation_deadline:
            dl = tx.confirmation_deadline if tx.confirmation_deadline.tzinfo else tx.confirmation_deadline.replace(tzinfo=timezone.utc)
            if now > dl and tx.order_confirmation_status == "PENDING_BUYER_CONFIRMATION":
                raise HTTPException(status_code=400, detail="Buyer confirmation deadline has expired. Request reactivation or cancel.")

        tx.order_confirmation_status = "CONFIRMED"
        tx.buyer_confirmed_at = now
        if pickup_date:
            tx.pickup_scheduled_at = pickup_date
        if transport_arrangement:
            tx.transport_arrangement = transport_arrangement
        if notes:
            tx.notes = f"{tx.notes or ''}\n[Buyer Confirmed]: {notes}".strip()

        if tx.delivery_status == "PENDING_PICKUP" and tx.pickup_scheduled_at:
            tx.delivery_status = "SCHEDULED"

        if tx.handover and pickup_date:
            tx.handover.pickup_time = pickup_date

        _sync_transaction_completion(tx)
        tx.updated_at = now

        db.add(
            Notification(
                user_id=tx.farmer_id,
                title="Buyer Confirmed Order! ✅",
                message=f"Order {tx.order_number or tx.receipt_number} for {tx.quantity} {tx.unit} has been confirmed by buyer.",
                notification_type="ORDER_CONFIRMED",
                link="/farmer/transactions",
            )
        )
        db.commit()
        db.refresh(tx)
        return tx

    @staticmethod
    def request_pickup_change(
        db: Session,
        transaction_id: int,
        buyer_id: int,
        requested_pickup_date: str,
        reason: str,
    ) -> Transaction:
        tx = db.query(Transaction).filter(Transaction.id == transaction_id).first()
        if not tx:
            raise HTTPException(status_code=404, detail="Order not found")
        if tx.buyer_id != buyer_id:
            raise HTTPException(status_code=403, detail="Only the buyer can request pickup changes")
        if tx.order_confirmation_status in ("CANCELLED", "EXPIRED") or tx.delivery_status == "DELIVERED":
            raise HTTPException(status_code=400, detail="Order can no longer be rescheduled")

        tx.order_confirmation_status = "RESCHEDULE_REQUESTED"
        tx.pickup_change_request = f"Requested date: {requested_pickup_date} — Reason: {reason}"
        tx.pickup_scheduled_at = requested_pickup_date
        _sync_transaction_completion(tx)
        tx.updated_at = datetime.now(timezone.utc)

        db.add(
            Notification(
                user_id=tx.farmer_id,
                title="Buyer Requested Pickup Change 📅",
                message=f"Order {tx.order_number or tx.receipt_number}: buyer proposed {requested_pickup_date} ({reason}).",
                notification_type="ORDER_RESCHEDULE",
                link="/farmer/transactions",
            )
        )
        db.commit()
        db.refresh(tx)
        return tx

    @staticmethod
    def schedule_pickup(
        db: Session,
        transaction_id: int,
        actor_user: User,
        pickup_scheduled_at: str,
        pickup_location: Optional[str] = None,
        transport_arrangement: Optional[str] = None,
    ) -> Transaction:
        tx = db.query(Transaction).filter(Transaction.id == transaction_id).first()
        if not tx:
            raise HTTPException(status_code=404, detail="Order not found")
        if actor_user.role != "ADMIN" and actor_user.id not in (tx.farmer_id, tx.buyer_id):
            raise HTTPException(status_code=403, detail="Not authorized to schedule pickup for this order")
        if tx.delivery_status in ("DELIVERED", "CANCELLED"):
            raise HTTPException(status_code=400, detail=f"Cannot schedule pickup when delivery is {tx.delivery_status}")

        tx.pickup_scheduled_at = pickup_scheduled_at
        if pickup_location:
            tx.pickup_location = pickup_location
        if transport_arrangement:
            tx.transport_arrangement = transport_arrangement
        if tx.delivery_status == "PENDING_PICKUP":
            tx.delivery_status = "SCHEDULED"

        if tx.handover:
            tx.handover.pickup_time = pickup_scheduled_at

        _sync_transaction_completion(tx)
        tx.updated_at = datetime.now(timezone.utc)

        counterparty = tx.buyer_id if actor_user.id == tx.farmer_id else tx.farmer_id
        db.add(
            Notification(
                user_id=counterparty,
                title="Pickup Scheduled 🚚",
                message=f"Pickup for Order {tx.order_number or tx.receipt_number} scheduled for {pickup_scheduled_at}.",
                notification_type="PICKUP_SCHEDULED",
                link="/buyer/transactions" if counterparty == tx.buyer_id else "/farmer/transactions",
            )
        )
        db.commit()
        db.refresh(tx)
        return tx

    @staticmethod
    def confirm_handover(
        db: Session,
        transaction_id: int,
        actor_user: User,
        otp_code: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> Transaction:
        tx = db.query(Transaction).filter(Transaction.id == transaction_id).first()
        if not tx:
            raise HTTPException(status_code=404, detail="Order not found")
        if actor_user.role != "ADMIN" and actor_user.id != tx.farmer_id:
            raise HTTPException(status_code=403, detail="Only the seller/farmer or admin can confirm produce handover")
        if tx.delivery_status in ("CANCELLED", "DELIVERED"):
            raise HTTPException(status_code=400, detail=f"Invalid handover state: {tx.delivery_status}")

        handover = tx.handover
        if handover and otp_code:
            if handover.otp_code != otp_code.strip():
                raise HTTPException(status_code=400, detail="Invalid 6-digit pickup handover OTP")
            handover.status = "VERIFIED_COMPLETED"
            if notes:
                handover.notes = notes

        tx.delivery_status = "HANDOVER_VERIFIED"
        _sync_transaction_completion(tx)
        tx.updated_at = datetime.now(timezone.utc)

        db.add(
            Notification(
                user_id=tx.buyer_id,
                title="Produce Handover Verified 📦",
                message=f"Produce for Order {tx.order_number or tx.receipt_number} was handed over and is ready for delivery completion.",
                notification_type="HANDOVER_VERIFIED",
                link="/buyer/transactions",
            )
        )
        db.commit()
        db.refresh(tx)
        return tx

    @staticmethod
    def confirm_delivery(
        db: Session,
        transaction_id: int,
        actor_user: User,
        notes: Optional[str] = None,
    ) -> Transaction:
        tx = db.query(Transaction).filter(Transaction.id == transaction_id).first()
        if not tx:
            raise HTTPException(status_code=404, detail="Order not found")
        if actor_user.role != "ADMIN" and actor_user.id != tx.buyer_id:
            raise HTTPException(status_code=403, detail="Only the buyer or admin can confirm delivery receipt")
        if tx.delivery_status == "CANCELLED" or tx.order_confirmation_status in ("CANCELLED", "EXPIRED"):
            raise HTTPException(status_code=400, detail="Cancelled orders cannot be marked delivered")

        now = datetime.now(timezone.utc)
        tx.delivery_status = "DELIVERED"
        tx.delivery_confirmed_at = now
        if tx.order_confirmation_status == "PENDING_BUYER_CONFIRMATION":
            tx.order_confirmation_status = "CONFIRMED"
            tx.buyer_confirmed_at = now
        if tx.handover and tx.handover.status == "PENDING_PICKUP":
            tx.handover.status = "VERIFIED_COMPLETED"
        if notes:
            tx.notes = f"{tx.notes or ''}\n[Delivery Confirmed]: {notes}".strip()

        _sync_transaction_completion(tx)
        tx.updated_at = now

        # Award farmer reward once completed
        if tx.transaction_status == "Completed":
            existing_reward = (
                db.query(RewardsLedger)
                .filter(RewardsLedger.reference_id == f"order_done_{tx.id}")
                .first()
            )
            if not existing_reward:
                db.add(
                    RewardsLedger(
                        farmer_id=tx.farmer_id,
                        points=50,
                        activity_type="TRANSACTION_COMPLETED",
                        reference_id=f"order_done_{tx.id}",
                        description=f"Completed delivery & settlement for {tx.order_number or tx.receipt_number}",
                    )
                )

        db.add(
            Notification(
                user_id=tx.farmer_id,
                title="Delivery Confirmed! 🎉",
                message=(
                    f"Order {tx.order_number or tx.receipt_number} marked Delivered. "
                    f"Overall status: {tx.transaction_status}."
                ),
                notification_type="DELIVERY_COMPLETED",
                link="/farmer/transactions",
            )
        )
        db.commit()
        db.refresh(tx)
        return tx

    @staticmethod
    def cancel_order(
        db: Session,
        transaction_id: int,
        actor_user: User,
        reason: str,
        is_timeout: bool = False,
    ) -> Transaction:
        tx = db.query(Transaction).filter(Transaction.id == transaction_id).first()
        if not tx:
            raise HTTPException(status_code=404, detail="Order not found")
        if actor_user.role != "ADMIN" and actor_user.id not in (tx.farmer_id, tx.buyer_id):
            raise HTTPException(status_code=403, detail="Not authorized to cancel this order")
        if tx.delivery_status == "DELIVERED":
            raise HTTPException(status_code=400, detail="Delivered orders cannot be cancelled; please file a support dispute.")
        if tx.order_confirmation_status in ("CANCELLED", "EXPIRED"):
            raise HTTPException(status_code=400, detail="Order is already cancelled or expired")

        if is_timeout and tx.confirmation_deadline:
            dl = tx.confirmation_deadline if tx.confirmation_deadline.tzinfo else tx.confirmation_deadline.replace(tzinfo=timezone.utc)
            if datetime.now(timezone.utc) < dl and actor_user.role != "ADMIN":
                raise HTTPException(status_code=400, detail="Confirmation deadline has not elapsed yet")

        now = datetime.now(timezone.utc)
        tx.order_confirmation_status = "EXPIRED" if is_timeout else "CANCELLED"
        tx.delivery_status = "CANCELLED"
        tx.transaction_status = "Cancelled"
        tx.cancelled_at = now
        tx.cancellation_reason = reason
        tx.updated_at = now

        if tx.handover:
            tx.handover.status = "CANCELLED"

        # Restore reserved crop quantity cleanly
        listing = db.query(CropListing).filter(CropListing.id == tx.listing_id).first()
        if listing:
            current_rem = listing.remaining_quantity if listing.remaining_quantity is not None else 0.0
            restored = min(listing.quantity, round(current_rem + tx.quantity, 4))
            listing.remaining_quantity = restored
            if restored >= listing.quantity - 0.0001:
                listing.status = "OPEN"
            elif restored > 0:
                listing.status = "PARTIALLY_SOLD"

        # Refund buyer demo wallet if already paid
        if tx.payment_status in ("Paid", "Paid (Demo)"):
            wallet = db.query(WalletAccount).filter(WalletAccount.buyer_id == tx.buyer_id).first()
            if wallet:
                wallet.balance = round(wallet.balance + tx.total_amount, 2)
                db.add(
                    WalletTransaction(
                        wallet_id=wallet.id,
                        amount=tx.total_amount,
                        transaction_type="REFUND",
                        reference_id=f"REF-{tx.order_number or tx.receipt_number}",
                        description=f"Refund for cancelled order {tx.order_number or tx.receipt_number} ({reason})",
                        status="SUCCESS",
                        is_demo_payment=True,
                    )
                )
                tx.payment_status = "Refunded"

        other_id = tx.buyer_id if actor_user.id == tx.farmer_id else tx.farmer_id
        db.add(
            Notification(
                user_id=other_id,
                title="Order Cancelled" if not is_timeout else "Order Confirmation Expired",
                message=f"Order {tx.order_number or tx.receipt_number} was closed ({reason}). Reserved stock restored.",
                notification_type="ORDER_CANCELLED",
                link="/marketplace",
            )
        )
        db.commit()
        db.refresh(tx)
        return tx
