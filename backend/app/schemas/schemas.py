from typing import Optional, List, Any, Dict
from datetime import datetime
from pydantic import BaseModel, EmailStr, Field

# ----------------- AUTH & USER -----------------
class Token(BaseModel):
    access_token: str
    token_type: str
    user_id: int
    name: str
    email: Optional[str] = None
    mobile: str
    role: str
    preferred_language: str
    location: str
    is_super_admin: bool = False
    verification_status: Optional[str] = "NOT_SUBMITTED"

class TokenPayload(BaseModel):
    sub: Optional[str] = None
    role: Optional[str] = None
    exp: Optional[int] = None

class UserRegister(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: Optional[EmailStr] = None
    mobile: str = Field(..., min_length=10, max_length=15)
    password: str = Field(..., min_length=6)
    role: str = Field(default="FARMER")  # FARMER, BUYER, TRANSPORT, STORAGE, EQUIPMENT_OWNER (ADMIN invite-only)
    admin_invite_token: Optional[str] = None
    preferred_language: str = Field(default="en")
    location: str = Field(default="")
    # Farmer specific
    farm_size_acres: Optional[float] = Field(default=None, gt=0, le=100000)
    land_unit: Optional[str] = Field(default="acres", max_length=50)
    primary_crops: Optional[str] = Field(default=None, max_length=255)
    crop_varieties: Optional[str] = Field(default=None, max_length=255)
    farm_name: Optional[str] = Field(default=None, max_length=150)
    village: Optional[str] = Field(default=None, max_length=100)
    taluk: Optional[str] = Field(default=None, max_length=100)
    district: Optional[str] = Field(default=None, max_length=100)
    state: Optional[str] = Field(default=None, max_length=100)
    irrigation_type: Optional[str] = Field(default=None, max_length=100)
    farming_method: Optional[str] = Field(default=None, max_length=100)
    farming_experience_years: Optional[int] = Field(default=None, ge=0, le=100)
    soil_type: Optional[str] = Field(default=None, max_length=100)
    farming_season: Optional[str] = Field(default=None, max_length=100)
    harvest_availability: Optional[str] = Field(default=None, max_length=150)
    cultivation_notes: Optional[str] = None
    upi_id: Optional[str] = Field(default=None, max_length=100)
    # Buyer specific
    business_name: Optional[str] = Field(default=None, max_length=150)
    representative_name: Optional[str] = Field(default=None, max_length=100)
    gst_number: Optional[str] = Field(default=None, max_length=50)
    business_type: Optional[str] = Field(default=None, max_length=50)
    business_location: Optional[str] = Field(default=None, max_length=150)
    business_address: Optional[str] = Field(default=None, max_length=255)
    preferred_crops: Optional[str] = Field(default=None, max_length=255)
    required_quantities: Optional[str] = Field(default=None, max_length=150)
    measurement_unit: Optional[str] = Field(default="quintal", max_length=50)
    purchasing_capacity: Optional[str] = Field(default=None, max_length=150)
    buying_frequency: Optional[str] = Field(default=None, max_length=100)
    transport_preferences: Optional[str] = Field(default=None, max_length=150)
    payment_preferences: Optional[str] = Field(default=None, max_length=150)
    delivery_locations: Optional[str] = Field(default=None, max_length=255)
    # Transport specific
    company_name: Optional[str] = None
    contact_person: Optional[str] = None
    vehicle_type: Optional[str] = None
    transport_types: Optional[str] = None
    vehicle_number: Optional[str] = None
    driving_license: Optional[str] = None
    max_capacity_tonnes: Optional[float] = Field(default=None, gt=0)
    capacity_unit: Optional[str] = Field(default="tonnes", max_length=30)
    base_rate_per_km: Optional[float] = Field(default=None, gt=0)
    pricing_model: Optional[str] = None
    service_areas: Optional[str] = None
    operating_routes: Optional[str] = None
    crop_categories_handled: Optional[str] = None
    working_hours: Optional[str] = None
    availability_schedule: Optional[str] = None
    # Storage specific
    facility_name: Optional[str] = None
    warehouse_type: Optional[str] = None
    address: Optional[str] = None
    total_capacity_tonnes: Optional[float] = Field(default=None, gt=0)
    available_capacity_tonnes: Optional[float] = Field(default=None, ge=0)
    monthly_rate_per_quintal: Optional[float] = Field(default=None, ge=0)
    crop_categories_supported: Optional[str] = None
    storage_conditions: Optional[str] = None
    temperature_management: Optional[str] = None
    cold_storage_capable: Optional[bool] = None
    booking_availability: Optional[str] = None
    loading_unloading_facilities: Optional[bool] = None
    transport_accessibility: Optional[str] = None
    # Equipment Owner specific
    owner_name: Optional[str] = Field(default=None, max_length=100)
    owner_type: Optional[str] = Field(default=None, max_length=80)
    gst_or_reg_number: Optional[str] = Field(default=None, max_length=60)
    contact_notes: Optional[str] = None
    # Admin specific (only when onboarding via verified invite or provisioning code)
    admin_provisioning_code: Optional[str] = None
    organization: Optional[str] = None
    department: Optional[str] = None
    designation: Optional[str] = None
    responsibilities: Optional[str] = None
    managed_region: Optional[str] = None

class UserLogin(BaseModel):
    mobile_or_email: str
    password: str

class MockOTPRequest(BaseModel):
    mobile: str

class MockOTPVerify(BaseModel):
    mobile: str
    otp: str

class UserProfileUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    email: Optional[EmailStr] = None
    preferred_language: Optional[str] = Field(default=None, max_length=10)
    location: Optional[str] = Field(default=None, max_length=150)
    # Farmer specific
    farm_size_acres: Optional[float] = Field(default=None, gt=0, le=100000)
    land_unit: Optional[str] = Field(default=None, max_length=50)
    primary_crops: Optional[str] = Field(default=None, max_length=255)
    crop_varieties: Optional[str] = Field(default=None, max_length=255)
    farm_name: Optional[str] = Field(default=None, max_length=150)
    village: Optional[str] = Field(default=None, max_length=100)
    taluk: Optional[str] = Field(default=None, max_length=100)
    district: Optional[str] = Field(default=None, max_length=100)
    state: Optional[str] = Field(default=None, max_length=100)
    irrigation_type: Optional[str] = Field(default=None, max_length=100)
    farming_method: Optional[str] = Field(default=None, max_length=100)
    farming_experience_years: Optional[int] = Field(default=None, ge=0, le=100)
    soil_type: Optional[str] = Field(default=None, max_length=100)
    farming_season: Optional[str] = Field(default=None, max_length=100)
    harvest_availability: Optional[str] = Field(default=None, max_length=150)
    cultivation_notes: Optional[str] = None
    upi_id: Optional[str] = Field(default=None, max_length=100)
    # Buyer specific
    business_name: Optional[str] = Field(default=None, max_length=150)
    representative_name: Optional[str] = Field(default=None, max_length=100)
    gst_number: Optional[str] = Field(default=None, max_length=50)
    business_type: Optional[str] = Field(default=None, max_length=50)
    business_location: Optional[str] = Field(default=None, max_length=150)
    business_address: Optional[str] = Field(default=None, max_length=255)
    preferred_crops: Optional[str] = Field(default=None, max_length=255)
    crop_varieties: Optional[str] = Field(default=None, max_length=255)
    required_quantities: Optional[str] = Field(default=None, max_length=150)
    measurement_unit: Optional[str] = Field(default=None, max_length=50)
    purchasing_capacity: Optional[str] = Field(default=None, max_length=150)
    buying_frequency: Optional[str] = Field(default=None, max_length=100)
    transport_preferences: Optional[str] = Field(default=None, max_length=150)
    payment_preferences: Optional[str] = Field(default=None, max_length=150)
    delivery_locations: Optional[str] = Field(default=None, max_length=255)
    # Transport specific
    company_name: Optional[str] = Field(default=None, max_length=150)
    contact_person: Optional[str] = Field(default=None, max_length=100)
    vehicle_type: Optional[str] = Field(default=None, max_length=100)
    transport_types: Optional[str] = Field(default=None, max_length=255)
    vehicle_number: Optional[str] = Field(default=None, max_length=50)
    driving_license: Optional[str] = Field(default=None, max_length=50)
    max_capacity_tonnes: Optional[float] = Field(default=None, gt=0)
    capacity_unit: Optional[str] = Field(default=None, max_length=30)
    base_rate_per_km: Optional[float] = Field(default=None, gt=0)
    pricing_model: Optional[str] = Field(default=None, max_length=100)
    service_areas: Optional[str] = Field(default=None, max_length=255)
    operating_routes: Optional[str] = Field(default=None, max_length=255)
    crop_categories_handled: Optional[str] = Field(default=None, max_length=255)
    working_hours: Optional[str] = Field(default=None, max_length=100)
    availability_schedule: Optional[str] = Field(default=None, max_length=150)
    # Storage specific
    facility_name: Optional[str] = Field(default=None, max_length=150)
    warehouse_type: Optional[str] = Field(default=None, max_length=100)
    address: Optional[str] = Field(default=None, max_length=255)
    total_capacity_tonnes: Optional[float] = Field(default=None, gt=0)
    available_capacity_tonnes: Optional[float] = Field(default=None, ge=0)
    monthly_rate_per_quintal: Optional[float] = Field(default=None, ge=0)
    crop_categories_supported: Optional[str] = Field(default=None, max_length=255)
    storage_conditions: Optional[str] = Field(default=None, max_length=255)
    temperature_management: Optional[str] = Field(default=None, max_length=150)
    cold_storage_capable: Optional[bool] = None
    booking_availability: Optional[str] = Field(default=None, max_length=150)
    loading_unloading_facilities: Optional[bool] = None
    transport_accessibility: Optional[str] = Field(default=None, max_length=150)
    # Equipment Owner specific
    owner_name: Optional[str] = Field(default=None, max_length=100)
    owner_type: Optional[str] = Field(default=None, max_length=80)
    gst_or_reg_number: Optional[str] = Field(default=None, max_length=60)
    # Admin specific (only writable by admin themselves for non-privilege fields)
    department: Optional[str] = Field(default=None, max_length=120)
    designation: Optional[str] = Field(default=None, max_length=120)
    responsibilities: Optional[str] = None
    managed_region: Optional[str] = Field(default=None, max_length=150)
    contact_notes: Optional[str] = None

class FarmerProfileResponse(BaseModel):
    id: int
    user_id: int
    farm_size_acres: Optional[float] = None
    land_unit: Optional[str] = "acres"
    primary_crops: Optional[str] = None
    crop_varieties: Optional[str] = None
    farm_name: Optional[str] = None
    village: Optional[str] = None
    taluk: Optional[str] = None
    district: Optional[str] = None
    state: Optional[str] = None
    irrigation_type: Optional[str] = None
    farming_method: Optional[str] = None
    farming_experience_years: Optional[int] = None
    soil_type: Optional[str] = None
    farming_season: Optional[str] = None
    harvest_availability: Optional[str] = None
    cultivation_notes: Optional[str] = None
    upi_id: Optional[str] = None
    aadhaar_mock_verified: Optional[bool] = True

    class Config:
        from_attributes = True

class BuyerProfileResponse(BaseModel):
    id: int
    user_id: int
    business_name: str
    representative_name: Optional[str] = None
    gst_number: Optional[str] = None
    pan_number: Optional[str] = None
    business_type: str
    business_location: Optional[str] = None
    business_address: Optional[str] = None
    district: Optional[str] = None
    state: Optional[str] = None
    preferred_crops: Optional[str] = None
    crop_varieties: Optional[str] = None
    required_quantities: Optional[str] = None
    measurement_unit: Optional[str] = "quintal"
    purchasing_capacity: Optional[str] = None
    buying_frequency: Optional[str] = None
    transport_preferences: Optional[str] = None
    payment_preferences: Optional[str] = None
    delivery_locations: Optional[str] = None
    verification_status: str

    class Config:
        from_attributes = True

class TransportProfileResponse(BaseModel):
    id: int
    user_id: int
    company_name: str
    contact_person: Optional[str] = None
    vehicle_type: Optional[str] = None
    transport_types: Optional[str] = None
    vehicle_number: Optional[str] = None
    driving_license: Optional[str] = None
    max_capacity_tonnes: Optional[float] = None
    capacity_unit: Optional[str] = "tonnes"
    base_rate_per_km: Optional[float] = None
    pricing_model: Optional[str] = None
    service_areas: Optional[str] = None
    operating_routes: Optional[str] = None
    crop_categories_handled: Optional[str] = None
    working_hours: Optional[str] = None
    availability_schedule: Optional[str] = None
    district: Optional[str] = None
    state: Optional[str] = None
    verification_status: Optional[str] = "PENDING"
    is_verified: Optional[bool] = False
    rating: Optional[float] = 4.9

    class Config:
        from_attributes = True

class StorageProfileResponse(BaseModel):
    id: int
    user_id: int
    company_name: str
    contact_person: Optional[str] = None
    facility_name: str
    warehouse_type: Optional[str] = None
    address: Optional[str] = None
    district: Optional[str] = None
    state: Optional[str] = None
    total_capacity_tonnes: Optional[float] = None
    available_capacity_tonnes: Optional[float] = None
    capacity_unit: Optional[str] = "tonnes"
    monthly_rate_per_quintal: Optional[float] = None
    pricing_model: Optional[str] = None
    crop_categories_supported: Optional[str] = None
    storage_conditions: Optional[str] = None
    temperature_management: Optional[str] = None
    cold_storage_capable: Optional[bool] = False
    working_hours: Optional[str] = None
    booking_availability: Optional[str] = None
    loading_unloading_facilities: Optional[bool] = True
    transport_accessibility: Optional[str] = None
    inspection_status: Optional[str] = "PENDING"
    verification_status: Optional[str] = "PENDING"
    has_cctv: Optional[bool] = True
    is_fssai_certified: Optional[bool] = False
    is_verified: Optional[bool] = False

    class Config:
        from_attributes = True

class EquipmentOwnerProfileResponse(BaseModel):
    id: int
    user_id: int
    business_name: Optional[str] = None
    owner_name: Optional[str] = None
    owner_type: Optional[str] = "Individual Owner"
    gst_or_reg_number: Optional[str] = None
    address: Optional[str] = None
    district: Optional[str] = None
    state: Optional[str] = None
    service_areas: Optional[str] = None
    working_hours: Optional[str] = None
    contact_notes: Optional[str] = None
    verification_status: Optional[str] = "PENDING"
    is_verified: Optional[bool] = False

    class Config:
        from_attributes = True


class AdminProfileResponse(BaseModel):
    id: int
    user_id: int
    organization: Optional[str] = None
    department: Optional[str] = None
    designation: Optional[str] = None
    responsibilities: Optional[str] = None
    managed_region: Optional[str] = None
    contact_notes: Optional[str] = None

    class Config:
        from_attributes = True

class UserResponse(BaseModel):
    id: int
    name: str
    email: Optional[str] = None
    mobile: str
    role: str
    preferred_language: str
    location: str
    is_verified: bool
    verification_status: Optional[str] = "NOT_SUBMITTED"
    is_active: bool
    is_super_admin: bool = False
    created_at: datetime
    farmer_profile: Optional[FarmerProfileResponse] = None
    buyer_profile: Optional[BuyerProfileResponse] = None
    transport_profile: Optional[TransportProfileResponse] = None
    storage_profile: Optional[StorageProfileResponse] = None
    equipment_owner_profile: Optional[EquipmentOwnerProfileResponse] = None
    admin_profile: Optional[AdminProfileResponse] = None

    class Config:
        from_attributes = True

class AdminInviteCreateRequest(BaseModel):
    email: EmailStr
    name: Optional[str] = None
    department: Optional[str] = "Marketplace Operations"
    designation: Optional[str] = "Platform Administrator"
    managed_region: Optional[str] = "National"
    expires_hours: int = Field(default=48, ge=1, le=720)

class AdminCreateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    mobile: str = Field(..., min_length=10, max_length=15)
    password: str = Field(..., min_length=6)
    preferred_language: str = "en"
    location: str = "Bengaluru, India"
    organization: Optional[str] = None
    department: Optional[str] = "Marketplace Operations"
    designation: Optional[str] = "Platform Administrator"
    responsibilities: Optional[str] = None
    managed_region: Optional[str] = "National"
    is_super_admin: bool = False

# ----------------- CROP LISTINGS -----------------
class CropListingCreate(BaseModel):
    crop_name: str = Field(..., min_length=2)
    category: str = Field(default="Vegetables")
    quantity: float = Field(..., gt=0)
    allow_partial_sales: bool = Field(default=False)
    unit: str = Field(default="quintal")
    quality: str = Field(default="Grade A")
    expected_price: float = Field(..., gt=0)
    minimum_price: float = Field(..., gt=0)
    harvest_date: Optional[str] = None
    bidding_end_at: Optional[datetime] = None
    description: Optional[str] = None
    location: Optional[str] = "India"
    image_url: Optional[str] = None

class CropListingUpdate(BaseModel):
    crop_name: Optional[str] = None
    category: Optional[str] = None
    quantity: Optional[float] = None
    allow_partial_sales: Optional[bool] = None
    unit: Optional[str] = None
    quality: Optional[str] = None
    expected_price: Optional[float] = None
    minimum_price: Optional[float] = None
    harvest_date: Optional[str] = None
    bidding_end_at: Optional[datetime] = None
    description: Optional[str] = None
    location: Optional[str] = None
    status: Optional[str] = None
    image_url: Optional[str] = None

class CropListingResponse(BaseModel):
    id: int
    farmer_id: int
    farmer_name: Optional[str] = None
    farmer_mobile: Optional[str] = None
    crop_name: str
    category: str
    quantity: float
    remaining_quantity: Optional[float] = None
    allow_partial_sales: bool = False
    unit: str
    quality: str
    expected_price: float
    minimum_price: float
    harvest_date: str
    bidding_end_at: Optional[datetime] = None
    description: Optional[str] = None
    location: str
    status: str
    image_url: Optional[str] = None
    current_highest_bid: Optional[float] = None
    highest_bid_id: Optional[int] = None
    total_bids_count: int = 0
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ----------------- BIDS -----------------
class BidCreate(BaseModel):
    listing_id: int
    bid_amount: float = Field(..., gt=0)  # price per unit
    requested_quantity: Optional[float] = Field(default=None, gt=0)
    pickup_date: Optional[str] = None
    transport_arrangement: Optional[str] = Field(default="Buyer Arranged", max_length=100)
    delivery_requirements: Optional[str] = None

class BidResponse(BaseModel):
    id: int
    listing_id: int
    crop_name: Optional[str] = None
    listing_status: Optional[str] = None
    listing_unit: Optional[str] = "quintal"
    listing_quantity: Optional[float] = None
    listing_remaining_quantity: Optional[float] = None
    listing_allow_partial_sales: bool = False
    buyer_id: int
    buyer_name: Optional[str] = None
    buyer_business: Optional[str] = None
    buyer_verification_status: Optional[str] = "PENDING"
    buyer_location: Optional[str] = None
    bid_amount: float
    requested_quantity: float
    total_bid_amount: float
    pickup_date: Optional[str] = None
    transport_arrangement: Optional[str] = "Buyer Arranged"
    delivery_requirements: Optional[str] = None
    rejection_reason: Optional[str] = None
    status: str
    is_highest_bid: bool = False
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class BidAcceptRequest(BaseModel):
    bid_id: Optional[int] = None
    notes: Optional[str] = None
    partial_quantity: Optional[float] = Field(default=None, gt=0)
    pickup_location: Optional[str] = None
    confirmation_hours: Optional[int] = Field(default=None, ge=1, le=168)

class BidRejectRequest(BaseModel):
    reason: Optional[str] = "Farmer selected a different offer"

# ----------------- TRANSACTIONS & ORDERS -----------------
class TransactionResponse(BaseModel):
    id: int
    order_number: Optional[str] = None
    listing_id: int
    crop_name: Optional[str] = None
    accepted_bid_id: Optional[int] = None
    farmer_id: int
    farmer_name: Optional[str] = None
    buyer_id: int
    buyer_name: Optional[str] = None
    buyer_business: Optional[str] = None
    quantity: float
    unit: Optional[str] = "quintal"
    agreed_price: float
    total_amount: float
    is_partial_sale: bool = False
    payment_status: str
    payment_method: Optional[str] = "Wallet Sandbox (DEMO)"
    is_demo_payment: bool = True
    payment_type: Optional[str] = "CROP_AUCTION_PURCHASE"
    delivery_charge: Optional[float] = 0.0
    platform_charge: Optional[float] = 0.0
    payable_amount: Optional[float] = None
    cashfree_order_id: Optional[str] = None
    cashfree_payment_id: Optional[str] = None
    settlement_status: Optional[str] = "NOT_APPLICABLE"
    settlement_note: Optional[str] = None
    seller_share_amount: Optional[float] = None
    platform_commission_amount: Optional[float] = None
    payment_id: Optional[int] = None
    invoice_id: Optional[int] = None
    invoice_number: Optional[str] = None
    invoice_status: Optional[str] = None
    order_source: Optional[str] = "AUCTION"
    shipping_address: Optional[str] = None
    order_confirmation_status: Optional[str] = "PENDING_BUYER_CONFIRMATION"
    confirmation_deadline: Optional[datetime] = None
    buyer_confirmed_at: Optional[datetime] = None
    pickup_scheduled_at: Optional[str] = None
    pickup_location: Optional[str] = None
    transport_arrangement: Optional[str] = None
    pickup_change_request: Optional[str] = None
    delivery_status: Optional[str] = "PENDING_PICKUP"
    delivery_confirmed_at: Optional[datetime] = None
    transaction_status: str
    receipt_number: str
    notes: Optional[str] = None
    cancelled_at: Optional[datetime] = None
    cancellation_reason: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class OrderConfirmRequest(BaseModel):
    pickup_date: Optional[str] = None
    transport_arrangement: Optional[str] = None
    notes: Optional[str] = None

class OrderRescheduleRequest(BaseModel):
    requested_pickup_date: str = Field(..., min_length=3)
    reason: str = Field(..., min_length=3)

class OrderPickupScheduleRequest(BaseModel):
    pickup_scheduled_at: str = Field(..., min_length=3)
    pickup_location: Optional[str] = None
    transport_arrangement: Optional[str] = None

class OrderHandoverConfirmRequest(BaseModel):
    otp_code: Optional[str] = None
    notes: Optional[str] = None

class OrderCancelRequest(BaseModel):
    reason: str = Field(..., min_length=3)

# ----------------- WALLET -----------------
class WalletDepositRequest(BaseModel):
    amount: float = Field(..., gt=0, le=1000000)
    payment_method: str = Field(default="UPI (Demo Sandbox)")
    idempotency_key: Optional[str] = None

class WalletTransactionResponse(BaseModel):
    id: int
    wallet_id: int
    amount: float
    transaction_type: str
    reference_id: str
    description: str
    status: str
    is_demo_payment: bool
    created_at: datetime

    class Config:
        from_attributes = True

class WalletAccountResponse(BaseModel):
    id: int
    buyer_id: int
    balance: float
    currency: str
    recent_transactions: List[WalletTransactionResponse] = []
    updated_at: datetime

    class Config:
        from_attributes = True

# ----------------- REWARDS -----------------
class RewardsSummaryResponse(BaseModel):
    farmer_id: int
    total_points: int
    available_points: int
    redeemed_points: int
    history: List[Any] = []

class RewardLedgerResponse(BaseModel):
    id: int
    farmer_id: int
    points: int
    activity_type: str
    reference_id: Optional[str] = None
    description: str
    created_at: datetime

    class Config:
        from_attributes = True

# ----------------- EQUIPMENT MARKETPLACE -----------------
class EquipmentBlockedRange(BaseModel):
    start: str
    end: str
    reason: Optional[str] = "Owner blocked"


class EquipmentOwnerSummary(BaseModel):
    id: Optional[int] = None
    name: str
    business_name: Optional[str] = None
    owner_type: Optional[str] = "Individual Owner"
    location: Optional[str] = None
    service_areas: Optional[str] = None
    mobile: Optional[str] = None
    verification_status: Optional[str] = "PENDING"
    is_verified: bool = False


class EquipmentProductCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    category: str = Field(..., min_length=2, max_length=100)
    brand: Optional[str] = Field(default=None, max_length=100)
    model_name: Optional[str] = Field(default=None, max_length=100)
    manufacturing_year: Optional[int] = Field(default=None, ge=1950, le=2030)
    description: Optional[str] = None
    condition: str = Field(default="Good", max_length=50)
    specifications: Optional[Dict[str, Any]] = None
    specifications_text: Optional[str] = None
    photos: Optional[List[str]] = None
    image_url: Optional[str] = None
    listing_mode: str = Field(default="BOTH")  # RENT, SALE, BOTH
    hourly_rate: Optional[float] = Field(default=None, ge=0)
    daily_rate: Optional[float] = Field(default=None, ge=0)
    weekly_rate: Optional[float] = Field(default=None, ge=0)
    selling_price: Optional[float] = Field(default=None, ge=0)
    price: Optional[float] = Field(default=None, ge=0)
    delivery_charge: float = Field(default=0.0, ge=0)
    discount_percentage: float = Field(default=0.0, ge=0, le=90)
    reward_points_accepted: int = Field(default=500, ge=0)
    stock_quantity: int = Field(default=1, ge=0)
    available_from: Optional[str] = None
    available_to: Optional[str] = None
    availability_status: str = Field(default="AVAILABLE")
    location: str = Field(..., min_length=2, max_length=150)
    service_areas: Optional[str] = Field(default=None, max_length=255)


class EquipmentProductUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    category: Optional[str] = Field(default=None, max_length=100)
    brand: Optional[str] = Field(default=None, max_length=100)
    model_name: Optional[str] = Field(default=None, max_length=100)
    manufacturing_year: Optional[int] = Field(default=None, ge=1950, le=2030)
    description: Optional[str] = None
    condition: Optional[str] = Field(default=None, max_length=50)
    specifications: Optional[Dict[str, Any]] = None
    specifications_text: Optional[str] = None
    photos: Optional[List[str]] = None
    image_url: Optional[str] = None
    listing_mode: Optional[str] = None
    hourly_rate: Optional[float] = Field(default=None, ge=0)
    daily_rate: Optional[float] = Field(default=None, ge=0)
    weekly_rate: Optional[float] = Field(default=None, ge=0)
    selling_price: Optional[float] = Field(default=None, ge=0)
    price: Optional[float] = Field(default=None, ge=0)
    delivery_charge: Optional[float] = Field(default=None, ge=0)
    discount_percentage: Optional[float] = Field(default=None, ge=0, le=90)
    reward_points_accepted: Optional[int] = Field(default=None, ge=0)
    stock_quantity: Optional[int] = Field(default=None, ge=0)
    available_from: Optional[str] = None
    available_to: Optional[str] = None
    availability_status: Optional[str] = None
    location: Optional[str] = Field(default=None, max_length=150)
    service_areas: Optional[str] = Field(default=None, max_length=255)
    is_active: Optional[bool] = None


class EquipmentAvailabilityUpdate(BaseModel):
    availability_status: str = Field(default="AVAILABLE")
    available_from: Optional[str] = None
    available_to: Optional[str] = None
    blocked_dates: Optional[List[EquipmentBlockedRange]] = None


class EquipmentProductResponse(BaseModel):
    id: int
    owner_id: Optional[int] = None
    owner: Optional[EquipmentOwnerSummary] = None
    name: str
    category: str
    brand: Optional[str] = None
    model_name: Optional[str] = None
    manufacturing_year: Optional[int] = None
    condition: str = "Good"
    specifications: Optional[Dict[str, Any]] = None
    specifications_text: Optional[str] = None
    photos: List[str] = []
    listing_mode: str = "BOTH"
    price: float
    hourly_rate: Optional[float] = None
    daily_rate: Optional[float] = None
    weekly_rate: Optional[float] = None
    selling_price: Optional[float] = None
    delivery_charge: float = 0.0
    discount_percentage: float
    discounted_price: float
    sponsored_label: Optional[str] = None
    reward_points_accepted: int
    description: Optional[str] = None
    image_url: Optional[str] = None
    stock_quantity: int
    rating: float
    available_from: Optional[str] = None
    available_to: Optional[str] = None
    availability_status: str = "AVAILABLE"
    blocked_dates: List[Dict[str, Any]] = []
    booked_ranges: List[Dict[str, Any]] = []
    location: Optional[str] = None
    service_areas: Optional[str] = None
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class EquipmentOrderCreate(BaseModel):
    product_id: int
    quantity: int = Field(default=1, gt=0)
    points_to_redeem: int = Field(default=0, ge=0)
    shipping_address: str = Field(..., min_length=5)


class EquipmentRentalRequestCreate(BaseModel):
    start_date: str = Field(..., min_length=10, max_length=30)
    end_date: str = Field(..., min_length=10, max_length=30)
    duration_unit: str = Field(default="DAY")  # HOUR, DAY, WEEK
    duration_count: Optional[int] = Field(default=None, ge=1)
    shipping_address: str = Field(..., min_length=5, max_length=255)
    notes: Optional[str] = None


class EquipmentPurchaseRequestCreate(BaseModel):
    quantity: int = Field(default=1, gt=0)
    points_to_redeem: int = Field(default=0, ge=0)
    shipping_address: str = Field(..., min_length=5, max_length=255)
    notes: Optional[str] = None


class EquipmentRequestActionPayload(BaseModel):
    notes: Optional[str] = None
    reason: Optional[str] = None
    return_condition: Optional[str] = None


class EquipmentOrderResponse(BaseModel):
    id: int
    user_id: int
    owner_id: Optional[int] = None
    product_id: int
    product_name: Optional[str] = None
    order_type: str = "PURCHASE"
    quantity: int
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    duration_unit: Optional[str] = None
    duration_count: int = 1
    delivery_charge: float = 0.0
    total_price: float
    reward_points_used: int
    cash_amount: float
    order_status: str
    booking_status: str = "REQUESTED"
    payment_status: str = "UNPAID (Payment on Handover)"
    is_demo_payment: bool = False
    payment_type: Optional[str] = "EQUIPMENT_PURCHASE"
    platform_charge: Optional[float] = 0.0
    payable_amount: Optional[float] = None
    cashfree_order_id: Optional[str] = None
    cashfree_payment_id: Optional[str] = None
    settlement_status: Optional[str] = "NOT_APPLICABLE"
    seller_share_amount: Optional[float] = None
    platform_commission_amount: Optional[float] = None
    shipping_address: str
    requester_name: Optional[str] = None
    requester_mobile: Optional[str] = None
    owner_name: Optional[str] = None
    owner_business: Optional[str] = None
    buyer_notes: Optional[str] = None
    owner_notes: Optional[str] = None
    rejection_reason: Optional[str] = None
    handover_notes: Optional[str] = None
    return_condition: Optional[str] = None
    return_notes: Optional[str] = None
    approved_at: Optional[datetime] = None
    confirmed_at: Optional[datetime] = None
    handover_at: Optional[datetime] = None
    returned_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True


class EquipmentMaintenanceCreate(BaseModel):
    maintenance_date: str = Field(..., min_length=8, max_length=30)
    title: str = Field(..., min_length=2, max_length=150)
    description: Optional[str] = None
    cost: float = Field(default=0.0, ge=0)
    status: str = Field(default="COMPLETED")


class EquipmentMaintenanceResponse(BaseModel):
    id: int
    equipment_id: int
    equipment_name: Optional[str] = None
    owner_id: int
    maintenance_date: str
    title: str
    description: Optional[str] = None
    cost: float
    status: str
    created_at: datetime

    class Config:
        from_attributes = True

# ----------------- MARKET PRICES -----------------
class MarketPriceResponse(BaseModel):
    id: int
    crop_name: str
    state: str
    district: str
    market_name: str
    min_price: float
    max_price: float
    modal_price: float
    unit: str
    reporting_date: str
    source: str
    is_demo_data: bool
    imported_at: datetime

    class Config:
        from_attributes = True

class MarketRecommendationRequest(BaseModel):
    crop_name: str
    quantity: float
    farmer_location: str
    state: Optional[str] = None
    district: Optional[str] = None
    market_name: Optional[str] = None
    unit: str = "quintal"
    estimated_distance_km: Optional[float] = 45.0
    transport_rate_per_km_quintal: Optional[float] = 2.5
    other_costs: Optional[float] = 500.0

class MarketRecommendationResponse(BaseModel):
    crop_name: str
    quantity: float
    unit: str
    recommended_market: str
    reported_modal_price: float
    gross_amount: float
    estimated_transport_cost: float
    other_costs: float
    estimated_net_amount: float
    comparison_markets: List[dict]
    rationale: str
    disclaimer: str


# ----------------- MARKET INTELLIGENCE LOCATION & NEARBY MANDIS -----------------
class ReverseGeocodeRequest(BaseModel):
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)


