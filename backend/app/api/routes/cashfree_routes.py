"""Cashfree Payment Gateway API Routes (Equipment Buy Now, Crop Auction Payments, Webhooks, Refunds, Easy Split)."""

from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import desc, or_
from sqlalchemy.orm import Session

from app.core.permissions import get_current_user, require_admin, require_buyer, require_equipment_owner, require_farmer
from app.db.database import get_db
from app.models.models import (
    CashfreeVendor,
    EquipmentOrder,
    PaymentRecord,
    PaymentRefund,
    PaymentWebhookEvent,
    Transaction,
    User,
)
from app.schemas.schemas import (
    CashfreeCheckoutSessionResponse,
    CashfreeGatewayStatusResponse,
    CashfreeVendorOnboardRequest,
    CashfreeVendorResponse,
    CashfreeVerifyRequest,
    CropAuctionPayPreviewResponse,
    CropBuyNowCreate,
    CropBuyPreviewResponse,
    EquipmentBuyNowCreate,
    EquipmentBuyPreviewResponse,
    EquipmentOrderResponse,
    FarmerIncomingOrderResponse,
    FarmerOrderUpdateStatusRequest,
    PaymentRecordResponse,
    PaymentRefundCreateRequest,
    PaymentRefundResponse,
    TransactionResponse,
)
from app.services.bidding_service import serialize_transaction
from app.services.equipment_service import serialize_booking
from app.services.payment_service import PaymentGatewayService, serialize_payment

router = APIRouter(prefix="/payments", tags=["Cashfree Payments & Easy Split"])


@router.get("/cashfree/status", response_model=CashfreeGatewayStatusResponse)
def get_cashfree_status():
    """Return non-secret Cashfree gateway & Easy Split activation status."""
    return PaymentGatewayService.get_gateway_status()


