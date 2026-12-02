from datetime import datetime, timezone
from sqlalchemy import (
    Column, Integer, String, Float, Boolean, DateTime,
    ForeignKey, Text, Enum, UniqueConstraint, Index
)
from sqlalchemy.orm import relationship
from app.db.database import Base

def utc_now():
    return datetime.now(timezone.utc)

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(120), unique=True, index=True, nullable=True)
    mobile = Column(String(20), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, default="FARMER")  # FARMER, BUYER, ADMIN
    preferred_language = Column(String(10), default="en")  # en, kn, hi, etc.
    location = Column(String(150), default="Karnataka, India")
    is_verified = Column(Boolean, default=False)
    verification_status = Column(String(30), default="NOT_SUBMITTED", index=True)
    is_active = Column(Boolean, default=True)
    is_super_admin = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    # Relationships
    farmer_profile = relationship("FarmerProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    buyer_profile = relationship("BuyerProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    listings = relationship("CropListing", back_populates="farmer", foreign_keys="CropListing.farmer_id")
    bids = relationship("Bid", back_populates="buyer", foreign_keys="Bid.buyer_id")
    wallet = relationship("WalletAccount", back_populates="buyer", uselist=False, cascade="all, delete-orphan")
    rewards = relationship("RewardsLedger", back_populates="farmer")
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan")
    equipment_orders = relationship("EquipmentOrder", back_populates="user", foreign_keys="EquipmentOrder.user_id")
    owned_equipment = relationship("EquipmentProduct", back_populates="owner", foreign_keys="EquipmentProduct.owner_id")
    equipment_owner_profile = relationship("EquipmentOwnerProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    transport_profile = relationship("TransportProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    storage_profile = relationship("StorageProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    admin_profile = relationship("AdminProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    support_tickets = relationship("SupportTicket", back_populates="user", cascade="all, delete-orphan")
    certifications = relationship("CertificationRecord", back_populates="farmer", cascade="all, delete-orphan")
    user_verification = relationship("UserVerification", back_populates="user", uselist=False, cascade="all, delete-orphan", foreign_keys="UserVerification.user_id")
    verification_documents = relationship("VerificationDocument", back_populates="user", cascade="all, delete-orphan", foreign_keys="VerificationDocument.user_id")


class FarmerProfile(Base):
    __tablename__ = "farmer_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    farm_size_acres = Column(Float, default=2.5)
    land_unit = Column(String(50), default="acres")  # acres, guntas, hectares, bigha
    primary_crops = Column(String(255), default="Tomato, Rice, Wheat")
    crop_varieties = Column(String(255), nullable=True)
    farm_name = Column(String(150), nullable=True)
    village = Column(String(100), nullable=True)
    taluk = Column(String(100), nullable=True)
    district = Column(String(100), nullable=True)
    state = Column(String(100), nullable=True)
    irrigation_type = Column(String(100), nullable=True)  # Drip, Sprinkler, Borewell, Rainfed, Canal
    farming_method = Column(String(100), nullable=True)  # Organic, Natural/ZBNF, Conventional, Integrated
    farming_experience_years = Column(Integer, nullable=True)
    soil_type = Column(String(100), nullable=True)
    farming_season = Column(String(100), nullable=True)
    harvest_availability = Column(String(150), nullable=True)
    cultivation_notes = Column(Text, nullable=True)
    upi_id = Column(String(100), default="farmer@upi")
    verification_status = Column(String(30), default="NOT_SUBMITTED", index=True)
    aadhaar_mock_verified = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    user = relationship("User", back_populates="farmer_profile")


class BuyerProfile(Base):
    __tablename__ = "buyer_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    business_name = Column(String(150), nullable=False)
    representative_name = Column(String(100), nullable=True)
    gst_number = Column(String(50), nullable=True)
    pan_number = Column(String(50), nullable=True)
    business_type = Column(String(50), default="Wholesaler")  # Wholesaler, Retailer, Exporter, Processor
    business_location = Column(String(150), nullable=True)
    business_address = Column(String(255), nullable=True)
    district = Column(String(100), nullable=True)
    state = Column(String(100), nullable=True)
    preferred_crops = Column(String(255), nullable=True)
    crop_varieties = Column(String(255), nullable=True)
    required_quantities = Column(String(150), nullable=True)
    measurement_unit = Column(String(50), default="quintal")
    purchasing_capacity = Column(String(150), nullable=True)
    buying_frequency = Column(String(100), nullable=True)
    transport_preferences = Column(String(150), nullable=True)
    payment_preferences = Column(String(150), nullable=True)
    delivery_locations = Column(String(255), nullable=True)
    verification_status = Column(String(20), default="PENDING")  # PENDING, VERIFIED, REJECTED
    created_at = Column(DateTime(timezone=True), default=utc_now)

    user = relationship("User", back_populates="buyer_profile")


class CropListing(Base):
    __tablename__ = "crop_listings"

    id = Column(Integer, primary_key=True, index=True)
    farmer_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    crop_name = Column(String(100), nullable=False, index=True)
    category = Column(String(50), default="Vegetables")  # Cereals, Pulses, Vegetables, Fruits, Cash Crops, Oilseeds
    quantity = Column(Float, nullable=False)
    remaining_quantity = Column(Float, nullable=True)
    allow_partial_sales = Column(Boolean, default=False)
    unit = Column(String(20), default="quintal")  # kg, quintal, tonne
    quality = Column(String(50), default="Grade A")  # Grade A, Grade B, Grade C, Organic
    expected_price = Column(Float, nullable=False)  # price per unit
    minimum_price = Column(Float, nullable=False)  # floor price per unit
    harvest_date = Column(String(50), default="2026-11-25")
    bidding_end_at = Column(DateTime(timezone=True), nullable=True)
    auto_close_at = Column(DateTime(timezone=True), nullable=True)
    description = Column(Text, nullable=True)
    location = Column(String(150), default="Kolar APMC Yard, Karnataka")
    status = Column(String(20), default="OPEN", index=True)  # OPEN, CLOSED, PARTIALLY_SOLD, EXPIRED, CANCELLED
    image_url = Column(String(255), default="/images/tomato.jpg")
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    farmer = relationship("User", back_populates="listings", foreign_keys=[farmer_id])
    bids = relationship("Bid", back_populates="listing", cascade="all, delete-orphan", order_by="desc(Bid.bid_amount)")
    images = relationship("CropImage", back_populates="listing", cascade="all, delete-orphan")
    transactions = relationship("Transaction", back_populates="listing")
    crop_lot = relationship("CropLot", back_populates="listing", uselist=False, cascade="all, delete-orphan")


class CropImage(Base):
    __tablename__ = "crop_images"

    id = Column(Integer, primary_key=True, index=True)
    listing_id = Column(Integer, ForeignKey("crop_listings.id", ondelete="CASCADE"), nullable=False)
    image_url = Column(String(255), nullable=False)
    is_primary = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    listing = relationship("CropListing", back_populates="images")


class Bid(Base):
    __tablename__ = "bids"

    id = Column(Integer, primary_key=True, index=True)
    listing_id = Column(Integer, ForeignKey("crop_listings.id", ondelete="CASCADE"), nullable=False, index=True)
    buyer_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    bid_amount = Column(Float, nullable=False)  # price per unit in INR
    requested_quantity = Column(Float, nullable=False)
    total_bid_amount = Column(Float, nullable=False)
    pickup_date = Column(String(50), nullable=True)
    transport_arrangement = Column(String(100), default="Buyer Arranged")
    delivery_requirements = Column(String(255), nullable=True)
    valid_until = Column(DateTime(timezone=True), nullable=True)
    rejection_reason = Column(String(255), nullable=True)
    status = Column(String(20), default="ACTIVE", index=True)  # ACTIVE, ACCEPTED, REJECTED, WITHDRAWN, EXPIRED
    created_at = Column(DateTime(timezone=True), default=utc_now, index=True)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    listing = relationship("CropListing", back_populates="bids")
    buyer = relationship("User", back_populates="bids", foreign_keys=[buyer_id])
    transaction = relationship("Transaction", back_populates="accepted_bid", uselist=False)


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    order_number = Column(String(50), unique=True, index=True, nullable=True)
    listing_id = Column(Integer, ForeignKey("crop_listings.id"), nullable=False)
    accepted_bid_id = Column(Integer, ForeignKey("bids.id"), nullable=True, unique=True)
    farmer_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    buyer_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    quantity = Column(Float, nullable=False)
    unit = Column(String(20), default="quintal")
    agreed_price = Column(Float, nullable=False)  # per unit
    total_amount = Column(Float, nullable=False)
    is_partial_sale = Column(Boolean, default=False)
    payment_status = Column(String(30), default="Pending Payment")  # Pending Payment, Paid (Demo), Paid, Failed, Refunded
    payment_method = Column(String(80), default="Wallet Sandbox (DEMO)")
    is_demo_payment = Column(Boolean, default=True)
    order_source = Column(String(30), default="AUCTION")  # AUCTION, DIRECT_PURCHASE
    payment_type = Column(String(40), default="CROP_AUCTION_PURCHASE")
    shipping_address = Column(String(255), nullable=True)
    delivery_charge = Column(Float, default=0.0)
    platform_charge = Column(Float, default=0.0)
    payable_amount = Column(Float, nullable=True)
    cashfree_order_id = Column(String(120), nullable=True, index=True)
    cashfree_payment_id = Column(String(120), nullable=True, index=True)
    settlement_status = Column(String(40), default="NOT_APPLICABLE")
    seller_share_amount = Column(Float, nullable=True)
    platform_commission_amount = Column(Float, nullable=True)
    order_confirmation_status = Column(String(40), default="PENDING_BUYER_CONFIRMATION")  # PENDING_BUYER_CONFIRMATION, CONFIRMED, RESCHEDULE_REQUESTED, CANCELLED, EXPIRED
    confirmation_deadline = Column(DateTime(timezone=True), nullable=True)
    buyer_confirmed_at = Column(DateTime(timezone=True), nullable=True)
    pickup_scheduled_at = Column(String(100), nullable=True)
    pickup_location = Column(String(255), nullable=True)
    transport_arrangement = Column(String(100), nullable=True)
    pickup_change_request = Column(Text, nullable=True)
    delivery_status = Column(String(40), default="PENDING_PICKUP")  # PENDING_PICKUP, SCHEDULED, HANDOVER_VERIFIED, IN_TRANSIT, DELIVERED, CANCELLED, NO_SHOW_REPORTED
    delivery_confirmed_at = Column(DateTime(timezone=True), nullable=True)
    transaction_status = Column(String(30), default="Pending Buyer Confirmation")  # Pending Buyer Confirmation, Confirmed, Completed, Cancelled, Refund Pending, Refunded
    receipt_number = Column(String(50), unique=True, index=True, nullable=False)
    notes = Column(Text, nullable=True)
    cancelled_at = Column(DateTime(timezone=True), nullable=True)
    cancellation_reason = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    listing = relationship("CropListing", back_populates="transactions")
    accepted_bid = relationship("Bid", back_populates="transaction")
    farmer = relationship("User", foreign_keys=[farmer_id])
    buyer = relationship("User", foreign_keys=[buyer_id])
    handover = relationship("HandoverProtection", back_populates="transaction", uselist=False, cascade="all, delete-orphan")


class WalletAccount(Base):
    __tablename__ = "wallet_accounts"

    id = Column(Integer, primary_key=True, index=True)
    buyer_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    balance = Column(Float, default=0.0, nullable=False)
    currency = Column(String(10), default="INR")
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    buyer = relationship("User", back_populates="wallet")
    transactions = relationship("WalletTransaction", back_populates="wallet", cascade="all, delete-orphan", order_by="desc(WalletTransaction.created_at)")


class WalletTransaction(Base):
    __tablename__ = "wallet_transactions"

    id = Column(Integer, primary_key=True, index=True)
    wallet_id = Column(Integer, ForeignKey("wallet_accounts.id", ondelete="CASCADE"), nullable=False)
    amount = Column(Float, nullable=False)
    transaction_type = Column(String(20), nullable=False)  # CREDIT, DEBIT, REFUND
    reference_id = Column(String(100), nullable=False)  # payment ID, order ID, or transaction receipt
    description = Column(String(255), nullable=False)
    status = Column(String(20), default="SUCCESS")  # SUCCESS, PENDING, FAILED
    is_demo_payment = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    wallet = relationship("WalletAccount", back_populates="transactions")


class RewardsLedger(Base):
    __tablename__ = "rewards_ledger"

    id = Column(Integer, primary_key=True, index=True)
    farmer_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    points = Column(Integer, nullable=False)
    activity_type = Column(String(50), nullable=False)  # PROFILE_COMPLETION, LISTING_PUBLISHED, TRANSACTION_COMPLETED, REDEEMED
    reference_id = Column(String(100), nullable=True)  # listing_id or transaction_id
    description = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    farmer = relationship("User", back_populates="rewards")


class EquipmentOwnerProfile(Base):
    __tablename__ = "equipment_owner_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    business_name = Column(String(150), nullable=True)
    owner_name = Column(String(100), nullable=True)
    owner_type = Column(String(80), default="Individual Owner")  # Individual Owner, Custom Hiring Center, Cooperative, Equipment Dealer
    gst_or_reg_number = Column(String(60), nullable=True)
    address = Column(String(255), nullable=True)
    district = Column(String(100), nullable=True)
    state = Column(String(100), nullable=True)
    service_areas = Column(String(255), nullable=True)
    working_hours = Column(String(100), nullable=True)
    contact_notes = Column(Text, nullable=True)
    verification_status = Column(String(20), default="PENDING")  # PENDING, VERIFIED, REJECTED
    is_verified = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    user = relationship("User", back_populates="equipment_owner_profile")


class EquipmentProduct(Base):
    __tablename__ = "equipment_products"

    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    name = Column(String(150), nullable=False)
    category = Column(String(100), nullable=False)  # Tractors & Machinery, Harvesting Equipment, Irrigation Equipment, Crop Protection Sprayers, Seed Drills & Planters, Farming Tools, Solar & Power Equipment, Other
    brand = Column(String(100), nullable=True)
    model_name = Column(String(100), nullable=True)
    manufacturing_year = Column(Integer, nullable=True)
    condition = Column(String(50), default="Good")  # New, Like New, Good, Fair, Refurbished
    specifications_json = Column(Text, nullable=True)
    photos_json = Column(Text, nullable=True)
    listing_mode = Column(String(20), default="BOTH", index=True)  # RENT, SALE, BOTH
    price = Column(Float, nullable=False)  # primary display price (selling_price or base rental rate for legacy compat)
    hourly_rate = Column(Float, nullable=True)
    daily_rate = Column(Float, nullable=True)
    weekly_rate = Column(Float, nullable=True)
    selling_price = Column(Float, nullable=True)
    delivery_charge = Column(Float, default=0.0)
    discount_percentage = Column(Float, default=0.0)
    sponsored_label = Column(String(100), nullable=True, default=None)
    reward_points_accepted = Column(Integer, default=500)  # max points redeemable on purchase
    description = Column(Text, nullable=True)
    image_url = Column(String(255), default="/images/equipment.jpg")
    stock_quantity = Column(Integer, default=1)
    rating = Column(Float, default=5.0)
    available_from = Column(String(30), nullable=True)
    available_to = Column(String(30), nullable=True)
    availability_status = Column(String(30), default="AVAILABLE")  # AVAILABLE, MAINTENANCE, UNAVAILABLE, BOOKED
    blocked_dates_json = Column(Text, nullable=True)
    location = Column(String(150), nullable=True)
    service_areas = Column(String(255), nullable=True)
    is_demo_data = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    owner = relationship("User", back_populates="owned_equipment", foreign_keys=[owner_id])
    orders = relationship("EquipmentOrder", back_populates="product")
    maintenance_logs = relationship("EquipmentMaintenanceLog", back_populates="equipment", cascade="all, delete-orphan")


class EquipmentOrder(Base):
    __tablename__ = "equipment_orders"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    owner_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    product_id = Column(Integer, ForeignKey("equipment_products.id"), nullable=False, index=True)
    order_type = Column(String(20), default="PURCHASE", index=True)  # RENTAL | PURCHASE
    quantity = Column(Integer, default=1)
    start_date = Column(String(30), nullable=True)
    end_date = Column(String(30), nullable=True)
    duration_unit = Column(String(20), nullable=True)  # HOUR | DAY | WEEK
    duration_count = Column(Integer, default=1)
    delivery_charge = Column(Float, default=0.0)
    total_price = Column(Float, nullable=False)
    reward_points_used = Column(Integer, default=0)
    cash_amount = Column(Float, nullable=False)
    order_status = Column(String(30), default="Requested")  # legacy compatible string
    booking_status = Column(String(30), default="REQUESTED", index=True)  # REQUESTED, APPROVED, CONFIRMED, HANDOVER_COMPLETE, RETURNED, COMPLETED, REJECTED, CANCELLED
    payment_status = Column(String(60), default="UNPAID (Payment on Handover)")
    is_demo_payment = Column(Boolean, default=False)
    payment_type = Column(String(40), default="EQUIPMENT_PURCHASE")
    platform_charge = Column(Float, default=0.0)
    payable_amount = Column(Float, nullable=True)
    cashfree_order_id = Column(String(120), nullable=True, index=True)
    cashfree_payment_id = Column(String(120), nullable=True, index=True)
    settlement_status = Column(String(40), default="NOT_APPLICABLE")
    seller_share_amount = Column(Float, nullable=True)
    platform_commission_amount = Column(Float, nullable=True)
    shipping_address = Column(String(255), nullable=False)
    buyer_notes = Column(Text, nullable=True)
    owner_notes = Column(Text, nullable=True)
    rejection_reason = Column(String(255), nullable=True)
    handover_notes = Column(Text, nullable=True)
    return_condition = Column(String(100), nullable=True)
    return_notes = Column(Text, nullable=True)
    approved_at = Column(DateTime(timezone=True), nullable=True)
    confirmed_at = Column(DateTime(timezone=True), nullable=True)
    handover_at = Column(DateTime(timezone=True), nullable=True)
    returned_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    user = relationship("User", back_populates="equipment_orders", foreign_keys=[user_id])
    owner = relationship("User", foreign_keys=[owner_id])
    product = relationship("EquipmentProduct", back_populates="orders")


class EquipmentMaintenanceLog(Base):
    __tablename__ = "equipment_maintenance_logs"

    id = Column(Integer, primary_key=True, index=True)
    equipment_id = Column(Integer, ForeignKey("equipment_products.id", ondelete="CASCADE"), nullable=False, index=True)
    owner_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    maintenance_date = Column(String(30), nullable=False)
    title = Column(String(150), nullable=False)
    description = Column(Text, nullable=True)
    cost = Column(Float, default=0.0)
    status = Column(String(30), default="COMPLETED")  # SCHEDULED, IN_PROGRESS, COMPLETED
    created_at = Column(DateTime(timezone=True), default=utc_now)

    equipment = relationship("EquipmentProduct", back_populates="maintenance_logs")
    owner = relationship("User", foreign_keys=[owner_id])


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(150), nullable=False)
    message = Column(Text, nullable=False)
    notification_type = Column(String(50), default="SYSTEM")
    is_read = Column(Boolean, default=False)
    link = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    user = relationship("User", back_populates="notifications")


class MarketPrice(Base):
    __tablename__ = "market_prices"

    id = Column(Integer, primary_key=True, index=True)
    crop_name = Column(String(100), nullable=False, index=True)
    variety = Column(String(100), nullable=True)
    grade = Column(String(50), nullable=True)
    state = Column(String(100), nullable=False, index=True)
    district = Column(String(100), nullable=False)
    market_name = Column(String(150), nullable=False, index=True)
    min_price = Column(Float, nullable=False)
    max_price = Column(Float, nullable=False)
    modal_price = Column(Float, nullable=False)
    unit = Column(String(20), default="Quintal")
    currency = Column(String(10), default="INR")
    reporting_date = Column(String(50), nullable=False)
    source = Column(String(100), default="Agmarknet / data.gov.in")
    source_url = Column(String(500), nullable=True)
    source_type = Column(String(50), default="legacy_db", index=True)
    is_demo_data = Column(Boolean, default=False)
    retrieved_at = Column(DateTime(timezone=True), nullable=True)
    record_hash = Column(String(64), nullable=True, index=True)
    imported_at = Column(DateTime(timezone=True), default=utc_now)


class LiveMarketObservation(Base):
    """Stores strictly validated, genuine online agricultural price observations (zero demo data)."""
    __tablename__ = "live_market_observations"

    id = Column(Integer, primary_key=True, index=True)
    record_hash = Column(String(64), unique=True, nullable=False, index=True)
    source_key = Column(String(60), nullable=False, index=True)  # ogd_agmarknet_xml, agmarknet_dashboard
    source_name = Column(String(150), nullable=False)
    source_url = Column(String(500), nullable=False)
    price_basis = Column(String(40), nullable=False, default="MANDI_RANGE")  # MANDI_RANGE | NATIONAL_WEIGHTED_AVG
    crop_name = Column(String(120), nullable=False, index=True)
    variety = Column(String(120), nullable=True)
    grade = Column(String(60), nullable=True)
    state = Column(String(100), nullable=False, index=True)
    district = Column(String(100), nullable=False)
    market_name = Column(String(160), nullable=False, index=True)
    min_price = Column(Float, nullable=True)
    max_price = Column(Float, nullable=True)
    modal_price = Column(Float, nullable=False)
    msp_price = Column(Float, nullable=True)
    arrival_tonnes = Column(Float, nullable=True)
    unit = Column(String(30), nullable=False, default="Quintal")
    currency = Column(String(10), nullable=False, default="INR")
    reporting_date = Column(String(20), nullable=False, index=True)  # ISO YYYY-MM-DD
    raw_reporting_date = Column(String(50), nullable=True)
    retrieved_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)


class MarketPriceSourceStatus(Base):
    """Tracks live online source connection health and last verified retrieval timestamp."""
    __tablename__ = "market_price_source_statuses"

    id = Column(Integer, primary_key=True, index=True)
    source_key = Column(String(60), unique=True, nullable=False, index=True)
    source_name = Column(String(150), nullable=False)
    source_url = Column(String(500), nullable=False)
    access_method = Column(String(120), nullable=False)
    requires_api_key = Column(Boolean, default=False)
    status = Column(String(30), nullable=False, default="UNAVAILABLE")  # CONNECTED, UNAVAILABLE
    last_checked_at = Column(DateTime(timezone=True), nullable=True)
    last_success_at = Column(DateTime(timezone=True), nullable=True)
    last_record_date = Column(String(30), nullable=True)
    last_error = Column(Text, nullable=True)
    records_fetched = Column(Integer, default=0)


class AIChatSession(Base):
    __tablename__ = "ai_chat_sessions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(150), default="Market Inquiry")
    role_context = Column(String(30), default="FARMER")
    language = Column(String(10), default="en")
    model_name = Column(String(100), default="qwen2.5:3b")
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    messages = relationship("AIChatMessage", back_populates="session", cascade="all, delete-orphan", order_by="AIChatMessage.created_at")


class AIChatMessage(Base):
    __tablename__ = "ai_chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("ai_chat_sessions.id", ondelete="CASCADE"), nullable=False)
    sender = Column(String(20), nullable=False)  # user, assistant
    message = Column(Text, nullable=False)
    language = Column(String(10), default="en")
    audio_url = Column(String(255), nullable=True)
    is_demo_fallback = Column(Boolean, default=False)
    model_name = Column(String(100), nullable=True)
    provider = Column(String(30), default="ollama")
    status = Column(String(30), default="COMPLETED")  # COMPLETED, ERROR, STOPPED
    error_message = Column(Text, nullable=True)
    tool_calls_json = Column(Text, nullable=True)
    prompt_tokens = Column(Integer, default=0)
    output_tokens = Column(Integer, default=0)
    total_tokens = Column(Integer, default=0)
    sources_json = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    session = relationship("AIChatSession", back_populates="messages")


class AIUsageRecord(Base):
    __tablename__ = "ai_usage_records"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    session_id = Column(Integer, ForeignKey("ai_chat_sessions.id", ondelete="SET NULL"), nullable=True)
    endpoint = Column(String(100), nullable=False)
    provider = Column(String(30), nullable=False, default="ollama")
    model_name = Column(String(100), nullable=False)
    prompt_tokens = Column(Integer, default=0)
    output_tokens = Column(Integer, default=0)
    total_tokens = Column(Integer, default=0)
    latency_ms = Column(Integer, default=0)
    status = Column(String(30), default="SUCCESS")  # SUCCESS, FALLBACK, ERROR, RATE_LIMITED
    error_code = Column(String(100), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)


class AdminAuditLog(Base):
    __tablename__ = "admin_audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    admin_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    action = Column(String(100), nullable=False)
    resource_type = Column(String(50), nullable=False)
    resource_id = Column(String(50), nullable=True)
    details = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)


