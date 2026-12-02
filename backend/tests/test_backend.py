import json
import os
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import MagicMock, patch
import pytest
import uuid
from fastapi.testclient import TestClient
from app.main import fastapi_app, ensure_columns_exist
from app.db.database import SessionLocal, Base, engine

Base.metadata.create_all(bind=engine)
ensure_columns_exist()
from app.core.security import get_password_hash
from app.models.models import (
    AIUsageRecord, AdminInvite, AdminProfile, Bid, CropListing,
    RewardsLedger, StorageProfile, Transaction, TransportProfile, User, WalletAccount
)
from app.services.bidding_service import BiddingService
from app.services.rewards_service import RewardsService
from app.services.wallet_service import WalletService
from app.services.protection_service import ProtectionService
from app.services.group_service import GroupSellingService

client = TestClient(fastapi_app)

# Global test state to share dynamic registered entities across tests
test_state = {}

def test_health_check():
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"

def test_user_registration_five_roles():
    uid = uuid.uuid4().hex[:6]
    f_mobile = f"91{uuid.uuid4().int % 100000000:08d}"
    b_mobile = f"92{uuid.uuid4().int % 100000000:08d}"
    t_mobile = f"93{uuid.uuid4().int % 100000000:08d}"
    s_mobile = f"94{uuid.uuid4().int % 100000000:08d}"
    a_mobile = f"95{uuid.uuid4().int % 100000000:08d}"

    # 1. Register Farmer
    f_res = client.post("/api/auth/register", json={
        "name": "Basavaraj Patil",
        "mobile": f_mobile,
        "email": f"basavaraj_{uid}@kisan.in",
        "password": "SecurePassword123",
        "role": "FARMER",
        "location": "Dharwad, Karnataka",
        "preferred_language": "kn",
        "farm_size_acres": 6.5,
        "primary_crops": "Cotton, Maize, Chilli",
        "upi_id": "basavaraj@oksbi"
    })
    assert f_res.status_code == 200
    f_data = f_res.json()
    assert f_data["role"] == "FARMER"
    assert "access_token" in f_data
    test_state["farmer_token"] = f_data["access_token"]
    test_state["farmer_id"] = f_data["user_id"]
    test_state["farmer_mobile"] = f_mobile

    # 2. Register Buyer
    b_res = client.post("/api/auth/register", json={
        "name": "Karnataka Agro Mart",
        "mobile": b_mobile,
        "email": f"procurement_{uid}@karnatakaagromart.com",
        "password": "SecurePassword123",
        "role": "BUYER",
        "location": "Hubballi, Karnataka",
        "preferred_language": "en",
        "business_name": "Karnataka Agro Mart Pvt Ltd",
        "gst_number": "29AABCU9603R1ZM",
        "business_type": "Wholesaler"
    })
    assert b_res.status_code == 200
    b_data = b_res.json()
    assert b_data["role"] == "BUYER"
    test_state["buyer_token"] = b_data["access_token"]
    test_state["buyer_id"] = b_data["user_id"]
    test_state["buyer_email"] = f"procurement_{uid}@karnatakaagromart.com"

    # 3. Register Transport Provider
    t_res = client.post("/api/auth/register", json={
        "name": "Anand Express Logistics",
        "mobile": t_mobile,
        "email": f"dispatch_{uid}@anandlogistics.in",
        "password": "SecurePassword123",
        "role": "TRANSPORT",
        "location": "Belagavi, Karnataka",
        "company_name": "Anand Express Logistics",
        "vehicle_type": "Commercial 10-Ton Truck",
        "vehicle_number": "KA-22-B-5678"
    })
    assert t_res.status_code == 200
    t_data = t_res.json()
    assert t_data["role"] == "TRANSPORT"
    test_state["transport_token"] = t_data["access_token"]
    test_state["transport_id"] = t_data["user_id"]

    # 4. Register Storage Provider
    s_res = client.post("/api/auth/register", json={
        "name": "Hubballi Cold Chain Hub",
        "mobile": s_mobile,
        "email": f"manager_{uid}@hubballicoldstorage.com",
        "password": "SecurePassword123",
        "role": "STORAGE",
        "location": "Hubballi, Karnataka",
        "facility_name": "Hubballi Integrated Cold Storage Hub",
        "warehouse_type": "Temperature-Controlled Cold Storage",
        "total_capacity_tonnes": 800.0
    })
    assert s_res.status_code == 200
    s_data = s_res.json()
    assert s_data["role"] == "STORAGE"
    test_state["storage_token"] = s_data["access_token"]
    test_state["storage_id"] = s_data["user_id"]

    # Verify commercial roles (Buyer, Transport, Storage) are NOT auto-verified on registration
    t_me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {test_state['transport_token']}"}).json()
    assert t_me["transport_profile"]["verification_status"] == "PENDING"
    assert t_me["transport_profile"]["is_verified"] is False
    s_me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {test_state['storage_token']}"}).json()
    assert s_me["storage_profile"]["verification_status"] == "PENDING"
    assert s_me["storage_profile"]["is_verified"] is False

    # 5. SECURITY CHECK: Public self-registration as ADMIN without invite MUST fail (403 Forbidden)
    blocked_a_res = client.post("/api/auth/register", json={
        "name": "Unauthorized Admin",
        "mobile": a_mobile,
        "email": f"admin_{uid}@agriconnect.org",
        "password": "SecurePassword123",
        "role": "ADMIN",
        "location": "Bengaluru, Karnataka"
    })
    assert blocked_a_res.status_code == 403

    # Bootstrap an authorized Super Administrator in DB, issue single-use AdminInvite, then register invited Admin
    sup_mobile = f"90{uuid.uuid4().int % 100000000:08d}"
    sup_email = f"super_{uid}@agriconnect.org"
    db = SessionLocal()
    try:
        sup_user = User(
            name="Super Admin",
            email=sup_email,
            mobile=sup_mobile,
            password_hash=get_password_hash("SuperSecret123"),
            role="ADMIN",
            preferred_language="en",
            location="Bengaluru",
            is_verified=True,
            is_active=True,
            is_super_admin=True
        )
        db.add(sup_user)
        db.commit()
    finally:
        db.close()

    sup_login = client.post("/api/auth/login", json={"mobile_or_email": sup_email, "password": "SuperSecret123"})
    assert sup_login.status_code == 200
    test_state["super_admin_token"] = sup_login.json()["access_token"]

    inv_res = client.post(
        "/api/admin/invites",
        json={"email": f"admin_{uid}@agriconnect.org", "name": "System Administrator", "department": "Compliance"},
        headers={"Authorization": f"Bearer {test_state['super_admin_token']}"}
    )
    assert inv_res.status_code == 200
    invite_token = inv_res.json()["invite_token"]

    a_res = client.post("/api/auth/register", json={
        "name": "System Administrator",
        "mobile": a_mobile,
        "email": f"admin_{uid}@agriconnect.org",
        "password": "SecurePassword123",
        "role": "ADMIN",
        "admin_invite_token": invite_token,
        "location": "Bengaluru, Karnataka"
    })
    assert a_res.status_code == 200
    a_data = a_res.json()
    assert a_data["role"] == "ADMIN"
    test_state["admin_token"] = a_data["access_token"]
    test_state["admin_id"] = a_data["user_id"]

