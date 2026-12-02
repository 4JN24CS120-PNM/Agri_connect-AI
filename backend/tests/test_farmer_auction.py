"""Integration tests for Farmer Auction viewing, ownership enforcement, error states, and bid acceptance."""

import uuid

from fastapi.testclient import TestClient

from app.db.database import Base, SessionLocal, engine
from app.main import ensure_columns_exist, fastapi_app
from app.models.models import (
    Bid,
    CropListing,
    HandoverProtection,
    Invoice,
    InvoiceAuditLog,
    InvoiceItem,
    Notification,
    PaymentRecord,
    RewardsLedger,
    Transaction,
    User,
)

Base.metadata.create_all(bind=engine)
ensure_columns_exist()

client = TestClient(fastapi_app)


def _register_user(role: str, suffix: str):
    uid = uuid.uuid4().hex[:8]
    mobile = f"9{uuid.uuid4().int % 900000000 + 100000000}"[:10]
    res = client.post(
        "/api/auth/register",
        json={
            "name": f"Auction {role} {suffix} {uid}",
            "mobile": mobile,
            "email": f"auction_{role.lower()}_{uid}@example.com",
            "password": "TestPassword123",
            "role": role,
            "location": "Kolar, Karnataka",
            "business_name": f"Agro Traders {uid}" if role == "BUYER" else None,
        },
    )
    assert res.status_code == 200, res.text
    data = res.json()
    return data["user_id"], {"Authorization": f"Bearer {data['access_token']}"}


