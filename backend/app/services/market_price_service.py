"""Live Online Crop Price Search Service.

Implements strict zero-demo search, filtering, validation, market comparison,
honest stale-data tagging, and history extraction solely from verified real records.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.services.market_price_fetcher import (
    fetch_and_validate_all_sources,
    load_retained_history_observations,
    persist_verified_observations,
)
from app.services.market_price_validator import (
    STALE_THRESHOLD_DAYS,
    commodity_matches_query,
    current_ist_date,
    parse_reporting_date,
)

UNAVAILABLE_MSG = "Unable to retrieve current market data. Please try again."
NO_RECORDS_MSG = "No verified price records are currently available for this crop."


def _obs_to_dict(obs: Any) -> Dict[str, Any]:
    parsed_dt = parse_reporting_date(obs.reporting_date)
    today = current_ist_date()
    age_days = max(0, (today - parsed_dt).days) if parsed_dt else 9999
    is_stale = age_days > STALE_THRESHOLD_DAYS
    stale_warning = (
        f"Stale data notice: Retained online record is dated {obs.reporting_date} ({age_days} days old), shown strictly as historical reference."
        if is_stale
        else None
    )
    missing = []
    if obs.min_price is None:
        missing.append("min_price")
    if obs.max_price is None:
        missing.append("max_price")
    if not obs.variety:
        missing.append("variety")

    return {
        "record_hash": obs.record_hash,
        "crop_name": obs.crop_name,
        "variety": obs.variety,
        "grade": obs.grade,
        "min_price": obs.min_price,
        "max_price": obs.max_price,
        "modal_price": obs.modal_price,
        "msp_price": obs.msp_price,
        "arrival_tonnes": obs.arrival_tonnes,
        "unit": obs.unit,
        "currency": obs.currency,
        "price_basis": obs.price_basis,
        "market_name": obs.market_name,
        "district": obs.district,
        "state": obs.state,
        "reporting_date": obs.reporting_date,
        "raw_reporting_date": obs.raw_reporting_date,
        "age_days": age_days,
        "is_stale": is_stale,
        "stale_warning": stale_warning,
        "missing_fields": missing,
        "source": obs.source_name,
        "source_key": obs.source_key,
        "source_url": obs.source_url,
        "retrieved_at": obs.retrieved_at,
    }


def _matches_text_filter(value: Optional[str], expected: Optional[str]) -> bool:
    if not expected or not expected.strip():
        return True
    if not value:
        return False
    return expected.strip().lower() in value.strip().lower()


def _build_price_history(records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Aggregate real retrieved records into date-ordered series ONLY when records have real dates."""
    if not records:
        return []

    buckets: Dict[tuple, List[Dict[str, Any]]] = defaultdict(list)
    for rec in records:
        buckets[(rec["reporting_date"], rec["source"])].append(rec)

    history: List[Dict[str, Any]] = []
    for (rep_date, source), group in sorted(buckets.items(), key=lambda x: x[0][0]):
        mins = [r["min_price"] for r in group if r.get("min_price") is not None]
        maxs = [r["max_price"] for r in group if r.get("max_price") is not None]
        modals = [r["modal_price"] for r in group if r.get("modal_price") is not None]
        if not modals:
            continue
        history.append(
            {
                "reporting_date": rep_date,
                "min_price": round(min(mins), 2) if mins else None,
                "max_price": round(max(maxs), 2) if maxs else None,
                "modal_price": round(sum(modals) / len(modals), 2),
                "market_count": len(group),
                "source": source,
                "is_stale": all(bool(r.get("is_stale")) for r in group),
            }
        )
    return history