class TransportProfile(Base):
    __tablename__ = "transport_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    company_name = Column(String(150), nullable=False)
    contact_person = Column(String(100), nullable=True)
    vehicle_type = Column(String(100), default="Mini Truck (2 Ton)")  # Mini Truck, Heavy Truck, Refrigerated Van, Tractor
    transport_types = Column(String(255), nullable=True)
    vehicle_number = Column(String(50), nullable=False)
    driving_license = Column(String(50), nullable=True)
    max_capacity_tonnes = Column(Float, default=2.5)
    capacity_unit = Column(String(30), default="tonnes")
    base_rate_per_km = Column(Float, default=35.0)
    pricing_model = Column(String(100), nullable=True)
    service_areas = Column(String(255), default="Kolar, Bangalore Rural, Chikkaballapur")
    operating_routes = Column(String(255), nullable=True)
    crop_categories_handled = Column(String(255), nullable=True)
    working_hours = Column(String(100), nullable=True)
    availability_schedule = Column(String(150), nullable=True)
    district = Column(String(100), nullable=True)
    state = Column(String(100), nullable=True)
    verification_status = Column(String(20), default="PENDING")  # PENDING, VERIFIED, REJECTED
    is_verified = Column(Boolean, default=False)
    rating = Column(Float, default=4.9)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    user = relationship("User", back_populates="transport_profile")


