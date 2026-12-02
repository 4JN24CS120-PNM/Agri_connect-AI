"""Unified Payment Gateway Service orchestrating Cashfree PG across Equipment Purchases & Crop Auctions.

STRICT RULES:
- Zero fake payment successes, zero mock approvals, zero simulated webhook shortcuts.
- All prices, fees, and seller commissions calculated strictly on the backend.
- Atomic DB transactions protect equipment stock & crop bid/order ownership.
- Easy Split splits/vendors are attached ONLY when verified ACTIVE on Cashfree account.
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

from fastapi import HTTPException, status
from sqlalchemy import desc, func
from sqlalchemy.orm import Session, object_session

from app.models.models import (
    Bid,
    CashfreeVendor,
    CropListing,
    EquipmentOrder,
    EquipmentProduct,
    Invoice,
    Notification,
    PaymentRecord,
    PaymentRefund,
    PaymentWebhookEvent,
    Transaction,
    User,
)
from app.services.cashfree_service import (
    CashfreeAPIError,
    CashfreeConfigError,
    CashfreeService,
    get_cashfree_runtime_config,
)
from app.services.bidding_service import serialize_transaction
from app.services.equipment_service import EquipmentService
from app.services.order_service import _sync_transaction_completion
from app.services.rewards_service import RewardsService

logger = logging.getLogger(__name__)

# Active checkout reservation window before unpaid equipment purchase reservations expire cleanly
CHECKOUT_RESERVATION_MINUTES = 20


def _sanitize_phone(raw_phone: Optional[str]) -> str:
    digits = re.sub(r"\D", "", raw_phone or "")
    if len(digits) > 10:
        digits = digits[-10:]
    if len(digits) != 10:
        raise HTTPException(
            status_code=400,
            detail="A valid 10-digit mobile number on your AgriConnect profile is required for Cashfree checkout.",
        )
    return digits


def _sanitize_email(raw_email: Optional[str], user_id: int) -> str:
    email = (raw_email or "").strip()
    if email and "@" in email and "." in email.split("@")[-1]:
        return email
    return f"user{user_id}@agriconnect.local"


def _compute_commission_split(
    total_amount: float,
    commission_percent: float,
) -> Tuple[float, float]:
    pct = max(0.0, min(50.0, float(commission_percent or 0.0)))
    commission_amt = round(total_amount * (pct / 100.0), 2)
    seller_share = round(max(0.0, total_amount - commission_amt), 2)
    return commission_amt, seller_share


def _mask_account(acct_no: str) -> str:
    clean = re.sub(r"\s+", "", acct_no or "")
    return clean[-4:] if len(clean) >= 4 else clean


def _mask_pan(pan: Optional[str]) -> Optional[str]:
    if not pan:
        return None
    p = pan.strip().upper()
    if len(p) >= 6:
        return f"{p[:2]}****{p[-4:]}"
    return "****"


def _serialize_payment_invoice_meta(p: PaymentRecord) -> Dict[str, Any]:
    sess = object_session(p)
    st = (p.payment_status or "").upper()
    verified_paid = st in ("PAID", "PARTIALLY_REFUNDED", "REFUNDED") or (st == "REFUND_PENDING" and p.verified_at is not None)
    if sess is None or not verified_paid:
        return {"invoice_id": None, "invoice_number": None, "invoice_status": None, "invoice": None}
    inv = sess.query(Invoice).filter(Invoice.payment_id == p.id).first()
    if not inv:
        try:
            from app.services.invoice_service import InvoiceService
            inv = InvoiceService.ensure_invoice_for_payment(sess, p)
        except Exception:
            inv = None
    if not inv:
        return {"invoice_id": None, "invoice_number": None, "invoice_status": None, "invoice": None}
    return {
        "invoice_id": inv.id,
        "invoice_number": inv.invoice_number,
        "invoice_status": inv.invoice_status,
        "invoice": {
            "id": inv.id,
            "invoice_number": inv.invoice_number,
            "invoice_status": inv.invoice_status,
            "version": int(inv.version or 1),
            "issued_at": inv.issued_at,
        },
    }


def serialize_payment(p: PaymentRecord) -> Dict[str, Any]:
    item_summary = None
    if p.equipment_order and p.equipment_order.product:
        item_summary = f"{p.equipment_order.quantity}x {p.equipment_order.product.name} (Equipment Order #{p.equipment_order.id})"
    elif p.crop_transaction and p.crop_transaction.listing:
        item_summary = (
            f"{p.crop_transaction.quantity} {p.crop_transaction.unit} "
            f"{p.crop_transaction.listing.crop_name} ({p.crop_transaction.order_number})"
        )

    return {
        "id": p.id,
        "internal_payment_ref": p.internal_payment_ref,
        "payment_type": p.payment_type,
        "equipment_order_id": p.equipment_order_id,
        "crop_transaction_id": p.crop_transaction_id,
        "payer_user_id": p.payer_user_id,
        "payer_name": p.payer.name if p.payer else None,
        "seller_user_id": p.seller_user_id,
        "seller_name": p.seller.name if p.seller else None,
        "item_summary": item_summary,
        "base_amount": float(p.base_amount or 0.0),
        "delivery_charge": float(p.delivery_charge or 0.0),
        "platform_charge": float(p.platform_charge or 0.0),
        "discount_amount": float(p.discount_amount or 0.0),
        "total_amount": float(p.total_amount or 0.0),
        "currency": p.currency or "INR",
        "platform_commission_percent": float(p.platform_commission_percent or 0.0),
        "platform_commission_amount": float(p.platform_commission_amount or 0.0),
        "seller_share_amount": float(p.seller_share_amount or 0.0),
        "cashfree_order_id": p.cashfree_order_id,
        "cf_order_id": p.cf_order_id,
        "cf_payment_id": p.cf_payment_id,
        "payment_method": p.payment_method,
        "payment_group": p.payment_group,
        "cashfree_env": p.cashfree_env or "SANDBOX",
        "payment_status": p.payment_status,
        "easy_split_applied": bool(p.easy_split_applied),
        "settlement_status": p.settlement_status or "NOT_ENABLED",
        "settlement_utr": p.settlement_utr,
        "settlement_note": p.settlement_note,
        "failure_reason": p.failure_reason,
        "verified_at": p.verified_at,
        "created_at": p.created_at,
        "updated_at": p.updated_at,
        **(_serialize_payment_invoice_meta(p)),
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
            for r in (p.refunds or [])
        ],
    }


def _check_seller_split_capability(
    db: Session,
    seller_id: Optional[int],
    seller_share: float,
) -> Tuple[Optional[CashfreeVendor], Optional[List[Dict[str, Any]]], bool, str, str]:
    """Check whether Cashfree Easy Split is truly active AND seller has an ACTIVE vendor record.

    Returns (vendor_row, order_splits_payload, easy_split_applied, settlement_status, settlement_note).
    Never invents fake splits when Easy Split is unavailable.
    """
    vendor = None
    if seller_id:
        vendor = db.query(CashfreeVendor).filter(CashfreeVendor.user_id == seller_id).first()

    es_info = CashfreeService.check_easy_split_status()
    if not es_info["enabled"]:
        return (
            vendor,
            None,
            False,
            "NOT_ENABLED",
            f"{es_info['message']} Payment collected on primary merchant account.",
        )

    if not vendor or vendor.easy_split_status != "ACTIVE":
        return (
            vendor,
            None,
            False,
            "VENDOR_NOT_ONBOARDED",
            "Easy Split is active on Cashfree, but the seller has not completed ACTIVE vendor onboarding yet.",
        )

    splits = [
        {
            "vendor_id": vendor.vendor_id,
            "amount": round(float(seller_share), 2),
        }
    ]
    return (
        vendor,
        splits,
        True,
        "PENDING",
        f"Scheduled via Cashfree Easy Split to vendor {vendor.vendor_id}.",
    )


def _active_unpaid_equipment_reserved_qty(db: Session, product_id: int, exclude_order_id: Optional[int] = None) -> int:
    """Count units currently held in active (non-expired, non-failed) Cashfree buy-now sessions."""
    cutoff = datetime.now(timezone.utc) - timedelta(minutes=CHECKOUT_RESERVATION_MINUTES)
    q = (
        db.query(EquipmentOrder, PaymentRecord)
        .join(PaymentRecord, PaymentRecord.equipment_order_id == EquipmentOrder.id)
        .filter(
            EquipmentOrder.product_id == product_id,
            EquipmentOrder.order_type == "PURCHASE",
            EquipmentOrder.booking_status == "PAYMENT_PENDING",
            PaymentRecord.payment_status.in_(["CREATED", "PENDING"]),
            PaymentRecord.created_at >= cutoff,
        )
    )
    if exclude_order_id:
        q = q.filter(EquipmentOrder.id != exclude_order_id)
    total_reserved = 0
    for o, _ in q.all():
        total_reserved += int(o.quantity or 1)
    return total_reserved


class PaymentGatewayService:
    @staticmethod
    def get_gateway_status() -> Dict[str, Any]:
        cfg = get_cashfree_runtime_config()
        es = CashfreeService.check_easy_split_status()
        return {
            "configured": cfg["configured"],
            "environment": cfg["env"],
            "api_version": cfg["api_version"],
            "base_url": cfg["base_url"],
            "easy_split_enabled": es["enabled"],
            "easy_split_status": es["status"],
            "easy_split_message": es["message"],
            "platform_commission_percent": cfg["platform_commission_percent"],
            "buyer_platform_fee_percent": cfg["buyer_platform_fee_percent"],
        }

    # ------------------------------------------------------------------
    # WORKFLOW 1: FARMER PURCHASING EQUIPMENT (BUY NOW + RETRY)
    # ------------------------------------------------------------------
    @staticmethod
    def preview_equipment_purchase(
        db: Session,
        product_id: int,
        buyer: User,
        quantity: int = 1,
        points_to_redeem: int = 0,
    ) -> Dict[str, Any]:
        product = db.query(EquipmentProduct).filter(EquipmentProduct.id == product_id).first()
        if not product or not product.is_active:
            raise HTTPException(status_code=404, detail="Equipment listing not found or inactive.")
        if (product.listing_mode or "SALE").upper() == "RENT":
            raise HTTPException(status_code=400, detail="This equipment is listed for rent only.")
        if product.owner_id == buyer.id:
            raise HTTPException(status_code=400, detail="You cannot purchase your own equipment listing.")

        cfg = get_cashfree_runtime_config()
        base_sale = float(product.selling_price if product.selling_price is not None else product.price)
        unit_price = round(base_sale * (1.0 - float(product.discount_percentage or 0.0) / 100.0), 2)
        subtotal = round(unit_price * quantity, 2)
        delivery = float(product.delivery_charge or 0.0)
        platform_charge = round(subtotal * (cfg["buyer_platform_fee_percent"] / 100.0), 2)

        pts_used = 0
        if points_to_redeem > 0 and buyer.role == "FARMER":
            bal = RewardsService.get_farmer_balance(db, buyer.id)
            max_pts = (product.reward_points_accepted or 0) * quantity
            pts_used = min(int(points_to_redeem), int(max_pts), int(bal))

        gross = round(subtotal + delivery + platform_charge, 2)
        payable = max(1.0, round(gross - pts_used, 2)) if gross > 0 else 0.0
        comm_amt, seller_share = _compute_commission_split(payable, cfg["platform_commission_percent"])
        vendor = db.query(CashfreeVendor).filter(CashfreeVendor.user_id == product.owner_id).first() if product.owner_id else None
        es = CashfreeService.check_easy_split_status()
        owner_name = product.owner.name if product.owner else "Equipment Owner"

        return {
            "product_id": product.id,
            "product_name": product.name,
            "seller_id": product.owner_id,
            "seller_name": owner_name,
            "stock_quantity": int(product.stock_quantity or 0),
            "availability_status": product.availability_status or "AVAILABLE",
            "quantity": quantity,
            "unit_price": unit_price,
            "subtotal": subtotal,
            "delivery_charge": delivery,
            "platform_charge": platform_charge,
            "reward_points_used": pts_used,
            "payable_amount": payable,
            "currency": "INR",
            "platform_commission_percent": cfg["platform_commission_percent"],
            "estimated_seller_share": seller_share,
            "estimated_platform_commission": comm_amt,
            "easy_split_enabled": es["enabled"],
            "seller_vendor_status": vendor.easy_split_status if vendor else "NOT_ONBOARDED",
        }

    @staticmethod
    def initiate_equipment_buy_now(
        db: Session,
        product_id: int,
        buyer: User,
        *,
        quantity: int,
        points_to_redeem: int,
        shipping_address: str,
        notes: Optional[str] = None,
    ) -> Dict[str, Any]:
        cfg = get_cashfree_runtime_config()
        if not cfg["configured"]:
            raise HTTPException(
                status_code=503,
                detail="Cashfree credentials (CASHFREE_APP_ID and CASHFREE_SECRET_KEY) are not configured on the backend.",
            )

        cust_phone = _sanitize_phone(buyer.mobile)
        cust_email = _sanitize_email(buyer.email, buyer.id)

        product = EquipmentService._begin_locked_equipment_tx(db, product_id)
        if not product.is_active:
            db.rollback()
            raise HTTPException(status_code=404, detail="Equipment listing is inactive.")
        if (product.listing_mode or "SALE").upper() == "RENT":
            db.rollback()
            raise HTTPException(status_code=400, detail="This equipment is listed for rent only.")
        if product.owner_id == buyer.id:
            db.rollback()
            raise HTTPException(status_code=400, detail="Owners cannot buy their own equipment.")
        if (product.availability_status or "AVAILABLE").upper() in ("SOLD", "UNAVAILABLE", "MAINTENANCE") or int(product.stock_quantity or 0) <= 0:
            db.rollback()
            raise HTTPException(status_code=409, detail="This equipment is already sold or unavailable.")

        # Check concurrent unpaid active checkouts reserving the last available units
        active_reserved = _active_unpaid_equipment_reserved_qty(db, product.id)
        remaining_unreserved = int(product.stock_quantity or 0) - active_reserved
        if remaining_unreserved < quantity:
            db.rollback()
            raise HTTPException(
                status_code=409,
                detail="This equipment is already reserved in an active checkout or has insufficient stock.",
            )

        base_sale = float(product.selling_price if product.selling_price is not None else product.price)
        unit_price = round(base_sale * (1.0 - float(product.discount_percentage or 0.0) / 100.0), 2)
        subtotal = round(unit_price * quantity, 2)
        delivery = float(product.delivery_charge or 0.0)
        platform_charge = round(subtotal * (cfg["buyer_platform_fee_percent"] / 100.0), 2)
        total_price = round(subtotal + delivery + platform_charge, 2)

        pts_used = 0
        if points_to_redeem > 0:
            if buyer.role != "FARMER":
                db.rollback()
                raise HTTPException(status_code=400, detail="Reward points redemption is exclusive to registered farmers.")
            bal = RewardsService.get_farmer_balance(db, buyer.id)
            max_pts = (product.reward_points_accepted or 0) * quantity
            pts_used = min(int(points_to_redeem), int(max_pts), int(bal))

        payable = round(total_price - pts_used, 2)
        if payable <= 0:
            db.rollback()
            raise HTTPException(status_code=400, detail="Calculated Cashfree payable amount must be greater than ₹0.00.")

        comm_amt, seller_share = _compute_commission_split(payable, cfg["platform_commission_percent"])
        vendor, splits, es_applied, sett_status, sett_note = _check_seller_split_capability(
            db, product.owner_id, seller_share
        )

        # Create order record cleanly; flush for unique ID before calling Cashfree API
        order = EquipmentOrder(
            user_id=buyer.id,
            owner_id=product.owner_id,
            product_id=product.id,
            order_type="PURCHASE",
            quantity=quantity,
            duration_count=1,
            delivery_charge=delivery,
            platform_charge=platform_charge,
            total_price=total_price,
            reward_points_used=pts_used,
            cash_amount=payable,
            payable_amount=payable,
            payment_type="EQUIPMENT_PURCHASE",
            order_status="Payment Pending",
            booking_status="PAYMENT_PENDING",
            payment_status="PENDING",
            is_demo_payment=False,
            settlement_status=sett_status,
            seller_share_amount=seller_share,
            platform_commission_amount=comm_amt,
            shipping_address=shipping_address.strip(),
            buyer_notes=notes.strip() if notes else None,
        )
        db.add(order)
        db.flush()

        cf_order_id = f"CF_EQ_{order.id}_{uuid.uuid4().hex[:8].upper()}"
        internal_ref = f"PAY-EQ-{order.id}-{uuid.uuid4().hex[:6].upper()}"
        return_url = f"{cfg['frontend_base_url']}/payments/cashfree-return?order_id={{order_id}}&type=EQUIPMENT_PURCHASE"
        notify_url = f"{cfg['backend_public_url']}/api/payments/cashfree/webhook"

        try:
            cf_resp = CashfreeService.create_order(
                order_id=cf_order_id,
                order_amount=payable,
                customer_id=f"AGRI_USER_{buyer.id}",
                customer_name=buyer.name,
                customer_email=cust_email,
                customer_phone=cust_phone,
                return_url=return_url,
                notify_url=notify_url,
                order_note=f"Equipment Purchase: {quantity}x {product.name} (Order #{order.id})",
                order_splits=splits,
                order_tags={"payment_type": "EQUIPMENT_PURCHASE", "agri_order_id": str(order.id)},
            )
        except (CashfreeConfigError, CashfreeAPIError) as exc:
            db.rollback()
            status_code = 503 if isinstance(exc, CashfreeConfigError) else exc.status_code
            raise HTTPException(status_code=status_code, detail=str(exc))

        if pts_used > 0:
            RewardsService.redeem_points(
                db=db,
                farmer_id=buyer.id,
                points_to_redeem=pts_used,
                reference_id=f"equip_cf_{order.id}",
                description=f"Loyalty discount redeemed for Cashfree Equipment Purchase #{order.id}",
            )

        session_id = cf_resp.get("payment_session_id")
        if not session_id:
            db.rollback()
            raise HTTPException(status_code=502, detail="Cashfree did not return a valid payment_session_id.")

        order.cashfree_order_id = cf_order_id
        payment = PaymentRecord(
            internal_payment_ref=internal_ref,
            payment_type="EQUIPMENT_PURCHASE",
            equipment_order_id=order.id,
            payer_user_id=buyer.id,
            seller_user_id=product.owner_id,
            vendor_record_id=vendor.id if vendor else None,
            base_amount=subtotal,
            delivery_charge=delivery,
            platform_charge=platform_charge,
            discount_amount=float(pts_used),
            total_amount=payable,
            currency="INR",
            platform_commission_percent=cfg["platform_commission_percent"],
            platform_commission_amount=comm_amt,
            seller_share_amount=seller_share,
            cashfree_order_id=cf_order_id,
            cf_order_id=str(cf_resp.get("cf_order_id") or ""),
            payment_session_id=session_id,
            cashfree_env=cfg["env"],
            api_version=cfg["api_version"],
            payment_status="CREATED",
            easy_split_applied=es_applied,
            settlement_status=sett_status,
            settlement_note=sett_note,
        )
        db.add(payment)
        db.commit()
        db.refresh(payment)

        return {
            "payment_id": payment.id,
            "internal_payment_ref": payment.internal_payment_ref,
            "payment_type": payment.payment_type,
            "equipment_order_id": order.id,
            "crop_transaction_id": None,
            "cashfree_order_id": payment.cashfree_order_id,
            "cf_order_id": payment.cf_order_id,
            "payment_session_id": payment.payment_session_id,
            "checkout_mode": cfg["checkout_mode"],
            "return_url": return_url.replace("{order_id}", cf_order_id),
            "total_amount": payment.total_amount,
            "currency": "INR",
            "payment_status": payment.payment_status,
            "easy_split_applied": payment.easy_split_applied,
            "settlement_status": payment.settlement_status,
            "settlement_note": payment.settlement_note,
            "reused_existing_session": False,
        }

    @staticmethod
    def retry_equipment_payment(db: Session, order_id: int, buyer: User) -> Dict[str, Any]:
        """Retry payment on an existing failed/pending EquipmentOrder without creating a duplicate EquipmentOrder."""
        cfg = get_cashfree_runtime_config()
        if not cfg["configured"]:
            raise HTTPException(
                status_code=503,
                detail="Cashfree credentials (CASHFREE_APP_ID and CASHFREE_SECRET_KEY) are not configured on the backend.",
            )

        order = db.query(EquipmentOrder).filter(EquipmentOrder.id == order_id).first()
        if not order:
            raise HTTPException(status_code=404, detail="Equipment order not found.")
        if order.user_id != buyer.id and buyer.role.upper() != "ADMIN":
            raise HTTPException(status_code=403, detail="Only the buyer of this equipment order can retry payment.")
        if (order.order_type or "PURCHASE").upper() != "PURCHASE":
            raise HTTPException(status_code=400, detail="Only equipment purchase orders support Buy Now retry checkout.")
        if order.payment_status == "PAID" or order.booking_status in ("PAYMENT_CONFIRMED", "COMPLETED"):
            raise HTTPException(status_code=409, detail="Duplicate payment prevented: this order is already paid.")
        if order.booking_status in ("REJECTED", "CANCELLED"):
            raise HTTPException(status_code=400, detail=f"Cannot pay for a {order.booking_status.lower()} order.")

        # Check latest existing PaymentRecord on this same EquipmentOrder
        latest_payment = (
            db.query(PaymentRecord)
            .filter(PaymentRecord.equipment_order_id == order.id)
            .order_by(desc(PaymentRecord.created_at))
            .first()
        )
        if latest_payment and latest_payment.payment_status in ("CREATED", "PENDING"):
            try:
                cf_ord = CashfreeService.fetch_order(latest_payment.cashfree_order_id)
                cf_st = str(cf_ord.get("order_status") or "").upper()
                if cf_st == "PAID":
                    PaymentGatewayService.verify_payment_status(db, latest_payment.cashfree_order_id, buyer)
                    raise HTTPException(status_code=409, detail="Order payment already succeeded on Cashfree.")
                if cf_st == "ACTIVE" and latest_payment.payment_session_id:
                    return {
                        "payment_id": latest_payment.id,
                        "internal_payment_ref": latest_payment.internal_payment_ref,
                        "payment_type": latest_payment.payment_type,
                        "equipment_order_id": order.id,
                        "crop_transaction_id": None,
                        "cashfree_order_id": latest_payment.cashfree_order_id,
                        "cf_order_id": latest_payment.cf_order_id,
                        "payment_session_id": latest_payment.payment_session_id,
                        "checkout_mode": cfg["checkout_mode"],
                        "return_url": f"{cfg['frontend_base_url']}/payments/cashfree-return?order_id={latest_payment.cashfree_order_id}&type=EQUIPMENT_PURCHASE",
                        "total_amount": latest_payment.total_amount,
                        "currency": "INR",
                        "payment_status": latest_payment.payment_status,
                        "easy_split_applied": latest_payment.easy_split_applied,
                        "settlement_status": latest_payment.settlement_status,
                        "settlement_note": latest_payment.settlement_note,
                        "reused_existing_session": True,
                    }
                latest_payment.payment_status = "EXPIRED" if cf_st == "EXPIRED" else "FAILED"
                latest_payment.updated_at = datetime.now(timezone.utc)
                db.commit()
            except CashfreeAPIError:
                pass

        product = EquipmentService._begin_locked_equipment_tx(db, order.product_id)
        order = db.query(EquipmentOrder).filter(EquipmentOrder.id == order_id).first()
        if not product.is_active or (product.availability_status or "AVAILABLE").upper() in ("SOLD", "UNAVAILABLE") or int(product.stock_quantity or 0) < int(order.quantity or 1):
            db.rollback()
            raise HTTPException(status_code=409, detail="Equipment is no longer available for purchase.")

        reserved_by_others = _active_unpaid_equipment_reserved_qty(db, product.id, exclude_order_id=order.id)
        if int(product.stock_quantity or 0) - reserved_by_others < int(order.quantity or 1):
            db.rollback()
            raise HTTPException(status_code=409, detail="Equipment was reserved by another farmer's active checkout.")

        cust_phone = _sanitize_phone(buyer.mobile)
        cust_email = _sanitize_email(buyer.email, buyer.id)
        payable = float(order.payable_amount if order.payable_amount is not None else order.cash_amount)
        comm_amt, seller_share = _compute_commission_split(payable, cfg["platform_commission_percent"])
        vendor, splits, es_applied, sett_status, sett_note = _check_seller_split_capability(
            db, product.owner_id, seller_share
        )

        cf_order_id = f"CF_EQ_{order.id}_{uuid.uuid4().hex[:8].upper()}"
        internal_ref = f"PAY-EQ-{order.id}-{uuid.uuid4().hex[:6].upper()}"
        return_url = f"{cfg['frontend_base_url']}/payments/cashfree-return?order_id={{order_id}}&type=EQUIPMENT_PURCHASE"
        notify_url = f"{cfg['backend_public_url']}/api/payments/cashfree/webhook"

        try:
            cf_resp = CashfreeService.create_order(
                order_id=cf_order_id,
                order_amount=payable,
                customer_id=f"AGRI_USER_{buyer.id}",
                customer_name=buyer.name,
                customer_email=cust_email,
                customer_phone=cust_phone,
                return_url=return_url,
                notify_url=notify_url,
                order_note=f"Retry Equipment Purchase: {order.quantity}x {product.name} (Order #{order.id})",
                order_splits=splits,
                order_tags={"payment_type": "EQUIPMENT_PURCHASE", "agri_order_id": str(order.id)},
            )
        except (CashfreeConfigError, CashfreeAPIError) as exc:
            db.rollback()
            status_code = 503 if isinstance(exc, CashfreeConfigError) else exc.status_code
            raise HTTPException(status_code=status_code, detail=str(exc))

        session_id = cf_resp.get("payment_session_id")
        if not session_id:
            db.rollback()
            raise HTTPException(status_code=502, detail="Cashfree did not return a valid payment_session_id.")

        order.booking_status = "PAYMENT_PENDING"
        order.order_status = "Payment Pending"
        order.payment_status = "PENDING"
        order.cashfree_order_id = cf_order_id
        order.updated_at = datetime.now(timezone.utc)

        payment = PaymentRecord(
            internal_payment_ref=internal_ref,
            payment_type="EQUIPMENT_PURCHASE",
            equipment_order_id=order.id,
            payer_user_id=buyer.id,
            seller_user_id=product.owner_id,
            vendor_record_id=vendor.id if vendor else None,
            base_amount=max(0.0, float(order.total_price) - float(order.delivery_charge or 0.0) - float(order.platform_charge or 0.0)),
            delivery_charge=float(order.delivery_charge or 0.0),
            platform_charge=float(order.platform_charge or 0.0),
            discount_amount=float(order.reward_points_used or 0),
            total_amount=payable,
            currency="INR",
            platform_commission_percent=cfg["platform_commission_percent"],
            platform_commission_amount=comm_amt,
            seller_share_amount=seller_share,
            cashfree_order_id=cf_order_id,
            cf_order_id=str(cf_resp.get("cf_order_id") or ""),
            payment_session_id=session_id,
            cashfree_env=cfg["env"],
            api_version=cfg["api_version"],
            payment_status="CREATED",
            easy_split_applied=es_applied,
            settlement_status=sett_status,
            settlement_note=sett_note,
        )
        db.add(payment)
        db.commit()
        db.refresh(payment)

        return {
            "payment_id": payment.id,
            "internal_payment_ref": payment.internal_payment_ref,
            "payment_type": payment.payment_type,
            "equipment_order_id": order.id,
            "crop_transaction_id": None,
            "cashfree_order_id": payment.cashfree_order_id,
            "cf_order_id": payment.cf_order_id,
            "payment_session_id": payment.payment_session_id,
            "checkout_mode": cfg["checkout_mode"],
            "return_url": return_url.replace("{order_id}", cf_order_id),
            "total_amount": payment.total_amount,
            "currency": "INR",
            "payment_status": payment.payment_status,
            "easy_split_applied": payment.easy_split_applied,
            "settlement_status": payment.settlement_status,
            "settlement_note": payment.settlement_note,
            "reused_existing_session": False,
        }

    # ------------------------------------------------------------------
    # WORKFLOW 2: BUYER PAYING FOR ACCEPTED CROP AUCTION BID
    # ------------------------------------------------------------------
    @staticmethod
    def _validate_auction_transaction_for_payment(db: Session, transaction_id: int, actor: User) -> Tuple[Transaction, Bid, CropListing]:
        tx = db.query(Transaction).filter(Transaction.id == transaction_id).first()
        if not tx:
            raise HTTPException(status_code=404, detail="Auction order transaction not found.")
        if tx.buyer_id != actor.id and actor.role.upper() != "ADMIN":
            raise HTTPException(status_code=403, detail="Only the winning buyer of this accepted auction order can pay for it.")

        bid = db.query(Bid).filter(Bid.id == tx.accepted_bid_id).first()
        if not bid:
            raise HTTPException(status_code=404, detail="Accepted bid record missing for this order.")
        if bid.status != "ACCEPTED":
            raise HTTPException(
                status_code=400,
                detail=f"Cannot proceed to payment: bid status is {bid.status}. Only farmer-accepted bids can be paid.",
            )
        if tx.order_confirmation_status in ("CANCELLED", "EXPIRED") or tx.delivery_status == "CANCELLED":
            raise HTTPException(
                status_code=400,
                detail=f"Cannot pay for a {tx.order_confirmation_status or 'CANCELLED'} auction order.",
            )
        listing = db.query(CropListing).filter(CropListing.id == tx.listing_id).first()
        if not listing:
            raise HTTPException(status_code=404, detail="Crop listing not found.")
        return tx, bid, listing

    @staticmethod
    def preview_crop_auction_payment(db: Session, transaction_id: int, actor: User) -> Dict[str, Any]:
        tx, bid, listing = PaymentGatewayService._validate_auction_transaction_for_payment(db, transaction_id, actor)
        cfg = get_cashfree_runtime_config()

        crop_subtotal = round(float(tx.agreed_price) * float(tx.quantity), 2)
        delivery_charge = float(tx.delivery_charge or 0.0)
        platform_charge = (
            float(tx.platform_charge)
            if tx.platform_charge is not None
            else round(crop_subtotal * (cfg["buyer_platform_fee_percent"] / 100.0), 2)
        )
        payable = round(crop_subtotal + delivery_charge + platform_charge, 2)
        comm_amt, seller_share = _compute_commission_split(payable, cfg["platform_commission_percent"])
        vendor = db.query(CashfreeVendor).filter(CashfreeVendor.user_id == tx.farmer_id).first()
        es = CashfreeService.check_easy_split_status()
        farmer = db.query(User).filter(User.id == tx.farmer_id).first()

        return {
            "transaction_id": tx.id,
            "order_number": tx.order_number or tx.receipt_number,
            "accepted_bid_id": bid.id,
            "bid_status": bid.status,
            "crop_name": listing.crop_name,
            "variety": listing.quality,
            "farmer_id": tx.farmer_id,
            "farmer_name": farmer.name if farmer else "Farmer",
            "farmer_location": listing.location,
            "accepted_quantity": float(tx.quantity),
            "unit": tx.unit or listing.unit or "quintal",
            "accepted_bid_price": float(tx.agreed_price),
            "crop_subtotal": crop_subtotal,
            "delivery_charge": delivery_charge,
            "platform_charge": platform_charge,
            "payable_amount": payable,
            "currency": "INR",
            "payment_status": tx.payment_status,
            "platform_commission_percent": cfg["platform_commission_percent"],
            "estimated_seller_share": seller_share,
            "estimated_platform_commission": comm_amt,
            "easy_split_enabled": es["enabled"],
            "seller_vendor_status": vendor.easy_split_status if vendor else "NOT_ONBOARDED",
        }

    @staticmethod
    def initiate_bid_payment_guard(db: Session, bid_id: int, actor: User) -> Dict[str, Any]:
        """Guard endpoint: rejects payment attempts on non-accepted bids, or delegates accepted bid's transaction cleanly."""
        bid = db.query(Bid).filter(Bid.id == bid_id).first()
        if not bid:
            raise HTTPException(status_code=404, detail="Bid not found.")
        if bid.buyer_id != actor.id and actor.role.upper() != "ADMIN":
            raise HTTPException(status_code=403, detail="Only the bidder can access this bid's payment checkout.")
        if bid.status != "ACCEPTED":
            raise HTTPException(
                status_code=400,
                detail=f"Bid #{bid.id} cannot proceed to payment because status is {bid.status}. Only farmer-accepted bids can be paid.",
            )
        tx = db.query(Transaction).filter(Transaction.accepted_bid_id == bid.id).first()
        if not tx:
            raise HTTPException(status_code=404, detail="No confirmed order transaction found for accepted bid.")
        return PaymentGatewayService.initiate_crop_auction_payment(db, tx.id, actor)

    @staticmethod
    def initiate_crop_auction_payment(db: Session, transaction_id: int, actor: User) -> Dict[str, Any]:
        cfg = get_cashfree_runtime_config()
        if not cfg["configured"]:
            raise HTTPException(
                status_code=503,
                detail="Cashfree credentials (CASHFREE_APP_ID and CASHFREE_SECRET_KEY) are not configured on the backend.",
            )

        tx, bid, listing = PaymentGatewayService._validate_auction_transaction_for_payment(db, transaction_id, actor)
        if tx.payment_status in ("Paid", "Paid (Demo)", "PAID"):
            raise HTTPException(
                status_code=409,
                detail="Duplicate payment blocked: this auction order has already been paid.",
            )

        # Check existing active payment attempts for idempotency / duplicate prevention
        existing_latest = (
            db.query(PaymentRecord)
            .filter(PaymentRecord.crop_transaction_id == tx.id)
            .order_by(desc(PaymentRecord.created_at))
            .first()
        )
        if existing_latest:
            if existing_latest.payment_status == "PAID":
                raise HTTPException(status_code=409, detail="Duplicate payment blocked: order is already marked PAID.")
            if existing_latest.payment_status in ("CREATED", "PENDING"):
                try:
                    cf_ord = CashfreeService.fetch_order(existing_latest.cashfree_order_id)
                    cf_st = str(cf_ord.get("order_status") or "").upper()
                    if cf_st == "PAID":
                        PaymentGatewayService.verify_payment_status(db, existing_latest.cashfree_order_id, actor)
                        raise HTTPException(status_code=409, detail="Payment already succeeded on Cashfree.")
                    if cf_st == "ACTIVE" and existing_latest.payment_session_id:
                        return {
                            "payment_id": existing_latest.id,
                            "internal_payment_ref": existing_latest.internal_payment_ref,
                            "payment_type": existing_latest.payment_type,
                            "equipment_order_id": None,
                            "crop_transaction_id": tx.id,
                            "cashfree_order_id": existing_latest.cashfree_order_id,
                            "cf_order_id": existing_latest.cf_order_id,
                            "payment_session_id": existing_latest.payment_session_id,
                            "checkout_mode": cfg["checkout_mode"],
                            "return_url": f"{cfg['frontend_base_url']}/payments/cashfree-return?order_id={existing_latest.cashfree_order_id}&type=CROP_AUCTION_PURCHASE",
                            "total_amount": existing_latest.total_amount,
                            "currency": "INR",
                            "payment_status": existing_latest.payment_status,
                            "easy_split_applied": existing_latest.easy_split_applied,
                            "settlement_status": existing_latest.settlement_status,
                            "settlement_note": existing_latest.settlement_note,
                            "reused_existing_session": True,
                        }
                    existing_latest.payment_status = "EXPIRED" if cf_st == "EXPIRED" else "FAILED"
                    existing_latest.updated_at = datetime.now(timezone.utc)
                except CashfreeAPIError:
                    pass

        cust_phone = _sanitize_phone(actor.mobile)
        cust_email = _sanitize_email(actor.email, actor.id)

        crop_subtotal = round(float(tx.agreed_price) * float(tx.quantity), 2)
        delivery_charge = float(tx.delivery_charge or 0.0)
        platform_charge = (
            float(tx.platform_charge)
            if tx.platform_charge is not None
            else round(crop_subtotal * (cfg["buyer_platform_fee_percent"] / 100.0), 2)
        )
        payable = round(crop_subtotal + delivery_charge + platform_charge, 2)
        if payable <= 0:
            raise HTTPException(status_code=400, detail="Payable order amount must be greater than ₹0.00.")

        comm_amt, seller_share = _compute_commission_split(payable, cfg["platform_commission_percent"])
        vendor, splits, es_applied, sett_status, sett_note = _check_seller_split_capability(
            db, tx.farmer_id, seller_share
        )

        cf_order_id = f"CF_CROP_{tx.id}_{uuid.uuid4().hex[:8].upper()}"
        internal_ref = f"PAY-CROP-{tx.id}-{uuid.uuid4().hex[:6].upper()}"
        return_url = f"{cfg['frontend_base_url']}/payments/cashfree-return?order_id={{order_id}}&type=CROP_AUCTION_PURCHASE"
        notify_url = f"{cfg['backend_public_url']}/api/payments/cashfree/webhook"

        try:
            cf_resp = CashfreeService.create_order(
                order_id=cf_order_id,
                order_amount=payable,
                customer_id=f"AGRI_USER_{actor.id}",
                customer_name=actor.name,
                customer_email=cust_email,
                customer_phone=cust_phone,
                return_url=return_url,
                notify_url=notify_url,
                order_note=f"Crop Auction Order {tx.order_number or tx.receipt_number}: {tx.quantity} {tx.unit} {listing.crop_name}",
                order_splits=splits,
                order_tags={
                    "payment_type": "CROP_AUCTION_PURCHASE",
                    "crop_transaction_id": str(tx.id),
                    "accepted_bid_id": str(bid.id),
                },
            )
        except (CashfreeConfigError, CashfreeAPIError) as exc:
            status_code = 503 if isinstance(exc, CashfreeConfigError) else exc.status_code
            raise HTTPException(status_code=status_code, detail=str(exc))

        session_id = cf_resp.get("payment_session_id")
        if not session_id:
            raise HTTPException(status_code=502, detail="Cashfree did not return a valid payment_session_id.")

        tx.payment_type = "CROP_AUCTION_PURCHASE"
        tx.delivery_charge = delivery_charge
        tx.platform_charge = platform_charge
        tx.payable_amount = payable
        tx.total_amount = payable
        tx.cashfree_order_id = cf_order_id
        tx.is_demo_payment = False
        tx.settlement_status = sett_status
        tx.seller_share_amount = seller_share
        tx.platform_commission_amount = comm_amt
        tx.updated_at = datetime.now(timezone.utc)

        payment = PaymentRecord(
            internal_payment_ref=internal_ref,
            payment_type="CROP_AUCTION_PURCHASE",
            crop_transaction_id=tx.id,
            payer_user_id=actor.id,
            seller_user_id=tx.farmer_id,
            vendor_record_id=vendor.id if vendor else None,
            base_amount=crop_subtotal,
            delivery_charge=delivery_charge,
            platform_charge=platform_charge,
            discount_amount=0.0,
            total_amount=payable,
            currency="INR",
            platform_commission_percent=cfg["platform_commission_percent"],
            platform_commission_amount=comm_amt,
            seller_share_amount=seller_share,
            cashfree_order_id=cf_order_id,
            cf_order_id=str(cf_resp.get("cf_order_id") or ""),
            payment_session_id=session_id,
            cashfree_env=cfg["env"],
            api_version=cfg["api_version"],
            payment_status="CREATED",
            easy_split_applied=es_applied,
            settlement_status=sett_status,
            settlement_note=sett_note,
        )
        db.add(payment)
        db.commit()
        db.refresh(payment)

        return {
            "payment_id": payment.id,
            "internal_payment_ref": payment.internal_payment_ref,
            "payment_type": payment.payment_type,
            "equipment_order_id": None,
            "crop_transaction_id": tx.id,
            "cashfree_order_id": payment.cashfree_order_id,
            "cf_order_id": payment.cf_order_id,
            "payment_session_id": payment.payment_session_id,
            "checkout_mode": cfg["checkout_mode"],
            "return_url": return_url.replace("{order_id}", cf_order_id),
            "total_amount": payment.total_amount,
            "currency": "INR",
            "payment_status": payment.payment_status,
            "easy_split_applied": payment.easy_split_applied,
            "settlement_status": payment.settlement_status,
            "settlement_note": payment.settlement_note,
            "reused_existing_session": False,
        }

    # ------------------------------------------------------------------
    # WORKFLOW 3: BUYER DIRECT CROP PURCHASE VIA CASHFREE
    # ------------------------------------------------------------------
    @staticmethod
    def preview_direct_crop_purchase(
        db: Session,
        listing_id: int,
        buyer: User,
        quantity: float = 1.0,
    ) -> Dict[str, Any]:
        listing = db.query(CropListing).filter(CropListing.id == listing_id).first()
        if not listing:
            raise HTTPException(status_code=404, detail="Crop listing not found.")
        if listing.status not in ("OPEN", "ACTIVE", "PARTIALLY_SOLD"):
            raise HTTPException(status_code=400, detail=f"Crop listing is not open for purchase (status: {listing.status}).")
        if listing.farmer_id == buyer.id:
            raise HTTPException(status_code=400, detail="Farmers cannot purchase their own crop listings.")

        avail_stock = float(listing.remaining_quantity if listing.remaining_quantity is not None else listing.quantity or 0.0)
        qty = float(quantity or 1.0)
        if qty <= 0:
            raise HTTPException(status_code=400, detail="Purchase quantity must be greater than zero.")
        if qty > avail_stock:
            raise HTTPException(
                status_code=400,
                detail=f"Requested quantity ({qty}) exceeds currently available stock ({avail_stock} {listing.unit or 'quintal'}).",
            )

        cfg = get_cashfree_runtime_config()
        unit_price = float(getattr(listing, 'expected_price', 0.0) or 0.0)
        crop_subtotal = round(unit_price * qty, 2)
        delivery_charge = 0.0
        platform_charge = round(crop_subtotal * (cfg["buyer_platform_fee_percent"] / 100.0), 2)
        payable = round(crop_subtotal + delivery_charge + platform_charge, 2)
        comm_amt, seller_share = _compute_commission_split(payable, cfg["platform_commission_percent"])

        farmer = db.query(User).filter(User.id == listing.farmer_id).first()
        vendor = db.query(CashfreeVendor).filter(CashfreeVendor.user_id == listing.farmer_id).first()
        es = CashfreeService.check_easy_split_status()
        farmer_verified = (getattr(farmer, "verification_status", None) == "APPROVED") if farmer else False
        buyer_verified = (getattr(buyer, "verification_status", None) == "APPROVED") if buyer else False

        return {
            "listing_id": listing.id,
            "crop_name": listing.crop_name,
            "variety": listing.quality,
            "farmer_id": listing.farmer_id,
            "farmer_name": farmer.name if farmer else "Farmer",
            "farmer_location": listing.location,
            "farmer_verified": farmer_verified,
            "quantity": qty,
            "requested_quantity": qty,
            "unit": listing.unit or "quintal",
            "price_per_unit": unit_price,
            "unit_price": unit_price,
            "crop_subtotal": crop_subtotal,
            "delivery_charge": delivery_charge,
            "platform_charge": platform_charge,
            "payable_amount": payable,
            "currency": "INR",
            "available_stock": avail_stock,
            "available_quantity": avail_stock,
            "buyer_verified": buyer_verified,
            "platform_commission_percent": cfg["platform_commission_percent"],
            "estimated_seller_share": seller_share,
            "estimated_platform_commission": comm_amt,
            "easy_split_enabled": es["enabled"],
            "seller_vendor_status": vendor.easy_split_status if vendor else "NOT_ONBOARDED",
        }

    @staticmethod
    def initiate_direct_crop_purchase(
        db: Session,
        listing_id: int,
        buyer: User,
        quantity: float = 1.0,
        shipping_address: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> Dict[str, Any]:
        cfg = get_cashfree_runtime_config()
        if not cfg["configured"]:
            raise HTTPException(
                status_code=503,
                detail=f"Cashfree Payment Gateway is not configured ({cfg['reason']}).",
            )

        cust_phone = _sanitize_phone(buyer.mobile)
        cust_email = _sanitize_email(buyer.email, buyer.id)

        # Atomic query on CropListing
        listing = db.query(CropListing).with_for_update().filter(CropListing.id == listing_id).first()
        if not listing:
            db.rollback()
            raise HTTPException(status_code=404, detail="Crop listing not found.")
        if listing.status not in ("OPEN", "ACTIVE", "PARTIALLY_SOLD"):
            db.rollback()
            raise HTTPException(status_code=400, detail=f"Crop listing is not available for purchase (status: {listing.status}).")
        if listing.farmer_id == buyer.id:
            db.rollback()
            raise HTTPException(status_code=400, detail="Farmers cannot purchase their own crop listings.")

        avail_stock = float(listing.remaining_quantity if listing.remaining_quantity is not None else listing.quantity or 0.0)
        qty = float(quantity or 1.0)
        if qty <= 0:
            db.rollback()
            raise HTTPException(status_code=400, detail="Purchase quantity must be greater than zero.")
        if qty > avail_stock:
            db.rollback()
            raise HTTPException(
                status_code=409,
                detail=f"Requested quantity ({qty}) exceeds available stock ({avail_stock} {listing.unit or 'quintal'}).",
            )

        unit_price = float(getattr(listing, 'expected_price', 0.0) or 0.0)
        crop_subtotal = round(unit_price * qty, 2)
        delivery_charge = 0.0
        platform_charge = round(crop_subtotal * (cfg["buyer_platform_fee_percent"] / 100.0), 2)
        payable = round(crop_subtotal + delivery_charge + platform_charge, 2)
        comm_amt, seller_share = _compute_commission_split(payable, cfg["platform_commission_percent"])

        vendor, splits, es_applied, sett_status, sett_note = _check_seller_split_capability(
            db, listing.farmer_id, seller_share
        )

        order_num = f"DIR-ORD-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
        tx = Transaction(
            farmer_id=listing.farmer_id,
            buyer_id=buyer.id,
            listing_id=listing.id,
            accepted_bid_id=None,
            order_source="DIRECT_PURCHASE",
            quantity=qty,
            unit=listing.unit or "quintal",
            agreed_price=unit_price,
            delivery_charge=delivery_charge,
            platform_charge=platform_charge,
            total_amount=payable,
            payable_amount=payable,
            order_number=order_num,
            receipt_number=order_num,
            delivery_status="PREPARING",
            order_confirmation_status="PENDING_PAYMENT",
            payment_status="Pending",
            payment_type="CROP_DIRECT_PURCHASE",
            is_demo_payment=False,
            settlement_status=sett_status,
            seller_share_amount=seller_share,
            platform_commission_amount=comm_amt,
            shipping_address=(shipping_address or "").strip() or None,
            notes=(notes or "").strip() or None,
        )
        db.add(tx)
        db.flush()

        cf_order_id = f"CF_DIR_{tx.id}_{uuid.uuid4().hex[:8].upper()}"
        internal_ref = f"PAY-DIR-{tx.id}-{uuid.uuid4().hex[:6].upper()}"
        return_url = f"{cfg['frontend_base_url']}/payments/cashfree-return?order_id={{order_id}}&type=CROP_DIRECT_PURCHASE"
        notify_url = f"{cfg['backend_public_url']}/api/payments/cashfree/webhook"

        try:
            cf_resp = CashfreeService.create_order(
                order_id=cf_order_id,
                order_amount=payable,
                customer_id=f"AGRI_BUYER_{buyer.id}",
                customer_name=buyer.name,
                customer_email=cust_email,
                customer_phone=cust_phone,
                return_url=return_url,
                notify_url=notify_url,
                order_note=f"Direct Crop Purchase {order_num}: {qty} {listing.unit or 'quintal'} {listing.crop_name}",
                order_splits=splits,
                order_tags={
                    "payment_type": "CROP_DIRECT_PURCHASE",
                    "crop_transaction_id": str(tx.id),
                    "listing_id": str(listing.id),
                },
            )
        except (CashfreeConfigError, CashfreeAPIError) as exc:
            db.rollback()
            status_code = 503 if isinstance(exc, CashfreeConfigError) else exc.status_code
            raise HTTPException(status_code=status_code, detail=str(exc))

        session_id = cf_resp.get("payment_session_id")
        if not session_id:
            db.rollback()
            raise HTTPException(status_code=502, detail="Cashfree did not return a valid payment_session_id.")

        tx.cashfree_order_id = cf_order_id
        payment = PaymentRecord(
            internal_payment_ref=internal_ref,
            payment_type="CROP_DIRECT_PURCHASE",
            crop_transaction_id=tx.id,
            payer_user_id=buyer.id,
            seller_user_id=listing.farmer_id,
            vendor_record_id=vendor.id if vendor else None,
            base_amount=crop_subtotal,
            delivery_charge=delivery_charge,
            platform_charge=platform_charge,
            discount_amount=0.0,
            total_amount=payable,
            currency="INR",
            platform_commission_percent=cfg["platform_commission_percent"],
            platform_commission_amount=comm_amt,
            seller_share_amount=seller_share,
            cashfree_order_id=cf_order_id,
            cf_order_id=str(cf_resp.get("cf_order_id") or ""),
            payment_session_id=session_id,
            cashfree_env=cfg["env"],
            api_version=cfg["api_version"],
            payment_status="CREATED",
            easy_split_applied=es_applied,
            settlement_status=sett_status,
            settlement_note=sett_note,
        )
        db.add(payment)
        db.commit()
        db.refresh(payment)

        return {
            "payment_id": payment.id,
            "internal_payment_ref": payment.internal_payment_ref,
            "payment_type": payment.payment_type,
            "equipment_order_id": None,
            "crop_transaction_id": tx.id,
            "cashfree_order_id": payment.cashfree_order_id,
            "cf_order_id": payment.cf_order_id,
            "payment_session_id": payment.payment_session_id,
            "checkout_mode": cfg["checkout_mode"],
            "return_url": return_url.replace("{order_id}", cf_order_id),
            "total_amount": payment.total_amount,
            "currency": "INR",
            "payment_status": payment.payment_status,
            "easy_split_applied": payment.easy_split_applied,
            "settlement_status": payment.settlement_status,
            "settlement_note": payment.settlement_note,
            "reused_existing_session": False,
        }

    # ------------------------------------------------------------------
    # VERIFICATION & ATOMIC FULFILLMENT STATE APPLICATION
    # ------------------------------------------------------------------
    @staticmethod
    def _apply_verified_paid(
        db: Session,
        payment: PaymentRecord,
        *,
        cf_payment_id: Optional[str],
        payment_method: Optional[str],
        payment_group: Optional[str],
        paid_amount: Optional[float] = None,
    ) -> PaymentRecord:
        if paid_amount is not None and abs(float(paid_amount) - float(payment.total_amount)) > 1.0:
            logger.error(
                "Payment amount mismatch for %s: expected %.2f, got %.2f",
                payment.cashfree_order_id,
                payment.total_amount,
                paid_amount,
            )
            raise HTTPException(
                status_code=400,
                detail="Verified payment amount mismatch against backend order total.",
            )

        if payment.payment_status == "PAID":
            return payment  # Idempotent: already settled

        payment_id = payment.id
        now = datetime.now(timezone.utc)

        if payment.payment_type == "EQUIPMENT_PURCHASE" and payment.equipment_order_id:
            eq_peek = db.query(EquipmentOrder).filter(EquipmentOrder.id == payment.equipment_order_id).first()
            product = (
                EquipmentService._begin_locked_equipment_tx(db, eq_peek.product_id)
                if eq_peek
                else None
            )
            payment = db.query(PaymentRecord).filter(PaymentRecord.id == payment_id).first()
            if payment.payment_status == "PAID":
                return payment

            payment.payment_status = "PAID"
            if cf_payment_id:
                payment.cf_payment_id = str(cf_payment_id)
            if payment_method:
                payment.payment_method = str(payment_method)[:80]
            if payment_group:
                payment.payment_group = str(payment_group)[:60]
            payment.failure_reason = None
            payment.verified_at = now
            payment.updated_at = now

            eq_order = db.query(EquipmentOrder).filter(EquipmentOrder.id == payment.equipment_order_id).first()
            if eq_order and product:
                eq_order.payment_status = "PAID"
                eq_order.is_demo_payment = False
                eq_order.cashfree_payment_id = payment.cf_payment_id
                eq_order.booking_status = "PAYMENT_CONFIRMED"
                eq_order.order_status = "Payment Confirmed"
                eq_order.confirmed_at = now
                eq_order.updated_at = now

                current_stock = int(product.stock_quantity if product.stock_quantity is not None else 1)
                new_stock = max(0, current_stock - int(eq_order.quantity or 1))
                product.stock_quantity = new_stock
                if new_stock <= 0:
                    product.availability_status = "SOLD"
                product.updated_at = now

                db.add(
                    Notification(
                        user_id=eq_order.user_id,
                        title="Equipment Payment Confirmed! ✅",
                        message=(
                            f"Your Cashfree payment of ₹{payment.total_amount:,.2f} for {eq_order.quantity}x "
                            f"{product.name} is verified (Ref: {payment.cashfree_order_id})."
                        ),
                        notification_type="PAYMENT_CONFIRMED",
                        link="/equipment",
                    )
                )
                if product.owner_id:
                    db.add(
                        Notification(
                            user_id=product.owner_id,
                            title="Equipment Sold — Payment Verified 💰",
                            message=(
                                f"Farmer payment of ₹{payment.total_amount:,.2f} verified via Cashfree for "
                                f"{eq_order.quantity}x {product.name} (Order #{eq_order.id}). Prepare handover."
                            ),
                            notification_type="EQUIPMENT_PAYMENT_CONFIRMED",
                            link="/equipment/owner",
                        )
                    )

        elif payment.payment_type == "CROP_AUCTION_PURCHASE" and payment.crop_transaction_id:
            payment.payment_status = "PAID"
            if cf_payment_id:
                payment.cf_payment_id = str(cf_payment_id)
            if payment_method:
                payment.payment_method = str(payment_method)[:80]
            if payment_group:
                payment.payment_group = str(payment_group)[:60]
            payment.failure_reason = None
            payment.verified_at = now
            payment.updated_at = now

            tx = db.query(Transaction).filter(Transaction.id == payment.crop_transaction_id).first()
            if tx:
                tx.payment_status = "Paid"
                tx.payment_method = f"Cashfree ({payment_group or 'PG'})"
                tx.is_demo_payment = False
                tx.cashfree_payment_id = payment.cf_payment_id
                tx.settlement_status = payment.settlement_status
                if tx.order_confirmation_status == "PENDING_BUYER_CONFIRMATION":
                    tx.order_confirmation_status = "CONFIRMED"
                    tx.buyer_confirmed_at = now
                _sync_transaction_completion(tx)
                tx.updated_at = now

                crop_name = tx.listing.crop_name if tx.listing else "Produce"
                db.add(
                    Notification(
                        user_id=tx.buyer_id,
                        title="Auction Order Payment Verified! ✅",
                        message=(
                            f"Cashfree payment of ₹{payment.total_amount:,.2f} verified for {crop_name} "
                            f"({tx.order_number or tx.receipt_number})."
                        ),
                        notification_type="PAYMENT_CONFIRMED",
                        link="/buyer/transactions",
                    )
                )
                db.add(
                    Notification(
                        user_id=tx.farmer_id,
                        title="Buyer Payment Verified via Cashfree 💰",
                        message=(
                            f"Buyer paid ₹{payment.total_amount:,.2f} for {crop_name} "
                            f"({tx.order_number or tx.receipt_number}). Proceed with scheduled pickup & OTP handover."
                        ),
                        notification_type="TRANSACTION_UPDATE",
                        link="/farmer/transactions",
                    )
                )

        elif payment.payment_type == "CROP_DIRECT_PURCHASE" and payment.crop_transaction_id:
            payment.payment_status = "PAID"
            if cf_payment_id:
                payment.cf_payment_id = str(cf_payment_id)
            if payment_method:
                payment.payment_method = str(payment_method)[:80]
            if payment_group:
                payment.payment_group = str(payment_group)[:60]
            payment.failure_reason = None
            payment.verified_at = now
            payment.updated_at = now

            tx = db.query(Transaction).filter(Transaction.id == payment.crop_transaction_id).first()
            if tx:
                tx.payment_status = "Paid"
                tx.payment_method = f"Cashfree ({payment_group or 'PG'})"
                tx.is_demo_payment = False
                tx.cashfree_payment_id = payment.cf_payment_id
                tx.settlement_status = payment.settlement_status
                tx.order_confirmation_status = "CONFIRMED"
                tx.delivery_status = "PREPARING"
                tx.buyer_confirmed_at = now
                tx.updated_at = now

                # Deduct inventory atomically
                listing = db.query(CropListing).filter(CropListing.id == tx.listing_id).first()
                if listing:
                    curr_rem = float(listing.remaining_quantity if listing.remaining_quantity is not None else listing.quantity or 0.0)
                    new_rem = max(0.0, curr_rem - float(tx.quantity))
                    listing.remaining_quantity = new_rem
                    if new_rem <= 0.001:
                        listing.status = "CLOSED"
                    else:
                        listing.status = "PARTIALLY_SOLD"
                    listing.updated_at = now

                crop_name = listing.crop_name if listing else "Crop Produce"
                db.add(
                    Notification(
                        user_id=tx.buyer_id,
                        title="Direct Purchase Payment Verified! ✅",
                        message=(
                            f"Cashfree payment of ₹{payment.total_amount:,.2f} verified for {crop_name} "
                            f"(Order: {tx.order_number}). The farmer is preparing your order."
                        ),
                        notification_type="PAYMENT_CONFIRMED",
                        link="/buyer/dashboard",
                    )
                )
                db.add(
                    Notification(
                        user_id=tx.farmer_id,
                        title="Direct Crop Purchase Received! 💰",
                        message=(
                            f"Buyer paid ₹{payment.total_amount:,.2f} via Cashfree for {tx.quantity} {tx.unit} "
                            f"{crop_name} (Order: {tx.order_number}). Please prepare for dispatch/pickup."
                        ),
                        notification_type="NEW_ORDER",
                        link="/farmer/dashboard",
                    )
                )

        db.commit()
        db.refresh(payment)
        try:
            from app.services.invoice_service import InvoiceService
            InvoiceService.ensure_invoice_for_payment(
                db,
                payment,
                reason=f"Auto-generated on verified {payment.payment_type} payment",
            )
        except Exception as exc:
            logger.exception("Failed to generate invoice for payment %s: %s", payment.id, exc)
        return payment

    @staticmethod
    def _apply_failed_or_pending_status(
        db: Session,
        payment: PaymentRecord,
        *,
        new_status: str,
        cf_payment_id: Optional[str] = None,
        reason: Optional[str] = None,
    ) -> PaymentRecord:
        if payment.payment_status in ("PAID", "REFUNDED", "PARTIALLY_REFUNDED"):
            return payment

        now = datetime.now(timezone.utc)
        payment.payment_status = new_status
        if cf_payment_id:
            payment.cf_payment_id = str(cf_payment_id)
        if reason:
            payment.failure_reason = str(reason)[:500]
        payment.updated_at = now

        if payment.payment_type == "EQUIPMENT_PURCHASE" and payment.equipment_order_id:
            eq = db.query(EquipmentOrder).filter(EquipmentOrder.id == payment.equipment_order_id).first()
            if eq and eq.payment_status != "PAID":
                if new_status == "PENDING":
                    eq.payment_status = "PENDING"
                else:
                    eq.payment_status = new_status
                    eq.booking_status = "PAYMENT_FAILED" if new_status in ("FAILED", "EXPIRED", "CANCELLED") else eq.booking_status
                    eq.order_status = "Payment Failed" if new_status in ("FAILED", "EXPIRED", "CANCELLED") else eq.order_status
                eq.updated_at = now

        elif payment.payment_type in ("CROP_AUCTION_PURCHASE", "CROP_DIRECT_PURCHASE") and payment.crop_transaction_id:
            tx = db.query(Transaction).filter(Transaction.id == payment.crop_transaction_id).first()
            if tx and tx.payment_status not in ("Paid", "Paid (Demo)", "PAID"):
                tx.payment_status = "Pending Payment" if new_status == "PENDING" else "Failed"
                if new_status in ("FAILED", "EXPIRED", "CANCELLED"):
                    tx.order_confirmation_status = "PAYMENT_FAILED"
                tx.updated_at = now

        db.commit()
        db.refresh(payment)
        return payment

    @staticmethod
    def verify_payment_status(db: Session, cashfree_order_id: str, actor: User) -> Dict[str, Any]:
        """Verify actual Cashfree order + payment status directly via Cashfree backend API."""
        payment = db.query(PaymentRecord).filter(PaymentRecord.cashfree_order_id == cashfree_order_id).first()
        if not payment:
            raise HTTPException(status_code=404, detail="Payment order not found.")
        if (
            actor.role.upper() != "ADMIN"
            and actor.id not in (payment.payer_user_id, payment.seller_user_id)
        ):
            raise HTTPException(status_code=403, detail="Not authorized to verify this payment.")

        try:
            cf_order = CashfreeService.fetch_order(cashfree_order_id)
            cf_payments = CashfreeService.fetch_order_payments(cashfree_order_id)
        except CashfreeConfigError as exc:
            raise HTTPException(status_code=503, detail=str(exc))
        except CashfreeAPIError as exc:
            raise HTTPException(status_code=exc.status_code, detail=str(exc))

        order_status = str(cf_order.get("order_status") or "").upper()
        success_pmt = next((p for p in cf_payments if str(p.get("payment_status") or "").upper() == "SUCCESS"), None)

        if order_status == "PAID" or success_pmt:
            pmt = success_pmt or (cf_payments[0] if cf_payments else {})
            pmt_method = None
            pmt_group = pmt.get("payment_group")
            if isinstance(pmt.get("payment_method"), dict):
                pmt_method = next(iter(pmt["payment_method"].keys()), pmt_group)
            elif pmt.get("payment_method"):
                pmt_method = str(pmt.get("payment_method"))

            updated = PaymentGatewayService._apply_verified_paid(
                db,
                payment,
                cf_payment_id=str(pmt.get("cf_payment_id") or ""),
                payment_method=pmt_method,
                payment_group=pmt_group,
                paid_amount=float(pmt.get("payment_amount") or cf_order.get("order_amount") or payment.total_amount),
            )
            return serialize_payment(updated)

        pending_pmt = next((p for p in cf_payments if str(p.get("payment_status") or "").upper() == "PENDING"), None)
        if pending_pmt:
            updated = PaymentGatewayService._apply_failed_or_pending_status(
                db,
                payment,
                new_status="PENDING",
                cf_payment_id=str(pending_pmt.get("cf_payment_id") or ""),
                reason="Payment confirmation is pending from bank/UPI.",
            )
            return serialize_payment(updated)

        failed_pmt = next(
            (
                p for p in cf_payments
                if str(p.get("payment_status") or "").upper() in ("FAILED", "USER_DROPPED", "CANCELLED")
            ),
            None,
        )
        if failed_pmt or order_status in ("EXPIRED", "TERMINATED", "TERMINATION_REQUESTED"):
            reason = (
                (failed_pmt.get("payment_message") if failed_pmt else None)
                or (failed_pmt.get("error_details", {}).get("error_description") if isinstance(failed_pmt and failed_pmt.get("error_details"), dict) else None)
                or f"Order status on Cashfree is {order_status or 'FAILED'}"
            )
            updated = PaymentGatewayService._apply_failed_or_pending_status(
                db,
                payment,
                new_status="EXPIRED" if order_status == "EXPIRED" else "FAILED",
                cf_payment_id=str(failed_pmt.get("cf_payment_id") or "") if failed_pmt else None,
                reason=reason,
            )
            return serialize_payment(updated)

        # Still ACTIVE / unpaid awaiting customer action
        return serialize_payment(payment)

    @staticmethod
    def process_webhook(
        db: Session,
        raw_body_bytes: bytes,
        signature_header: Optional[str],
        timestamp_header: Optional[str],
    ) -> Dict[str, Any]:
        sig_ok, sig_err = CashfreeService.verify_webhook_signature(
            raw_body_bytes, signature_header, timestamp_header
        )
        raw_str = raw_body_bytes.decode("utf-8", errors="replace")
        try:
            payload = json.loads(raw_str)
        except Exception:
            payload = {}

        event_type = str(payload.get("type") or "UNKNOWN_EVENT").upper()
        data = payload.get("data") or {}
        order_obj = data.get("order") or {}
        payment_obj = data.get("payment") or {}
        refund_obj = data.get("refund") or {}
        vendor_obj = data.get("vendor") or data.get("settlement") or {}

        cf_order_ref = str(order_obj.get("order_id") or refund_obj.get("order_id") or "")
        cf_pmt_id = str(payment_obj.get("cf_payment_id") or "")
        event_time = str(payload.get("event_time") or timestamp_header or "")

        if not sig_ok:
            invalid_key = f"INVALID:{hashlib.sha256(raw_body_bytes).hexdigest()[:24]}:{uuid.uuid4().hex[:6]}"
            db.add(
                PaymentWebhookEvent(
                    event_key=invalid_key,
                    event_type=event_type,
                    cashfree_order_id=cf_order_ref or None,
                    cf_payment_id=cf_pmt_id or None,
                    webhook_timestamp=timestamp_header,
                    signature_valid=False,
                    payload_json=raw_str[:8000],
                    processing_status="REJECTED_INVALID_SIG",
                    error_detail=sig_err,
                    processed_at=datetime.now(timezone.utc),
                )
            )
            db.commit()
            raise HTTPException(status_code=401, detail=sig_err or "Invalid webhook signature.")

        # Idempotent event key per Cashfree event
        raw_event_id = f"{event_type}:{cf_order_ref}:{cf_pmt_id or refund_obj.get('refund_id', '')}:{event_time}"
        event_key = hashlib.sha256(raw_event_id.encode("utf-8")).hexdigest()[:48]
        existing = db.query(PaymentWebhookEvent).filter(PaymentWebhookEvent.event_key == event_key).first()
        if existing and existing.processing_status == "PROCESSED":
            return {"status": "ok", "idempotent_duplicate": True, "event_type": event_type}

        ev = existing or PaymentWebhookEvent(
            event_key=event_key,
            event_type=event_type,
            cashfree_order_id=cf_order_ref or None,
            cf_payment_id=cf_pmt_id or None,
            webhook_timestamp=timestamp_header,
            signature_valid=True,
            payload_json=raw_str[:8000],
            processing_status="RECEIVED",
        )
        if not existing:
            db.add(ev)
        db.commit()
        db.refresh(ev)
        ev_id = ev.id

        try:
            payment_record = (
                db.query(PaymentRecord).filter(PaymentRecord.cashfree_order_id == cf_order_ref).first()
                if cf_order_ref
                else None
            )

            if event_type == "PAYMENT_SUCCESS_WEBHOOK" and payment_record:
                paid_amt = payment_obj.get("payment_amount") or order_obj.get("order_amount")
                pmt_group = payment_obj.get("payment_group")
                pmt_method = (
                    next(iter(payment_obj.get("payment_method", {}).keys()), pmt_group)
                    if isinstance(payment_obj.get("payment_method"), dict)
                    else pmt_group
                )
                PaymentGatewayService._apply_verified_paid(
                    db,
                    payment_record,
                    cf_payment_id=cf_pmt_id or None,
                    payment_method=pmt_method,
                    payment_group=pmt_group,
                    paid_amount=float(paid_amt) if paid_amt is not None else None,
                )

            elif event_type in ("PAYMENT_FAILED_WEBHOOK", "PAYMENT_USER_DROPPED_WEBHOOK", "PAYMENT_CANCELLED_WEBHOOK") and payment_record:
                fail_msg = (
                    (payment_obj.get("payment_message") or "")
                    or (data.get("error_details") or {}).get("error_description", "")
                    or event_type
                )
                PaymentGatewayService._apply_failed_or_pending_status(
                    db,
                    payment_record,
                    new_status="FAILED",
                    cf_payment_id=cf_pmt_id or None,
                    reason=fail_msg,
                )

            elif event_type == "REFUND_STATUS_WEBHOOK" and refund_obj:
                ref_id = str(refund_obj.get("refund_id") or "")
                ref_row = db.query(PaymentRefund).filter(PaymentRefund.refund_id == ref_id).first()
                if ref_row:
                    ref_st = str(refund_obj.get("refund_status") or "PENDING").upper()
                    ref_row.refund_status = ref_st
                    ref_row.cf_refund_id = str(refund_obj.get("cf_refund_id") or ref_row.cf_refund_id or "")
                    ref_row.status_description = refund_obj.get("status_description") or ref_row.status_description
                    ref_row.updated_at = datetime.now(timezone.utc)
                    if payment_record and ref_st == "SUCCESS":
                        total_ref = sum(
                            r.refund_amount for r in payment_record.refunds if r.refund_status == "SUCCESS"
                        )
                        payment_record.payment_status = (
                            "REFUNDED" if total_ref >= payment_record.total_amount - 0.5 else "PARTIALLY_REFUNDED"
                        )
                        if payment_record.equipment_order_id and payment_record.payment_status == "REFUNDED":
                            eq = db.query(EquipmentOrder).filter(EquipmentOrder.id == payment_record.equipment_order_id).first()
                            if eq:
                                eq.payment_status = "REFUNDED"
                        elif payment_record.crop_transaction_id and payment_record.payment_status == "REFUNDED":
                            tx = db.query(Transaction).filter(Transaction.id == payment_record.crop_transaction_id).first()
                            if tx:
                                tx.payment_status = "Refunded"

            elif event_type.startswith("VENDOR_SETTLEMENT") and payment_record:
                st = event_type.replace("VENDOR_SETTLEMENT_", "").upper()
                payment_record.settlement_status = st
                if vendor_obj.get("utr"):
                    payment_record.settlement_utr = str(vendor_obj["utr"])
                payment_record.updated_at = datetime.now(timezone.utc)

            ev = db.query(PaymentWebhookEvent).filter(PaymentWebhookEvent.id == ev_id).first()
            if ev:
                ev.processing_status = "PROCESSED"
                ev.processed_at = datetime.now(timezone.utc)
                db.commit()

            if payment_record and (
                (payment_record.payment_status or "").upper() in ("PAID", "PARTIALLY_REFUNDED", "REFUNDED")
                or (payment_record.payment_status == "REFUND_PENDING" and payment_record.verified_at is not None)
            ):
                if event_type == "REFUND_STATUS_WEBHOOK" or event_type.startswith("VENDOR_SETTLEMENT"):
                    try:
                        from app.services.invoice_service import InvoiceService
                        InvoiceService.ensure_invoice_for_payment(
                            db,
                            payment_record,
                            force_regenerate=True,
                            reason=f"Cashfree webhook update: {event_type}",
                        )
                    except Exception as exc:
                        logger.exception("Failed to refresh invoice on webhook %s: %s", event_type, exc)

            return {"status": "ok", "idempotent_duplicate": False, "event_type": event_type}
        except Exception as exc:
            db.rollback()
            ev = db.query(PaymentWebhookEvent).filter(PaymentWebhookEvent.id == ev_id).first()
            if ev:
                ev.processing_status = "ERROR"
                ev.error_detail = str(exc)[:500]
                db.commit()
            raise

    # ------------------------------------------------------------------
    # REFUNDS & EASY SPLIT VENDOR ONBOARDING
    # ------------------------------------------------------------------
    @staticmethod
    def create_refund(
        db: Session,
        payment_id: int,
        actor: User,
        *,
        refund_amount: Optional[float],
        reason: str,
    ) -> Dict[str, Any]:
        if actor.role.upper() != "ADMIN":
            raise HTTPException(status_code=403, detail="Only platform administrators can initiate gateway refunds.")

        payment = db.query(PaymentRecord).filter(PaymentRecord.id == payment_id).first()
        if not payment:
            raise HTTPException(status_code=404, detail="Payment record not found.")
        if payment.payment_status not in ("PAID", "PARTIALLY_REFUNDED"):
            raise HTTPException(status_code=400, detail=f"Cannot refund payment in status {payment.payment_status}.")

        already_refunded = sum(
            float(r.refund_amount) for r in (payment.refunds or []) if r.refund_status in ("PENDING", "SUCCESS")
        )
        max_refundable = round(max(0.0, float(payment.total_amount) - already_refunded), 2)
        if max_refundable <= 0:
            raise HTTPException(status_code=409, detail="Payment has already been fully refunded.")

        amt = round(float(refund_amount), 2) if refund_amount is not None else max_refundable
        if amt <= 0 or amt > max_refundable + 1e-6:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid refund amount ₹{amt:,.2f}. Remaining refundable balance is ₹{max_refundable:,.2f}.",
            )

        refund_id = f"REF_{payment.id}_{uuid.uuid4().hex[:8].upper()}"
        try:
            cf_ref = CashfreeService.create_refund(
                order_id=payment.cashfree_order_id,
                refund_id=refund_id,
                refund_amount=amt,
                refund_note=reason,
            )
        except CashfreeConfigError as exc:
            raise HTTPException(status_code=503, detail=str(exc))
        except CashfreeAPIError as exc:
            raise HTTPException(status_code=exc.status_code, detail=str(exc))

        cf_status = str(cf_ref.get("refund_status") or "PENDING").upper()
        ref_row = PaymentRefund(
            payment_id=payment.id,
            refund_id=refund_id,
            cf_refund_id=str(cf_ref.get("cf_refund_id") or ""),
            refund_amount=amt,
            currency="INR",
            reason=reason.strip(),
            refund_status=cf_status,
            status_description=str(cf_ref.get("status_description") or ""),
            initiated_by_user_id=actor.id,
        )
        db.add(ref_row)

        if cf_status == "SUCCESS":
            new_total_ref = already_refunded + amt
            payment.payment_status = "REFUNDED" if new_total_ref >= payment.total_amount - 0.5 else "PARTIALLY_REFUNDED"
        else:
            payment.payment_status = "REFUND_PENDING"
        payment.updated_at = datetime.now(timezone.utc)

        if payment.equipment_order_id:
            eq = db.query(EquipmentOrder).filter(EquipmentOrder.id == payment.equipment_order_id).first()
            if eq:
                eq.payment_status = "Refunded" if payment.payment_status == "REFUNDED" else "Refund Pending"
        if payment.crop_transaction_id:
            tx = db.query(Transaction).filter(Transaction.id == payment.crop_transaction_id).first()
            if tx:
                tx.payment_status = "Refunded" if payment.payment_status == "REFUNDED" else "Refund Pending"

        db.commit()
        db.refresh(ref_row)
        db.refresh(payment)
        try:
            from app.services.invoice_service import InvoiceService
            InvoiceService.ensure_invoice_for_payment(
                db,
                payment,
                force_regenerate=True,
                reason=f"Refund {refund_id} ({cf_status}): {reason.strip()}",
            )
        except Exception as exc:
            logger.exception("Failed to update invoice after refund %s: %s", refund_id, exc)
        return {
            "id": ref_row.id,
            "payment_id": ref_row.payment_id,
            "refund_id": ref_row.refund_id,
            "cf_refund_id": ref_row.cf_refund_id,
            "refund_amount": float(ref_row.refund_amount),
            "currency": ref_row.currency,
            "reason": ref_row.reason,
            "refund_status": ref_row.refund_status,
            "status_description": ref_row.status_description,
            "created_at": ref_row.created_at,
        }

    @staticmethod
    def onboard_seller_vendor(db: Session, actor: User, payload: Any) -> CashfreeVendor:
        target_user_id = payload.user_id if (payload.user_id and actor.role.upper() == "ADMIN") else actor.id
        target_user = db.query(User).filter(User.id == target_user_id).first()
        if not target_user:
            raise HTTPException(status_code=404, detail="Seller user not found.")
        if target_user.role.upper() not in ("FARMER", "EQUIPMENT_OWNER", "ADMIN"):
            raise HTTPException(
                status_code=403,
                detail="Only Farmers and Equipment Owners can onboard as payout vendors.",
            )

        clean_phone = _sanitize_phone(payload.phone)
        vendor_id = f"AGRI_{target_user.role[:3]}_{target_user.id}"

        existing = db.query(CashfreeVendor).filter(CashfreeVendor.user_id == target_user.id).first()
        vendor = existing or CashfreeVendor(
            user_id=target_user.id,
            seller_role=target_user.role.upper(),
            vendor_id=vendor_id,
        )
        vendor.name = payload.name.strip()
        vendor.email = payload.email.strip()
        vendor.phone = clean_phone
        vendor.account_holder_name = payload.account_holder_name.strip()
        vendor.bank_account_last4 = _mask_account(payload.account_number)
        vendor.ifsc_code = payload.ifsc_code.strip().upper()
        vendor.upi_vpa = payload.upi_vpa.strip() if payload.upi_vpa else None
        vendor.business_type = payload.business_type.strip()
        vendor.pan_masked = _mask_pan(payload.pan)
        vendor.gst_number = payload.gst_number.strip().upper() if payload.gst_number else None
        vendor.schedule_option = payload.schedule_option

        es = CashfreeService.check_easy_split_status()
        now = datetime.now(timezone.utc)
        vendor.last_synced_at = now

        if not es["enabled"]:
            vendor.easy_split_status = "NOT_ACTIVE"
            vendor.kyc_status = "LOCAL_SAVED_PENDING_ACTIVATION"
            vendor.error_detail = es["message"]
        else:
            cf_payload: Dict[str, Any] = {
                "vendor_id": vendor.vendor_id,
                "status": "ACTIVE",
                "name": vendor.name,
                "email": vendor.email,
                "phone": int(clean_phone),
                "verify_account": True,
                "dashboard_access": False,
                "schedule_option": payload.schedule_option,
                "bank": {
                    "account_number": payload.account_number.strip(),
                    "account_holder": payload.account_holder_name.strip(),
                    "ifsc": vendor.ifsc_code,
                },
            }
            if payload.pan or payload.gst_number:
                cf_payload["kyc_details"] = {
                    "account_type": "BUSINESS" if payload.gst_number else "INDIVIDUAL",
                    "business_type": payload.business_type,
                }
                if payload.pan:
                    cf_payload["kyc_details"]["pan"] = payload.pan.strip().upper()
                if payload.gst_number:
                    cf_payload["kyc_details"]["gst"] = payload.gst_number.strip().upper()

            try:
                cf_res = CashfreeService.create_vendor(cf_payload)
                vendor.easy_split_status = str(cf_res.get("status") or "ACTIVE").upper()
                vendor.kyc_status = str(cf_res.get("kyc_status") or "SUBMITTED").upper()
                vendor.error_detail = None
            except (CashfreeConfigError, CashfreeAPIError) as exc:
                vendor.easy_split_status = "UNAVAILABLE"
                vendor.error_detail = str(exc)

        if not existing:
            db.add(vendor)
        db.commit()
        db.refresh(vendor)
        return vendor

    # ------------------------------------------------------------------
    # FARMER INCOMING ORDERS & BUYER PURCHASES
    # ------------------------------------------------------------------
    @staticmethod
    def _crop_order_payment_invoice_meta(db: Session, transaction_id: int) -> Dict[str, Any]:
        pay = (
            db.query(PaymentRecord)
            .filter(PaymentRecord.crop_transaction_id == transaction_id)
            .order_by(desc(PaymentRecord.verified_at), desc(PaymentRecord.created_at))
            .first()
        )
        if not pay:
            return {
                "payment_id": None,
                "payment_method": None,
                "settlement_status": "NOT_ENABLED",
                "settlement_note": None,
                "invoice_id": None,
                "invoice_number": None,
                "invoice_status": None,
            }
        inv_id = None
        inv_num = None
        inv_status = None
        pst = (pay.payment_status or "").upper()
        if pst in ("PAID", "PARTIALLY_REFUNDED", "REFUNDED") or (pst == "REFUND_PENDING" and pay.verified_at is not None):
            inv = db.query(Invoice).filter(Invoice.payment_id == pay.id).first()
            if not inv:
                try:
                    from app.services.invoice_service import InvoiceService
                    inv = InvoiceService.ensure_invoice_for_payment(db, pay)
                except Exception:
                    inv = None
            if inv:
                inv_id = inv.id
                inv_num = inv.invoice_number
                inv_status = inv.invoice_status
        return {
            "payment_id": pay.id,
            "payment_method": pay.payment_method or pay.payment_group,
            "settlement_status": pay.settlement_status or "NOT_ENABLED",
            "settlement_note": pay.settlement_note,
            "invoice_id": inv_id,
            "invoice_number": inv_num,
            "invoice_status": inv_status,
        }

    @staticmethod
    def list_farmer_incoming_orders(db: Session, farmer: User) -> List[Dict[str, Any]]:
        orders = (
            db.query(Transaction)
            .filter(Transaction.farmer_id == farmer.id)
            .order_by(desc(Transaction.created_at))
            .all()
        )
        result = []
        for o in orders:
            listing = o.listing
            buyer_user = o.buyer
            inv_meta = PaymentGatewayService._crop_order_payment_invoice_meta(db, o.id)
            result.append({
                "id": o.id,
                "order_number": o.order_number or f"ORD-{o.receipt_number}",
                "order_source": o.order_source or ("AUCTION" if o.accepted_bid_id else "DIRECT_PURCHASE"),
                "buyer_id": o.buyer_id,
                "buyer_name": buyer_user.name if buyer_user else "Buyer",
                "buyer_mobile": buyer_user.mobile if buyer_user else None,
                "crop_name": listing.crop_name if listing else "Crop Produce",
                "variety": listing.quality if listing else None,
                "quantity": float(o.quantity or 0.0),
                "unit": o.unit or "quintal",
                "price_per_unit": float(o.agreed_price or 0.0),
                "unit_price": float(o.agreed_price or 0.0),
                "total_amount": float(o.total_amount or 0.0),
                "payable_amount": float(o.payable_amount if o.payable_amount is not None else o.total_amount or 0.0),
                "delivery_charge": float(o.delivery_charge or 0.0),
                "platform_charge": float(o.platform_charge or 0.0),
                "payment_status": o.payment_status or "Pending",
                "order_status": o.order_confirmation_status or "CONFIRMED",
                "order_confirmation_status": o.order_confirmation_status or "CONFIRMED",
                "delivery_status": o.delivery_status or "PREPARING",
                "shipping_address": o.shipping_address or o.pickup_location,
                "cashfree_order_id": o.cashfree_order_id,
                "cashfree_payment_id": o.cashfree_payment_id,
                "purchase_date": o.created_at,
                "created_at": o.created_at,
                "updated_at": o.updated_at,
                **inv_meta,
            })
        return result

    @staticmethod
    def update_farmer_order_status(
        db: Session,
        order_id: int,
        farmer: User,
        delivery_status: str,
        notes: Optional[str] = None,
    ) -> Dict[str, Any]:
        tx = db.query(Transaction).filter(Transaction.id == order_id).first()
        if not tx:
            raise HTTPException(status_code=404, detail="Order not found.")
        if tx.farmer_id != farmer.id and farmer.role.upper() != "ADMIN":
            raise HTTPException(status_code=403, detail="Only the crop seller can update this order's status.")

        valid_statuses = ["PREPARING", "READY_FOR_PICKUP", "IN_TRANSIT", "DELIVERED", "COMPLETED", "CANCELLED"]
        new_status = delivery_status.upper().strip()
        if new_status not in valid_statuses:
            raise HTTPException(status_code=400, detail=f"Invalid delivery status. Must be one of: {', '.join(valid_statuses)}")

        tx.delivery_status = new_status
        now = datetime.now(timezone.utc)
        if new_status in ("COMPLETED", "DELIVERED"):
            tx.delivery_confirmed_at = now
            tx.transaction_status = "COMPLETED"
        if notes:
            tx.notes = f"{(tx.notes or '').strip()}\n[{now.strftime('%Y-%m-%d %H:%M')}] {notes.strip()}".strip()
        tx.updated_at = now
        db.commit()
        db.refresh(tx)

        listing_name = tx.listing.crop_name if tx.listing else "Crop Produce"
        db.add(
            Notification(
                user_id=tx.buyer_id,
                title=f"Order Update: {new_status.replace('_', ' ').title()}",
                message=f"Status for your order {tx.order_number} ({listing_name}) has been updated to {new_status.replace('_', ' ')}.",
                notification_type="DELIVERY_UPDATE",
                link="/buyer/dashboard",
            )
        )
        db.commit()
        return serialize_transaction(tx)

    @staticmethod
    def list_buyer_purchases(db: Session, buyer: User) -> List[Dict[str, Any]]:
        orders = (
            db.query(Transaction)
            .filter(Transaction.buyer_id == buyer.id)
            .order_by(desc(Transaction.created_at))
            .all()
        )
        enriched = []
        for t in orders:
            row = serialize_transaction(t)
            row.update(PaymentGatewayService._crop_order_payment_invoice_meta(db, t.id))
            enriched.append(row)
        return enriched
