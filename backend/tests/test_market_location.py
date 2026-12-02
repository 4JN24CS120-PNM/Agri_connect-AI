"""Comprehensive tests for Automatic GPS + Manual Location Input in Market Intelligence.

Covers all required behaviors using genuine location & market records (zero dummy prices/locations):
1. GPS reverse geocoding & nearby mandi distance calculation (only when actual coordinates exist).
2. Reverse geocoding failure / timeout handling.
3. Manual state and state-filtered district selection + invalid combination rejection.
4. District-dependent taluk selection (supported vs unsupported without fabrication).
5. Manual mandi selection from actual available records + rejection of invented/mismatched mandis.
6. Switching from GPS to manual location (ensures manual selection is never marked GPS-verified).
7. No available mandi records (e.g. Haveri, Karnataka / Kamrup, Assam).
8. No available crop prices at a real mandi (e.g. Malur, Kolar for Tomato) + alternative markets.
9. Farmer profile location integration (separate storage, never overwrites saved profile automatically).
"""

import uuid
from unittest.mock import MagicMock, patch

import httpx
from fastapi.testclient import TestClient

from app.db.database import Base, SessionLocal, engine
from app.main import ensure_columns_exist, fastapi_app
from app.models.models import FarmerProfile, MarketIntelligencePreference, RewardsLedger, User
from app.services.market_location_service import haversine_km

Base.metadata.create_all(bind=engine)
ensure_columns_exist()

client = TestClient(fastapi_app)


def test_manual_state_district_and_taluk_cascade():
    # 1. States list includes genuine Indian states
    root_cat = client.get("/api/market-prices/locations/catalog")
    assert root_cat.status_code == 200
    root_data = root_cat.json()
    assert "Karnataka" in root_data["states"]
    assert "Maharashtra" in root_data["states"]
    assert "Assam" in root_data["states"]

    # 2. State -> District filtering & District-dependent Taluk selection (Kolar vs Mysuru vs Nashik)
    kolar_cat = client.get(
        "/api/market-prices/locations/catalog",
        params={"state": "Karnataka", "district": "Kolar"},
    ).json()
    assert "Kolar" in kolar_cat["districts"]
    assert "Mysuru" in kolar_cat["districts"]
    assert "Nashik" not in kolar_cat["districts"]
    assert kolar_cat["taluks_supported"] is True
    assert "Bangarapet" in kolar_cat["taluks"]
    assert "Malur" in kolar_cat["taluks"]
    assert "Hunsur" not in kolar_cat["taluks"]

    mysuru_cat = client.get(
        "/api/market-prices/locations/catalog",
        params={"state": "Karnataka", "district": "Mysuru"},
    ).json()
    assert mysuru_cat["taluks_supported"] is True
    assert "Hunsur" in mysuru_cat["taluks"]
    assert "Nanjangud" in mysuru_cat["taluks"]
    assert "Bangarapet" not in mysuru_cat["taluks"]

    nashik_cat = client.get(
        "/api/market-prices/locations/catalog",
        params={"state": "Maharashtra", "district": "Nashik"},
    ).json()
    assert nashik_cat["taluks_supported"] is True
    assert "Niphad" in nashik_cat["taluks"]

    # 3. Unsupported district taluk lookup offline/empty never invents fake taluks
    with patch("app.services.market_location_service._fetch_taluks_from_nominatim", return_value=[]):
        unsup = client.get(
            "/api/market-prices/locations/catalog",
            params={"state": "Assam", "district": "Kamrup"},
        ).json()
        assert unsup["taluks_supported"] is False
        assert unsup["taluks"] == []