class StorageProfile(Base):
    __tablename__ = "storage_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    company_name = Column(String(150), nullable=False)
    contact_person = Column(String(100), nullable=True)
    facility_name = Column(String(150), nullable=False)
    warehouse_type = Column(String(100), default="Cold Storage")  # Cold Storage, Dry Grain Warehouse, Ventilated Shed
    address = Column(String(255), nullable=False)
    district = Column(String(100), default="Kolar")
    state = Column(String(100), default="Karnataka")
    total_capacity_tonnes = Column(Float, default=500.0)
    available_capacity_tonnes = Column(Float, default=320.0)
    capacity_unit = Column(String(30), default="tonnes")
    monthly_rate_per_quintal = Column(Float, default=45.0)
    pricing_model = Column(String(100), nullable=True)
    crop_categories_supported = Column(String(255), nullable=True)
    storage_conditions = Column(String(255), nullable=True)
    temperature_management = Column(String(150), nullable=True)
    cold_storage_capable = Column(Boolean, default=False)
    working_hours = Column(String(100), nullable=True)
    booking_availability = Column(String(150), nullable=True)
    loading_unloading_facilities = Column(Boolean, default=True)
    transport_accessibility = Column(String(150), nullable=True)
    inspection_status = Column(String(30), default="PENDING")
    verification_status = Column(String(20), default="PENDING")  # PENDING, VERIFIED, REJECTED
    has_cctv = Column(Boolean, default=True)
    is_fssai_certified = Column(Boolean, default=False)
    is_verified = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    user = relationship("User", back_populates="storage_profile")


