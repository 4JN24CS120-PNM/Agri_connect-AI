"""Genuine Indian Location, Reverse Geocoding, Mandi Catalog, and Distance Service for Market Intelligence.

Strict non-fabrication policy:
- Never invents unavailable states, districts, taluks, villages, mandis, coordinates, or prices.
- Never silently substitutes a random location when a selected district/market has no records.
- Calculates distances strictly via Haversine ONLY when actual coordinates are available.
- Keeps farmer precise GPS coordinates ephemeral & private (never stored in saved preferences or profile).
"""

from __future__ import annotations

import json
import logging
import math
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set, Tuple

import httpx
from sqlalchemy.orm import Session

from app.models.models import (
    IndianAdminLocationCache,
    LiveMarketObservation,
    MandiLocationCache,
    MarketIntelligencePreference,
    MarketPrice,
)
from app.services.agmarknet_provider import fetch_ogd_agmarknet_xml
from app.services.india_admin_data import (
    OFFICIAL_DISTRICTS_BY_STATE,
    OFFICIAL_INDIAN_STATES,
    SUPPORTED_TALUKS_BY_DISTRICT,
    district_match_keys,
    normalize_district_name,
    normalize_state_name,
    normalize_taluk_name,
    state_match_keys,
)
from app.services.market_price_service import _obs_to_dict
from app.services.market_price_validator import (
    STALE_THRESHOLD_DAYS,
    commodity_matches_query,
    current_ist_date,
    parse_reporting_date,
    validate_and_normalize_record,
)

logger = logging.getLogger(__name__)

NOMINATIM_BASE_URL = "https://nominatim.openstreetmap.org"
POSTAL_PIN_BASE_URL = "https://api.postalpincode.in"
GEO_HEADERS = {
    "User-Agent": "AgriConnect-AI/1.0 (https://agriconnect.local; support@agriconnect.local)",
    "Accept": "application/json",
    "Accept-Language": "en",
}

SETTLEMENT_ADDR_TYPES = {
    "city",
    "town",
    "village",
    "hamlet",
    "suburb",
    "municipality",
    "county",
    "state_district",
    "marketplace",
    "locality",
    "neighbourhood",
}


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute great-circle Haversine distance in kilometers between two real WGS84 coordinates."""
    r = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return round(r * c, 1)


def _crop_matches(record_crop: str, query_crop: str) -> Tuple[bool, int]:
    """Match crop name strictly via validator, plus token match for compound DB crops like 'Basmati Rice'."""
    ok, rank = commodity_matches_query(record_crop, query_crop)
    if ok:
        return True, rank
    q = re.sub(r"\s+", " ", (query_crop or "").strip().lower())
    c = re.sub(r"\s+", " ", (record_crop or "").strip().lower())
    if not q or not c:
        return False, 0
    if q in c and len(q) >= 4:
        return True, 60
    return False, 0


def _market_names_match(a: Optional[str], b: Optional[str]) -> bool:
    if not a or not b:
        return False
    na = re.sub(r"\s+", " ", a.strip().lower())
    nb = re.sub(r"\s+", " ", b.strip().lower())
    if na == nb:
        return True
    # Also match stripping trailing APMC/Mandi suffix only when comparing base market names cleanly
    strip_pat = r"\b(apmc|mandi|market yard|marketing yard|krishi mandi)\b"
    sa = re.sub(r"\s+", " ", re.sub(strip_pat, "", na)).strip(" ,-")
    sb = re.sub(r"\s+", " ", re.sub(strip_pat, "", nb)).strip(" ,-")
    return bool(sa and sb and sa == sb)


def collect_genuine_market_records(db: Optional[Session]) -> List[Dict[str, Any]]:
    """Collect genuine physical mandi price records from OGD XML, retained LiveMarketObservation, and non-demo MarketPrice rows.

    Strictly excludes demo records (`is_demo_data=True`) and national summary aggregates (`All India`).
    """
    dedup: Dict[Tuple[str, str, str, str, str], Dict[str, Any]] = {}

    def _add_record(rec: Dict[str, Any]) -> None:
        st_raw = (rec.get("state") or "").strip()
        dist_raw = (rec.get("district") or "").strip()
        mkt_raw = (rec.get("market_name") or "").strip()
        crop_raw = (rec.get("crop_name") or "").strip()
        if not st_raw or not dist_raw or not mkt_raw or not crop_raw:
            return
        if st_raw.lower() == "all india" or rec.get("price_basis") == "NATIONAL_WEIGHTED_AVG":
            return

        canon_st = normalize_state_name(st_raw) or st_raw
        canon_dist = normalize_district_name(dist_raw, canon_st) or dist_raw
        rec_copy = dict(rec)
        rec_copy["canonical_state"] = canon_st
        rec_copy["canonical_district"] = canon_dist
        rec_copy["raw_state"] = st_raw
        rec_copy["raw_district"] = dist_raw

        key = (
            crop_raw.lower(),
            canon_st.lower(),
            dist_raw.lower(),
            mkt_raw.lower(),
            str(rec.get("reporting_date") or ""),
        )
        existing = dedup.get(key)
        if existing is None:
            dedup[key] = rec_copy
        elif rec_copy.get("source_key") == "ogd_agmarknet_xml" and existing.get("source_key") != "ogd_agmarknet_xml":
            dedup[key] = rec_copy

    # 1. Retained verified online observations from DB
    if db is not None:
        try:
            obs_rows = (
                db.query(LiveMarketObservation)
                .filter(LiveMarketObservation.price_basis == "MANDI_RANGE")
                .all()
            )
            for obs in obs_rows:
                _add_record(_obs_to_dict(obs))
        except Exception as exc:
            logger.warning("Failed reading LiveMarketObservation: %s", exc)

    # 2. Live/cached OGD XML (gives all 665+ mandis across 303 districts and 25 states)
    try:
        ogd_res = fetch_ogd_agmarknet_xml(force_refresh=False)
        if ogd_res.connected and ogd_res.records:
            for raw in ogd_res.records:
                norm = validate_and_normalize_record(raw)
                if norm is not None:
                    norm["retrieved_at"] = ogd_res.fetched_at
                    _add_record(norm)
    except Exception as exc:
        logger.warning("OGD XML load skipped in location catalog: %s", exc)

    # 3. Genuine non-demo MarketPrice rows (e.g. CSV-imported or verified non-demo DB records)
    if db is not None:
        try:
            today = current_ist_date()
            mp_rows = (
                db.query(MarketPrice)
                .filter(MarketPrice.is_demo_data == False)  # noqa: E712
                .all()
            )
            for mp in mp_rows:
                parsed_dt = parse_reporting_date(mp.reporting_date, today=today)
                age_days = max(0, (today - parsed_dt).days) if parsed_dt else 0
                is_stale = age_days > STALE_THRESHOLD_DAYS
                _add_record(
                    {
                        "record_hash": mp.record_hash or f"db_{mp.id}",
                        "crop_name": mp.crop_name,
                        "variety": mp.variety,
                        "grade": mp.grade,
                        "min_price": mp.min_price,
                        "max_price": mp.max_price,
                        "modal_price": mp.modal_price,
                        "unit": mp.unit or "Quintal",
                        "currency": mp.currency or "INR",
                        "price_basis": "MANDI_RANGE",
                        "market_name": mp.market_name,
                        "district": mp.district,
                        "state": mp.state,
                        "reporting_date": mp.reporting_date,
                        "raw_reporting_date": mp.reporting_date,
                        "age_days": age_days,
                        "is_stale": is_stale,
                        "stale_warning": None,
                        "missing_fields": [],
                        "source": mp.source or "Verified Market Record",
                        "source_key": mp.source_type or "verified_db",
                        "source_url": mp.source_url or "",
                        "retrieved_at": mp.retrieved_at or mp.imported_at,
                    }
                )
        except Exception as exc:
            logger.warning("Failed reading MarketPrice rows: %s", exc)

    return list(dedup.values())


def _build_mandi_directory(records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Aggregate market records into unique actual mandis with crops and latest reporting date."""
    mandis: Dict[Tuple[str, str, str], Dict[str, Any]] = {}
    for rec in records:
        st = rec["canonical_state"]
        dist = rec["canonical_district"]
        raw_dist = rec["raw_district"]
        mkt = rec["market_name"]
        key = (st.lower(), raw_dist.lower(), mkt.lower())
        entry = mandis.get(key)
        if entry is None:
            entry = {
                "market_name": mkt,
                "district": dist,
                "raw_district": raw_dist,
                "state": st,
                "crops": set(),
                "latest_reporting_date": rec.get("reporting_date"),
                "source": rec.get("source"),
            }
            mandis[key] = entry
        entry["crops"].add(rec["crop_name"])
        rep = rec.get("reporting_date") or ""
        if rep > (entry["latest_reporting_date"] or ""):
            entry["latest_reporting_date"] = rep

    result: List[Dict[str, Any]] = []
    for item in mandis.values():
        result.append(
            {
                "market_name": item["market_name"],
                "district": item["district"],
                "raw_district": item["raw_district"],
                "state": item["state"],
                "crops": sorted(item["crops"]),
                "crops_count": len(item["crops"]),
                "latest_reporting_date": item["latest_reporting_date"],
                "source": item["source"],
            }
        )
    result.sort(key=lambda m: (m["state"], m["district"], m["market_name"]))
    return result


