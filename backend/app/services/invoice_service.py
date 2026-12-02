"""Verified Cashfree Transaction Receipt / Invoice Service & Private PDF Generator.

SECURITY & ACCURACY RULES:
- Never generate a paid invoice for CREATED, PENDING, FAILED, CANCELLED, or EXPIRED payments.
- One unique Invoice per verified PaymentRecord (idempotent on duplicate webhooks/calls).
- Zero fabricated GSTINs, addresses, tax rates, or payment references: uses actual DB & Cashfree fields only.
- PDFs are written to private storage outside /uploads and served strictly after ownership/admin checks.
- Distinguishes Buyer Payment Status (PAID) from Seller Settlement Status cleanly.
"""

from __future__ import annotations

import hashlib
import os
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

import fitz  # PyMuPDF
from fastapi import HTTPException
from fastapi.responses import FileResponse
from sqlalchemy import desc, or_
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.models import (
    CashfreeVendor,
    Invoice,
    InvoiceAuditLog,
    InvoiceItem,
    PaymentRecord,
    User,
)

PRIVATE_INVOICES_DIR = os.path.join(settings.PRIVATE_STORAGE_DIR, "invoices")
VERIFIED_PAID_STATUSES = ("PAID", "PARTIALLY_REFUNDED", "REFUNDED")


def _is_verified_paid_payment(payment: PaymentRecord) -> bool:
    st = (payment.payment_status or "").upper()
    if st in VERIFIED_PAID_STATUSES:
        return True
    if st == "REFUND_PENDING" and payment.verified_at is not None:
        return True
    return False


def _fmt_money(amount: Optional[float], currency: str = "INR") -> str:
    val = float(amount or 0.0)
    return f"{currency} {val:,.2f}"


def _fmt_dt(dt: Optional[datetime]) -> str:
    if not dt:
        return "N/A"
    aware = dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    return aware.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def _safe_str(val: Optional[str], fallback: str = "") -> str:
    if val is None:
        return fallback
    return str(val).strip()