class AdminProfile(Base):
    __tablename__ = "admin_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    organization = Column(String(150), nullable=True)
    department = Column(String(120), nullable=True)
    designation = Column(String(120), nullable=True)
    responsibilities = Column(Text, nullable=True)
    managed_region = Column(String(150), nullable=True)
    contact_notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    user = relationship("User", back_populates="admin_profile")


class AdminInvite(Base):
    __tablename__ = "admin_invites"

    id = Column(Integer, primary_key=True, index=True)
    invite_token = Column(String(120), unique=True, index=True, nullable=False)
    email = Column(String(120), nullable=False)
    name = Column(String(100), nullable=True)
    department = Column(String(120), nullable=True)
    designation = Column(String(120), nullable=True)
    managed_region = Column(String(150), nullable=True)
    invited_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    is_used = Column(Boolean, default=False)
    used_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    expires_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)


class CropLot(Base):
    __tablename__ = "crop_lots"

    id = Column(Integer, primary_key=True, index=True)
    lot_code = Column(String(50), unique=True, index=True, nullable=False)
    listing_id = Column(Integer, ForeignKey("crop_listings.id", ondelete="SET NULL"), nullable=True)
    farmer_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    crop_name = Column(String(100), nullable=False)
    variety = Column(String(100), default="Desi Hybrid F1")
    harvest_date = Column(String(50), default="2026-11-25")
    farm_location = Column(String(200), default="Survey No 42, Kolar Taluk, Karnataka")
    farming_method = Column(String(100), default="Natural Farming / ZBNF")
    soil_type = Column(String(100), default="Red Loamy Soil")
    irrigation_source = Column(String(100), default="Drip Irrigation (Borewell)")
    qr_code_token = Column(String(100), unique=True, index=True, nullable=False)
    quality_score = Column(Float, default=94.5)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    listing = relationship("CropListing", back_populates="crop_lot")
    events = relationship("TraceabilityEvent", back_populates="crop_lot", cascade="all, delete-orphan", order_by="TraceabilityEvent.timestamp")