def _fetch_taluks_from_nominatim(state: str, district: str) -> List[str]:
    """Query OpenStreetMap Nominatim for genuine administrative sub-districts (taluks/tehsils) in a district."""
    found: List[str] = []
    seen: Set[str] = set()
    for term in ("taluk", "taluka", "tahsil", "mandal"):
        try:
            with httpx.Client(timeout=httpx.Timeout(connect=4.0, read=6.0, write=4.0, pool=4.0), headers=GEO_HEADERS) as client:
                resp = client.get(
                    f"{NOMINATIM_BASE_URL}/search",
                    params={
                        "q": f"{term}, {district}, {state}, India",
                        "format": "jsonv2",
                        "limit": 25,
                        "addressdetails": 1,
                        "countrycodes": "in",
                    },
                )
                if resp.status_code != 200:
                    continue
                items = resp.json()
                if not isinstance(items, list):
                    continue
                st_keys = state_match_keys(state)
                dist_keys = district_match_keys(district, state)
                for it in items:
                    if it.get("addresstype") != "county":
                        continue
                    addr = it.get("address") or {}
                    addr_state = (addr.get("state") or "").strip().lower()
                    if addr_state and addr_state not in st_keys and normalize_state_name(addr_state) != normalize_state_name(state):
                        continue
                    addr_dist = normalize_district_name(addr.get("state_district") or addr.get("district"), state) or ""
                    if addr_dist and addr_dist.lower() not in dist_keys and district.lower() not in addr_dist.lower():
                        continue
                    raw_name = it.get("name") or addr.get("county")
                    cleaned = normalize_taluk_name(raw_name)
                    if cleaned and cleaned.lower() not in seen:
                        seen.add(cleaned.lower())
                        found.append(cleaned)
                if found:
                    break
        except Exception as exc:
            logger.info("Nominatim taluk lookup skipped for %s, %s: %s", district, state, exc)
            break
    return sorted(found)


def get_taluks_for_district(db: Optional[Session], state: str, district: str) -> Tuple[List[str], bool, str]:
    """Return genuine taluks for (state, district) where supported."""
    canon_st = normalize_state_name(state) or state.strip()
    canon_dist = normalize_district_name(district, canon_st) or district.strip()

    # 1. Direct official supported taluk map
    direct = SUPPORTED_TALUKS_BY_DISTRICT.get((canon_st, canon_dist))
    if direct:
        return list(direct), True, "Official Indian LGD / Revenue Sub-districts"

    # 2. Cached Nominatim taluk lookup in DB
    cache_key = f"{canon_st.lower()}|{canon_dist.lower()}"
    if db is not None:
        try:
            row = db.query(IndianAdminLocationCache).filter(IndianAdminLocationCache.cache_key == cache_key).first()
            if row is not None:
                taluks = json.loads(row.taluks_json or "[]")
                return taluks, bool(taluks), row.source or "OpenStreetMap Nominatim"
        except Exception as exc:
            logger.warning("Failed reading taluk cache: %s", exc)

    # 3. Live Nominatim discovery (cached even if empty so unsupported districts don't re-hit network repeatedly)
    fetched = _fetch_taluks_from_nominatim(canon_st, canon_dist)
    if db is not None and fetched:
        try:
            row = IndianAdminLocationCache(
                cache_key=cache_key,
                state=canon_st,
                district=canon_dist,
                taluks_json=json.dumps(fetched),
                source="OpenStreetMap Nominatim",
            )
            db.add(row)
            db.commit()
        except Exception:
            try:
                db.rollback()
            except Exception:
                pass
    return fetched, bool(fetched), "OpenStreetMap Nominatim" if fetched else "Not available for this district"