def test_location_validation_rejects_mismatches_and_invented_mandis():
    # Invalid State + District combination (Kolar is not in Maharashtra)
    bad_dist = client.post(
        "/api/market-prices/locations/validate",
        json={"state": "Maharashtra", "district": "Kolar"},
    )
    assert bad_dist.status_code == 200
    assert bad_dist.json()["valid"] is False
    assert any("does not belong" in err for err in bad_dist.json()["errors"])
    assert bad_dist.json()["normalized_district"] is None

    # Invented / non-existent mandi must be rejected (never silently substituted)
    bad_mkt = client.post(
        "/api/market-prices/locations/validate",
        json={"state": "Karnataka", "district": "Kolar", "market_name": "Fake Invented APMC"},
    )
    assert bad_mkt.status_code == 200
    assert bad_mkt.json()["valid"] is False
    assert any("does not exist" in err for err in bad_mkt.json()["errors"])
    assert bad_mkt.json()["normalized_market"] is None

    # Cross-district mandi mismatch (Lasalgaon APMC is in Nashik, not Kolar)
    cross_mkt = client.post(
        "/api/market-prices/locations/validate",
        json={"state": "Karnataka", "district": "Kolar", "market_name": "Lasalgaon APMC"},
    )
    assert cross_mkt.status_code == 200
    assert cross_mkt.json()["valid"] is False

    # Valid State + District + Actual Mandi succeeds
    good = client.post(
        "/api/market-prices/locations/validate",
        json={"state": "Karnataka", "district": "Kolar", "market_name": "Malur"},
    )
    assert good.status_code == 200
    assert good.json()["valid"] is True
    assert good.json()["normalized_state"] == "Karnataka"
    assert good.json()["normalized_district"] == "Kolar"
    assert good.json()["normalized_market"] == "Malur"


def test_gps_reverse_geocoding_success_and_failure_handling():
    # 1. Valid GPS reverse geocode response (mocking Nominatim HTTP response cleanly)
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.raise_for_status = MagicMock()
    mock_resp.json.return_value = {
        "address": {
            "village": "Kotamgaon",
            "county": "Niphad Taluka",
            "state_district": "Nashik",
            "state": "Maharashtra",
            "postcode": "422306",
            "country_code": "in",
        }
    }
    mock_client = MagicMock()
    mock_client.__enter__.return_value.get.return_value = mock_resp

    with patch("app.services.market_location_service.httpx.Client", return_value=mock_client):
        res = client.post(
            "/api/market-prices/location/reverse-geocode",
            json={"latitude": 20.1450, "longitude": 74.2297},
        )
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "OK"
        assert data["is_gps_verified"] is True
        assert data["village_or_city"] == "Kotamgaon"
        assert data["taluk"] == "Niphad"
        assert data["district"] == "Nashik"
        assert data["state"] == "Maharashtra"
        assert "20.145" not in (data["display_address"] or "")

    # 2. Timeout failure returns FAILED honestly without crashing or inventing fallback
    timeout_client = MagicMock()
    timeout_client.__enter__.return_value.get.side_effect = httpx.TimeoutException("Timed out")
    with patch("app.services.market_location_service.httpx.Client", return_value=timeout_client):
        fail_res = client.post(
            "/api/market-prices/location/reverse-geocode",
            json={"latitude": 13.1362, "longitude": 78.1291},
        )
        assert fail_res.status_code == 200
        fail_data = fail_res.json()
        assert fail_data["status"] == "FAILED"
        assert fail_data["is_gps_verified"] is False
        assert "manually" in (fail_data["message"] or "").lower()


def test_nearby_mandis_distance_only_with_real_coordinates_and_no_mandis_case():
    # 1. District with zero mandi records (Haveri, Karnataka / Kamrup, Assam)
    no_mandis = client.post(
        "/api/market-prices/nearby-mandis",
        json={"state": "Assam", "district": "Kamrup", "crop_name": "Tomato"},
    )
    assert no_mandis.status_code == 200
    assert no_mandis.json()["status"] == "NO_MANDIS"
    assert no_mandis.json()["mandis"] == []

    # 2. Without coordinates -> distances MUST NOT be calculated (distance_km is None)
    no_coords = client.post(
        "/api/market-prices/nearby-mandis",
        json={"state": "Karnataka", "district": "Kolar", "crop_name": "Tomato"},
    )
    assert no_coords.status_code == 200
    nc_data = no_coords.json()
    assert nc_data["status"] == "OK"
    assert nc_data["coordinates_used"] is False
    assert len(nc_data["mandis"]) >= 4
    assert all(m["distance_km"] is None and m["coordinates_available"] is False for m in nc_data["mandis"])

    # 3. With real GPS coordinates and real geocoded mandi coordinates -> Haversine distance calculated accurately
    def _fake_geocode(db, *, state, raw_district, canonical_district, market_name, allow_network=True):
        if market_name == "Kolar":
            return 13.1362, 78.1291, True
        if market_name == "Bangarpet":
            return 12.9882, 78.1813, True
        return None, None, False

    with patch("app.services.market_location_service._get_or_geocode_mandi", side_effect=_fake_geocode):
        with_coords = client.post(
            "/api/market-prices/nearby-mandis",
            json={
                "state": "Karnataka",
                "district": "Kolar",
                "crop_name": "Tomato",
                "latitude": 13.1000,
                "longitude": 78.1300,
            },
        )
        assert with_coords.status_code == 200
        wc_data = with_coords.json()
        assert wc_data["coordinates_used"] is True
        kolar_m = next(m for m in wc_data["mandis"] if m["market_name"] == "Kolar")
        assert kolar_m["coordinates_available"] is True
        assert kolar_m["distance_km"] == haversine_km(13.1000, 78.1300, 13.1362, 78.1291)
        # Mandis without coordinates must keep distance_km=None (never fabricated)
        malur_m = next((m for m in wc_data["mandis"] if m["market_name"] == "Malur"), None)
        if malur_m:
            assert malur_m["coordinates_available"] is False
            assert malur_m["distance_km"] is None