class TraceabilityEvent(Base):
    __tablename__ = "traceability_events"

    id = Column(Integer, primary_key=True, index=True)
    lot_id = Column(Integer, ForeignKey("crop_lots.id", ondelete="CASCADE"), nullable=False)
    event_stage = Column(String(100), nullable=False)  # Sowing, Crop Care, Harvesting, Quality Inspection, Warehouse Stored, Transport Dispatch, Buyer Handover
    description = Column(Text, nullable=False)
    location = Column(String(150), default="Kolar, Karnataka")
    recorded_by = Column(String(100), default="Farmer Ravi Kumar")
    timestamp = Column(DateTime(timezone=True), default=utc_now)

    crop_lot = relationship("CropLot", back_populates="events")


class HandoverProtection(Base):
    __tablename__ = "handover_protections"

    id = Column(Integer, primary_key=True, index=True)
    transaction_id = Column(Integer, ForeignKey("transactions.id", ondelete="CASCADE"), unique=True, nullable=False)
    pickup_time = Column(String(50), default="2026-11-30 14:00")
    grace_period_hours = Column(Integer, default=24)
    deadline_time = Column(String(50), default="2026-12-01 14:00")
    otp_code = Column(String(10), nullable=False)  # 6-digit OTP for physical handover verification
    qr_token = Column(String(100), nullable=False)
    status = Column(String(30), default="PENDING_PICKUP")  # PENDING_PICKUP, VERIFIED_COMPLETED, NO_SHOW_REPORTED, COMPENSATED, CANCELLED
    no_show_reported_at = Column(DateTime(timezone=True), nullable=True)
    no_show_reason = Column(Text, nullable=True)
    penalty_deposit_amount = Column(Float, default=2400.0)  # 5% commitment deposit paid to farmer in no-show
    backup_buyer_notified = Column(Boolean, default=False)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    transaction = relationship("Transaction", back_populates="handover")


class FarmerGroup(Base):
    __tablename__ = "farmer_groups"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), nullable=False)
    leader_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    registration_number = Column(String(100), default="FPO-KA-KLR-2026-88")
    district = Column(String(100), default="Kolar")
    state = Column(String(100), default="Karnataka")
    bank_account_or_upi = Column(String(100), default="fpo.kolar@sbi")
    total_members = Column(Integer, default=12)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    leader = relationship("User", foreign_keys=[leader_id])
    members = relationship("GroupMember", back_populates="group", cascade="all, delete-orphan")
    contributions = relationship("GroupContribution", back_populates="group", cascade="all, delete-orphan")


class GroupMember(Base):
    __tablename__ = "group_members"

    id = Column(Integer, primary_key=True, index=True)
    group_id = Column(Integer, ForeignKey("farmer_groups.id", ondelete="CASCADE"), nullable=False)
    farmer_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    role = Column(String(30), default="MEMBER")  # LEADER, MEMBER
    farm_size_acres = Column(Float, default=2.0)
    joined_at = Column(DateTime(timezone=True), default=utc_now)

    group = relationship("FarmerGroup", back_populates="members")
    farmer = relationship("User", foreign_keys=[farmer_id])


class GroupContribution(Base):
    __tablename__ = "group_contributions"

    id = Column(Integer, primary_key=True, index=True)
    group_id = Column(Integer, ForeignKey("farmer_groups.id", ondelete="CASCADE"), nullable=False)
    farmer_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    crop_name = Column(String(100), nullable=False)
    quantity = Column(Float, nullable=False)
    unit = Column(String(20), default="quintal")
    agreed_base_price = Column(Float, nullable=False)
    payout_status = Column(String(30), default="PENDING")  # PENDING, SETTLED
    settled_amount = Column(Float, default=0.0)
    settlement_date = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    group = relationship("FarmerGroup", back_populates="contributions")
    farmer = relationship("User", foreign_keys=[farmer_id])


class TransportRequest(Base):
    __tablename__ = "transport_requests"

    id = Column(Integer, primary_key=True, index=True)
    requester_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    transaction_id = Column(Integer, ForeignKey("transactions.id"), nullable=True)
    crop_name = Column(String(100), nullable=False)
    quantity = Column(Float, nullable=False)
    unit = Column(String(20), default="quintal")
    pickup_location = Column(String(200), nullable=False)
    delivery_location = Column(String(200), nullable=False)
    distance_km = Column(Float, default=65.0)
    max_budget = Column(Float, default=3500.0)
    status = Column(String(30), default="OPEN")  # OPEN, OFFER_ACCEPTED, IN_TRANSIT, DELIVERED, CANCELLED
    created_at = Column(DateTime(timezone=True), default=utc_now)

    offers = relationship("TransportOffer", back_populates="request", cascade="all, delete-orphan")
    tracking = relationship("DeliveryTracking", back_populates="request", uselist=False, cascade="all, delete-orphan")


class TransportOffer(Base):
    __tablename__ = "transport_offers"

    id = Column(Integer, primary_key=True, index=True)
    request_id = Column(Integer, ForeignKey("transport_requests.id", ondelete="CASCADE"), nullable=False)
    provider_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    quote_amount = Column(Float, nullable=False)
    vehicle_type = Column(String(100), default="Mini Truck 2-Ton")
    driver_name = Column(String(100), default="Suresh Gowda")
    driver_phone = Column(String(20), default="+91 98765 43210")
    estimated_pickup_time = Column(String(50), default="2026-11-30 15:00")
    estimated_delivery_time = Column(String(50), default="2026-11-30 18:30")
    status = Column(String(30), default="PENDING")  # PENDING, ACCEPTED, REJECTED
    remarks = Column(String(255), default="Includes tarpaulin protection and loading assistance")
    created_at = Column(DateTime(timezone=True), default=utc_now)

    request = relationship("TransportRequest", back_populates="offers")
    provider = relationship("User", foreign_keys=[provider_id])


class DeliveryTracking(Base):
    __tablename__ = "delivery_trackings"

    id = Column(Integer, primary_key=True, index=True)
    request_id = Column(Integer, ForeignKey("transport_requests.id", ondelete="CASCADE"), unique=True, nullable=False)
    current_stage = Column(String(50), default="ON_ROUTE")  # ASSIGNED, PICKED_UP, ON_ROUTE, DELIVERED, DAMAGE_REPORTED
    current_location = Column(String(150), default="Hoskote Toll Plaza, NH-75")
    driver_contact = Column(String(50), default="+91 98765 43210")
    damage_reported = Column(Boolean, default=False)
    damage_description = Column(Text, nullable=True)
    damage_photo_url = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    request = relationship("TransportRequest", back_populates="tracking")


