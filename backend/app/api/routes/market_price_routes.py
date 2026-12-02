"""API routes for the Live Online Crop Price Dashboard (`/api/live-crop-prices/...`).

Zero demo/mock data. Kept completely additive and separate from existing `/api/market-prices` routes.
"""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.schemas.schemas import (
    LiveCropPriceSearchResponse,
    LivePriceAIExplainRequest,
    LivePriceAIExplainResponse,
    LivePriceSourceInfo,
)
from app.services.market_price_fetcher import (
    fetch_and_validate_all_sources,
    get_source_statuses_snapshot,
    load_retained_history_observations,
)
from app.services.market_price_service import _build_price_history, _obs_to_dict, search_live_crop_prices
from app.services.market_price_validator import commodity_matches_query
from app.services.ollama_market_tools import ask_ollama_about_live_prices

router = APIRouter(prefix="/live-crop-prices", tags=["Live Crop Prices"])


@router.get("/search", response_model=LiveCropPriceSearchResponse)
def search_live_prices(
    crop: str = Query(..., min_length=1, description="Commodity/crop name e.g. Tomato, Onion, Potato, Mango, Banana"),
    state: Optional[str] = Query(default=None),
    district: Optional[str] = Query(default=None),
    market: Optional[str] = Query(default=None),
    variety: Optional[str] = Query(default=None),
    force_refresh: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    """Fetch, filter, validate, and return genuine online agricultural market prices."""
    return search_live_crop_prices(
        db,
        crop_name=crop,
        state=state,
        district=district,
        market=market,
        variety=variety,
        force_refresh=force_refresh,
    )


@router.get("/sources", response_model=list[LivePriceSourceInfo])
def get_live_sources(
    check_live: bool = Query(default=False, description="Verify live connectivity against online sources right now"),
    db: Session = Depends(get_db),
):
    """Report honest live connection status and last successful retrieval timestamps per source."""
    return get_source_statuses_snapshot(db, check_live=check_live)


@router.post("/refresh", response_model=list[LivePriceSourceInfo])
def refresh_live_sources(db: Session = Depends(get_db)):
    """Trigger an immediate online fetch across configured public data sources."""
    _, statuses, _ = fetch_and_validate_all_sources(db, force_refresh=True)
    return statuses


@router.get("/history")
def get_verified_price_history(
    crop: str = Query(..., min_length=1),
    state: Optional[str] = Query(default=None),
    market: Optional[str] = Query(default=None),
    limit: int = Query(default=200, ge=1, le=500),
    db: Session = Depends(get_db),
):
    """Return price history built strictly from previously retrieved verified online records."""
    rows = load_retained_history_observations(
        db, crop_name=crop, state=state, market=market, limit=limit
    )
    matched = []
    for obs in rows:
        ok, _ = commodity_matches_query(obs.crop_name, crop)
        if ok:
            matched.append(_obs_to_dict(obs))
    series = _build_price_history(matched)
    distinct_dates = {pt["reporting_date"] for pt in series}
    return {
        "crop": crop,
        "has_price_history": len(distinct_dates) >= 2,
        "distinct_dates_count": len(distinct_dates),
        "price_history": series,
        "records_count": len(matched),
    }


@router.post("/ai-explain", response_model=LivePriceAIExplainResponse)
def explain_live_prices_with_ai(
    payload: LivePriceAIExplainRequest,
    db: Session = Depends(get_db),
):
    """Ask Ollama to understand a farmer's crop/location question, fetch real online records, and explain ONLY retrieved facts."""
    return ask_ollama_about_live_prices(
        db,
        question=payload.question,
        crop_name=payload.crop_name,
        state=payload.state,
        district=payload.district,
        market=payload.market,
        language=payload.language,
    )
