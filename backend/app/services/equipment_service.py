import json
import os
import shutil
import uuid
from datetime import date, datetime, timezone
from math import ceil
from typing import Any, Dict, List, Optional

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import desc, or_, text
from sqlalchemy.orm import Session, object_session

from app.core.config import settings
from app.models.models import (
    EquipmentMaintenanceLog,
    EquipmentOrder,
    EquipmentProduct,
    Invoice,
    Notification,
    PaymentRecord,
    User,
)
from app.services.rewards_service import RewardsService


ACTIVE_BLOCKING_RENTAL_STATUSES = ("APPROVED", "CONFIRMED", "HANDOVER_COMPLETE")
VALID_LISTING_MODES = ("RENT", "SALE", "BOTH")
VALID_AVAILABILITY_STATUSES = ("AVAILABLE", "MAINTENANCE", "UNAVAILABLE", "BOOKED")


def parse_ymd(date_str: str) -> date:
    try:
        return datetime.strptime((date_str or "").strip(), "%Y-%m-%d").date()
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid date format '{date_str}'. Expected YYYY-MM-DD.",
        )


def ranges_overlap(s1: str, e1: str, s2: str, e2: str) -> bool:
    return bool(s1 and e1 and s2 and e2 and s1 <= e2 and s2 <= e1)


def _safe_json_loads(raw: Optional[str], fallback: Any) -> Any:
    if not raw:
        return fallback
    try:
        return json.loads(raw)
    except Exception:
        return fallback


def serialize_equipment(db: Session, p: EquipmentProduct) -> Dict[str, Any]:
    specs_raw = _safe_json_loads(p.specifications_json, None)
    specs_dict = specs_raw if isinstance(specs_raw, dict) else None
    specs_text = None
    if not specs_dict and p.specifications_json:
        specs_text = p.specifications_json
    elif specs_dict and "_summary" in specs_dict and len(specs_dict) == 1:
        specs_text = str(specs_dict["_summary"])

    photos = _safe_json_loads(p.photos_json, [])
    if not isinstance(photos, list):
        photos = []
    if p.image_url and p.image_url not in photos and p.image_url != "/images/equipment.jpg":
        photos = [p.image_url, *photos]

    blocked = _safe_json_loads(p.blocked_dates_json, [])
    if not isinstance(blocked, list):
        blocked = []

    booked_rows = (
        db.query(EquipmentOrder)
        .filter(
            EquipmentOrder.product_id == p.id,
            EquipmentOrder.order_type == "RENTAL",
            EquipmentOrder.booking_status.in_(ACTIVE_BLOCKING_RENTAL_STATUSES),
        )
        .order_by(EquipmentOrder.start_date.asc())
        .all()
    )
    booked_ranges = [
        {
            "booking_id": o.id,
            "start_date": o.start_date,
            "end_date": o.end_date,
            "status": o.booking_status,
        }
        for o in booked_rows
        if o.start_date and o.end_date
    ]

    owner_summary = None
    if p.owner:
        eop = p.owner.equipment_owner_profile
        owner_summary = {
            "id": p.owner.id,
            "name": (eop.owner_name if eop and eop.owner_name else p.owner.name),
            "business_name": (eop.business_name if eop and eop.business_name else f"{p.owner.name} Agri Equipment"),
            "owner_type": (eop.owner_type if eop and eop.owner_type else "Individual Owner"),
            "location": p.location or (eop.address if eop and eop.address else p.owner.location),
            "service_areas": p.service_areas or (eop.service_areas if eop else None),
            "mobile": p.owner.mobile,
            "verification_status": (eop.verification_status if eop else "PENDING"),
            "is_verified": bool(eop.is_verified if eop else p.owner.is_verified),
        }

    disc = float(p.discount_percentage or 0.0)
    base_price = float(p.price or 0.0)
    discounted = round(base_price * (1.0 - disc / 100.0), 2)

    return {
        "id": p.id,
        "owner_id": p.owner_id,
        "owner": owner_summary,
        "name": p.name,
        "category": p.category,
        "brand": p.brand,
        "model_name": p.model_name,
        "manufacturing_year": p.manufacturing_year,
        "condition": p.condition or "Good",
        "specifications": specs_dict,
        "specifications_text": specs_text,
        "photos": photos,
        "listing_mode": (p.listing_mode or "SALE").upper(),
        "price": base_price,
        "hourly_rate": p.hourly_rate,
        "daily_rate": p.daily_rate,
        "weekly_rate": p.weekly_rate,
        "selling_price": p.selling_price if p.selling_price is not None else (base_price if (p.listing_mode or "SALE") in ("SALE", "BOTH") else None),
        "delivery_charge": float(p.delivery_charge or 0.0),
        "discount_percentage": disc,
        "discounted_price": discounted,
        "sponsored_label": p.sponsored_label,
        "reward_points_accepted": int(p.reward_points_accepted or 0),
        "description": p.description,
        "image_url": p.image_url or (photos[0] if photos else None),
        "stock_quantity": int(p.stock_quantity if p.stock_quantity is not None else 1),
        "rating": float(p.rating or 5.0),
        "available_from": p.available_from,
        "available_to": p.available_to,
        "availability_status": p.availability_status or "AVAILABLE",
        "blocked_dates": blocked,
        "booked_ranges": booked_ranges,
        "location": p.location,
        "service_areas": p.service_areas,
        "is_active": bool(p.is_active),
        "created_at": p.created_at,
        "updated_at": p.updated_at,
    }