class StorageFacility(Base):
    __tablename__ = "storage_facilities"

    id = Column(Integer, primary_key=True, index=True)
    provider_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String(150), nullable=False)
    facility_type = Column(String(100), default="Cold Storage")  # Cold Storage, Dry Warehouse, Grain Silo
    location = Column(String(200), default="Vokkaleri Industrial Area, Kolar")
    district = Column(String(100), default="Kolar")
    state = Column(String(100), default="Karnataka")
    total_capacity_tonnes = Column(Float, default=500.0)
    available_capacity_tonnes = Column(Float, default=320.0)
    daily_rate_per_quintal = Column(Float, default=1.80)
    cold_storage_temp_celsius = Column(Float, default=4.0)
    contact_number = Column(String(30), default="+91 94481 22334")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    bookings = relationship("StorageBooking", back_populates="facility", cascade="all, delete-orphan")
    provider = relationship("User", foreign_keys=[provider_id])


class StorageBooking(Base):
    __tablename__ = "storage_bookings"

    id = Column(Integer, primary_key=True, index=True)
    facility_id = Column(Integer, ForeignKey("storage_facilities.id", ondelete="CASCADE"), nullable=False)
    farmer_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    crop_name = Column(String(100), nullable=False)
    quantity_quintals = Column(Float, nullable=False)
    start_date = Column(String(50), default="2026-11-30")
    duration_days = Column(Integer, default=30)
    total_estimated_cost = Column(Float, default=1620.0)
    status = Column(String(30), default="CONFIRMED")  # REQUESTED, CONFIRMED, ACTIVE, COMPLETED, CANCELLED
    created_at = Column(DateTime(timezone=True), default=utc_now)

    facility = relationship("StorageFacility", back_populates="bookings")
    farmer = relationship("User", foreign_keys=[farmer_id])


class CertificationRecord(Base):
    __tablename__ = "certification_records"

    id = Column(Integer, primary_key=True, index=True)
    farmer_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    cert_name = Column(String(150), nullable=False)
    cert_number = Column(String(100), nullable=False)
    issuing_agency = Column(String(150), default="Karnataka State Organic Certification Agency (KSOCA)")
    issue_date = Column(String(50), default="2026-01-15")
    valid_until = Column(String(50), default="2027-01-14")
    document_url = Column(String(255), default="/documents/organic_cert.pdf")
    status = Column(String(30), default="VERIFIED")  # PENDING, VERIFIED, REJECTED
    admin_remarks = Column(String(255), default="Original KSOCA certificate verified against portal records.")
    created_at = Column(DateTime(timezone=True), default=utc_now)

    farmer = relationship("User", back_populates="certifications")


class SupportTicket(Base):
    __tablename__ = "support_tickets"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    transaction_id = Column(Integer, ForeignKey("transactions.id", ondelete="SET NULL"), nullable=True)
    ticket_number = Column(String(50), unique=True, index=True, nullable=False)
    category = Column(String(50), default="PAYMENT_DELAY")  # PAYMENT_DELAY, CROP_DAMAGE, BUYER_NO_SHOW, QUALITY_DISPUTE, WEIGHMENT_DISCREPANCY, PLATFORM_ASSISTANCE
    subject = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    evidence_photo_url = Column(String(255), nullable=True)
    priority = Column(String(20), default="HIGH")  # LOW, MEDIUM, HIGH, CRITICAL
    status = Column(String(30), default="OPEN")  # OPEN, IN_REVIEW, RESOLVED, CLOSED
    admin_resolution = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    user = relationship("User", back_populates="support_tickets")


class ProfileDraft(Base):
    """Stores unconfirmed conversational/voice profile drafts before explicit user confirmation."""
    __tablename__ = "profile_drafts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    draft_token = Column(String(100), unique=True, index=True, nullable=True)
    role = Column(String(20), nullable=False, default="FARMER")
    draft_data_json = Column(Text, nullable=False, default="{}")
    conversation_json = Column(Text, nullable=False, default="[]")
    status = Column(String(20), nullable=False, default="DRAFT")  # DRAFT, CONFIRMED, DISCARDED
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    user = relationship("User")


class CashfreeVendor(Base):
    """Seller/Vendor profile for Cashfree Easy Split onboarding (Farmers & Equipment Owners)."""
    __tablename__ = "cashfree_vendors"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    seller_role = Column(String(30), nullable=False)  # FARMER | EQUIPMENT_OWNER
    vendor_id = Column(String(80), unique=True, nullable=False, index=True)
    name = Column(String(120), nullable=False)
    email = Column(String(150), nullable=False)
    phone = Column(String(20), nullable=False)
    account_holder_name = Column(String(120), nullable=True)
    bank_account_last4 = Column(String(8), nullable=True)
    ifsc_code = Column(String(20), nullable=True)
    upi_vpa = Column(String(120), nullable=True)
    business_type = Column(String(60), default="Individual")
    pan_masked = Column(String(20), nullable=True)
    gst_number = Column(String(30), nullable=True)
    schedule_option = Column(Integer, default=1)
    easy_split_status = Column(String(40), default="NOT_ACTIVE", index=True)  # ACTIVE, PENDING_ACTIVATION, HOLD, NOT_ACTIVE, RISK_REJECTED, UNAVAILABLE
    kyc_status = Column(String(40), default="PENDING")
    error_detail = Column(Text, nullable=True)
    last_synced_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    user = relationship("User")


class PaymentRecord(Base):
    """Authoritative Cashfree PG payment transaction record across Equipment & Crop Auction flows."""
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True, index=True)
    internal_payment_ref = Column(String(64), unique=True, nullable=False, index=True)
    payment_type = Column(String(40), nullable=False, index=True)  # EQUIPMENT_PURCHASE | CROP_AUCTION_PURCHASE
    equipment_order_id = Column(Integer, ForeignKey("equipment_orders.id", ondelete="SET NULL"), nullable=True, index=True)
    crop_transaction_id = Column(Integer, ForeignKey("transactions.id", ondelete="SET NULL"), nullable=True, index=True)
    payer_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    seller_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    vendor_record_id = Column(Integer, ForeignKey("cashfree_vendors.id", ondelete="SET NULL"), nullable=True)

    base_amount = Column(Float, nullable=False)
    delivery_charge = Column(Float, default=0.0)
    platform_charge = Column(Float, default=0.0)
    discount_amount = Column(Float, default=0.0)
    total_amount = Column(Float, nullable=False)
    currency = Column(String(10), default="INR")

    platform_commission_percent = Column(Float, default=0.0)
    platform_commission_amount = Column(Float, default=0.0)
    seller_share_amount = Column(Float, default=0.0)

    cashfree_order_id = Column(String(120), unique=True, nullable=False, index=True)
    cf_order_id = Column(String(120), nullable=True, index=True)
    cf_payment_id = Column(String(120), nullable=True, index=True)
    payment_session_id = Column(Text, nullable=True)
    payment_method = Column(String(80), nullable=True)
    payment_group = Column(String(60), nullable=True)
    cashfree_env = Column(String(20), default="SANDBOX")
    api_version = Column(String(30), default="2026-01-01")

    payment_status = Column(String(40), default="CREATED", index=True)  # CREATED, PENDING, PAID, FAILED, CANCELLED, EXPIRED, REFUND_PENDING, REFUNDED, PARTIALLY_REFUNDED
    easy_split_applied = Column(Boolean, default=False)
    settlement_status = Column(String(40), default="NOT_ENABLED", index=True)  # NOT_ENABLED, NOT_APPLICABLE, PENDING, INITIATED, SUCCESS, FAILED, REVERSED
    settlement_utr = Column(String(120), nullable=True)
    settlement_note = Column(Text, nullable=True)

    failure_reason = Column(Text, nullable=True)
    verified_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, index=True)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    equipment_order = relationship("EquipmentOrder", foreign_keys=[equipment_order_id])
    crop_transaction = relationship("Transaction", foreign_keys=[crop_transaction_id])
    payer = relationship("User", foreign_keys=[payer_user_id])
    seller = relationship("User", foreign_keys=[seller_user_id])
    vendor = relationship("CashfreeVendor", foreign_keys=[vendor_record_id])
    refunds = relationship("PaymentRefund", back_populates="payment", cascade="all, delete-orphan")


