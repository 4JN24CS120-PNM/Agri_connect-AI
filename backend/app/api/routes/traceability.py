from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.core.permissions import get_current_user
from app.models.models import User, CropLot
from app.schemas.schemas import CropLotCreate, CropLotResponse, TraceabilityEventCreate, TraceabilityEventResponse
from app.services.traceability_service import TraceabilityService

router = APIRouter(prefix="/traceability", tags=["Crop Lot QR Traceability"])

@router.post("/lots", response_model=CropLotResponse)
def create_crop_lot(
    payload: CropLotCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    lot = TraceabilityService.create_lot(db=db, farmer_id=current_user.id, lot_data=payload.dict())
    return lot

@router.get("/lots/farmer", response_model=List[CropLotResponse])
def get_farmer_crop_lots(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    lots = db.query(CropLot).filter(CropLot.farmer_id == current_user.id).all()
    return lots

@router.get("/qr/{token}", response_model=CropLotResponse)
def get_public_lot_by_qr(
    token: str,
    db: Session = Depends(get_db)
):
    lot = TraceabilityService.get_by_qr_token(db=db, qr_token=token)
    return lot

@router.post("/events", response_model=TraceabilityEventResponse)
def add_traceability_event(
    lot_id: int,
    payload: TraceabilityEventCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    event = TraceabilityService.add_event(
        db=db,
        lot_id=lot_id,
        stage=payload.event_stage,
        description=payload.description,
        location=payload.location,
        recorded_by=payload.recorded_by or current_user.name
    )
    return event
