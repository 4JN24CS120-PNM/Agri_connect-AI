from datetime import datetime, timezone
from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.permissions import get_current_user
from app.db.database import get_db
from app.models.models import Notification, Transaction, User
from app.schemas.schemas import TransactionResponse
from app.services.bidding_service import serialize_transaction
from app.services.order_service import _sync_transaction_completion
from app.services.wallet_service import WalletService

router = APIRouter(prefix="/transactions", tags=["Transactions & Settlements"])


@router.get("", response_model=List[TransactionResponse])
def get_transactions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Transaction)
    if current_user.role == "FARMER":
        query = query.filter(Transaction.farmer_id == current_user.id)
    elif current_user.role == "BUYER":
        query = query.filter(Transaction.buyer_id == current_user.id)

    txs = query.order_by(Transaction.created_at.desc()).all()
    return [TransactionResponse(**serialize_transaction(t)) for t in txs]


@router.get("/{id}", response_model=TransactionResponse)
def get_transaction_detail(
    id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    t = db.query(Transaction).filter(Transaction.id == id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Transaction not found")

    if current_user.role != "ADMIN" and current_user.id not in [t.farmer_id, t.buyer_id]:
        raise HTTPException(status_code=403, detail="Access denied")

    return TransactionResponse(**serialize_transaction(t))


@router.post("/{id}/pay")
def pay_transaction(
    id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    t = db.query(Transaction).filter(Transaction.id == id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Transaction not found")

    if t.buyer_id != current_user.id and current_user.role != "ADMIN":
        raise HTTPException(status_code=403, detail="Only the designated buyer can pay this transaction")

    if t.order_confirmation_status in ("CANCELLED", "EXPIRED") or t.delivery_status == "CANCELLED":
        raise HTTPException(status_code=400, detail="Cancelled orders cannot be paid")

    if t.payment_status in ("Paid", "Paid (Demo)"):
        raise HTTPException(status_code=400, detail="Transaction has already been paid")

    WalletService.debit_funds(
        db=db,
        buyer_id=t.buyer_id,
        amount=t.total_amount,
        reference_id=t.receipt_number,
        description=(
            f"[DEMO WALLET] Payment for {t.quantity} {t.unit or 'quintal'} "
            f"{t.listing.crop_name if t.listing else 'Produce'} [Order: {t.order_number or t.receipt_number}]"
        ),
    )

    t.payment_status = "Paid (Demo)"
    t.payment_method = "Wallet Sandbox (DEMO)"
    t.is_demo_payment = True
    if t.order_confirmation_status == "PENDING_BUYER_CONFIRMATION":
        t.order_confirmation_status = "CONFIRMED"
        t.buyer_confirmed_at = datetime.now(timezone.utc)
    # Only marks Completed if BOTH payment AND delivery are complete!
    _sync_transaction_completion(t)
    t.updated_at = datetime.now(timezone.utc)

    pay_note = Notification(
        user_id=t.farmer_id,
        title="Demo Wallet Payment Received! 💰",
        message=(
            f"Buyer {current_user.name} settled ₹{t.total_amount:,.2f} (DEMO SANDBOX) for "
            f"Order {t.order_number or t.receipt_number}. Status: {t.transaction_status}."
        ),
        notification_type="TRANSACTION_UPDATE",
        link="/farmer/transactions",
    )
    db.add(pay_note)

    db.commit()
    return {
        "success": True,
        "message": f"Demo wallet payment of ₹{t.total_amount:,.2f} completed successfully (DEMO SANDBOX)",
        "receipt_number": t.receipt_number,
        "order_number": t.order_number,
        "payment_status": t.payment_status,
        "delivery_status": t.delivery_status,
        "transaction_status": t.transaction_status,
        "is_demo_payment": True,
    }
