from typing import List, Optional
from fastapi import APIRouter, Body, Depends, File, HTTPException, UploadFile
from sqlalchemy import desc, or_
from sqlalchemy.orm import Session

from app.core.permissions import get_current_user, require_equipment_owner
from app.db.database import get_db
from app.models.models import EquipmentOrder, EquipmentProduct, User
from app.schemas.schemas import (
    EquipmentAvailabilityUpdate,
    EquipmentMaintenanceCreate,
    EquipmentMaintenanceResponse,
    EquipmentOrderResponse,
    EquipmentProductCreate,
    EquipmentProductResponse,
    EquipmentProductUpdate,
    EquipmentPurchaseRequestCreate,
    EquipmentRentalRequestCreate,
    EquipmentRequestActionPayload,
)
from app.services.equipment_service import (
    EquipmentService,
    serialize_booking,
    serialize_equipment,
)

router = APIRouter(prefix="/equipment", tags=["Agricultural Equipment Marketplace"])


@router.get("", response_model=List[EquipmentProductResponse])
def get_equipment_products(
    category: Optional[str] = None,
    search: Optional[str] = None,
    location: Optional[str] = None,
    listing_mode: Optional[str] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    available_only: bool = False,
    db: Session = Depends(get_db),
):
    query = db.query(EquipmentProduct).filter(EquipmentProduct.is_active == True)  # noqa: E712

    if category and category.lower() != "all":
        query = query.filter(EquipmentProduct.category.ilike(f"%{category.strip()}%"))

    if search:
        s = f"%{search.strip()}%"
        query = query.filter(
            or_(
                EquipmentProduct.name.ilike(s),
                EquipmentProduct.description.ilike(s),
                EquipmentProduct.brand.ilike(s),
                EquipmentProduct.model_name.ilike(s),
                EquipmentProduct.category.ilike(s),
            )
        )

    if location and location.lower() != "all":
        loc = f"%{location.strip()}%"
        query = query.filter(
            or_(
                EquipmentProduct.location.ilike(loc),
                EquipmentProduct.service_areas.ilike(loc),
            )
        )

    if listing_mode and listing_mode.upper() != "ALL":
        m = listing_mode.upper()
        if m == "RENT":
            query = query.filter(EquipmentProduct.listing_mode.in_(["RENT", "BOTH"]))
        elif m in ("SALE", "BUY", "PURCHASE"):
            query = query.filter(EquipmentProduct.listing_mode.in_(["SALE", "BOTH"]))
        elif m == "BOTH":
            query = query.filter(EquipmentProduct.listing_mode == "BOTH")

    if min_price is not None:
        query = query.filter(EquipmentProduct.price >= min_price)
    if max_price is not None:
        query = query.filter(EquipmentProduct.price <= max_price)
    if available_only:
        query = query.filter(EquipmentProduct.availability_status == "AVAILABLE")

    products = query.order_by(desc(EquipmentProduct.created_at), EquipmentProduct.rating.desc()).all()
    return [serialize_equipment(db, p) for p in products]


@router.post("/upload-image")
async def upload_equipment_image(
    file: UploadFile = File(...),
    current_user: User = Depends(require_equipment_owner),
):
    return EquipmentService.save_uploaded_photo(file)


@router.post("", response_model=EquipmentProductResponse)
def create_equipment_listing(
    payload: EquipmentProductCreate,
    current_user: User = Depends(require_equipment_owner),
    db: Session = Depends(get_db),
):
    return EquipmentService.create_equipment(db, current_user, payload)


@router.get("/owner/my-equipment", response_model=List[EquipmentProductResponse])
def list_my_equipment(
    include_inactive: bool = True,
    current_user: User = Depends(require_equipment_owner),
    db: Session = Depends(get_db),
):
    query = db.query(EquipmentProduct)
    if current_user.role.upper() != "ADMIN":
        query = query.filter(EquipmentProduct.owner_id == current_user.id)
    else:
        query = query.filter(EquipmentProduct.owner_id.isnot(None))
    if not include_inactive:
        query = query.filter(EquipmentProduct.is_active == True)  # noqa: E712
    items = query.order_by(desc(EquipmentProduct.created_at)).all()
    return [serialize_equipment(db, p) for p in items]


@router.get("/requests/incoming", response_model=List[EquipmentOrderResponse])
def list_incoming_equipment_requests(
    order_type: Optional[str] = None,
    booking_status: Optional[str] = None,
    current_user: User = Depends(require_equipment_owner),
    db: Session = Depends(get_db),
):
    query = db.query(EquipmentOrder).join(EquipmentProduct, EquipmentOrder.product_id == EquipmentProduct.id)
    if current_user.role.upper() != "ADMIN":
        query = query.filter(
            or_(
                EquipmentOrder.owner_id == current_user.id,
                EquipmentProduct.owner_id == current_user.id,
            )
        )
    if order_type and order_type.upper() != "ALL":
        query = query.filter(EquipmentOrder.order_type == order_type.upper())
    if booking_status and booking_status.upper() != "ALL":
        query = query.filter(EquipmentOrder.booking_status == booking_status.upper())

    rows = query.order_by(desc(EquipmentOrder.created_at)).all()
    return [serialize_booking(o) for o in rows]