class ReverseGeocodeResponse(BaseModel):
    status: str  # OK | OUT_OF_REGION | FAILED
    message: Optional[str] = None
    state: Optional[str] = None
    district: Optional[str] = None
    taluk: Optional[str] = None
    village_or_city: Optional[str] = None
    postcode: Optional[str] = None
    display_address: Optional[str] = None
    country_code: Optional[str] = None
    is_gps_verified: bool = True
    matched_district: Optional[str] = None
    matched_state: Optional[str] = None
    source: str = "OpenStreetMap Nominatim"


class LocationValidationRequest(BaseModel):
    state: str = Field(..., min_length=1)
    district: Optional[str] = None
    taluk: Optional[str] = None
    village: Optional[str] = None
    market_name: Optional[str] = None


class LocationValidationResponse(BaseModel):
    valid: bool
    errors: List[str] = []
    normalized_state: Optional[str] = None
    normalized_district: Optional[str] = None
    normalized_market: Optional[str] = None
    available_mandis_count: int = 0


class NearbyMandisRequest(BaseModel):
    state: Optional[str] = None
    district: Optional[str] = None
    crop_name: Optional[str] = None
    latitude: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    limit: int = Field(default=20, ge=1, le=50)


class MandiLocationItem(BaseModel):
    market_name: str
    district: str
    state: str
    distance_km: Optional[float] = None
    coordinates_available: bool = False
    distance_note: Optional[str] = None
    same_district: bool = False
    has_crop_price: bool = False
    min_price: Optional[float] = None
    max_price: Optional[float] = None
    modal_price: Optional[float] = None
    unit: Optional[str] = None
    reporting_date: Optional[str] = None
    source: Optional[str] = None
    available_crops: List[str] = []