def test_farmer_auction_lifecycle_zero_bids_multiple_bids_auth_and_accept():
    farmer_a_id, farmer_a_headers = _register_user("FARMER", "Owner")
    farmer_b_id, farmer_b_headers = _register_user("FARMER", "Other")
    buyer_1_id, buyer_1_headers = _register_user("BUYER", "One")
    buyer_2_id, buyer_2_headers = _register_user("BUYER", "Two")
    listing_id = None

    try:
        # 1. Farmer A publishes a crop listing (check notification points to /farmer/bidding/{id})
        create_res = client.post(
            "/api/listings",
            json={
                "crop_name": "Organic Hybrid Maize",
                "category": "Grains",
                "quantity": 30.0,
                "unit": "quintal",
                "quality": "Grade A",
                "expected_price": 8690.0,
                "minimum_price": 8000.0,
                "harvest_date": "2026-12-01",
                "location": "Kolar, Karnataka",
                "description": "Sun dried maize produce",
                "allow_partial_sales": False,
            },
            headers=farmer_a_headers,
        )
        assert create_res.status_code == 200, create_res.text
        listing_id = create_res.json()["id"]

        # Verify generated notification uses canonical /farmer/bidding/:id route
        notifs = client.get("/api/notifications", headers=farmer_a_headers)
        assert notifs.status_code == 200
        assert any(
            n.get("link") == f"/farmer/bidding/{listing_id}"
            for n in notifs.json()
        )

        # 2. Auction with 0 bids returns complete details cleanly
        zero_auction = client.get(
            f"/api/listings/{listing_id}/auction",
            headers=farmer_a_headers,
        )
        assert zero_auction.status_code == 200, zero_auction.text
        zero_body = zero_auction.json()
        assert zero_body["listing"]["id"] == listing_id
        assert zero_body["listing"]["crop_name"] == "Organic Hybrid Maize"
        assert zero_body["listing"]["quality"] == "Grade A"
        assert zero_body["listing"]["quantity"] == 30.0
        assert zero_body["listing"]["minimum_price"] == 8000.0
        assert zero_body["listing"]["expected_price"] == 8690.0
        assert zero_body["listing"]["status"] == "OPEN"
        assert zero_body["listing"]["current_highest_bid"] == 0.0
        assert zero_body["total_bids"] == 0
        assert zero_body["bids"] == []

        # 3. Invalid / non-existent auction ID -> 404 "Auction not found"
        missing_res = client.get(
            "/api/listings/999999999/auction",
            headers=farmer_a_headers,
        )
        assert missing_res.status_code == 404
        assert "not found" in missing_res.json()["detail"].lower()

        # 4. Unauthorized access: unauthenticated (401), other farmer (403), buyer (403)
        unauth_res = client.get(f"/api/listings/{listing_id}/auction")
        assert unauth_res.status_code == 401

        other_farmer_res = client.get(
            f"/api/listings/{listing_id}/auction",
            headers=farmer_b_headers,
        )
        assert other_farmer_res.status_code == 403
        assert "access denied" in other_farmer_res.json()["detail"].lower()

        buyer_res = client.get(
            f"/api/listings/{listing_id}/auction",
            headers=buyer_1_headers,
        )
        assert buyer_res.status_code == 403
        assert "access denied" in buyer_res.json()["detail"].lower()

        # 5. Multiple buyers submit bids -> highest bid tracked, NOT auto-accepted
        bid1_res = client.post(
            "/api/bids",
            json={
                "listing_id": listing_id,
                "bid_amount": 8200.0,
                "requested_quantity": 30.0,
                "transport_arrangement": "Buyer Arranged",
            },
            headers=buyer_1_headers,
        )
        assert bid1_res.status_code == 200, bid1_res.text

        bid2_res = client.post(
            "/api/bids",
            json={
                "listing_id": listing_id,
                "bid_amount": 8500.0,
                "requested_quantity": 30.0,
                "transport_arrangement": "Platform Logistics",
            },
            headers=buyer_2_headers,
        )
        assert bid2_res.status_code == 200, bid2_res.text

        multi_auction = client.get(
            f"/api/listings/{listing_id}/auction",
            headers=farmer_a_headers,
        )
        assert multi_auction.status_code == 200
        multi_body = multi_auction.json()
        assert multi_body["total_bids"] == 2
        assert multi_body["listing"]["current_highest_bid"] == 8500.0
        assert multi_body["listing"]["status"] == "OPEN"
        assert [b["bid_amount"] for b in multi_body["bids"]] == [8500.0, 8200.0]
        assert all(b["status"] == "ACTIVE" for b in multi_body["bids"])

        # 6. Farmer explicitly accepts winning bid -> confirms order workflow
        winning_bid_id = multi_body["bids"][0]["id"]
        accept_res = client.post(
            f"/api/bids/{winning_bid_id}/accept",
            json={"notes": "Accepted highest buyer offer"},
            headers=farmer_a_headers,
        )
        assert accept_res.status_code == 200, accept_res.text
        tx = accept_res.json()
        assert tx["listing_id"] == listing_id
        assert tx["agreed_price"] == 8500.0
        assert tx["order_number"] or tx["receipt_number"]

        closed_auction = client.get(
            f"/api/listings/{listing_id}/auction",
            headers=farmer_a_headers,
        )
        assert closed_auction.status_code == 200
        assert closed_auction.json()["listing"]["status"] == "CLOSED"
    finally:
        db = SessionLocal()
        try:
            user_ids = [farmer_a_id, farmer_b_id, buyer_1_id, buyer_2_id]
            if listing_id is not None:
                tx_ids = [
                    t.id
                    for t in db.query(Transaction)
                    .filter(Transaction.listing_id == listing_id)
                    .all()
                ]
                if tx_ids:
                    inv_ids = [
                        i.id
                        for i in db.query(Invoice)
                        .filter(Invoice.crop_transaction_id.in_(tx_ids))
                        .all()
                    ]
                    if inv_ids:
                        db.query(InvoiceAuditLog).filter(
                            InvoiceAuditLog.invoice_id.in_(inv_ids)
                        ).delete(synchronize_session=False)
                        db.query(InvoiceItem).filter(
                            InvoiceItem.invoice_id.in_(inv_ids)
                        ).delete(synchronize_session=False)
                        db.query(Invoice).filter(Invoice.id.in_(inv_ids)).delete(
                            synchronize_session=False
                        )
                    db.query(HandoverProtection).filter(
                        HandoverProtection.transaction_id.in_(tx_ids)
                    ).delete(synchronize_session=False)
                    db.query(PaymentRecord).filter(
                        PaymentRecord.crop_transaction_id.in_(tx_ids)
                    ).delete(synchronize_session=False)
                    db.query(Transaction).filter(
                        Transaction.id.in_(tx_ids)
                    ).delete(synchronize_session=False)
                db.query(Bid).filter(Bid.listing_id == listing_id).delete(
                    synchronize_session=False
                )
                db.query(CropListing).filter(CropListing.id == listing_id).delete(
                    synchronize_session=False
                )
            db.query(Notification).filter(Notification.user_id.in_(user_ids)).delete(
                synchronize_session=False
            )
            db.query(RewardsLedger).filter(RewardsLedger.farmer_id.in_(user_ids)).delete(
                synchronize_session=False
            )
            for u in db.query(User).filter(User.id.in_(user_ids)).all():
                db.delete(u)
            db.commit()
        finally:
            db.close()
