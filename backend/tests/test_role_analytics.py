from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import create_access_token, get_password_hash
from app.db.database import Base, get_db
from app.main import fastapi_app
from app.models.models import (
    Bid,
    CropListing,
    DeliveryTracking,
    RewardsLedger,
    StorageBooking,
    StorageFacility,
    Transaction,
    TransportOffer,
    TransportRequest,
    User,
    WalletAccount,
)

# Isolated in-memory SQLite database so workspace agriconnect.db stays clean
engine = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base.metadata.create_all(bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


def _create_user_and_token(db, *, name: str, mobile: str, email: str, role: str):
    user = User(
        name=name,
        mobile=mobile,
        email=email,
        password_hash=get_password_hash("TestPass@123"),
        role=role,
        location="Bengaluru, Karnataka",
        is_verified=True,
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    token = create_access_token(subject=user.id, role=role)
    return user, {"Authorization": f"Bearer {token}"}


def test_analytics_rbac_and_data_isolation():
    fastapi_app.dependency_overrides[get_db] = override_get_db
    client = TestClient(fastapi_app)
    db = TestingSessionLocal()

    try:
        farmer, farmer_hdrs = _create_user_and_token(
            db, name="Test Farmer", mobile="9000000001", email="f@test.local", role="FARMER"
        )
        buyer, buyer_hdrs = _create_user_and_token(
            db, name="Test Buyer", mobile="9000000002", email="b@test.local", role="BUYER"
        )
        warehouse, warehouse_hdrs = _create_user_and_token(
            db, name="Test Warehouse", mobile="9000000003", email="w@test.local", role="STORAGE"
        )
        transport, transport_hdrs = _create_user_and_token(
            db, name="Test Transport", mobile="9000000004", email="t@test.local", role="TRANSPORT"
        )
        _, equip_hdrs = _create_user_and_token(
            db, name="Test Equip", mobile="9000000005", email="e@test.local", role="EQUIPMENT_OWNER"
        )
        _, admin_hdrs = _create_user_and_token(
            db, name="Test Admin", mobile="9000000006", email="a@test.local", role="ADMIN"
        )

        # Seed domain records tied strictly to those test users
        listing = CropListing(
            farmer_id=farmer.id,
            crop_name="Tomato",
            category="Vegetables",
            quantity=10.0,
            remaining_quantity=5.0,
            unit="quintal",
            expected_price=2400.0,
            minimum_price=2000.0,
            status="PARTIALLY_SOLD",
        )
        db.add(listing)
        db.flush()

        bid = Bid(
            listing_id=listing.id,
            buyer_id=buyer.id,
            bid_amount=2500.0,
            requested_quantity=5.0,
            total_bid_amount=12500.0,
            status="ACCEPTED",
        )
        db.add(bid)
        db.flush()

        tx = Transaction(
            listing_id=listing.id,
            accepted_bid_id=bid.id,
            farmer_id=farmer.id,
            buyer_id=buyer.id,
            quantity=5.0,
            unit="quintal",
            agreed_price=2500.0,
            total_amount=12500.0,
            payment_status="Paid",
            is_demo_payment=False,
            receipt_number="RCT-TEST-001",
            order_confirmation_status="CONFIRMED",
            delivery_status="DELIVERED",
        )
        db.add(tx)
        db.add(WalletAccount(buyer_id=buyer.id, balance=5000.0, currency="INR"))
        db.add(
            RewardsLedger(
                farmer_id=farmer.id,
                points=70,
                activity_type="LISTING_PUBLISHED",
                description="Test reward",
            )
        )

        facility = StorageFacility(
            provider_id=warehouse.id,
            name="Central Cold Hub",
            facility_type="Cold Storage",
            location="Mysuru",
            district="Mysuru",
            state="Karnataka",
            total_capacity_tonnes=200.0,
            available_capacity_tonnes=140.0,
            daily_rate_per_quintal=2.0,
        )
        db.add(facility)
        db.flush()
        db.add(
            StorageBooking(
                facility_id=facility.id,
                farmer_id=farmer.id,
                crop_name="Tomato",
                quantity_quintals=50.0,
                duration_days=10,
                total_estimated_cost=1000.0,
                status="ACTIVE",
            )
        )

        t_req = TransportRequest(
            requester_id=farmer.id,
            crop_name="Tomato",
            quantity=5.0,
            pickup_location="Mysuru",
            delivery_location="Bengaluru",
            distance_km=140.0,
            max_budget=5000.0,
            status="OFFER_ACCEPTED",
        )
        db.add(t_req)
        db.flush()
        db.add(
            TransportOffer(
                request_id=t_req.id,
                provider_id=transport.id,
                quote_amount=4200.0,
                vehicle_type="Refrigerated Van",
                status="ACCEPTED",
            )
        )
        db.add(
            DeliveryTracking(
                request_id=t_req.id,
                current_stage="DELIVERED",
                current_location="Bengaluru APMC",
                damage_reported=False,
            )
        )
        db.commit()

        endpoints = {
            "FARMER": "/api/analytics/farmer",
            "BUYER": "/api/analytics/buyer",
            "STORAGE": "/api/analytics/warehouse",
            "TRANSPORT": "/api/analytics/transport",
        }
        role_headers = {
            "FARMER": farmer_hdrs,
            "BUYER": buyer_hdrs,
            "STORAGE": warehouse_hdrs,
            "TRANSPORT": transport_hdrs,
            "EQUIPMENT_OWNER": equip_hdrs,
            "ADMIN": admin_hdrs,
        }

        # 1. Unauthenticated access must fail with 401
        for url in endpoints.values():
            res = client.get(url)
            assert res.status_code == 401, f"Expected 401 for unauthenticated {url}, got {res.status_code}"

        # 2. Strict single-role authorization matrix
        for caller_role, hdrs in role_headers.items():
            for target_role, url in endpoints.items():
                res = client.get(url, headers=hdrs)
                if caller_role == target_role:
                    assert res.status_code == 200, f"Expected 200 for {caller_role} on {url}, got {res.status_code}"
                    assert res.json()["role"] == target_role
                else:
                    assert res.status_code == 403, (
                        f"Expected 403 for {caller_role} accessing {url}, got {res.status_code}"
                    )

        # 3. Verify aggregated payloads match real records
        f_data = client.get("/api/analytics/farmer", headers=farmer_hdrs).json()
        assert f_data["summary"]["total_listings"] == 1
        assert f_data["summary"]["total_revenue"] == 12500.0
        assert f_data["summary"]["reward_points_balance"] == 70

        b_data = client.get("/api/analytics/buyer", headers=buyer_hdrs).json()
        assert b_data["summary"]["total_bids_placed"] == 1
        assert b_data["summary"]["win_rate_percent"] == 100.0
        assert b_data["summary"]["total_spend"] == 12500.0

        w_data = client.get("/api/analytics/warehouse", headers=warehouse_hdrs).json()
        assert w_data["summary"]["total_facilities"] == 1
        assert w_data["summary"]["occupied_capacity_tonnes"] == 60.0
        assert w_data["summary"]["utilization_percent"] == 30.0
        assert w_data["summary"]["estimated_revenue"] == 1000.0

        t_data = client.get("/api/analytics/transport", headers=transport_hdrs).json()
        assert t_data["summary"]["total_offers_submitted"] == 1
        assert t_data["summary"]["contracted_revenue"] == 4200.0
        assert t_data["summary"]["total_distance_km_contracted"] == 140.0
        assert t_data["summary"]["delivered_count"] == 1
    finally:
        db.close()
        fastapi_app.dependency_overrides.clear()