def get_location_catalog(
    db: Optional[Session],
    *,
    state: Optional[str] = None,
    district: Optional[str] = None,
) -> Dict[str, Any]:
    """Return genuine states, state-filtered districts, district-filtered taluks (where supported), and actual mandis."""
    records = collect_genuine_market_records(db)
    mandis_all = _build_mandi_directory(records)

    state_set: Dict[str, str] = {s.lower(): s for s in OFFICIAL_INDIAN_STATES}
    for m in mandis_all:
        st = m["state"]
        state_set.setdefault(st.lower(), st)
    states = sorted(state_set.values())

    canon_state = normalize_state_name(state) if state and state.strip() else None
    districts: List[str] = []
    if canon_state:
        dist_map: Dict[str, str] = {}
        for d in OFFICIAL_DISTRICTS_BY_STATE.get(canon_state, []):
            dist_map[d.lower()] = d
        st_keys = state_match_keys(canon_state)
        for m in mandis_all:
            if m["state"].lower() in st_keys or m["state"].lower() == canon_state.lower():
                d_canon = m["district"]
                dist_map.setdefault(d_canon.lower(), d_canon)
        districts = sorted(dist_map.values())

    canon_district = normalize_district_name(district, canon_state) if district and district.strip() else None
    taluks: List[str] = []
    taluks_supported = False
    taluk_source = None
    if canon_state and canon_district:
        taluks, taluks_supported, taluk_source = get_taluks_for_district(db, canon_state, canon_district)

    # Filter actual available mandis strictly by selected state (and district if provided)
    filtered_mandis: List[Dict[str, Any]] = []
    if canon_state:
        st_keys = state_match_keys(canon_state)
        dist_keys = district_match_keys(canon_district, canon_state) if canon_district else set()
        for m in mandis_all:
            if m["state"].lower() not in st_keys and m["state"].lower() != canon_state.lower():
                continue
            if canon_district:
                raw_d = (m.get("raw_district") or "").lower()
                can_d = (m.get("district") or "").lower()
                if raw_d not in dist_keys and can_d not in dist_keys:
                    continue
            filtered_mandis.append(m)

    available_crops = sorted({r["crop_name"] for r in records})

    return {
        "states": states,
        "selected_state": canon_state,
        "districts": districts,
        "selected_district": canon_district,
        "taluks": taluks,
        "taluks_supported": taluks_supported,
        "taluk_source": taluk_source,
        "mandis": filtered_mandis,
        "mandis_count": len(filtered_mandis),
        "available_crops": available_crops,
    }


def validate_location_combination(
    db: Optional[Session],
    *,
    state: Optional[str],
    district: Optional[str] = None,
    taluk: Optional[str] = None,
    village: Optional[str] = None,
    market_name: Optional[str] = None,
) -> Dict[str, Any]:
    """Strictly validate state, district, and market combinations without substituting random locations."""
    errors: List[str] = []
    canon_state = normalize_state_name(state)
    valid_states = {s.lower(): s for s in OFFICIAL_INDIAN_STATES}

    records = collect_genuine_market_records(db)
    mandis_all = _build_mandi_directory(records)
    for m in mandis_all:
        valid_states.setdefault(m["state"].lower(), m["state"])

    if not canon_state or canon_state.lower() not in valid_states:
        return {
            "valid": False,
            "errors": [f"State '{state or ''}' is not a valid recognized Indian state or union territory."],
            "normalized_state": None,
            "normalized_district": None,
            "normalized_market": None,
            "available_mandis_count": 0,
        }
    canon_state = valid_states[canon_state.lower()]

    # Build valid districts for this state
    state_districts: Dict[str, str] = {
        d.lower(): d for d in OFFICIAL_DISTRICTS_BY_STATE.get(canon_state, [])
    }
    st_keys = state_match_keys(canon_state)
    for m in mandis_all:
        if m["state"].lower() in st_keys or m["state"].lower() == canon_state.lower():
            state_districts.setdefault(m["district"].lower(), m["district"])
            state_districts.setdefault((m.get("raw_district") or "").lower(), m["district"])

    canon_district: Optional[str] = None
    if district and district.strip():
        cand = normalize_district_name(district, canon_state)
        d_keys = district_match_keys(district, canon_state)
        matched_dist = None
        for k in [cand.lower() if cand else "", district.strip().lower(), *d_keys]:
            if k and k in state_districts:
                matched_dist = state_districts[k]
                break
        if not matched_dist:
            errors.append(f"District '{district.strip()}' does not belong to state '{canon_state}'.")
        else:
            canon_district = matched_dist

    # Check matching mandis for state (+ district if valid)
    matching_mandis: List[Dict[str, Any]] = []
    if not errors:
        dist_keys = district_match_keys(canon_district, canon_state) if canon_district else set()
        for m in mandis_all:
            if m["state"].lower() not in st_keys and m["state"].lower() != canon_state.lower():
                continue
            if canon_district:
                raw_d = (m.get("raw_district") or "").lower()
                can_d = (m.get("district") or "").lower()
                if raw_d not in dist_keys and can_d not in dist_keys:
                    continue
            matching_mandis.append(m)

    norm_market: Optional[str] = None
    if market_name and market_name.strip():
        if errors:
            errors.append(f"Cannot validate market '{market_name.strip()}' because state/district combination is invalid.")
        else:
            found_mkt = next(
                (m for m in matching_mandis if _market_names_match(m["market_name"], market_name)),
                None,
            )
            if found_mkt is None:
                loc_txt = f"{canon_district}, {canon_state}" if canon_district else canon_state
                errors.append(
                    f"Agricultural Market '{market_name.strip()}' does not exist in available mandi records for {loc_txt}."
                )
            else:
                norm_market = found_mkt["market_name"]

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "normalized_state": canon_state,
        "normalized_district": canon_district,
        "normalized_market": norm_market,
        "available_mandis_count": len(matching_mandis),
    }


