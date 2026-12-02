"""e-NAM (National Agriculture Market) public availability inspector.

Strict policy:
- Connect only through a documented, permitted public structured data interface.
- Never scrape restricted HTML/PHP UI views or bypass session/access controls.
- If no open programmatic data interface is available, honestly report `UNAVAILABLE`.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone

import httpx

from app.services.agmarknet_provider import ProviderFetchResult

logger = logging.getLogger(__name__)

ENAM_TRADE_DATA_URL = "https://enam.gov.in/web/dashboard/trade-data"


def fetch_enam_status() -> ProviderFetchResult:
    """Check whether e-NAM exposes a permitted structured JSON/CSV/XML public feed.

    Currently e-NAM serves interactive web HTML only (`text/html`) without an open
    unauthenticated JSON/CSV data API, so this source is reported honestly as UNAVAILABLE.
    """
    now_utc = datetime.now(timezone.utc)
    timeout = httpx.Timeout(connect=5.0, read=8.0, write=5.0, pool=5.0)

    try:
        with httpx.Client(
            timeout=timeout,
            follow_redirects=True,
            headers={"User-Agent": "AgriConnect-AI/1.0"},
        ) as client:
            resp = client.head(ENAM_TRADE_DATA_URL)
            content_type = (resp.headers.get("content-type") or "").lower()
            if resp.status_code == 200 and any(
                ct in content_type for ct in ("application/json", "text/csv", "application/xml", "text/xml")
            ):
                # Even if status were 200 JSON in the future, do not claim records until parsed cleanly.
                return ProviderFetchResult(
                    source_key="enam_portal",
                    source_name="e-NAM National Agriculture Market",
                    source_url=ENAM_TRADE_DATA_URL,
                    access_method="Structured Public Endpoint Check",
                    requires_api_key=False,
                    connected=False,
                    status="UNAVAILABLE",
                    records=[],
                    fetched_at=now_utc,
                    error_message="Structured e-NAM feed detected but parser not configured.",
                )

            return ProviderFetchResult(
                source_key="enam_portal",
                source_name="e-NAM National Agriculture Market",
                source_url=ENAM_TRADE_DATA_URL,
                access_method="No documented open REST/CSV/XML API (HTML portal only)",
                requires_api_key=False,
                connected=False,
                status="UNAVAILABLE",
                records=[],
                fetched_at=now_utc,
                error_message=(
                    f"e-NAM returned web HTML ({resp.status_code}, {content_type or 'text/html'}) "
                    "without a permitted open JSON/CSV/XML API; automated scraping is intentionally disabled."
                ),
            )
    except Exception as exc:
        logger.info("e-NAM availability check returned offline/unavailable: %s", exc)
        return ProviderFetchResult(
            source_key="enam_portal",
            source_name="e-NAM National Agriculture Market",
            source_url=ENAM_TRADE_DATA_URL,
            access_method="No documented open REST/CSV/XML API (HTML portal only)",
            requires_api_key=False,
            connected=False,
            status="UNAVAILABLE",
            records=[],
            fetched_at=now_utc,
            error_message=f"e-NAM automated public feed unavailable: {exc}",
        )
