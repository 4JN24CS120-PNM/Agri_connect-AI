"""Authenticated API routes for verified Cashfree Transaction Receipts & PDF Invoices."""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.permissions import get_current_user, require_admin
from app.db.database import get_db
from app.models.models import Invoice, User
from app.schemas.schemas import InvoiceResponse
from app.services.invoice_service import InvoiceService

router = APIRouter(prefix="/invoices", tags=["Transaction Invoices"])


@router.get("/my", response_model=List[InvoiceResponse])
def list_my_invoices(
    search: Optional[str] = Query(None, description="Search by invoice number, order ID, buyer, or seller"),
    payment_status: Optional[str] = Query(None, description="Filter by PAID, PARTIALLY_REFUNDED, REFUNDED"),
    payment_type: Optional[str] = Query(None, description="Filter by payment type"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return InvoiceService.list_invoices(
        db,
        current_user,
        search=search,
        payment_status=payment_status,
        payment_type=payment_type,
    )


@router.get("/admin/list", response_model=List[InvoiceResponse])
def list_admin_invoices(
    search: Optional[str] = Query(None, description="Search by invoice number, order ID, buyer, or seller"),
    payment_status: Optional[str] = Query(None, description="Filter by payment status"),
    payment_type: Optional[str] = Query(None, description="Filter by payment type"),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return InvoiceService.list_invoices(
        db,
        current_user,
        search=search,
        payment_status=payment_status,
        payment_type=payment_type,
    )


@router.get("/by-payment/{payment_id}", response_model=InvoiceResponse)
def get_invoice_by_payment(
    payment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return InvoiceService.get_invoice_for_payment_id(db, payment_id, current_user)


@router.get("/by-crop-order/{transaction_id}", response_model=InvoiceResponse)
def get_invoice_by_crop_order(
    transaction_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return InvoiceService.get_invoice_for_crop_order(db, transaction_id, current_user)


@router.get("/by-equipment-order/{order_id}", response_model=InvoiceResponse)
def get_invoice_by_equipment_order(
    order_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return InvoiceService.get_invoice_for_equipment_order(db, order_id, current_user)


@router.get("/{invoice_id}", response_model=InvoiceResponse)
def get_invoice_details(
    invoice_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    inv = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Invoice not found.")
    InvoiceService._authorize_invoice_access(inv, current_user)
    return InvoiceService.serialize_invoice(inv)


@router.get("/{invoice_id}/download")
def download_invoice_pdf(
    invoice_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return InvoiceService.download_invoice_pdf(db, invoice_id, current_user)
