from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.core.permissions import get_current_user
from app.models.models import User, CertificationRecord, Notification
from app.schemas.schemas import CertificationCreate, CertificationResponse

router = APIRouter(prefix="/certifications", tags=["Cultivation Records & Organic Certifications"])

@router.get("/farmer", response_model=List[CertificationResponse])
def get_farmer_certifications(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return db.query(CertificationRecord).filter(CertificationRecord.farmer_id == current_user.id).all()

@router.post("", response_model=CertificationResponse)
def submit_certification(
    payload: CertificationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    cert = CertificationRecord(
        farmer_id=current_user.id,
        cert_name=payload.cert_name,
        cert_number=payload.cert_number,
        issuing_agency=payload.issuing_agency,
        issue_date=payload.issue_date,
        valid_until=payload.valid_until,
        document_url=payload.document_url or "",
        status="PENDING",
        admin_remarks=""
    )
    db.add(cert)
    db.commit()
    db.refresh(cert)
    return cert

@router.post("/{cert_id}/verify", response_model=CertificationResponse)
def admin_verify_certification(
    cert_id: int,
    status_update: str,
    remarks: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "ADMIN":
        raise HTTPException(status_code=403, detail="Admin role required")

    cert = db.query(CertificationRecord).filter(CertificationRecord.id == cert_id).first()
    if not cert:
        raise HTTPException(status_code=404, detail="Certification not found")

    cert.status = status_update
    cert.admin_remarks = remarks
    db.commit()
    db.refresh(cert)
    return cert