def test_market_intelligence_available_and_unavailable_crop_prices():
    # 1. Malur is a real mandi in Kolar, Karnataka, but has NO Tomato prices in OGD dataset
    no_crop = client.get(
        "/api/market-prices/intelligence",
        params={"crop_name": "Tomato", "state": "Karnataka", "district": "Kolar", "market_name": "Malur"},
    )
    assert no_crop.status_code == 200
    nc_json = no_crop.json()
    assert nc_json["status"] == "NO_MARKET_PRICE_DATA"
    assert nc_json["records"] == []
    assert "No verified price data exists" in nc_json["message"]
    # Alternative available markets in Kolar/Karnataka that DO have Tomato prices are surfaced
    alt_names = [a["market_name"] for a in nc_json["alternative_markets_with_prices"]]
    assert any(name in alt_names for name in ("Kolar", "Chintamani", "Kolar APMC Mandi"))

    # 2. Kolar + Tomato has verified prices with min, max, modal, reporting_date, source
    has_crop = client.get(
        "/api/market-prices/intelligence",
        params={"crop_name": "Tomato", "state": "Karnataka", "district": "Kolar", "market_name": "Kolar"},
    )
    assert has_crop.status_code == 200
    hc_json = has_crop.json()
    assert hc_json["status"] == "OK"
    assert len(hc_json["records"]) >= 1
    rec0 = hc_json["records"][0]
    assert rec0["min_price"] is not None
    assert rec0["max_price"] is not None
    assert rec0["modal_price"] is not None
    assert rec0["reporting_date"]
    assert rec0["source"]

    # 3. District with no mandis in dataset (Haveri, Karnataka) -> NO_MANDIS_IN_LOCATION
    no_mandi = client.get(
        "/api/market-prices/intelligence",
        params={"crop_name": "Tomato", "state": "Karnataka", "district": "Haveri"},
    )
    assert no_mandi.status_code == 200
    assert no_mandi.json()["status"] == "NO_MANDIS_IN_LOCATION"
    assert no_mandi.json()["records"] == []

    # 4. Recommendation scoped to unavailable market must fail honestly with 404 (no fake fallback)
    bad_rec = client.post(
        "/api/market-prices/recommend",
        json={
            "crop_name": "Tomato",
            "quantity": 10.0,
            "farmer_location": "Malur, Kolar, Karnataka",
            "state": "Karnataka",
            "district": "Kolar",
            "market_name": "Malur",
        },
    )
    assert bad_rec.status_code == 404