def _extract_taluk_from_nominatim(address: Dict[str, Any], state: Optional[str], district: Optional[str]) -> Optional[str]:
    raw_county = address.get("county") or address.get("subdistrict") or address.get("state_division")
    cleaned = normalize_taluk_name(raw_county)
    if not cleaned:
        return None
    # Match against known supported taluks if spelling differs slightly (e.g. 'Hunasuru' -> 'Hunsur')
    canon_st = normalize_state_name(state) if state else None
    canon_dist = normalize_district_name(district, canon_st) if district else None
    if canon_st and canon_dist:
        known = SUPPORTED_TALUKS_BY_DISTRICT.get((canon_st, canon_dist), [])
        for k in known:
            if k.lower() == cleaned.lower():
                return k
        # Handle Kannada/transliteration variants like Hunasuru <-> Hunsur, Maluru <-> Malur, Saraguru <-> Saragur
        cleaned_stem = re.sub(r"u$", "", cleaned.lower())
        for k in known:
            k_stem = re.sub(r"u$", "", k.lower())
            if k_stem == cleaned_stem or (len(cleaned_stem) >= 4 and (k_stem.startswith(cleaned_stem) or cleaned_stem.startswith(k_stem))):
                return k
    return cleaned


def reverse_geocode_coordinates(
    db: Optional[Session],
    *,
    latitude: float,
    longitude: float,
) -> Dict[str, Any]:
    """Convert actual latitude/longitude into Indian address details via OpenStreetMap Nominatim.

    Never stores raw farmer coordinates in the database.
    """
    try:
        with httpx.Client(timeout=httpx.Timeout(connect=5.0, read=8.0, write=5.0, pool=5.0), headers=GEO_HEADERS) as client:
            resp = client.get(
                f"{NOMINATIM_BASE_URL}/reverse",
                params={
                    "format": "jsonv2",
                    "lat": round(float(latitude), 6),
                    "lon": round(float(longitude), 6),
                    "zoom": 18,
                    "addressdetails": 1,
                },
            )
            resp.raise_for_status()
            payload = resp.json()
    except httpx.TimeoutException:
        return {
            "status": "FAILED",
            "message": "Reverse geocoding timed out. Please try again or enter your location manually.",
            "is_gps_verified": False,
        }
    except Exception as exc:
        logger.warning("Reverse geocoding failed: %s", exc)
        return {
            "status": "FAILED",
            "message": "Unable to convert GPS coordinates into an address right now. Please enter your location manually.",
            "is_gps_verified": False,
        }

    if not isinstance(payload, dict) or payload.get("error") or not payload.get("address"):
        return {
            "status": "FAILED",
            "message": "No address details were found for these coordinates. Please enter your location manually.",
            "is_gps_verified": False,
        }

    addr = payload["address"]
    country_code = (addr.get("country_code") or "").lower()
    raw_state = addr.get("state")
    canon_state = normalize_state_name(raw_state)

    raw_district = addr.get("state_district") or addr.get("district")
    canon_district = normalize_district_name(raw_district, canon_state)

    taluk = _extract_taluk_from_nominatim(addr, canon_state, canon_district)
    village_or_city = (
        addr.get("village")
        or addr.get("hamlet")
        or addr.get("town")
        or addr.get("city")
        or addr.get("suburb")
        or addr.get("neighbourhood")
        or addr.get("municipality")
        or None
    )
    postcode = addr.get("postcode")

    # Build a clean privacy-friendly locality label without exposing precise GPS coordinates
    parts = [p for p in [village_or_city, taluk, canon_district, canon_state] if p]
    dedup_parts: List[str] = []
    for p in parts:
        if not any(p.lower() == x.lower() for x in dedup_parts):
            dedup_parts.append(p)
    display_address = ", ".join(dedup_parts) if dedup_parts else payload.get("display_name")

    if country_code and country_code != "in":
        return {
            "status": "OUT_OF_REGION",
            "message": f"Detected location ({addr.get('country', country_code.upper())}) is outside India. Indian mandi price intelligence requires an Indian location; please enter your location manually.",
            "state": raw_state,
            "district": raw_district,
            "taluk": taluk,
            "village_or_city": village_or_city,
            "postcode": postcode,
            "display_address": display_address,
            "country_code": country_code,
            "is_gps_verified": True,
            "matched_state": None,
            "matched_district": None,
        }

    # Check whether detected state/district matches our official catalog cleanly
    matched_state = canon_state if canon_state in OFFICIAL_INDIAN_STATES else None
    matched_district = None
    if matched_state and canon_district:
        cat = get_location_catalog(db, state=matched_state)
        for d in cat["districts"]:
            if d.lower() == canon_district.lower():
                matched_district = d
                break

    return {
        "status": "OK",
        "message": None,
        "state": canon_state,
        "district": canon_district,
        "taluk": taluk,
        "village_or_city": village_or_city,
        "postcode": postcode,
        "display_address": display_address,
        "country_code": country_code or "in",
        "is_gps_verified": True,
        "matched_state": matched_state,
        "matched_district": matched_district or canon_district,
    }


