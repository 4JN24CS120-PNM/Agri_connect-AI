from typing import List, Optional
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, Query
from sqlalchemy.orm import Session
from app.core.permissions import get_current_user
from app.db.database import get_db
from app.models.models import MarketPrice, User
from app.schemas.schemas import (
    LocationValidationRequest,
    LocationValidationResponse,
    MarketLocationPreferencePayload,
    MarketLocationPreferenceResponse,
    MarketPriceResponse,
    MarketRecommendationRequest,
    MarketRecommendationResponse,
    NearbyMandisRequest,
    NearbyMandisResponse,
    ReverseGeocodeRequest,
    ReverseGeocodeResponse,
)
from app.services.market_data_service import MarketDataService
from app.services.market_location_service import (
    find_nearby_mandis,
    get_location_catalog,
    get_market_intelligence_for_location,
    get_market_location_preference,
    reverse_geocode_coordinates,
    save_market_location_preference,
    search_genuine_places,
    validate_location_combination,
)

router = APIRouter(prefix="/market-prices", tags=["Market Intelligence & Pricing"])


@router.get("", response_model=List[MarketPriceResponse])
def get_market_prices(
    crop_name: Optional[str] = None,
    state: Optional[str] = None,
    district: Optional[str] = None,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    return MarketDataService.get_market_prices(
        db=db,
        crop_name=crop_name,
        state=state,
        district=district,
        limit=limit,
    )


@router.get("/summary")
def get_crop_summary(
    crop_name: str = "Tomato",
    db: Session = Depends(get_db),
):
    return MarketDataService.get_crop_summary(db, crop_name)


@router.post("/recommend", response_model=MarketRecommendationResponse)
def get_market_recommendation(
    req: MarketRecommendationRequest,
    db: Session = Depends(get_db),
):
    return MarketDataService.compute_market_recommendation(db, req)


@router.post("/import-csv")
async def import_market_csv(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are supported")

    content = await file.read()
    csv_text = content.decode("utf-8", errors="replace")
    count = MarketDataService.import_from_csv(db, csv_text, source_label=f"CSV Upload: {file.filename}")
    return {"success": True, "records_imported": count}


# -----------------------------------------------------------------------------
# GENUINE LOCATION, REVERSE GEOCODING, NEARBY MANDIS & PREFERENCE ENDPOINTS
# -----------------------------------------------------------------------------

@router.get("/locations/catalog")
def get_market_location_catalog(
    state: Optional[str] = Query(default=None),
    district: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    """Return Indian states, state-filtered districts, district-filtered taluks (where supported), and actual available mandis."""
    return get_location_catalog(db, state=state, district=district)


@router.get("/locations/places")
def search_market_places(
    q: str = Query(..., min_length=2, description="Village, town, or city search term"),
    state: Optional[str] = Query(default=None),
    district: Optional[str] = Query(default=None),
    taluk: Optional[str] = Query(default=None),
    limit: int = Query(default=8, ge=1, le=20),
):
    """Search genuine Indian villages/towns/cities via Nominatim and India Post."""
    places = search_genuine_places(
        query=q,
        state=state,
        district=district,
        taluk=taluk,
        limit=limit,
    )
    return {"query": q, "places": places}


@router.post("/locations/validate", response_model=LocationValidationResponse)
def validate_market_location(
    payload: LocationValidationRequest,
    db: Session = Depends(get_db),
):
    """Strictly validate state, district, and mandi combinations without substituting random locations."""
    return validate_location_combination(
        db,
        state=payload.state,
        district=payload.district,
        taluk=payload.taluk,
        village=payload.village,
        market_name=payload.market_name,
    )


@router.post("/location/reverse-geocode", response_model=ReverseGeocodeResponse)
def reverse_geocode_farmer_location(
    payload: ReverseGeocodeRequest,
    db: Session = Depends(get_db),
):
    """Convert browser-supplied GPS coordinates into village/locality, taluk, district, and state without persisting raw coordinates."""
    return reverse_geocode_coordinates(
        db,
        latitude=payload.latitude,
        longitude=payload.longitude,
    )


@router.post("/nearby-mandis", response_model=NearbyMandisResponse)
def get_nearby_agricultural_markets(
    payload: NearbyMandisRequest,
    db: Session = Depends(get_db),
):
    """Find actual available mandis for a location; calculate distances strictly when real coordinates are available."""
    return find_nearby_mandis(
        db,
        state=payload.state,
        district=payload.district,
        crop_name=payload.crop_name,
        latitude=payload.latitude,
        longitude=payload.longitude,
        limit=payload.limit,
    )


@router.get("/intelligence")
def get_location_scoped_market_intelligence(
    crop_name: Optional[str] = Query(default=None),
    state: Optional[str] = Query(default=None),
    district: Optional[str] = Query(default=None),
    market_name: Optional[str] = Query(default=None),
    taluk: Optional[str] = Query(default=None),
    village: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    """Return validated market price records, district mandis, and alternative available markets for the selected location & crop."""
    return get_market_intelligence_for_location(
        db,
        crop_name=crop_name,
        state=state,
        district=district,
        market_name=market_name,
        taluk=taluk,
        village=village,
    )


@router.get("/location-preference", response_model=MarketLocationPreferenceResponse)
def get_saved_market_location_preference(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Retrieve the user's separately saved Market Intelligence location selection."""
    return get_market_location_preference(db, current_user.id)


@router.put("/location-preference", response_model=MarketLocationPreferenceResponse)
def update_saved_market_location_preference(
    payload: MarketLocationPreferencePayload,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Save the user's Market Intelligence location separately from their profile address (never stores raw coordinates)."""
    return save_market_location_preference(
        db,
        current_user.id,
        selection_mode=payload.selection_mode,
        is_gps_verified=payload.is_gps_verified,
        state=payload.state,
        district=payload.district,
        taluk=payload.taluk,
        village=payload.village,
        market_name=payload.market_name,
        location_label=payload.location_label,
    )
