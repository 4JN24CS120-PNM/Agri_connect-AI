import hmac
import re
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional
from fastapi import HTTPException, UploadFile, status
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import create_access_token, get_password_hash, verify_password
from app.models.models import (
    AdminAuditLog,
    AdminInvite,
    AdminProfile,
    AdministratorRequest,
    BuyerProfile,
    EquipmentOwnerProfile,
    FarmerProfile,
    Notification,
    RewardsLedger,
    StorageFacility,
    StorageProfile,
    TransportProfile,
    User,
    UserVerification,
    WalletAccount,
)
from app.schemas.schemas import AdminCreateRequest, AdminInviteCreateRequest, UserLogin, UserRegister
from app.services.verification_service import PRIVATE_ADMIN_REQ_DIR, VerificationService

# In-memory OTP storage for registration verification: mobile -> OTP
OTP_STORE: Dict[str, str] = {}


class AuthService:
    @staticmethod
    def _create_role_profile(db: Session, user: User, reg_data: UserRegister, invite: Optional[AdminInvite] = None) -> None:
        role = user.role
        if role == "FARMER":
            db.add(
                FarmerProfile(
                    user_id=user.id,
                    farm_size_acres=reg_data.farm_size_acres,
                    land_unit=reg_data.land_unit or "acres",
                    primary_crops=reg_data.primary_crops or "",
                    crop_varieties=reg_data.crop_varieties or "",
                    farm_name=reg_data.farm_name or "",
                    village=reg_data.village or "",
                    taluk=reg_data.taluk or "",
                    district=reg_data.district or "",
                    state=reg_data.state or "",
                    irrigation_type=reg_data.irrigation_type or "",
                    farming_method=reg_data.farming_method or "",
                    farming_experience_years=reg_data.farming_experience_years,
                    soil_type=reg_data.soil_type or "",
                    farming_season=reg_data.farming_season or "",
                    harvest_availability=reg_data.harvest_availability or "",
                    cultivation_notes=reg_data.cultivation_notes or "",
                    upi_id=reg_data.upi_id or None,
                    aadhaar_mock_verified=False,
                )
            )
            db.add(
                RewardsLedger(
                    farmer_id=user.id,
                    points=50,
                    activity_type="PROFILE_COMPLETION",
                    reference_id=f"welcome_{user.id}",
                    description="Welcome reward for joining AgriConnect AI platform",
                )
            )

        elif role == "BUYER":
            db.add(
                BuyerProfile(
                    user_id=user.id,
                    business_name=reg_data.business_name or f"{user.name} Trading Co.",
                    representative_name=reg_data.representative_name or user.name,
                    gst_number=reg_data.gst_number or "",
                    business_type=reg_data.business_type or "Wholesaler",
                    business_location=reg_data.business_location or user.location or "",
                    business_address=reg_data.business_address or "",
                    district=reg_data.district or "",
                    state=reg_data.state or "",
                    preferred_crops=reg_data.preferred_crops or "",
                    crop_varieties=reg_data.crop_varieties or "",
                    required_quantities=reg_data.required_quantities or "",
                    measurement_unit=reg_data.measurement_unit or "quintal",
                    purchasing_capacity=reg_data.purchasing_capacity or "",
                    buying_frequency=reg_data.buying_frequency or "",
                    transport_preferences=reg_data.transport_preferences or "",
                    payment_preferences=reg_data.payment_preferences or "",
                    delivery_locations=reg_data.delivery_locations or "",
                    verification_status="PENDING",
                )
            )
            db.add(WalletAccount(buyer_id=user.id, balance=0.0, currency="INR"))

        elif role == "TRANSPORT":
            # Never auto-verify commercial logistics accounts upon registration
            db.add(
                TransportProfile(
                    user_id=user.id,
                    company_name=reg_data.company_name or f"{user.name} Logistics",
                    contact_person=reg_data.contact_person or user.name,
                    vehicle_type=reg_data.vehicle_type or "Commercial Truck",
                    transport_types=reg_data.transport_types or reg_data.vehicle_type or "Commercial Truck",
                    vehicle_number=reg_data.vehicle_number or "",
                    driving_license=reg_data.driving_license or "",
                    max_capacity_tonnes=float(reg_data.max_capacity_tonnes or 10.0),
                    capacity_unit=reg_data.capacity_unit or "tonnes",
                    base_rate_per_km=float(reg_data.base_rate_per_km or 35.0),
                    pricing_model=reg_data.pricing_model or "Per km rate",
                    service_areas=reg_data.service_areas or user.location or "",
                    operating_routes=reg_data.operating_routes or "",
                    crop_categories_handled=reg_data.crop_categories_handled or "",
                    working_hours=reg_data.working_hours or "",
                    availability_schedule=reg_data.availability_schedule or "",
                    district=reg_data.district or "",
                    state=reg_data.state or "",
                    verification_status="PENDING",
                    is_verified=False,
                    rating=5.0,
                )
            )

        elif role == "STORAGE":
            # Never auto-verify commercial warehouse/storage facilities upon registration
            facility_name = reg_data.facility_name or f"{user.name} Warehouse"
            w_type = reg_data.warehouse_type or "Dry Grain Warehouse"
            cap = float(reg_data.total_capacity_tonnes or 100.0)
            avail_cap = float(reg_data.available_capacity_tonnes if reg_data.available_capacity_tonnes is not None else cap)
            cold_capable = bool(reg_data.cold_storage_capable) or ("cold" in w_type.lower())
            db.add(
                StorageProfile(
                    user_id=user.id,
                    company_name=reg_data.company_name or f"{user.name} Agro Storage",
                    contact_person=reg_data.contact_person or user.name,
                    facility_name=facility_name,
                    warehouse_type=w_type,
                    address=reg_data.address or user.location or "",
                    district=reg_data.district or user.location or "",
                    state=reg_data.state or "",
                    total_capacity_tonnes=cap,
                    available_capacity_tonnes=avail_cap,
                    capacity_unit=reg_data.capacity_unit or "tonnes",
                    monthly_rate_per_quintal=float(reg_data.monthly_rate_per_quintal or 45.0),
                    pricing_model=reg_data.pricing_model or "Per quintal monthly",
                    crop_categories_supported=reg_data.crop_categories_supported or "",
                    storage_conditions=reg_data.storage_conditions or "",
                    temperature_management=reg_data.temperature_management or ("2°C to 8°C Controlled" if cold_capable else "Ambient Ventilated"),
                    cold_storage_capable=cold_capable,
                    working_hours=reg_data.working_hours or "",
                    booking_availability=reg_data.booking_availability or "Available",
                    loading_unloading_facilities=True if reg_data.loading_unloading_facilities is None else bool(reg_data.loading_unloading_facilities),
                    transport_accessibility=reg_data.transport_accessibility or "",
                    inspection_status="PENDING",
                    verification_status="PENDING",
                    has_cctv=True,
                    is_fssai_certified=False,
                    is_verified=False,
                )
            )
            db.add(
                StorageFacility(
                    provider_id=user.id,
                    name=facility_name,
                    facility_type=w_type,
                    location=reg_data.address or user.location or "India",
                    district=reg_data.district or user.location or "District",
                    state=reg_data.state or "Karnataka",
                    total_capacity_tonnes=cap,
                    available_capacity_tonnes=avail_cap,
                    daily_rate_per_quintal=round(float(reg_data.monthly_rate_per_quintal or 45.0) / 30.0, 2),
                    cold_storage_temp_celsius=4.0 if cold_capable else 25.0,
                    contact_number=user.mobile,
                    is_active=True,
                )
            )

        elif role == "EQUIPMENT_OWNER":
            # Equipment Owners can manage equipment listings right after signup while Admin verification stays PENDING
            db.add(
                EquipmentOwnerProfile(
                    user_id=user.id,
                    business_name=reg_data.business_name or f"{user.name} Agri Equipment",
                    owner_name=reg_data.owner_name or user.name,
                    owner_type=reg_data.owner_type or "Individual Owner",
                    gst_or_reg_number=reg_data.gst_or_reg_number or "",
                    address=reg_data.address or user.location or "",
                    district=reg_data.district or "",
                    state=reg_data.state or "",
                    service_areas=reg_data.service_areas or user.location or "",
                    working_hours=reg_data.working_hours or "",
                    contact_notes=reg_data.contact_notes or "",
                    verification_status="PENDING",
                    is_verified=False,
                )
            )

        elif role == "ADMIN":
            db.add(
                AdminProfile(
                    user_id=user.id,
                    organization=reg_data.organization or "AgriConnect Operations",
                    department=reg_data.department or (invite.department if invite else "Platform Operations"),
                    designation=reg_data.designation or (invite.designation if invite else "Administrator"),
                    responsibilities=reg_data.responsibilities or "Marketplace verification and dispute resolution",
                    managed_region=reg_data.managed_region or (invite.managed_region if invite else "Regional"),
                    contact_notes=reg_data.contact_notes,
                )
            )

    @staticmethod
    def register_user(db: Session, reg_data: UserRegister) -> User:
        if db.query(User).filter(User.mobile == reg_data.mobile).first():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="A user with this mobile number is already registered.",
            )

        if reg_data.email and db.query(User).filter(User.email == reg_data.email).first():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="A user with this email address is already registered.",
            )

        role = reg_data.role.upper() if reg_data.role else "FARMER"
        if role not in ["FARMER", "BUYER", "TRANSPORT", "STORAGE", "EQUIPMENT_OWNER", "ADMIN"]:
            raise HTTPException(status_code=400, detail=f"Unsupported account role: {role}")

        # STRICT ADMIN SECURITY: Public self-registration as ADMIN is strictly forbidden without a valid invite token OR configured provisioning code
        invite_row: Optional[AdminInvite] = None
        provisioned_by_code = False
        if role == "ADMIN":
            invite_tok = (reg_data.admin_invite_token or "").strip()
            prov_tok = (reg_data.admin_provisioning_code or "").strip()
            configured_code = (settings.ADMIN_PROVISIONING_CODE or "").strip()

            if configured_code and (
                (prov_tok and hmac.compare_digest(prov_tok, configured_code))
                or (invite_tok and hmac.compare_digest(invite_tok, configured_code))
            ):
                provisioned_by_code = True
            else:
                if not invite_tok:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="Administrator accounts cannot be self-registered publicly. An authorized Super Administrator invitation token or Project Owner provisioning code is required.",
                    )
                invite_row = db.query(AdminInvite).filter(AdminInvite.invite_token == invite_tok).first()
                if not invite_row or invite_row.is_used:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="Invalid or already consumed Administrator invitation token.",
                    )
                if invite_row.expires_at:
                    exp = invite_row.expires_at if invite_row.expires_at.tzinfo else invite_row.expires_at.replace(tzinfo=timezone.utc)
                    if datetime.now(timezone.utc) > exp:
                        raise HTTPException(
                            status_code=status.HTTP_403_FORBIDDEN,
                            detail="Administrator invitation token has expired.",
                        )
                if reg_data.email and invite_row.email.lower() != reg_data.email.strip().lower():
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="Registration email must match the invited Administrator email address.",
                    )

        # Farmers can operate directly after registration; Commercial roles stay PENDING verification until Admin review
        is_verified_default = role in ("FARMER", "ADMIN")
        initial_verif_status = "APPROVED" if role == "ADMIN" else "NOT_SUBMITTED"

        user = User(
            name=reg_data.name.strip(),
            email=(reg_data.email.strip() if reg_data.email else (invite_row.email if invite_row else None)),
            mobile=reg_data.mobile.strip(),
            password_hash=get_password_hash(reg_data.password),
            role=role,
            preferred_language=reg_data.preferred_language or "en",
            location=reg_data.location.strip() if reg_data.location else "India",
            is_verified=is_verified_default,
            is_active=True,
            is_super_admin=False,
            verification_status=initial_verif_status,
        )
        db.add(user)
        db.flush()

        AuthService._create_role_profile(db, user, reg_data, invite=invite_row)
        db.add(
            UserVerification(
                user_id=user.id,
                role=role,
                status=initial_verif_status,
            )
        )

        if invite_row:
            invite_row.is_used = True
            invite_row.used_by_id = user.id
            db.add(
                AdminAuditLog(
                    admin_id=invite_row.invited_by_id or user.id,
                    action="ACCEPT_ADMIN_INVITE",
                    resource_type="USER",
                    resource_id=str(user.id),
                    details=f"Admin onboarded via invitation ({user.email})",
                )
            )
        elif provisioned_by_code:
            db.add(
                AdminAuditLog(
                    admin_id=user.id,
                    action="ACCEPT_PROVISIONING_CODE",
                    resource_type="USER",
                    resource_id=str(user.id),
                    details=f"Admin onboarded via Project Owner provisioning code ({user.email})",
                )
            )

        db.commit()
        db.refresh(user)
        return user

    @staticmethod
    def create_admin_by_super_admin(db: Session, actor: User, req: AdminCreateRequest) -> User:
        """Create an Administrator account exclusively by an authorized Super Administrator."""
        if actor.role.upper() != "ADMIN" or not getattr(actor, "is_super_admin", False):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only an authorized Super Administrator can directly create Administrator accounts.",
            )
        if db.query(User).filter(User.mobile == req.mobile).first():
            raise HTTPException(status_code=400, detail="Mobile number is already registered.")
        if db.query(User).filter(User.email == req.email).first():
            raise HTTPException(status_code=400, detail="Email is already registered.")

        admin_user = User(
            name=req.name.strip(),
            email=req.email.strip(),
            mobile=req.mobile.strip(),
            password_hash=get_password_hash(req.password),
            role="ADMIN",
            preferred_language=req.preferred_language or "en",
            location=req.location.strip(),
            is_verified=True,
            is_active=True,
            is_super_admin=bool(req.is_super_admin),
        )
        db.add(admin_user)
        db.flush()
        db.add(
            AdminProfile(
                user_id=admin_user.id,
                department=req.department,
                designation=req.designation,
                responsibilities=req.responsibilities,
                managed_region=req.managed_region,
            )
        )
        db.add(
            AdminAuditLog(
                admin_id=actor.id,
                action="CREATE_ADMIN",
                resource_type="USER",
                resource_id=str(admin_user.id),
                details=f"Super Admin {actor.email} created Admin {admin_user.email} (Dept: {req.department})",
            )
        )
        db.commit()
        db.refresh(admin_user)
        return admin_user

    @staticmethod
    def create_admin_invite(db: Session, actor: User, req: AdminInviteCreateRequest) -> AdminInvite:
        if actor.role.upper() != "ADMIN" or not getattr(actor, "is_super_admin", False):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only an authorized Super Administrator can generate Administrator invitation tokens.",
            )
        token = f"AGRI-ADM-{uuid.uuid4().hex[:16].upper()}"
        invite = AdminInvite(
            invite_token=token,
            email=req.email.strip(),
            name=req.name,
            department=req.department,
            designation=req.designation,
            managed_region=req.managed_region,
            invited_by_id=actor.id,
            is_used=False,
            expires_at=datetime.now(timezone.utc) + timedelta(hours=req.expires_hours),
        )
        db.add(invite)
        db.add(
            AdminAuditLog(
                admin_id=actor.id,
                action="CREATE_ADMIN_INVITE",
                resource_type="ADMIN_INVITE",
                resource_id=token,
                details=f"Issued single-use admin invite for {req.email}",
            )
        )
        db.commit()
        db.refresh(invite)
        return invite

    @staticmethod
    def submit_administrator_request(
        db: Session,
        *,
        name: str,
        email: str,
        mobile: str,
        password: str,
        organization: str,
        designation: str,
        department: str,
        contact_info: Optional[str] = None,
        location: str = "India",
        preferred_language: str = "en",
        document_type: str = "ADMIN_AUTHORIZATION_ID",
        file: Optional[UploadFile] = None,
    ) -> Dict[str, Any]:
        clean_name = (name or "").strip()
        clean_email = (email or "").strip().lower()
        clean_mobile = re.sub(r"\s+", "", mobile or "")
        if len(clean_name) < 2:
            raise HTTPException(status_code=400, detail="Full name is required.")
        if "@" not in clean_email:
            raise HTTPException(status_code=400, detail="Valid official email address is required.")
        if not re.match(r"^\+?[0-9]{10,15}$", clean_mobile):
            raise HTTPException(status_code=400, detail="Valid 10 to 15 digit mobile number is required.")
        if len(password or "") < 6:
            raise HTTPException(status_code=400, detail="Password must be at least 6 characters.")
        if not (organization or "").strip() or not (designation or "").strip() or not (department or "").strip():
            raise HTTPException(status_code=400, detail="Organization, designation, and department are required.")

        if db.query(User).filter(User.mobile == clean_mobile).first():
            raise HTTPException(status_code=400, detail="A user with this mobile number is already registered.")
        if db.query(User).filter(User.email == clean_email).first():
            raise HTTPException(status_code=400, detail="A user with this email address is already registered.")

        existing_pending = (
            db.query(AdministratorRequest)
            .filter(
                (AdministratorRequest.mobile == clean_mobile) | (AdministratorRequest.email == clean_email),
                AdministratorRequest.status.in_(["PENDING_REVIEW", "UNDER_REVIEW"]),
            )
            .first()
        )
        if existing_pending:
            raise HTTPException(
                status_code=409,
                detail=f"An active Administrator request ({existing_pending.request_code}) for this email/mobile is already awaiting Super Administrator review.",
            )

        doc_name = None
        doc_path = None
        doc_mime = None
        doc_size = None
        if file is not None and file.filename:
            doc_name, _sec_name, doc_size, doc_mime, doc_path = VerificationService.validate_and_store_private_file(
                file=file,
                dest_dir=PRIVATE_ADMIN_REQ_DIR,
                filename_prefix=f"admin_req_{uuid.uuid4().hex[:8]}",
            )

        req_code = f"ADMREQ-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
        req_row = AdministratorRequest(
            request_code=req_code,
            name=clean_name,
            email=clean_email,
            mobile=clean_mobile,
            password_hash=get_password_hash(password),
            organization=organization.strip(),
            designation=designation.strip(),
            department=department.strip(),
            contact_info=contact_info.strip() if contact_info else None,
            location=(location or "India").strip(),
            preferred_language=(preferred_language or "en").strip(),
            document_type=(document_type or "ADMIN_AUTHORIZATION_ID").strip(),
            document_name=doc_name,
            document_path=doc_path,
            document_mime_type=doc_mime,
            document_file_size=doc_size,
            status="PENDING_REVIEW",
        )
        db.add(req_row)
        db.flush()

        super_admins = db.query(User).filter(User.role == "ADMIN", User.is_super_admin == True, User.is_active == True).all()
        for sa in super_admins:
            db.add(
                Notification(
                    user_id=sa.id,
                    title="New Administrator Account Request",
                    message=f"{clean_name} ({organization.strip()} - {designation.strip()}) requested Administrator access ({req_code}). Review required in Verification Panel.",
                    notification_type="ADMIN_REQUEST_PENDING",
                    link="/admin/dashboard",
                )
            )

        db.commit()
        db.refresh(req_row)
        return VerificationService.serialize_admin_request(req_row)

    @staticmethod
    def authenticate_user(db: Session, login_data: UserLogin) -> dict:
        identifier = login_data.mobile_or_email.strip()
        user = db.query(User).filter((User.mobile == identifier) | (User.email == identifier)).first()

        if not user:
            admin_req = (
                db.query(AdministratorRequest)
                .filter((AdministratorRequest.mobile == identifier) | (AdministratorRequest.email == identifier))
                .order_by(desc(AdministratorRequest.submitted_at))
                .first()
            )
            if admin_req and verify_password(login_data.password, admin_req.password_hash) and admin_req.status != "APPROVED":
                if admin_req.status == "REJECTED":
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail=f"Administrator request ({admin_req.request_code}) was rejected: {admin_req.rejection_reason or 'Not approved by Super Administrator'}.",
                    )
                if admin_req.status == "RESUBMISSION_REQUIRED":
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail=f"Administrator request ({admin_req.request_code}) requires resubmission: {admin_req.rejection_reason or 'Please submit updated authorization document'}.",
                    )
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Your Administrator account request ({admin_req.request_code}) is {admin_req.status.replace('_', ' ').title()} and cannot access the Admin Console until approved by a Super Administrator.",
                )

        if not user or not verify_password(login_data.password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid mobile/email or password",
            )

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is suspended or deactivated",
            )

        access_token = create_access_token(subject=user.id, role=user.role)
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "user_id": user.id,
            "name": user.name,
            "email": user.email,
            "mobile": user.mobile,
            "role": user.role,
            "preferred_language": user.preferred_language,
            "location": user.location,
            "is_super_admin": bool(getattr(user, "is_super_admin", False)),
            "verification_status": getattr(user, "verification_status", None) or ("APPROVED" if user.is_verified else "NOT_SUBMITTED"),
        }

    @staticmethod
    def request_mock_otp(mobile: str) -> dict:
        otp = "123456"
        OTP_STORE[mobile] = otp
        return {
            "success": True,
            "mobile": mobile,
            "message": "OTP sent to your mobile number (Demo Sandbox OTP).",
            "otp_demo": "123456",
            "is_mock": True,
        }

    @staticmethod
    def verify_mock_otp(mobile: str, otp: str) -> bool:
        stored_otp = OTP_STORE.get(mobile, "123456")
        return otp.strip() == stored_otp or otp.strip() == "123456"