def test_user_login():
    # Login as Farmer with mobile
    resp = client.post("/api/auth/login", json={
        "mobile_or_email": test_state["farmer_mobile"],
        "password": "SecurePassword123"
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["role"] == "FARMER"
    assert data["name"] == "Basavaraj Patil"

    # Login as Buyer with email
    resp_buyer = client.post("/api/auth/login", json={
        "mobile_or_email": test_state["buyer_email"],
        "password": "SecurePassword123"
    })
    assert resp_buyer.status_code == 200
    assert resp_buyer.json()["role"] == "BUYER"

def test_farmer_creates_crop_listing():
    headers = {"Authorization": f"Bearer {test_state['farmer_token']}"}
    create_resp = client.post("/api/listings", json={
        "crop_name": "Organic Red Chilli",
        "category": "Spices",
        "quantity": 15.0,
        "unit": "quintal",
        "quality": "Grade A",
        "expected_price": 18500.0,
        "minimum_price": 17000.0,
        "harvest_date": "2026-11-28",
        "description": "Export quality Byadgi red chilli harvested under organic protocol.",
        "location": "Byadgi APMC Yard, Haveri, Karnataka"
    }, headers=headers)
    assert create_resp.status_code == 200
    listing = create_resp.json()
    assert listing["crop_name"] == "Organic Red Chilli"
    assert listing["expected_price"] == 18500.0
    assert listing["status"] == "OPEN"
    test_state["listing_id"] = listing["id"]

def test_bidding_and_validation_rules():
    db = SessionLocal()
    try:
        farmer = db.query(User).filter(User.id == test_state["farmer_id"]).first()
        buyer = db.query(User).filter(User.id == test_state["buyer_id"]).first()
        listing = db.query(CropListing).filter(CropListing.id == test_state["listing_id"]).first()

        from app.schemas.schemas import BidCreate

        # 1. Farmer cannot bid on their own crop listing
        with pytest.raises(Exception) as exc1:
            BiddingService.place_bid(db, farmer, BidCreate(listing_id=listing.id, bid_amount=19000.0))
        assert "cannot place bids on their own" in str(exc1.value.detail).lower()

        # 2. Buyer cannot bid lower than floor minimum price (min is 17000)
        with pytest.raises(Exception) as exc2:
            BiddingService.place_bid(db, buyer, BidCreate(listing_id=listing.id, bid_amount=16500.0))
        assert "minimum acceptable price" in str(exc2.value.detail).lower()

        # 3. Buyer places valid initial bid of 18,600
        bid1 = BiddingService.place_bid(db, buyer, BidCreate(listing_id=listing.id, bid_amount=18600.0))
        assert bid1.bid_amount == 18600.0
        test_state["bid_id"] = bid1.id

        # 4. Next bid must strictly exceed 18,600
        with pytest.raises(Exception) as exc3:
            BiddingService.place_bid(db, buyer, BidCreate(listing_id=listing.id, bid_amount=18600.0))
        assert "strictly higher" in str(exc3.value.detail).lower()

    finally:
        db.close()

def test_buyer_wallet_and_deposit():
    headers = {"Authorization": f"Bearer {test_state['buyer_token']}"}

    # Check initial wallet created upon registration
    w_resp = client.get("/api/wallet", headers=headers)
    assert w_resp.status_code == 200
    initial_balance = w_resp.json()["balance"]

    # Deposit ₹25,000 via trading wallet
    dep_resp = client.post("/api/wallet/deposit", json={
        "amount": 25000.0,
        "payment_method": "Instant UPI Gateway"
    }, headers=headers)
    assert dep_resp.status_code == 200
    assert dep_resp.json()["amount"] == 25000.0

    # Verify updated balance
    w_resp_after = client.get("/api/wallet", headers=headers)
    assert w_resp_after.json()["balance"] == initial_balance + 25000.0

def test_accept_bid_and_handover_protection():
    # Farmer accepts the buyer's bid
    f_headers = {"Authorization": f"Bearer {test_state['farmer_token']}"}
    accept_resp = client.post(
        f"/api/bids/{test_state['bid_id']}/accept",
        json={"bid_id": test_state["bid_id"], "notes": "Agreed for farm pickup"},
        headers=f_headers
    )
    assert accept_resp.status_code == 200
    tx_data = accept_resp.json()
    assert tx_data["accepted_bid_id"] == test_state["bid_id"]
    test_state["transaction_id"] = tx_data["id"]

    # Verify handover protection OTP generation
    db = SessionLocal()
    try:
        handover = ProtectionService.get_or_create_handover(db, tx_data["id"])
        assert handover is not None
        assert len(handover.otp_code) == 6
        assert handover.penalty_deposit_amount > 0

        # Farmer verifies handover OTP
        verified_handover = ProtectionService.verify_handover_otp(
            db, tx_data["id"], handover.otp_code, test_state["farmer_id"]
        )
        assert verified_handover.status == "VERIFIED_COMPLETED"
    finally:
        db.close()

def test_market_recommendation_and_advisory():
    resp = client.post("/api/market-prices/recommend", json={
        "crop_name": "Tomato",
        "quantity": 25.0,
        "farmer_location": "Dharwad, Karnataka",
        "estimated_distance_km": 50.0,
        "transport_rate_per_km_quintal": 2.0,
        "other_costs": 500.0
    })
    assert resp.status_code == 200
    data = resp.json()
    assert "recommended_market" in data
    assert data["estimated_transport_cost"] == 2500.0  # 50 * 2.0 * 25
    assert data["other_costs"] == 500.0
    assert data["estimated_net_amount"] == data["gross_amount"] - 3000.0

def test_multilingual_ai_assistant():
    # When Ollama is offline / not running on closed port, endpoint MUST return explicit unavailable error (no fake answers)
    with patch.dict(os.environ, {"OLLAMA_BASE_URL": "http://127.0.0.1:19999"}):
        offline_resp = client.post("/api/ai/chat", json={"message": "ಮಾರುಕಟ್ಟೆಯಲ್ಲಿ ಟೊಮೆಟೊ ದರ ಎಷ್ಟು?", "language": "kn"})
        assert offline_resp.status_code == 200
        data = offline_resp.json()
        assert data["status"] == "ERROR"
        assert "Local AI service is unavailable" in data["reply"]

    # With a local HTTP Ollama server responding over localhost TCP
    import threading
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    class _MockOllamaHandler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            pass

        def do_GET(self):
            if self.path == "/api/tags":
                body = json.dumps({"models": [{"name": "qwen2.5:3b"}]}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(body)
            else:
                self.send_response(404)
                self.end_headers()

        def do_POST(self):
            length = int(self.headers.get("Content-Length", "0"))
            req_body = json.loads(self.rfile.read(length).decode("utf-8"))
            msgs = req_body.get("messages", [])
            last_content = msgs[-1].get("content", "") if msgs else ""
            if "ಟೊಮೆಟೊ" in last_content:
                reply_txt = "ನಮಸ್ಕಾರ! ಅಗ್ರಿಕನೆಕ್ಟ್ ಸ್ಥಳೀಯ AI ಮೂಲಕ ಟೊಮೆಟೊ ಪಟ್ಟಿಗಳು ಮತ್ತು ಬಿಡ್‌ಗಳನ್ನು ಪರಿಶೀಲಿಸಬಹುದು."
            elif "टमाटर" in last_content:
                reply_txt = "नमस्ते! एग्रीकनेक्ट लोकल AI आपकी टमाटर फसल लिस्टिंग में सहायता कर सकता है।"
            else:
                reply_txt = "Hello! I am AgriConnect Local AI running on Ollama."
            self.send_response(200)
            self.send_header("Content-Type", "application/x-ndjson")
            self.end_headers()
            self.wfile.write((json.dumps({"message": {"role": "assistant", "content": reply_txt}, "done": True, "prompt_eval_count": 12, "eval_count": 18}) + "\n").encode())

    server = ThreadingHTTPServer(("127.0.0.1", 0), _MockOllamaHandler)
    port = server.server_address[1]
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    try:
        with patch.dict(os.environ, {"OLLAMA_BASE_URL": f"http://127.0.0.1:{port}", "OLLAMA_MODEL": "qwen2.5:3b"}):
            kn_resp = client.post("/api/ai/chat", json={"message": "ಮಾರುಕಟ್ಟೆಯಲ್ಲಿ ಟೊಮೆಟೊ ದರ ಎಷ್ಟು?", "language": "kn"})
            assert kn_resp.status_code == 200
            assert kn_resp.json()["status"] == "COMPLETED"
            assert "ಟೊಮೆಟೊ" in kn_resp.json()["reply"]

            hi_resp = client.post("/api/ai/chat", json={"message": "टमाटर का न्यूनतम समर्थन मूल्य क्या है?", "language": "hi"})
            assert hi_resp.status_code == 200
            assert hi_resp.json()["status"] == "COMPLETED"
            assert len(hi_resp.json()["reply"]) > 10
    finally:
        server.shutdown()
        server.server_close()

def test_farmer_group_workflow():
    f_headers = {"Authorization": f"Bearer {test_state['farmer_token']}"}

    # 1. Register a new real-time Farmer Producer Group
    grp_resp = client.post("/api/farmer-groups", json={
        "name": "North Karnataka Organic Spices Collective",
        "registration_number": "FPO-KA-NK-2026",
        "district": "Dharwad",
        "state": "Karnataka",
        "bank_account_or_upi": "spices.fpo@sbi",
        "description": "Collective export bargaining group for chili and turmeric farmers."
    }, headers=f_headers)
    assert grp_resp.status_code == 200
    grp = grp_resp.json()
    assert grp["name"] == "North Karnataka Organic Spices Collective"

    # 2. Add member contribution
    contrib_resp = client.post(f"/api/farmer-groups/{grp['id']}/contribute", json={
        "group_id": grp["id"],
        "crop_name": "Byadgi Chilli",
        "quantity": 20.0,
        "unit": "quintal",
        "agreed_base_price": 18000.0
    }, headers=f_headers)
    assert contrib_resp.status_code == 200
    assert contrib_resp.json()["quantity"] == 20.0

    # 3. Settle collective revenue
    db = SessionLocal()
    try:
        settled = GroupSellingService.settle_group_revenue(db, grp["id"], 380000.0)
        assert len(settled) >= 1
        assert settled[0].payout_status == "SETTLED"
        assert settled[0].settled_amount == 380000.0
    finally:
        db.close()

def test_transport_and_storage_workflows():
    f_headers = {"Authorization": f"Bearer {test_state['farmer_token']}"}
    t_headers = {"Authorization": f"Bearer {test_state['transport_token']}"}
    s_headers = {"Authorization": f"Bearer {test_state['storage_token']}"}

    # 1. Farmer creates a transport load request
    t_req = client.post("/api/transport/requests", json={
        "crop_name": "Byadgi Chilli",
        "quantity": 20.0,
        "unit": "quintal",
        "pickup_location": "Dharwad Farm Gate",
        "delivery_location": "Hubballi Processing Mandi",
        "distance_km": 35.0,
        "max_budget": 3500.0
    }, headers=f_headers)
    assert t_req.status_code == 200
    req_data = t_req.json()

    # 2. Transporter submits a competitive quote
    quote_resp = client.post("/api/transport/offers", json={
        "request_id": req_data["id"],
        "quote_amount": 3200.0,
        "vehicle_type": "Commercial 10-Ton Truck",
        "driver_name": "Anand Patil",
        "driver_phone": "9333344444",
        "estimated_pickup_time": "2026-11-30 14:00",
        "estimated_delivery_time": "2026-11-30 18:00",
        "remarks": "Fully covered with tarpaulin and strapping."
    }, headers=t_headers)
    assert quote_resp.status_code == 200
    assert quote_resp.json()["quote_amount"] == 3200.0

    # 3. Farmer books cold storage capacity
    facilities_resp = client.get("/api/storage/facilities")
    assert facilities_resp.status_code == 200
    facilities = facilities_resp.json()
    assert len(facilities) >= 1
    target_facility_id = facilities[0]["id"]

    s_book = client.post("/api/storage/bookings", json={
        "facility_id": target_facility_id,
        "crop_name": "Dry Chilli Pods",
        "quantity_quintals": 15.0,
        "start_date": "2026-12-01",
        "duration_days": 30
    }, headers=f_headers)
    assert s_book.status_code == 200
    assert s_book.json()["quantity_quintals"] == 15.0

def test_support_grievance_and_resolution():
    f_headers = {"Authorization": f"Bearer {test_state['farmer_token']}"}
    a_headers = {"Authorization": f"Bearer {test_state['admin_token']}"}

    # 1. Farmer files grievance ticket
    tkt_resp = client.post("/api/support/tickets", json={
        "category": "PAYMENT_DELAY",
        "subject": "Escrow Payout Verification",
        "description": "Produce handover was completed; please confirm bank account disbursement.",
        "priority": "HIGH"
    }, headers=f_headers)
    assert tkt_resp.status_code == 200
    ticket = tkt_resp.json()
    assert ticket["status"] == "OPEN"

    # 2. Admin resolves grievance ticket
    res_resp = client.post(f"/api/support/tickets/{ticket['id']}/resolve", json={
        "status": "RESOLVED",
        "admin_resolution": "Escrow transaction verified. Funds disbursed to farmer UPI ID."
    }, headers=a_headers)
    assert res_resp.status_code == 200
    assert res_resp.json()["status"] == "RESOLVED"

def test_farmer_personal_data_export():
    f_headers = {"Authorization": f"Bearer {test_state['farmer_token']}"}

    # JSON export
    j_resp = client.get("/api/export/farmer/json", headers=f_headers)
    assert j_resp.status_code == 200
    j_data = j_resp.json()
    assert j_data["farmer_profile"]["name"] == "Basavaraj Patil"
    assert "listings_history" in j_data

    # CSV export
    c_resp = client.get("/api/export/farmer/csv", headers=f_headers)
    assert c_resp.status_code == 200
    assert "Receipt Number,Quantity" in c_resp.text

def test_voice_profile_builder_conversational_farmer():
    # 1. First prompt
    res1 = client.post("/api/ai/profile-builder", json={
        "role": "FARMER",
        "current_profile": {},
        "user_input": "My name is Ramesh Gowda",
        "language": "en",
        "last_question_field": "name"
    })
    assert res1.status_code == 200
    data1 = res1.json()
    assert data1["updated_profile"]["name"] == "Ramesh Gowda"
    assert data1["progress_percentage"] > 0
    assert "village" in data1["missing_fields"]

    # 2. Location prompt
    res2 = client.post("/api/ai/profile-builder", json={
        "role": "FARMER",
        "current_profile": data1["updated_profile"],
        "user_input": "I am from Hunsur village in Mysuru, Karnataka",
        "language": "en",
        "last_question_field": "village"
    })
    assert res2.status_code == 200
    data2 = res2.json()
    assert "Hunsur" in data2["updated_profile"]["village"]

    # 3. Land & Irrigation
    res3 = client.post("/api/ai/profile-builder", json={
        "role": "FARMER",
        "current_profile": data2["updated_profile"],
        "user_input": "Five acres with drip irrigation",
        "language": "en",
        "last_question_field": "farm_size_acres"
    })
    assert res3.status_code == 200
    data3 = res3.json()
    assert data3["updated_profile"]["farm_size_acres"] == 5.0
    assert data3["updated_profile"]["irrigation_type"] == "Drip"

def test_voice_profile_builder_buyer():
    res = client.post("/api/ai/profile-builder", json={
        "role": "BUYER",
        "current_profile": {},
        "user_input": "My business name is Apex Mandi Corporation",
        "language": "en",
        "last_question_field": "business_name"
    })
    assert res.status_code == 200
    data = res.json()
    assert "Apex Mandi" in data["updated_profile"]["business_name"]
    assert "business_type" in data["missing_fields"]

def test_farmer_registration_with_all_new_fields_and_update():
    s_uid = uuid.uuid4().hex[:6]
    s_mobile = f"98{uuid.uuid4().int % 100000000:08d}"
    reg_res = client.post("/api/auth/register", json={
        "name": "Suresh Chandra",
        "mobile": s_mobile,
        "email": f"suresh_{s_uid}@kisan.in",
        "password": "Password123",
        "role": "FARMER",
        "location": "Mandya, Karnataka",
        "preferred_language": "kn",
        "farm_size_acres": 8.0,
        "land_unit": "acres",
        "farm_name": "Chandra Organic Farms",
        "village": "Maddur",
        "district": "Mandya",
        "state": "Karnataka",
        "irrigation_type": "Canal",
        "farming_method": "Natural / Organic",
        "primary_crops": "Sugarcane, Paddy",
        "crop_varieties": "Co 86032, Jaya",
        "farming_experience_years": 15,
        "upi_id": "suresh@upi"
    })
    assert reg_res.status_code == 200
    token = reg_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Fetch profile to verify all fields are saved
    me_res = client.get("/api/auth/me", headers=headers)
    assert me_res.status_code == 200
    me_data = me_res.json()
    fp = me_data["farmer_profile"]
    assert fp["village"] == "Maddur"
    assert fp["district"] == "Mandya"
    assert fp["state"] == "Karnataka"
    assert fp["farm_name"] == "Chandra Organic Farms"
    assert fp["irrigation_type"] == "Canal"
    assert fp["farming_method"] == "Natural / Organic"
    assert fp["farming_experience_years"] == 15

    # Update profile using PUT /api/auth/me
    upd_res = client.put("/api/auth/me", json={
        "farming_experience_years": 16,
        "farm_size_acres": 10.0,
        "irrigation_type": "Drip"
    }, headers=headers)
    assert upd_res.status_code == 200
    upd_data = upd_res.json()
    assert upd_data["farmer_profile"]["farming_experience_years"] == 16
    assert upd_data["farmer_profile"]["farm_size_acres"] == 10.0
    assert upd_data["farmer_profile"]["irrigation_type"] == "Drip"
    # Verify unchanged existing valid data is preserved
    assert upd_data["farmer_profile"]["village"] == "Maddur"
    assert upd_data["farmer_profile"]["farm_name"] == "Chandra Organic Farms"

def test_voice_profile_compound_corrections_no_fabrication_and_validation():
    # Compound sentence at name step must cleanly split name and location
    r1 = client.post("/api/ai/profile-builder", json={
        "role": "FARMER",
        "current_profile": {},
        "user_input": "My name is Somanna and I am from Maddur, Mandya",
        "language": "en",
        "last_question_field": "name"
    })
    assert r1.status_code == 200
    p1 = r1.json()["updated_profile"]
    assert p1["name"] == "Somanna"
    assert p1["village"] == "Maddur"
    assert p1["district"] == "Mandya"
    # Verify state is NOT fabricated when not mentioned
    assert "state" not in p1

    # Invalid negative acres must fail validation cleanly
    r2 = client.post("/api/ai/profile-builder", json={
        "role": "FARMER",
        "current_profile": p1,
        "user_input": "-5 acres",
        "language": "en",
        "last_question_field": "farm_size_acres"
    })
    assert r2.status_code == 200
    assert r2.json()["validation_warning"] is not None
    assert "farm_size_acres" not in r2.json()["updated_profile"]

    # Voice correction while asked a different field must update targeted field only
    r3 = client.post("/api/ai/profile-builder", json={
        "role": "FARMER",
        "current_profile": p1,
        "user_input": "Actually change my village to Hunsur",
        "language": "en",
        "last_question_field": "irrigation_type"
    })
    assert r3.status_code == 200
    p3 = r3.json()["updated_profile"]
    assert p3["village"] == "Hunsur"
    assert "irrigation_type" not in p3

    # Multilingual Kannada extraction
    r_kn = client.post("/api/ai/profile-builder", json={
        "role": "FARMER",
        "current_profile": {},
        "user_input": "ನನ್ನ ಹೆಸರು ರಮೇಶ್ ಗೌಡ",
        "language": "kn",
        "last_question_field": "name"
    })
    assert r_kn.status_code == 200
    assert r_kn.json()["detected_language"] == "kn"
    assert r_kn.json()["updated_profile"]["name"] == "ರಮೇಶ್ ಗೌಡ"

def test_buyer_registration_not_auto_verified_and_dashboards():
    b_uid = uuid.uuid4().hex[:6]
    b_mobile = f"97{uuid.uuid4().int % 100000000:08d}"
    b_res = client.post("/api/auth/register", json={
        "name": "Meera Nair",
        "mobile": b_mobile,
        "email": f"meera_{b_uid}@mandibuyers.in",
        "password": "Password123",
        "role": "BUYER",
        "location": "Bengaluru",
        "business_name": "Nair Agro Exports",
        "representative_name": "Meera Nair",
        "business_type": "Exporter",
        "business_location": "APMC Yard, Yeshwanthpur",
        "preferred_crops": "Tomato, Red Onion",
        "required_quantities": "100 quintals weekly",
        "purchasing_capacity": "15 Lakhs monthly",
        "delivery_locations": "Bengaluru, Mysuru"
    })
    assert b_res.status_code == 200
    b_headers = {"Authorization": f"Bearer {b_res.json()['access_token']}"}

    # Verify buyer profile fields persisted AND NOT auto-verified
    me_b = client.get("/api/auth/me", headers=b_headers)
    assert me_b.status_code == 200
    bp = me_b.json()["buyer_profile"]
    assert bp["business_name"] == "Nair Agro Exports"
    assert bp["preferred_crops"] == "Tomato, Red Onion"
    assert bp["verification_status"] == "PENDING"

    # Security: attempting to inject verification_status via voice builder must be stripped
    sec_res = client.post("/api/ai/profile-builder", json={
        "role": "BUYER",
        "current_profile": {"verification_status": "VERIFIED", "business_name": "Nair Agro Exports"},
        "user_input": "Exporter",
        "language": "en",
        "last_question_field": "business_type"
    })
    assert sec_res.status_code == 200
    assert "verification_status" not in sec_res.json()["updated_profile"]

    # Check Farmer & Buyer dashboards
    f_headers = {"Authorization": f"Bearer {test_state['farmer_token']}"}
    fd_res = client.get("/api/farmers/dashboard", headers=f_headers)
    assert fd_res.status_code == 200
    assert "farmer" in fd_res.json()

    bd_res = client.get("/api/buyers/dashboard", headers=b_headers)
    assert bd_res.status_code == 200
    assert bd_res.json()["buyer"]["preferred_crops"] == "Tomato, Red Onion"
    assert bd_res.json()["buyer"]["verification_status"] == "PENDING"

def test_existing_profile_intent_chatbot_and_draft_persistence():
    f_headers = {"Authorization": f"Bearer {test_state['farmer_token']}"}

    # 1. Existing AI chat intent detection
    chat_res = client.post("/api/ai/chat", json={
        "message": "I want to update my profile using voice",
        "language": "en"
    }, headers=f_headers)
    assert chat_res.status_code == 200
    assert chat_res.json()["intent"] == "PROFILE_BUILDER"

    # 2. Existing profile greeting asks create vs update intent cleanly
    greet_res = client.post("/api/ai/profile-builder", json={
        "role": "FARMER",
        "current_profile": {"name": "Basavaraj Patil", "farm_size_acres": 6.5},
        "user_input": "",
        "language": "en",
        "is_existing_profile": True,
        "mode": "ask_intent"
    })
    assert greet_res.status_code == 200
    assert greet_res.json()["next_field"] == "intent_choice"
    assert greet_res.json()["mode"] == "ask_intent"

    # 3. ProfileDraft save, retrieve, and discard (unconfirmed draft isolation)
    draft_put = client.put("/api/ai/profile-draft", json={
        "role": "FARMER",
        "draft_data": {"name": "Basavaraj Patil", "village": "Kundgol"},
        "conversation": [{"sender": "user", "text": "My village is Kundgol"}]
    }, headers=f_headers)
    assert draft_put.status_code == 200
    assert draft_put.json()["status"] == "DRAFT"

    draft_get = client.get("/api/ai/profile-draft", headers=f_headers)
    assert draft_get.status_code == 200
    assert draft_get.json()["draft_data"]["village"] == "Kundgol"

    # Live FarmerProfile MUST NOT have been modified by unconfirmed draft!
    me_check = client.get("/api/auth/me", headers=f_headers)
    assert me_check.json()["farmer_profile"]["village"] != "Kundgol"

    draft_del = client.delete("/api/ai/profile-draft", headers=f_headers)
    assert draft_del.status_code == 200

    # Verify draft is cleared
    draft_after = client.get("/api/ai/profile-draft", headers=f_headers)
    assert draft_after.status_code == 404


# ==============================================================================
# MODULE 1-6 UPGRADE VERIFICATION TESTS
# ==============================================================================

def test_module1_ollama_conversations_streaming_tools_and_offline():
    import threading
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    f_headers = {"Authorization": f"Bearer {test_state['farmer_token']}"}
    b_headers = {"Authorization": f"Bearer {test_state['buyer_token']}"}

    # 1. When Ollama is stopped (unreachable port): health shows ollama_offline & chat refuses fake replies
    with patch.dict(os.environ, {"OLLAMA_BASE_URL": "http://127.0.0.1:19998", "OLLAMA_MODEL": "qwen2.5:3b"}):
        h_off = client.get("/api/ai/health")
        assert h_off.status_code == 200
        assert h_off.json()["status"] == "ollama_offline"
        assert h_off.json()["healthy"] is False
        assert "Local AI service is unavailable" in h_off.json()["message"]

        chat_off = client.post("/api/ai/chat", json={"message": "Hello Ollama", "language": "en"}, headers=f_headers)
        assert chat_off.status_code == 200
        assert chat_off.json()["status"] == "ERROR"
        assert "Local AI service is unavailable" in chat_off.json()["reply"]

    # 2. Spin up local ephemeral Ollama HTTP server supporting /api/tags + /api/chat tool-calls + NDJSON streaming
    captured_requests = []
    server_models = ["qwen2.5:3b"]

    class _LocalOllamaStub(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            pass

        def do_GET(self):
            if self.path == "/api/tags":
                payload = {"models": [{"name": m} for m in server_models]}
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps(payload).encode())
            else:
                self.send_response(404)
                self.end_headers()

        def do_POST(self):
            length = int(self.headers.get("Content-Length", "0"))
            req = json.loads(self.rfile.read(length).decode("utf-8"))
            captured_requests.append(req)
            msgs = req.get("messages", [])
            last_msg = msgs[-1] if msgs else {}
            user_text = (last_msg.get("content") or "").lower()

            self.send_response(200)
            self.send_header("Content-Type", "application/x-ndjson")
            self.end_headers()

            # Trigger real DB tool calls on farmer/buyer data questions before final narration
            if last_msg.get("role") == "user" and "my crop listings" in user_text:
                tc = {"function": {"name": "get_crop_listings", "arguments": {"only_my_listings": True, "status": "ALL"}}}
                self.wfile.write((json.dumps({"message": {"role": "assistant", "content": "", "tool_calls": [tc]}, "done": True}) + "\n").encode())
                return
            if last_msg.get("role") == "user" and "highest bid" in user_text:
                tc = {"function": {"name": "get_farmer_highest_bids", "arguments": {}}}
                self.wfile.write((json.dumps({"message": {"role": "assistant", "content": "", "tool_calls": [tc]}, "done": True}) + "\n").encode())
                return
            if last_msg.get("role") == "user" and "available tomato listings" in user_text:
                tc = {"function": {"name": "get_crop_listings", "arguments": {"crop_name": "Tomato", "status": "ALL"}}}
                self.wfile.write((json.dumps({"message": {"role": "assistant", "content": "", "tool_calls": [tc]}, "done": True}) + "\n").encode())
                return

            if last_msg.get("role") == "tool":
                tool_data = json.loads(last_msg.get("content") or "{}")
                if "listings" in tool_data:
                    names = [l["crop_name"] for l in tool_data["listings"]]
                    final_txt = f"Verified DB Listings found ({len(names)}): {', '.join(names) or 'none'}."
                elif "bids" in tool_data:
                    bids = tool_data["bids"]
                    top = f"₹{bids[0]['bid_amount_per_unit']}" if bids else "none"
                    final_txt = f"Verified DB Bids found ({len(bids)}), top offer: {top}."
                else:
                    final_txt = "Database tool executed."
            else:
                # Stream two chunks to verify true streaming
                self.wfile.write((json.dumps({"message": {"role": "assistant", "content": "Hello from local "}, "done": False}) + "\n").encode())
                self.wfile.flush()
                final_txt = f"Ollama qwen2.5:3b! Turns in context: {len(msgs)}."

            self.wfile.write((json.dumps({"message": {"role": "assistant", "content": final_txt}, "done": True, "prompt_eval_count": 20, "eval_count": 15}) + "\n").encode())

    server = ThreadingHTTPServer(("127.0.0.1", 0), _LocalOllamaStub)
    port = server.server_address[1]
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    try:
        with patch.dict(os.environ, {"OLLAMA_BASE_URL": f"http://127.0.0.1:{port}", "OLLAMA_MODEL": "qwen2.5:3b"}):
            # Health & model checks
            h_ok = client.get("/api/ai/health")
            assert h_ok.status_code == 200
            assert h_ok.json()["status"] == "connected"
            assert h_ok.json()["model_installed"] is True

            m_ok = client.get("/api/ai/models")
            assert m_ok.status_code == 200
            assert "qwen2.5:3b" in m_ok.json()["models"]

            # Missing model detection check
            server_models[:] = ["llama3.2:1b"]
            h_miss = client.get("/api/ai/health")
            assert h_miss.json()["status"] == "model_unavailable"
            assert h_miss.json()["model_installed"] is False
            server_models[:] = ["qwen2.5:3b"]

            # Conversation creation, streaming, multi-turn, clear, regenerate, delete
            conv_res = client.post("/api/ai/conversations", json={"title": "Farmer Ollama Session", "language": "en"}, headers=f_headers)
            assert conv_res.status_code == 200
            conv_id = conv_res.json()["id"]

            stream_res = client.post(
                "/api/ai/chat/stream",
                json={"message": "How should I prepare my tomato harvest?", "session_id": conv_id, "language": "en"},
                headers=f_headers,
            )
            assert stream_res.status_code == 200
            assert "text/event-stream" in stream_res.headers.get("content-type", "")
            assert "Hello from local" in stream_res.text

            # Multi-turn follow up verifies prior messages sent to Ollama
            t2_res = client.post("/api/ai/chat", json={"message": "What else helps?", "session_id": conv_id, "language": "en"}, headers=f_headers)
            assert t2_res.status_code == 200
            assert t2_res.json()["status"] == "COMPLETED"
            assert t2_res.json()["provider"] == "ollama"
            assert "Turns in context:" in t2_res.json()["reply"]

            # Ensure a Tomato listing exists for buyer search test
            tomato_res = client.post(
                "/api/listings",
                json={
                    "crop_name": "Tomato",
                    "category": "Vegetables",
                    "quantity": 15.0,
                    "unit": "quintal",
                    "quality": "Grade A",
                    "expected_price": 2400.0,
                    "minimum_price": 2000.0,
                    "harvest_date": "2026-12-08",
                    "location": "Kolar APMC"
                },
                headers=f_headers,
            )
            assert tomato_res.status_code == 200

            # Farmer DB listing & bid retrieval via backend tools
            f_list_chat = client.post("/api/ai/chat", json={"message": "Show my crop listings.", "session_id": conv_id, "language": "en"}, headers=f_headers)
            assert f_list_chat.status_code == 200
            assert "Verified DB Listings found" in f_list_chat.json()["reply"]
            assert "Organic Red Chilli" in f_list_chat.json()["reply"]
            assert "Tomato" in f_list_chat.json()["reply"]

            f_bid_chat = client.post("/api/ai/chat", json={"message": "Which buyer has placed the highest bid?", "session_id": conv_id, "language": "en"}, headers=f_headers)
            assert f_bid_chat.status_code == 200
            assert "Verified DB Bids found" in f_bid_chat.json()["reply"]

            # Buyer DB listing search
            b_chat = client.post("/api/ai/chat", json={"message": "Show available tomato listings.", "language": "en"}, headers=b_headers)
            assert b_chat.status_code == 200
            assert "Tomato" in b_chat.json()["reply"]

            # Conversation detail, regenerate, clear, delete (auth protected)
            detail_res = client.get(f"/api/ai/conversations/{conv_id}", headers=f_headers)
            assert detail_res.status_code == 200
            assert len(detail_res.json()["messages"]) >= 4

            unauth_conv = client.get(f"/api/ai/conversations/{conv_id}", headers=b_headers)
            assert unauth_conv.status_code == 404

            regen_res = client.post(f"/api/ai/conversations/{conv_id}/regenerate", headers=f_headers)
            assert regen_res.status_code == 200

            clear_res = client.post(f"/api/ai/conversations/{conv_id}/clear", headers=f_headers)
            assert clear_res.status_code == 200
            assert len(client.get(f"/api/ai/conversations/{conv_id}", headers=f_headers).json()["messages"]) == 0

            del_res = client.delete(f"/api/ai/conversations/{conv_id}", headers=f_headers)
            assert del_res.status_code == 200
    finally:
        server.shutdown()
        server.server_close()


def test_module2_partial_sales_concurrency_and_order_lifecycle():
    f_headers = {"Authorization": f"Bearer {test_state['farmer_token']}"}
    b_headers = {"Authorization": f"Bearer {test_state['buyer_token']}"}

    # Ensure buyer wallet has sufficient demo funds
    client.post("/api/wallet/deposit", json={"amount": 50000.0}, headers=b_headers)

    # 1. Create partial-sale listing (10 quintals @ ₹2,000 min)
    list_res = client.post(
        "/api/listings",
        json={
            "crop_name": "Red Onion",
            "category": "Vegetables",
            "quantity": 10.0,
            "allow_partial_sales": True,
            "unit": "quintal",
            "quality": "Grade A",
            "expected_price": 2400.0,
            "minimum_price": 2000.0,
            "harvest_date": "2026-12-05",
            "location": "Hubballi APMC"
        },
        headers=f_headers,
    )
    assert list_res.status_code == 200
    l_data = list_res.json()
    listing_id = l_data["id"]
    assert l_data["allow_partial_sales"] is True
    assert l_data["remaining_quantity"] == 10.0

    # 2. Place two partial bids
    b1_res = client.post(
        "/api/bids",
        json={
            "listing_id": listing_id,
            "bid_amount": 2300.0,
            "requested_quantity": 4.0,
            "pickup_date": "2026-12-06",
            "transport_arrangement": "Platform Logistics",
        },
        headers=b_headers,
    )
    assert b1_res.status_code == 200
    bid1_id = b1_res.json()["id"]

    b2_res = client.post(
        "/api/bids",
        json={
            "listing_id": listing_id,
            "bid_amount": 2100.0,
            "requested_quantity": 4.0,
            "pickup_date": "2026-12-07",
            "transport_arrangement": "Buyer Arranged",
        },
        headers=b_headers,
    )
    assert b2_res.status_code == 200
    bid2_id = b2_res.json()["id"]

    # Farmer received bids & AI comparison endpoint (no auto-accept!)
    rec_res = client.get("/api/farmer/bids", headers=f_headers)
    assert rec_res.status_code == 200
    assert any(b["id"] == bid1_id for b in rec_res.json())

    cmp_res = client.get(f"/api/bids/listing/{listing_id}/compare", headers=f_headers)
    assert cmp_res.status_code == 200
    assert cmp_res.json()["auto_accept_enabled"] is False
    assert cmp_res.json()["highest_active_bid_id"] == bid1_id

    # Farmer explicitly rejects lower bid #2
    rej_res = client.post(f"/api/bids/{bid2_id}/reject", json={"reason": "Too low"}, headers=f_headers)
    assert rej_res.status_code == 200
    assert rej_res.json()["status"] == "REJECTED"

    # 3. CONCURRENCY & DUPLICATE-ORDER TEST on accepting bid1
    def _fire_accept():
        return client.post(f"/api/bids/{bid1_id}/accept", json={"notes": "Concurrent test"}, headers=f_headers)

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(_fire_accept), pool.submit(_fire_accept)]
        results = [f.result() for f in futures]

    status_codes = sorted([r.status_code for r in results])
    assert status_codes == [200, 409]
    win_tx = next(r.json() for r in results if r.status_code == 200)
    order_id = win_tx["id"]
    assert win_tx["is_partial_sale"] is True
    assert win_tx["quantity"] == 4.0
    assert win_tx["order_confirmation_status"] == "PENDING_BUYER_CONFIRMATION"
    assert win_tx["delivery_status"] == "PENDING_PICKUP"

    # Verify remaining_quantity == 6.0 and status == PARTIALLY_SOLD
    l_after = client.get(f"/api/listings/{listing_id}").json()
    assert l_after["remaining_quantity"] == 6.0
    assert l_after["status"] == "PARTIALLY_SOLD"

    # 4. Order Lifecycle & Payment vs Delivery Separation:
    # Buyer confirms order
    conf_res = client.post(f"/api/orders/{order_id}/confirm", json={"pickup_date": "2026-12-06"}, headers=b_headers)
    assert conf_res.status_code == 200
    assert conf_res.json()["order_confirmation_status"] == "CONFIRMED"

    # Buyer pays via Demo Sandbox Wallet -> payment_status is Paid (Demo), overall MUST NOT be Completed before delivery!
    pay_res = client.post(f"/api/transactions/{order_id}/pay", headers=b_headers)
    assert pay_res.status_code == 200
    assert pay_res.json()["payment_status"] == "Paid (Demo)"
    assert pay_res.json()["is_demo_payment"] is True
    assert pay_res.json()["transaction_status"] != "Completed"

    # Buyer confirms delivery -> NOW overall becomes Completed!
    deliv_res = client.post(f"/api/orders/{order_id}/confirm-delivery", json={"notes": "All 4 quintals received"}, headers=b_headers)
    assert deliv_res.status_code == 200
    assert deliv_res.json()["delivery_status"] == "DELIVERED"
    assert deliv_res.json()["transaction_status"] == "Completed"

    # 5. Test another bid + cancellation restores stock cleanly
    b3_res = client.post("/api/bids", json={"listing_id": listing_id, "bid_amount": 2350.0, "requested_quantity": 3.0}, headers=b_headers)
    assert b3_res.status_code == 200
    acc3 = client.post(f"/api/bids/{b3_res.json()['id']}/accept", json={}, headers=f_headers)
    assert acc3.status_code == 200
    cancel_res = client.post(f"/api/orders/{acc3.json()['id']}/cancel", json={"reason": "Buyer logistics rescheduled"}, headers=b_headers)
    assert cancel_res.status_code == 200
    assert cancel_res.json()["delivery_status"] == "CANCELLED"
    l_restored = client.get(f"/api/listings/{listing_id}").json()
    assert l_restored["remaining_quantity"] == 6.0


def test_module3_speech_languages_and_gemini_removed():
    # Verify supported languages metadata remains intact across Indian languages
    langs_res = client.get("/api/ai/languages")
    assert langs_res.status_code == 200
    codes = {l["code"] for l in langs_res.json()["languages"]}
    assert {"en", "kn", "hi", "ta", "te"}.issubset(codes)

    # Verify Gemini service, SDK references, and API key config are completely removed
    root_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    assert not os.path.exists(os.path.join(root_dir, "backend", "app", "services", "gemini_service.py"))

    scan_dirs = [
        os.path.join(root_dir, "backend", "app"),
        os.path.join(root_dir, "frontend", "src"),
    ]
    for sdir in scan_dirs:
        for dirpath, _dirnames, filenames in os.walk(sdir):
            if "__pycache__" in dirpath:
                continue
            for fn in filenames:
                if fn.endswith((".py", ".js", ".jsx", ".ts", ".tsx")):
                    txt = open(os.path.join(dirpath, fn), encoding="utf-8", errors="ignore").read().lower()
                    assert "gemini" not in txt, f"Unexpected 'gemini' reference in {os.path.join(dirpath, fn)}"
                    assert "google-genai" not in txt
                    assert "google.genai" not in txt


def test_module4_all_roles_voice_builder_and_admin_security():
    # 1. Transport role voice flow + voice commands
    t1 = client.post("/api/profile-builder/start", json={"role": "TRANSPORT", "language": "en"})
    assert t1.status_code == 200
    assert t1.json()["next_field"] == "company_name"

    t2 = client.post(
        "/api/profile-builder/message",
        json={
            "role": "TRANSPORT",
            "current_profile": {},
            "user_input": "Deccan Agri Transport",
            "last_question_field": "company_name",
        },
    )
    assert t2.status_code == 200
    assert t2.json()["updated_profile"]["company_name"] == "Deccan Agri Transport"

    # Voice commands: add item + read my profile
    f_cmd = client.post(
        "/api/ai/profile-builder",
        json={
            "role": "FARMER",
            "current_profile": {"name": "Ramesh", "primary_crops": "Tomato"},
            "user_input": "add Onion",
            "last_question_field": "primary_crops",
        },
    )
    assert f_cmd.status_code == 200
    assert "Onion" in f_cmd.json()["updated_profile"]["primary_crops"]

    read_cmd = client.post(
        "/api/ai/profile-builder",
        json={
            "role": "FARMER",
            "current_profile": f_cmd.json()["updated_profile"],
            "user_input": "read my profile",
            "last_question_field": "irrigation_type",
        },
    )
    assert read_cmd.status_code == 200
    assert read_cmd.json()["command_handled"] == "read_profile"
    assert "Tomato, Onion" in read_cmd.json()["spoken_summary"]

    # 2. Storage role voice flow
    st_res = client.post(
        "/api/ai/profile-builder",
        json={
            "role": "STORAGE",
            "current_profile": {},
            "user_input": "Kolar Cold Storage Pvt Ltd",
            "last_question_field": "company_name",
        },
    )
    assert st_res.status_code == 200
    assert st_res.json()["updated_profile"]["company_name"] == "Kolar Cold Storage Pvt Ltd"

    # 3. SECURITY: Public or Farmer caller CANNOT start ADMIN voice builder or create-admin
    unauth_admin = client.post("/api/ai/profile-builder", json={"role": "ADMIN", "user_input": "Make me admin"})
    assert unauth_admin.status_code == 403

    farmer_admin = client.post(
        "/api/profile-builder/start",
        json={"role": "ADMIN"},
        headers={"Authorization": f"Bearer {test_state['farmer_token']}"},
    )
    assert farmer_admin.status_code == 403

    # Regular Admin (non-super) cannot mint other admins; Super Admin CAN verify Transport/Storage providers
    ord_admin_create = client.post(
        "/api/admin/create-admin",
        json={
            "name": "Sneaky Admin",
            "email": "sneaky@test.com",
            "mobile": "9988776655",
            "password": "Password123",
        },
        headers={"Authorization": f"Bearer {test_state['admin_token']}"},
    )
    assert ord_admin_create.status_code == 403

    ver_res = client.put(
        f"/api/admin/users/{test_state['transport_id']}/verify-provider?status=VERIFIED",
        headers={"Authorization": f"Bearer {test_state['admin_token']}"},
    )
    assert ver_res.status_code == 200
    assert ver_res.json()["verification_status"] == "VERIFIED"


def test_module5_owner_managed_equipment_marketplace():
    from datetime import date, timedelta

    uid = uuid.uuid4().hex[:6]
    owner1_mobile = f"88{uuid.uuid4().int % 100000000:08d}"
    owner2_mobile = f"89{uuid.uuid4().int % 100000000:08d}"

    # 1. Voice Profile Builder supports EQUIPMENT_OWNER
    vp_start = client.post("/api/profile-builder/start", json={"role": "EQUIPMENT_OWNER", "language": "en"})
    assert vp_start.status_code == 200
    assert vp_start.json()["next_field"] == "name"

    # 2. Register primary Equipment Owner & verify PENDING status (not auto-verified)
    o1_reg = client.post(
        "/api/auth/register",
        json={
            "name": "Shankarappa Machinery",
            "mobile": owner1_mobile,
            "email": f"shankar_{uid}@equip.in",
            "password": "OwnerPassword123",
            "role": "EQUIPMENT_OWNER",
            "location": "Kolar, Karnataka",
            "business_name": "Kolar Agro Hiring Hub",
            "owner_type": "Custom Hiring Center",
            "service_areas": "Kolar, Malur, Mulbagal",
            "working_hours": "6 AM - 8 PM",
        },
    )
    assert o1_reg.status_code == 200
    o1_token = o1_reg.json()["access_token"]
    o1_headers = {"Authorization": f"Bearer {o1_token}"}

    o1_me = client.get("/api/auth/me", headers=o1_headers)
    assert o1_me.status_code == 200
    assert o1_me.json()["role"] == "EQUIPMENT_OWNER"
    assert o1_me.json()["equipment_owner_profile"]["verification_status"] == "PENDING"
    assert o1_me.json()["equipment_owner_profile"]["business_name"] == "Kolar Agro Hiring Hub"

    # Update owner profile cleanly
    o1_upd = client.put(
        "/api/auth/me",
        json={"service_areas": "Kolar, Malur, Srinivaspur"},
        headers=o1_headers,
    )
    assert o1_upd.status_code == 200
    assert "Srinivaspur" in o1_upd.json()["equipment_owner_profile"]["service_areas"]

    # Register second owner for authorization boundary checks
    o2_reg = client.post(
        "/api/auth/register",
        json={
            "name": "Second Owner",
            "mobile": owner2_mobile,
            "email": f"other_{uid}@equip.in",
            "password": "OwnerPassword123",
            "role": "EQUIPMENT_OWNER",
            "location": "Mysuru, Karnataka",
            "business_name": "Mysuru Tools",
        },
    )
    assert o2_reg.status_code == 200
    o2_headers = {"Authorization": f"Bearer {o2_reg.json()['access_token']}"}
    f_headers = {"Authorization": f"Bearer {test_state['farmer_token']}"}

    # 3. Role boundary: Farmer cannot create owner equipment listings (403)
    forbid_create = client.post(
        "/api/equipment",
        json={
            "name": "Unauthorized Sprayer",
            "category": "Crop Protection Sprayers",
            "listing_mode": "RENT",
            "daily_rate": 500.0,
            "location": "Kolar",
        },
        headers=f_headers,
    )
    assert forbid_create.status_code == 403

    # 4. Owner 1 creates Rent + Sale Tractor listing
    d1 = (date.today() + timedelta(days=2)).isoformat()
    d2 = (date.today() + timedelta(days=4)).isoformat()
    d3 = (date.today() + timedelta(days=3)).isoformat()
    d4 = (date.today() + timedelta(days=5)).isoformat()
    d5 = (date.today() + timedelta(days=10)).isoformat()
    d6 = (date.today() + timedelta(days=12)).isoformat()
    avail_end = (date.today() + timedelta(days=60)).isoformat()

    eq_res = client.post(
        "/api/equipment",
        json={
            "name": "Mahindra 575 DI Tractor",
            "category": "Tractors & Machinery",
            "brand": "Mahindra",
            "model_name": "575 DI XP Plus",
            "manufacturing_year": 2023,
            "condition": "Like New",
            "description": "45 HP tractor with rotavator hitch.",
            "specifications": {"Power": "45 HP", "Drive": "2WD"},
            "listing_mode": "BOTH",
            "hourly_rate": 600.0,
            "daily_rate": 2500.0,
            "weekly_rate": 15000.0,
            "selling_price": 480000.0,
            "delivery_charge": 300.0,
            "reward_points_accepted": 50,
            "stock_quantity": 2,
            "available_from": date.today().isoformat(),
            "available_to": avail_end,
            "location": "Kolar, Karnataka",
            "service_areas": "Kolar, Malur",
        },
        headers=o1_headers,
    )
    assert eq_res.status_code == 200
    eq = eq_res.json()
    eq_id = eq["id"]
    assert eq["owner"]["business_name"] == "Kolar Agro Hiring Hub"
    assert eq["listing_mode"] == "BOTH"

    # Non-owner (Owner 2) cannot edit or deactivate Owner 1's listing
    forbid_edit = client.put(f"/api/equipment/{eq_id}", json={"daily_rate": 9999}, headers=o2_headers)
    assert forbid_edit.status_code == 403
    forbid_del = client.delete(f"/api/equipment/{eq_id}", headers=o2_headers)
    assert forbid_del.status_code == 403

    # Owner 1 updates listing & searches in store
    edit_ok = client.put(f"/api/equipment/{eq_id}", json={"daily_rate": 2600.0}, headers=o1_headers)
    assert edit_ok.status_code == 200
    assert edit_ok.json()["daily_rate"] == 2600.0

    search_res = client.get("/api/equipment", params={"search": "Mahindra", "location": "Kolar", "listing_mode": "RENT"})
    assert search_res.status_code == 200
    assert any(item["id"] == eq_id for item in search_res.json())

    # 5. Farmer submits overlapping rental requests; concurrent approval must block overlap cleanly
    r1 = client.post(
        f"/api/equipment/{eq_id}/rent",
        json={"start_date": d1, "end_date": d2, "duration_unit": "DAY", "shipping_address": "Dharwad Farm Plot 4"},
        headers=f_headers,
    )
    assert r1.status_code == 200
    assert r1.json()["booking_status"] == "REQUESTED"
    assert r1.json()["duration_count"] == 3
    assert r1.json()["total_price"] == 2600.0 * 3 + 300.0

    r2 = client.post(
        f"/api/equipment/{eq_id}/rent",
        json={"start_date": d3, "end_date": d4, "duration_unit": "DAY", "shipping_address": "Dharwad Farm Plot 7"},
        headers=f_headers,
    )
    assert r2.status_code == 200

    # Concurrent approvals of r1 and r2 -> strictly 1 succeeds (200) and 1 fails (409 overlap)
    def _approve(req_id):
        return client.post(f"/api/equipment/requests/{req_id}/approve", json={}, headers=o1_headers).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        codes = list(pool.map(_approve, [r1.json()["id"], r2.json()["id"]]))
    assert sorted(codes) == [200, 409]

    approved_id = r1.json()["id"] if codes[0] == 200 else r2.json()["id"]
    overlap_id = r2.json()["id"] if approved_id == r1.json()["id"] else r1.json()["id"]

    # Clean up unapproved overlapping request via owner rejection
    rej_overlap = client.post(
        f"/api/equipment/requests/{overlap_id}/reject",
        json={"reason": "Dates already reserved"},
        headers=o1_headers,
    )
    assert rej_overlap.status_code == 200
    assert rej_overlap.json()["booking_status"] == "REJECTED"

    # Submitting a new rental request during confirmed window fails immediately (409)
    blocked_req = client.post(
        f"/api/equipment/{eq_id}/rent",
        json={"start_date": d3, "end_date": d4, "duration_unit": "DAY", "shipping_address": "Malur Farm"},
        headers=f_headers,
    )
    assert blocked_req.status_code == 409

    # Complete full rental lifecycle: Confirm -> Handover -> Return -> Complete
    conf_r = client.post(f"/api/equipment/requests/{approved_id}/confirm", json={}, headers=f_headers)
    assert conf_r.status_code == 200
    assert conf_r.json()["booking_status"] == "CONFIRMED"

    # Cannot deactivate while active confirmed rental exists (409)
    deact_busy = client.delete(f"/api/equipment/{eq_id}", headers=o1_headers)
    assert deact_busy.status_code == 409

    hand_r = client.post(f"/api/equipment/requests/{approved_id}/handover", json={"notes": "Dispatched with key"}, headers=o1_headers)
    assert hand_r.status_code == 200
    assert hand_r.json()["booking_status"] == "HANDOVER_COMPLETE"

    ret_r = client.post(
        f"/api/equipment/requests/{approved_id}/return",
        json={"return_condition": "Good", "notes": "Clean return"},
        headers=o1_headers,
    )
    assert ret_r.status_code == 200
    assert ret_r.json()["booking_status"] == "RETURNED"

    comp_r = client.post(f"/api/equipment/requests/{approved_id}/complete", json={}, headers=o1_headers)
    assert comp_r.status_code == 200
    assert comp_r.json()["booking_status"] == "COMPLETED"

    # 6. Availability blocked window rejection check
    avail_upd = client.patch(
        f"/api/equipment/{eq_id}/availability",
        json={
            "availability_status": "AVAILABLE",
            "blocked_dates": [{"start": d5, "end": d6, "reason": "Scheduled maintenance"}],
        },
        headers=o1_headers,
    )
    assert avail_upd.status_code == 200
    blk_try = client.post(
        f"/api/equipment/{eq_id}/rent",
        json={"start_date": d5, "end_date": d6, "duration_unit": "DAY", "shipping_address": "Dharwad"},
        headers=f_headers,
    )
    assert blk_try.status_code == 409

    # 7. Purchase Request -> Owner Approval -> Confirm (stock decrements cleanly) -> Handover -> Complete
    pur_res = client.post(
        f"/api/equipment/{eq_id}/purchase",
        json={"quantity": 1, "points_to_redeem": 20, "shipping_address": "Dharwad Farm"},
        headers=f_headers,
    )
    assert pur_res.status_code == 200
    p_id = pur_res.json()["id"]
    assert pur_res.json()["booking_status"] == "REQUESTED"
    assert pur_res.json()["cash_amount"] == 480000.0 + 300.0 - 20.0

    assert client.post(f"/api/equipment/requests/{p_id}/approve", json={}, headers=o1_headers).status_code == 200
    assert client.post(f"/api/equipment/requests/{p_id}/confirm", json={}, headers=f_headers).status_code == 200
    assert client.get(f"/api/equipment/{eq_id}").json()["stock_quantity"] == 1
    assert client.post(f"/api/equipment/requests/{p_id}/handover", json={}, headers=o1_headers).status_code == 200
    p_comp = client.post(f"/api/equipment/requests/{p_id}/complete", json={}, headers=o1_headers)
    assert p_comp.status_code == 200
    assert p_comp.json()["booking_status"] == "COMPLETED"

    # 8. Maintenance log CRUD & deactivation once bookings closed
    m_add = client.post(
        f"/api/equipment/{eq_id}/maintenance",
        json={"maintenance_date": date.today().isoformat(), "title": "Engine Oil Change", "cost": 1800.0},
        headers=o1_headers,
    )
    assert m_add.status_code == 200
    m_list = client.get(f"/api/equipment/{eq_id}/maintenance", headers=o1_headers)
    assert m_list.status_code == 200
    assert len(m_list.json()) >= 1

    deact_ok = client.delete(f"/api/equipment/{eq_id}", headers=o1_headers)
    assert deact_ok.status_code == 200
    assert client.get(f"/api/equipment/{eq_id}").json()["is_active"] is False


def test_module6_live_online_crop_prices_zero_demo_data():
    import threading
    from datetime import date, timedelta
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    from app.services.market_price_validator import (
        commodity_matches_query,
        validate_and_normalize_record,
    )
    from app.services.agmarknet_provider import ProviderFetchResult

    # 1. Strict validator unit guarantees
    assert commodity_matches_query("Potato", "Potato")[0] is True
    assert commodity_matches_query("Sweet Potato", "Potato")[0] is False
    assert commodity_matches_query("Banana - Green", "Banana")[0] is True
    assert commodity_matches_query("Tomato", "Onion")[0] is False

    # Future date rejected, inverted min/max rejected, negative price rejected
    tomorrow = (date.today() + timedelta(days=5)).isoformat()
    assert validate_and_normalize_record({
        "source_key": "test", "price_basis": "MANDI_RANGE", "crop_name": "Tomato",
        "state": "Karnataka", "district": "Kolar", "market_name": "Kolar",
        "min_price": 800, "max_price": 1200, "modal_price": 1000,
        "unit": "Quintal", "raw_reporting_date": tomorrow,
    }) is None
    assert validate_and_normalize_record({
        "source_key": "test", "price_basis": "MANDI_RANGE", "crop_name": "Tomato",
        "state": "Karnataka", "district": "Kolar", "market_name": "Kolar",
        "min_price": 1500, "max_price": 1000, "modal_price": 1200,
        "unit": "Quintal", "raw_reporting_date": date.today().isoformat(),
    }) is None
    assert validate_and_normalize_record({
        "source_key": "test", "price_basis": "MANDI_RANGE", "crop_name": "Tomato",
        "state": "Karnataka", "district": "Kolar", "market_name": "Kolar",
        "min_price": -10, "max_price": 1000, "modal_price": 500,
        "unit": "Quintal", "raw_reporting_date": date.today().isoformat(),
    }) is None

    # 2. Live online verification across vegetables & fruits (no mock data)
    sources_res = client.get("/api/live-crop-prices/sources", params={"check_live": True})
    assert sources_res.status_code == 200
    sources_data = sources_res.json()
    by_key = {s["source_key"]: s for s in sources_data}
    assert by_key["enam_portal"]["connected"] is False
    assert by_key["enam_portal"]["status"] == "UNAVAILABLE"
    assert by_key["agmarknet_dashboard"]["connected"] is True
    assert by_key["ogd_agmarknet_xml"]["connected"] is True
    assert by_key["agmarknet_dashboard"]["requires_api_key"] is False
    assert by_key["ogd_agmarknet_xml"]["requires_api_key"] is False

    # Tomato live search + verify against real retrieved sources & price history
    t_res = client.get("/api/live-crop-prices/search", params={"crop": "Tomato"})
    assert t_res.status_code == 200
    t_data = t_res.json()
    assert t_data["status"] in ("OK", "STALE_ONLY")
    assert len(t_data["records"]) > 0
    assert all("tomato" in r["crop_name"].lower() for r in t_data["records"])
    assert t_data["summary"]["national_weighted_avg"] is not None
    assert t_data["has_price_history"] is True
    assert len(t_data["price_history"]) >= 2
    assert len(t_data["market_comparison"]) > 0
    assert all(r["source"] != "Agmarknet / data.gov.in (Official Daily Mandi Bulletin)" for r in t_data["records"])

    # State filter verification
    any_state = t_data["filter_options"]["states"][0]
    t_state_res = client.get("/api/live-crop-prices/search", params={"crop": "Tomato", "state": any_state})
    assert t_state_res.status_code == 200
    st_recs = t_state_res.json()["records"]
    assert len(st_recs) > 0
    assert all(r["state"].lower() == any_state.lower() for r in st_recs)

    # Fruit search -> Banana has OGD XML records dated 2023-10-18 -> honest STALE_ONLY warning & single-date history omitted
    b_res = client.get("/api/live-crop-prices/search", params={"crop": "Banana"})
    assert b_res.status_code == 200
    b_data = b_res.json()
    assert b_data["status"] == "STALE_ONLY"
    assert b_data["summary"]["is_stale"] is True
    assert "2023-10-18" in b_data["summary"]["latest_reporting_date"]
    assert "Stale data" in (b_data["message"] or "")
    assert b_data["has_price_history"] is False  # only 1 distinct date -> no fabricated trend line!

    # Unknown crop -> exact honest empty message
    empty_res = client.get("/api/live-crop-prices/search", params={"crop": "NoSuchAgriculturalCropXYZ"})
    assert empty_res.status_code == 200
    assert empty_res.json()["status"] == "NO_DATA"
    assert empty_res.json()["message"] == "No verified price records are currently available for this crop."
    assert empty_res.json()["records"] == []

    # 3. Unavailable source behavior -> exact required error message, NO fake replacement records
    offline_ogd = ProviderFetchResult(
        source_key="ogd_agmarknet_xml",
        source_name="AGMARKNET / OGD India Public Download (XML)",
        source_url="https://www.data.gov.in/files/ogd20/ogdpv2dms/s3fs-public/Date-Wise-Prices-all-Commodity.xml",
        access_method="Public downloadable XML file (no API key)",
        requires_api_key=False,
        connected=False,
        status="UNAVAILABLE",
        records=[],
        error_message="Simulated network timeout",
    )
    offline_dash = ProviderFetchResult(
        source_key="agmarknet_dashboard",
        source_name="AGMARKNET 2.0 Public Dashboard Summary",
        source_url="https://api.agmarknet.gov.in/v1/dashboard-default-data/?dashboard=marketwise_price_arrival",
        access_method="Public unauthenticated JSON API (no API key)",
        requires_api_key=False,
        connected=False,
        status="UNAVAILABLE",
        records=[],
        error_message="Simulated 503 outage",
    )
    with patch("app.services.market_price_fetcher.fetch_ogd_agmarknet_xml", return_value=offline_ogd), \
         patch("app.services.market_price_fetcher.fetch_agmarknet_dashboard_summary", return_value=offline_dash):
        off_res = client.get("/api/live-crop-prices/search", params={"crop": "Tomato"})
        assert off_res.status_code == 200
        off_json = off_res.json()
        assert off_json["status"] == "UNAVAILABLE"
        assert off_json["message"] == "Unable to retrieve current market data. Please try again."
        assert off_json["records"] == []
        # Retained real online observations remain clearly separate as historical-only stale records
        assert len(off_json["retained_history_records"]) > 0
        assert all(r["is_stale"] is True for r in off_json["retained_history_records"])

    # 4. Offline Ollama: normal search & /ai-explain degrade gracefully without fabricating prices
    with patch.dict(os.environ, {"OLLAMA_BASE_URL": "http://127.0.0.1:19997", "OLLAMA_MODEL": "qwen2.5:0.5b"}):
        independent_res = client.get("/api/live-crop-prices/search", params={"crop": "Onion"})
        assert independent_res.status_code == 200
        assert independent_res.json()["status"] == "OK"
        assert len(independent_res.json()["records"]) > 0

        ai_off = client.post("/api/live-crop-prices/ai-explain", json={"question": "What is Onion price?", "language": "en"})
        assert ai_off.status_code == 200
        ai_off_json = ai_off.json()
        assert ai_off_json["ollama_available"] is False
        assert ai_off_json["parsed_query"]["crop_name"].lower() == "onion"
        assert ai_off_json["search_result"]["status"] == "OK"
        assert len(ai_off_json["search_result"]["records"]) > 0

    # 5. Connected Ollama tool-call pipeline & grounded /ai-explain verification
    seen_tool_payloads = []

    class _MockLivePriceOllama(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            pass

        def do_GET(self):
            if self.path == "/api/tags":
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"models": [{"name": "qwen2.5:0.5b"}]}).encode())
            else:
                self.send_response(404)
                self.end_headers()

        def do_POST(self):
            length = int(self.headers.get("Content-Length", "0"))
            req = json.loads(self.rfile.read(length).decode("utf-8"))
            msgs = req.get("messages", [])
            last = msgs[-1] if msgs else {}
            content = last.get("content", "")

            self.send_response(200)
            if req.get("stream"):
                self.send_header("Content-Type", "application/x-ndjson")
                self.end_headers()
                if last.get("role") == "user" and "live tomato price" in content.lower():
                    tc = {"function": {"name": "search_live_crop_prices", "arguments": {"crop_name": "Tomato"}}}
                    self.wfile.write((json.dumps({"message": {"role": "assistant", "content": "", "tool_calls": [tc]}, "done": True}) + "\n").encode())
                    return
                if last.get("role") == "tool":
                    tdata = json.loads(content or "{}")
                    seen_tool_payloads.append(tdata)
                    rec0 = (tdata.get("records") or [{}])[0]
                    reply = (
                        f"Verified {rec0.get('crop_name')} at {rec0.get('market_name')} "
                        f"on {rec0.get('reporting_date')}: modal ₹{rec0.get('modal_price')}/{rec0.get('unit')}."
                    )
                    self.wfile.write((json.dumps({"message": {"role": "assistant", "content": reply}, "done": True}) + "\n").encode())
                    return
            else:
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                if req.get("format") == "json":
                    self.wfile.write(json.dumps({"message": {"role": "assistant", "content": json.dumps({"crop_name": "Tomato", "state": None, "district": None, "market": None})}}).encode())
                else:
                    self.wfile.write(json.dumps({"message": {"role": "assistant", "content": "Verified Tomato prices cited from retrieved AGMARKNET records."}}).encode())

    srv = ThreadingHTTPServer(("127.0.0.1", 0), _MockLivePriceOllama)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        with patch.dict(os.environ, {"OLLAMA_BASE_URL": f"http://127.0.0.1:{port}", "OLLAMA_MODEL": "qwen2.5:0.5b"}):
            f_headers = {"Authorization": f"Bearer {test_state['farmer_token']}"}
            chat_res = client.post("/api/ai/chat", json={"message": "What is the live tomato price?", "language": "en"}, headers=f_headers)
            assert chat_res.status_code == 200
            assert seen_tool_payloads, "Ollama chatbot must invoke live market tool"
            assert seen_tool_payloads[0]["records"][0]["reporting_date"] in chat_res.json()["reply"]

            exp_res = client.post("/api/live-crop-prices/ai-explain", json={"question": "What is Tomato price?", "language": "en"})
            assert exp_res.status_code == 200
            assert exp_res.json()["ollama_available"] is True
            assert exp_res.json()["parsed_query"]["crop_name"] == "Tomato"
            assert exp_res.json()["search_result"]["records"]
    finally:
        srv.shutdown()
        srv.server_close()


