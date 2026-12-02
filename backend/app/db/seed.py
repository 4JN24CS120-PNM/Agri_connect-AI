from datetime import datetime, timezone, timedelta
from sqlalchemy.orm import Session
from app.db.database import SessionLocal, engine, Base
from app.models.models import (
    User, FarmerProfile, BuyerProfile, CropListing, Bid, Transaction,
    WalletAccount, WalletTransaction, RewardsLedger, EquipmentProduct,
    MarketPrice, Notification, TransportProfile, StorageProfile,
    CropLot, TraceabilityEvent, HandoverProtection, FarmerGroup,
    GroupMember, GroupContribution, TransportRequest, TransportOffer,
    DeliveryTracking, StorageFacility, StorageBooking,
    CertificationRecord, SupportTicket, AdminProfile
)
from app.core.security import get_password_hash

DEMO_PASSWORD = "Demo@123"

def seed_database():
    # Create tables if not already created
    Base.metadata.create_all(bind=engine)
    db: Session = SessionLocal()

    try:
        # Check if already seeded
        existing_farmer = db.query(User).filter(User.email == "farmer@agriconnect.demo").first()
        if existing_farmer:
            print("Database already contains demo seed data. Checking expanded 38-problem modules...")
            seed_expanded_modules(db, existing_farmer)
            db.commit()
            return

        print("Seeding AgriConnect AI demo users and marketplace data...")

        pwd_hash = get_password_hash(DEMO_PASSWORD)

        # 1. Create Demo Users
        # Farmer: Ravi Kumar
        farmer_user = User(
            name="Ravi Kumar",
            email="farmer@agriconnect.demo",
            mobile="9876543210",
            password_hash=pwd_hash,
            role="FARMER",
            preferred_language="kn",  # Kannada preferred
            location="Kolar, Karnataka",
            is_verified=True,
            is_active=True
        )
        db.add(farmer_user)
        db.flush()

        farmer_profile = FarmerProfile(
            user_id=farmer_user.id,
            farm_size_acres=5.5,
            primary_crops="Tomato, Onion, Maize",
            upi_id="ravikumar@upi",
            aadhaar_mock_verified=True
        )
        db.add(farmer_profile)

        # Buyer 1: Buyer A (Rajesh Wholesale Traders)
        buyer1_user = User(
            name="Rajesh Wholesale Traders",
            email="buyer1@agriconnect.demo",
            mobile="9876543211",
            password_hash=pwd_hash,
            role="BUYER",
            preferred_language="en",
            location="Bengaluru, Karnataka",
            is_verified=True,
            is_active=True
        )
        db.add(buyer1_user)
        db.flush()

        buyer1_profile = BuyerProfile(
            user_id=buyer1_user.id,
            business_name="Rajesh Wholesale Mandi Corp",
            gst_number="29AABCU9603R1ZM",
            business_type="Wholesaler",
            verification_status="VERIFIED"
        )
        db.add(buyer1_profile)

        buyer1_wallet = WalletAccount(
            buyer_id=buyer1_user.id,
            balance=150000.0,
            currency="INR"
        )
        db.add(buyer1_wallet)

        # Buyer 2: Buyer B (FreshGreens Organics)
        buyer2_user = User(
            name="FreshGreens Organics",
            email="buyer2@agriconnect.demo",
            mobile="9876543212",
            password_hash=pwd_hash,
            role="BUYER",
            preferred_language="hi",
            location="Chennai, Tamil Nadu",
            is_verified=True,
            is_active=True
        )
        db.add(buyer2_user)
        db.flush()

        buyer2_profile = BuyerProfile(
            user_id=buyer2_user.id,
            business_name="FreshGreens Organics Retail",
            gst_number="33AABCU9603R1ZM",
            business_type="Retailer",
            verification_status="VERIFIED"
        )
        db.add(buyer2_profile)

        buyer2_wallet = WalletAccount(
            buyer_id=buyer2_user.id,
            balance=120000.0,
            currency="INR"
        )
        db.add(buyer2_wallet)

        # Buyer 3: Buyer C (AgroMega Food Corp)
        buyer3_user = User(
            name="AgroMega Food Corp",
            email="buyer3@agriconnect.demo",
            mobile="9876543213",
            password_hash=pwd_hash,
            role="BUYER",
            preferred_language="en",
            location="Hyderabad, Telangana",
            is_verified=True,
            is_active=True
        )
        db.add(buyer3_user)
        db.flush()

        buyer3_profile = BuyerProfile(
            user_id=buyer3_user.id,
            business_name="AgroMega Foods Private Limited",
            gst_number="36AABCU9603R1ZM",
            business_type="Processor",
            verification_status="VERIFIED"
        )
        db.add(buyer3_profile)

        buyer3_wallet = WalletAccount(
            buyer_id=buyer3_user.id,
            balance=250000.0,
            currency="INR"
        )
        db.add(buyer3_wallet)

        # Admin (Seeded Super Admin)
        admin_user = User(
            name="Platform Administrator",
            email="admin@agriconnect.demo",
            mobile="9999999999",
            password_hash=pwd_hash,
            role="ADMIN",
            preferred_language="en",
            location="National Agri Portal Headquarters",
            is_verified=True,
            is_active=True,
            is_super_admin=True
        )
        db.add(admin_user)
        db.flush()
        db.add(AdminProfile(
            user_id=admin_user.id,
            department="Marketplace Governance & Trust",
            designation="Super Administrator",
            responsibilities="Buyer verification, dispute redressal, admin onboarding, compliance oversight",
            managed_region="All India"
        ))

        # 2. Rewards for Farmer Ravi Kumar
        r1 = RewardsLedger(
            farmer_id=farmer_user.id,
            points=50,
            activity_type="PROFILE_COMPLETION",
            reference_id=f"welcome_{farmer_user.id}",
            description="Profile and Aadhaar mock verification completed"
        )
        r2 = RewardsLedger(
            farmer_id=farmer_user.id,
            points=20,
            activity_type="LISTING_PUBLISHED",
            reference_id="listing_1",
            description="Published primary demo produce listing (Tomato 20 quintals)"
        )
        r3 = RewardsLedger(
            farmer_id=farmer_user.id,
            points=100,
            activity_type="TRANSACTION_COMPLETED",
            reference_id="demo_prior_txn",
            description="Previous successful direct trade settlement (Onion lot)"
        )
        db.add_all([r1, r2, r3])

        # 3. Primary Demonstration Crop Listing (Tomato - 20 quintals)
        primary_listing = CropListing(
            farmer_id=farmer_user.id,
            crop_name="Tomato",
            category="Vegetables",
            quantity=20.0,
            unit="quintal",
            quality="Grade A (Hybrid)",
            expected_price=2300.0,
            minimum_price=2000.0,
            harvest_date="2026-11-25",
            description="Premium farm-fresh Grade A hybrid tomatoes grown in Kolar. Harvested under certified hygienic conditions. Ready for immediate mandi dispatch.",
            location="Kolar APMC Mandi, Karnataka",
            status="OPEN",
            image_url="/images/crops/tomato.jpg"
        )
        db.add(primary_listing)
        db.flush()

        # Seed Competitive Bids on Primary Listing (Prompt Section 20)
        # Buyer A: ₹2,200 per quintal
        b1 = Bid(
            listing_id=primary_listing.id,
            buyer_id=buyer1_user.id,
            bid_amount=2200.0,
            requested_quantity=20.0,
            total_bid_amount=44000.0,
            delivery_requirements="Prompt pickup from Kolar Yard within 24 hours",
            status="ACTIVE",
            created_at=datetime.now(timezone.utc) - timedelta(hours=3)
        )
        # Buyer B: ₹2,350 per quintal
        b2 = Bid(
            listing_id=primary_listing.id,
            buyer_id=buyer2_user.id,
            bid_amount=2350.0,
            requested_quantity=20.0,
            total_bid_amount=47000.0,
            delivery_requirements="Direct transit to Chennai packaging unit",
            status="ACTIVE",
            created_at=datetime.now(timezone.utc) - timedelta(hours=2)
        )
        # Buyer C: ₹2,400 per quintal (Highest Bid!)
        b3 = Bid(
            listing_id=primary_listing.id,
            buyer_id=buyer3_user.id,
            bid_amount=2400.0,
            requested_quantity=20.0,
            total_bid_amount=48000.0,
            delivery_requirements="Immediate warehouse cold storage transfer",
            status="ACTIVE",
            created_at=datetime.now(timezone.utc) - timedelta(hours=1)
        )
        db.add_all([b1, b2, b3])

        # Additional Sample Listings
        l2 = CropListing(
            farmer_id=farmer_user.id,
            crop_name="Basmati Rice",
            category="Cereals",
            quantity=50.0,
            unit="quintal",
            quality="Grade A (Aged 1 Year)",
            expected_price=3800.0,
            minimum_price=3500.0,
            harvest_date="2026-11-18",
            description="Premium fragrant aged 1121 Basmati paddy. Moisture below 12%. Excellent milling yield.",
            location="Davangere APMC, Karnataka",
            status="OPEN",
            image_url="/images/crops/rice.jpg"
        )
        l3 = CropListing(
            farmer_id=farmer_user.id,
            crop_name="Wheat (Sharbati)",
            category="Cereals",
            quantity=40.0,
            unit="quintal",
            quality="Grade A (Golden Grain)",
            expected_price=2600.0,
            minimum_price=2400.0,
            harvest_date="2026-11-20",
            description="Golden whole wheat grain Sharbati variety. High protein content and clean machine winnowed.",
            location="Sehore Mandi, Madhya Pradesh",
            status="OPEN",
            image_url="/images/crops/wheat.jpg"
        )
        l4 = CropListing(
            farmer_id=farmer_user.id,
            crop_name="Red Onion (Nasik)",
            category="Vegetables",
            quantity=30.0,
            unit="quintal",
            quality="Grade A (Medium Bold)",
            expected_price=1900.0,
            minimum_price=1700.0,
            harvest_date="2026-11-22",
            description="Fresh medium-to-large cured pink onions with intact outer skin for long transit storage.",
            location="Lasalgaon Mandi, Maharashtra",
            status="OPEN",
            image_url="/images/crops/onion.jpg"
        )
        l5 = CropListing(
            farmer_id=farmer_user.id,
            crop_name="Cotton (Medium Staple)",
            category="Cash Crops",
            quantity=15.0,
            unit="quintal",
            quality="Grade A (BT Cotton)",
            expected_price=7200.0,
            minimum_price=6800.0,
            harvest_date="2026-11-15",
            description="Clean white lint cotton with low trash content (<3%). Ready for ginning.",
            location="Adilabad Market Yard, Telangana",
            status="OPEN",
            image_url="/images/crops/cotton.jpg"
        )
        db.add_all([l2, l3, l4, l5])

        # 4. Equipment Products (Demo records removed — Equipment Owners create real listings via UI/API)

        # 5. Market Price Sample Data (Agmarknet / data.gov.in format)
        prices = [
            # Tomato
            MarketPrice(crop_name="Tomato", state="Karnataka", district="Kolar", market_name="Kolar APMC Mandi", min_price=2000.0, max_price=2600.0, modal_price=2300.0, unit="Quintal", reporting_date="2026-11-28", source="Agmarknet / data.gov.in (Official Daily Mandi Bulletin)", is_demo_data=True),
            MarketPrice(crop_name="Tomato", state="Karnataka", district="Bengaluru Urban", market_name="Binny Mill (F&V) APMC", min_price=2100.0, max_price=2500.0, modal_price=2350.0, unit="Quintal", reporting_date="2026-11-28", source="Agmarknet / data.gov.in (Official Daily Mandi Bulletin)", is_demo_data=True),
            MarketPrice(crop_name="Tomato", state="Tamil Nadu", district="Chennai", market_name="Koyambedu Wholesale Market", min_price=2200.0, max_price=2700.0, modal_price=2450.0, unit="Quintal", reporting_date="2026-11-28", source="Agmarknet / data.gov.in (Official Daily Mandi Bulletin)", is_demo_data=True),
            MarketPrice(crop_name="Tomato", state="Andhra Pradesh", district="Chittoor", market_name="Madanapalle Mandi", min_price=1900.0, max_price=2350.0, modal_price=2150.0, unit="Quintal", reporting_date="2026-11-28", source="Agmarknet / data.gov.in (Official Daily Mandi Bulletin)", is_demo_data=True),
            # Rice
            MarketPrice(crop_name="Basmati Rice", state="Karnataka", district="Davangere", market_name="Davangere APMC", min_price=3400.0, max_price=4100.0, modal_price=3800.0, unit="Quintal", reporting_date="2026-11-28", source="Agmarknet / data.gov.in (Official Daily Mandi Bulletin)", is_demo_data=True),
            MarketPrice(crop_name="Basmati Rice", state="Punjab", district="Amritsar", market_name="Amritsar Grain Mandi", min_price=3600.0, max_price=4300.0, modal_price=4000.0, unit="Quintal", reporting_date="2026-11-28", source="Agmarknet / data.gov.in (Official Daily Mandi Bulletin)", is_demo_data=True),
            # Wheat
            MarketPrice(crop_name="Wheat", state="Madhya Pradesh", district="Sehore", market_name="Sehore Krishi Mandi", min_price=2350.0, max_price=2750.0, modal_price=2550.0, unit="Quintal", reporting_date="2026-11-28", source="Agmarknet / data.gov.in (Official Daily Mandi Bulletin)", is_demo_data=True),
            MarketPrice(crop_name="Wheat", state="Rajasthan", district="Kota", market_name="Kota APMC", min_price=2300.0, max_price=2680.0, modal_price=2500.0, unit="Quintal", reporting_date="2026-11-28", source="Agmarknet / data.gov.in (Official Daily Mandi Bulletin)", is_demo_data=True),
            # Onion
            MarketPrice(crop_name="Onion", state="Maharashtra", district="Nashik", market_name="Lasalgaon APMC", min_price=1600.0, max_price=2150.0, modal_price=1850.0, unit="Quintal", reporting_date="2026-11-28", source="Agmarknet / data.gov.in (Official Daily Mandi Bulletin)", is_demo_data=True),
            MarketPrice(crop_name="Onion", state="Karnataka", district="Belagavi", market_name="Belagavi APMC", min_price=1500.0, max_price=2000.0, modal_price=1750.0, unit="Quintal", reporting_date="2026-11-28", source="Agmarknet / data.gov.in (Official Daily Mandi Bulletin)", is_demo_data=True),
            # Cotton
            MarketPrice(crop_name="Cotton", state="Telangana", district="Adilabad", market_name="Adilabad Market Yard", min_price=6700.0, max_price=7400.0, modal_price=7100.0, unit="Quintal", reporting_date="2026-11-28", source="Agmarknet / data.gov.in (Official Daily Mandi Bulletin)", is_demo_data=True),
            MarketPrice(crop_name="Cotton", state="Gujarat", district="Rajkot", market_name="Rajkot Marketing Yard", min_price=6900.0, max_price=7600.0, modal_price=7250.0, unit="Quintal", reporting_date="2026-11-28", source="Agmarknet / data.gov.in (Official Daily Mandi Bulletin)", is_demo_data=True)
        ]
        db.add_all(prices)

        # 6. Initial Wallet Transactions for Buyers
        tx1 = WalletTransaction(
            wallet_id=buyer1_wallet.id,
            amount=150000.0,
            transaction_type="CREDIT",
            reference_id="INIT_DEMO_TOPUP_B1",
            description="Initial Demo Sandbox Capital Credit",
            status="SUCCESS",
            is_demo_payment=True
        )
        tx2 = WalletTransaction(
            wallet_id=buyer2_wallet.id,
            amount=120000.0,
            transaction_type="CREDIT",
            reference_id="INIT_DEMO_TOPUP_B2",
            description="Initial Demo Sandbox Capital Credit",
            status="SUCCESS",
            is_demo_payment=True
        )
        tx3 = WalletTransaction(
            wallet_id=buyer3_wallet.id,
            amount=250000.0,
            transaction_type="CREDIT",
            reference_id="INIT_DEMO_TOPUP_B3",
            description="Initial Demo Sandbox Capital Credit",
            status="SUCCESS",
            is_demo_payment=True
        )
        db.add_all([tx1, tx2, tx3])

        # Commit all base
        db.commit()

        # Seed expanded modules & roles
        seed_expanded_modules(db, farmer_user)
        db.commit()

        print("Demo seed data successfully populated!")
        print(f"Primary demo scenario ready: Farmer Ravi Kumar, Crop Tomato (20 quintals), 3 competitive bids (Highest: ₹2,400 by Buyer C).")

    except Exception as e:
        db.rollback()
        print(f"Error seeding database: {e}")
        raise e
    finally:
        db.close()


