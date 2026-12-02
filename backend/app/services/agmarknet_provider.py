"""Official AGMARKNET & Government Open Data (OGD India) online providers.

STRICT ZERO-DEMO POLICY:
- Makes genuine HTTP requests only to permitted, documented, unauthenticated public resources.
- Does NOT bypass CAPTCHAs (e.g. Agmarknet 2.0 captcha-protected report endpoints are skipped).
- Does NOT fabricate, simulate, or hardcode fallback price records.
"""

from __future__ import annotations

import logging
import threading
import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import httpx

logger = logging.getLogger(__name__)

OGD_CATALOG_RESOURCE_UUID = "9ef84268-d588-465a-a308-a864a43d0070"
OGD_CATALOG_META_URL = (
    f"https://www.data.gov.in/backend/dmspublic/v1/resources?filters[uuid]={OGD_CATALOG_RESOURCE_UUID}"
)
OGD_PUBLIC_XML_URL = (
    "https://www.data.gov.in/files/ogd20/ogdpv2dms/s3fs-public/Date-Wise-Prices-all-Commodity.xml"
)

AGMARKNET_DASHBOARD_BASE_URL = "https://api.agmarknet.gov.in/v1/dashboard-default-data/"
AGMARKNET_MARKETWISE_URL = f"{AGMARKNET_DASHBOARD_BASE_URL}?dashboard=marketwise_price_arrival"

DEFAULT_HEADERS = {
    "User-Agent": "AgriConnect-AI/1.0 (Agricultural Market Information Client)",
    "Accept": "application/json, application/xml, text/xml, */*",
}

AGMARKNET_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AgriConnect-AI/1.0",
    "Accept": "application/json",
    "Origin": "https://agmarknet.gov.in",
    "Referer": "https://agmarknet.gov.in/",
}


@dataclass
class ProviderFetchResult:
    source_key: str
    source_name: str
    source_url: str
    access_method: str
    requires_api_key: bool
    connected: bool
    status: str  # CONNECTED | UNAVAILABLE
    records: List[Dict[str, Any]] = field(default_factory=list)
    fetched_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    latest_record_date: Optional[str] = None
    error_message: Optional[str] = None


_cache_lock = threading.Lock()
_xml_cache: Dict[str, Any] = {
    "fetched_at": None,
    "mono_ts": 0.0,
    "records": None,
    "source_url": OGD_PUBLIC_XML_URL,
}
_dash_cache: Dict[str, Any] = {
    "fetched_at": None,
    "mono_ts": 0.0,
    "records": None,
    "source_url": AGMARKNET_MARKETWISE_URL,
}

# Brief in-process cache purely to respect public government bandwidth during rapid filter UI actions.
# Force-refresh bypasses cache immediately. Never seeded with fake records.
CACHE_TTL_SECONDS = 600


def clear_provider_caches() -> None:
    """Clear in-memory HTTP response caches (useful in tests and explicit refreshes)."""
    with _cache_lock:
        for cache in (_xml_cache, _dash_cache):
            cache["fetched_at"] = None
            cache["mono_ts"] = 0.0
            cache["records"] = None


def _http_get_with_retries(
    url: str,
    *,
    headers: Dict[str, str],
    timeout_seconds: float = 20.0,
    max_retries: int = 2,
    params: Optional[Dict[str, Any]] = None,
) -> httpx.Response:
    last_exc: Optional[Exception] = None
    timeout = httpx.Timeout(connect=8.0, read=timeout_seconds, write=10.0, pool=8.0)

    for attempt in range(max_retries + 1):
        try:
            with httpx.Client(timeout=timeout, follow_redirects=True, headers=headers) as client:
                response = client.get(url, params=params)
                if response.status_code >= 500 and attempt < max_retries:
                    logger.warning(
                        "Upstream %s returned HTTP %s on attempt %d/%d; retrying",
                        url,
                        response.status_code,
                        attempt + 1,
                        max_retries + 1,
                    )
                    time.sleep(0.4 * (attempt + 1))
                    continue
                response.raise_for_status()
                return response
        except (httpx.RequestError, httpx.HTTPStatusError) as exc:
            last_exc = exc
            if isinstance(exc, httpx.HTTPStatusError) and exc.response.status_code < 500:
                raise
            if attempt < max_retries:
                logger.warning(
                    "Transient failure fetching %s (attempt %d/%d): %s",
                    url,
                    attempt + 1,
                    max_retries + 1,
                    exc,
                )
                time.sleep(0.4 * (attempt + 1))
                continue
            raise
    assert last_exc is not None
    raise last_exc


