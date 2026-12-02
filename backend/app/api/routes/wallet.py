from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.core.permissions import require_buyer
from app.models.models import User, WalletAccount, WalletTransaction
from app.schemas.schemas import WalletAccountResponse, WalletDepositRequest, WalletTransactionResponse
from app.services.wallet_service import WalletService

router = APIRouter(prefix="/wallet", tags=["Buyer Prepaid Wallet"])

@router.get("", response_model=WalletAccountResponse)
def get_wallet(
    current_user: User = Depends(require_buyer),
    db: Session = Depends(get_db)
):
    wallet = WalletService.get_or_create_wallet(db, current_user.id)
    txs = db.query(WalletTransaction).filter(
        WalletTransaction.wallet_id == wallet.id
    ).order_by(WalletTransaction.created_at.desc()).limit(20).all()

    tx_list = [
        WalletTransactionResponse(
            id=tx.id,
            wallet_id=tx.wallet_id,
            amount=tx.amount,
            transaction_type=tx.transaction_type,
            reference_id=tx.reference_id,
            description=tx.description,
            status=tx.status,
            is_demo_payment=tx.is_demo_payment,
            created_at=tx.created_at
        )
        for tx in txs
    ]

    return WalletAccountResponse(
        id=wallet.id,
        buyer_id=wallet.buyer_id,
        balance=wallet.balance,
        currency=wallet.currency,
        recent_transactions=tx_list,
        updated_at=wallet.updated_at
    )

@router.post("/deposit", response_model=WalletTransactionResponse)
def deposit_funds(
    req: WalletDepositRequest,
    current_user: User = Depends(require_buyer),
    db: Session = Depends(get_db)
):
    tx = WalletService.deposit_funds(
        db=db,
        buyer_id=current_user.id,
        amount=req.amount,
        payment_method=req.payment_method,
        idempotency_key=req.idempotency_key
    )

    return WalletTransactionResponse(
        id=tx.id,
        wallet_id=tx.wallet_id,
        amount=tx.amount,
        transaction_type=tx.transaction_type,
        reference_id=tx.reference_id,
        description=tx.description,
        status=tx.status,
        is_demo_payment=tx.is_demo_payment,
        created_at=tx.created_at
    )