class NearbyMandisResponse(BaseModel):
    status: str  # OK | NO_MANDIS
    message: Optional[str] = None
    coordinates_used: bool = False
    mandis: List[MandiLocationItem] = []


class MarketLocationPreferencePayload(BaseModel):
    selection_mode: str = Field(default="manual")  # gps | manual | profile
    is_gps_verified: bool = False
    state: Optional[str] = Field(default=None, max_length=100)
    district: Optional[str] = Field(default=None, max_length=100)
    taluk: Optional[str] = Field(default=None, max_length=100)
    village: Optional[str] = Field(default=None, max_length=120)
    market_name: Optional[str] = Field(default=None, max_length=160)
    location_label: Optional[str] = Field(default=None, max_length=255)


class MarketLocationPreferenceResponse(BaseModel):
    has_saved_preference: bool = False
    selection_mode: str = "manual"
    is_gps_verified: bool = False
    state: Optional[str] = None
    district: Optional[str] = None
    taluk: Optional[str] = None
    village: Optional[str] = None
    market_name: Optional[str] = None
    location_label: Optional[str] = None
    updated_at: Optional[datetime] = None

# ----------------- AI ASSISTANT & VOICE -----------------
class AIChatRequest(BaseModel):
    message: str
    session_id: Optional[int] = None
    language: Optional[str] = "en"
    audio_base64: Optional[str] = None
    confirm_action: Optional[bool] = False
    confirmed_tool_call: Optional[Dict[str, Any]] = None

