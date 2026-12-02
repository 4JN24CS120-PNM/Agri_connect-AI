from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.core.permissions import get_current_user
from app.models.models import User
from app.schemas.schemas import HandoverVerifyRequest, NoShowReportRequest, HandoverProtectionResponse
from app.services.protection_service import ProtectionService

router = APIRouter(prefix="/protection", tags=["Buyer No-Show & Handover Protection"])

@router.get("/{transaction_id}", response_model=HandoverProtectionResponse)
def get_handover_details(
    transaction_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    handover = ProtectionService.get_or_create_handover(db, transaction_id)
    return handover

@router.post("/verify-otp", response_model=HandoverProtectionResponse)
def verify_handover_otp(
    payload: HandoverVerifyRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    handover = ProtectionService.verify_handover_otp(
        db=db,
        transaction_id=payload.transaction_id,
        otp_code=payload.otp_code,
        verified_by_user_id=current_user.id
    )
    return handover

@router.post("/report-no-show", response_model=HandoverProtectionResponse)
def report_buyer_no_show(
    payload: NoShowReportRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    handover = ProtectionService.report_buyer_no_show(
        db=db,
        transaction_id=payload.transaction_id,
        reason=payload.reason,
        reported_by_user_id=current_user.id
    )
    return handover