def _resolve_ogd_xml_url() -> str:
    """Look up the official public datafile URL via data.gov.in's public dataset metadata endpoint."""
    try:
        resp = _http_get_with_retries(
            OGD_CATALOG_META_URL,
            headers=DEFAULT_HEADERS,
            timeout_seconds=10.0,
            max_retries=1,
        )
        payload = resp.json()
        rows = (payload.get("data") or {}).get("rows") or []
        if rows and isinstance(rows[0], dict):
            datafiles = rows[0].get("datafile") or []
            if isinstance(datafiles, list) and datafiles and str(datafiles[0]).startswith("http"):
                return str(datafiles[0]).strip()
    except Exception as exc:
        logger.info("OGD metadata lookup skipped/failed (%s); using official OGD download URL.", exc)
    return OGD_PUBLIC_XML_URL


def fetch_ogd_agmarknet_xml(force_refresh: bool = False) -> ProviderFetchResult:
    """Fetch official mandi-level commodity prices from OGD India's downloadable XML resource."""
    now_mono = time.monotonic()
    with _cache_lock:
        if (
            not force_refresh
            and _xml_cache["records"] is not None
            and (now_mono - _xml_cache["mono_ts"]) < CACHE_TTL_SECONDS
        ):
            cached = list(_xml_cache["records"])
            return ProviderFetchResult(
                source_key="ogd_agmarknet_xml",
                source_name="AGMARKNET / OGD India Public Download (XML)",
                source_url=_xml_cache["source_url"],
                access_method="Public downloadable XML file (no API key)",
                requires_api_key=False,
                connected=True,
                status="CONNECTED",
                records=cached,
                fetched_at=_xml_cache["fetched_at"],
            )

    xml_url = _resolve_ogd_xml_url()
    try:
        resp = _http_get_with_retries(
            xml_url,
            headers=DEFAULT_HEADERS,
            timeout_seconds=25.0,
            max_retries=2,
        )
        root = ET.fromstring(resp.content)
        tables = root.findall(".//Table")
        parsed_rows: List[Dict[str, Any]] = []
        for table in tables:
            commodity = (table.findtext("Commodity") or "").strip()
            market = (table.findtext("Market") or "").strip()
            state = (table.findtext("State") or "").strip()
            district = (table.findtext("District") or "").strip()
            variety = (table.findtext("Variety") or "").strip() or None
            grade = (table.findtext("Grade") or "").strip() or None
            arrival_date = (table.findtext("Arrival_Date") or "").strip()
            min_p = (table.findtext("Min_x0020_Price") or "").strip()
            max_p = (table.findtext("Max_x0020_Price") or "").strip()
            modal_p = (table.findtext("Modal_x0020_Price") or "").strip()
            parsed_rows.append(
                {
                    "source_key": "ogd_agmarknet_xml",
                    "source_name": "AGMARKNET / OGD India Public Download (XML)",
                    "source_url": xml_url,
                    "price_basis": "MANDI_RANGE",
                    "crop_name": commodity,
                    "variety": variety,
                    "grade": grade,
                    "state": state,
                    "district": district,
                    "market_name": market,
                    "min_price": min_p,
                    "max_price": max_p,
                    "modal_price": modal_p,
                    "unit": "Quintal",
                    "currency": "INR",
                    "raw_reporting_date": arrival_date,
                }
            )

        fetched_at = datetime.now(timezone.utc)
        with _cache_lock:
            _xml_cache["records"] = parsed_rows
            _xml_cache["fetched_at"] = fetched_at
            _xml_cache["mono_ts"] = time.monotonic()
            _xml_cache["source_url"] = xml_url

        logger.info("OGD XML fetch succeeded: %d raw rows from %s", len(parsed_rows), xml_url)
        return ProviderFetchResult(
            source_key="ogd_agmarknet_xml",
            source_name="AGMARKNET / OGD India Public Download (XML)",
            source_url=xml_url,
            access_method="Public downloadable XML file (no API key)",
            requires_api_key=False,
            connected=True,
            status="CONNECTED",
            records=parsed_rows,
            fetched_at=fetched_at,
        )
    except Exception as exc:
        logger.error("OGD XML fetch failed (%s): %s", xml_url, exc)
        return ProviderFetchResult(
            source_key="ogd_agmarknet_xml",
            source_name="AGMARKNET / OGD India Public Download (XML)",
            source_url=xml_url,
            access_method="Public downloadable XML file (no API key)",
            requires_api_key=False,
            connected=False,
            status="UNAVAILABLE",
            records=[],
            fetched_at=datetime.now(timezone.utc),
            error_message=str(exc),
        )


def _extract_dashboard_date_labels(columns: Any) -> Dict[str, str]:
    """Extract column date labels such as {'as_on_price': '29 Nov, 2026', ...} from Agmarknet columns metadata."""
    date_map: Dict[str, str] = {}
    if not isinstance(columns, list):
        return date_map
    for grp in columns:
        if not isinstance(grp, dict):
            continue
        if grp.get("key") == "price_group":
            for col in grp.get("columns") or []:
                if isinstance(col, dict) and col.get("key") and col.get("title"):
                    date_map[str(col["key"])] = str(col["title"]).strip()
    return date_map