class AIToolCallAction(BaseModel):
    tool_name: str
    arguments: Dict[str, Any] = {}
    requires_confirmation: bool = False
    executed: bool = False
    confirmation_prompt: Optional[str] = None
    result_summary: Optional[str] = None

class AIChatResponse(BaseModel):
    session_id: int
    message_id: Optional[int] = None
    reply: str
    language: str
    is_demo_fallback: bool = False
    provider: str = "ollama"
    model_name: Optional[str] = None
    audio_base64: Optional[str] = None
    sources: List[str] = []
    intent: Optional[str] = "GENERAL"  # GENERAL, PROFILE_BUILDER
    status: str = "COMPLETED"
    error_message: Optional[str] = None
    pending_confirmation: Optional[AIToolCallAction] = None
    tool_actions: List[AIToolCallAction] = []
    usage: Optional[Dict[str, int]] = None
    created_at: datetime

class AIMessageResponse(BaseModel):
    id: int
    session_id: int
    sender: str
    message: str
    language: str
    is_demo_fallback: bool = False
    provider: Optional[str] = "ollama"
    model_name: Optional[str] = None
    status: Optional[str] = "COMPLETED"
    error_message: Optional[str] = None
    sources: List[str] = []
    tool_calls: List[Dict[str, Any]] = []
    prompt_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0
    created_at: datetime

