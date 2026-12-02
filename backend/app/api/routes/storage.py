from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.core.permissions import get_current_user
from app.models.models import User, StorageFacility, StorageBooking
from app.schemas.schemas import (
    StorageFacilityCreate, StorageFacilityResponse,
    StorageBookingCreate, StorageBookingResponse
)
from app.services.transport_storage_service import TransportStorageService

router = APIRouter(prefix="/storage", tags=["Storage Provider & Cold Warehouses"])

@router.get("/facilities", response_model=List[StorageFacilityResponse])
def get_storage_facilities(
    type_filter: str = None,
    district_filter: str = None,
    db: Session = Depends(get_db)
):
    query = db.query(StorageFacility).filter(StorageFacility.is_active == True)
    if type_filter:
        query = query.filter(StorageFacility.facility_type == type_filter)
    if district_filter:
        query = query.filter(StorageFacility.district.ilike(f"%{district_filter}%"))
    return query.all()

@router.post("/facilities", response_model=StorageFacilityResponse)
def create_facility(
    payload: StorageFacilityCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    facility = StorageFacility(
        provider_id=current_user.id,
        name=payload.name,
        facility_type=payload.facility_type,
        location=payload.location,
        district=payload.district,
        state=payload.state,
        total_capacity_tonnes=payload.total_capacity_tonnes,
        available_capacity_tonnes=payload.available_capacity_tonnes,
        daily_rate_per_quintal=payload.daily_rate_per_quintal,
        cold_storage_temp_celsius=payload.cold_storage_temp_celsius or 4.0,
        contact_number=payload.contact_number,
        is_active=True
    )
    db.add(facility)
    db.commit()
    db.refresh(facility)
    return facility

@router.post("/bookings", response_model=StorageBookingResponse)
def book_storage_space(
    payload: StorageBookingCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    booking = TransportStorageService.book_storage_slot(
        db=db,
        farmer_id=current_user.id,
        data=payload.dict()
    )
    return booking

@router.get("/bookings/farmer", response_model=List[StorageBookingResponse])
def get_farmer_bookings(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    bookings = db.query(StorageBooking).filter(StorageBooking.farmer_id == current_user.id).all()
    return bookings