def search_live_crop_prices(
    db: Optional[Session],
    *,
    crop_name: str,
    state: Optional[str] = None,
    district: Optional[str] = None,
    market: Optional[str] = None,
    variety: Optional[str] = None,
    force_refresh: bool = False,
) -> Dict[str, Any]:
    """Execute end-to-end live online crop price lookup with strict zero-demo guarantees."""
    crop_query = (crop_name or "").strip()
    state_filter = (state or "").strip() or None
    district_filter = (district or "").strip() or None
    market_filter = (market or "").strip() or None
    variety_filter = (variety or "").strip() or None

    query_meta = {
        "crop": crop_query or None,
        "state": state_filter,
        "district": district_filter,
        "market": market_filter,
        "variety": variety_filter,
    }

    if not crop_query:
        return {
            "status": "INVALID_QUERY",
            "message": "Please enter a crop or agricultural commodity name to search.",
            "query": query_meta,
            "summary": None,
            "records": [],
            "market_comparison": [],
            "price_history": [],
            "has_price_history": False,
            "retained_history_records": [],
            "filter_options": {"states": [], "districts": [], "markets": [], "varieties": []},
            "sources": [],
            "last_retrieval_at": None,
        }

    all_validated, source_statuses, any_connected = fetch_and_validate_all_sources(
        db, force_refresh=force_refresh
    )

    last_retrieval_at: Optional[datetime] = None
    for st in source_statuses:
        if st.get("connected") and st.get("last_success_at"):
            if last_retrieval_at is None or st["last_success_at"] > last_retrieval_at:
                last_retrieval_at = st["last_success_at"]

    if not any_connected:
        # Retrieve strictly previously verified online observations (if any) ONLY as historical fallback
        prior_obs = load_retained_history_observations(
            db, crop_name=crop_query, state=state_filter, market=market_filter, limit=150
        )
        retained = []
        for obs in prior_obs:
            ok, _ = commodity_matches_query(obs.crop_name, crop_query)
            if ok and _matches_text_filter(obs.district, district_filter) and _matches_text_filter(obs.variety, variety_filter):
                d = _obs_to_dict(obs)
                d["is_stale"] = True
                if not d.get("stale_warning"):
                    d["stale_warning"] = f"Offline history: recorded on {d['reporting_date']}. Online source is currently unavailable."
                retained.append(d)

        retained_history = _build_price_history(retained)
        distinct_hist_dates = {h["reporting_date"] for h in retained_history}
        return {
            "status": "UNAVAILABLE",
            "message": UNAVAILABLE_MSG,
            "query": query_meta,
            "summary": None,
            "records": [],
            "market_comparison": [],
            "price_history": retained_history,
            "has_price_history": len(distinct_hist_dates) >= 2,
            "retained_history_records": retained,
            "filter_options": {"states": [], "districts": [], "markets": [], "varieties": []},
            "sources": source_statuses,
            "last_retrieval_at": last_retrieval_at,
        }

    # Filter strictly by commodity name first
    crop_matched: List[Dict[str, Any]] = []
    for rec in all_validated:
        ok, rank = commodity_matches_query(rec["crop_name"], crop_query)
        if ok:
            rec_copy = dict(rec)
            rec_copy["_match_rank"] = rank
            crop_matched.append(rec_copy)

    # Persist genuine matched online records idempotently for future historical tracking
    persist_verified_observations(db, crop_matched)

    # Build cascading filter dropdown options strictly from real retrieved crop records
    states_opt = sorted({r["state"] for r in crop_matched if r.get("state") and r["state"] != "All India"})
    districts_pool = [r for r in crop_matched if _matches_text_filter(r.get("state"), state_filter)]
    districts_opt = sorted({r["district"] for r in districts_pool if r.get("district") and r["district"] != "National Weighted Summary"})
    markets_pool = [r for r in districts_pool if _matches_text_filter(r.get("district"), district_filter)]
    markets_opt = sorted({r["market_name"] for r in markets_pool if r.get("market_name")})
    varieties_opt = sorted({r["variety"] for r in crop_matched if r.get("variety")})

    # Apply geographic and variety filters
    filtered: List[Dict[str, Any]] = []
    for rec in crop_matched:
        if not _matches_text_filter(rec.get("state"), state_filter):
            continue
        if not _matches_text_filter(rec.get("district"), district_filter):
            continue
        if not _matches_text_filter(rec.get("market_name"), market_filter):
            continue
        if not _matches_text_filter(rec.get("variety"), variety_filter):
            continue
        filtered.append(rec)

    if not filtered:
        return {
            "status": "NO_DATA",
            "message": NO_RECORDS_MSG,
            "query": query_meta,
            "summary": None,
            "records": [],
            "market_comparison": [],
            "price_history": [],
            "has_price_history": False,
            "retained_history_records": [],
            "filter_options": {
                "states": states_opt,
                "districts": districts_opt,
                "markets": markets_opt,
                "varieties": varieties_opt,
            },
            "sources": source_statuses,
            "last_retrieval_at": last_retrieval_at,
        }

    # Order: exact crop match rank desc -> reporting_date desc -> modal_price desc
    filtered.sort(
        key=lambda r: (
            r.get("_match_rank", 0),
            r.get("reporting_date", ""),
            r.get("modal_price", 0.0),
        ),
        reverse=True,
    )

    # National Agmarknet dashboard summary (when available in matched set; or global crop_matched if unweighted benchmark helps)
    fresh_national = [
        r for r in filtered
        if r.get("price_basis") == "NATIONAL_WEIGHTED_AVG" and not r.get("is_stale")
    ]
    fresh_mandi = [
        r for r in filtered
        if r.get("price_basis") == "MANDI_RANGE" and not r.get("is_stale")
    ]
    stale_mandi = [
        r for r in filtered
        if r.get("price_basis") == "MANDI_RANGE" and r.get("is_stale")
    ]

    latest_mandi_pool = fresh_mandi if fresh_mandi else stale_mandi
    latest_mandi_date = max((r["reporting_date"] for r in latest_mandi_pool), default=None)
    mandi_for_summary = [r for r in latest_mandi_pool if r["reporting_date"] == latest_mandi_date]

    min_vals = [r["min_price"] for r in mandi_for_summary if r.get("min_price") is not None]
    max_vals = [r["max_price"] for r in mandi_for_summary if r.get("max_price") is not None]
    modal_vals = [r["modal_price"] for r in mandi_for_summary if r.get("modal_price") is not None]

    national_latest_rec = fresh_national[0] if fresh_national else None
    msp_vals = [r["msp_price"] for r in filtered if r.get("msp_price") is not None]

    fresh_count = sum(1 for r in filtered if not r.get("is_stale"))
    stale_count = sum(1 for r in filtered if r.get("is_stale"))
    all_dates = sorted({r["reporting_date"] for r in filtered})
    latest_overall_date = all_dates[-1] if all_dates else None
    oldest_overall_date = all_dates[0] if all_dates else None

    # Market comparison rows: only latest reporting date per market (never merge multiple historical days into same market bar)
    latest_date_by_basis: Dict[str, str] = {}
    for r in filtered:
        basis = r["price_basis"]
        if basis not in latest_date_by_basis or r["reporting_date"] > latest_date_by_basis[basis]:
            latest_date_by_basis[basis] = r["reporting_date"]

    # Prefer mandi range records for market comparison; fallback to latest available rows
    if latest_mandi_pool:
        market_comparison = [r for r in latest_mandi_pool if r["reporting_date"] == latest_mandi_date]
    else:
        market_comparison = [
            r for r in filtered if r["reporting_date"] == latest_date_by_basis.get(r["price_basis"])
        ]

    # Build genuine price history from BOTH currently matched multi-day data AND retained persisted observations
    hist_source_map: Dict[str, Dict[str, Any]] = {r["record_hash"]: r for r in filtered}
    prior_obs = load_retained_history_observations(
        db, crop_name=crop_query, state=state_filter, market=market_filter, limit=300
    )
    for obs in prior_obs:
        ok, _ = commodity_matches_query(obs.crop_name, crop_query)
        if ok and _matches_text_filter(obs.district, district_filter) and _matches_text_filter(obs.variety, variety_filter):
            hist_source_map.setdefault(obs.record_hash, _obs_to_dict(obs))

    price_history = _build_price_history(list(hist_source_map.values()))
    distinct_history_dates = {pt["reporting_date"] for pt in price_history}
    has_price_history = len(distinct_history_dates) >= 2

    # Overall stale determination & clear farmer message
    only_stale = fresh_count == 0 and stale_count > 0
    mandi_only_stale = bool(stale_mandi) and not fresh_mandi
    stale_warning = None
    status_code = "OK"
    banner_message = None

    if only_stale:
        status_code = "STALE_ONLY"
        sample_age = filtered[0].get("age_days", 0)
        stale_warning = (
            f"Stale data warning: Latest verified online records for '{crop_query}' are dated "
            f"{latest_overall_date} ({sample_age} days old). Retained for historical reference only."
        )
        banner_message = stale_warning
    elif mandi_only_stale:
        mandi_age = stale_mandi[0].get("age_days", 0)
        stale_warning = (
            f"Note on mandi-level breakdown: National Agmarknet dashboard summary is current as of "
            f"{national_latest_rec['reporting_date'] if national_latest_rec else latest_overall_date}, "
            f"while per-mandi Min/Max/Modal records from OGD public XML are dated {latest_mandi_date} "
            f"({mandi_age} days old — historical mandi reference)."
        )

    summary = {
        "crop_query": crop_query,
        "total_records": len(filtered),
        "fresh_records_count": fresh_count,
        "stale_records_count": stale_count,
        "min_price": round(min(min_vals), 2) if min_vals else None,
        "max_price": round(max(max_vals), 2) if max_vals else None,
        "modal_price_avg": (
            round(sum(modal_vals) / len(modal_vals), 2)
            if modal_vals
            else (national_latest_rec["modal_price"] if national_latest_rec else None)
        ),
        "national_weighted_avg": national_latest_rec["modal_price"] if national_latest_rec else None,
        "national_reporting_date": national_latest_rec["reporting_date"] if national_latest_rec else None,
        "mandi_reporting_date": latest_mandi_date,
        "mandi_is_stale": mandi_only_stale,
        "msp_price": msp_vals[0] if msp_vals else None,
        "unit": "Quintal",
        "currency": "INR",
        "latest_reporting_date": latest_overall_date,
        "oldest_reporting_date": oldest_overall_date,
        "is_stale": only_stale or mandi_only_stale,
        "stale_warning": stale_warning,
    }

    # Strip internal sort helper key
    clean_records = [{k: v for k, v in r.items() if k != "_match_rank"} for r in filtered]
    clean_comparison = [{k: v for k, v in r.items() if k != "_match_rank"} for r in market_comparison[:30]]

    return {
        "status": status_code,
        "message": banner_message,
        "query": query_meta,
        "summary": summary,
        "records": clean_records[:150],
        "market_comparison": clean_comparison,
        "price_history": price_history,
        "has_price_history": has_price_history,
        "retained_history_records": [],
        "filter_options": {
            "states": states_opt,
            "districts": districts_opt,
            "markets": markets_opt,
            "varieties": varieties_opt,
        },
        "sources": source_statuses,
        "last_retrieval_at": last_retrieval_at,
    }
