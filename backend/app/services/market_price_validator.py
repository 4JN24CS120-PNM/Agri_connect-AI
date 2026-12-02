"""Strict validation, unit normalization, date checking, and commodity matching for online price records.

Zero tolerance for malformed, negative, future, or unrelated records.
"""

from __future__ import annotations

import hashlib
import math
import re
from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

IST_OFFSET = timedelta(hours=5, minutes=30)
STALE_THRESHOLD_DAYS = 7

# Distinctive multi-word commodity names that should NOT accidentally match single-word queries
# (e.g., searching "Potato" must not return "Sweet Potato", searching "Onion" shouldn't return "Spring Onion" unless requested?
# Wait: "Onion Green" vs "Onion" - usually distinct or green onion; handle explicitly below).
DISTINCT_COMPOUND_COMMODITIES = {
    "sweet potato",
    "bottle gourd",
    "bitter gourd",
    "ridge gourd",
    "snake gourd",
    "ash gourd",
    "sponge gourd",
    "pointed gourd",
    "ivy gourd",
    "green gram dal",
    "black gram dal",
    "bengal gram dal",
    "red gram dal",
    "french beans",
    "cluster beans",
    "broad beans",
    "soyabean",
}

DATE_FORMATS = (
    "%Y-%m-%d",
    "%d/%m/%Y",
    "%d-%m-%Y",
    "%d %b, %Y",
    "%d %B, %Y",
    "%d %b %Y",
    "%d-%b-%Y",
    "%d/%m/%y",
)


def current_ist_date() -> date:
    return (datetime.now(timezone.utc) + IST_OFFSET).date()


def parse_reporting_date(raw_date: Any, today: Optional[date] = None) -> Optional[date]:
    if not raw_date:
        return None
    text = re.sub(r"\s+", " ", str(raw_date).strip())
    if not text:
        return None
    ref_today = today or current_ist_date()
    for fmt in DATE_FORMATS:
        try:
            parsed = datetime.strptime(text, fmt).date()
            # Reject clearly absurd/future dates (> tomorrow IST)
            if parsed > ref_today + timedelta(days=1) or parsed.year < 2000:
                return None
            return parsed
        except ValueError:
            continue
    return None


def parse_positive_float(val: Any) -> Optional[float]:
    if val is None or isinstance(val, bool):
        return None
    text = str(val).strip().replace(",", "")
    if not text:
        return None
    try:
        num = float(text)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(num) or num <= 0:
        return None
    return round(num, 2)


def parse_optional_non_negative_float(val: Any) -> Optional[float]:
    if val is None or isinstance(val, bool):
        return None
    text = str(val).strip().replace(",", "")
    if not text:
        return None
    try:
        num = float(text)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(num) or num < 0:
        return None
    return round(num, 2)


def normalize_unit_and_currency(raw_unit: Any, raw_currency: Any = None) -> Optional[Tuple[str, str]]:
    text = (str(raw_unit or "").strip() or "Quintal").lower()
    if any(tok in text for tok in ("quintal", "qtl", "/q")):
        unit = "Quintal"
    elif any(tok in text for tok in ("kg", "kilogram")):
        unit = "Kg"
    elif any(tok in text for tok in ("tonne", "ton", "mt")):
        unit = "Tonne"
    else:
        return None

    currency = (str(raw_currency or "INR").strip() or "INR").upper()
    if currency in ("RS", "RS.", "RUPEES", "₹"):
        currency = "INR"
    return unit, currency


def compute_record_hash(
    source_key: str,
    crop_name: str,
    variety: Optional[str],
    state: str,
    district: str,
    market_name: str,
    reporting_date_iso: str,
    price_basis: str,
) -> str:
    payload = "|".join(
        [
            source_key.strip().lower(),
            crop_name.strip().lower(),
            (variety or "").strip().lower(),
            state.strip().lower(),
            district.strip().lower(),
            market_name.strip().lower(),
            reporting_date_iso.strip(),
            price_basis.strip().lower(),
        ]
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:32]


def _normalize_crop_tokens(name: str) -> List[str]:
    """Extract normalized primary and parenthetical aliases, e.g. 'Bajra(Pearl Millet/Cumbu)' -> ['bajra', 'pearl millet', 'cumbu']."""
    cleaned = name.strip().lower()
    parts = re.split(r"[()/,]+", cleaned)
    tokens: List[str] = []
    for p in parts:
        tok = re.sub(r"\s+", " ", re.sub(r"[^a-z0-9\s-]", " ", p)).strip(" -")
        if tok:
            tokens.append(tok)
    return tokens


