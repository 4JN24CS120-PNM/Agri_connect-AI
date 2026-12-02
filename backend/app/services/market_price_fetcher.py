"""Orchestrates live market price fetching across online providers, validation, retries, source status monitoring, and DB persistence of verified non-demo records."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.models.models import LiveMarketObservation, MarketPriceSourceStatus
from app.services.agmarknet_provider import (
    ProviderFetchResult,
    clear_provider_caches,
    fetch_agmarknet_dashboard_summary,
    fetch_ogd_agmarknet_xml,
)
from app.services.enam_provider import fetch_enam_status
from app.services.market_price_validator import validate_and_normalize_record

logger = logging.getLogger(__name__)


def _upsert_source_status(
    db: Optional[Session],
    result: ProviderFetchResult,
    validated_count: int,
    latest_date: Optional[str],
) -> None:
    if db is None:
        return
    try:
        row = (
            db.query(MarketPriceSourceStatus)
            .filter(MarketPriceSourceStatus.source_key == result.source_key)
            .first()
        )
        if not row:
            row = MarketPriceSourceStatus(
                source_key=result.source_key,
                source_name=result.source_name,
                source_url=result.source_url,
                access_method=result.access_method,
                requires_api_key=result.requires_api_key,
            )
            db.add(row)

        row.source_name = result.source_name
        row.source_url = result.source_url
        row.access_method = result.access_method
        row.requires_api_key = result.requires_api_key
        row.status = "CONNECTED" if result.connected else "UNAVAILABLE"
        row.last_checked_at = result.fetched_at
        if result.connected:
            row.last_success_at = result.fetched_at
            row.last_record_date = latest_date
            row.last_error = None
            row.records_fetched = validated_count
        else:
            row.last_error = result.error_message
            row.records_fetched = 0
        db.commit()
    except Exception as exc:
        logger.warning("Could not update source status (%s): %s", result.source_key, exc)
        try:
            db.rollback()
        except Exception:
            pass


def persist_verified_observations(db: Optional[Session], records: List[Dict[str, Any]]) -> int:
    """Persist validated genuine online records idempotently into LiveMarketObservation (never stores demo rows)."""
    if db is None or not records:
        return 0
    inserted = 0
    try:
        hashes = [r["record_hash"] for r in records if r.get("record_hash")]
        existing_hashes = set()
        # Query in chunks to stay comfortably below SQLite parameter limits
        for i in range(0, len(hashes), 400):
            chunk = hashes[i : i + 400]
            rows = (
                db.query(LiveMarketObservation.record_hash)
                .filter(LiveMarketObservation.record_hash.in_(chunk))
                .all()
            )
            existing_hashes.update(r[0] for r in rows)

        now_utc = datetime.now(timezone.utc)
        for rec in records:
            rhash = rec["record_hash"]
            if rhash in existing_hashes:
                continue
            existing_hashes.add(rhash)
            obs = LiveMarketObservation(
                record_hash=rhash,
                source_key=rec["source_key"],
                source_name=rec["source"],
                source_url=rec["source_url"],
                price_basis=rec["price_basis"],
                crop_name=rec["crop_name"],
                variety=rec.get("variety"),
                grade=rec.get("grade"),
                state=rec["state"],
                district=rec["district"],
                market_name=rec["market_name"],
                min_price=rec.get("min_price"),
                max_price=rec.get("max_price"),
                modal_price=rec["modal_price"],
                msp_price=rec.get("msp_price"),
                arrival_tonnes=rec.get("arrival_tonnes"),
                unit=rec["unit"],
                currency=rec["currency"],
                reporting_date=rec["reporting_date"],
                raw_reporting_date=rec.get("raw_reporting_date"),
                retrieved_at=rec.get("retrieved_at") or now_utc,
            )
            db.add(obs)
            inserted += 1
        if inserted:
            db.commit()
    except Exception as exc:
        logger.warning("Failed persisting verified market observations: %s", exc)
        try:
            db.rollback()
        except Exception:
            pass
    return inserted


def fetch_and_validate_all_sources(
    db: Optional[Session],
    *,
    force_refresh: bool = False,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], bool]:
    """Fetch from all configured public sources, validate every record, and track source status."""
    if force_refresh:
        clear_provider_caches()

    provider_results = [
        fetch_agmarknet_dashboard_summary(force_refresh=force_refresh),
        fetch_ogd_agmarknet_xml(force_refresh=force_refresh),
        fetch_enam_status(),
    ]

    all_validated: List[Dict[str, Any]] = []
    source_statuses: List[Dict[str, Any]] = []
    any_connected = False

    # Load persisted last_success_at values for reporting when a source is momentarily unavailable
    prior_status_map: Dict[str, MarketPriceSourceStatus] = {}
    if db is not None:
        try:
            for st in db.query(MarketPriceSourceStatus).all():
                prior_status_map[st.source_key] = st
        except Exception:
            pass

    for res in provider_results:
        validated_for_source: List[Dict[str, Any]] = []
        latest_dt: Optional[str] = None
        if res.connected:
            any_connected = True
            for raw in res.records:
                norm = validate_and_normalize_record(raw)
                if norm is not None:
                    norm["retrieved_at"] = res.fetched_at
                    validated_for_source.append(norm)
                    if latest_dt is None or norm["reporting_date"] > latest_dt:
                        latest_dt = norm["reporting_date"]

            all_validated.extend(validated_for_source)

        prior = prior_status_map.get(res.source_key)
        last_success_at = res.fetched_at if res.connected else (prior.last_success_at if prior else None)
        if res.connected and not latest_dt and prior:
            latest_dt = prior.last_record_date

        _upsert_source_status(db, res, len(validated_for_source), latest_dt)

        source_statuses.append(
            {
                "source_key": res.source_key,
                "source_name": res.source_name,
                "source_url": res.source_url,
                "access_method": res.access_method,
                "requires_api_key": res.requires_api_key,
                "status": "CONNECTED" if res.connected else "UNAVAILABLE",
                "connected": res.connected,
                "last_checked_at": res.fetched_at,
                "last_success_at": last_success_at,
                "latest_record_date": latest_dt,
                "records_fetched": len(validated_for_source),
                "error_message": res.error_message,
            }
        )

    return all_validated, source_statuses, any_connected


def get_source_statuses_snapshot(db: Optional[Session], *, check_live: bool = False) -> List[Dict[str, Any]]:
    """Return current or freshly verified source status list."""
    if check_live or db is None:
        _, statuses, _ = fetch_and_validate_all_sources(db, force_refresh=False)
        return statuses

    rows = db.query(MarketPriceSourceStatus).order_by(MarketPriceSourceStatus.source_key).all()
    if not rows:
        _, statuses, _ = fetch_and_validate_all_sources(db, force_refresh=False)
        return statuses

    return [
        {
            "source_key": r.source_key,
            "source_name": r.source_name,
            "source_url": r.source_url,
            "access_method": r.access_method,
            "requires_api_key": bool(r.requires_api_key),
            "status": r.status,
            "connected": r.status == "CONNECTED",
            "last_checked_at": r.last_checked_at,
            "last_success_at": r.last_success_at,
            "latest_record_date": r.last_record_date,
            "records_fetched": r.records_fetched or 0,
            "error_message": r.last_error,
        }
        for r in rows
    ]


def load_retained_history_observations(
    db: Optional[Session],
    *,
    crop_name: Optional[str] = None,
    state: Optional[str] = None,
    market: Optional[str] = None,
    limit: int = 200,
) -> List[LiveMarketObservation]:
    """Load genuine previously retrieved online records (never seeded demo rows)."""
    if db is None:
        return []
    q = db.query(LiveMarketObservation)
    if crop_name:
        q = q.filter(LiveMarketObservation.crop_name.ilike(f"%{crop_name.strip()}%"))
    if state:
        q = q.filter(LiveMarketObservation.state.ilike(f"%{state.strip()}%"))
    if market:
        q = q.filter(LiveMarketObservation.market_name.ilike(f"%{market.strip()}%"))
    return q.order_by(desc(LiveMarketObservation.reporting_date)).limit(limit).all()