def serialize_booking(o: EquipmentOrder) -> Dict[str, Any]:
    product = o.product
    requester = o.user
    owner = o.owner or (product.owner if product else None)
    eop = owner.equipment_owner_profile if owner else None
    inv_id = None
    inv_num = None
    inv_status = None
    pay_id = None
    pay_method = None
    sess = object_session(o)
    if sess is not None:
        pay = (
            sess.query(PaymentRecord)
            .filter(PaymentRecord.equipment_order_id == o.id)
            .order_by(desc(PaymentRecord.verified_at), desc(PaymentRecord.created_at))
            .first()
        )
        if pay:
            pay_id = pay.id
            pay_method = pay.payment_method or pay.payment_group
            pst = (pay.payment_status or "").upper()
            if pst in ("PAID", "PARTIALLY_REFUNDED", "REFUNDED") or (pst == "REFUND_PENDING" and pay.verified_at is not None):
                inv = sess.query(Invoice).filter(Invoice.payment_id == pay.id).first()
                if not inv:
                    try:
                        from app.services.invoice_service import InvoiceService
                        inv = InvoiceService.ensure_invoice_for_payment(sess, pay)
                    except Exception:
                        inv = None
                if inv:
                    inv_id = inv.id
                    inv_num = inv.invoice_number
                    inv_status = inv.invoice_status

    return {
        "id": o.id,
        "user_id": o.user_id,
        "owner_id": o.owner_id or (product.owner_id if product else None),
        "product_id": o.product_id,
        "product_name": product.name if product else "Agricultural Equipment",
        "order_type": (o.order_type or "PURCHASE").upper(),
        "quantity": int(o.quantity or 1),
        "start_date": o.start_date,
        "end_date": o.end_date,
        "duration_unit": o.duration_unit,
        "duration_count": int(o.duration_count or 1),
        "delivery_charge": float(o.delivery_charge or 0.0),
        "total_price": float(o.total_price or 0.0),
        "reward_points_used": int(o.reward_points_used or 0),
        "cash_amount": float(o.cash_amount or 0.0),
        "order_status": o.order_status or o.booking_status or "Requested",
        "booking_status": o.booking_status or "REQUESTED",
        "payment_status": o.payment_status or "UNPAID (Payment on Handover)",
        "is_demo_payment": bool(o.is_demo_payment),
        "payment_type": o.payment_type or "EQUIPMENT_PURCHASE",
        "platform_charge": float(o.platform_charge or 0.0),
        "payable_amount": float(o.payable_amount if o.payable_amount is not None else o.cash_amount or 0.0),
        "cashfree_order_id": o.cashfree_order_id,
        "cashfree_payment_id": o.cashfree_payment_id,
        "settlement_status": o.settlement_status or "NOT_APPLICABLE",
        "seller_share_amount": o.seller_share_amount,
        "platform_commission_amount": o.platform_commission_amount,
        "payment_id": pay_id,
        "payment_method": pay_method,
        "invoice_id": inv_id,
        "invoice_number": inv_num,
        "invoice_status": inv_status,
        "shipping_address": o.shipping_address,
        "requester_name": requester.name if requester else None,
        "requester_mobile": requester.mobile if requester else None,
        "owner_name": owner.name if owner else None,
        "owner_business": (eop.business_name if eop and eop.business_name else (owner.name if owner else None)),
        "buyer_notes": o.buyer_notes,
        "owner_notes": o.owner_notes,
        "rejection_reason": o.rejection_reason,
        "handover_notes": o.handover_notes,
        "return_condition": o.return_condition,
        "return_notes": o.return_notes,
        "approved_at": o.approved_at,
        "confirmed_at": o.confirmed_at,
        "handover_at": o.handover_at,
        "returned_at": o.returned_at,
        "completed_at": o.completed_at,
        "created_at": o.created_at,
    }


