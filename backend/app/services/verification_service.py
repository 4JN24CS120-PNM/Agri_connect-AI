"""Document Verification Service (Upload, Review, Approval, Audit, Security)."""

from __future__ import annotations

import os
import shutil
import uuid
from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

from fastapi import HTTPException, UploadFile
from fastapi.responses import FileResponse
from jose import JWTError, jwt
from sqlalchemy import desc, func, or_
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import get_password_hash
from app.models.models import (
    AdminAuditLog,
    AdminProfile,
    AdministratorRequest,
    BuyerProfile,
    EquipmentOwnerProfile,
    FarmerProfile,
    Notification,
    StorageProfile,
    TransportProfile,
    User,
    UserVerification,
    VerificationAuditLog,
    VerificationDocument,
)

PRIVATE_DOCS_DIR = os.path.join(settings.PRIVATE_STORAGE_DIR, "documents")
PRIVATE_ADMIN_REQ_DIR = os.path.join(settings.PRIVATE_STORAGE_DIR, "admin_requests")
ALLOWED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png", ".webp"}
DISALLOWED_EXECUTABLE_EXTENSIONS = {
    ".exe", ".dll", ".bat", ".cmd", ".ps1", ".sh", ".bash", ".js", ".mjs", ".msi",
    ".com", ".scr", ".vbs", ".jar", ".py", ".php", ".pl", ".rb", ".html", ".htm", ".svg",
}
ALLOWED_MIME_TYPES = {
    "application/pdf",
    "application/x-pdf",
    "image/jpeg",
    "image/jpg",
    "image/png",
    "image/webp",
}
DISALLOWED_EXECUTABLE_SIGS = (
    b"MZ",
    b"\x7fELF",
    b"\xfe\xed\xfa\xce",
    b"\xfe\xed\xfa\xcf",
    b"\xcf\xfa\xed\xfe",
    b"#!",
)
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB

ROLE_DOCUMENT_SPECS = {
    "FARMER": [
        {
            "type": "FARMER_GOV_ID",
            "label": "Government Farmer ID / Kisan Card / Identity Evidence",
            "description": "Government recognized farmer certificate, Kisan Credit Card, or identity proof.",
            "required": False,
        },
        {
            "type": "LAND_RECORD",
            "label": "Land Ownership Record or Lease/Tenancy Agreement",
            "description": "Pahani / RTC, Patta, land record, or lease/tenancy agreement (tenant farmers accepted).",
            "required": False,
        },
        {
            "type": "FPO_MEMBERSHIP",
            "label": "FPO Membership or Legitimate Farming Evidence",
            "description": "Farmer Producer Organization membership, agricultural cooperative passbook, or village cultivation slip.",
            "required": False,
        },
    ],
    "BUYER": [
        {
            "type": "BUSINESS_REG",
            "label": "Business / Trade Registration",
            "description": "Shop and Establishment, MSME/Udyam, Company/LLP incorporation, or Mandi trader license.",
            "required": False,
        },
        {
            "type": "GST_CERTIFICATE",
            "label": "GST Registration (Where Applicable)",
            "description": "Official GST certificate if registered as commercial entity.",
            "required": False,
        },
        {
            "type": "IDENTITY_PROOF",
            "label": "Trade Licence / Institutional ID / Individual Address Evidence",
            "description": "APMC trading license, institutional registration, or business identity/address proof.",
            "required": False,
        },
    ],
    "TRANSPORT": [
        {
            "type": "VEHICLE_RC",
            "label": "Vehicle Registration Certificate (RC)",
            "description": "Registration certificate of commercial transport vehicle.",
            "required": True,
        },
        {
            "type": "DRIVING_LICENSE",
            "label": "Commercial Driving Licence",
            "description": "Valid heavy/commercial motor vehicle driving licence.",
            "required": True,
        },
        {
            "type": "PERMIT_OR_FITNESS",
            "label": "Permit, Fitness Certificate & Vehicle Insurance",
            "description": "State/national goods permit, vehicle fitness certificate, or commercial insurance copy.",
            "required": False,
        },
    ],
    "STORAGE": [
        {
            "type": "WAREHOUSE_LICENSE",
            "label": "Warehouse License / Registration Certificate",
            "description": "WDRA registration, APMC warehouse license, or local authority permit.",
            "required": False,
        },
        {
            "type": "OWNERSHIP_OR_LEASE",
            "label": "Warehouse Ownership Deed or Lease Agreement",
            "description": "Title deed, lease agreement, or warehouse possession certificate.",
            "required": False,
        },
        {
            "type": "SAFETY_COMPLIANCE",
            "label": "Safety, Fire & Structural Compliance",
            "description": "Fire NOC, structural fitness certificate, or cold storage compliance certificate.",
            "required": False,
        },
    ],
    "EQUIPMENT_OWNER": [
        {
            "type": "OWNER_ID",
            "label": "Owner Identification or Business Registration",
            "description": "Government identity or Custom Hiring Center registration.",
            "required": False,
        },
        {
            "type": "EQUIPMENT_INVOICE_RC",
            "label": "Machinery Purchase Invoice or RC",
            "description": "Tractor/implement invoice, RC book, or serial number proof of ownership.",
            "required": False,
        },
    ],
}


