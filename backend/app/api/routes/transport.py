from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.core.permissions import get_current_user
from app.models.models import User, TransportRequest, TransportOffer, DeliveryTracking
from app.schemas.schemas import (
    TransportRequestCreate, TransportRequestResponse,
    TransportOfferCreate, TransportOfferResponse,
    DeliveryStatusUpdateRequest, DamageReportRequest, DeliveryTrackingResponse
)
from app.services.transport_storage_service import TransportStorageService

router = APIRouter(prefix="/transport", tags=["Transport Provider & Freight Logistics"])

@router.get("/requests", response_model=List[TransportRequestResponse])
def get_transport_requests(
    status_filter: str = None,
    db: Session = Depends(get_db)
):
    query = db.query(TransportRequest)
    if status_filter:
        query = query.filter(TransportRequest.status == status_filter)
    return query.order_by(TransportRequest.created_at.desc()).all()

@router.post("/requests", response_model=TransportRequestResponse)
def create_transport_request(
    payload: TransportRequestCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    req = TransportStorageService.create_transport_request(
        db=db,
        requester_id=current_user.id,
        data=payload.dict()
    )
    return req

@router.post("/offers", response_model=TransportOfferResponse)
def submit_transport_offer(
    payload: TransportOfferCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    offer = TransportStorageService.submit_transport_offer(
        db=db,
        provider_id=current_user.id,
        data=payload.dict()
    )
    return offer

@router.post("/offers/{offer_id}/accept", response_model=TransportOfferResponse)
def accept_transport_offer(
    offer_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    offer = TransportStorageService.accept_transport_offer(
        db=db,
        offer_id=offer_id,
        user_id=current_user.id
    )
    return offer

@router.post("/tracking/status", response_model=DeliveryTrackingResponse)
def update_delivery_status(
    payload: DeliveryStatusUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    tracking = TransportStorageService.update_delivery_tracking(
        db=db,
        request_id=payload.request_id,
        stage=payload.current_stage,
        location=payload.current_location
    )
    return tracking

@router.post("/tracking/damage", response_model=DeliveryTrackingResponse)
def report_transport_damage(
    payload: DamageReportRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    tracking = TransportStorageService.report_damage(
        db=db,
        request_id=payload.request_id,
        description=payload.damage_description,
        photo_url=payload.damage_photo_url
    )
    return tracking