def search_genuine_places(
    *,
    query: str,
    state: Optional[str] = None,
    district: Optional[str] = None,
    taluk: Optional[str] = None,
    limit: int = 8,
) -> List[Dict[str, Any]]:
    """Search genuine Indian villages/towns/cities via Nominatim and India Post without inventing places."""
    q_clean = (query or "").strip()
    if len(q_clean) < 2:
        return []

    canon_state = normalize_state_name(state) if state else None
    canon_district = normalize_district_name(district, canon_state) if district else None
    st_keys = state_match_keys(canon_state) if canon_state else set()
    dist_keys = district_match_keys(canon_district, canon_state) if canon_district else set()

    results: List[Dict[str, Any]] = []
    seen: Set[Tuple[str, str, str]] = set()

    # 1. OpenStreetMap Nominatim place search
    search_parts = [q_clean]
    if taluk and taluk.strip():
        search_parts.append(taluk.strip())
    if canon_district:
        search_parts.append(canon_district)
    if canon_state:
        search_parts.append(canon_state)
    search_parts.append("India")
    full_q = ", ".join(search_parts)

    try:
        with httpx.Client(timeout=httpx.Timeout(connect=4.0, read=6.0, write=4.0, pool=4.0), headers=GEO_HEADERS) as client:
            resp = client.get(
                f"{NOMINATIM_BASE_URL}/search",
                params={
                    "q": full_q,
                    "format": "jsonv2",
                    "limit": min(limit + 4, 12),
                    "addressdetails": 1,
                    "countrycodes": "in",
                },
            )
            if resp.status_code == 200:
                data = resp.json()
                if isinstance(data, list):
                    for item in data:
                        addr = item.get("address") or {}
                        item_state = normalize_state_name(addr.get("state"))
                        if canon_state and item_state and item_state.lower() not in st_keys and item_state.lower() != canon_state.lower():
                            continue
                        item_dist = normalize_district_name(addr.get("state_district") or addr.get("district"), item_state or canon_state)
                        if canon_district and item_dist:
                            if item_dist.lower() not in dist_keys and canon_district.lower() not in item_dist.lower():
                                continue
                        place_name = (
                            addr.get("village")
                            or addr.get("town")
                            or addr.get("city")
                            or addr.get("suburb")
                            or item.get("name")
                        )
                        if not place_name:
                            continue
                        item_taluk = _extract_taluk_from_nominatim(addr, item_state, item_dist)
                        k = (place_name.lower(), (item_dist or "").lower(), (item_state or "").lower())
                        if k in seen:
                            continue
                        seen.add(k)
                        results.append(
                            {
                                "name": place_name,
                                "place_type": item.get("addresstype") or item.get("type") or "place",
                                "taluk": item_taluk,
                                "district": item_dist or canon_district,
                                "state": item_state or canon_state,
                                "postcode": addr.get("postcode"),
                                "latitude": float(item["lat"]) if item.get("lat") else None,
                                "longitude": float(item["lon"]) if item.get("lon") else None,
                                "source": "OpenStreetMap Nominatim",
                            }
                        )
    except Exception as exc:
        logger.info("Nominatim place search skipped: %s", exc)

    # 2. Supplement with India Post API (especially helpful for rural Indian villages/post offices)
    if len(results) < limit:
        try:
            with httpx.Client(timeout=httpx.Timeout(connect=3.0, read=5.0, write=3.0, pool=3.0), headers=GEO_HEADERS) as client:
                po_resp = client.get(f"{POSTAL_PIN_BASE_URL}/postoffice/{q_clean}")
                if po_resp.status_code == 200:
                    po_json = po_resp.json()
                    post_offices = (po_json[0].get("PostOffice") or []) if isinstance(po_json, list) and po_json else []
                    for po in post_offices:
                        po_state = normalize_state_name(po.get("State"))
                        if canon_state and po_state and po_state.lower() not in st_keys and po_state.lower() != canon_state.lower():
                            continue
                        po_dist = normalize_district_name(po.get("District"), po_state or canon_state)
                        if canon_district and po_dist:
                            if po_dist.lower() not in dist_keys and canon_district.lower() not in po_dist.lower():
                                continue
                        po_name = (po.get("Name") or "").strip()
                        if not po_name:
                            continue
                        k = (po_name.lower(), (po_dist or "").lower(), (po_state or "").lower())
                        if k in seen:
                            continue
                        seen.add(k)
                        results.append(
                            {
                                "name": po_name,
                                "place_type": po.get("BranchType") or "Village / Post Office",
                                "taluk": normalize_taluk_name(po.get("Block")),
                                "district": po_dist or canon_district,
                                "state": po_state or canon_state,
                                "postcode": po.get("Pincode"),
                                "latitude": None,
                                "longitude": None,
                                "source": "India Post Directory",
                            }
                        )
                        if len(results) >= limit:
                            break
        except Exception as exc:
            logger.info("India Post search skipped: %s", exc)

    return results[:limit]