def test_module7_cashfree_validation_security_and_webhooks():
    import base64
    import hashlib
    import hmac
    import time
    from app.models.models import (
        Bid,
        CropListing,
        EquipmentOrder,
        EquipmentProduct,
        PaymentRecord,
        Transaction,
        User,
    )

    uid_m7 = uuid.uuid4().hex[:6]
    f_headers = {"Authorization": f"Bearer {test_state['farmer_token']}"}
    b_headers = {"Authorization": f"Bearer {test_state['buyer_token']}"}
    a_headers = {"Authorization": f"Bearer {test_state['admin_token']}"}

    owner_m7_mobile = f"97{uuid.uuid4().int % 100000000:08d}"
    owner_m7_res = client.post(
        "/api/auth/register",
        json={
            "name": "Cashfree Test Equipment Owner",
            "mobile": owner_m7_mobile,
            "email": f"cf_owner_{uid_m7}@equip.in",
            "password": "OwnerPassword123",
            "role": "EQUIPMENT_OWNER",
            "location": "Mandya, Karnataka",
            "business_name": "Mandya Implements Co",
            "owner_type": "Dealer",
        },
    )
    assert owner_m7_res.status_code == 200
    o_headers = {"Authorization": f"Bearer {owner_m7_res.json()['access_token']}"}
    owner_m7_id = owner_m7_res.json()["user_id"]

    farmer2_mobile = f"98{uuid.uuid4().int % 100000000:08d}"
    farmer2_res = client.post(
        "/api/auth/register",
        json={
            "name": "Second Competing Farmer",
            "mobile": farmer2_mobile,
            "email": f"cf_farmer2_{uid_m7}@kisan.in",
            "password": "FarmerPassword123",
            "role": "FARMER",
            "location": "Mysuru, Karnataka",
        },
    )
    assert farmer2_res.status_code == 200
    f2_headers = {"Authorization": f"Bearer {farmer2_res.json()['access_token']}"}

    # 1. Status check returns honest unconfigured/sandbox state without leaking secrets
    st = client.get("/api/payments/cashfree/status")
    assert st.status_code == 200
    st_json = st.json()
    assert "environment" in st_json
    assert "api_version" in st_json
    assert "app_id" not in st_json
    assert "secret_key" not in st_json

    # 2. Seed real test entities (1-unit equipment + crop auction bids: ACTIVE, ACCEPTED, REJECTED, EXPIRED/CANCELLED)
    db = SessionLocal()
    try:
        farmer = db.query(User).filter(User.id == test_state["farmer_id"]).first()
        buyer = db.query(User).filter(User.id == test_state["buyer_id"]).first()
        owner = db.query(User).filter(User.id == owner_m7_id).first()
        assert farmer is not None and buyer is not None and owner is not None

        eq_1 = EquipmentProduct(
            owner_id=owner.id,
            name="Precision Seed Drill X1",
            category="Seed Drills & Planters",
            listing_mode="SALE",
            price=25000.0,
            selling_price=25000.0,
            delivery_charge=500.0,
            reward_points_accepted=0,
            stock_quantity=1,
            availability_status="AVAILABLE",
            location="Mandya",
            is_demo_data=False,
            is_active=True,
        )
        eq_sold = EquipmentProduct(
            owner_id=owner.id,
            name="Sold Cultivator",
            category="Tractors & Machinery",
            listing_mode="SALE",
            price=18000.0,
            selling_price=18000.0,
            stock_quantity=0,
            availability_status="SOLD",
            location="Mandya",
            is_demo_data=False,
            is_active=True,
        )
        db.add_all([eq_1, eq_sold])
        db.flush()

        listing = CropListing(
            farmer_id=farmer.id,
            crop_name="Turmeric Finger",
            quantity=10.0,
            remaining_quantity=10.0,
            unit="quintal",
            minimum_price=6000.0,
            expected_price=6500.0,
            harvest_date="2026-12-05",
            quality="Salem A1",
            location="Erode",
            status="OPEN",
        )
        db.add(listing)
        db.flush()

        active_bid = Bid(
            listing_id=listing.id,
            buyer_id=buyer.id,
            bid_amount=6100.0,
            requested_quantity=10.0,
            total_bid_amount=61000.0,
            status="ACTIVE",
        )
        rejected_bid = Bid(
            listing_id=listing.id,
            buyer_id=buyer.id,
            bid_amount=6050.0,
            requested_quantity=10.0,
            total_bid_amount=60500.0,
            status="REJECTED",
            rejection_reason="Lower offer",
        )
        accepted_bid = Bid(
            listing_id=listing.id,
            buyer_id=buyer.id,
            bid_amount=6400.0,
            requested_quantity=10.0,
            total_bid_amount=64000.0,
            status="ACCEPTED",
        )
        expired_bid = Bid(
            listing_id=listing.id,
            buyer_id=buyer.id,
            bid_amount=6200.0,
            requested_quantity=10.0,
            total_bid_amount=62000.0,
            status="EXPIRED",
        )
        db.add_all([active_bid, rejected_bid, accepted_bid, expired_bid])
        db.flush()

        tx_accepted = Transaction(
            order_number=f"ORD-CF-{uuid.uuid4().hex[:6].upper()}",
            listing_id=listing.id,
            accepted_bid_id=accepted_bid.id,
            farmer_id=farmer.id,
            buyer_id=buyer.id,
            quantity=10.0,
            unit="quintal",
            agreed_price=6400.0,
            total_amount=64000.0,
            payment_status="Pending Payment",
            order_confirmation_status="PENDING_BUYER_CONFIRMATION",
            delivery_status="PENDING_PICKUP",
            receipt_number=f"RCPT-CF-{uuid.uuid4().hex[:6].upper()}",
            is_demo_payment=False,
        )
        tx_expired_order = Transaction(
            order_number=f"ORD-EXP-{uuid.uuid4().hex[:6].upper()}",
            listing_id=listing.id,
            accepted_bid_id=expired_bid.id,
            farmer_id=farmer.id,
            buyer_id=buyer.id,
            quantity=10.0,
            unit="quintal",
            agreed_price=6200.0,
            total_amount=62000.0,
            payment_status="Pending Payment",
            order_confirmation_status="EXPIRED",
            delivery_status="CANCELLED",
            receipt_number=f"RCPT-EXP-{uuid.uuid4().hex[:6].upper()}",
            is_demo_payment=False,
        )
        db.add_all([tx_accepted, tx_expired_order])
        db.commit()

        eq1_id = eq_1.id
        eq_sold_id = eq_sold.id
        active_bid_id = active_bid.id
        rejected_bid_id = rejected_bid.id
        expired_bid_id = expired_bid.id
        tx_acc_id = tx_accepted.id
        tx_exp_id = tx_expired_order.id
        buyer_id = buyer.id
        farmer_id = farmer.id
        owner_id = owner.id
    finally:
        db.close()

    # 3. Preview breakdown checks (strict backend math)
    prev_eq = client.post(f"/api/payments/equipment/{eq1_id}/preview?quantity=1", headers=f_headers)
    assert prev_eq.status_code == 200
    assert prev_eq.json()["payable_amount"] == 25500.0
    assert prev_eq.json()["estimated_platform_commission"] == round(25500.0 * (st_json["platform_commission_percent"] / 100.0), 2)

    prev_crop = client.get(f"/api/payments/auction/{tx_acc_id}/preview", headers=b_headers)
    assert prev_crop.status_code == 200
    assert prev_crop.json()["crop_name"] == "Turmeric Finger"
    assert prev_crop.json()["variety"] == "Salem A1"
    assert prev_crop.json()["accepted_quantity"] == 10.0
    assert prev_crop.json()["accepted_bid_price"] == 6400.0
    assert prev_crop.json()["payable_amount"] == 64000.0

    # 4. Missing Cashfree credentials must fail honestly with 503 (never fake success)
    with patch.dict(os.environ, {"CASHFREE_APP_ID": "", "CASHFREE_SECRET_KEY": ""}):
        unconf = client.post(
            f"/api/payments/equipment/{eq1_id}/buy-now",
            json={"quantity": 1, "shipping_address": "Mandya Farm"},
            headers=f_headers,
        )
        assert unconf.status_code == 503

    # 5. With test config for local validation/webhook tests (no external fake payment calls)
    test_secret = "cf_test_webhook_hmac_secret_987654"
    with patch.dict(
        os.environ,
        {
            "CASHFREE_APP_ID": "TEST_APP_ID_LOCAL_CHECK",
            "CASHFREE_SECRET_KEY": test_secret,
            "CASHFREE_WEBHOOK_SECRET": test_secret,
            "CASHFREE_ENV": "SANDBOX",
            "CASHFREE_API_VERSION": "2026-01-01",
        },
    ):
        # 5a. Equipment already sold -> 409 Conflict
        sold_res = client.post(
            f"/api/payments/equipment/{eq_sold_id}/buy-now",
            json={"quantity": 1, "shipping_address": "Mandya Farm"},
            headers=f_headers,
        )
        assert sold_res.status_code == 409

        # 5b. Unaccepted active bid, rejected bid, expired bid -> ALL blocked (400)
        assert client.post(f"/api/payments/bids/{active_bid_id}/initiate", headers=b_headers).status_code == 400
        assert client.post(f"/api/payments/bids/{rejected_bid_id}/initiate", headers=b_headers).status_code == 400
        assert client.post(f"/api/payments/bids/{expired_bid_id}/initiate", headers=b_headers).status_code == 400
        assert client.post(f"/api/payments/auction/{tx_exp_id}/initiate", headers=b_headers).status_code == 400

        # Ownership enforcement: Farmer cannot pay Buyer's auction order
        assert client.post(f"/api/payments/auction/{tx_acc_id}/initiate", headers=f_headers).status_code == 403

        cf_eq_id = f"CF_EQ_SIG_{uid_m7}"
        cf_crop_id = f"CF_CROP_SIG_{uid_m7}"

        # 6. Cryptographic Webhook Signature + Idempotency + Stock Reservation + Settlement Status Tests
        db = SessionLocal()
        try:
            eq_order = EquipmentOrder(
                user_id=farmer_id,
                owner_id=owner_id,
                product_id=eq1_id,
                order_type="PURCHASE",
                quantity=1,
                delivery_charge=500.0,
                total_price=25500.0,
                reward_points_used=0,
                cash_amount=25500.0,
                payable_amount=25500.0,
                payment_type="EQUIPMENT_PURCHASE",
                booking_status="PAYMENT_PENDING",
                payment_status="PENDING",
                cashfree_order_id=cf_eq_id,
                shipping_address="Mandya Farm",
            )
            db.add(eq_order)
            db.flush()
            pmt_eq = PaymentRecord(
                internal_payment_ref=f"PAY-TEST-EQ-{uid_m7}",
                payment_type="EQUIPMENT_PURCHASE",
                equipment_order_id=eq_order.id,
                payer_user_id=farmer_id,
                seller_user_id=owner_id,
                base_amount=25000.0,
                delivery_charge=500.0,
                platform_charge=0.0,
                total_amount=25500.0,
                currency="INR",
                cashfree_order_id=cf_eq_id,
                payment_status="CREATED",
                settlement_status="NOT_ENABLED",
            )
            pmt_crop = PaymentRecord(
                internal_payment_ref=f"PAY-TEST-CROP-{uid_m7}",
                payment_type="CROP_AUCTION_PURCHASE",
                crop_transaction_id=tx_acc_id,
                payer_user_id=buyer_id,
                seller_user_id=farmer_id,
                base_amount=64000.0,
                total_amount=64000.0,
                currency="INR",
                cashfree_order_id=cf_crop_id,
                payment_status="CREATED",
                settlement_status="NOT_ENABLED",
            )
            db.add_all([pmt_eq, pmt_crop])
            db.commit()
            eq_order_id = eq_order.id
        finally:
            db.close()

        def _sign_webhook(payload_dict, ts_ms=None):
            raw_bytes = json.dumps(payload_dict).encode("utf-8")
            ts_str = str(ts_ms or int(time.time() * 1000))
            signed_msg = f"{ts_str}{raw_bytes.decode('utf-8')}".encode("utf-8")
            sig = base64.b64encode(hmac.new(test_secret.encode("utf-8"), signed_msg, hashlib.sha256).digest()).decode("utf-8")
            return raw_bytes, {"x-webhook-signature": sig, "x-webhook-timestamp": ts_str, "Content-Type": "application/json"}

        # 6a. Invalid signature rejected with 401 and order remains UNPAID
        bad_payload = {
            "type": "PAYMENT_SUCCESS_WEBHOOK",
            "data": {"order": {"order_id": cf_eq_id, "order_amount": 25500.0}, "payment": {"cf_payment_id": "999001", "payment_amount": 25500.0}},
        }
        bad_res = client.post(
            "/api/payments/cashfree/webhook",
            content=json.dumps(bad_payload),
            headers={"x-webhook-signature": "tampered_bad_sig==", "x-webhook-timestamp": str(int(time.time() * 1000)), "Content-Type": "application/json"},
        )
        assert bad_res.status_code == 401

        # 6b. Valid signed PAYMENT_FAILED_WEBHOOK marks FAILED (allowing retry on same EquipmentOrder without duplicating order)
        fail_body, fail_hdrs = _sign_webhook({
            "type": "PAYMENT_FAILED_WEBHOOK",
            "event_time": f"2026-12-01T02:00:00+05:30#{uid_m7}",
            "data": {"order": {"order_id": cf_eq_id}, "payment": {"cf_payment_id": "999000", "payment_message": "Bank declined"}},
        })
        assert client.post("/api/payments/cashfree/webhook", content=fail_body, headers=fail_hdrs).status_code == 200

        # 6c. Valid signed PAYMENT_SUCCESS_WEBHOOK marks Equipment PAID -> PAYMENT_CONFIRMED -> stock=0 (SOLD)
        eq_ok_body, eq_ok_hdrs = _sign_webhook({
            "type": "PAYMENT_SUCCESS_WEBHOOK",
            "event_time": f"2026-12-01T02:01:00+05:30#{uid_m7}",
            "data": {
                "order": {"order_id": cf_eq_id, "order_amount": 25500.0},
                "payment": {"cf_payment_id": "999001", "payment_amount": 25500.0, "payment_group": "upi", "payment_method": {"upi": {}}},
            },
        })
        wh1 = client.post("/api/payments/cashfree/webhook", content=eq_ok_body, headers=eq_ok_hdrs)
        assert wh1.status_code == 200
        assert wh1.json()["idempotent_duplicate"] is False

        # Duplicate identical webhook MUST be idempotent
        wh_dup = client.post("/api/payments/cashfree/webhook", content=eq_ok_body, headers=eq_ok_hdrs)
        assert wh_dup.status_code == 200
        assert wh_dup.json()["idempotent_duplicate"] is True

        # Verify PaymentRecord status == PAID AND Equipment is now SOLD (stock=0)
        db = SessionLocal()
        try:
            pmt_row = db.query(PaymentRecord).filter(PaymentRecord.cashfree_order_id == cf_eq_id).first()
            assert pmt_row is not None and pmt_row.payment_status == "PAID"
        finally:
            db.close()

        eq_detail = client.get(f"/api/equipment/{eq1_id}").json()
        assert eq_detail["stock_quantity"] == 0
        assert eq_detail["availability_status"] == "SOLD"
        assert client.post(
            f"/api/payments/equipment/{eq1_id}/buy-now",
            json={"quantity": 1, "shipping_address": "Mysore Farm"},
            headers=f2_headers,
        ).status_code == 409

        # Owner handover & completion preserve PAID status cleanly
        assert client.post(f"/api/equipment/requests/{eq_order_id}/handover", json={}, headers=o_headers).status_code == 200
        comp_eq = client.post(f"/api/equipment/requests/{eq_order_id}/complete", json={}, headers=o_headers)
        assert comp_eq.status_code == 200
        assert comp_eq.json()["booking_status"] == "COMPLETED"
        assert comp_eq.json()["payment_status"] == "PAID"

        # 6d. Valid signed PAYMENT_SUCCESS_WEBHOOK on Crop Auction order -> marks Paid + blocks duplicate pay
        crop_ok_body, crop_ok_hdrs = _sign_webhook({
            "type": "PAYMENT_SUCCESS_WEBHOOK",
            "event_time": f"2026-12-01T02:02:00+05:30#{uid_m7}",
            "data": {
                "order": {"order_id": cf_crop_id, "order_amount": 64000.0},
                "payment": {"cf_payment_id": "999002", "payment_amount": 64000.0, "payment_group": "net_banking"},
            },
        })
        assert client.post("/api/payments/cashfree/webhook", content=crop_ok_body, headers=crop_ok_hdrs).status_code == 200
        assert client.post(f"/api/payments/auction/{tx_acc_id}/initiate", headers=b_headers).status_code == 409

        # 6e. Admin payments overview lists payments, failed logs, webhook events cleanly
        adm_ov = client.get("/api/payments/admin/overview", headers=a_headers)
        assert adm_ov.status_code == 200
        assert len(adm_ov.json()["payments"]) >= 2
        assert len(adm_ov.json()["webhook_logs"]) >= 3


