"""API routes for Document-Based Role Verification and Admin Approval."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from sqlalchemy.orm import Session

from app.core.permissions import get_current_user, get_optional_current_user, require_admin
from app.db.database import get_db
from app.models.models import User
from app.schemas.schemas import (
    AdminVerificationActionRequest,
    AdminVerificationListResponse,
    AdministratorRequestActionPayload,
    AdministratorRequestResponse,
    UserVerificationResponse,
    VerificationDocumentResponse,
)
from app.services.verification_service import VerificationService

router = APIRouter(prefix="/verification", tags=["Document Verification"])


@router.get("/me", response_model=UserVerificationResponse)
def get_my_verification(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Retrieve current authenticated user's verification status, uploaded documents, and role requirements."""
    return VerificationService.get_user_verification_payload(db, current_user)


@router.post("/documents", response_model=VerificationDocumentResponse)
def upload_verification_document(
    document_type: str = Form(...),
    document_number: Optional[str] = Form(None),
    expiry_date: Optional[str] = Form(None),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Upload a private verification document (PDF, JPG, PNG, WEBP)."""
    return VerificationService.upload_document(
        db,
        user=current_user,
        file=file,
        document_type=document_type,
        expiry_date=expiry_date,
    )


@router.get("/documents/{doc_id}/preview-token")
def create_document_preview_token(
    doc_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Issue a short-lived signed preview token scoped to this document and user."""
    return VerificationService.get_document_preview_token(db, doc_id=doc_id, current_user=current_user)


@router.get("/documents/{doc_id}/preview")
def preview_verification_document(
    doc_id: int,
    preview_token: Optional[str] = Query(None),
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    """Secure document preview link using either Bearer auth or short-lived scoped preview_token."""
    actor = current_user
    if preview_token:
        actor = VerificationService.resolve_preview_actor(db, preview_token, expected_doc_id=doc_id)
    if not actor:
        raise HTTPException(status_code=401, detail="Authentication or valid preview_token required.")
    return VerificationService.get_document_preview(db, doc_id=doc_id, current_user=actor)


# -----------------------------------------------------------------------------
# ADMINISTRATOR VERIFICATION MANAGEMENT & ADMIN ACCOUNT REQUESTS
# -----------------------------------------------------------------------------

@router.get("/admin/admin-requests")
def admin_list_administrator_requests(
    status: Optional[str] = None,
    search: Optional[str] = None,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Super-Admin only: list pending/reviewed Administrator Account Setup Requests."""
    return VerificationService.admin_list_admin_requests(
        db, current_user, status_filter=status, search=search
    )


@router.get("/admin/admin-requests/{req_id}/document-preview-token")
def admin_request_doc_preview_token(
    req_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return VerificationService.get_admin_request_doc_preview_token(db, req_id=req_id, actor=current_user)


@router.get("/admin/admin-requests/{req_id}/document-preview")
def admin_request_doc_preview(
    req_id: int,
    preview_token: Optional[str] = Query(None),
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    actor = current_user
    if preview_token:
        actor = VerificationService.resolve_preview_actor(db, preview_token, expected_admin_req_id=req_id)
    if not actor:
        raise HTTPException(status_code=401, detail="Super Administrator authentication or preview_token required.")
    return VerificationService.get_admin_request_doc_preview(db, req_id=req_id, actor=actor)


@router.post("/admin/admin-requests/{req_id}/action", response_model=AdministratorRequestResponse)
def admin_review_administrator_request(
    req_id: int,
    payload: AdministratorRequestActionPayload,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Super-Admin only: APPROVE, REJECT, REQUEST_RESUBMISSION, or MARK_UNDER_REVIEW on an admin request."""
    return VerificationService.admin_review_admin_request(
        db,
        req_id=req_id,
        actor=current_user,
        action=payload.action,
        reason=payload.reason,
        notes=payload.notes,
        grant_super_admin=payload.grant_super_admin,
    )


@router.get("/admin/list", response_model=AdminVerificationListResponse)
def admin_list_verifications(
    role: Optional[str] = None,
    status: Optional[str] = None,
    search: Optional[str] = None,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """List all role verification requests with filtering by role and status, search, and pending counts."""
    return VerificationService.admin_list_verifications(
        db, role=role, status=status, search=search
    )


@router.get("/admin/{verification_id}", response_model=UserVerificationResponse)
def admin_get_verification_detail(
    verification_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Get full verification details, documents, and audit history for a specific user."""
    from app.models.models import UserVerification

    v = db.query(UserVerification).filter(UserVerification.id == verification_id).first()
    if not v:
        raise HTTPException(status_code=404, detail="Verification record not found.")
    return VerificationService.serialize_verification(db, v)


@router.post("/admin/{verification_id}/action", response_model=UserVerificationResponse)
def admin_review_verification_action(
    verification_id: int,
    payload: AdminVerificationActionRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Admin action: APPROVE, REJECT, REQUEST_RESUBMISSION, or MARK_UNDER_REVIEW."""
    return VerificationService.admin_review_action(
        db,
        verification_id=verification_id,
        admin_user=current_user,
        action=payload.action,
        reason=payload.reason,
        notes=payload.notes,
    )