def commodity_matches_query(crop_name: str, query: str) -> Tuple[bool, int]:
    """Strictly determine whether a record's crop_name genuinely matches the searched query.

    Returns (matches, match_rank) where higher rank = stronger exact match.
    Avoids false positives like returning 'Sweet Potato' when searching 'Potato'.
    """
    q_norm = re.sub(r"\s+", " ", query.strip().lower())
    c_norm = re.sub(r"\s+", " ", crop_name.strip().lower())
    if not q_norm or not c_norm:
        return False, 0

    if q_norm == c_norm:
        return True, 100

    # Handle plural tolerance carefully ('tomatoes' -> 'tomato', 'onions' -> 'onion', 'potatoes' -> 'potato')
    q_variants = {q_norm}
    if q_norm.endswith("oes") and len(q_norm) > 4:
        q_variants.add(q_norm[:-2])
    if q_norm.endswith("s") and len(q_norm) > 3:
        q_variants.add(q_norm[:-1])

    aliases = _normalize_crop_tokens(c_norm)
    primary = aliases[0] if aliases else c_norm

    for qv in q_variants:
        if qv == primary:
            return True, 95
        if qv in aliases:
            return True, 85

    # Prefix / qualified variants like 'Banana - Green', 'Mango (Raw-Ripe)', 'Paddy(Common)'
    # Guard against matching distinct compounds such as 'Sweet Potato' when query is 'Potato'.
    for qv in q_variants:
        if c_norm in DISTINCT_COMPOUND_COMMODITIES and qv != c_norm:
            continue
        if primary.startswith(f"{qv} ") or primary.startswith(f"{qv}-"):
            # Skip 'Onion Green' ONLY? Wait: Onion Green is green spring onion, whereas 'Banana - Green' is green banana.
            # Allow subtype with lower rank (70) so exact Onion comes first!
            return True, 70
        # Multi-word queries (e.g. 'Green Gram', 'Red Gram', 'Sweet Potato')
        if " " in qv and re.search(rf"\b{re.escape(qv)}\b", c_norm):
            return True, 75

    return False, 0


def validate_and_normalize_record(
    raw: Dict[str, Any],
    *,
    today: Optional[date] = None,
    stale_threshold_days: int = STALE_THRESHOLD_DAYS,
) -> Optional[Dict[str, Any]]:
    """Validate raw fetched record strictly; return normalized dict or None if invalid."""
    crop_name = (raw.get("crop_name") or "").strip()
    state = (raw.get("state") or "").strip()
    district = (raw.get("district") or "").strip()
    market_name = (raw.get("market_name") or "").strip()
    price_basis = (raw.get("price_basis") or "MANDI_RANGE").strip()

    if not crop_name or not state or not district or not market_name:
        return None

    parsed_dt = parse_reporting_date(raw.get("raw_reporting_date"), today=today)
    if parsed_dt is None:
        return None

    unit_pair = normalize_unit_and_currency(raw.get("unit"), raw.get("currency"))
    if unit_pair is None:
        return None
    unit, currency = unit_pair

    modal_price = parse_positive_float(raw.get("modal_price"))
    if modal_price is None:
        return None

    min_price = parse_positive_float(raw.get("min_price"))
    max_price = parse_positive_float(raw.get("max_price"))

    missing_fields: List[str] = []
    if price_basis == "MANDI_RANGE":
        # Strict validation: mandi-level price records must have valid min, max, modal hierarchy
        if min_price is None or max_price is None:
            return None
        if min_price > max_price:
            return None
        # Allow strict or equal bounds; reject inverted ranges where modal < min or modal > max
        if modal_price < min_price or modal_price > max_price:
            return None
    else:
        if min_price is None:
            missing_fields.append("min_price")
        if max_price is None:
            missing_fields.append("max_price")

    variety = (raw.get("variety") or "").strip() or None
    grade = (raw.get("grade") or "").strip() or None
    if not variety:
        missing_fields.append("variety")

    ref_today = today or current_ist_date()
    age_days = max(0, (ref_today - parsed_dt).days)
    is_stale = age_days > stale_threshold_days
    reporting_iso = parsed_dt.isoformat()

    stale_warning = None
    if is_stale:
        stale_warning = (
            f"Stale data notice: Latest verified price record from this source is dated {reporting_iso} "
            f"({age_days} days old) and is retained strictly as historical market reference, not today's price."
        )

    source_key = (raw.get("source_key") or "unknown").strip()
    rec_hash = compute_record_hash(
        source_key=source_key,
        crop_name=crop_name,
        variety=variety,
        state=state,
        district=district,
        market_name=market_name,
        reporting_date_iso=reporting_iso,
        price_basis=price_basis,
    )

    return {
        "record_hash": rec_hash,
        "crop_name": crop_name,
        "variety": variety,
        "grade": grade,
        "min_price": min_price,
        "max_price": max_price,
        "modal_price": modal_price,
        "msp_price": parse_positive_float(raw.get("msp_price")),
        "arrival_tonnes": parse_optional_non_negative_float(raw.get("arrival_tonnes")),
        "unit": unit,
        "currency": currency,
        "price_basis": price_basis,
        "market_name": market_name,
        "district": district,
        "state": state,
        "reporting_date": reporting_iso,
        "raw_reporting_date": str(raw.get("raw_reporting_date") or reporting_iso),
        "age_days": age_days,
        "is_stale": is_stale,
        "stale_warning": stale_warning,
        "missing_fields": missing_fields,
        "source": (raw.get("source_name") or raw.get("source") or source_key).strip(),
        "source_key": source_key,
        "source_url": (raw.get("source_url") or "").strip(),
    }
