from typing import List
from fastapi import APIRouter, Body, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.permissions import get_current_user
from app.db.database import get_db
from app.models.models import EquipmentOrder, EquipmentProduct, Notification, User
from app.schemas.schemas import (
    EquipmentOrderCreate,
    EquipmentOrderResponse,
    OrderCancelRequest,
    OrderConfirmRequest,
    OrderHandoverConfirmRequest,
    OrderPickupScheduleRequest,
    OrderRescheduleRequest,
    TransactionResponse,
)
from app.services.bidding_service import serialize_transaction
from app.services.equipment_service import serialize_booking
from app.services.order_service import OrderLifecycleService
from app.services.rewards_service import RewardsService

router = APIRouter(prefix="/orders", tags=["Equipment Orders & Crop Trade Orders Lifecycle"])


@router.post("", response_model=EquipmentOrderResponse)
def place_equipment_order(
    req: EquipmentOrderCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    product = db.query(EquipmentProduct).filter(EquipmentProduct.id == req.product_id).first()
    if not product or not product.is_active:
        raise HTTPException(status_code=404, detail="Product not found or inactive")
    if (product.listing_mode or "SALE").upper() == "RENT":
        raise HTTPException(status_code=400, detail="This equipment is listed for rent only. Submit a rental request instead.")
    if product.stock_quantity is not None and product.stock_quantity < req.quantity:
        raise HTTPException(status_code=409, detail=f"Only {product.stock_quantity} unit(s) available.")

    base_sale = float(product.selling_price if product.selling_price is not None else product.price)
    unit_price = round(base_sale * (1 - (product.discount_percentage or 0.0) / 100), 2)
    delivery = float(product.delivery_charge or 0.0)
    total_price = round(unit_price * req.quantity + delivery, 2)

    points_to_use = req.points_to_redeem
    max_redeemable = (product.reward_points_accepted or 0) * req.quantity
    if points_to_use > max_redeemable:
        points_to_use = max_redeemable

    if points_to_use > 0:
        if current_user.role != "FARMER":
            raise HTTPException(status_code=400, detail="Reward points redemption is exclusive to registered farmers")

        user_balance = RewardsService.get_farmer_balance(db, current_user.id)
        if points_to_use > user_balance:
            raise HTTPException(
                status_code=400,
                detail=f"Insufficient reward points. Available: {user_balance}, Requested: {points_to_use}",
            )

        RewardsService.redeem_points(
            db=db,
            farmer_id=current_user.id,
            points_to_redeem=points_to_use,
            reference_id=f"order_{product.id}",
            description=f"Redeemed for discount on {product.name}",
        )

    cash_to_pay = max(0.0, round(total_price - points_to_use, 2))

    order = EquipmentOrder(
        user_id=current_user.id,
        owner_id=product.owner_id,
        product_id=product.id,
        order_type="PURCHASE",
        quantity=req.quantity,
        delivery_charge=delivery,
        total_price=total_price,
        reward_points_used=points_to_use,
        cash_amount=cash_to_pay,
        order_status="Requested",
        booking_status="REQUESTED",
        payment_status="UNPAID (Payment on Handover / Manual)",
        is_demo_payment=False,
        shipping_address=req.shipping_address,
    )
    db.add(order)

    note = Notification(
        user_id=current_user.id,
        title="Equipment Purchase Request Submitted",
        message=f"Request for {req.quantity}x {product.name} sent to owner. Payable on handover: ₹{cash_to_pay:,.2f} (with {points_to_use} points redeemed).",
        notification_type="SYSTEM",
        link="/equipment",
    )
    db.add(note)
    if product.owner_id:
        db.add(
            Notification(
                user_id=product.owner_id,
                title="New Equipment Purchase Request",
                message=f"{current_user.name} requested {req.quantity}x {product.name} (₹{cash_to_pay:,.2f}).",
                notification_type="EQUIPMENT_REQUEST",
                link="/equipment/owner",
            )
        )

    db.commit()
    db.refresh(order)
    return EquipmentOrderResponse(**serialize_booking(order))


@router.get("", response_model=List[EquipmentOrderResponse])
def get_user_orders(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    orders = (
        db.query(EquipmentOrder)
        .filter(EquipmentOrder.user_id == current_user.id)
        .order_by(EquipmentOrder.created_at.desc())
        .all()
    )
    return [EquipmentOrderResponse(**serialize_booking(o)) for o in orders]


# ----------------- CROP TRADE ORDER LIFECYCLE ENDPOINTS -----------------
@router.post("/{id}/confirm", response_model=TransactionResponse)
def confirm_trade_order(
    id: int,
    req: OrderConfirmRequest = Body(default_factory=OrderConfirmRequest),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tx = OrderLifecycleService.confirm_order_by_buyer(
        db=db,
        transaction_id=id,
        buyer_id=current_user.id,
        pickup_date=req.pickup_date,
        transport_arrangement=req.transport_arrangement,
        notes=req.notes,
    )
    return TransactionResponse(**serialize_transaction(tx))


@router.post("/{id}/request-pickup-change", response_model=TransactionResponse)
def request_trade_order_pickup_change(
    id: int,
    req: OrderRescheduleRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tx = OrderLifecycleService.request_pickup_change(
        db=db,
        transaction_id=id,
        buyer_id=current_user.id,
        requested_pickup_date=req.requested_pickup_date,
        reason=req.reason,
    )
    return TransactionResponse(**serialize_transaction(tx))


@router.post("/{id}/schedule-pickup", response_model=TransactionResponse)
def schedule_trade_order_pickup(
    id: int,
    req: OrderPickupScheduleRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tx = OrderLifecycleService.schedule_pickup(
        db=db,
        transaction_id=id,
        actor_user=current_user,
        pickup_scheduled_at=req.pickup_scheduled_at,
        pickup_location=req.pickup_location,
        transport_arrangement=req.transport_arrangement,
    )
    return TransactionResponse(**serialize_transaction(tx))


@router.post("/{id}/confirm-handover", response_model=TransactionResponse)
def confirm_trade_order_handover(
    id: int,
    req: OrderHandoverConfirmRequest = Body(default_factory=OrderHandoverConfirmRequest),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tx = OrderLifecycleService.confirm_handover(
        db=db,
        transaction_id=id,
        actor_user=current_user,
        otp_code=req.otp_code,
        notes=req.notes,
    )
    return TransactionResponse(**serialize_transaction(tx))


@router.post("/{id}/confirm-delivery", response_model=TransactionResponse)
def confirm_trade_order_delivery(
    id: int,
    req: OrderHandoverConfirmRequest = Body(default_factory=OrderHandoverConfirmRequest),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tx = OrderLifecycleService.confirm_delivery(
        db=db,
        transaction_id=id,
        actor_user=current_user,
        notes=req.notes,
    )
    return TransactionResponse(**serialize_transaction(tx))


@router.post("/{id}/cancel", response_model=TransactionResponse)
def cancel_trade_order(
    id: int,
    req: OrderCancelRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tx = OrderLifecycleService.cancel_order(
        db=db,
        transaction_id=id,
        actor_user=current_user,
        reason=req.reason,
        is_timeout=False,
    )
    return TransactionResponse(**serialize_transaction(tx))