class AIConversationSummary(BaseModel):
    id: int
    title: str
    role_context: Optional[str] = None
    language: Optional[str] = "en"
    model_name: Optional[str] = None
    message_count: int = 0
    last_message_preview: Optional[str] = None
    created_at: datetime
    updated_at: datetime

class AIConversationCreate(BaseModel):
    title: Optional[str] = "New AgriConnect Conversation"
    language: Optional[str] = "en"

class AIConversationDetail(BaseModel):
    id: int
    title: str
    role_context: Optional[str] = None
    language: Optional[str] = "en"
    model_name: Optional[str] = None
    messages: List[AIMessageResponse] = []
    created_at: datetime
    updated_at: datetime

class VoiceTranscribeResponse(BaseModel):
    transcript: str
    detected_language: str
    language_name: str
    confidence: float
    provider: str
    model_name: Optional[str] = None
    is_demo_fallback: bool = False
    warning: Optional[str] = None

class VoiceSynthesizeRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=3000)
    language: str = "en"
    voice_name: Optional[str] = None
    speed: float = Field(default=1.0, ge=0.5, le=2.0)

class VoiceSynthesizeResponse(BaseModel):
    audio_base64: Optional[str] = None
    mime_type: str = "audio/wav"
    language: str
    voice_name: str
    provider: str
    model_name: Optional[str] = None
    is_demo_fallback: bool = False
    browser_tts_supported: bool = False
    warning: Optional[str] = None

class AIProfileBuilderRequest(BaseModel):
    role: str = "FARMER"
    current_profile: Dict[str, Any] = {}
    user_input: Optional[str] = ""
    language: Optional[str] = "en"
    last_question_field: Optional[str] = None
    is_existing_profile: bool = False
    mode: Optional[str] = None  # "create", "update", "ask_intent"
    draft_token: Optional[str] = None

class AIProfileBuilderResponse(BaseModel):
    reply: str
    updated_profile: Dict[str, Any]
    pending_changes: List[Dict[str, Any]] = []
    missing_fields: List[str]
    next_field: Optional[str] = None
    is_complete: bool = False
    detected_language: str = "en"
    voice_prompt: Optional[str] = None
    spoken_summary: Optional[str] = None
    confirmation_required: bool = False
    progress_percentage: int = 0
    mode: str = "create"
    validation_warning: Optional[str] = None
    command_handled: Optional[str] = None
    draft_id: Optional[int] = None
    role_security_notice: Optional[str] = None

class ProfileDraftUpsert(BaseModel):
    role: str = "FARMER"
    draft_data: Dict[str, Any] = {}
    conversation: List[Dict[str, Any]] = []
    draft_token: Optional[str] = None

class ProfileDraftResponse(BaseModel):
    id: int
    user_id: Optional[int] = None
    draft_token: Optional[str] = None
    role: str
    draft_data: Dict[str, Any]
    conversation: List[Dict[str, Any]]
    status: str
    updated_at: datetime