class PaymentRefund(Base):
    """Refund requests and verified statuses against Cashfree payments."""
    __tablename__ = "payment_refunds"

    id = Column(Integer, primary_key=True, index=True)
    payment_id = Column(Integer, ForeignKey("payments.id", ondelete="CASCADE"), nullable=False, index=True)
    refund_id = Column(String(80), unique=True, nullable=False, index=True)
    cf_refund_id = Column(String(120), nullable=True)
    refund_amount = Column(Float, nullable=False)
    currency = Column(String(10), default="INR")
    reason = Column(String(255), nullable=False)
    refund_status = Column(String(40), default="PENDING", index=True)  # PENDING, SUCCESS, FAILED, ONHOLD
    status_description = Column(Text, nullable=True)
    initiated_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    payment = relationship("PaymentRecord", back_populates="refunds")


class PaymentWebhookEvent(Base):
    """Idempotent audit log of Cashfree incoming webhooks & signature verification results."""
    __tablename__ = "payment_webhook_events"

    id = Column(Integer, primary_key=True, index=True)
    event_key = Column(String(160), unique=True, nullable=False, index=True)
    event_type = Column(String(80), nullable=False, index=True)
    cashfree_order_id = Column(String(120), nullable=True, index=True)
    cf_payment_id = Column(String(120), nullable=True)
    webhook_timestamp = Column(String(60), nullable=True)
    signature_valid = Column(Boolean, default=False)
    payload_json = Column(Text, nullable=False)
    processing_status = Column(String(40), default="RECEIVED")  # PROCESSED, IGNORED_DUPLICATE, REJECTED_INVALID_SIG, ERROR
    error_detail = Column(Text, nullable=True)
    received_at = Column(DateTime(timezone=True), default=utc_now)
    processed_at = Column(DateTime(timezone=True), nullable=True)


# -----------------------------------------------------------------------------
# ROLE DOCUMENT VERIFICATION & ADMIN APPROVAL
# -----------------------------------------------------------------------------

class UserVerification(Base):
    """Overall role-based verification state and review audit for a user."""
    __tablename__ = "user_verifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    role = Column(String(30), nullable=False)  # FARMER, BUYER, TRANSPORT, STORAGE, EQUIPMENT_OWNER
    status = Column(String(30), default="NOT_SUBMITTED", index=True)  # NOT_SUBMITTED, PENDING_REVIEW, UNDER_REVIEW, APPROVED, REJECTED, RESUBMISSION_REQUIRED
    submitted_at = Column(DateTime(timezone=True), nullable=True)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    reviewed_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    admin_notes = Column(Text, nullable=True)
    rejection_reason = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    user = relationship("User", back_populates="user_verification", foreign_keys=[user_id])
    reviewed_by = relationship("User", foreign_keys=[reviewed_by_id])
    documents = relationship("VerificationDocument", back_populates="verification", cascade="all, delete-orphan", order_by="desc(VerificationDocument.uploaded_at)")
    audit_logs = relationship("VerificationAuditLog", back_populates="verification", cascade="all, delete-orphan", order_by="desc(VerificationAuditLog.created_at)")


