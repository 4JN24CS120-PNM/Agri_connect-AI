from typing import Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.core.permissions import get_current_user
from app.db.database import get_db
from app.models.models import (
    AdminProfile,
    BuyerProfile,
    EquipmentOwnerProfile,
    FarmerProfile,
    StorageProfile,
    TransportProfile,
    User,
)
from app.schemas.schemas import (
    AdministratorRequestResponse,
    MockOTPRequest,
    MockOTPVerify,
    Token,
    UserLogin,
    UserProfileUpdate,
    UserRegister,
    UserResponse,
)
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=Token)
def register(reg_data: UserRegister, db: Session = Depends(get_db)):
    user = AuthService.register_user(db, reg_data)
    return AuthService.authenticate_user(
        db,
        UserLogin(mobile_or_email=user.mobile, password=reg_data.password),
    )


@router.post("/admin-request", response_model=AdministratorRequestResponse)
def submit_administrator_request(
    name: str = Form(...),
    email: str = Form(...),
    mobile: str = Form(...),
    password: str = Form(...),
    organization: str = Form(...),
    designation: str = Form(...),
    department: str = Form(...),
    contact_info: Optional[str] = Form(None),
    location: str = Form("India"),
    preferred_language: str = Form("en"),
    document_type: str = Form("ADMIN_AUTHORIZATION_ID"),
    file: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
):
    """Separate Administrator account request endpoint (always starts PENDING_REVIEW; never auto-grants admin login)."""
    return AuthService.submit_administrator_request(
        db,
        name=name,
        email=email,
        mobile=mobile,
        password=password,
        organization=organization,
        designation=designation,
        department=department,
        contact_info=contact_info,
        location=location,
        preferred_language=preferred_language,
        document_type=document_type,
        file=file,
    )


@router.post("/login", response_model=Token)
def login(login_data: UserLogin, db: Session = Depends(get_db)):
    return AuthService.authenticate_user(db, login_data)


@router.post("/otp/request")
def request_otp(req: MockOTPRequest):
    return AuthService.request_mock_otp(req.mobile)


@router.post("/otp/verify")
def verify_otp(req: MockOTPVerify):
    is_valid = AuthService.verify_mock_otp(req.mobile, req.otp)
    if not is_valid:
        raise HTTPException(status_code=400, detail="Invalid OTP entered")
    return {"success": True, "message": "OTP verified successfully (Demo Service)"}


@router.get("/me", response_model=UserResponse)
def get_current_profile(current_user: User = Depends(get_current_user)):
    return current_user


def _apply_updates(target, data: dict, allowed_fields: set) -> None:
    for field in allowed_fields:
        if field in data and data[field] is not None:
            setattr(target, field, data[field])


@router.put("/me", response_model=UserResponse)
def update_current_profile(
    update_data: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    payload = update_data.model_dump(exclude_unset=True)

    _apply_updates(current_user, payload, {"name", "email", "preferred_language", "location"})

    # Never allow role or verification escalation via /me
    if current_user.role == "FARMER":
        if not current_user.farmer_profile:
            current_user.farmer_profile = FarmerProfile(user_id=current_user.id, aadhaar_mock_verified=False)
            db.add(current_user.farmer_profile)
        _apply_updates(
            current_user.farmer_profile,
            payload,
            {
                "farm_size_acres",
                "land_unit",
                "primary_crops",
                "crop_varieties",
                "farm_name",
                "village",
                "taluk",
                "district",
                "state",
                "irrigation_type",
                "farming_method",
                "farming_experience_years",
                "soil_type",
                "farming_season",
                "harvest_availability",
                "cultivation_notes",
                "upi_id",
            },
        )

    elif current_user.role == "BUYER":
        if not current_user.buyer_profile:
            current_user.buyer_profile = BuyerProfile(
                user_id=current_user.id,
                business_name=payload.get("business_name") or f"{current_user.name} Trading Co.",
                verification_status="PENDING",
            )
            db.add(current_user.buyer_profile)
        _apply_updates(
            current_user.buyer_profile,
            payload,
            {
                "business_name",
                "representative_name",
                "gst_number",
                "business_type",
                "business_location",
                "business_address",
                "district",
                "state",
                "preferred_crops",
                "crop_varieties",
                "required_quantities",
                "measurement_unit",
                "purchasing_capacity",
                "buying_frequency",
                "transport_preferences",
                "payment_preferences",
                "delivery_locations",
            },
        )

    elif current_user.role == "TRANSPORT":
        if not current_user.transport_profile:
            current_user.transport_profile = TransportProfile(
                user_id=current_user.id,
                company_name=payload.get("company_name") or f"{current_user.name} Logistics",
                vehicle_number=payload.get("vehicle_number") or "",
                verification_status="PENDING",
                is_verified=False,
            )
            db.add(current_user.transport_profile)
        _apply_updates(
            current_user.transport_profile,
            payload,
            {
                "company_name",
                "contact_person",
                "vehicle_type",
                "transport_types",
                "vehicle_number",
                "driving_license",
                "max_capacity_tonnes",
                "capacity_unit",
                "base_rate_per_km",
                "pricing_model",
                "service_areas",
                "operating_routes",
                "crop_categories_handled",
                "working_hours",
                "availability_schedule",
                "district",
                "state",
            },
        )

    elif current_user.role == "STORAGE":
        if not current_user.storage_profile:
            current_user.storage_profile = StorageProfile(
                user_id=current_user.id,
                company_name=payload.get("company_name") or f"{current_user.name} Agro Storage",
                facility_name=payload.get("facility_name") or f"{current_user.name} Warehouse",
                address=payload.get("address") or current_user.location or "",
                verification_status="PENDING",
                inspection_status="PENDING",
                is_verified=False,
            )
            db.add(current_user.storage_profile)
        _apply_updates(
            current_user.storage_profile,
            payload,
            {
                "company_name",
                "contact_person",
                "facility_name",
                "warehouse_type",
                "address",
                "district",
                "state",
                "total_capacity_tonnes",
                "available_capacity_tonnes",
                "capacity_unit",
                "monthly_rate_per_quintal",
                "pricing_model",
                "crop_categories_supported",
                "storage_conditions",
                "temperature_management",
                "cold_storage_capable",
                "working_hours",
                "booking_availability",
                "loading_unloading_facilities",
                "transport_accessibility",
            },
        )

    elif current_user.role == "EQUIPMENT_OWNER":
        if not current_user.equipment_owner_profile:
            current_user.equipment_owner_profile = EquipmentOwnerProfile(
                user_id=current_user.id,
                business_name=payload.get("business_name") or f"{current_user.name} Agri Equipment",
                owner_name=payload.get("owner_name") or current_user.name,
                address=payload.get("address") or current_user.location or "",
                verification_status="PENDING",
                is_verified=False,
            )
            db.add(current_user.equipment_owner_profile)
        _apply_updates(
            current_user.equipment_owner_profile,
            payload,
            {
                "business_name",
                "owner_name",
                "owner_type",
                "gst_or_reg_number",
                "address",
                "district",
                "state",
                "service_areas",
                "working_hours",
                "contact_notes",
            },
        )

    elif current_user.role == "ADMIN":
        if not current_user.admin_profile:
            current_user.admin_profile = AdminProfile(user_id=current_user.id)
            db.add(current_user.admin_profile)
        _apply_updates(
            current_user.admin_profile,
            payload,
            {"department", "designation", "responsibilities", "managed_region", "contact_notes"},
        )

    db.commit()
    db.refresh(current_user)
    return current_user