# ----------------- NOTIFICATIONS -----------------
class NotificationResponse(BaseModel):
    id: int
    user_id: int
    title: str
    message: str
    notification_type: str
    is_read: bool
    link: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True

# ----------------- ADMIN -----------------
class AdminStatsResponse(BaseModel):
    total_users: int
    total_farmers: int
    total_buyers: int
    active_listings: int
    total_bids: int
    total_transactions: int
    total_trade_volume: float
    market_records_count: int
    reward_points_issued: int

# ----------------- 38-PROBLEM EXTENSIONS -----------------

# Handover & No-Show Protection
class HandoverVerifyRequest(BaseModel):
    transaction_id: int
    otp_code: str

class NoShowReportRequest(BaseModel):
    transaction_id: int
    reason: str
    evidence_notes: Optional[str] = None

class HandoverProtectionResponse(BaseModel):
    id: int
    transaction_id: int
    pickup_time: str
    grace_period_hours: int
    deadline_time: str
    otp_code: str
    qr_token: str
    status: str
    no_show_reported_at: Optional[datetime] = None
    no_show_reason: Optional[str] = None
    penalty_deposit_amount: float
    backup_buyer_notified: bool
    notes: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True

# Crop Lot & Traceability
class TraceabilityEventCreate(BaseModel):
    event_stage: str
    description: str
    location: Optional[str] = "Farm Gate"
    recorded_by: Optional[str] = "Farmer"

class TraceabilityEventResponse(BaseModel):
    id: int
    lot_id: int
    event_stage: str
    description: str
    location: str
    recorded_by: str
    timestamp: datetime

    class Config:
        from_attributes = True

class CropLotCreate(BaseModel):
    crop_name: str
    variety: str
    listing_id: Optional[int] = None
    harvest_date: str
    farm_location: str
    farming_method: Optional[str] = "Natural Farming / ZBNF"
    soil_type: Optional[str] = "Red Loamy Soil"
    irrigation_source: Optional[str] = "Drip Irrigation"
    quality_score: Optional[float] = 95.0

class CropLotResponse(BaseModel):
    id: int
    lot_code: str
    listing_id: Optional[int] = None
    farmer_id: int
    crop_name: str
    variety: str
    harvest_date: str
    farm_location: str
    farming_method: str
    soil_type: str
    irrigation_source: str
    qr_code_token: str
    quality_score: float
    created_at: datetime
    events: List[TraceabilityEventResponse] = []

    class Config:
        from_attributes = True

# Farmer Groups & Collective Selling
class FarmerGroupCreate(BaseModel):
    name: str
    registration_number: Optional[str] = "FPO-KA-2026-01"
    district: str
    state: str
    bank_account_or_upi: str
    description: Optional[str] = None

class GroupContributionCreate(BaseModel):
    group_id: int
    crop_name: str
    quantity: float
    unit: Optional[str] = "quintal"
    agreed_base_price: float

class GroupContributionResponse(BaseModel):
    id: int
    group_id: int
    farmer_id: int
    crop_name: str
    quantity: float
    unit: str
    agreed_base_price: float
    payout_status: str
    settled_amount: float
    settlement_date: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True

class FarmerGroupResponse(BaseModel):
    id: int
    name: str
    leader_id: int
    registration_number: str
    district: str
    state: str
    bank_account_or_upi: str
    total_members: int
    description: Optional[str] = None
    created_at: datetime
    contributions: List[GroupContributionResponse] = []

    class Config:
        from_attributes = True

# Transport Module
class TransportRequestCreate(BaseModel):
    crop_name: str
    quantity: float
    unit: Optional[str] = "quintal"
    pickup_location: str
    delivery_location: str
    distance_km: Optional[float] = 60.0
    max_budget: Optional[float] = 3000.0
    transaction_id: Optional[int] = None

class TransportOfferCreate(BaseModel):
    request_id: int
    quote_amount: float
    vehicle_type: str
    driver_name: str
    driver_phone: str
    estimated_pickup_time: str
    estimated_delivery_time: str
    remarks: Optional[str] = None

class DeliveryStatusUpdateRequest(BaseModel):
    request_id: int
    current_stage: str
    current_location: str

class DamageReportRequest(BaseModel):
    request_id: int
    damage_description: str
    damage_photo_url: Optional[str] = None

class TransportOfferResponse(BaseModel):
    id: int
    request_id: int
    provider_id: int
    quote_amount: float
    vehicle_type: str
    driver_name: str
    driver_phone: str
    estimated_pickup_time: str
    estimated_delivery_time: str
    status: str
    remarks: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True

class DeliveryTrackingResponse(BaseModel):
    id: int
    request_id: int
    current_stage: str
    current_location: str
    driver_contact: str
    damage_reported: bool
    damage_description: Optional[str] = None
    damage_photo_url: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class TransportRequestResponse(BaseModel):
    id: int
    requester_id: int
    transaction_id: Optional[int] = None
    crop_name: str
    quantity: float
    unit: str
    pickup_location: str
    delivery_location: str
    distance_km: float
    max_budget: float
    status: str
    created_at: datetime
    offers: List[TransportOfferResponse] = []
    tracking: Optional[DeliveryTrackingResponse] = None

    class Config:
        from_attributes = True

# Storage Module
class StorageFacilityCreate(BaseModel):
    name: str
    facility_type: str
    location: str
    district: str
    state: str
    total_capacity_tonnes: float
    available_capacity_tonnes: float
    daily_rate_per_quintal: float
    cold_storage_temp_celsius: Optional[float] = 4.0
    contact_number: str

class StorageBookingCreate(BaseModel):
    facility_id: int
    crop_name: str
    quantity_quintals: float
    start_date: str
    duration_days: int

class StorageBookingResponse(BaseModel):
    id: int
    facility_id: int
    farmer_id: int
    crop_name: str
    quantity_quintals: float
    start_date: str
    duration_days: int
    total_estimated_cost: float
    status: str
    created_at: datetime

    class Config:
        from_attributes = True

class StorageFacilityResponse(BaseModel):
    id: int
    provider_id: int
    name: str
    facility_type: str
    location: str
    district: str
    state: str
    total_capacity_tonnes: float
    available_capacity_tonnes: float
    daily_rate_per_quintal: float
    cold_storage_temp_celsius: float
    contact_number: str
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True

# Certification & Organic Records
class CertificationCreate(BaseModel):
    cert_name: str
    cert_number: str
    issuing_agency: str
    issue_date: str
    valid_until: str
    document_url: Optional[str] = "/documents/cert_sample.pdf"

class CertificationResponse(BaseModel):
    id: int
    farmer_id: int
    cert_name: str
    cert_number: str
    issuing_agency: str
    issue_date: str
    valid_until: str
    document_url: str
    status: str
    admin_remarks: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True

# Support & Dispute Redressal
class SupportTicketCreate(BaseModel):
    category: str
    subject: str
    description: str
    transaction_id: Optional[int] = None
    evidence_photo_url: Optional[str] = None
    priority: Optional[str] = "HIGH"

class SupportTicketResolveRequest(BaseModel):
    status: str
    admin_resolution: str

class SupportTicketResponse(BaseModel):
    id: int
    user_id: int
    transaction_id: Optional[int] = None
    ticket_number: str
    category: str
    subject: str
    description: str
    evidence_photo_url: Optional[str] = None
    priority: str
    status: str
    admin_resolution: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ----------------- LIVE ONLINE CROP PRICES (ZERO DEMO DATA) -----------------
class LivePriceRecord(BaseModel):
    record_hash: str
    crop_name: str
    variety: Optional[str] = None
    grade: Optional[str] = None
    min_price: Optional[float] = None
    max_price: Optional[float] = None
    modal_price: float
    msp_price: Optional[float] = None
    arrival_tonnes: Optional[float] = None
    unit: str = "Quintal"
    currency: str = "INR"
    price_basis: str = "MANDI_RANGE"  # MANDI_RANGE | NATIONAL_WEIGHTED_AVG
    market_name: str
    district: str
    state: str
    reporting_date: str  # YYYY-MM-DD
    raw_reporting_date: Optional[str] = None
    age_days: int
    is_stale: bool
    stale_warning: Optional[str] = None
    missing_fields: List[str] = []
    source: str
    source_key: str
    source_url: str
    retrieved_at: Optional[datetime] = None