class EquipmentService:
    @staticmethod
    def save_uploaded_photo(file: UploadFile) -> Dict[str, str]:
        if not file.content_type or not file.content_type.startswith("image/"):
            raise HTTPException(status_code=400, detail="Only image files are allowed")
        os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
        ext = os.path.splitext(file.filename or "")[1].lower() or ".jpg"
        if ext not in (".jpg", ".jpeg", ".png", ".webp", ".gif"):
            ext = ".jpg"
        unique_name = f"equip_{uuid.uuid4().hex[:12]}{ext}"
        dest_path = os.path.join(settings.UPLOAD_DIR, unique_name)
        with open(dest_path, "wb") as buf:
            shutil.copyfileobj(file.file, buf)
        return {"image_url": f"/uploads/{unique_name}", "filename": unique_name}

    @staticmethod
    def _compute_primary_price(
        mode: str,
        selling_price: Optional[float],
        daily_rate: Optional[float],
        hourly_rate: Optional[float],
        weekly_rate: Optional[float],
        explicit_price: Optional[float],
    ) -> float:
        if mode in ("SALE", "BOTH") and selling_price and selling_price > 0:
            return float(selling_price)
        if explicit_price and explicit_price > 0:
            return float(explicit_price)
        for cand in (daily_rate, weekly_rate, hourly_rate, selling_price):
            if cand and cand > 0:
                return float(cand)
        raise HTTPException(
            status_code=400,
            detail="Please provide at least one valid positive price (selling price or hourly/daily/weekly rental rate).",
        )

    @staticmethod
    def create_equipment(db: Session, owner: User, payload: Any) -> Dict[str, Any]:
        mode = (payload.listing_mode or "BOTH").upper()
        if mode not in VALID_LISTING_MODES:
            raise HTTPException(status_code=400, detail="listing_mode must be RENT, SALE, or BOTH.")

        if mode in ("RENT", "BOTH") and not any([payload.hourly_rate, payload.daily_rate, payload.weekly_rate]):
            raise HTTPException(
                status_code=400,
                detail="Rental listings require at least one rate (hourly, daily, or weekly).",
            )
        if mode in ("SALE", "BOTH") and not (payload.selling_price or payload.price):
            raise HTTPException(
                status_code=400,
                detail="Sale listings require a selling price.",
            )

        if payload.available_from and payload.available_to:
            if parse_ymd(payload.available_to) < parse_ymd(payload.available_from):
                raise HTTPException(status_code=400, detail="available_to cannot be earlier than available_from.")

        selling = payload.selling_price if payload.selling_price is not None else (
            payload.price if mode in ("SALE", "BOTH") else None
        )
        primary_price = EquipmentService._compute_primary_price(
            mode, selling, payload.daily_rate, payload.hourly_rate, payload.weekly_rate, payload.price
        )

        specs_str = None
        if payload.specifications:
            specs_str = json.dumps(payload.specifications)
        elif payload.specifications_text:
            specs_str = payload.specifications_text.strip()

        photos = [u.strip() for u in (payload.photos or []) if isinstance(u, str) and u.strip()]
        primary_img = payload.image_url.strip() if payload.image_url else (photos[0] if photos else "")
        if primary_img and primary_img not in photos:
            photos = [primary_img, *photos]

        avail_status = (payload.availability_status or "AVAILABLE").upper()
        if avail_status not in VALID_AVAILABILITY_STATUSES:
            avail_status = "AVAILABLE"

        product = EquipmentProduct(
            owner_id=owner.id,
            name=payload.name.strip(),
            category=payload.category.strip(),
            brand=payload.brand.strip() if payload.brand else None,
            model_name=payload.model_name.strip() if payload.model_name else None,
            manufacturing_year=payload.manufacturing_year,
            description=payload.description.strip() if payload.description else None,
            condition=payload.condition.strip() if payload.condition else "Good",
            specifications_json=specs_str,
            photos_json=json.dumps(photos),
            image_url=primary_img or None,
            listing_mode=mode,
            price=primary_price,
            hourly_rate=payload.hourly_rate,
            daily_rate=payload.daily_rate,
            weekly_rate=payload.weekly_rate,
            selling_price=selling,
            delivery_charge=float(payload.delivery_charge or 0.0),
            discount_percentage=float(payload.discount_percentage or 0.0),
            sponsored_label=None,
            reward_points_accepted=int(payload.reward_points_accepted or 0),
            stock_quantity=int(payload.stock_quantity if payload.stock_quantity is not None else 1),
            rating=5.0,
            available_from=payload.available_from,
            available_to=payload.available_to,
            availability_status=avail_status,
            blocked_dates_json="[]",
            location=payload.location.strip(),
            service_areas=payload.service_areas.strip() if payload.service_areas else payload.location.strip(),
            is_demo_data=False,
            is_active=True,
        )
        db.add(product)
        db.commit()
        db.refresh(product)
        return serialize_equipment(db, product)

    @staticmethod
    def _ensure_owner(product: Optional[EquipmentProduct], actor: User) -> EquipmentProduct:
        if not product:
            raise HTTPException(status_code=404, detail="Equipment listing not found.")
        if product.owner_id != actor.id and actor.role.upper() != "ADMIN":
            raise HTTPException(status_code=403, detail="Only the authenticated equipment owner can modify this listing.")
        return product

    @staticmethod
    def update_equipment(db: Session, equipment_id: int, actor: User, payload: Any) -> Dict[str, Any]:
        product = EquipmentService._ensure_owner(
            db.query(EquipmentProduct).filter(EquipmentProduct.id == equipment_id).first(), actor
        )
        data = payload.model_dump(exclude_unset=True)

        if "listing_mode" in data and data["listing_mode"]:
            mode = data["listing_mode"].upper()
            if mode not in VALID_LISTING_MODES:
                raise HTTPException(status_code=400, detail="listing_mode must be RENT, SALE, or BOTH.")
            product.listing_mode = mode
        if "specifications" in data:
            product.specifications_json = json.dumps(data.pop("specifications")) if data["specifications"] else None
        if "specifications_text" in data:
            txt = data.pop("specifications_text")
            if txt is not None and not product.specifications_json:
                product.specifications_json = txt.strip()
            elif txt is not None:
                product.specifications_json = txt.strip()
        if "photos" in data:
            photos = [u.strip() for u in (data.pop("photos") or []) if isinstance(u, str) and u.strip()]
            product.photos_json = json.dumps(photos)
            if photos and not data.get("image_url"):
                product.image_url = photos[0]

        for field, val in data.items():
            if hasattr(product, field):
                setattr(product, field, val)

        if product.available_from and product.available_to:
            if parse_ymd(product.available_to) < parse_ymd(product.available_from):
                raise HTTPException(status_code=400, detail="available_to cannot be earlier than available_from.")

        product.price = EquipmentService._compute_primary_price(
            (product.listing_mode or "BOTH").upper(),
            product.selling_price,
            product.daily_rate,
            product.hourly_rate,
            product.weekly_rate,
            product.price,
        )
        product.updated_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(product)
        return serialize_equipment(db, product)

    @staticmethod
    def update_availability(db: Session, equipment_id: int, actor: User, payload: Any) -> Dict[str, Any]:
        product = EquipmentService._ensure_owner(
            db.query(EquipmentProduct).filter(EquipmentProduct.id == equipment_id).first(), actor
        )
        avail_status = (payload.availability_status or "AVAILABLE").upper()
        if avail_status not in VALID_AVAILABILITY_STATUSES:
            raise HTTPException(status_code=400, detail=f"Invalid availability status: {avail_status}")

        if payload.available_from and payload.available_to:
            if parse_ymd(payload.available_to) < parse_ymd(payload.available_from):
                raise HTTPException(status_code=400, detail="available_to cannot be earlier than available_from.")

        product.availability_status = avail_status
        if payload.available_from is not None:
            product.available_from = payload.available_from or None
        if payload.available_to is not None:
            product.available_to = payload.available_to or None
        if payload.blocked_dates is not None:
            normalized = []
            for r in payload.blocked_dates:
                s_dt = parse_ymd(r.start)
                e_dt = parse_ymd(r.end)
                if e_dt < s_dt:
                    raise HTTPException(status_code=400, detail="Blocked end date cannot precede start date.")
                normalized.append({"start": r.start, "end": r.end, "reason": r.reason or "Owner blocked"})
            product.blocked_dates_json = json.dumps(normalized)

        product.updated_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(product)
        return serialize_equipment(db, product)

    @staticmethod
    def deactivate_equipment(db: Session, equipment_id: int, actor: User) -> Dict[str, Any]:
        product = EquipmentService._ensure_owner(
            db.query(EquipmentProduct).filter(EquipmentProduct.id == equipment_id).first(), actor
        )
        active_rental = (
            db.query(EquipmentOrder)
            .filter(
                EquipmentOrder.product_id == product.id,
                EquipmentOrder.order_type == "RENTAL",
                EquipmentOrder.booking_status.in_(("CONFIRMED", "HANDOVER_COMPLETE")),
            )
            .first()
        )
        if active_rental:
            raise HTTPException(
                status_code=409,
                detail="Cannot deactivate equipment while an active confirmed or handed-over rental exists.",
            )
        product.is_active = False
        product.availability_status = "UNAVAILABLE"
        product.updated_at = datetime.now(timezone.utc)
        db.commit()
        return {"success": True, "id": product.id, "is_active": False, "message": "Equipment listing deactivated."}

    @staticmethod
    def _validate_rental_window_and_overlap(
        db: Session,
        product: EquipmentProduct,
        start_date: str,
        end_date: str,
        exclude_order_id: Optional[int] = None,
    ) -> None:
        if not product.is_active:
            raise HTTPException(status_code=400, detail="Equipment listing is inactive.")
        if (product.availability_status or "AVAILABLE").upper() in ("MAINTENANCE", "UNAVAILABLE"):
            raise HTTPException(
                status_code=409,
                detail=f"Equipment is currently marked as {product.availability_status}.",
            )
        if (product.listing_mode or "SALE").upper() not in ("RENT", "BOTH"):
            raise HTTPException(status_code=400, detail="This equipment is listed for sale only, not rental.")

        start_dt = parse_ymd(start_date)
        end_dt = parse_ymd(end_date)
        if end_dt < start_dt:
            raise HTTPException(status_code=400, detail="Return date cannot be earlier than start date.")
        if start_dt < date.today():
            raise HTTPException(status_code=400, detail="Rental start date cannot be in the past.")

        if product.available_from and start_date < product.available_from:
            raise HTTPException(
                status_code=400,
                detail=f"Equipment is available starting {product.available_from}.",
            )
        if product.available_to and end_date > product.available_to:
            raise HTTPException(
                status_code=400,
                detail=f"Equipment availability window ends on {product.available_to}.",
            )

        blocked = _safe_json_loads(product.blocked_dates_json, [])
        if isinstance(blocked, list):
            for blk in blocked:
                if ranges_overlap(start_date, end_date, str(blk.get("start", "")), str(blk.get("end", ""))):
                    raise HTTPException(
                        status_code=409,
                        detail=f"Dates overlap with owner-blocked maintenance/hold ({blk.get('start')} to {blk.get('end')}).",
                    )

        q = db.query(EquipmentOrder).filter(
            EquipmentOrder.product_id == product.id,
            EquipmentOrder.order_type == "RENTAL",
            EquipmentOrder.booking_status.in_(ACTIVE_BLOCKING_RENTAL_STATUSES),
        )
        if exclude_order_id:
            q = q.filter(EquipmentOrder.id != exclude_order_id)

        for existing in q.all():
            if existing.start_date and existing.end_date and ranges_overlap(
                start_date, end_date, existing.start_date, existing.end_date
            ):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Selected dates ({start_date} to {end_date}) overlap with confirmed rental #{existing.id} ({existing.start_date} to {existing.end_date}).",
                )

    @staticmethod
    def _compute_rental_pricing(
        product: EquipmentProduct,
        start_date: str,
        end_date: str,
        duration_unit: str,
        duration_count: Optional[int],
    ) -> Dict[str, Any]:
        unit = (duration_unit or "DAY").upper()
        start_dt = parse_ymd(start_date)
        end_dt = parse_ymd(end_date)
        days_inclusive = (end_dt - start_dt).days + 1

        if unit == "HOUR":
            if not product.hourly_rate or product.hourly_rate <= 0:
                raise HTTPException(status_code=400, detail="Hourly rate is not configured for this equipment.")
            count = int(duration_count or max(1, days_inclusive * 8))
            base_amount = round(float(product.hourly_rate) * count, 2)
        elif unit == "WEEK":
            if product.weekly_rate and product.weekly_rate > 0:
                count = max(1, int(ceil(days_inclusive / 7.0)))
                base_amount = round(float(product.weekly_rate) * count, 2)
            elif product.daily_rate and product.daily_rate > 0:
                unit = "DAY"
                count = days_inclusive
                base_amount = round(float(product.daily_rate) * count, 2)
            else:
                raise HTTPException(status_code=400, detail="Weekly or daily rental rate is not configured.")
        else:
            unit = "DAY"
            if product.daily_rate and product.daily_rate > 0:
                count = days_inclusive
                base_amount = round(float(product.daily_rate) * count, 2)
            elif product.weekly_rate and product.weekly_rate > 0:
                unit = "WEEK"
                count = max(1, int(ceil(days_inclusive / 7.0)))
                base_amount = round(float(product.weekly_rate) * count, 2)
            elif product.hourly_rate and product.hourly_rate > 0:
                unit = "HOUR"
                count = max(1, days_inclusive * 8)
                base_amount = round(float(product.hourly_rate) * count, 2)
            else:
                raise HTTPException(status_code=400, detail="Rental rates are not configured for this equipment.")

        delivery = float(product.delivery_charge or 0.0)
        total = round(base_amount + delivery, 2)
        return {
            "duration_unit": unit,
            "duration_count": count,
            "delivery_charge": delivery,
            "total_price": total,
        }

    @staticmethod
    def submit_rental_request(db: Session, equipment_id: int, requester: User, payload: Any) -> Dict[str, Any]:
        product = db.query(EquipmentProduct).filter(EquipmentProduct.id == equipment_id).first()
        if not product:
            raise HTTPException(status_code=404, detail="Equipment listing not found.")
        if product.owner_id and product.owner_id == requester.id and requester.role.upper() != "ADMIN":
            raise HTTPException(status_code=400, detail="Owners cannot rent their own equipment listing.")

        EquipmentService._validate_rental_window_and_overlap(db, product, payload.start_date, payload.end_date)
        pricing = EquipmentService._compute_rental_pricing(
            product, payload.start_date, payload.end_date, payload.duration_unit, payload.duration_count
        )

        order = EquipmentOrder(
            user_id=requester.id,
            owner_id=product.owner_id,
            product_id=product.id,
            order_type="RENTAL",
            quantity=1,
            start_date=payload.start_date,
            end_date=payload.end_date,
            duration_unit=pricing["duration_unit"],
            duration_count=pricing["duration_count"],
            delivery_charge=pricing["delivery_charge"],
            total_price=pricing["total_price"],
            reward_points_used=0,
            cash_amount=pricing["total_price"],
            order_status="Requested",
            booking_status="REQUESTED",
            payment_status="UNPAID (Pay on Handover / Manual)",
            is_demo_payment=False,
            shipping_address=payload.shipping_address.strip(),
            buyer_notes=payload.notes.strip() if payload.notes else None,
        )
        db.add(order)
        if product.owner_id:
            db.add(
                Notification(
                    user_id=product.owner_id,
                    title="New Equipment Rental Request",
                    message=f"{requester.name} requested {product.name} ({payload.start_date} to {payload.end_date}).",
                    notification_type="EQUIPMENT_REQUEST",
                    link="/equipment/owner",
                )
            )
        db.commit()
        db.refresh(order)
        return serialize_booking(order)

    @staticmethod
    def submit_purchase_request(db: Session, equipment_id: int, requester: User, payload: Any) -> Dict[str, Any]:
        product = db.query(EquipmentProduct).filter(EquipmentProduct.id == equipment_id).first()
        if not product or not product.is_active:
            raise HTTPException(status_code=404, detail="Equipment listing not found or inactive.")
        if (product.listing_mode or "SALE").upper() not in ("SALE", "BOTH"):
            raise HTTPException(status_code=400, detail="This equipment is listed for rent only, not purchase.")
        if product.owner_id and product.owner_id == requester.id and requester.role.upper() != "ADMIN":
            raise HTTPException(status_code=400, detail="Owners cannot purchase their own equipment listing.")
        if (product.stock_quantity or 0) < payload.quantity:
            raise HTTPException(status_code=409, detail=f"Only {product.stock_quantity or 0} unit(s) available in stock.")

        raw_sale_price = float(product.selling_price if product.selling_price is not None else product.price)
        unit_price = round(raw_sale_price * (1.0 - float(product.discount_percentage or 0.0) / 100.0), 2)
        delivery = float(product.delivery_charge or 0.0)
        subtotal = round(unit_price * payload.quantity, 2)
        total_price = round(subtotal + delivery, 2)

        points_to_use = int(payload.points_to_redeem or 0)
        max_redeem = int(product.reward_points_accepted or 0) * payload.quantity
        if points_to_use > max_redeem:
            points_to_use = max_redeem

        if points_to_use > 0:
            if requester.role.upper() != "FARMER":
                raise HTTPException(status_code=400, detail="Loyalty points redemption is available for registered farmers.")
            balance = RewardsService.get_farmer_balance(db, requester.id)
            if points_to_use > balance:
                raise HTTPException(status_code=400, detail=f"Insufficient reward points (available: {balance}).")
            RewardsService.redeem_points(
                db=db,
                farmer_id=requester.id,
                points_to_redeem=points_to_use,
                reference_id=f"equip_req_{product.id}_{uuid.uuid4().hex[:6]}",
                description=f"Loyalty discount applied on {product.name} request",
            )

        cash_amount = max(0.0, round(total_price - points_to_use, 2))
        order = EquipmentOrder(
            user_id=requester.id,
            owner_id=product.owner_id,
            product_id=product.id,
            order_type="PURCHASE",
            quantity=payload.quantity,
            duration_unit=None,
            duration_count=1,
            delivery_charge=delivery,
            total_price=total_price,
            reward_points_used=points_to_use,
            cash_amount=cash_amount,
            order_status="Requested",
            booking_status="REQUESTED",
            payment_status="UNPAID (Payment on Handover / Manual)",
            is_demo_payment=False,
            shipping_address=payload.shipping_address.strip(),
            buyer_notes=payload.notes.strip() if payload.notes else None,
        )
        db.add(order)
        if product.owner_id:
            db.add(
                Notification(
                    user_id=product.owner_id,
                    title="New Equipment Purchase Request",
                    message=f"{requester.name} requested {payload.quantity}x {product.name} (₹{cash_amount:,.2f}).",
                    notification_type="EQUIPMENT_REQUEST",
                    link="/equipment/owner",
                )
            )
        db.commit()
        db.refresh(order)
        return serialize_booking(order)

    @staticmethod
    def _refund_points_if_used(db: Session, order: EquipmentOrder, reason: str) -> None:
        if (order.reward_points_used or 0) > 0:
            RewardsService.award_points_once(
                db=db,
                farmer_id=order.user_id,
                points=int(order.reward_points_used),
                activity_type="EQUIPMENT_REFUND",
                reference_id=f"equip_refund_{order.id}",
                description=f"Points refunded for equipment request #{order.id}: {reason}",
            )

    @staticmethod
    def _begin_locked_equipment_tx(db: Session, product_id: int) -> EquipmentProduct:
        dialect = db.bind.dialect.name if db.bind else ""
        if dialect == "sqlite":
            # Start an immediate write transaction so concurrent approvals/confirmations serialize cleanly
            db.rollback()
            db.execute(text("BEGIN IMMEDIATE"))
            product = db.query(EquipmentProduct).filter(EquipmentProduct.id == product_id).first()
        else:
            product = (
                db.query(EquipmentProduct)
                .filter(EquipmentProduct.id == product_id)
                .with_for_update()
                .first()
            )
        if not product:
            db.rollback()
            raise HTTPException(status_code=404, detail="Equipment listing not found.")
        return product

    @staticmethod
    def approve_request(db: Session, order_id: int, actor: User, notes: Optional[str] = None) -> Dict[str, Any]:
        order_peek = db.query(EquipmentOrder).filter(EquipmentOrder.id == order_id).first()
        if not order_peek:
            raise HTTPException(status_code=404, detail="Equipment request not found.")
        product_id = order_peek.product_id

        product = EquipmentService._begin_locked_equipment_tx(db, product_id)
        EquipmentService._ensure_owner(product, actor)
        order = db.query(EquipmentOrder).filter(EquipmentOrder.id == order_id).first()
        if not order:
            db.rollback()
            raise HTTPException(status_code=404, detail="Equipment request not found.")
        if order.booking_status != "REQUESTED":
            db.rollback()
            raise HTTPException(status_code=400, detail=f"Request cannot be approved from status {order.booking_status}.")

        now = datetime.now(timezone.utc)
        if order.order_type == "RENTAL":
            try:
                EquipmentService._validate_rental_window_and_overlap(
                    db, product, order.start_date, order.end_date, exclude_order_id=order.id
                )
            except HTTPException:
                db.rollback()
                raise
        else:
            if (product.stock_quantity or 0) < (order.quantity or 1):
                db.rollback()
                raise HTTPException(status_code=409, detail="Insufficient equipment stock available for approval.")

        updated = (
            db.query(EquipmentOrder)
            .filter(EquipmentOrder.id == order.id, EquipmentOrder.booking_status == "REQUESTED")
            .update(
                {
                    "booking_status": "APPROVED",
                    "order_status": "Approved",
                    "owner_notes": notes.strip() if notes else order.owner_notes,
                    "approved_at": now,
                    "updated_at": now,
                },
                synchronize_session=False,
            )
        )
        if updated == 0:
            db.rollback()
            raise HTTPException(status_code=409, detail="Booking status changed concurrently. Refresh and retry.")

        db.add(
            Notification(
                user_id=order.user_id,
                title="Equipment Request Approved!",
                message=f"Owner approved your {order.order_type.lower()} request for {product.name}. Please confirm to lock your booking.",
                notification_type="EQUIPMENT_APPROVED",
                link="/equipment",
            )
        )
        db.commit()
        db.refresh(order)
        return serialize_booking(order)

    @staticmethod
    def reject_request(db: Session, order_id: int, actor: User, reason: Optional[str] = None) -> Dict[str, Any]:
        order = db.query(EquipmentOrder).filter(EquipmentOrder.id == order_id).first()
        if not order:
            raise HTTPException(status_code=404, detail="Equipment request not found.")
        product = EquipmentService._ensure_owner(order.product, actor)
        if order.booking_status not in ("REQUESTED", "APPROVED"):
            raise HTTPException(status_code=400, detail=f"Cannot reject booking in status {order.booking_status}.")

        now = datetime.now(timezone.utc)
        order.booking_status = "REJECTED"
        order.order_status = "Rejected"
        order.rejection_reason = (reason or "Unavailable or declined by owner").strip()
        order.updated_at = now
        EquipmentService._refund_points_if_used(db, order, order.rejection_reason)

        db.add(
            Notification(
                user_id=order.user_id,
                title="Equipment Request Declined",
                message=f"Your {order.order_type.lower()} request for {product.name} was declined ({order.rejection_reason}).",
                notification_type="EQUIPMENT_REJECTED",
                link="/equipment",
            )
        )
        db.commit()
        db.refresh(order)
        return serialize_booking(order)

    @staticmethod
    def confirm_booking(db: Session, order_id: int, actor: User, notes: Optional[str] = None) -> Dict[str, Any]:
        order_peek = db.query(EquipmentOrder).filter(EquipmentOrder.id == order_id).first()
        if not order_peek:
            raise HTTPException(status_code=404, detail="Equipment booking not found.")
        if order_peek.user_id != actor.id and actor.role.upper() != "ADMIN":
            raise HTTPException(status_code=403, detail="Only the requester can confirm this approved booking.")

        product = EquipmentService._begin_locked_equipment_tx(db, order_peek.product_id)
        order = db.query(EquipmentOrder).filter(EquipmentOrder.id == order_id).first()
        if not order:
            db.rollback()
            raise HTTPException(status_code=404, detail="Equipment booking not found.")
        if order.booking_status != "APPROVED":
            db.rollback()
            raise HTTPException(status_code=400, detail=f"Booking must be APPROVED by owner before confirmation (current: {order.booking_status}).")

        now = datetime.now(timezone.utc)
        if order.order_type == "RENTAL":
            try:
                EquipmentService._validate_rental_window_and_overlap(
                    db, product, order.start_date, order.end_date, exclude_order_id=order.id
                )
            except HTTPException:
                db.rollback()
                raise
        else:
            if (product.stock_quantity or 0) < (order.quantity or 1):
                db.rollback()
                raise HTTPException(status_code=409, detail="Insufficient stock remaining to confirm order.")
            product.stock_quantity = max(0, int(product.stock_quantity) - int(order.quantity or 1))

        updated = (
            db.query(EquipmentOrder)
            .filter(EquipmentOrder.id == order.id, EquipmentOrder.booking_status == "APPROVED")
            .update(
                {
                    "booking_status": "CONFIRMED",
                    "order_status": "Confirmed",
                    "payment_status": "CONFIRMED (Pay on Handover / Offline)",
                    "confirmed_at": now,
                    "buyer_notes": notes.strip() if notes else order.buyer_notes,
                    "updated_at": now,
                },
                synchronize_session=False,
            )
        )
        if updated == 0:
            db.rollback()
            raise HTTPException(status_code=409, detail="Concurrent update detected while confirming booking.")

        if product.owner_id:
            db.add(
                Notification(
                    user_id=product.owner_id,
                    title="Booking Confirmed by Farmer!",
                    message=f"{actor.name} confirmed {order.order_type.lower()} booking #{order.id} for {product.name}.",
                    notification_type="EQUIPMENT_CONFIRMED",
                    link="/equipment/owner",
                )
            )
        db.commit()
        db.refresh(order)
        return serialize_booking(order)

    @staticmethod
    def confirm_handover(db: Session, order_id: int, actor: User, notes: Optional[str] = None) -> Dict[str, Any]:
        order = db.query(EquipmentOrder).filter(EquipmentOrder.id == order_id).first()
        if not order:
            raise HTTPException(status_code=404, detail="Equipment booking not found.")
        product = EquipmentService._ensure_owner(order.product, actor)
        if order.booking_status not in ("CONFIRMED", "PAYMENT_CONFIRMED"):
            raise HTTPException(
                status_code=400,
                detail=f"Booking must be CONFIRMED or PAYMENT_CONFIRMED before handover (current: {order.booking_status}).",
            )

        now = datetime.now(timezone.utc)
        order.booking_status = "HANDOVER_COMPLETE"
        order.order_status = "Handed Over"
        order.handover_at = now
        order.handover_notes = (notes or "Equipment handed over cleanly").strip()
        order.updated_at = now

        db.add(
            Notification(
                user_id=order.user_id,
                title="Equipment Handed Over",
                message=f"Owner marked {product.name} (Booking #{order.id}) as handed over.",
                notification_type="EQUIPMENT_HANDOVER",
                link="/equipment",
            )
        )
        db.commit()
        db.refresh(order)
        return serialize_booking(order)

    @staticmethod
    def confirm_return(
        db: Session,
        order_id: int,
        actor: User,
        return_condition: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> Dict[str, Any]:
        order = db.query(EquipmentOrder).filter(EquipmentOrder.id == order_id).first()
        if not order:
            raise HTTPException(status_code=404, detail="Equipment booking not found.")
        product = EquipmentService._ensure_owner(order.product, actor)
        if order.order_type != "RENTAL":
            raise HTTPException(status_code=400, detail="Return step applies only to rental bookings.")
        if order.booking_status != "HANDOVER_COMPLETE":
            raise HTTPException(status_code=400, detail=f"Rental must be HANDOVER_COMPLETE before return (current: {order.booking_status}).")

        now = datetime.now(timezone.utc)
        order.booking_status = "RETURNED"
        order.order_status = "Returned"
        order.returned_at = now
        order.return_condition = (return_condition or "Good Condition").strip()
        order.return_notes = (notes or "Returned by farmer").strip()
        order.updated_at = now

        db.add(
            Notification(
                user_id=order.user_id,
                title="Equipment Return Recorded",
                message=f"Return recorded for {product.name} (#{order.id}) — condition: {order.return_condition}.",
                notification_type="EQUIPMENT_RETURNED",
                link="/equipment",
            )
        )
        db.commit()
        db.refresh(order)
        return serialize_booking(order)

    @staticmethod
    def complete_booking(db: Session, order_id: int, actor: User, notes: Optional[str] = None) -> Dict[str, Any]:
        order = db.query(EquipmentOrder).filter(EquipmentOrder.id == order_id).first()
        if not order:
            raise HTTPException(status_code=404, detail="Equipment booking not found.")
        product = EquipmentService._ensure_owner(order.product, actor)

        allowed_prev = ("RETURNED",) if order.order_type == "RENTAL" else ("HANDOVER_COMPLETE", "CONFIRMED", "PAYMENT_CONFIRMED")
        if order.booking_status not in allowed_prev:
            raise HTTPException(
                status_code=400,
                detail=f"Cannot close booking from status {order.booking_status}. Expected {', '.join(allowed_prev)}.",
            )

        now = datetime.now(timezone.utc)
        order.booking_status = "COMPLETED"
        order.order_status = "Completed"
        if order.payment_status != "PAID":
            order.payment_status = "SETTLED ON HANDOVER (Manual/Direct)"
        order.completed_at = now
        if notes:
            order.owner_notes = f"{order.owner_notes or ''}\n[Completed]: {notes}".strip()
        order.updated_at = now

        db.add(
            Notification(
                user_id=order.user_id,
                title="Equipment Booking Closed & Completed",
                message=f"Your {order.order_type.lower()} for {product.name} (#{order.id}) is now marked COMPLETED.",
                notification_type="EQUIPMENT_COMPLETED",
                link="/equipment",
            )
        )
        db.commit()
        db.refresh(order)
        return serialize_booking(order)

    @staticmethod
    def cancel_booking(db: Session, order_id: int, actor: User, reason: Optional[str] = None) -> Dict[str, Any]:
        order = db.query(EquipmentOrder).filter(EquipmentOrder.id == order_id).first()
        if not order:
            raise HTTPException(status_code=404, detail="Equipment booking not found.")
        product = order.product
        is_owner = bool(product and product.owner_id == actor.id)
        if order.user_id != actor.id and not is_owner and actor.role.upper() != "ADMIN":
            raise HTTPException(status_code=403, detail="Not authorized to cancel this booking.")
        if order.booking_status in ("HANDOVER_COMPLETE", "RETURNED", "COMPLETED", "REJECTED", "CANCELLED"):
            raise HTTPException(status_code=400, detail=f"Cannot cancel booking in status {order.booking_status}.")

        now = datetime.now(timezone.utc)
        was_confirmed_purchase = order.order_type == "PURCHASE" and order.booking_status == "CONFIRMED"
        order.booking_status = "CANCELLED"
        order.order_status = "Cancelled"
        order.rejection_reason = (reason or "Cancelled").strip()
        order.updated_at = now

        if was_confirmed_purchase and product:
            product.stock_quantity = int(product.stock_quantity or 0) + int(order.quantity or 1)
        EquipmentService._refund_points_if_used(db, order, order.rejection_reason)

        db.commit()
        db.refresh(order)
        return serialize_booking(order)

    @staticmethod
    def add_maintenance_log(db: Session, equipment_id: int, actor: User, payload: Any) -> Dict[str, Any]:
        product = EquipmentService._ensure_owner(
            db.query(EquipmentProduct).filter(EquipmentProduct.id == equipment_id).first(), actor
        )
        parse_ymd(payload.maintenance_date)
        log = EquipmentMaintenanceLog(
            equipment_id=product.id,
            owner_id=actor.id,
            maintenance_date=payload.maintenance_date,
            title=payload.title.strip(),
            description=payload.description.strip() if payload.description else None,
            cost=float(payload.cost or 0.0),
            status=(payload.status or "COMPLETED").upper(),
        )
        db.add(log)
        db.commit()
        db.refresh(log)
        return {
            "id": log.id,
            "equipment_id": log.equipment_id,
            "equipment_name": product.name,
            "owner_id": log.owner_id,
            "maintenance_date": log.maintenance_date,
            "title": log.title,
            "description": log.description,
            "cost": log.cost,
            "status": log.status,
            "created_at": log.created_at,
        }

    @staticmethod
    def list_maintenance_logs(db: Session, equipment_id: int, actor: User) -> List[Dict[str, Any]]:
        product = EquipmentService._ensure_owner(
            db.query(EquipmentProduct).filter(EquipmentProduct.id == equipment_id).first(), actor
        )
        logs = (
            db.query(EquipmentMaintenanceLog)
            .filter(EquipmentMaintenanceLog.equipment_id == product.id)
            .order_by(desc(EquipmentMaintenanceLog.maintenance_date), desc(EquipmentMaintenanceLog.id))
            .all()
        )
        return [
            {
                "id": l.id,
                "equipment_id": l.equipment_id,
                "equipment_name": product.name,
                "owner_id": l.owner_id,
                "maintenance_date": l.maintenance_date,
                "title": l.title,
                "description": l.description,
                "cost": l.cost,
                "status": l.status,
                "created_at": l.created_at,
            }
            for l in logs
        ]