def test_document_verification_flow():
    """Verify document upload, preview security, and administrator review transitions."""
    f_headers = {"Authorization": f"Bearer {test_state['farmer_token']}"}
    b_headers = {"Authorization": f"Bearer {test_state['buyer_token']}"}
    a_headers = {"Authorization": f"Bearer {test_state['admin_token']}"}

    # 1. Farmer checks verification status -> NOT_SUBMITTED
    me_res = client.get("/api/verification/me", headers=f_headers)
    assert me_res.status_code == 200
    assert me_res.json()["role"] == "FARMER"
    assert len(me_res.json()["required_documents"]) >= 3

    # 2. Farmer uploads Land Ownership Document
    fake_pdf = b"%PDF-1.4 test document content for farmer land record"
    files = {"file": ("land_record.pdf", fake_pdf, "application/pdf")}
    data = {"document_type": "LAND_RECORD", "document_number": "KA-DWD-2024-9988"}
    up_res = client.post("/api/verification/documents", files=files, data=data, headers=f_headers)
    assert up_res.status_code == 200
    doc_id = up_res.json()["id"]

    # Status is now PENDING_REVIEW
    me_after = client.get("/api/verification/me", headers=f_headers).json()
    assert me_after["verification_status"] == "PENDING_REVIEW"
    assert len(me_after["documents"]) == 1

    # 3. Document preview security:
    # Farmer owner CAN preview
    assert client.get(f"/api/verification/documents/{doc_id}/preview", headers=f_headers).status_code == 200
    # Admin CAN preview
    assert client.get(f"/api/verification/documents/{doc_id}/preview", headers=a_headers).status_code == 200
    # Unrelated buyer CANNOT preview (403 Forbidden)
    assert client.get(f"/api/verification/documents/{doc_id}/preview", headers=b_headers).status_code == 403

    # 4. Admin reviews farmer verification
    admin_list = client.get("/api/verification/admin/list?role=FARMER", headers=a_headers).json()
    items = admin_list.get("items") or admin_list.get("verifications")
    farmer_v = next((v for v in items if v["user_id"] == test_state["farmer_id"]), None)
    assert farmer_v is not None
    v_id = farmer_v["id"]

    # Mark Under Review
    ur_res = client.post(f"/api/verification/admin/{v_id}/action", json={"action": "MARK_UNDER_REVIEW"}, headers=a_headers)
    assert ur_res.status_code == 200
    assert ur_res.json()["verification_status"] == "UNDER_REVIEW"

    # Request Resubmission (missing reason rejected)
    bad_req = client.post(f"/api/verification/admin/{v_id}/action", json={"action": "REQUEST_RESUBMISSION"}, headers=a_headers)
    assert bad_req.status_code == 400

    # Request Resubmission with feedback
    resub_res = client.post(
        f"/api/verification/admin/{v_id}/action",
        json={"action": "REQUEST_RESUBMISSION", "reason": "Please upload a clearer scan with Tahsildar seal."},
        headers=a_headers
    )
    assert resub_res.status_code == 200
    assert resub_res.json()["verification_status"] == "RESUBMISSION_REQUIRED"

    # Farmer re-uploads corrected document
    files2 = {"file": ("clear_land_record.png", b"\x89PNG\r\n\x1a\nfakeimage", "image/png")}
    up_res2 = client.post("/api/verification/documents", files=files2, data={"document_type": "LAND_RECORD"}, headers=f_headers)
    assert up_res2.status_code == 200

    # Admin approves
    app_res = client.post(f"/api/verification/admin/{v_id}/action", json={"action": "APPROVE"}, headers=a_headers)
    assert app_res.status_code == 200
    assert app_res.json()["verification_status"] == "APPROVED"

    # Verify farmer profile now shows verified
    final_me = client.get("/api/verification/me", headers=f_headers).json()
    assert final_me["verification_status"] == "APPROVED"


