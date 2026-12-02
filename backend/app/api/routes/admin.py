from typing import Optional
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import desc, func
from sqlalchemy.orm import Session

from app.core.permissions import require_admin
from app.db.database import get_db
from app.models.models import (
    AIUsageRecord,
    AdminAuditLog,
    AdminInvite,
    Bid,
    CropListing,
    MarketPrice,
    RewardsLedger,
    Transaction,
    User,
)
from app.schemas.schemas import (
    AdminCreateRequest,
    AdminInviteCreateRequest,
    AdminStatsResponse,
    UserResponse,
)
from app.services.auth_service import AuthService

router = APIRouter(prefix="/admin", tags=["Administrator Dashboard"])


@router.get("/stats", response_model=AdminStatsResponse)
def get_admin_stats(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    total_users = db.query(User).count()
    total_farmers = db.query(User).filter(User.role == "FARMER").count()
    total_buyers = db.query(User).filter(User.role == "BUYER").count()
    active_listings = db.query(CropListing).filter(CropListing.status.in_(["OPEN", "PARTIALLY_SOLD"])).count()
    total_bids = db.query(Bid).count()
    total_txs = db.query(Transaction).count()
    total_volume = db.query(func.coalesce(func.sum(Transaction.total_amount), 0.0)).scalar()
    market_records = db.query(MarketPrice).count()
    reward_points = db.query(func.coalesce(func.sum(RewardsLedger.points), 0)).filter(RewardsLedger.points > 0).scalar()

    return AdminStatsResponse(
        total_users=total_users,
        total_farmers=total_farmers,
        total_buyers=total_buyers,
        active_listings=active_listings,
        total_bids=total_bids,
        total_transactions=total_txs,
        total_trade_volume=float(total_volume),
        market_records_count=market_records,
        reward_points_issued=int(reward_points),
    )


@router.get("/users")
def get_all_users(
    role: Optional[str] = None,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    query = db.query(User)
    if role:
        query = query.filter(User.role == role.upper())
    users = query.order_by(User.created_at.desc()).all()

    out = []
    for u in users:
        provider_verification = None
        business_label = None
        if u.buyer_profile:
            provider_verification = u.buyer_profile.verification_status
            business_label = u.buyer_profile.business_name
        elif u.transport_profile:
            provider_verification = u.transport_profile.verification_status
            business_label = u.transport_profile.company_name
        elif u.storage_profile:
            provider_verification = u.storage_profile.verification_status
            business_label = u.storage_profile.facility_name
        elif u.equipment_owner_profile:
            provider_verification = u.equipment_owner_profile.verification_status
            business_label = u.equipment_owner_profile.business_name or u.name
        elif u.admin_profile:
            business_label = f"{u.admin_profile.designation or 'Admin'} ({u.admin_profile.department or 'Platform'})"

        out.append(
            {
                "id": u.id,
                "name": u.name,
                "email": u.email,
                "mobile": u.mobile,
                "role": u.role,
                "location": u.location,
                "is_verified": u.is_verified,
                "is_active": u.is_active,
                "is_super_admin": bool(getattr(u, "is_super_admin", False)),
                "buyer_verification": u.buyer_profile.verification_status if u.buyer_profile else None,
                "provider_verification": provider_verification,
                "business_name": business_label,
                "created_at": u.created_at,
            }
        )
    return out


@router.put("/users/{id}/verify-buyer")
def verify_buyer_status(
    id: int,
    status: str = "VERIFIED",
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == id).first()
    if not user or not user.buyer_profile:
        raise HTTPException(status_code=404, detail="Buyer profile not found")

    user.buyer_profile.verification_status = status.upper()
    user.is_verified = status.upper() == "VERIFIED"

    db.add(
        AdminAuditLog(
            admin_id=current_user.id,
            action="VERIFY_BUYER",
            resource_type="BUYER_PROFILE",
            resource_id=str(user.id),
            details=f"Buyer verification changed to {status.upper()}",
        )
    )
    db.commit()

    return {"success": True, "verification_status": user.buyer_profile.verification_status}


@router.put("/users/{id}/verify-provider")
def verify_provider_status(
    id: int,
    status: str = "VERIFIED",
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Explicit admin verification for Buyer, Transport, or Warehouse/Storage providers."""
    user = db.query(User).filter(User.id == id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    new_status = status.upper()
    if new_status not in ("PENDING", "VERIFIED", "REJECTED"):
        raise HTTPException(status_code=400, detail="Verification status must be PENDING, VERIFIED, or REJECTED")

    if user.buyer_profile:
        user.buyer_profile.verification_status = new_status
    elif user.transport_profile:
        user.transport_profile.verification_status = new_status
        user.transport_profile.is_verified = new_status == "VERIFIED"
    elif user.storage_profile:
        user.storage_profile.verification_status = new_status
        user.storage_profile.inspection_status = new_status
        user.storage_profile.is_verified = new_status == "VERIFIED"
    elif user.equipment_owner_profile:
        user.equipment_owner_profile.verification_status = new_status
        user.equipment_owner_profile.is_verified = new_status == "VERIFIED"
    else:
        raise HTTPException(status_code=400, detail="User does not have a verifiable commercial profile")

    user.is_verified = new_status == "VERIFIED"
    db.add(
        AdminAuditLog(
            admin_id=current_user.id,
            action=f"VERIFY_{user.role}",
            resource_type=f"{user.role}_PROFILE",
            resource_id=str(user.id),
            details=f"{user.role} verification changed to {new_status}",
        )
    )
    db.commit()
    return {"success": True, "role": user.role, "verification_status": new_status}


@router.post("/create-admin", response_model=UserResponse)
def create_admin_account(
    req: AdminCreateRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return AuthService.create_admin_by_super_admin(db, current_user, req)


@router.post("/invites")
def create_admin_invite(
    req: AdminInviteCreateRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    inv = AuthService.create_admin_invite(db, current_user, req)
    return {
        "id": inv.id,
        "invite_token": inv.invite_token,
        "email": inv.email,
        "name": inv.name,
        "department": inv.department,
        "designation": inv.designation,
        "managed_region": inv.managed_region,
        "is_used": inv.is_used,
        "expires_at": inv.expires_at,
        "created_at": inv.created_at,
    }


@router.get("/invites")
def list_admin_invites(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    invites = db.query(AdminInvite).order_by(desc(AdminInvite.created_at)).limit(50).all()
    return [
        {
            "id": i.id,
            "invite_token": i.invite_token,
            "email": i.email,
            "name": i.name,
            "department": i.department,
            "designation": i.designation,
            "managed_region": i.managed_region,
            "is_used": i.is_used,
            "expires_at": i.expires_at,
            "created_at": i.created_at,
        }
        for i in invites
    ]


@router.get("/invites/validate/{token}")
def validate_admin_invite(token: str, db: Session = Depends(get_db)):
    inv = db.query(AdminInvite).filter(AdminInvite.invite_token == token.strip()).first()
    if not inv or inv.is_used:
        raise HTTPException(status_code=404, detail="Administrator invitation token is invalid or already used")
    if inv.expires_at:
        exp = inv.expires_at if inv.expires_at.tzinfo else inv.expires_at.replace(tzinfo=timezone.utc)
        if datetime.now(timezone.utc) > exp:
            raise HTTPException(status_code=400, detail="Administrator invitation token has expired")
    return {
        "valid": True,
        "email": inv.email,
        "name": inv.name,
        "department": inv.department,
        "designation": inv.designation,
        "managed_region": inv.managed_region,
        "expires_at": inv.expires_at,
    }


@router.get("/ai-usage")
def get_ai_usage_metrics(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    total_calls = db.query(AIUsageRecord).count()
    ollama_calls = db.query(AIUsageRecord).filter(AIUsageRecord.provider == "ollama").count()
    error_calls = db.query(AIUsageRecord).filter(AIUsageRecord.status == "ERROR").count()
    total_tokens = db.query(func.coalesce(func.sum(AIUsageRecord.total_tokens), 0)).scalar()
    recent = db.query(AIUsageRecord).order_by(desc(AIUsageRecord.created_at)).limit(25).all()
    return {
        "total_calls": total_calls,
        "ollama_calls": ollama_calls,
        "error_calls": error_calls,
        "total_tokens": int(total_tokens or 0),
        "recent_logs": [
            {
                "id": r.id,
                "user_id": r.user_id,
                "endpoint": r.endpoint,
                "provider": r.provider,
                "model_name": r.model_name,
                "total_tokens": r.total_tokens,
                "latency_ms": r.latency_ms,
                "status": r.status,
                "error_code": r.error_code,
                "created_at": r.created_at,
            }
            for r in recent
        ],
    }


@router.get("/audit-logs")
def get_audit_logs(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    logs = db.query(AdminAuditLog).order_by(AdminAuditLog.created_at.desc()).limit(50).all()
    return [
        {
            "id": l.id,
            "admin_id": l.admin_id,
            "action": l.action,
            "resource_type": l.resource_type,
            "resource_id": l.resource_id,
            "details": l.details,
            "created_at": l.created_at,
        }
        for l in logs
    ]