@router.get("/requests/my-bookings", response_model=List[EquipmentOrderResponse])
def list_my_equipment_bookings(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(EquipmentOrder)
        .filter(EquipmentOrder.user_id == current_user.id)
        .order_by(desc(EquipmentOrder.created_at))
        .all()
    )
    return [serialize_booking(o) for o in rows]


@router.post("/requests/{order_id}/approve", response_model=EquipmentOrderResponse)
def approve_equipment_request(
    order_id: int,
    payload: EquipmentRequestActionPayload = Body(default_factory=EquipmentRequestActionPayload),
    current_user: User = Depends(require_equipment_owner),
    db: Session = Depends(get_db),
):
    return EquipmentService.approve_request(db, order_id, current_user, notes=payload.notes)


@router.post("/requests/{order_id}/reject", response_model=EquipmentOrderResponse)
def reject_equipment_request(
    order_id: int,
    payload: EquipmentRequestActionPayload = Body(default_factory=EquipmentRequestActionPayload),
    current_user: User = Depends(require_equipment_owner),
    db: Session = Depends(get_db),
):
    return EquipmentService.reject_request(db, order_id, current_user, reason=payload.reason or payload.notes)


@router.post("/requests/{order_id}/confirm", response_model=EquipmentOrderResponse)
def confirm_equipment_booking(
    order_id: int,
    payload: EquipmentRequestActionPayload = Body(default_factory=EquipmentRequestActionPayload),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return EquipmentService.confirm_booking(db, order_id, current_user, notes=payload.notes)


@router.post("/requests/{order_id}/handover", response_model=EquipmentOrderResponse)
def handover_equipment_booking(
    order_id: int,
    payload: EquipmentRequestActionPayload = Body(default_factory=EquipmentRequestActionPayload),
    current_user: User = Depends(require_equipment_owner),
    db: Session = Depends(get_db),
):
    return EquipmentService.confirm_handover(db, order_id, current_user, notes=payload.notes)


@router.post("/requests/{order_id}/return", response_model=EquipmentOrderResponse)
def return_equipment_rental(
    order_id: int,
    payload: EquipmentRequestActionPayload = Body(default_factory=EquipmentRequestActionPayload),
    current_user: User = Depends(require_equipment_owner),
    db: Session = Depends(get_db),
):
    return EquipmentService.confirm_return(
        db,
        order_id,
        current_user,
        return_condition=payload.return_condition,
        notes=payload.notes,
    )


@router.post("/requests/{order_id}/complete", response_model=EquipmentOrderResponse)
def complete_equipment_booking(
    order_id: int,
    payload: EquipmentRequestActionPayload = Body(default_factory=EquipmentRequestActionPayload),
    current_user: User = Depends(require_equipment_owner),
    db: Session = Depends(get_db),
):
    return EquipmentService.complete_booking(db, order_id, current_user, notes=payload.notes)


@router.post("/requests/{order_id}/cancel", response_model=EquipmentOrderResponse)
def cancel_equipment_booking(
    order_id: int,
    payload: EquipmentRequestActionPayload = Body(default_factory=EquipmentRequestActionPayload),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return EquipmentService.cancel_booking(db, order_id, current_user, reason=payload.reason or payload.notes)


@router.get("/{id}", response_model=EquipmentProductResponse)
def get_equipment_detail(id: int, db: Session = Depends(get_db)):
    p = db.query(EquipmentProduct).filter(EquipmentProduct.id == id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Equipment product not found")
    return serialize_equipment(db, p)


@router.put("/{id}", response_model=EquipmentProductResponse)
def update_equipment_listing(
    id: int,
    payload: EquipmentProductUpdate,
    current_user: User = Depends(require_equipment_owner),
    db: Session = Depends(get_db),
):
    return EquipmentService.update_equipment(db, id, current_user, payload)


@router.patch("/{id}/availability", response_model=EquipmentProductResponse)
def update_equipment_availability(
    id: int,
    payload: EquipmentAvailabilityUpdate,
    current_user: User = Depends(require_equipment_owner),
    db: Session = Depends(get_db),
):
    return EquipmentService.update_availability(db, id, current_user, payload)


@router.delete("/{id}")
def deactivate_equipment_listing(
    id: int,
    current_user: User = Depends(require_equipment_owner),
    db: Session = Depends(get_db),
):
    return EquipmentService.deactivate_equipment(db, id, current_user)


@router.post("/{id}/rent", response_model=EquipmentOrderResponse)
def request_equipment_rental(
    id: int,
    payload: EquipmentRentalRequestCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return EquipmentService.submit_rental_request(db, id, current_user, payload)


@router.post("/{id}/purchase", response_model=EquipmentOrderResponse)
def request_equipment_purchase(
    id: int,
    payload: EquipmentPurchaseRequestCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return EquipmentService.submit_purchase_request(db, id, current_user, payload)


@router.get("/{id}/maintenance", response_model=List[EquipmentMaintenanceResponse])
def list_equipment_maintenance(
    id: int,
    current_user: User = Depends(require_equipment_owner),
    db: Session = Depends(get_db),
):
    return EquipmentService.list_maintenance_logs(db, id, current_user)


@router.post("/{id}/maintenance", response_model=EquipmentMaintenanceResponse)
def add_equipment_maintenance(
    id: int,
    payload: EquipmentMaintenanceCreate,
    current_user: User = Depends(require_equipment_owner),
    db: Session = Depends(get_db),
):
    return EquipmentService.add_maintenance_log(db, id, current_user, payload)