class VerificationService:
    @staticmethod
    def validate_and_store_private_file(
        file: UploadFile,
        dest_dir: str,
        filename_prefix: str,
    ) -> Tuple[str, str, int, str, str]:
        """Validate extension, MIME, and magic bytes; reject executables; write to private disk."""
        os.makedirs(dest_dir, exist_ok=True)
        original_name = os.path.basename(file.filename or "document.pdf")
        lower_name = original_name.lower()
        ext = os.path.splitext(lower_name)[1].lower()

        if ext in DISALLOWED_EXECUTABLE_EXTENSIONS or ext not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported or unsafe file type '{ext}'. Allowed formats: PDF, JPG, JPEG, PNG, WEBP.",
            )

        content_type = (file.content_type or "").lower().strip()
        dangerous_mimes = ("application/x-msdownload", "application/x-executable", "application/x-sh", "text/javascript", "application/javascript", "text/html", "image/svg+xml")
        if content_type in dangerous_mimes:
            raise HTTPException(status_code=400, detail=f"Executable or active script MIME type '{content_type}' is strictly forbidden.")
        if content_type and content_type != "application/octet-stream" and content_type not in ALLOWED_MIME_TYPES:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid MIME type '{content_type}'. Supported formats: PDF, JPG, JPEG, PNG, WEBP.",
            )

        chunks: List[bytes] = []
        total_size = 0
        while True:
            chunk = file.file.read(65536)
            if not chunk:
                break
            total_size += len(chunk)
            if total_size > MAX_FILE_SIZE:
                raise HTTPException(status_code=400, detail="File exceeds maximum allowed size of 10 MB.")
            chunks.append(chunk)

        if total_size == 0:
            raise HTTPException(status_code=400, detail="Uploaded document file is empty.")

        raw_bytes = b"".join(chunks)
        head = raw_bytes[:1024]
        head_lower = head.lstrip().lower()

        for sig in DISALLOWED_EXECUTABLE_SIGS:
            if head.startswith(sig):
                raise HTTPException(status_code=400, detail="Executable binary content detected and rejected for security.")
        if any(head_lower.startswith(tok) for tok in (b"<!doctype", b"<html", b"<script", b"<svg")):
            raise HTTPException(status_code=400, detail="Active HTML/script/SVG payloads are rejected for security.")

        if ext == ".pdf":
            if b"%PDF-" not in head:
                raise HTTPException(status_code=400, detail="Invalid PDF file header. Please upload a valid PDF document.")
            normalized_mime = "application/pdf"
        elif ext == ".png":
            if not head.startswith(b"\x89PNG\r\n\x1a\n"):
                raise HTTPException(status_code=400, detail="Invalid PNG image file header.")
            normalized_mime = "image/png"
        elif ext in (".jpg", ".jpeg"):
            if not head.startswith(b"\xff\xd8\xff"):
                raise HTTPException(status_code=400, detail="Invalid JPEG image file header.")
            normalized_mime = "image/jpeg"
        elif ext == ".webp":
            if len(raw_bytes) < 12 or raw_bytes[:4] != b"RIFF" or raw_bytes[8:12] != b"WEBP":
                raise HTTPException(status_code=400, detail="Invalid WEBP image file header.")
            normalized_mime = "image/webp"
        else:
            normalized_mime = content_type or "application/octet-stream"

        unique_id = uuid.uuid4().hex[:16]
        secure_filename = f"{filename_prefix}_{unique_id}{ext}"
        destination_path = os.path.join(dest_dir, secure_filename)
        with open(destination_path, "wb") as f:
            f.write(raw_bytes)

        return original_name, secure_filename, total_size, normalized_mime, destination_path

    @staticmethod
    def create_preview_token(
        actor_id: int,
        *,
        doc_id: Optional[int] = None,
        admin_req_id: Optional[int] = None,
        expires_seconds: int = 300,
    ) -> str:
        exp = datetime.now(timezone.utc) + timedelta(seconds=max(60, min(900, expires_seconds)))
        payload = {
            "purpose": "doc_preview",
            "uid": int(actor_id),
            "doc_id": doc_id,
            "admin_req_id": admin_req_id,
            "exp": exp,
        }
        return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)

    @staticmethod
    def resolve_preview_actor(
        db: Session,
        preview_token: str,
        *,
        expected_doc_id: Optional[int] = None,
        expected_admin_req_id: Optional[int] = None,
    ) -> User:
        try:
            payload = jwt.decode(preview_token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        except JWTError:
            raise HTTPException(status_code=401, detail="Invalid or expired preview token.")
        if payload.get("purpose") != "doc_preview":
            raise HTTPException(status_code=401, detail="Invalid preview token scope.")
        if expected_doc_id is not None and payload.get("doc_id") != expected_doc_id:
            raise HTTPException(status_code=403, detail="Preview token is not valid for this document.")
        if expected_admin_req_id is not None and payload.get("admin_req_id") != expected_admin_req_id:
            raise HTTPException(status_code=403, detail="Preview token is not valid for this administrator request.")
        uid = payload.get("uid")
        user = db.query(User).filter(User.id == uid, User.is_active == True).first()
        if not user:
            raise HTTPException(status_code=401, detail="Authorized preview user not found.")
        return user

    @staticmethod
    def _compute_expiry_flags(expiry_date: Optional[str]) -> Tuple[bool, bool]:
        if not expiry_date or not str(expiry_date).strip():
            return False, False
        raw = str(expiry_date).strip()[:10]
        try:
            exp_dt = date.fromisoformat(raw)
        except ValueError:
            return False, False
        today = datetime.now(timezone.utc).date()
        is_expired = exp_dt < today
        is_expiring_soon = (not is_expired) and (exp_dt <= today + timedelta(days=30))
        return is_expired, is_expiring_soon

    @staticmethod
    def get_or_create_verification(db: Session, user: User) -> UserVerification:
        v = db.query(UserVerification).filter(UserVerification.user_id == user.id).first()
        if not v:
            v = UserVerification(
                user_id=user.id,
                role=user.role,
                status="NOT_SUBMITTED",
            )
            db.add(v)
            db.commit()
            db.refresh(v)
        return v

    @staticmethod
    def serialize_document(doc: VerificationDocument) -> Dict[str, Any]:
        is_expired, is_expiring_soon = VerificationService._compute_expiry_flags(doc.expiry_date)
        return {
            "id": doc.id,
            "verification_id": doc.verification_id,
            "document_type": doc.document_type,
            "document_name": doc.document_name,
            "file_name": doc.file_name,
            "file_size": doc.file_size,
            "mime_type": doc.mime_type,
            "expiry_date": doc.expiry_date,
            "is_expired": is_expired,
            "is_expiring_soon": is_expiring_soon,
            "status": doc.status,
            "rejection_reason": doc.rejection_reason,
            "uploaded_at": doc.uploaded_at,
            "preview_url": f"/api/verification/documents/{doc.id}/preview",
        }

    @staticmethod
    def serialize_audit_log(log: VerificationAuditLog) -> Dict[str, Any]:
        return {
            "id": log.id,
            "action": log.action,
            "previous_status": log.previous_status,
            "new_status": log.new_status,
            "reason": log.reason,
            "admin_id": log.admin_id,
            "admin_name": log.admin.name if log.admin else "System",
            "created_at": log.created_at,
        }

    @staticmethod
    def serialize_verification(db: Session, v: UserVerification) -> Dict[str, Any]:
        user = v.user
        role_specs = ROLE_DOCUMENT_SPECS.get(v.role.upper(), ROLE_DOCUMENT_SPECS.get("FARMER", []))
        docs = [
            VerificationService.serialize_document(d)
            for d in v.documents
            if d.status != "SUPERSEDED"
        ]
        logs = [VerificationService.serialize_audit_log(l) for l in v.audit_logs]

        reviewer_name = v.reviewed_by.name if v.reviewed_by else None

        return {
            "id": v.id,
            "user_id": v.user_id,
            "user": {
                "id": user.id,
                "name": user.name,
                "email": user.email,
                "mobile": user.mobile,
                "location": user.location,
            } if user else None,
            "user_name": user.name if user else "Unknown User",
            "user_email": user.email if user else None,
            "user_mobile": user.mobile if user else "",
            "role": v.role,
            "location": user.location if user else "",
            "registered_at": user.created_at if user else None,
            "status": v.status,
            "verification_status": v.status,
            "submitted_at": v.submitted_at,
            "reviewed_at": v.reviewed_at,
            "reviewed_by_name": reviewer_name,
            "admin_notes": v.admin_notes,
            "rejection_reason": v.rejection_reason,
            "documents": docs,
            "audit_logs": logs,
            "required_document_types": role_specs,
            "required_documents": role_specs,
        }

    @staticmethod
    def get_user_verification_payload(db: Session, user: User) -> Dict[str, Any]:
        v = VerificationService.get_or_create_verification(db, user)
        return VerificationService.serialize_verification(db, v)

    @staticmethod
    def upload_document(
        db: Session,
        user: User,
        file: UploadFile,
        document_type: str,
        expiry_date: Optional[str] = None,
    ) -> Dict[str, Any]:
        original_name, secure_filename, file_size, content_type, destination_path = (
            VerificationService.validate_and_store_private_file(
                file=file,
                dest_dir=PRIVATE_DOCS_DIR,
                filename_prefix=f"doc_{user.id}_{document_type}",
            )
        )

        v = VerificationService.get_or_create_verification(db, user)

        # Supersede any previous active document of same type
        previous_docs = (
            db.query(VerificationDocument)
            .filter(
                VerificationDocument.verification_id == v.id,
                VerificationDocument.document_type == document_type,
                VerificationDocument.status.in_(["PENDING", "APPROVED", "REJECTED", "EXPIRED"]),
            )
            .all()
        )
        for prev in previous_docs:
            prev.status = "SUPERSEDED"
            prev.updated_at = datetime.now(timezone.utc)

        doc = VerificationDocument(
            verification_id=v.id,
            user_id=user.id,
            document_type=document_type,
            document_name=original_name,
            file_path=destination_path,
            file_name=secure_filename,
            file_size=file_size,
            mime_type=content_type or "application/octet-stream",
            expiry_date=expiry_date.strip() if expiry_date else None,
            status="PENDING",
        )
        db.add(doc)

        # Transition overall verification status to PENDING_REVIEW if not already approved
        prev_status = v.status
        if v.status in ("NOT_SUBMITTED", "REJECTED", "RESUBMISSION_REQUIRED"):
            v.status = "PENDING_REVIEW"
        v.submitted_at = datetime.now(timezone.utc)
        v.updated_at = datetime.now(timezone.utc)

        db.add(
            VerificationAuditLog(
                verification_id=v.id,
                user_id=user.id,
                admin_id=None,
                action="DOCUMENT_UPLOADED",
                previous_status=prev_status,
                new_status=v.status,
                reason=f"Uploaded {original_name} for {document_type}",
            )
        )
        db.commit()
        db.refresh(doc)
        db.refresh(v)
        return VerificationService.serialize_document(doc)

    @staticmethod
    def get_document_preview_token(db: Session, doc_id: int, current_user: User) -> Dict[str, Any]:
        doc = db.query(VerificationDocument).filter(VerificationDocument.id == doc_id).first()
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found.")
        if current_user.role.upper() != "ADMIN" and doc.user_id != current_user.id:
            raise HTTPException(
                status_code=403,
                detail="Access denied: You do not have permission to preview this verification document.",
            )
        token = VerificationService.create_preview_token(current_user.id, doc_id=doc_id, expires_seconds=300)
        return {
            "preview_token": token,
            "preview_url": f"/api/verification/documents/{doc_id}/preview?preview_token={token}",
            "expires_in_seconds": 300,
        }

    @staticmethod
    def get_document_preview(db: Session, doc_id: int, current_user: User) -> FileResponse:
        doc = db.query(VerificationDocument).filter(VerificationDocument.id == doc_id).first()
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found.")

        # Strict security: access permitted only to document owner or authorized Admin
        if current_user.role.upper() != "ADMIN" and doc.user_id != current_user.id:
            raise HTTPException(
                status_code=403,
                detail="Access denied: You do not have permission to view this private verification document.",
            )

        if not os.path.exists(doc.file_path):
            raise HTTPException(status_code=404, detail="Document file is missing from private storage.")

        media_type = doc.mime_type or "application/octet-stream"
        return FileResponse(
            path=doc.file_path,
            media_type=media_type,
            filename=doc.document_name,
            content_disposition_type="inline",
            headers={"Cache-Control": "no-store, private"},
        )

    @staticmethod
    def admin_list_verifications(
        db: Session,
        role: Optional[str] = None,
        status: Optional[str] = None,
        search: Optional[str] = None,
    ) -> Dict[str, Any]:
        # Sync any existing users without a UserVerification row
        all_users = db.query(User).filter(User.role != "ADMIN").all()
        existing_uids = {u[0] for u in db.query(UserVerification.user_id).all()}
        for u in all_users:
            if u.id not in existing_uids:
                db.add(
                    UserVerification(
                        user_id=u.id,
                        role=u.role,
                        status="APPROVED" if u.is_verified else "NOT_SUBMITTED",
                    )
                )
        db.commit()

        q = db.query(UserVerification).join(User, UserVerification.user_id == User.id)
        if role and role.upper() != "ALL":
            q = q.filter(UserVerification.role == role.upper())
        if status and status.upper() != "ALL":
            q = q.filter(UserVerification.status == status.upper())
        if search and search.strip():
            term = f"%{search.strip()}%"
            q = q.filter(
                or_(
                    User.name.ilike(term),
                    User.mobile.ilike(term),
                    User.email.ilike(term),
                    User.location.ilike(term),
                )
            )

        rows = q.order_by(
            # Pending/Under review first, then recent
            desc(UserVerification.status.in_(["PENDING_REVIEW", "UNDER_REVIEW"])),
            desc(UserVerification.updated_at),
        ).all()

        # Compute pending counts
        all_v = db.query(UserVerification).all()
        pending_counts = {
            "TOTAL_PENDING": sum(1 for v in all_v if v.status in ("PENDING_REVIEW", "UNDER_REVIEW")),
            "FARMER": sum(1 for v in all_v if v.role == "FARMER" and v.status in ("PENDING_REVIEW", "UNDER_REVIEW")),
            "BUYER": sum(1 for v in all_v if v.role == "BUYER" and v.status in ("PENDING_REVIEW", "UNDER_REVIEW")),
            "TRANSPORT": sum(1 for v in all_v if v.role == "TRANSPORT" and v.status in ("PENDING_REVIEW", "UNDER_REVIEW")),
            "STORAGE": sum(1 for v in all_v if v.role == "STORAGE" and v.status in ("PENDING_REVIEW", "UNDER_REVIEW")),
            "EQUIPMENT_OWNER": sum(1 for v in all_v if v.role == "EQUIPMENT_OWNER" and v.status in ("PENDING_REVIEW", "UNDER_REVIEW")),
        }

        serialized = [VerificationService.serialize_verification(db, r) for r in rows]
        return {
            "verifications": serialized,
            "items": serialized,
            "pending_counts": pending_counts,
            "pending_counts_by_role": pending_counts,
        }

    @staticmethod
    def admin_review_action(
        db: Session,
        verification_id: int,
        admin_user: User,
        action: str,
        reason: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> Dict[str, Any]:
        if admin_user.role.upper() != "ADMIN":
            raise HTTPException(status_code=403, detail="Only authorized administrators can review documents.")

        v = db.query(UserVerification).filter(UserVerification.id == verification_id).first()
        if not v:
            raise HTTPException(status_code=404, detail="Verification record not found.")

        # Strict security constraint: Administrators cannot approve their own documents
        if v.user_id == admin_user.id:
            raise HTTPException(
                status_code=403,
                detail="Security policy violation: Administrators cannot review or approve their own verification documents.",
            )

        action_upper = action.strip().upper()
        prev_status = v.status
        now = datetime.now(timezone.utc)

        target_user = v.user
        if not target_user:
            raise HTTPException(status_code=404, detail="Associated user not found.")

        if action_upper == "APPROVE":
            v.status = "APPROVED"
            v.rejection_reason = None
            v.admin_notes = notes
            v.reviewed_at = now
            v.reviewed_by_id = admin_user.id
            target_user.is_verified = True
            target_user.verification_status = "APPROVED"

            # Sync role profiles
            if target_user.farmer_profile:
                target_user.farmer_profile.verification_status = "APPROVED"
            if target_user.buyer_profile:
                target_user.buyer_profile.verification_status = "VERIFIED"
            if target_user.transport_profile:
                target_user.transport_profile.verification_status = "VERIFIED"
                target_user.transport_profile.is_verified = True
            if target_user.storage_profile:
                target_user.storage_profile.verification_status = "VERIFIED"
                target_user.storage_profile.is_verified = True
            if target_user.equipment_owner_profile:
                target_user.equipment_owner_profile.verification_status = "VERIFIED"
                target_user.equipment_owner_profile.is_verified = True

            for d in v.documents:
                if d.status != "SUPERSEDED":
                    d.status = "APPROVED"
                    d.updated_at = now

            db.add(
                Notification(
                    user_id=target_user.id,
                    title="Document Verification Approved! 🎉",
                    message="Your identity and role documents have been approved by the Administrator. Your verified badge is now active.",
                    notification_type="VERIFICATION_APPROVED",
                    link="/",
                )
            )

        elif action_upper == "REJECT":
            if not reason or not reason.strip():
                raise HTTPException(status_code=400, detail="A rejection reason is required.")
            v.status = "REJECTED"
            v.rejection_reason = reason.strip()
            v.admin_notes = notes
            v.reviewed_at = now
            v.reviewed_by_id = admin_user.id
            target_user.is_verified = False
            target_user.verification_status = "REJECTED"

            if target_user.farmer_profile:
                target_user.farmer_profile.verification_status = "REJECTED"
            if target_user.buyer_profile:
                target_user.buyer_profile.verification_status = "REJECTED"
            if target_user.transport_profile:
                target_user.transport_profile.verification_status = "REJECTED"
                target_user.transport_profile.is_verified = False
            if target_user.storage_profile:
                target_user.storage_profile.verification_status = "REJECTED"
                target_user.storage_profile.is_verified = False
            if target_user.equipment_owner_profile:
                target_user.equipment_owner_profile.verification_status = "REJECTED"
                target_user.equipment_owner_profile.is_verified = False

            for d in v.documents:
                if d.status != "SUPERSEDED":
                    d.status = "REJECTED"
                    d.rejection_reason = reason.strip()
                    d.updated_at = now

            db.add(
                Notification(
                    user_id=target_user.id,
                    title="Document Verification Rejected ⚠️",
                    message=f"Your submitted verification documents were rejected: {reason.strip()}. Please check requirements and resubmit.",
                    notification_type="VERIFICATION_REJECTED",
                    link="/",
                )
            )

        elif action_upper == "REQUEST_RESUBMISSION":
            if not reason or not reason.strip():
                raise HTTPException(status_code=400, detail="A reason for requesting resubmission is required.")
            v.status = "RESUBMISSION_REQUIRED"
            v.rejection_reason = reason.strip()
            v.admin_notes = notes
            v.reviewed_at = now
            v.reviewed_by_id = admin_user.id
            target_user.is_verified = False
            target_user.verification_status = "RESUBMISSION_REQUIRED"

            db.add(
                Notification(
                    user_id=target_user.id,
                    title="Resubmission Required for Verification 📋",
                    message=f"Administrator feedback on your verification documents: {reason.strip()}. Please upload corrected documents.",
                    notification_type="VERIFICATION_RESUBMIT",
                    link="/",
                )
            )

        elif action_upper == "MARK_UNDER_REVIEW":
            v.status = "UNDER_REVIEW"
            v.admin_notes = notes
            v.reviewed_at = now
            v.reviewed_by_id = admin_user.id
            target_user.verification_status = "UNDER_REVIEW"

            db.add(
                Notification(
                    user_id=target_user.id,
                    title="Documents Under Review 🔍",
                    message="Your submitted documents are currently under review by our compliance team.",
                    notification_type="VERIFICATION_REVIEW",
                    link="/",
                )
            )
        else:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid action '{action}'. Allowed: APPROVE, REJECT, REQUEST_RESUBMISSION, MARK_UNDER_REVIEW.",
            )

        v.updated_at = now
        target_user.updated_at = now

        db.add(
            VerificationAuditLog(
                verification_id=v.id,
                user_id=target_user.id,
                admin_id=admin_user.id,
                action=action_upper,
                previous_status=prev_status,
                new_status=v.status,
                reason=reason.strip() if reason else notes,
            )
        )
        db.add(
            AdminAuditLog(
                admin_id=admin_user.id,
                action=f"VERIFICATION_{action_upper}",
                resource_type="UserVerification",
                resource_id=str(v.id),
                details=f"Admin {admin_user.name} reviewed {target_user.name} ({target_user.role}) -> {v.status}: {reason or notes or 'OK'}",
            )
        )

        db.commit()
        db.refresh(v)
        return VerificationService.serialize_verification(db, v)

    # ------------------------------------------------------------------
    # SEPARATE ADMINISTRATOR REGISTRATION REQUESTS (SUPER-ADMIN ONLY)
    # ------------------------------------------------------------------
    @staticmethod
    def _require_super_admin(actor: User) -> None:
        if actor.role.upper() != "ADMIN" or not bool(getattr(actor, "is_super_admin", False)):
            raise HTTPException(
                status_code=403,
                detail="Super Administrator privileges are required to view or approve Administrator Account Requests.",
            )

    @staticmethod
    def serialize_admin_request(req: AdministratorRequest) -> Dict[str, Any]:
        return {
            "id": req.id,
            "request_code": req.request_code,
            "name": req.name,
            "email": req.email,
            "mobile": req.mobile,
            "organization": req.organization,
            "designation": req.designation,
            "department": req.department,
            "contact_info": req.contact_info,
            "location": req.location,
            "document_type": req.document_type,
            "document_name": req.document_name,
            "document_file_size": req.document_file_size,
            "document_preview_url": (
                f"/api/verification/admin/admin-requests/{req.id}/document-preview"
                if req.document_path
                else None
            ),
            "status": req.status,
            "admin_notes": req.admin_notes,
            "rejection_reason": req.rejection_reason,
            "reviewed_by_name": req.reviewed_by.name if req.reviewed_by else None,
            "approved_user_id": req.approved_user_id,
            "reviewed_at": req.reviewed_at,
            "submitted_at": req.submitted_at,
            "created_at": req.created_at,
        }

    @staticmethod
    def admin_list_admin_requests(
        db: Session,
        actor: User,
        *,
        status_filter: Optional[str] = None,
        search: Optional[str] = None,
    ) -> Dict[str, Any]:
        VerificationService._require_super_admin(actor)
        q = db.query(AdministratorRequest)
        if status_filter and status_filter.upper() != "ALL":
            q = q.filter(AdministratorRequest.status == status_filter.upper())
        if search and search.strip():
            term = f"%{search.strip()}%"
            q = q.filter(
                or_(
                    AdministratorRequest.name.ilike(term),
                    AdministratorRequest.email.ilike(term),
                    AdministratorRequest.mobile.ilike(term),
                    AdministratorRequest.organization.ilike(term),
                    AdministratorRequest.department.ilike(term),
                    AdministratorRequest.request_code.ilike(term),
                )
            )
        rows = q.order_by(
            desc(AdministratorRequest.status.in_(["PENDING_REVIEW", "UNDER_REVIEW"])),
            desc(AdministratorRequest.submitted_at),
        ).all()
        all_reqs = db.query(AdministratorRequest).all()
        pending_count = sum(1 for r in all_reqs if r.status in ("PENDING_REVIEW", "UNDER_REVIEW"))
        return {
            "requests": [VerificationService.serialize_admin_request(r) for r in rows],
            "pending_count": pending_count,
        }

    @staticmethod
    def get_admin_request_doc_preview_token(db: Session, req_id: int, actor: User) -> Dict[str, Any]:
        VerificationService._require_super_admin(actor)
        req = db.query(AdministratorRequest).filter(AdministratorRequest.id == req_id).first()
        if not req or not req.document_path:
            raise HTTPException(status_code=404, detail="Authorization document not found for this request.")
        token = VerificationService.create_preview_token(actor.id, admin_req_id=req_id, expires_seconds=300)
        return {
            "preview_token": token,
            "preview_url": f"/api/verification/admin/admin-requests/{req_id}/document-preview?preview_token={token}",
            "expires_in_seconds": 300,
        }

    @staticmethod
    def get_admin_request_doc_preview(db: Session, req_id: int, actor: User) -> FileResponse:
        VerificationService._require_super_admin(actor)
        req = db.query(AdministratorRequest).filter(AdministratorRequest.id == req_id).first()
        if not req or not req.document_path:
            raise HTTPException(status_code=404, detail="Authorization document not found.")
        if not os.path.exists(req.document_path):
            raise HTTPException(status_code=404, detail="Document file is missing from private storage.")
        return FileResponse(
            path=req.document_path,
            media_type=req.document_mime_type or "application/octet-stream",
            filename=req.document_name or "authorization_document.pdf",
            content_disposition_type="inline",
            headers={"Cache-Control": "no-store, private"},
        )

    @staticmethod
    def admin_review_admin_request(
        db: Session,
        req_id: int,
        actor: User,
        *,
        action: str,
        reason: Optional[str] = None,
        notes: Optional[str] = None,
        grant_super_admin: bool = False,
    ) -> Dict[str, Any]:
        VerificationService._require_super_admin(actor)
        req = db.query(AdministratorRequest).filter(AdministratorRequest.id == req_id).first()
        if not req:
            raise HTTPException(status_code=404, detail="Administrator account request not found.")

        act = action.strip().upper()
        now = datetime.now(timezone.utc)

        if act == "APPROVE":
            if req.status == "APPROVED" and req.approved_user_id:
                return VerificationService.serialize_admin_request(req)
            if db.query(User).filter(User.mobile == req.mobile).first():
                raise HTTPException(status_code=409, detail="Mobile number is already registered to an existing account.")
            if db.query(User).filter(User.email == req.email).first():
                raise HTTPException(status_code=409, detail="Email address is already registered to an existing account.")

            new_admin = User(
                name=req.name,
                email=req.email,
                mobile=req.mobile,
                password_hash=req.password_hash,
                role="ADMIN",
                preferred_language=req.preferred_language or "en",
                location=req.location or "India",
                is_verified=True,
                is_active=True,
                is_super_admin=bool(grant_super_admin),
                verification_status="APPROVED",
            )
            db.add(new_admin)
            db.flush()

            db.add(
                AdminProfile(
                    user_id=new_admin.id,
                    organization=req.organization,
                    department=req.department,
                    designation=req.designation,
                    responsibilities="Platform compliance & administration",
                    managed_region=req.location or "Regional",
                    contact_notes=req.contact_info,
                )
            )
            ver = UserVerification(
                user_id=new_admin.id,
                role="ADMIN",
                status="APPROVED",
                admin_notes=notes or f"Approved via Administrator Request {req.request_code}",
                submitted_at=req.submitted_at,
                reviewed_at=now,
                reviewed_by_id=actor.id,
            )
            db.add(ver)
            db.flush()

            if req.document_path:
                db.add(
                    VerificationDocument(
                        verification_id=ver.id,
                        user_id=new_admin.id,
                        document_type=req.document_type or "ADMIN_AUTHORIZATION_ID",
                        document_name=req.document_name or "AuthorizationDocument",
                        file_path=req.document_path,
                        file_name=os.path.basename(req.document_path),
                        file_size=int(req.document_file_size or 0),
                        mime_type=req.document_mime_type or "application/pdf",
                        status="APPROVED",
                    )
                )

            req.status = "APPROVED"
            req.rejection_reason = None
            req.admin_notes = notes
            req.reviewed_by_id = actor.id
            req.approved_user_id = new_admin.id
            req.reviewed_at = now

            db.add(
                AdminAuditLog(
                    admin_id=actor.id,
                    action="APPROVE_ADMIN_REQUEST",
                    resource_type="AdministratorRequest",
                    resource_id=str(req.id),
                    details=f"Super Admin {actor.name} approved Admin Request {req.request_code} for {req.email} -> User #{new_admin.id}",
                )
            )
            db.add(
                Notification(
                    user_id=new_admin.id,
                    title="Administrator Account Approved",
                    message=f"Your Administrator request ({req.request_code}) has been approved by {actor.name}. You may now sign in to the Admin Console.",
                    notification_type="ADMIN_APPROVED",
                    link="/admin/dashboard",
                )
            )

        elif act == "REJECT":
            if not reason or not reason.strip():
                raise HTTPException(status_code=400, detail="A clear rejection reason is required.")
            req.status = "REJECTED"
            req.rejection_reason = reason.strip()
            req.admin_notes = notes
            req.reviewed_by_id = actor.id
            req.reviewed_at = now
            db.add(
                AdminAuditLog(
                    admin_id=actor.id,
                    action="REJECT_ADMIN_REQUEST",
                    resource_type="AdministratorRequest",
                    resource_id=str(req.id),
                    details=f"Super Admin {actor.name} rejected Admin Request {req.request_code}: {reason.strip()}",
                )
            )

        elif act == "REQUEST_RESUBMISSION":
            if not reason or not reason.strip():
                raise HTTPException(status_code=400, detail="A resubmission reason is required.")
            req.status = "RESUBMISSION_REQUIRED"
            req.rejection_reason = reason.strip()
            req.admin_notes = notes
            req.reviewed_by_id = actor.id
            req.reviewed_at = now
            db.add(
                AdminAuditLog(
                    admin_id=actor.id,
                    action="RESUBMIT_ADMIN_REQUEST",
                    resource_type="AdministratorRequest",
                    resource_id=str(req.id),
                    details=f"Super Admin {actor.name} requested resubmission for {req.request_code}: {reason.strip()}",
                )
            )

        elif act == "MARK_UNDER_REVIEW":
            req.status = "UNDER_REVIEW"
            req.admin_notes = notes
            req.reviewed_by_id = actor.id
            req.reviewed_at = now
            db.add(
                AdminAuditLog(
                    admin_id=actor.id,
                    action="REVIEW_ADMIN_REQUEST",
                    resource_type="AdministratorRequest",
                    resource_id=str(req.id),
                    details=f"Super Admin {actor.name} marked Admin Request {req.request_code} UNDER_REVIEW",
                )
            )
        else:
            raise HTTPException(
                status_code=400,
                detail="Invalid action. Allowed: APPROVE, REJECT, REQUEST_RESUBMISSION, MARK_UNDER_REVIEW.",
            )

        req.updated_at = now
        db.commit()
        db.refresh(req)
        return VerificationService.serialize_admin_request(req)