class VerificationDocument(Base):
    """Privately stored user verification documents with file metadata and expiry."""
    __tablename__ = "verification_documents"

    id = Column(Integer, primary_key=True, index=True)
    verification_id = Column(Integer, ForeignKey("user_verifications.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    document_type = Column(String(80), nullable=False)  # GOV_ID, LAND_RECORD, FPO_MEMBERSHIP, BUSINESS_REG, GST_CERTIFICATE, TRADE_LICENSE, VEHICLE_RC, DRIVING_LICENSE, PERMIT, FITNESS_CERTIFICATE, VEHICLE_INSURANCE, WAREHOUSE_REGISTRATION, WAREHOUSE_LEASE, SAFETY_COMPLIANCE, OTHER
    document_name = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)  # private disk storage path
    file_name = Column(String(255), nullable=False)
    file_size = Column(Integer, nullable=False)  # bytes
    mime_type = Column(String(100), nullable=False)
    expiry_date = Column(String(30), nullable=True)  # YYYY-MM-DD
    status = Column(String(30), default="PENDING")  # PENDING, APPROVED, REJECTED, EXPIRED, SUPERSEDED
    rejection_reason = Column(Text, nullable=True)
    uploaded_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    verification = relationship("UserVerification", back_populates="documents")
    user = relationship("User", back_populates="verification_documents", foreign_keys=[user_id])


class VerificationAuditLog(Base):
    """Immutable audit trail for all document verification transitions and admin decisions."""
    __tablename__ = "verification_audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    verification_id = Column(Integer, ForeignKey("user_verifications.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    admin_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    action = Column(String(50), nullable=False)  # SUBMITTED, MARKED_UNDER_REVIEW, APPROVED, REJECTED, RESUBMISSION_REQUESTED, DOCUMENT_REPLACED
    previous_status = Column(String(30), nullable=True)
    new_status = Column(String(30), nullable=False)
    reason = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    verification = relationship("UserVerification", back_populates="audit_logs")
    user = relationship("User", foreign_keys=[user_id])
    admin = relationship("User", foreign_keys=[admin_id])


# -----------------------------------------------------------------------------
# DOWNLOADABLE TRANSACTION INVOICES / RECEIPTS
# -----------------------------------------------------------------------------

class Invoice(Base):
    """Verified Cashfree Transaction Receipt / Invoice with private PDF reference."""
    __tablename__ = "invoices"

    id = Column(Integer, primary_key=True, index=True)
    invoice_number = Column(String(64), unique=True, nullable=False, index=True)
    version = Column(Integer, default=1, nullable=False)
    document_title = Column(String(80), default="Transaction Receipt", nullable=False)
    invoice_status = Column(String(30), default="PAID", index=True)  # PAID, PARTIALLY_REFUNDED, REFUNDED, VOID

    payment_id = Column(Integer, ForeignKey("payments.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    payment_type = Column(String(40), nullable=False, index=True)
    order_number = Column(String(80), nullable=False, index=True)
    cashfree_order_id = Column(String(120), nullable=False, index=True)
    cashfree_payment_id = Column(String(120), nullable=True)

    crop_transaction_id = Column(Integer, ForeignKey("transactions.id", ondelete="SET NULL"), nullable=True, index=True)
    equipment_order_id = Column(Integer, ForeignKey("equipment_orders.id", ondelete="SET NULL"), nullable=True, index=True)

    buyer_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    seller_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)

    buyer_name = Column(String(150), nullable=False)
    buyer_business_name = Column(String(150), nullable=True)
    buyer_address = Column(String(300), nullable=True)
    buyer_mobile = Column(String(30), nullable=True)
    buyer_email = Column(String(150), nullable=True)
    buyer_gstin = Column(String(50), nullable=True)

    seller_name = Column(String(150), nullable=False)
    seller_business_name = Column(String(150), nullable=True)
    seller_address = Column(String(300), nullable=True)
    seller_mobile = Column(String(30), nullable=True)
    seller_email = Column(String(150), nullable=True)
    seller_gstin = Column(String(50), nullable=True)

    subtotal = Column(Float, nullable=False)
    delivery_charge = Column(Float, default=0.0)
    platform_charge = Column(Float, default=0.0)
    discount_amount = Column(Float, default=0.0)
    tax_amount = Column(Float, default=0.0)
    tax_label = Column(String(120), nullable=True)
    total_paid_amount = Column(Float, nullable=False)
    currency = Column(String(10), default="INR")

    payment_method = Column(String(80), nullable=True)
    payment_status = Column(String(40), nullable=False)
    order_status = Column(String(60), nullable=False)
    settlement_status = Column(String(40), default="NOT_ENABLED")

    transaction_at = Column(DateTime(timezone=True), nullable=True)
    issued_at = Column(DateTime(timezone=True), default=utc_now)
    pdf_path = Column(String(500), nullable=False)
    pdf_sha256 = Column(String(64), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    payment = relationship("PaymentRecord", foreign_keys=[payment_id])
    buyer = relationship("User", foreign_keys=[buyer_user_id])
    seller = relationship("User", foreign_keys=[seller_user_id])
    items = relationship("InvoiceItem", back_populates="invoice", cascade="all, delete-orphan")
    audit_logs = relationship("InvoiceAuditLog", back_populates="invoice", cascade="all, delete-orphan", order_by="desc(InvoiceAuditLog.created_at)")


class InvoiceItem(Base):
    """Line item belonging to a verified Transaction Receipt / Invoice."""
    __tablename__ = "invoice_items"

    id = Column(Integer, primary_key=True, index=True)
    invoice_id = Column(Integer, ForeignKey("invoices.id", ondelete="CASCADE"), nullable=False, index=True)
    item_name = Column(String(200), nullable=False)
    variety = Column(String(120), nullable=True)
    quantity = Column(Float, nullable=False)
    unit = Column(String(40), default="unit")
    unit_price = Column(Float, nullable=False)
    line_total = Column(Float, nullable=False)

    invoice = relationship("Invoice", back_populates="items")


class InvoiceAuditLog(Base):
    """Audit trail of invoice issuance, refund revisions, and authorized downloads."""
    __tablename__ = "invoice_audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    invoice_id = Column(Integer, ForeignKey("invoices.id", ondelete="CASCADE"), nullable=False, index=True)
    actor_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    action = Column(String(50), nullable=False)  # GENERATED, DOWNLOADED, REGENERATED_REFUND
    details = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    invoice = relationship("Invoice", back_populates="audit_logs")
    actor = relationship("User", foreign_keys=[actor_user_id])


# -----------------------------------------------------------------------------
# SEPARATE ADMINISTRATOR REGISTRATION REQUESTS (SUPER-ADMIN APPROVED ONLY)
# -----------------------------------------------------------------------------

class AdministratorRequest(Base):
    """Stores pending administrator provisioning requests until Super Admin approval."""
    __tablename__ = "administrator_requests"

    id = Column(Integer, primary_key=True, index=True)
    request_code = Column(String(50), unique=True, nullable=False, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(120), nullable=False, index=True)
    mobile = Column(String(20), nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    organization = Column(String(150), nullable=False)
    designation = Column(String(120), nullable=False)
    department = Column(String(120), nullable=False)
    contact_info = Column(String(255), nullable=True)
    location = Column(String(150), default="India")
    preferred_language = Column(String(10), default="en")

    document_type = Column(String(80), nullable=True)
    document_name = Column(String(255), nullable=True)
    document_path = Column(String(500), nullable=True)  # private disk path
    document_mime_type = Column(String(100), nullable=True)
    document_file_size = Column(Integer, nullable=True)

    status = Column(String(30), default="PENDING_REVIEW", index=True)  # PENDING_REVIEW, UNDER_REVIEW, APPROVED, REJECTED, RESUBMISSION_REQUIRED
    admin_notes = Column(Text, nullable=True)
    rejection_reason = Column(Text, nullable=True)
    reviewed_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    approved_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    submitted_at = Column(DateTime(timezone=True), default=utc_now)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    reviewed_by = relationship("User", foreign_keys=[reviewed_by_id])
    approved_user = relationship("User", foreign_keys=[approved_user_id])


# -----------------------------------------------------------------------------
# MARKET INTELLIGENCE LOCATION PREFERENCES & GENUINE MANDI GEOCODING CACHE
# -----------------------------------------------------------------------------

class MarketIntelligencePreference(Base):
    """Stores a user's Market Intelligence location separately from their FarmerProfile address.
    Privacy rule: Never persists raw GPS latitude/longitude coordinates.
    """
    __tablename__ = "market_intelligence_preferences"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    selection_mode = Column(String(20), nullable=False, default="manual")  # gps | manual | profile
    is_gps_verified = Column(Boolean, default=False, nullable=False)
    state = Column(String(100), nullable=True)
    district = Column(String(100), nullable=True)
    taluk = Column(String(100), nullable=True)
    village = Column(String(120), nullable=True)
    market_name = Column(String(160), nullable=True)
    location_label = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    user = relationship("User", foreign_keys=[user_id])


class MandiLocationCache(Base):
    """Caches genuine geocoded coordinates of public agricultural markets (mandis) retrieved from OpenStreetMap Nominatim."""
    __tablename__ = "mandi_location_cache"

    id = Column(Integer, primary_key=True, index=True)
    cache_key = Column(String(255), unique=True, nullable=False, index=True)
    state = Column(String(100), nullable=False, index=True)
    district = Column(String(100), nullable=False, index=True)
    market_name = Column(String(160), nullable=False, index=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    display_name = Column(String(350), nullable=True)
    geocode_status = Column(String(30), nullable=False, default="NOT_FOUND")  # FOUND | NOT_FOUND
    source = Column(String(100), default="OpenStreetMap Nominatim")
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


class IndianAdminLocationCache(Base):
    """Caches genuine sub-district (taluk/tehsil) lists retrieved from OpenStreetMap Nominatim for Indian districts."""
    __tablename__ = "indian_admin_location_cache"

    id = Column(Integer, primary_key=True, index=True)
    cache_key = Column(String(220), unique=True, nullable=False, index=True)
    state = Column(String(100), nullable=False)
    district = Column(String(100), nullable=False)
    taluks_json = Column(Text, nullable=False, default="[]")
    source = Column(String(100), default="OpenStreetMap Nominatim")
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)