class InvoiceService:
    @staticmethod
    def serialize_invoice(inv: Invoice) -> Dict[str, Any]:
        refunds_list = []
        if inv.payment and inv.payment.refunds:
            for r in inv.payment.refunds:
                refunds_list.append(
                    {
                        "id": r.id,
                        "refund_id": r.refund_id,
                        "cf_refund_id": r.cf_refund_id,
                        "refund_amount": float(r.refund_amount or 0.0),
                        "currency": r.currency or "INR",
                        "reason": r.reason,
                        "refund_status": r.refund_status,
                        "created_at": r.created_at,
                    }
                )

        return {
            "id": inv.id,
            "invoice_number": inv.invoice_number,
            "version": inv.version,
            "document_title": inv.document_title,
            "invoice_status": inv.invoice_status,
            "payment_id": inv.payment_id,
            "payment_type": inv.payment_type,
            "order_number": inv.order_number,
            "cashfree_order_id": inv.cashfree_order_id,
            "cashfree_payment_id": inv.cashfree_payment_id,
            "crop_transaction_id": inv.crop_transaction_id,
            "equipment_order_id": inv.equipment_order_id,
            "buyer_user_id": inv.buyer_user_id,
            "seller_user_id": inv.seller_user_id,
            "buyer_name": inv.buyer_name,
            "buyer_business_name": inv.buyer_business_name,
            "buyer_address": inv.buyer_address,
            "buyer_mobile": inv.buyer_mobile,
            "buyer_email": inv.buyer_email,
            "buyer_gstin": inv.buyer_gstin,
            "seller_name": inv.seller_name,
            "seller_business_name": inv.seller_business_name,
            "seller_address": inv.seller_address,
            "seller_mobile": inv.seller_mobile,
            "seller_email": inv.seller_email,
            "seller_gstin": inv.seller_gstin,
            "subtotal": float(inv.subtotal or 0.0),
            "delivery_charge": float(inv.delivery_charge or 0.0),
            "platform_charge": float(inv.platform_charge or 0.0),
            "discount_amount": float(inv.discount_amount or 0.0),
            "tax_amount": float(inv.tax_amount or 0.0),
            "tax_label": inv.tax_label,
            "total_paid_amount": float(inv.total_paid_amount or 0.0),
            "currency": inv.currency or "INR",
            "payment_method": inv.payment_method,
            "payment_status": inv.payment_status,
            "order_status": inv.order_status,
            "settlement_status": inv.settlement_status or "NOT_ENABLED",
            "transaction_at": inv.transaction_at,
            "issued_at": inv.issued_at,
            "pdf_sha256": inv.pdf_sha256,
            "items": [
                {
                    "id": it.id,
                    "item_name": it.item_name,
                    "variety": it.variety,
                    "quantity": float(it.quantity),
                    "unit": it.unit,
                    "unit_price": float(it.unit_price),
                    "line_total": float(it.line_total),
                }
                for it in (inv.items or [])
            ],
            "refunds": refunds_list,
            "audit_logs": [
                {
                    "id": lg.id,
                    "action": lg.action,
                    "details": lg.details,
                    "actor_user_id": lg.actor_user_id,
                    "created_at": lg.created_at,
                }
                for lg in (inv.audit_logs or [])
            ],
            "download_url": f"/api/invoices/{inv.id}/download",
        }

    @staticmethod
    def _extract_parties_and_items(
        db: Session,
        payment: PaymentRecord,
    ) -> Tuple[Dict[str, Any], Dict[str, Any], str, str, List[Dict[str, Any]]]:
        """Extract genuine buyer, seller, order number/status, and item details from DB records."""
        payer: Optional[User] = payment.payer or db.query(User).filter(User.id == payment.payer_user_id).first()
        seller: Optional[User] = payment.seller or (
            db.query(User).filter(User.id == payment.seller_user_id).first() if payment.seller_user_id else None
        )

        buyer_business = None
        buyer_address = None
        buyer_gstin = None
        if payer and payer.buyer_profile:
            bp = payer.buyer_profile
            buyer_business = _safe_str(bp.business_name) or None
            buyer_address = _safe_str(bp.business_address) or _safe_str(bp.business_location) or None
            buyer_gstin = _safe_str(bp.gst_number) or None

        seller_business = None
        seller_address = seller.location if seller else None
        seller_gstin = None
        if seller:
            if seller.farmer_profile and seller.farmer_profile.farm_name:
                seller_business = _safe_str(seller.farmer_profile.farm_name) or None
            if seller.equipment_owner_profile:
                eop = seller.equipment_owner_profile
                seller_business = _safe_str(eop.business_name) or seller_business
                seller_address = _safe_str(eop.address) or seller_address
                if _safe_str(eop.gst_or_reg_number):
                    seller_gstin = _safe_str(eop.gst_or_reg_number)
            vendor = db.query(CashfreeVendor).filter(CashfreeVendor.user_id == seller.id).first()
            if vendor and _safe_str(vendor.gst_number) and not seller_gstin:
                seller_gstin = _safe_str(vendor.gst_number)

        order_number = payment.cashfree_order_id
        order_status = "CONFIRMED"
        items: List[Dict[str, Any]] = []

        if payment.crop_transaction:
            tx = payment.crop_transaction
            order_number = tx.order_number or tx.receipt_number or payment.cashfree_order_id
            order_status = tx.delivery_status or tx.order_confirmation_status or tx.transaction_status or "CONFIRMED"
            if tx.shipping_address:
                buyer_address = tx.shipping_address
            elif tx.pickup_location and not buyer_address:
                buyer_address = f"Pickup / Mandi: {tx.pickup_location}"
            listing = tx.listing
            if listing and listing.location and not seller_address:
                seller_address = listing.location
            qty = float(tx.quantity or 1.0)
            unit_price = float(tx.agreed_price or 0.0)
            items.append(
                {
                    "item_name": listing.crop_name if listing else "Agricultural Produce",
                    "variety": _safe_str(listing.quality) if listing else None,
                    "quantity": qty,
                    "unit": tx.unit or (listing.unit if listing else "quintal"),
                    "unit_price": unit_price,
                    "line_total": round(qty * unit_price, 2),
                }
            )
        elif payment.equipment_order:
            eq = payment.equipment_order
            order_number = f"EQ-{eq.id}"
            order_status = eq.booking_status or eq.order_status or "PAYMENT_CONFIRMED"
            if eq.shipping_address:
                buyer_address = eq.shipping_address
            prod = eq.product
            if prod and prod.location and not seller_address:
                seller_address = prod.location
            qty = float(eq.quantity or 1)
            if (eq.order_type or "").upper() == "RENTAL":
                unit_lbl = (eq.duration_unit or "DAY").lower()
                dur = float(eq.duration_count or 1)
                unit_price = round(float(payment.base_amount or 0.0) / max(1.0, dur), 2)
                spec_str = f"Rental: {eq.start_date or ''} to {eq.end_date or ''}".strip()
                items.append(
                    {
                        "item_name": f"{prod.name} (Equipment Rental)" if prod else "Equipment Rental",
                        "variety": spec_str or None,
                        "quantity": dur,
                        "unit": unit_lbl,
                        "unit_price": unit_price,
                        "line_total": float(payment.base_amount or 0.0),
                    }
                )
            else:
                unit_price = round(float(payment.base_amount or 0.0) / max(1.0, qty), 2)
                spec_parts = [prod.brand, prod.model_name] if prod else []
                spec_str = " ".join([x for x in spec_parts if x]) or None
                items.append(
                    {
                        "item_name": prod.name if prod else "Agricultural Equipment",
                        "variety": spec_str,
                        "quantity": qty,
                        "unit": "unit",
                        "unit_price": unit_price,
                        "line_total": float(payment.base_amount or 0.0),
                    }
                )

        if not buyer_address and payer:
            buyer_address = payer.location

        buyer_info = {
            "name": payer.name if payer else f"User #{payment.payer_user_id}",
            "business_name": buyer_business,
            "address": buyer_address,
            "mobile": payer.mobile if payer else None,
            "email": payer.email if payer else None,
            "gstin": buyer_gstin,
        }
        seller_info = {
            "name": seller.name if seller else "Verified Seller",
            "business_name": seller_business,
            "address": seller_address,
            "mobile": seller.mobile if seller else None,
            "email": seller.email if seller else None,
            "gstin": seller_gstin,
        }
        return buyer_info, seller_info, order_number, order_status, items

    @staticmethod
    def _render_pdf(inv: Invoice) -> Tuple[str, str]:
        """Render clean vector Transaction Receipt PDF onto private storage using PyMuPDF."""
        os.makedirs(PRIVATE_INVOICES_DIR, exist_ok=True)
        filename = f"{inv.invoice_number}_v{inv.version}.pdf"
        pdf_path = os.path.join(PRIVATE_INVOICES_DIR, filename)

        doc = fitz.open()
        page = doc.new_page(width=595, height=842)  # A4

        forest = (0.106, 0.263, 0.196)     # #1B4332
        leaf_bg = (0.937, 0.969, 0.945)    # #EFF7F1
        amber_bg = (0.996, 0.965, 0.890)
        border_col = (0.82, 0.85, 0.83)
        dark_text = (0.12, 0.14, 0.13)
        muted_text = (0.38, 0.42, 0.40)
        white = (1.0, 1.0, 1.0)
        emerald_text = (0.04, 0.45, 0.24)
        red_text = (0.72, 0.12, 0.15)

        # Header banner
        page.draw_rect(fitz.Rect(0, 0, 595, 96), color=forest, fill=forest)
        page.insert_text((36, 38), "AgriConnect AI", fontsize=20, fontname="hebo", color=white)
        page.insert_text((36, 56), "Intelligent Farmer-to-Market Direct Trading & Supply Chain Platform", fontsize=8.5, fontname="helv", color=(0.82, 0.93, 0.85))
        page.insert_text((36, 72), "Verified Cashfree Payment Transaction Receipt (Non-Tax Receipt unless GSTIN listed)", fontsize=7.5, fontname="helv", color=(0.91, 0.77, 0.42))

        title_lbl = inv.document_title.upper()
        page.insert_text((390, 38), title_lbl, fontsize=13, fontname="hebo", color=(0.91, 0.77, 0.42))
        page.insert_text((390, 56), f"Receipt No: {inv.invoice_number}", fontsize=8.5, fontname="hebo", color=white)
        page.insert_text((390, 70), f"Version: v{inv.version}  |  Status: {inv.invoice_status}", fontsize=8, fontname="helv", color=white)

        y = 114
        # Metadata & Payment Reference strip
        meta_rect = fitz.Rect(36, y, 559, y + 72)
        page.draw_rect(meta_rect, color=border_col, fill=leaf_bg, width=0.8)
        page.insert_text((48, y + 18), f"Order ID: {inv.order_number}", fontsize=9, fontname="hebo", color=dark_text)
        page.insert_text((48, y + 34), f"Transaction Type: {inv.payment_type.replace('_', ' ')}", fontsize=8.5, fontname="helv", color=dark_text)
        page.insert_text((48, y + 50), f"Transaction Date: {_fmt_dt(inv.transaction_at or inv.issued_at)}", fontsize=8.5, fontname="helv", color=muted_text)
        page.insert_text((48, y + 63), f"Receipt Issued: {_fmt_dt(inv.issued_at)}", fontsize=8, fontname="helv", color=muted_text)

        page.insert_text((315, y + 18), f"Cashfree Order Ref: {inv.cashfree_order_id}", fontsize=8.5, fontname="hebo", color=dark_text)
        page.insert_text((315, y + 34), f"Cashfree Payment ID: {inv.cashfree_payment_id or 'Recorded on Verification'}", fontsize=8.5, fontname="helv", color=dark_text)
        page.insert_text((315, y + 50), f"Payment Method: {inv.payment_method or 'Cashfree Online PG'}", fontsize=8.5, fontname="helv", color=dark_text)
        status_col = red_text if "REFUND" in inv.payment_status else emerald_text
        page.insert_text((315, y + 63), f"Buyer Payment: {inv.payment_status}   |   Order: {inv.order_status}", fontsize=8.5, fontname="hebo", color=status_col)

        y += 88
        # Two-column Buyer & Seller cards
        box_h = 118
        left_rect = fitz.Rect(36, y, 290, y + box_h)
        right_rect = fitz.Rect(304, y, 559, y + box_h)
        page.draw_rect(left_rect, color=border_col, width=0.8)
        page.draw_rect(right_rect, color=border_col, width=0.8)

        page.insert_text((46, y + 16), "BUYER / PAYER DETAILS", fontsize=8, fontname="hebo", color=forest)
        by = y + 31
        page.insert_text((46, by), inv.buyer_name[:38], fontsize=9.5, fontname="hebo", color=dark_text)
        by += 13
        if inv.buyer_business_name and inv.buyer_business_name != inv.buyer_name:
            page.insert_text((46, by), f"Business: {inv.buyer_business_name[:34]}", fontsize=8, fontname="helv", color=dark_text)
            by += 12
        if inv.buyer_mobile:
            page.insert_text((46, by), f"Mobile: {inv.buyer_mobile}", fontsize=8, fontname="helv", color=muted_text)
            by += 12
        if inv.buyer_email:
            page.insert_text((46, by), f"Email: {inv.buyer_email[:36]}", fontsize=8, fontname="helv", color=muted_text)
            by += 12
        if inv.buyer_gstin:
            page.insert_text((46, by), f"GSTIN: {inv.buyer_gstin}", fontsize=8, fontname="hebo", color=dark_text)
            by += 12
        if inv.buyer_address:
            page.insert_textbox(fitz.Rect(46, by - 9, 282, y + box_h - 4), f"Address: {inv.buyer_address}", fontsize=7.8, fontname="helv", color=muted_text)

        page.insert_text((314, y + 16), "SELLER / FARMER DETAILS", fontsize=8, fontname="hebo", color=forest)
        sy = y + 31
        page.insert_text((314, sy), inv.seller_name[:38], fontsize=9.5, fontname="hebo", color=dark_text)
        sy += 13
        if inv.seller_business_name and inv.seller_business_name != inv.seller_name:
            page.insert_text((314, sy), f"Enterprise: {inv.seller_business_name[:34]}", fontsize=8, fontname="helv", color=dark_text)
            sy += 12
        if inv.seller_mobile:
            page.insert_text((314, sy), f"Mobile: {inv.seller_mobile}", fontsize=8, fontname="helv", color=muted_text)
            sy += 12
        if inv.seller_email:
            page.insert_text((314, sy), f"Email: {inv.seller_email[:36]}", fontsize=8, fontname="helv", color=muted_text)
            sy += 12
        if inv.seller_gstin:
            page.insert_text((314, sy), f"GSTIN: {inv.seller_gstin}", fontsize=8, fontname="hebo", color=dark_text)
            sy += 12
        if inv.seller_address:
            page.insert_textbox(fitz.Rect(314, sy - 9, 550, y + box_h - 4), f"Location: {inv.seller_address}", fontsize=7.8, fontname="helv", color=muted_text)

        y += box_h + 18
        # Line Items Table Header
        page.draw_rect(fitz.Rect(36, y, 559, y + 24), color=forest, fill=forest)
        page.insert_text((46, y + 15), "Item / Crop Description", fontsize=8.5, fontname="hebo", color=white)
        page.insert_text((238, y + 15), "Variety / Spec", fontsize=8.5, fontname="hebo", color=white)
        page.insert_text((345, y + 15), "Quantity", fontsize=8.5, fontname="hebo", color=white)
        page.insert_text((415, y + 15), "Unit Price", fontsize=8.5, fontname="hebo", color=white)
        page.insert_text((490, y + 15), "Line Total", fontsize=8.5, fontname="hebo", color=white)

        y += 24
        for item in (inv.items or []):
            page.draw_rect(fitz.Rect(36, y, 559, y + 28), color=border_col, width=0.6)
            page.insert_text((46, y + 17), item.item_name[:34], fontsize=8.5, fontname="hebo", color=dark_text)
            page.insert_text((238, y + 17), (item.variety or "—")[:18], fontsize=8, fontname="helv", color=muted_text)
            page.insert_text((345, y + 17), f"{item.quantity:g} {item.unit}", fontsize=8.5, fontname="helv", color=dark_text)
            page.insert_text((415, y + 17), _fmt_money(item.unit_price, inv.currency), fontsize=8.5, fontname="helv", color=dark_text)
            page.insert_text((488, y + 17), _fmt_money(item.line_total, inv.currency), fontsize=8.5, fontname="hebo", color=dark_text)
            y += 28

        y += 14
        # Financial Summary Box on right
        sum_rect = fitz.Rect(300, y, 559, y + 126)
        page.draw_rect(sum_rect, color=border_col, fill=(0.985, 0.988, 0.986), width=0.8)
        sy = y + 18
        page.insert_text((312, sy), "Subtotal:", fontsize=8.5, fontname="helv", color=muted_text)
        page.insert_text((468, sy), _fmt_money(inv.subtotal, inv.currency), fontsize=8.5, fontname="hebo", color=dark_text)
        sy += 16
        page.insert_text((312, sy), "Delivery & Handling:", fontsize=8.5, fontname="helv", color=muted_text)
        page.insert_text((468, sy), _fmt_money(inv.delivery_charge, inv.currency), fontsize=8.5, fontname="helv", color=dark_text)
        sy += 16
        page.insert_text((312, sy), "Platform / Service Fee:", fontsize=8.5, fontname="helv", color=muted_text)
        page.insert_text((468, sy), _fmt_money(inv.platform_charge, inv.currency), fontsize=8.5, fontname="helv", color=dark_text)
        sy += 16
        if float(inv.discount_amount or 0.0) > 0:
            page.insert_text((312, sy), "Loyalty / Discount:", fontsize=8.5, fontname="helv", color=emerald_text)
            page.insert_text((468, sy), f"- {_fmt_money(inv.discount_amount, inv.currency)}", fontsize=8.5, fontname="helv", color=emerald_text)
            sy += 16
        tax_lbl = inv.tax_label or "Tax (Not Configured):"
        page.insert_text((312, sy), tax_lbl[:28], fontsize=8, fontname="helv", color=muted_text)
        page.insert_text((468, sy), _fmt_money(inv.tax_amount, inv.currency), fontsize=8, fontname="helv", color=muted_text)

        page.draw_line(fitz.Point(312, y + 92), fitz.Point(548, y + 92), color=border_col, width=0.8)
        page.insert_text((312, y + 110), "TOTAL PAID AMOUNT:", fontsize=9.5, fontname="hebo", color=forest)
        page.insert_text((462, y + 110), _fmt_money(inv.total_paid_amount, inv.currency), fontsize=10, fontname="hebo", color=forest)

        # Left side Settlement & Compliance Note
        note_rect = fitz.Rect(36, y, 288, y + 126)
        page.draw_rect(note_rect, color=border_col, fill=amber_bg, width=0.8)
        page.insert_text((46, y + 18), "PAYMENT & SETTLEMENT NOTICE", fontsize=8, fontname="hebo", color=dark_text)
        page.insert_textbox(
            fitz.Rect(46, y + 26, 280, y + 120),
            f"Buyer Payment: {inv.payment_status} via Cashfree PG.\n"
            f"Seller Bank Settlement Status: {inv.settlement_status}.\n\n"
            "Note: Buyer payment verification confirms payment receipt on AgriConnect AI / Cashfree PG. "
            "Actual seller bank settlement depends on payout/Easy Split processing and is tracked separately.",
            fontsize=7.6,
            fontname="helv",
            color=dark_text,
        )

        y += 142
        # Refunds section if applicable
        if inv.payment and inv.payment.refunds:
            page.draw_rect(fitz.Rect(36, y, 559, y + 20 + 18 * len(inv.payment.refunds)), color=(0.92, 0.72, 0.72), fill=(0.996, 0.945, 0.945), width=0.8)
            page.insert_text((46, y + 14), "REFUND / CREDIT NOTE ADJUSTMENTS", fontsize=8, fontname="hebo", color=red_text)
            ry = y + 28
            for rf in inv.payment.refunds:
                page.insert_text(
                    (46, ry),
                    f"Refund {rf.refund_id}: {_fmt_money(rf.refund_amount, rf.currency)} | Status: {rf.refund_status} | Reason: {rf.reason[:55]}",
                    fontsize=7.8,
                    fontname="helv",
                    color=dark_text,
                )
                ry += 16
            y += 28 + 18 * len(inv.payment.refunds)

        # Footer
        page.draw_line(fitz.Point(36, 780), fitz.Point(559, 780), color=border_col, width=0.6)
        page.insert_text(
            (36, 796),
            "System-generated authentic transaction receipt from verified AgriConnect AI & Cashfree database records.",
            fontsize=7.5,
            fontname="helv",
            color=muted_text,
        )
        page.insert_text(
            (36, 809),
            f"Authorized Users Only (Buyer #{inv.buyer_user_id}, Seller #{inv.seller_user_id or 'N/A'})  |  Not valid unless Payment Status = PAID",
            fontsize=7.5,
            fontname="helv",
            color=muted_text,
        )

        doc.save(pdf_path)
        doc.close()

        with open(pdf_path, "rb") as f:
            sha = hashlib.sha256(f.read()).hexdigest()
        return pdf_path, sha

    @staticmethod
    def ensure_invoice_for_payment(
        db: Session,
        payment: PaymentRecord,
        *,
        force_regenerate: bool = False,
        reason: Optional[str] = None,
    ) -> Invoice:
        """Create (or update on refund) an authentic invoice strictly for verified PAID payments."""
        if not _is_verified_paid_payment(payment):
            raise HTTPException(
                status_code=400,
                detail=f"Paid invoice cannot be generated for unverified or non-paid payment (status: {payment.payment_status}).",
            )

        existing = db.query(Invoice).filter(Invoice.payment_id == payment.id).first()
        buyer_info, seller_info, order_number, order_status, items_data = InvoiceService._extract_parties_and_items(db, payment)

        doc_title = "Transaction Receipt"
        if buyer_info.get("gstin") and seller_info.get("gstin"):
            doc_title = "Tax Invoice / Transaction Receipt"

        now = datetime.now(timezone.utc)
        inv_status = (payment.payment_status or "PAID").upper()

        if existing:
            changed = force_regenerate or existing.invoice_status != inv_status or existing.order_status != order_status
            existing.invoice_status = inv_status
            existing.payment_status = payment.payment_status
            existing.order_status = order_status
            existing.settlement_status = payment.settlement_status or existing.settlement_status
            if payment.cf_payment_id:
                existing.cashfree_payment_id = payment.cf_payment_id
            if payment.payment_method:
                existing.payment_method = payment.payment_method
            existing.updated_at = now
            if changed or not os.path.exists(existing.pdf_path):
                if force_regenerate or existing.invoice_status in ("PARTIALLY_REFUNDED", "REFUNDED"):
                    existing.version = int(existing.version or 1) + 1
                pdf_path, sha = InvoiceService._render_pdf(existing)
                existing.pdf_path = pdf_path
                existing.pdf_sha256 = sha
                db.add(
                    InvoiceAuditLog(
                        invoice_id=existing.id,
                        actor_user_id=None,
                        action="REGENERATED_REFUND" if "REFUND" in inv_status else "UPDATED",
                        details=reason or f"Updated invoice v{existing.version} ({inv_status})",
                    )
                )
            db.commit()
            db.refresh(existing)
            return existing

        inv_number = f"RCT-{now.strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
        inv = Invoice(
            invoice_number=inv_number,
            version=1,
            document_title=doc_title,
            invoice_status=inv_status,
            payment_id=payment.id,
            payment_type=payment.payment_type,
            order_number=order_number,
            cashfree_order_id=payment.cashfree_order_id,
            cashfree_payment_id=payment.cf_payment_id,
            crop_transaction_id=payment.crop_transaction_id,
            equipment_order_id=payment.equipment_order_id,
            buyer_user_id=payment.payer_user_id,
            seller_user_id=payment.seller_user_id,
            buyer_name=buyer_info["name"],
            buyer_business_name=buyer_info["business_name"],
            buyer_address=buyer_info["address"],
            buyer_mobile=buyer_info["mobile"],
            buyer_email=buyer_info["email"],
            buyer_gstin=buyer_info["gstin"],
            seller_name=seller_info["name"],
            seller_business_name=seller_info["business_name"],
            seller_address=seller_info["address"],
            seller_mobile=seller_info["mobile"],
            seller_email=seller_info["email"],
            seller_gstin=seller_info["gstin"],
            subtotal=float(payment.base_amount or 0.0),
            delivery_charge=float(payment.delivery_charge or 0.0),
            platform_charge=float(payment.platform_charge or 0.0),
            discount_amount=float(payment.discount_amount or 0.0),
            tax_amount=0.0,
            tax_label=None,
            total_paid_amount=float(payment.total_amount or 0.0),
            currency=payment.currency or "INR",
            payment_method=payment.payment_method or payment.payment_group or "Cashfree PG",
            payment_status=payment.payment_status,
            order_status=order_status,
            settlement_status=payment.settlement_status or "NOT_ENABLED",
            transaction_at=payment.verified_at or payment.created_at or now,
            issued_at=now,
            pdf_path="",
        )
        db.add(inv)
        db.flush()

        for item_dict in items_data:
            db.add(InvoiceItem(invoice_id=inv.id, **item_dict))
        db.flush()
        db.refresh(inv)

        pdf_path, sha = InvoiceService._render_pdf(inv)
        inv.pdf_path = pdf_path
        inv.pdf_sha256 = sha

        db.add(
            InvoiceAuditLog(
                invoice_id=inv.id,
                actor_user_id=payment.payer_user_id,
                action="GENERATED",
                details=f"Verified payment {payment.cashfree_order_id} ({payment.payment_type}) generated receipt {inv.invoice_number}",
            )
        )
        db.commit()
        db.refresh(inv)
        return inv

    @staticmethod
    def _authorize_invoice_access(inv: Invoice, actor: User) -> None:
        if actor.role.upper() == "ADMIN":
            return
        if actor.id not in (inv.buyer_user_id, inv.seller_user_id):
            raise HTTPException(
                status_code=403,
                detail="Access denied: You are only authorized to access invoices for your own transactions.",
            )

    @staticmethod
    def get_invoice_for_payment_id(db: Session, payment_id: int, actor: User) -> Dict[str, Any]:
        payment = db.query(PaymentRecord).filter(PaymentRecord.id == payment_id).first()
        if not payment:
            raise HTTPException(status_code=404, detail="Payment record not found.")
        if actor.role.upper() != "ADMIN" and actor.id not in (payment.payer_user_id, payment.seller_user_id):
            raise HTTPException(status_code=403, detail="Access denied: Not authorized for this transaction.")
        if not _is_verified_paid_payment(payment):
            raise HTTPException(
                status_code=400,
                detail=f"Invoice unavailable: Payment status is {payment.payment_status}. Invoices are generated only after verified successful payment.",
            )
        inv = InvoiceService.ensure_invoice_for_payment(db, payment)
        return InvoiceService.serialize_invoice(inv)

    @staticmethod
    def get_invoice_for_crop_order(db: Session, transaction_id: int, actor: User) -> Dict[str, Any]:
        payment = (
            db.query(PaymentRecord)
            .filter(PaymentRecord.crop_transaction_id == transaction_id)
            .order_by(desc(PaymentRecord.verified_at), desc(PaymentRecord.created_at))
            .first()
        )
        if not payment:
            raise HTTPException(status_code=404, detail="No verified Cashfree payment found for this crop order.")
        return InvoiceService.get_invoice_for_payment_id(db, payment.id, actor)

    @staticmethod
    def get_invoice_for_equipment_order(db: Session, order_id: int, actor: User) -> Dict[str, Any]:
        payment = (
            db.query(PaymentRecord)
            .filter(PaymentRecord.equipment_order_id == order_id)
            .order_by(desc(PaymentRecord.verified_at), desc(PaymentRecord.created_at))
            .first()
        )
        if not payment:
            raise HTTPException(status_code=404, detail="No verified Cashfree payment found for this equipment order.")
        return InvoiceService.get_invoice_for_payment_id(db, payment.id, actor)

    @staticmethod
    def list_invoices(
        db: Session,
        actor: User,
        *,
        search: Optional[str] = None,
        payment_status: Optional[str] = None,
        payment_type: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        # Ensure all verified payments owned by actor (or all if admin) have invoice rows
        pq = db.query(PaymentRecord).filter(PaymentRecord.payment_status.in_(VERIFIED_PAID_STATUSES))
        if actor.role.upper() != "ADMIN":
            pq = pq.filter(or_(PaymentRecord.payer_user_id == actor.id, PaymentRecord.seller_user_id == actor.id))
        paid_payments = pq.all()
        existing_pids = {row[0] for row in db.query(Invoice.payment_id).all()}
        for p in paid_payments:
            if p.id not in existing_pids:
                InvoiceService.ensure_invoice_for_payment(db, p)

        iq = db.query(Invoice)
        if actor.role.upper() != "ADMIN":
            iq = iq.filter(or_(Invoice.buyer_user_id == actor.id, Invoice.seller_user_id == actor.id))
        if payment_status and payment_status.upper() != "ALL":
            iq = iq.filter(Invoice.payment_status == payment_status.upper())
        if payment_type and payment_type.upper() != "ALL":
            iq = iq.filter(Invoice.payment_type == payment_type.upper())
        if search and search.strip():
            term = f"%{search.strip()}%"
            iq = iq.filter(
                or_(
                    Invoice.invoice_number.ilike(term),
                    Invoice.order_number.ilike(term),
                    Invoice.cashfree_order_id.ilike(term),
                    Invoice.buyer_name.ilike(term),
                    Invoice.seller_name.ilike(term),
                )
            )
        rows = iq.order_by(desc(Invoice.issued_at)).all()
        return [InvoiceService.serialize_invoice(r) for r in rows]

    @staticmethod
    def download_invoice_pdf(db: Session, invoice_id: int, actor: User) -> FileResponse:
        inv = db.query(Invoice).filter(Invoice.id == invoice_id).first()
        if not inv:
            raise HTTPException(status_code=404, detail="Invoice not found.")
        InvoiceService._authorize_invoice_access(inv, actor)

        if (inv.invoice_status or "").upper() not in (*VERIFIED_PAID_STATUSES, "REFUND_PENDING"):
            raise HTTPException(status_code=400, detail="Paid invoice is only downloadable for verified successful payments.")

        if not inv.pdf_path or not os.path.exists(inv.pdf_path):
            pdf_path, sha = InvoiceService._render_pdf(inv)
            inv.pdf_path = pdf_path
            inv.pdf_sha256 = sha
            db.commit()

        db.add(
            InvoiceAuditLog(
                invoice_id=inv.id,
                actor_user_id=actor.id,
                action="DOWNLOADED",
                details=f"Downloaded PDF by User #{actor.id} ({actor.role})",
            )
        )
        db.commit()

        return FileResponse(
            path=inv.pdf_path,
            media_type="application/pdf",
            filename=f"{inv.invoice_number}.pdf",
            headers={"Cache-Control": "no-store, private"},
        )