def _clean_mandi_query_name(market_name: str) -> str:
    s = re.sub(r"\([^)]*\)", " ", market_name or "")
    s = re.sub(r"\b(apmc|mandi|market yard|marketing yard|krishi mandi|wholesale market)\b", " ", s, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", s).strip(" ,-")


def _pick_best_nominatim_hit(hits: List[Dict[str, Any]], state: str) -> Optional[Dict[str, Any]]:
    st_keys = state_match_keys(state)
    canon_st = normalize_state_name(state) or state
    valid_hits = []
    for h in hits:
        addr = h.get("address") or {}
        h_st = normalize_state_name(addr.get("state"))
        if h_st and h_st.lower() not in st_keys and h_st.lower() != canon_st.lower():
            continue
        valid_hits.append(h)

    if not valid_hits:
        return None

    # Prefer genuine settlement/administrative/marketplace hits over roads or utility poles
    for h in valid_hits:
        if (h.get("addresstype") or "").lower() in SETTLEMENT_ADDR_TYPES or (h.get("category") or "").lower() in ("boundary", "place"):
            return h
    return valid_hits[0]


def _get_or_geocode_mandi(
    db: Optional[Session],
    *,
    state: str,
    raw_district: str,
    canonical_district: str,
    market_name: str,
    allow_network: bool = True,
) -> Tuple[Optional[float], Optional[float], bool]:
    """Return cached or genuine Nominatim coordinates for a mandi; returns (None, None, False) if unavailable."""
    canon_st = normalize_state_name(state) or state
    cache_key = f"{canon_st.lower()}|{canonical_district.lower()}|{market_name.strip().lower()}"

    if db is not None:
        try:
            row = db.query(MandiLocationCache).filter(MandiLocationCache.cache_key == cache_key).first()
            if row is not None:
                if row.geocode_status == "FOUND" and row.latitude is not None and row.longitude is not None:
                    return float(row.latitude), float(row.longitude), True
                # If previously NOT_FOUND and we are allowed network retry? No, avoid hammering Nominatim repeatedly.
                return None, None, False
        except Exception as exc:
            logger.warning("Failed reading MandiLocationCache: %s", exc)

    if not allow_network:
        return None, None, False

    cleaned = _clean_mandi_query_name(market_name) or market_name
    queries = []
    # If the market name includes a comma (e.g. 'Binny Mill (F&V), Bangalore'), search directly with state first
    if "," in market_name:
        queries.append(f"{cleaned}, {canon_st}, India")
    queries.append(f"{cleaned}, {canonical_district}, {canon_st}, India")
    if raw_district.lower() != canonical_district.lower():
        queries.append(f"{cleaned}, {raw_district}, {canon_st}, India")
    queries.append(f"{cleaned}, {canon_st}, India")

    lat_val: Optional[float] = None
    lon_val: Optional[float] = None
    disp_name: Optional[str] = None
    status = "NOT_FOUND"

    try:
        with httpx.Client(timeout=httpx.Timeout(connect=3.0, read=5.0, write=3.0, pool=3.0), headers=GEO_HEADERS) as client:
            for q in queries:
                resp = client.get(
                    f"{NOMINATIM_BASE_URL}/search",
                    params={
                        "q": q,
                        "format": "jsonv2",
                        "limit": 4,
                        "addressdetails": 1,
                        "countrycodes": "in",
                    },
                )
                if resp.status_code != 200:
                    continue
                hits = resp.json()
                if not isinstance(hits, list) or not hits:
                    continue
                best = _pick_best_nominatim_hit(hits, canon_st)
                if best and best.get("lat") and best.get("lon"):
                    lat_val = float(best["lat"])
                    lon_val = float(best["lon"])
                    disp_name = (best.get("display_name") or "")[:340]
                    status = "FOUND"
                    break
    except Exception as exc:
        logger.info("Mandi geocode skipped (%s): %s", market_name, exc)
        return None, None, False

    if db is not None:
        try:
            row = MandiLocationCache(
                cache_key=cache_key,
                state=canon_st,
                district=canonical_district,
                market_name=market_name,
                latitude=lat_val,
                longitude=lon_val,
                display_name=disp_name,
                geocode_status=status,
                source="OpenStreetMap Nominatim",
            )
            db.add(row)
            db.commit()
        except Exception:
            try:
                db.rollback()
            except Exception:
                pass

    return lat_val, lon_val, status == "FOUND"


def find_nearby_mandis(
    db: Optional[Session],
    *,
    state: Optional[str] = None,
    district: Optional[str] = None,
    crop_name: Optional[str] = None,
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
    limit: int = 20,
) -> Dict[str, Any]:
    """Find actual available mandis for a location; calculate distance ONLY when actual coordinates exist."""
    records = collect_genuine_market_records(db)
    mandis_all = _build_mandi_directory(records)

    canon_state = normalize_state_name(state) if state and state.strip() else None
    canon_district = normalize_district_name(district, canon_state) if district and district.strip() else None
    st_keys = state_match_keys(canon_state) if canon_state else set()
    dist_keys = district_match_keys(canon_district, canon_state) if canon_district else set()

    has_user_coords = latitude is not None and longitude is not None

    # Pre-index latest price record per (market, raw_district, state) for the selected crop
    crop_price_by_mandi: Dict[Tuple[str, str, str], Dict[str, Any]] = {}
    if crop_name and crop_name.strip():
        for rec in records:
            ok, _ = _crop_matches(rec["crop_name"], crop_name)
            if not ok:
                continue
            mk_key = (rec["canonical_state"].lower(), rec["raw_district"].lower(), rec["market_name"].lower())
            cur = crop_price_by_mandi.get(mk_key)
            if cur is None or (rec.get("reporting_date") or "") > (cur.get("reporting_date") or ""):
                crop_price_by_mandi[mk_key] = rec

    same_district_mandis: List[Dict[str, Any]] = []
    same_state_mandis: List[Dict[str, Any]] = []
    other_cached_mandis: List[Dict[str, Any]] = []

    cached_coords_map: Dict[str, Tuple[float, float]] = {}
    if db is not None and has_user_coords:
        try:
            for c_row in db.query(MandiLocationCache).filter(MandiLocationCache.geocode_status == "FOUND").all():
                if c_row.latitude is not None and c_row.longitude is not None:
                    cached_coords_map[c_row.cache_key] = (float(c_row.latitude), float(c_row.longitude))
        except Exception:
            pass

    for m in mandis_all:
        in_state = bool(canon_state and (m["state"].lower() in st_keys or m["state"].lower() == canon_state.lower()))
        in_district = bool(
            in_state
            and canon_district
            and (m["raw_district"].lower() in dist_keys or m["district"].lower() in dist_keys)
        )
        if in_district:
            same_district_mandis.append(m)
        elif in_state:
            same_state_mandis.append(m)
        elif has_user_coords:
            ck = f"{m['state'].lower()}|{m['district'].lower()}|{m['market_name'].lower()}"
            if ck in cached_coords_map:
                other_cached_mandis.append(m)

    # Candidate pool: prioritize exact district, then same state, plus cached nationwide mandis when GPS coords exist
    candidates: List[Tuple[Dict[str, Any], bool]] = []
    for m in same_district_mandis:
        candidates.append((m, True))
    for m in same_state_mandis:
        candidates.append((m, False))
    for m in other_cached_mandis:
        candidates.append((m, False))

    if not candidates and not canon_state:
        return {
            "status": "NO_MANDIS",
            "message": "Select a state or detect your location to find nearby mandis.",
            "coordinates_used": has_user_coords,
            "mandis": [],
        }

    if not candidates:
        loc_desc = f"{canon_district}, {canon_state}" if canon_district else (canon_state or "your area")
        return {
            "status": "NO_MANDIS",
            "message": f"No available mandi records found in {loc_desc}.",
            "coordinates_used": has_user_coords,
            "mandis": [],
        }

    # Bound uncached Nominatim lookups per request so UI stays responsive
    uncached_budget = 8 if has_user_coords else 0
    enriched: List[Dict[str, Any]] = []

    for m, is_same_dist in candidates:
        dist_km: Optional[float] = None
        coords_ok = False
        dist_note: Optional[str] = None

        if has_user_coords:
            ck = f"{m['state'].lower()}|{m['district'].lower()}|{m['market_name'].lower()}"
            if ck in cached_coords_map:
                mlat, mlon = cached_coords_map[ck]
                dist_km = haversine_km(float(latitude), float(longitude), mlat, mlon)
                coords_ok = True
            else:
                # Geocode same-district first, or state mandis while budget remains
                allow_net = uncached_budget > 0 and (is_same_dist or len(same_district_mandis) < 6)
                mlat, mlon, ok = _get_or_geocode_mandi(
                    db,
                    state=m["state"],
                    raw_district=m["raw_district"],
                    canonical_district=m["district"],
                    market_name=m["market_name"],
                    allow_network=allow_net,
                )
                if allow_net:
                    uncached_budget -= 1
                if ok and mlat is not None and mlon is not None:
                    dist_km = haversine_km(float(latitude), float(longitude), mlat, mlon)
                    coords_ok = True
                else:
                    dist_note = "Exact mandi coordinates unavailable — distance not calculated"
        else:
            dist_note = "Distance calculated only when actual location & mandi coordinates are available"

        mk_key = (m["state"].lower(), m["raw_district"].lower(), m["market_name"].lower())
        price_rec = crop_price_by_mandi.get(mk_key)

        enriched.append(
            {
                "market_name": m["market_name"],
                "district": m["district"],
                "state": m["state"],
                "distance_km": dist_km,
                "coordinates_available": coords_ok,
                "distance_note": dist_note,
                "same_district": is_same_dist,
                "has_crop_price": price_rec is not None,
                "min_price": price_rec.get("min_price") if price_rec else None,
                "max_price": price_rec.get("max_price") if price_rec else None,
                "modal_price": price_rec.get("modal_price") if price_rec else None,
                "unit": price_rec.get("unit") if price_rec else None,
                "reporting_date": price_rec.get("reporting_date") if price_rec else m.get("latest_reporting_date"),
                "source": price_rec.get("source") if price_rec else m.get("source"),
                "available_crops": m["crops"][:15],
            }
        )

    # Sort: if user coords available, put known-distance nearest mandis first (and prefer <= 250 km or same district),
    # otherwise same_district first, then has_crop_price, then alphabetical.
    if has_user_coords:
        enriched.sort(
            key=lambda x: (
                0 if x["distance_km"] is not None else 1,
                x["distance_km"] if x["distance_km"] is not None else 999999.0,
                0 if x["same_district"] else 1,
                0 if x["has_crop_price"] else 1,
                x["market_name"],
            )
        )
    else:
        enriched.sort(
            key=lambda x: (
                0 if x["same_district"] else 1,
                0 if x["has_crop_price"] else 1,
                x["district"],
                x["market_name"],
            )
        )

    final_mandis = enriched[:limit]
    msg = None
    if canon_district and not same_district_mandis and same_state_mandis:
        msg = (
            f"No mandi records found directly in {canon_district} district. "
            f"Showing {len(final_mandis)} available mandi(s) in {canon_state} instead."
        )

    return {
        "status": "OK",
        "message": msg,
        "coordinates_used": has_user_coords,
        "mandis": final_mandis,
    }


def get_market_intelligence_for_location(
    db: Optional[Session],
    *,
    crop_name: Optional[str] = None,
    state: Optional[str] = None,
    district: Optional[str] = None,
    market_name: Optional[str] = None,
    taluk: Optional[str] = None,
    village: Optional[str] = None,
) -> Dict[str, Any]:
    """Fetch actual market records for a selected crop and validated location.

    Returns exact selected-market records, district-level available mandis, and alternative
    available markets that have price records for the crop when the selected market has none.
    """
    crop_q = (crop_name or "").strip() or None
    records = collect_genuine_market_records(db)
    mandis_all = _build_mandi_directory(records)

    canon_state = normalize_state_name(state) if state and state.strip() else None
    canon_district = normalize_district_name(district, canon_state) if district and district.strip() else None
    sel_market = (market_name or "").strip() or None

    validation = None
    if canon_state:
        validation = validate_location_combination(
            db,
            state=canon_state,
            district=canon_district,
            taluk=taluk,
            village=village,
            market_name=sel_market,
        )
        if not validation["valid"]:
            return {
                "status": "INVALID_LOCATION_COMBINATION",
                "message": " ".join(validation["errors"]),
                "validation": validation,
                "crop_name": crop_q,
                "records": [],
                "selected_market_records": [],
                "district_records": [],
                "available_district_mandis": [],
                "alternative_markets_with_prices": [],
                "summary": None,
            }
        canon_state = validation["normalized_state"]
        canon_district = validation["normalized_district"]
        sel_market = validation["normalized_market"] or sel_market

    # Filter available mandis in selected state/district
    st_keys = state_match_keys(canon_state) if canon_state else set()
    dist_keys = district_match_keys(canon_district, canon_state) if canon_district else set()

    location_mandis = []
    for m in mandis_all:
        if canon_state and m["state"].lower() not in st_keys and m["state"].lower() != canon_state.lower():
            continue
        if canon_district:
            if m["raw_district"].lower() not in dist_keys and m["district"].lower() not in dist_keys:
                continue
        location_mandis.append(m)

    if canon_state and not location_mandis:
        loc_txt = f"{canon_district}, {canon_state}" if canon_district else canon_state
        return {
            "status": "NO_MANDIS_IN_LOCATION",
            "message": f"No available mandi records found for {loc_txt}. Try Find Nearby Mandis or select another district/state.",
            "validation": validation,
            "crop_name": crop_q,
            "records": [],
            "selected_market_records": [],
            "district_records": [],
            "available_district_mandis": [],
            "alternative_markets_with_prices": [],
            "summary": None,
        }

    # Filter records by crop first
    crop_records: List[Dict[str, Any]] = []
    for rec in records:
        if crop_q:
            ok, rank = _crop_matches(rec["crop_name"], crop_q)
            if not ok:
                continue
            r_copy = dict(rec)
            r_copy["_rank"] = rank
        else:
            r_copy = dict(rec)
            r_copy["_rank"] = 100
        crop_records.append(r_copy)

    # Filter by state & district
    state_crop_records: List[Dict[str, Any]] = []
    district_crop_records: List[Dict[str, Any]] = []
    selected_market_records: List[Dict[str, Any]] = []

    for r in crop_records:
        in_state = (not canon_state) or (r["canonical_state"].lower() in st_keys or r["canonical_state"].lower() == canon_state.lower())
        if not in_state:
            continue
        state_crop_records.append(r)

        in_dist = (not canon_district) or (
            r["raw_district"].lower() in dist_keys or r["canonical_district"].lower() in dist_keys
        )
        if not in_dist:
            continue
        district_crop_records.append(r)

        if sel_market and _market_names_match(r["market_name"], sel_market):
            selected_market_records.append(r)

    def _sort_recs(lst: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        return sorted(
            lst,
            key=lambda x: (x.get("_rank", 0), x.get("reporting_date") or "", x.get("modal_price") or 0.0),
            reverse=True,
        )

    state_crop_records = _sort_recs(state_crop_records)
    district_crop_records = _sort_recs(district_crop_records)
    selected_market_records = _sort_recs(selected_market_records)

    # Annotate available_district_mandis with whether they have price records for crop_q
    available_district_mandis = []
    for m in location_mandis:
        has_crop = any(
            _market_names_match(r["market_name"], m["market_name"])
            for r in district_crop_records
        )
        sample_rec = next(
            (r for r in district_crop_records if _market_names_match(r["market_name"], m["market_name"])),
            None,
        )
        available_district_mandis.append(
            {
                "market_name": m["market_name"],
                "district": m["district"],
                "state": m["state"],
                "has_crop_price": has_crop,
                "modal_price": sample_rec["modal_price"] if sample_rec else None,
                "min_price": sample_rec["min_price"] if sample_rec else None,
                "max_price": sample_rec["max_price"] if sample_rec else None,
                "reporting_date": sample_rec["reporting_date"] if sample_rec else m.get("latest_reporting_date"),
                "source": sample_rec["source"] if sample_rec else m.get("source"),
                "available_crops": m["crops"][:15],
            }
        )

    # Alternative available markets that DO have prices for crop_q (same district first, then same state)
    alt_seen: Set[Tuple[str, str, str]] = set()
    alternative_markets: List[Dict[str, Any]] = []
    for pool in (district_crop_records, state_crop_records):
        for r in pool:
            if sel_market and _market_names_match(r["market_name"], sel_market):
                continue
            k = (r["canonical_state"].lower(), r["canonical_district"].lower(), r["market_name"].lower())
            if k in alt_seen:
                continue
            alt_seen.add(k)
            alternative_markets.append(
                {
                    "market_name": r["market_name"],
                    "district": r["canonical_district"],
                    "state": r["canonical_state"],
                    "min_price": r.get("min_price"),
                    "max_price": r.get("max_price"),
                    "modal_price": r.get("modal_price"),
                    "unit": r.get("unit", "Quintal"),
                    "reporting_date": r.get("reporting_date"),
                    "source": r.get("source"),
                }
            )
            if len(alternative_markets) >= 12:
                break
        if len(alternative_markets) >= 12:
            break

    # Determine primary records & honest status
    if sel_market:
        if selected_market_records:
            primary_records = selected_market_records
            status = "OK"
            message = None
        else:
            primary_records = []
            status = "NO_MARKET_PRICE_DATA"
            loc_txt = f"{canon_district}, {canon_state}" if canon_district else (canon_state or "")
            message = (
                f"No verified price data exists for {crop_q or 'the selected crop'} at {sel_market}"
                + (f" ({loc_txt})" if loc_txt else "")
                + ". You can select another available market below."
            )
    elif district_crop_records:
        primary_records = district_crop_records
        status = "OK"
        message = None
    elif canon_district and state_crop_records:
        primary_records = []
        status = "NO_CROP_PRICES"
        message = (
            f"No verified price records found for {crop_q or 'this crop'} in {canon_district}, {canon_state}. "
            f"Available markets in {canon_state} are listed below."
        )
    elif canon_state and not state_crop_records:
        primary_records = []
        status = "NO_CROP_PRICES"
        message = f"No verified price records found for {crop_q or 'this crop'} in {canon_state}."
    elif not crop_records:
        primary_records = []
        status = "NO_CROP_PRICES"
        message = f"No verified price records are currently available for {crop_q}."
    else:
        primary_records = state_crop_records[:100]
        status = "OK"
        message = None

    def _strip(r: Dict[str, Any]) -> Dict[str, Any]:
        return {k: v for k, v in r.items() if k not in ("_rank", "canonical_state", "canonical_district", "raw_state", "raw_district")}

    clean_primary = [_strip(r) for r in primary_records[:100]]
    clean_district = [_strip(r) for r in district_crop_records[:100]]
    clean_state = [_strip(r) for r in state_crop_records[:50]]

    summary = None
    if clean_primary:
        mins = [r["min_price"] for r in clean_primary if r.get("min_price") is not None]
        maxs = [r["max_price"] for r in clean_primary if r.get("max_price") is not None]
        modals = [r["modal_price"] for r in clean_primary if r.get("modal_price") is not None]
        summary = {
            "crop_name": crop_q or clean_primary[0]["crop_name"],
            "records_count": len(clean_primary),
            "min_price": min(mins) if mins else None,
            "max_price": max(maxs) if maxs else None,
            "modal_price_avg": round(sum(modals) / len(modals), 2) if modals else None,
            "latest_reporting_date": max((r["reporting_date"] for r in clean_primary if r.get("reporting_date")), default=None),
            "unit": clean_primary[0].get("unit") or "Quintal",
            "sources": sorted({r["source"] for r in clean_primary if r.get("source")}),
        }

    return {
        "status": status,
        "message": message,
        "validation": validation,
        "crop_name": crop_q,
        "records": clean_primary,
        "selected_market_records": [_strip(r) for r in selected_market_records],
        "district_records": clean_district,
        "state_comparison_records": clean_state if not clean_primary else [],
        "available_district_mandis": available_district_mandis,
        "alternative_markets_with_prices": alternative_markets,
        "summary": summary,
    }


def get_market_location_preference(db: Session, user_id: int) -> Dict[str, Any]:
    row = (
        db.query(MarketIntelligencePreference)
        .filter(MarketIntelligencePreference.user_id == user_id)
        .first()
    )
    if not row:
        return {
            "has_saved_preference": False,
            "selection_mode": "manual",
            "is_gps_verified": False,
            "state": None,
            "district": None,
            "taluk": None,
            "village": None,
            "market_name": None,
            "location_label": None,
            "updated_at": None,
        }
    return {
        "has_saved_preference": True,
        "selection_mode": row.selection_mode,
        "is_gps_verified": bool(row.is_gps_verified),
        "state": row.state,
        "district": row.district,
        "taluk": row.taluk,
        "village": row.village,
        "market_name": row.market_name,
        "location_label": row.location_label,
        "updated_at": row.updated_at,
    }


def save_market_location_preference(
    db: Session,
    user_id: int,
    *,
    selection_mode: str,
    is_gps_verified: bool,
    state: Optional[str],
    district: Optional[str],
    taluk: Optional[str],
    village: Optional[str],
    market_name: Optional[str],
    location_label: Optional[str],
) -> Dict[str, Any]:
    """Persist the user's Market Intelligence selection separately from their FarmerProfile.
    Enforces privacy: manual selections are NEVER marked GPS-verified, and raw coordinates are NEVER stored.
    """
    mode = (selection_mode or "manual").strip().lower()
    if mode not in ("gps", "manual", "profile"):
        mode = "manual"
    # Manual or profile selection must never be represented as GPS-verified
    verified_flag = bool(is_gps_verified) and mode == "gps"

    row = (
        db.query(MarketIntelligencePreference)
        .filter(MarketIntelligencePreference.user_id == user_id)
        .first()
    )
    if not row:
        row = MarketIntelligencePreference(user_id=user_id)
        db.add(row)

    row.selection_mode = mode
    row.is_gps_verified = verified_flag
    row.state = (state or "").strip() or None
    row.district = (district or "").strip() or None
    row.taluk = (taluk or "").strip() or None
    row.village = (village or "").strip() or None
    row.market_name = (market_name or "").strip() or None
    row.location_label = (location_label or "").strip() or None
    row.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(row)

    return {
        "has_saved_preference": True,
        "selection_mode": row.selection_mode,
        "is_gps_verified": bool(row.is_gps_verified),
        "state": row.state,
        "district": row.district,
        "taluk": row.taluk,
        "village": row.village,
        "market_name": row.market_name,
        "location_label": row.location_label,
        "updated_at": row.updated_at,
    }