class LivePriceSourceInfo(BaseModel):
    source_key: str
    source_name: str
    source_url: str
    access_method: str
    requires_api_key: bool = False
    status: str  # CONNECTED | UNAVAILABLE
    connected: bool
    last_checked_at: Optional[datetime] = None
    last_success_at: Optional[datetime] = None
    latest_record_date: Optional[str] = None
    records_fetched: int = 0
    error_message: Optional[str] = None


class LivePriceSummary(BaseModel):
    crop_query: str
    total_records: int
    fresh_records_count: int
    stale_records_count: int
    min_price: Optional[float] = None
    max_price: Optional[float] = None
    modal_price_avg: Optional[float] = None
    national_weighted_avg: Optional[float] = None
    national_reporting_date: Optional[str] = None
    mandi_reporting_date: Optional[str] = None
    mandi_is_stale: bool = False
    msp_price: Optional[float] = None
    unit: str = "Quintal"
    currency: str = "INR"
    latest_reporting_date: Optional[str] = None
    oldest_reporting_date: Optional[str] = None
    is_stale: bool = False
    stale_warning: Optional[str] = None


class LivePriceHistoryPoint(BaseModel):
    reporting_date: str
    min_price: Optional[float] = None
    max_price: Optional[float] = None
    modal_price: float
    market_count: int = 1
    source: str
    is_stale: bool = False


class LivePriceFilterOptions(BaseModel):
    states: List[str] = []
    districts: List[str] = []
    markets: List[str] = []
    varieties: List[str] = []


class LiveCropPriceSearchResponse(BaseModel):
    status: str  # OK | STALE_ONLY | NO_DATA | UNAVAILABLE | INVALID_QUERY
    message: Optional[str] = None
    query: Dict[str, Optional[str]] = {}
    summary: Optional[LivePriceSummary] = None
    records: List[LivePriceRecord] = []
    market_comparison: List[LivePriceRecord] = []
    price_history: List[LivePriceHistoryPoint] = []
    has_price_history: bool = False
    retained_history_records: List[LivePriceRecord] = []
    filter_options: LivePriceFilterOptions = LivePriceFilterOptions()
    sources: List[LivePriceSourceInfo] = []
    last_retrieval_at: Optional[datetime] = None


class LivePriceAIExplainRequest(BaseModel):
    question: Optional[str] = None
    crop_name: Optional[str] = None
    state: Optional[str] = None
    district: Optional[str] = None
    market: Optional[str] = None
    language: str = "en"


class LivePriceAIExplainResponse(BaseModel):
    parsed_query: Dict[str, Optional[str]] = {}
    explanation: str
    ollama_available: bool = False
    model_used: Optional[str] = None
    ai_error: Optional[str] = None
    search_result: LiveCropPriceSearchResponse


# ----------------- CASHFREE PAYMENTS, EASY SPLIT & REFUNDS -----------------
class CashfreeGatewayStatusResponse(BaseModel):
    configured: bool
    environment: str
    api_version: str
    base_url: str
    easy_split_enabled: bool
    easy_split_status: str
    easy_split_message: str
    platform_commission_percent: float
    buyer_platform_fee_percent: float


class EquipmentBuyNowCreate(BaseModel):
    quantity: int = Field(default=1, ge=1, le=50)
    points_to_redeem: int = Field(default=0, ge=0)
    shipping_address: str = Field(..., min_length=5, max_length=255)
    notes: Optional[str] = None


class EquipmentBuyPreviewResponse(BaseModel):
    product_id: int
    product_name: str
    seller_id: Optional[int] = None
    seller_name: str
    stock_quantity: int
    availability_status: str
    quantity: int
    unit_price: float
    subtotal: float
    delivery_charge: float
    platform_charge: float
    reward_points_used: int
    payable_amount: float
    currency: str = "INR"
    platform_commission_percent: float
    estimated_seller_share: float
    estimated_platform_commission: float
    easy_split_enabled: bool
    seller_vendor_status: Optional[str] = None


class CropAuctionPayPreviewResponse(BaseModel):
    transaction_id: int
    order_number: Optional[str] = None
    accepted_bid_id: int
    bid_status: str
    crop_name: str
    variety: Optional[str] = None
    farmer_id: int
    farmer_name: str
    farmer_location: Optional[str] = None
    accepted_quantity: float
    unit: str
    accepted_bid_price: float
    crop_subtotal: float
    delivery_charge: float
    platform_charge: float
    payable_amount: float
    currency: str = "INR"
    payment_status: str
    platform_commission_percent: float
    estimated_seller_share: float
    estimated_platform_commission: float
    easy_split_enabled: bool
    seller_vendor_status: Optional[str] = None


class CashfreeCheckoutSessionResponse(BaseModel):
    payment_id: int
    internal_payment_ref: str
    payment_type: str  # EQUIPMENT_PURCHASE | CROP_AUCTION_PURCHASE
    equipment_order_id: Optional[int] = None
    crop_transaction_id: Optional[int] = None
    cashfree_order_id: str
    cf_order_id: Optional[str] = None
    payment_session_id: str
    checkout_mode: str  # sandbox | production
    return_url: str
    total_amount: float
    currency: str = "INR"
    payment_status: str
    easy_split_applied: bool = False
    settlement_status: str = "NOT_ENABLED"
    settlement_note: Optional[str] = None
    reused_existing_session: bool = False


class CashfreeVerifyRequest(BaseModel):
    cashfree_order_id: str = Field(..., min_length=4, max_length=120)


class PaymentRefundCreateRequest(BaseModel):
    refund_amount: Optional[float] = Field(default=None, gt=0)
    reason: str = Field(..., min_length=3, max_length=255)


class PaymentRefundResponse(BaseModel):
    id: int
    payment_id: int
    refund_id: str
    cf_refund_id: Optional[str] = None
    refund_amount: float
    currency: str = "INR"
    reason: str
    refund_status: str
    status_description: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class CashfreeVendorOnboardRequest(BaseModel):
    user_id: Optional[int] = None  # Admin can onboard for a specific user; seller uses own id
    name: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=5, max_length=150)
    phone: str = Field(..., min_length=10, max_length=15)
    account_holder_name: str = Field(..., min_length=2, max_length=120)
    account_number: str = Field(..., min_length=6, max_length=32)
    ifsc_code: str = Field(..., min_length=6, max_length=20)
    upi_vpa: Optional[str] = None
    business_type: str = Field(default="Individual")
    pan: Optional[str] = None
    gst_number: Optional[str] = None
    schedule_option: int = Field(default=1, ge=1, le=5)


class CashfreeVendorResponse(BaseModel):
    id: int
    user_id: int
    seller_role: str
    vendor_id: str
    name: str
    email: str
    phone: str
    account_holder_name: Optional[str] = None
    bank_account_last4: Optional[str] = None
    ifsc_code: Optional[str] = None
    upi_vpa: Optional[str] = None
    business_type: str
    pan_masked: Optional[str] = None
    gst_number: Optional[str] = None
    easy_split_status: str
    kyc_status: str
    error_detail: Optional[str] = None
    last_synced_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True


class PaymentRecordResponse(BaseModel):
    id: int
    internal_payment_ref: str
    payment_type: str
    equipment_order_id: Optional[int] = None
    crop_transaction_id: Optional[int] = None
    payer_user_id: int
    payer_name: Optional[str] = None
    seller_user_id: Optional[int] = None
    seller_name: Optional[str] = None
    item_summary: Optional[str] = None
    base_amount: float
    delivery_charge: float = 0.0
    platform_charge: float = 0.0
    discount_amount: float = 0.0
    total_amount: float
    currency: str = "INR"
    platform_commission_percent: float = 0.0
    platform_commission_amount: float = 0.0
    seller_share_amount: float = 0.0
    cashfree_order_id: str
    cf_order_id: Optional[str] = None
    cf_payment_id: Optional[str] = None
    payment_method: Optional[str] = None
    payment_group: Optional[str] = None
    cashfree_env: str = "SANDBOX"
    payment_status: str
    easy_split_applied: bool = False
    settlement_status: str
    settlement_utr: Optional[str] = None
    settlement_note: Optional[str] = None
    failure_reason: Optional[str] = None
    verified_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    invoice_id: Optional[int] = None
    invoice_number: Optional[str] = None
    invoice_status: Optional[str] = None
    invoice: Optional[Dict[str, Any]] = None
    refunds: List[PaymentRefundResponse] = []

    class Config:
        from_attributes = True


