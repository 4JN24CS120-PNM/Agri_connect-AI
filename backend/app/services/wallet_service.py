import uuid
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from app.models.models import WalletAccount, WalletTransaction, Notification

class WalletService:
    @staticmethod
    def get_or_create_wallet(db: Session, buyer_id: int) -> WalletAccount:
        wallet = db.query(WalletAccount).filter(WalletAccount.buyer_id == buyer_id).first()
        if not wallet:
            wallet = WalletAccount(
                buyer_id=buyer_id,
                balance=0.0,
                currency="INR"
            )
            db.add(wallet)
            db.commit()
            db.refresh(wallet)
        return wallet

    @staticmethod
    def deposit_funds(
        db: Session,
        buyer_id: int,
        amount: float,
        payment_method: str = "Demo Sandbox UPI",
        idempotency_key: str = None
    ) -> WalletTransaction:
        if amount <= 0:
            raise HTTPException(status_code=400, detail="Deposit amount must be greater than 0")

        # Idempotency check
        if idempotency_key:
            existing_tx = db.query(WalletTransaction).join(WalletAccount).filter(
                WalletAccount.buyer_id == buyer_id,
                WalletTransaction.reference_id == idempotency_key
            ).first()
            if existing_tx:
                return existing_tx

        wallet = WalletService.get_or_create_wallet(db, buyer_id)
        ref_id = idempotency_key or f"DEMO_DEP_{uuid.uuid4().hex[:10].upper()}"

        wallet.balance += amount
        wallet.updated_at = datetime.now(timezone.utc)

        tx = WalletTransaction(
            wallet_id=wallet.id,
            amount=amount,
            transaction_type="CREDIT",
            reference_id=ref_id,
            description=f"Sandbox Top-up via {payment_method} [DEMO PAYMENT]",
            status="SUCCESS",
            is_demo_payment=True
        )
        db.add(tx)

        # Notify buyer
        note = Notification(
            user_id=buyer_id,
            title="Wallet Balance Added",
            message=f"₹{amount:,.2f} added to your prepaid wallet. New balance: ₹{wallet.balance:,.2f}.",
            notification_type="WALLET_UPDATE",
            link="/buyer/wallet"
        )
        db.add(note)

        db.commit()
        db.refresh(tx)
        return tx

    @staticmethod
    def debit_funds(
        db: Session,
        buyer_id: int,
        amount: float,
        reference_id: str,
        description: str
    ) -> WalletTransaction:
        wallet = WalletService.get_or_create_wallet(db, buyer_id)
        if wallet.balance < amount:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Insufficient wallet balance. Available: ₹{wallet.balance:,.2f}, Required: ₹{amount:,.2f}."
            )

        wallet.balance -= amount
        wallet.updated_at = datetime.now(timezone.utc)

        tx = WalletTransaction(
            wallet_id=wallet.id,
            amount=amount,
            transaction_type="DEBIT",
            reference_id=reference_id,
            description=description,
            status="SUCCESS",
            is_demo_payment=True
        )
        db.add(tx)

        # Low balance alert if balance < 5000
        if wallet.balance < 5000:
            low_note = Notification(
                user_id=buyer_id,
                title="Low Wallet Balance Alert",
                message=f"Your wallet balance is low (₹{wallet.balance:,.2f}). Please add funds to place further bids.",
                notification_type="WALLET_UPDATE",
                link="/buyer/wallet"
            )
            db.add(low_note)

        return tx

    @staticmethod
    def refund_funds(
        db: Session,
        buyer_id: int,
        amount: float,
        reference_id: str,
        description: str
    ) -> WalletTransaction:
        wallet = WalletService.get_or_create_wallet(db, buyer_id)
        wallet.balance += amount
        wallet.updated_at = datetime.now(timezone.utc)

        tx = WalletTransaction(
            wallet_id=wallet.id,
            amount=amount,
            transaction_type="REFUND",
            reference_id=reference_id,
            description=description,
            status="SUCCESS",
            is_demo_payment=True
        )
        db.add(tx)
        return tx