def test_direct_crop_purchase_cashfree_flow():
    """Verify Buyer direct crop purchase via Cashfree PG with atomic inventory deduction and incoming orders."""
    import hmac
    import hashlib
    import time
    f_headers = {"Authorization": f"Bearer {test_state['farmer_token']}"}
    b_headers = {"Authorization": f"Bearer {test_state['buyer_token']}"}

    # 1. Farmer creates a crop listing with 10 quintals at 2500/quintal
    list_res = client.post("/api/listings", json={
        "crop_name": "Premium Sona Masoori Rice",
        "category": "Cereals",
        "quantity": 10.0,
        "unit": "quintal",
        "minimum_price": 2400.0,
        "expected_price": 2500.0,
        "location": "Raichur APMC",
        "harvest_date": "2026-11-28",
        "quality": "Grade A Export Quality",
        "allow_partial_sales": True
    }, headers=f_headers)
    assert list_res.status_code == 200
    listing_id = list_res.json()["id"]

    # 2. Buyer previews direct purchase of 3 quintals
    prev_res = client.post(f"/api/payments/crops/{listing_id}/preview?quantity=3", headers=b_headers)
    assert prev_res.status_code == 200
    prev_data = prev_res.json()
    assert prev_data["crop_subtotal"] == 7500.0
    assert prev_data["payable_amount"] >= 7500.0
    assert prev_data["available_stock"] == 10.0

    # 3. Farmer cannot buy own crop
    assert client.post(f"/api/payments/crops/{listing_id}/buy-now", json={"quantity": 2, "shipping_address": "Farm"}, headers=f_headers).status_code == 400

    # 4. Buyer initiates direct purchase
    with patch("app.services.cashfree_service.CashfreeService.create_order") as mock_cf_order:
        mock_cf_order.return_value = {
            "cf_order_id": 99887766,
            "order_id": f"CF_DIR_SMOKE_{listing_id}",
            "payment_session_id": "session_dir_crop_test_99887766",
            "order_status": "ACTIVE"
        }
        buy_res = client.post(f"/api/payments/crops/{listing_id}/buy-now", json={
            "quantity": 3.0,
            "shipping_address": "Hubballi Processing Mill, Plot 42",
            "notes": "Deliver by Thursday morning"
        }, headers=b_headers)
        assert buy_res.status_code == 200
        buy_data = buy_res.json()
        assert buy_data["payment_session_id"] == "session_dir_crop_test_99887766"
        cf_order_id = buy_data["cashfree_order_id"]
        tx_id = buy_data["crop_transaction_id"]

    # 5. Simulate verified payment webhook via Cashfree
    secret = "cf_test_secret_for_unit_tests_1234567890"
    raw_payload = json.dumps({
        "type": "PAYMENT_SUCCESS_WEBHOOK",
        "event_time": "2026-12-01T03:00:00+05:30",
        "data": {
            "order": {"order_id": cf_order_id, "order_amount": buy_data["total_amount"]},
            "payment": {"cf_payment_id": "88776655", "payment_amount": buy_data["total_amount"], "payment_group": "upi"},
        }
    }, separators=(',', ':'))
    ts = str(int(time.time() * 1000))
    signature = hmac.new(secret.encode(), f"{ts}{raw_payload}".encode(), hashlib.sha256).digest()
    import base64
    sig_b64 = base64.b64encode(signature).decode()

    with patch("app.services.cashfree_service.get_cashfree_runtime_config") as mock_cfg:
        mock_cfg.return_value = {
            "configured": True,
            "secret_key": secret,
            "app_id": "dummy_id",
            "env": "SANDBOX",
            "api_version": "2026-01-01",
            "checkout_mode": "sandbox",
            "platform_commission_percent": 2.5,
            "buyer_platform_fee_percent": 1.0,
            "frontend_base_url": "http://localhost:5173",
            "backend_public_url": "http://127.0.0.1:8000",
            "reason": None
        }
        wh_res = client.post("/api/payments/cashfree/webhook", content=raw_payload, headers={
            "x-webhook-signature": sig_b64,
            "x-webhook-timestamp": ts,
            "Content-Type": "application/json"
        })
        assert wh_res.status_code == 200

    # 6. Verify inventory was atomically deducted: 10 - 3 = 7 remaining
    list_after = client.get(f"/api/listings/{listing_id}").json()
    assert list_after["remaining_quantity"] == 7.0
    assert list_after["status"] == "PARTIALLY_SOLD"

    # 7. Farmer checks incoming orders
    inc_res = client.get("/api/payments/farmer/incoming-orders", headers=f_headers)
    assert inc_res.status_code == 200
    farmer_orders = inc_res.json()
    matching_order = next((o for o in farmer_orders if o["id"] == tx_id), None)
    assert matching_order is not None
    assert matching_order["order_source"] == "DIRECT_PURCHASE"
    assert matching_order["payment_status"] == "Paid"

    # 8. Farmer updates delivery status to READY_FOR_PICKUP
    up_status = client.post(
        f"/api/payments/farmer/orders/{tx_id}/status",
        json={"delivery_status": "READY_FOR_PICKUP", "notes": "Packed in standard jute sacks"},
        headers=f_headers
    )
    assert up_status.status_code == 200
    assert up_status.json()["delivery_status"] == "READY_FOR_PICKUP"

    # 9. Buyer checks my purchases
    purch_res = client.get("/api/payments/buyer/purchases", headers=b_headers)
    assert purch_res.status_code == 200
    buyer_purchases = purch_res.json()
    assert any(p["id"] == tx_id for p in buyer_purchases)