# -----------------------------------------------------------------------------
# DOCUMENT VERIFICATION & ADMIN APPROVAL SCHEMAS
# -----------------------------------------------------------------------------

class VerificationDocumentResponse(BaseModel):
    id: int
    verification_id: int
    document_type: str
    document_name: str
    file_name: str
    file_size: int
    mime_type: str
    expiry_date: Optional[str] = None
    is_expired: bool = False
    is_expiring_soon: bool = False
    status: str
    rejection_reason: Optional[str] = None
    uploaded_at: datetime
    preview_url: str

    class Config:
        from_attributes = True


class VerificationAuditLogResponse(BaseModel):
    id: int
    action: str
    previous_status: Optional[str] = None
    new_status: str
    reason: Optional[str] = None
    admin_id: Optional[int] = None
    admin_name: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class UserVerificationResponse(BaseModel):
    id: int
    user_id: int
    user: Optional[Dict[str, Any]] = None
    user_name: str
    user_email: Optional[str] = None
    user_mobile: str
    role: str
    location: Optional[str] = None
    registered_at: Optional[datetime] = None
    status: str
    verification_status: Optional[str] = None
    submitted_at: Optional[datetime] = None
    reviewed_at: Optional[datetime] = None
    reviewed_by_name: Optional[str] = None
    admin_notes: Optional[str] = None
    rejection_reason: Optional[str] = None
    documents: List[VerificationDocumentResponse] = []
    audit_logs: List[VerificationAuditLogResponse] = []
    required_document_types: List[Dict[str, Any]] = []
    required_documents: Optional[List[Dict[str, Any]]] = None

    class Config:
        from_attributes = True


class AdminVerificationActionRequest(BaseModel):
    action: str  # APPROVE, REJECT, REQUEST_RESUBMISSION, MARK_UNDER_REVIEW
    reason: Optional[str] = None
    notes: Optional[str] = None


class AdminVerificationListResponse(BaseModel):
    verifications: List[UserVerificationResponse]
    items: Optional[List[UserVerificationResponse]] = None
    pending_counts: Dict[str, int]
    pending_counts_by_role: Optional[Dict[str, int]] = None


# -----------------------------------------------------------------------------
# DIRECT CROP CASHFREE PURCHASE SCHEMAS
# -----------------------------------------------------------------------------

class CropBuyPreviewResponse(BaseModel):
    listing_id: int
    crop_name: str
    variety: Optional[str] = None
    farmer_id: int
    farmer_name: str
    farmer_location: Optional[str] = None
    farmer_verified: bool = False
    available_quantity: Optional[float] = None
    available_stock: Optional[float] = None
    unit: str
    requested_quantity: Optional[float] = None
    quantity: Optional[float] = None
    unit_price: Optional[float] = None
    price_per_unit: Optional[float] = None
    crop_subtotal: float
    delivery_charge: float = 0.0
    platform_charge: float = 0.0
    payable_amount: float
    currency: str = "INR"
    buyer_verified: bool = False
    easy_split_enabled: bool = False
    platform_commission_percent: Optional[float] = None
    estimated_seller_share: Optional[float] = None
    estimated_platform_commission: Optional[float] = None
    seller_vendor_status: Optional[str] = None


class CropBuyNowCreate(BaseModel):
    quantity: float
    shipping_address: str
    notes: Optional[str] = None


class FarmerIncomingOrderResponse(BaseModel):
    id: int
    order_number: str
    order_source: str  # DIRECT_PURCHASE, AUCTION
    crop_name: str
    variety: Optional[str] = None
    quantity: float
    unit: str
    unit_price: Optional[float] = None
    price_per_unit: Optional[float] = None
    total_amount: float
    delivery_charge: float = 0.0
    platform_charge: float = 0.0
    payable_amount: float
    payment_status: str
    payment_method: Optional[str] = None
    cashfree_order_id: Optional[str] = None
    cashfree_payment_id: Optional[str] = None
    order_status: Optional[str] = None
    order_confirmation_status: Optional[str] = None
    delivery_status: str
    purchase_date: Optional[datetime] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    buyer_id: int
    buyer_name: str
    buyer_mobile: Optional[str] = None
    buyer_location: Optional[str] = None
    shipping_address: Optional[str] = None
    pickup_scheduled_at: Optional[str] = None
    notes: Optional[str] = None

    class Config:
        from_attributes = True


class FarmerOrderUpdateStatusRequest(BaseModel):
    delivery_status: Optional[str] = None
    status: Optional[str] = None  # PREPARING, READY_FOR_PICKUP, IN_TRANSIT, DELIVERED, COMPLETED, DISPUTED
    notes: Optional[str] = None


# -----------------------------------------------------------------------------
# TRANSACTION INVOICES / RECEIPTS & ADMIN ACCOUNT REQUEST SCHEMAS
# -----------------------------------------------------------------------------

class InvoiceItemResponse(BaseModel):
    id: int
    item_name: str
    variety: Optional[str] = None
    quantity: float
    unit: str
    unit_price: float
    line_total: float

    class Config:
        from_attributes = True


class InvoiceAuditLogResponse(BaseModel):
    id: int
    action: str
    details: Optional[str] = None
    actor_user_id: Optional[int] = None
    created_at: datetime

    class Config:
        from_attributes = True


class InvoiceResponse(BaseModel):
    id: int
    invoice_number: str
    version: int = 1
    document_title: str = "Transaction Receipt"
    invoice_status: str
    payment_id: int
    payment_type: str
    order_number: str
    cashfree_order_id: str
    cashfree_payment_id: Optional[str] = None
    crop_transaction_id: Optional[int] = None
    equipment_order_id: Optional[int] = None
    buyer_user_id: int
    seller_user_id: Optional[int] = None

    buyer_name: str
    buyer_business_name: Optional[str] = None
    buyer_address: Optional[str] = None
    buyer_mobile: Optional[str] = None
    buyer_email: Optional[str] = None
    buyer_gstin: Optional[str] = None

    seller_name: str
    seller_business_name: Optional[str] = None
    seller_address: Optional[str] = None
    seller_mobile: Optional[str] = None
    seller_email: Optional[str] = None
    seller_gstin: Optional[str] = None

    subtotal: float
    delivery_charge: float = 0.0
    platform_charge: float = 0.0
    discount_amount: float = 0.0
    tax_amount: float = 0.0
    tax_label: Optional[str] = None
    total_paid_amount: float
    currency: str = "INR"

    payment_method: Optional[str] = None
    payment_status: str
    order_status: str
    settlement_status: str

    transaction_at: Optional[datetime] = None
    issued_at: datetime
    pdf_sha256: Optional[str] = None
    items: List[InvoiceItemResponse] = []
    refunds: List[Dict[str, Any]] = []
    audit_logs: List[InvoiceAuditLogResponse] = []
    download_url: str

    class Config:
        from_attributes = True


class AdministratorRequestResponse(BaseModel):
    id: int
    request_code: str
    name: str
    email: str
    mobile: str
    organization: str
    designation: str
    department: str
    contact_info: Optional[str] = None
    location: str
    document_type: Optional[str] = None
    document_name: Optional[str] = None
    document_file_size: Optional[int] = None
    document_preview_url: Optional[str] = None
    status: str
    admin_notes: Optional[str] = None
    rejection_reason: Optional[str] = None
    reviewed_by_name: Optional[str] = None
    approved_user_id: Optional[int] = None
    reviewed_at: Optional[datetime] = None
    submitted_at: datetime
    created_at: datetime

    class Config:
        from_attributes = True


class AdministratorRequestActionPayload(BaseModel):
    action: str  # APPROVE, REJECT, REQUEST_RESUBMISSION, MARK_UNDER_REVIEW
    reason: Optional[str] = None
    notes: Optional[str] = None
    grant_super_admin: bool = False