def fetch_agmarknet_dashboard_summary(force_refresh: bool = False) -> ProviderFetchResult:
    """Fetch live Agmarknet 2.0 public dashboard summary (permitted by robots.txt, no CAPTCHA, no API key).

    Note: Per-mandi Agmarknet 2.0 report endpoints require interactive CAPTCHA and are intentionally
    NOT bypassed. Only the public un-gated summary dashboard JSON endpoint is queried.
    """
    now_mono = time.monotonic()
    with _cache_lock:
        if (
            not force_refresh
            and _dash_cache["records"] is not None
            and (now_mono - _dash_cache["mono_ts"]) < CACHE_TTL_SECONDS
        ):
            cached = list(_dash_cache["records"])
            return ProviderFetchResult(
                source_key="agmarknet_dashboard",
                source_name="AGMARKNET 2.0 Public Dashboard Summary",
                source_url=_dash_cache["source_url"],
                access_method="Public unauthenticated JSON API (no API key)",
                requires_api_key=False,
                connected=True,
                status="CONNECTED",
                records=cached,
                fetched_at=_dash_cache["fetched_at"],
            )

    try:
        resp = _http_get_with_retries(
            AGMARKNET_DASHBOARD_BASE_URL,
            headers=AGMARKNET_HEADERS,
            params={"dashboard": "marketwise_price_arrival"},
            timeout_seconds=15.0,
            max_retries=2,
        )
        payload = resp.json()
        if payload.get("status") not in (True, "success"):
            raise ValueError(f"Agmarknet returned unsuccessful status: {payload.get('message')}")

        data_block = payload.get("data") or {}
        records = data_block.get("records") or []
        col_dates = _extract_dashboard_date_labels(data_block.get("columns"))

        parsed_rows: List[Dict[str, Any]] = []
        date_fields = [
            ("as_on_price", "as_on_arrival", "reported_date"),
            ("one_day_ago_price", "one_day_ago_arrival", None),
            ("two_day_ago_price", "two_day_ago_arrival", None),
        ]
        for rec in records:
            if not isinstance(rec, dict):
                continue
            cmdt_name = (rec.get("cmdt_name") or "").strip()
            msp_raw = rec.get("msp_price")
            if not cmdt_name:
                continue

            for price_key, arrival_key, direct_date_key in date_fields:
                price_val = rec.get(price_key)
                if price_val is None or str(price_val).strip() == "":
                    continue
                raw_dt = (
                    (rec.get(direct_date_key) or "").strip()
                    if direct_date_key and rec.get(direct_date_key)
                    else col_dates.get(price_key, "")
                )
                if not raw_dt:
                    # Strictly never invent missing dates
                    continue
                parsed_rows.append(
                    {
                        "source_key": "agmarknet_dashboard",
                        "source_name": "AGMARKNET 2.0 Public Dashboard Summary",
                        "source_url": AGMARKNET_MARKETWISE_URL,
                        "price_basis": "NATIONAL_WEIGHTED_AVG",
                        "crop_name": cmdt_name,
                        "variety": rec.get("cmdt_grp_name") or None,
                        "grade": "All-India Weighted Avg",
                        "state": "All India",
                        "district": "National Weighted Summary",
                        "market_name": "All-India Weighted Average (Agmarknet Dashboard)",
                        "min_price": None,
                        "max_price": None,
                        "modal_price": price_val,
                        "msp_price": msp_raw,
                        "arrival_tonnes": rec.get(arrival_key),
                        "unit": "Quintal",
                        "currency": "INR",
                        "raw_reporting_date": raw_dt,
                    }
                )

        fetched_at = datetime.now(timezone.utc)
        with _cache_lock:
            _dash_cache["records"] = parsed_rows
            _dash_cache["fetched_at"] = fetched_at
            _dash_cache["mono_ts"] = time.monotonic()

        logger.info("Agmarknet 2.0 dashboard summary fetch succeeded: %d date-commodity rows", len(parsed_rows))
        return ProviderFetchResult(
            source_key="agmarknet_dashboard",
            source_name="AGMARKNET 2.0 Public Dashboard Summary",
            source_url=AGMARKNET_MARKETWISE_URL,
            access_method="Public unauthenticated JSON API (no API key)",
            requires_api_key=False,
            connected=True,
            status="CONNECTED",
            records=parsed_rows,
            fetched_at=fetched_at,
        )
    except Exception as exc:
        logger.error("Agmarknet 2.0 dashboard fetch failed: %s", exc)
        return ProviderFetchResult(
            source_key="agmarknet_dashboard",
            source_name="AGMARKNET 2.0 Public Dashboard Summary",
            source_url=AGMARKNET_MARKETWISE_URL,
            access_method="Public unauthenticated JSON API (no API key)",
            requires_api_key=False,
            connected=False,
            status="UNAVAILABLE",
            records=[],
            fetched_at=datetime.now(timezone.utc),
            error_message=str(exc),
        )