def test_dummy_data_removal_and_genuine_users():
    """Verify that dummy seed users (.demo emails) are absent and genuine accounts are intact."""
    db = SessionLocal()
    try:
        # Check no .demo accounts exist
        demo_users = db.query(User).filter(User.email.like("%@agriconnect.demo")).all()
        assert len(demo_users) == 0

        # Check genuine accounts exist
        genuine_names = ["arpitha", "pragna M D", "navya", "ramesh", "lavanya", "roopesh", "suresh", "manoj"]
        for gname in genuine_names:
            u = db.query(User).filter(User.name == gname).first()
            assert u is not None, f"Genuine user {gname} must be preserved!"
    finally:
        db.close()


def test_downloadable_invoices_and_access_security():
    """Verify automatic PDF invoice generation strictly on verified Cashfree PAID payments, ownership 403, unpaid rejection, and duplicate idempotency."""
    from app.models.models import Invoice, PaymentRecord

    f_headers = {"Authorization": f"Bearer {test_state['farmer_token']}"}
    b_headers = {"Authorization": f"Bearer {test_state['buyer_token']}"}
    t_headers = {"Authorization": f"Bearer {test_state['transport_token']}"}
    a_headers = {"Authorization": f"Bearer {test_state['admin_token']}"}

    # 1. Farmer & Buyer each have verified paid invoices in /api/invoices/my
    b_invs = client.get("/api/invoices/my", headers=b_headers)
    assert b_invs.status_code == 200
    assert len(b_invs.json()) >= 1
    sample_inv = b_invs.json()[0]
    inv_id = sample_inv["id"]
    assert sample_inv["payment_status"] in ("PAID", "PARTIALLY_REFUNDED", "REFUNDED")
    assert sample_inv["settlement_status"] in ("NOT_ENABLED", "PENDING", "NOT_APPLICABLE", "VENDOR_NOT_ONBOARDED", "SETTLED")
    assert "private_storage" not in sample_inv.get("download_url", "")

    # 2. Buyer downloads PDF -> %PDF- magic bytes and no /uploads public path
    dl_b = client.get(f"/api/invoices/{inv_id}/download", headers=b_headers)
    assert dl_b.status_code == 200
    assert "application/pdf" in dl_b.headers.get("content-type", "")
    assert dl_b.content.startswith(b"%PDF-")

    # 3. Admin can list & download
    adm_invs = client.get(f"/api/invoices/admin/list?search={sample_inv['invoice_number']}", headers=a_headers)
    assert adm_invs.status_code == 200
    assert any(i["id"] == inv_id for i in adm_invs.json())
    assert client.get(f"/api/invoices/{inv_id}/download", headers=a_headers).status_code == 200

    # 4. Ownership enforcement: Unrelated user (Transporter) gets 403 Forbidden
    assert client.get(f"/api/invoices/{inv_id}", headers=t_headers).status_code == 403
    assert client.get(f"/api/invoices/{inv_id}/download", headers=t_headers).status_code == 403

    # 5. Unpaid/Failed payment CANNOT generate or return a paid invoice
    db = SessionLocal()
    unpaid_pid = None
    try:
        unpaid_row = PaymentRecord(
            internal_payment_ref=f"UNPAID_{uuid.uuid4().hex[:8].upper()}",
            payment_type="CROP_DIRECT_PURCHASE",
            payer_user_id=test_state["buyer_id"],
            seller_user_id=test_state["farmer_id"],
            base_amount=1000.0,
            total_amount=1010.0,
            currency="INR",
            cashfree_order_id=f"CF_UNPAID_{uuid.uuid4().hex[:8].upper()}",
            payment_status="FAILED",
        )
        db.add(unpaid_row)
        db.commit()
        db.refresh(unpaid_row)
        unpaid_pid = unpaid_row.id

        # Check unique invoice file lives outside static /uploads
        inv_db = db.query(Invoice).filter(Invoice.id == inv_id).first()
        assert inv_db is not None
        assert "private_storage" in inv_db.pdf_path.replace("\\", "/")
        assert "\\uploads\\" not in inv_db.pdf_path and "/uploads/" not in inv_db.pdf_path

        # Duplicate call to ensure_invoice_for_payment stays idempotent (still 1 Invoice row for payment_id)
        from app.services.invoice_service import InvoiceService
        paid_pmt = db.query(PaymentRecord).filter(PaymentRecord.id == inv_db.payment_id).first()
        inv_again = InvoiceService.ensure_invoice_for_payment(db, paid_pmt)
        assert inv_again.id == inv_db.id
        assert db.query(Invoice).filter(Invoice.payment_id == paid_pmt.id).count() == 1
    finally:
        db.close()

    unpaid_res = client.get(f"/api/invoices/by-payment/{unpaid_pid}", headers=b_headers)
    assert unpaid_res.status_code == 400