def test_profile_location_integration_and_gps_to_manual_switch_privacy():
    uid = uuid.uuid4().hex[:6]
    mobile = f"96{uuid.uuid4().int % 100000000:08d}"
    reg = client.post(
        "/api/auth/register",
        json={
            "name": f"Test Farmer {uid}",
            "mobile": mobile,
            "email": f"mi_loc_{uid}@example.com",
            "password": "TestPassword123",
            "role": "FARMER",
            "location": "Hunsur, Mysuru, Karnataka",
            "village": "Hunsur",
            "taluk": "Hunsur",
            "district": "Mysuru",
            "state": "Karnataka",
        },
    )
    assert reg.status_code == 200
    token = reg.json()["access_token"]
    user_id = reg.json()["user_id"]
    headers = {"Authorization": f"Bearer {token}"}

    try:
        # 1. Verify profile address saved with taluk
        me_before = client.get("/api/auth/me", headers=headers).json()
        assert me_before["farmer_profile"]["village"] == "Hunsur"
        assert me_before["farmer_profile"]["taluk"] == "Hunsur"
        assert me_before["farmer_profile"]["district"] == "Mysuru"
        assert me_before["farmer_profile"]["state"] == "Karnataka"

        # 2. Save GPS Market Intelligence preference separately -> never stores raw coordinates
        gps_pref = client.put(
            "/api/market-prices/location-preference",
            json={
                "selection_mode": "gps",
                "is_gps_verified": True,
                "state": "Karnataka",
                "district": "Kolar",
                "taluk": "Kolar",
                "village": "Vibhutipura",
                "market_name": "Kolar",
                "location_label": "Vibhutipura, Kolar, Karnataka",
            },
            headers=headers,
        )
        assert gps_pref.status_code == 200
        assert gps_pref.json()["is_gps_verified"] is True
        assert gps_pref.json()["selection_mode"] == "gps"

        # 3. Saved FarmerProfile MUST remain untouched (still Hunsur / Mysuru)!
        me_after_gps = client.get("/api/auth/me", headers=headers).json()
        assert me_after_gps["farmer_profile"]["village"] == "Hunsur"
        assert me_after_gps["farmer_profile"]["district"] == "Mysuru"

        # 4. Switch to manual selection -> backend strictly enforces is_gps_verified=False even if caller sends True!
        man_pref = client.put(
            "/api/market-prices/location-preference",
            json={
                "selection_mode": "manual",
                "is_gps_verified": True,  # Attempt to spoof GPS verified on manual mode
                "state": "Maharashtra",
                "district": "Nashik",
                "taluk": "Niphad",
                "village": "Lasalgaon",
                "market_name": "Lasalgaon APMC",
                "location_label": "Lasalgaon APMC, Lasalgaon, Niphad, Nashik, Maharashtra",
            },
            headers=headers,
        )
        assert man_pref.status_code == 200
        assert man_pref.json()["selection_mode"] == "manual"
        assert man_pref.json()["is_gps_verified"] is False

        # Saved FarmerProfile STILL untouched!
        me_after_man = client.get("/api/auth/me", headers=headers).json()
        assert me_after_man["farmer_profile"]["village"] == "Hunsur"
        assert me_after_man["farmer_profile"]["district"] == "Mysuru"

        # 5. Preference GET returns latest separate selection
        got_pref = client.get("/api/market-prices/location-preference", headers=headers)
        assert got_pref.status_code == 200
        assert got_pref.json()["has_saved_preference"] is True
        assert got_pref.json()["market_name"] == "Lasalgaon APMC"
        assert got_pref.json()["is_gps_verified"] is False

        # 6. Explicit opt-in profile update via PUT /api/auth/me works cleanly when farmer asks for it
        explicit_upd = client.put(
            "/api/auth/me",
            json={
                "location": "Lasalgaon, Niphad, Nashik, Maharashtra",
                "village": "Lasalgaon",
                "taluk": "Niphad",
                "district": "Nashik",
                "state": "Maharashtra",
            },
            headers=headers,
        )
        assert explicit_upd.status_code == 200
        assert explicit_upd.json()["farmer_profile"]["taluk"] == "Niphad"
        assert explicit_upd.json()["farmer_profile"]["district"] == "Nashik"
    finally:
        # Clean up ephemeral test user & preference cleanly so DB stays pristine
        db = SessionLocal()
        try:
            db.query(MarketIntelligencePreference).filter(
                MarketIntelligencePreference.user_id == user_id
            ).delete(synchronize_session=False)
            db.query(RewardsLedger).filter(
                RewardsLedger.farmer_id == user_id
            ).delete(synchronize_session=False)
            u = db.query(User).filter(User.id == user_id).first()
            if u:
                db.delete(u)
            db.commit()
        finally:
            db.close()