def seed_expanded_modules(db: Session, farmer_user: User):
    pwd_hash = get_password_hash(DEMO_PASSWORD)

    # 1. Transport Provider User
    transport_user = db.query(User).filter(User.email == "transport@agriconnect.demo").first()
    if not transport_user:
        transport_user = User(
            name="Suresh Kisan Freight Logistics",
            email="transport@agriconnect.demo",
            mobile="9876543214",
            password_hash=pwd_hash,
            role="TRANSPORT",
            preferred_language="kn",
            location="Kolar & Bengaluru, Karnataka",
            is_verified=True,
            is_active=True
        )
        db.add(transport_user)
        db.flush()

        t_profile = TransportProfile(
            user_id=transport_user.id,
            company_name="Suresh Agro Transports",
            vehicle_type="Mini Truck (2-Ton)",
            vehicle_number="KA-07-TR-4421",
            driving_license="DL-KA07-2018-0099",
            max_capacity_tonnes=2.5,
            base_rate_per_km=35.0,
            service_areas="Kolar, Bengaluru Rural, Chikkaballapur, Hoskote",
            is_verified=True,
            rating=4.9
        )
        db.add(t_profile)

    # 2. Storage Provider User
    storage_user = db.query(User).filter(User.email == "storage@agriconnect.demo").first()
    if not storage_user:
        storage_user = User(
            name="Kolar Agro Cold Storage Hub",
            email="storage@agriconnect.demo",
            mobile="9876543215",
            password_hash=pwd_hash,
            role="STORAGE",
            preferred_language="en",
            location="Vokkaleri Industrial Area, Kolar",
            is_verified=True,
            is_active=True
        )
        db.add(storage_user)
        db.flush()

        s_profile = StorageProfile(
            user_id=storage_user.id,
            company_name="Kolar Agro Preservation Corp",
            facility_name="Kolar Agro Cold Storage #1",
            warehouse_type="Cold Storage",
            address="Plot 12, Industrial Area, Vokkaleri Road, Kolar",
            district="Kolar",
            state="Karnataka",
            total_capacity_tonnes=500.0,
            available_capacity_tonnes=320.0,
            monthly_rate_per_quintal=45.0,
            has_cctv=True,
            is_fssai_certified=True,
            is_verified=True
        )
        db.add(s_profile)

    # 3. Storage Facility & Booking
    facility = db.query(StorageFacility).first()
    if not facility:
        facility = StorageFacility(
            provider_id=storage_user.id,
            name="Kolar Agro Cold Storage Hub",
            facility_type="Cold Storage",
            location="Vokkaleri Industrial Area, Kolar",
            district="Kolar",
            state="Karnataka",
            total_capacity_tonnes=500.0,
            available_capacity_tonnes=320.0,
            daily_rate_per_quintal=1.80,
            cold_storage_temp_celsius=4.0,
            contact_number="+91 94481 22334",
            is_active=True
        )
        db.add(facility)
        db.flush()

        booking = StorageBooking(
            facility_id=facility.id,
            farmer_id=farmer_user.id,
            crop_name="Tomato",
            quantity_quintals=50.0,
            start_date="2026-11-20",
            duration_days=30,
            total_estimated_cost=2700.0,
            status="CONFIRMED"
        )
        db.add(booking)

    # 4. CropLot & Traceability for Tomato
    lot = db.query(CropLot).filter(CropLot.lot_code == "LOT-2026-TOM-01").first()
    if not lot:
        listing = db.query(CropListing).filter(CropListing.crop_name == "Tomato").first()
        lot = CropLot(
            lot_code="LOT-2026-TOM-01",
            listing_id=listing.id if listing else None,
            farmer_id=farmer_user.id,
            crop_name="Tomato",
            variety="Desi Hybrid F1",
            harvest_date="2026-11-25",
            farm_location="Survey No 42, Kolar Taluk, Karnataka",
            farming_method="Natural Farming / ZBNF Practices",
            soil_type="Red Loamy Soil",
            irrigation_source="Drip Irrigation (Borewell)",
            qr_code_token="QR-TOMATO-KOLAR-2026",
            quality_score=94.5
        )
        db.add(lot)
        db.flush()

        events = [
            TraceabilityEvent(
                lot_id=lot.id,
                event_stage="Field Sowing",
                description="Certified disease-resistant hybrid seedlings planted with organic compost and Trichoderma enriched soil.",
                location="Survey No 42, Kolar Taluk",
                recorded_by=farmer_user.name
            ),
            TraceabilityEvent(
                lot_id=lot.id,
                event_stage="Crop Care & Bio-Inputs",
                description="Jeevamrutha and neem cake applied. Zero synthetic pesticide residues.",
                location="Survey No 42, Kolar Taluk",
                recorded_by=farmer_user.name
            ),
            TraceabilityEvent(
                lot_id=lot.id,
                event_stage="Harvest & Sorting",
                description="Hand-picked at breaker stage for extended shelf-life. Graded Grade A (94.5% purity).",
                location="Kolar Packhouse Yard",
                recorded_by=farmer_user.name
            ),
            TraceabilityEvent(
                lot_id=lot.id,
                event_stage="Packaging & QR Tagging",
                description="Packed in vented plastic crates with tamper-evident digital QR traceability seal.",
                location="Kolar APMC Loading Zone",
                recorded_by=farmer_user.name
            )
        ]
        db.add_all(events)

    # 5. Handover Protection for demo transaction
    tx = db.query(Transaction).first()
    if not tx:
        buyer1 = db.query(User).filter(User.email == "buyer1@agriconnect.demo").first()
        closed_listing = CropListing(
            farmer_id=farmer_user.id,
            crop_name="Tomato (Lot #1)",
            category="Vegetables",
            quantity=15.0,
            unit="quintal",
            quality="Grade A",
            expected_price=2300.0,
            minimum_price=2100.0,
            harvest_date="2026-11-20",
            description="Early harvest round red tomatoes, vacuum packed in 25kg crates.",
            location="Kolar APMC Yard, Karnataka",
            status="CLOSED",
            image_url="/images/tomato.jpg"
        )
        db.add(closed_listing)
        db.flush()

        accepted_bid = Bid(
            listing_id=closed_listing.id,
            buyer_id=buyer1.id if buyer1 else farmer_user.id,
            bid_amount=2300.0,
            requested_quantity=15.0,
            total_bid_amount=34500.0,
            delivery_requirements="Direct farm pickup by buyer transport",
            status="ACCEPTED"
        )
        db.add(accepted_bid)
        db.flush()

        tx = Transaction(
            listing_id=closed_listing.id,
            accepted_bid_id=accepted_bid.id,
            farmer_id=farmer_user.id,
            buyer_id=buyer1.id if buyer1 else farmer_user.id,
            quantity=15.0,
            agreed_price=2300.0,
            total_amount=34500.0,
            payment_status="Escrow Secured",
            transaction_status="Confirmed",
            receipt_number="REC-2026-TOM-881",
            notes="5% commitment penalty held in platform escrow pending OTP verification."
        )
        db.add(tx)
        db.flush()

    handover = db.query(HandoverProtection).filter(HandoverProtection.transaction_id == tx.id).first()
    if not handover:
        handover = HandoverProtection(
            transaction_id=tx.id,
            pickup_time="2026-11-30 14:00",
            grace_period_hours=24,
            deadline_time="2026-12-01 14:00",
            otp_code="582194",
            qr_token="HANDOVER-TX-1-DEMO",
            status="PENDING_PICKUP",
            penalty_deposit_amount=1725.0,
            backup_buyer_notified=False,
            notes="5% commitment deposit (₹1,725) locked. Buyer must present OTP '582194' at farm collection."
        )
        db.add(handover)

    # 6. Farmer Group & Collective Selling
    group = db.query(FarmerGroup).first()
    if not group:
        group = FarmerGroup(
            name="Kolar Tomato Farmers Producer Group",
            leader_id=farmer_user.id,
            registration_number="FPO-KA-KLR-2026-88",
            district="Kolar",
            state="Karnataka",
            bank_account_or_upi="fpo.kolar@sbi",
            total_members=12,
            description="Cooperative collective marketing pool ensuring volume bargaining and direct institutional sales."
        )
        db.add(group)
        db.flush()

        m1 = GroupMember(group_id=group.id, farmer_id=farmer_user.id, role="LEADER", farm_size_acres=5.5)
        db.add(m1)

        c1 = GroupContribution(
            group_id=group.id,
            farmer_id=farmer_user.id,
            crop_name="Tomato",
            quantity=25.0,
            unit="quintal",
            agreed_base_price=2200.0,
            payout_status="PENDING",
            settled_amount=0.0
        )
        db.add(c1)

    # 7. Transport Request, Offer & Delivery Tracking
    treq = db.query(TransportRequest).first()
    if not treq:
        treq = TransportRequest(
            requester_id=farmer_user.id,
            transaction_id=tx.id if tx else None,
            crop_name="Tomato",
            quantity=20.0,
            unit="quintal",
            pickup_location="Ravi Kumar Farm, Kolar Taluk",
            delivery_location="Koyambedu Wholesale Market, Chennai",
            distance_km=260.0,
            max_budget=7500.0,
            status="OFFER_ACCEPTED"
        )
        db.add(treq)
        db.flush()

        offer = TransportOffer(
            request_id=treq.id,
            provider_id=transport_user.id,
            quote_amount=6800.0,
            vehicle_type="Refrigerated Van 3-Ton",
            driver_name="Suresh Gowda",
            driver_phone="+91 98765 43210",
            estimated_pickup_time="2026-11-30 15:30",
            estimated_delivery_time="2026-11-30 22:00",
            status="ACCEPTED",
            remarks="Temperature controlled transit at 8°C with digital GPS logging"
        )
        db.add(offer)
        db.flush()

        tracking = DeliveryTracking(
            request_id=treq.id,
            current_stage="ON_ROUTE",
            current_location="Hoskote Toll Plaza, NH-75",
            driver_contact="+91 98765 43210",
            damage_reported=False
        )
        db.add(tracking)

    # 8. Certification Record
    cert = db.query(CertificationRecord).first()
    if not cert:
        cert = CertificationRecord(
            farmer_id=farmer_user.id,
            cert_name="NPOP National Organic Certification",
            cert_number="KSOCA/NPOP/2026/8912",
            issuing_agency="Karnataka State Organic Certification Agency (KSOCA)",
            issue_date="2026-01-15",
            valid_until="2027-01-14",
            document_url="/documents/ksoca_npop_cert.pdf",
            status="VERIFIED",
            admin_remarks="Physical inspection verified. APEDA Tracenet registry authenticated."
        )
        db.add(cert)

    # 9. Support Ticket
    ticket = db.query(SupportTicket).first()
    if not ticket:
        ticket = SupportTicket(
            user_id=farmer_user.id,
            ticket_number="TKT-GRIEVANCE-001",
            category="PAYMENT_DELAY",
            subject="Inquiry regarding 24-hour buyer handover OTP window",
            description="I have packaged the 20 quintals of Grade A tomatoes. Please confirm that the 5% buyer deposit will be released if the buyer delays beyond the grace deadline.",
            priority="HIGH",
            status="RESOLVED",
            admin_resolution="Confirmed. Under AgriConnect AI Buyer No-Show Protection, if the buyer fails to collect within the 24-hour grace window, your ₹2,400 deposit compensation is automatically credited and the listing is offered to backup bidders."
        )
        db.add(ticket)

if __name__ == "__main__":
    seed_database()