def test_separate_admin_registration_and_verification_security():
    """Verify magic-byte executable rejection, short-lived preview tokens, AdminRequest workflow, and Super Admin-only approval."""
    f_headers = {"Authorization": f"Bearer {test_state['farmer_token']}"}
    a_headers = {"Authorization": f"Bearer {test_state['admin_token']}"}
    sa_headers = {"Authorization": f"Bearer {test_state['super_admin_token']}"}

    # 1. Executable spoofed as .pdf (MZ PE binary header) MUST be rejected with 400
    exe_spoof = b"MZ\x90\x00\x03\x00\x00\x00ThisIsAnExecutable"
    bad_up = client.post(
        "/api/verification/documents",
        files={"file": ("malware_fake.pdf", exe_spoof, "application/pdf")},
        data={"document_type": "FARMER_GOV_ID"},
        headers=f_headers,
    )
    assert bad_up.status_code == 400

    # 2. Valid Farmer Kisan ID stored in private_storage + scoped preview_token works cleanly
    ok_up = client.post(
        "/api/verification/documents",
        files={"file": ("kisan_id.pdf", b"%PDF-1.4 Farmer Gov Kisan ID", "application/pdf")},
        data={"document_type": "FARMER_GOV_ID", "expiry_date": "2030-12-31"},
        headers=f_headers,
    )
    assert ok_up.status_code == 200
    doc_id = ok_up.json()["id"]

    tok_res = client.get(f"/api/verification/documents/{doc_id}/preview-token", headers=f_headers)
    assert tok_res.status_code == 200
    ptok = tok_res.json()["preview_token"]
    assert client.get(f"/api/verification/documents/{doc_id}/preview?preview_token={ptok}").status_code == 200
    # Unauthenticated preview without token returns 401
    assert client.get(f"/api/verification/documents/{doc_id}/preview").status_code == 401

    # 3. Separate Administrator Account Request submission with optional PDF document
    req_uid = uuid.uuid4().hex[:6]
    req_mobile = f"98{uuid.uuid4().int % 100000000:08d}"
    req_email = f"pending_admin_{req_uid}@gov.agri.in"
    admin_req_res = client.post(
        "/api/auth/admin-request",
        data={
            "name": f"Regional Officer {req_uid}",
            "email": req_email,
            "mobile": req_mobile,
            "password": "AdminReqPass123",
            "organization": "Karnataka Agricultural Marketing Board",
            "designation": "Compliance Administrator",
            "department": "Verification & Governance",
            "location": "Mysuru, Karnataka",
        },
        files={"file": ("appointment_order.pdf", b"%PDF-1.4 Official Appointment Order", "application/pdf")},
    )
    assert admin_req_res.status_code == 200
    req_data = admin_req_res.json()
    req_id = req_data["id"]
    assert req_data["status"] == "PENDING_REVIEW"
    assert req_data["request_code"].startswith("ADMREQ-")

    # 4. Pending Admin CANNOT log in (403 Forbidden with explicit status message)
    pending_login = client.post("/api/auth/login", json={"mobile_or_email": req_email, "password": "AdminReqPass123"})
    assert pending_login.status_code == 403

    # 5. Ordinary Admin (non-super-admin) CANNOT list or approve Admin Requests (403 Forbidden)
    assert client.get("/api/verification/admin/admin-requests", headers=a_headers).status_code == 403
    assert client.post(
        f"/api/verification/admin/admin-requests/{req_id}/action",
        json={"action": "APPROVE"},
        headers=a_headers,
    ).status_code == 403

    # 6. Super Admin CAN list requests, preview doc with scoped preview_token, and APPROVE
    sa_list = client.get("/api/verification/admin/admin-requests", headers=sa_headers)
    assert sa_list.status_code == 200
    assert any(r["id"] == req_id for r in sa_list.json()["requests"])

    sa_tok = client.get(f"/api/verification/admin/admin-requests/{req_id}/document-preview-token", headers=sa_headers)
    assert sa_tok.status_code == 200
    req_ptok = sa_tok.json()["preview_token"]
    assert client.get(
        f"/api/verification/admin/admin-requests/{req_id}/document-preview?preview_token={req_ptok}"
    ).status_code == 200

    # Reject without reason blocked with 400
    assert client.post(
        f"/api/verification/admin/admin-requests/{req_id}/action",
        json={"action": "REJECT"},
        headers=sa_headers,
    ).status_code == 400

    # Super Admin approves request -> Active ADMIN account created & login works cleanly
    app_res = client.post(
        f"/api/verification/admin/admin-requests/{req_id}/action",
        json={"action": "APPROVE", "notes": "Verified official appointment order"},
        headers=sa_headers,
    )
    assert app_res.status_code == 200
    assert app_res.json()["status"] == "APPROVED"
    assert app_res.json()["approved_user_id"] is not None

    approved_login = client.post("/api/auth/login", json={"mobile_or_email": req_email, "password": "AdminReqPass123"})
    assert approved_login.status_code == 200
    assert approved_login.json()["role"] == "ADMIN"