@router.get("/my", response_model=List[PaymentRecordResponse])
def list_my_payments(
    payment_type: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List verified payments where the current user is either payer or seller."""
    q = db.query(PaymentRecord)
    if current_user.role.upper() != "ADMIN":
        q = q.filter(
            or_(
                PaymentRecord.payer_user_id == current_user.id,
                PaymentRecord.seller_user_id == current_user.id,
            )
        )
    if payment_type and payment_type.upper() != "ALL":
        q = q.filter(PaymentRecord.payment_type == payment_type.upper())
    rows = q.order_by(desc(PaymentRecord.created_at)).all()
    return [serialize_payment(p) for p in rows]


@router.get("/seller/crop-orders", response_model=List[TransactionResponse])
def list_farmer_crop_sale_orders(
    current_user: User = Depends(require_farmer),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(Transaction)
        .filter(Transaction.farmer_id == current_user.id)
        .order_by(desc(Transaction.created_at))
        .all()
    )
    return [TransactionResponse(**serialize_transaction(t)) for t in rows]


@router.get("/seller/equipment-orders", response_model=List[EquipmentOrderResponse])
def list_owner_equipment_sale_orders(
    current_user: User = Depends(require_equipment_owner),
    db: Session = Depends(get_db),
):
    q = db.query(EquipmentOrder).filter(EquipmentOrder.order_type == "PURCHASE")
    if current_user.role.upper() != "ADMIN":
        q = q.filter(EquipmentOrder.owner_id == current_user.id)
    rows = q.order_by(desc(EquipmentOrder.created_at)).all()
    return [EquipmentOrderResponse(**serialize_booking(o)) for o in rows]


# ------------------------------------------------------------------
# WORKFLOW 1: EQUIPMENT BUY NOW
# ------------------------------------------------------------------
@router.post("/equipment/{product_id}/preview", response_model=EquipmentBuyPreviewResponse)
def preview_equipment_purchase_route(
    product_id: int,
    quantity: int = 1,
    points_to_redeem: int = 0,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return PaymentGatewayService.preview_equipment_purchase(
        db, product_id, current_user, quantity=quantity, points_to_redeem=points_to_redeem
    )


@router.post("/equipment/{product_id}/buy-now", response_model=CashfreeCheckoutSessionResponse)
def initiate_equipment_buy_now_route(
    product_id: int,
    payload: EquipmentBuyNowCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return PaymentGatewayService.initiate_equipment_buy_now(
        db,
        product_id,
        current_user,
        quantity=payload.quantity,
        points_to_redeem=payload.points_to_redeem,
        shipping_address=payload.shipping_address,
        notes=payload.notes,
    )


@router.post("/equipment/orders/{order_id}/retry", response_model=CashfreeCheckoutSessionResponse)
def retry_equipment_payment_route(
    order_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return PaymentGatewayService.retry_equipment_payment(db, order_id, current_user)


# ------------------------------------------------------------------
# WORKFLOW 2: CROP AUCTION ACCEPTED-BID PAYMENT
# ------------------------------------------------------------------
@router.get("/auction/{transaction_id}/preview", response_model=CropAuctionPayPreviewResponse)
def preview_crop_auction_payment_route(
    transaction_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return PaymentGatewayService.preview_crop_auction_payment(db, transaction_id, current_user)


@router.post("/auction/{transaction_id}/initiate", response_model=CashfreeCheckoutSessionResponse)
def initiate_crop_auction_payment_route(
    transaction_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return PaymentGatewayService.initiate_crop_auction_payment(db, transaction_id, current_user)


@router.post("/bids/{bid_id}/initiate", response_model=CashfreeCheckoutSessionResponse)
def initiate_bid_payment_route(
    bid_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return PaymentGatewayService.initiate_bid_payment_guard(db, bid_id, current_user)


# ------------------------------------------------------------------
# WORKFLOW 3: BUYER DIRECT CROP PURCHASE VIA CASHFREE
# ------------------------------------------------------------------
@router.post("/crops/{listing_id}/preview", response_model=CropBuyPreviewResponse)
def preview_direct_crop_purchase_route(
    listing_id: int,
    quantity: float = 1.0,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return PaymentGatewayService.preview_direct_crop_purchase(
        db, listing_id, current_user, quantity=quantity
    )


@router.post("/crops/{listing_id}/buy-now", response_model=CashfreeCheckoutSessionResponse)
def initiate_direct_crop_buy_now_route(
    listing_id: int,
    payload: CropBuyNowCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return PaymentGatewayService.initiate_direct_crop_purchase(
        db,
        listing_id,
        current_user,
        quantity=payload.quantity,
        shipping_address=payload.shipping_address,
        notes=payload.notes,
    )


# ------------------------------------------------------------------
# FARMER INCOMING ORDERS & BUYER PURCHASES
# ------------------------------------------------------------------
@router.get("/farmer/incoming-orders", response_model=List[FarmerIncomingOrderResponse])
def get_farmer_incoming_orders(
    current_user: User = Depends(require_farmer),
    db: Session = Depends(get_db),
):
    return PaymentGatewayService.list_farmer_incoming_orders(db, current_user)


@router.post("/farmer/orders/{order_id}/status", response_model=TransactionResponse)
def update_farmer_order_status(
    order_id: int,
    payload: FarmerOrderUpdateStatusRequest,
    current_user: User = Depends(require_farmer),
    db: Session = Depends(get_db),
):
    status_to_use = payload.delivery_status or payload.status or "PREPARING"
    return PaymentGatewayService.update_farmer_order_status(
        db, order_id, current_user, delivery_status=status_to_use, notes=payload.notes
    )


@router.get("/buyer/purchases", response_model=List[TransactionResponse])
def get_buyer_purchases(
    current_user: User = Depends(require_buyer),
    db: Session = Depends(get_db),
):
    return PaymentGatewayService.list_buyer_purchases(db, current_user)


# ------------------------------------------------------------------
# SERVER VERIFICATION & CRYPTOGRAPHIC WEBHOOK
# ------------------------------------------------------------------
@router.post("/verify", response_model=PaymentRecordResponse)
def verify_cashfree_payment_route(
    payload: CashfreeVerifyRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return PaymentGatewayService.verify_payment_status(db, payload.cashfree_order_id, current_user)


@router.post("/cashfree/webhook")
async def cashfree_webhook_receiver(
    request: Request,
    db: Session = Depends(get_db),
):
    raw_body = await request.body()
    signature = request.headers.get("x-webhook-signature")
    timestamp = request.headers.get("x-webhook-timestamp")
    return PaymentGatewayService.process_webhook(db, raw_body, signature, timestamp)


# ------------------------------------------------------------------
# REFUNDS, EASY SPLIT VENDORS & ADMIN MONITORING
# ------------------------------------------------------------------
@router.post("/{payment_id}/refund", response_model=PaymentRefundResponse)
def create_refund_route(
    payment_id: int,
    payload: PaymentRefundCreateRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return PaymentGatewayService.create_refund(
        db,
        payment_id,
        current_user,
        refund_amount=payload.refund_amount,
        reason=payload.reason,
    )


@router.post("/vendors/onboard", response_model=CashfreeVendorResponse)
def onboard_vendor_route(
    payload: CashfreeVendorOnboardRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return PaymentGatewayService.onboard_seller_vendor(db, current_user, payload)


@router.get("/vendors/me", response_model=Optional[CashfreeVendorResponse])
def get_my_vendor_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return db.query(CashfreeVendor).filter(CashfreeVendor.user_id == current_user.id).first()


@router.get("/admin/overview")
def get_admin_payments_overview(
    search: Optional[str] = None,
    payment_status: Optional[str] = None,
    payment_type: Optional[str] = None,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    pq = db.query(PaymentRecord)
    if payment_status and payment_status.upper() != "ALL":
        pq = pq.filter(PaymentRecord.payment_status == payment_status.upper())
    if payment_type and payment_type.upper() != "ALL":
        pq = pq.filter(PaymentRecord.payment_type == payment_type.upper())
    payments = pq.order_by(desc(PaymentRecord.created_at)).limit(200).all()
    if search and search.strip():
        term = search.strip().lower()
        payments = [
            p for p in payments
            if term in (p.cashfree_order_id or "").lower()
            or term in (p.cf_payment_id or "").lower()
            or term in (p.payer.name.lower() if p.payer else "")
            or term in (p.seller.name.lower() if p.seller else "")
            or (p.crop_transaction and term in (p.crop_transaction.order_number or "").lower())
        ]
    refunds = db.query(PaymentRefund).order_by(desc(PaymentRefund.created_at)).limit(50).all()
    vendors = db.query(CashfreeVendor).order_by(desc(CashfreeVendor.created_at)).limit(100).all()
    webhooks = db.query(PaymentWebhookEvent).order_by(desc(PaymentWebhookEvent.received_at)).limit(50).all()

    return {
        "gateway_status": PaymentGatewayService.get_gateway_status(),
        "payments": [serialize_payment(p) for p in payments],
        "failed_payments": [serialize_payment(p) for p in payments if p.payment_status in ("FAILED", "EXPIRED", "CANCELLED")],
        "refunds": [
            {
                "id": r.id,
                "payment_id": r.payment_id,
                "refund_id": r.refund_id,
                "cf_refund_id": r.cf_refund_id,
                "refund_amount": float(r.refund_amount),
                "currency": r.currency,
                "reason": r.reason,
                "refund_status": r.refund_status,
                "status_description": r.status_description,
                "created_at": r.created_at,
            }
            for r in refunds
        ],
        "vendors": [
            {
                "id": v.id,
                "user_id": v.user_id,
                "seller_role": v.seller_role,
                "vendor_id": v.vendor_id,
                "name": v.name,
                "email": v.email,
                "phone": v.phone,
                "account_holder_name": v.account_holder_name,
                "bank_account_last4": v.bank_account_last4,
                "ifsc_code": v.ifsc_code,
                "upi_vpa": v.upi_vpa,
                "business_type": v.business_type,
                "pan_masked": v.pan_masked,
                "gst_number": v.gst_number,
                "easy_split_status": v.easy_split_status,
                "kyc_status": v.kyc_status,
                "error_detail": v.error_detail,
                "last_synced_at": v.last_synced_at,
                "created_at": v.created_at,
            }
            for v in vendors
        ],
        "webhook_logs": [
            {
                "id": w.id,
                "event_type": w.event_type,
                "cashfree_order_id": w.cashfree_order_id,
                "signature_valid": bool(w.signature_valid),
                "processing_status": w.processing_status,
                "error_detail": w.error_detail,
                "received_at": w.received_at,
            }
            for w in webhooks
        ],
    }
