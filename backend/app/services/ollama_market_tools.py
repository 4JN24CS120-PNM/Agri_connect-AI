"""Ollama integration tools for Live Online Crop Price search & explanation.

Workflow enforced:
Farmer question -> Ollama understands crop/location -> Backend fetches online market records
-> Backend validates records -> Ollama explains retrieved records only -> UI shows genuine data.

Rules:
- Never expose demo/seeded prices to Ollama for live price answers.
- Never invent prices when sources are unavailable or a crop is missing.
- Always surface reporting date, market, source, missing fields, and stale-data warnings.
- Normal live crop price search works 100% independently if Ollama is offline.
"""

from __future__ import annotations

import json
import logging
import os
import re
from typing import Any, Dict, List, Optional

import httpx
from sqlalchemy.orm import Session

from app.core.config import settings
from app.services.market_price_service import (
    NO_RECORDS_MSG,
    UNAVAILABLE_MSG,
    search_live_crop_prices,
)

logger = logging.getLogger(__name__)

# Common Indian states and popular commodity keywords solely for deterministic query-entity parsing
# when Ollama is offline or declines JSON extraction — contains ZERO price/market numbers.
INDIAN_STATES = (
    "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh", "Chattisgarh",
    "Delhi", "Goa", "Gujarat", "Haryana", "Himachal Pradesh", "Jammu and Kashmir",
    "Jharkhand", "Karnataka", "Kerala", "Madhya Pradesh", "Maharashtra", "Manipur",
    "Meghalaya", "Mizoram", "Nagaland", "Odisha", "Punjab", "Rajasthan", "Sikkim",
    "Tamil Nadu", "Telangana", "Tripura", "Uttar Pradesh", "Uttarakhand", "West Bengal",
)

COMMON_QUERY_CROPS = (
    "sweet potato", "green gram", "black gram", "bengal gram", "red gram", "pearl millet",
    "finger millet", "tomato", "onion", "potato", "mango", "banana", "wheat", "paddy",
    "rice", "maize", "cotton", "soyabean", "groundnut", "mustard", "jowar", "bajra",
    "ragi", "barley", "chilli", "garlic", "ginger", "cabbage", "cauliflower", "brinjal",
    "bhindi", "ladies finger", "apple", "orange", "grapes", "papaya", "pomegranate",
    "turmeric", "coriander", "lentil", "masur", "arhar", "tur", "moong", "urd", "copra",
)


def _get_ollama_config() -> tuple[str, str]:
    base_url = (os.getenv("OLLAMA_BASE_URL") or getattr(settings, "OLLAMA_BASE_URL", "http://localhost:11434")).rstrip("/")
    model = os.getenv("OLLAMA_MODEL") or getattr(settings, "OLLAMA_MODEL", "qwen2.5:0.5b")
    return base_url, model


def _deterministic_parse_question(question: str) -> Dict[str, Optional[str]]:
    text = (question or "").strip()
    lower = text.lower()
    detected_crop: Optional[str] = None
    detected_state: Optional[str] = None

    for st in INDIAN_STATES:
        if re.search(rf"\b{re.escape(st.lower())}\b", lower):
            detected_state = st
            break

    for crop in COMMON_QUERY_CROPS:
        if re.search(rf"\b{re.escape(crop)}\b", lower):
            detected_crop = crop.title()
            break

    if not detected_crop and text:
        # Strip filler question words conservatively if user just typed a short phrase like "Coriander prices"
        cleaned = re.sub(
            r"\b(what|is|are|the|today|todays|today's|current|live|latest|price|prices|rate|rates|mandi|market|in|of|for|at|per|quintal|tell|me|show|check|about|india)\b",
            " ",
            lower,
        )
        if detected_state:
            cleaned = cleaned.replace(detected_state.lower(), " ")
        cleaned = re.sub(r"[^a-z\s-]", " ", cleaned)
        tokens = [t for t in cleaned.split() if len(t) >= 3]
        if tokens:
            detected_crop = tokens[0].title()

    return {
        "crop_name": detected_crop,
        "state": detected_state,
        "district": None,
        "market": None,
    }


def understand_crop_question_with_ollama(question: str) -> tuple[Dict[str, Optional[str]], bool, Optional[str]]:
    """Use local Ollama to extract crop and location entities from a farmer question, with safe parser fallback."""
    fallback = _deterministic_parse_question(question)
    base_url, model = _get_ollama_config()

    prompt = (
        "Extract ONLY the agricultural commodity name and optional Indian location filters from the user question.\n"
        'Return strict JSON with keys: "crop_name", "state", "district", "market" (use null if not mentioned).\n'
        "Do NOT include any prices or explanations.\n"
        f"Question: {question}"
    )
    try:
        with httpx.Client(timeout=httpx.Timeout(connect=3.0, read=15.0, write=5.0, pool=3.0)) as client:
            resp = client.post(
                f"{base_url}/api/chat",
                json={
                    "model": model,
                    "messages": [{"role": "user", "content": prompt}],
                    "stream": False,
                    "format": "json",
                    "options": {"temperature": 0.0, "num_predict": 120},
                },
            )
            if resp.status_code != 200:
                return fallback, False, f"Ollama HTTP {resp.status_code}"
            content = ((resp.json().get("message") or {}).get("content") or "").strip()
            parsed = json.loads(content)
            if isinstance(parsed, dict):
                q_lower = question.lower()

                def _verified_slot(raw_val: Any, fb_val: Optional[str]) -> Optional[str]:
                    val = str(raw_val or "").strip()
                    if not val or val.lower() in ("null", "none", "n/a", "india", "all india", "unknown", "market", "mandi"):
                        return fb_val
                    # Grounding check: compact local models must not hallucinate states/districts/markets not in the user question
                    if val.lower() in q_lower:
                        return val
                    return fb_val

                crop_cand = str(parsed.get("crop_name") or "").strip()
                if not crop_cand or crop_cand.lower() in ("null", "none", "n/a") or (crop_cand.lower() not in q_lower and fallback.get("crop_name")):
                    crop = fallback.get("crop_name")
                else:
                    crop = crop_cand
                return (
                    {
                        "crop_name": crop,
                        "state": _verified_slot(parsed.get("state"), fallback.get("state")),
                        "district": _verified_slot(parsed.get("district"), fallback.get("district")),
                        "market": _verified_slot(parsed.get("market"), fallback.get("market")),
                    },
                    True,
                    None,
                )
    except Exception as exc:
        logger.info("Ollama entity parsing skipped (%s); using deterministic question parser.", exc)
        return fallback, False, str(exc)

    return fallback, True, None


def execute_live_market_tool(db: Optional[Session], args: Dict[str, Any]) -> tuple[Dict[str, Any], List[str]]:
    """Tool execution backend for AgriConnect's Ollama chatbot (`get_market_prices` / `search_live_crop_prices`).

    Strictly returns ONLY verified online retrieved market records (zero demo data).
    """
    crop = (args.get("crop_name") or args.get("crop") or "").strip()
    state = (args.get("state") or "").strip() or None
    district = (args.get("district") or "").strip() or None
    market = (args.get("market") or "").strip() or None

    result = search_live_crop_prices(
        db,
        crop_name=crop,
        state=state,
        district=district,
        market=market,
    )

    sources_used = [
        f"{s['source_name']} ({s['status']})"
        for s in (result.get("sources") or [])
    ] or ["AGMARKNET / OGD Online Sources"]

    compact_sources = [
        {
            "source_key": s["source_key"],
            "source_name": s["source_name"],
            "status": s["status"],
            "latest_record_date": s.get("latest_record_date"),
            "last_success_at": (
                s["last_success_at"].isoformat()
                if hasattr(s.get("last_success_at"), "isoformat")
                else s.get("last_success_at")
            ),
            "error_message": s.get("error_message"),
        }
        for s in (result.get("sources") or [])
    ]

    status = result.get("status")
    if status == "UNAVAILABLE":
        return (
            {
                "status": "UNAVAILABLE",
                "error": UNAVAILABLE_MSG,
                "records": [],
                "retained_history_records_count": len(result.get("retained_history_records") or []),
                "sources": compact_sources,
                "instruction": "Report clearly that live market sources are unavailable and do NOT invent any price numbers.",
            },
            sources_used,
        )

    if status in ("NO_DATA", "INVALID_QUERY"):
        return (
            {
                "status": status,
                "error": result.get("message") or NO_RECORDS_MSG,
                "records": [],
                "sources": compact_sources,
                "instruction": "Tell the farmer no verified online price records were found for this crop/filter. Do NOT guess prices.",
            },
            sources_used,
        )

    compact_records = [
        {
            "crop_name": r["crop_name"],
            "variety": r.get("variety"),
            "market_name": r["market_name"],
            "district": r["district"],
            "state": r["state"],
            "min_price": r.get("min_price"),
            "max_price": r.get("max_price"),
            "modal_price": r["modal_price"],
            "unit": r["unit"],
            "currency": r["currency"],
            "price_basis": r["price_basis"],
            "reporting_date": r["reporting_date"],
            "is_stale": r["is_stale"],
            "stale_warning": r.get("stale_warning"),
            "missing_fields": r.get("missing_fields", []),
            "source": r["source"],
        }
        for r in (result.get("records") or [])[:10]
    ]

    return (
        {
            "status": status,
            "summary": result.get("summary"),
            "records": compact_records,
            "price_history": (result.get("price_history") or [])[:7],
            "stale_warning": (result.get("summary") or {}).get("stale_warning"),
            "sources": compact_sources,
            "instruction": (
                "Explain ONLY using the numbers, markets, units (INR/Quintal), reporting dates, "
                "missing fields, and stale warnings in this verified JSON. Never estimate or invent missing values."
            ),
        },
        sources_used,
    )


def ask_ollama_about_live_prices(
    db: Optional[Session],
    *,
    question: Optional[str] = None,
    crop_name: Optional[str] = None,
    state: Optional[str] = None,
    district: Optional[str] = None,
    market: Optional[str] = None,
    language: str = "en",
) -> Dict[str, Any]:
    """Full Section-4 pipeline: understand question -> fetch & validate online data -> explain via Ollama."""
    ollama_up = False
    ai_error: Optional[str] = None
    parsed_query: Dict[str, Optional[str]] = {
        "crop_name": (crop_name or "").strip() or None,
        "state": (state or "").strip() or None,
        "district": (district or "").strip() or None,
        "market": (market or "").strip() or None,
    }

    if question and question.strip() and not parsed_query["crop_name"]:
        parsed_q, ollama_used, parse_err = understand_crop_question_with_ollama(question.strip())
        parsed_query["crop_name"] = parsed_q.get("crop_name")
        if not parsed_query["state"]:
            parsed_query["state"] = parsed_q.get("state")
        if not parsed_query["district"]:
            parsed_query["district"] = parsed_q.get("district")
        if not parsed_query["market"]:
            parsed_query["market"] = parsed_q.get("market")
        ollama_up = ollama_used
        if parse_err:
            ai_error = parse_err

    search_result = search_live_crop_prices(
        db,
        crop_name=parsed_query.get("crop_name") or "",
        state=parsed_query.get("state"),
        district=parsed_query.get("district"),
        market=parsed_query.get("market"),
    )

    status = search_result.get("status")
    summary = search_result.get("summary") or {}
    records = search_result.get("records") or []
    sources = search_result.get("sources") or []
    base_url, model = _get_ollama_config()

    # When no records were retrieved (UNAVAILABLE / NO_DATA / INVALID_QUERY), never risk LLM hallucination;
    # still check if Ollama is up cleanly if needed, or return exact verified backend message directly.
    if status in ("UNAVAILABLE", "NO_DATA", "INVALID_QUERY") or not records:
        exact_msg = UNAVAILABLE_MSG if status == "UNAVAILABLE" else (search_result.get("message") or NO_RECORDS_MSG)
        return {
            "parsed_query": parsed_query,
            "explanation": exact_msg,
            "ollama_available": ollama_up,
            "model_used": model,
            "ai_error": ai_error,
            "search_result": search_result,
        }

    # Build a crisp, unambiguous factual summary of ONLY retrieved verified records for compact local LLMs
    facts_lines = [
        f"Crop Searched: {summary.get('crop_query')}",
        f"Unit & Currency: {summary.get('currency', 'INR')} per {summary.get('unit', 'Quintal')}",
        f"Total Matched Verified Records: {summary.get('total_records')}",
        f"Latest Reporting Date Overall: {summary.get('latest_reporting_date')}",
    ]
    if summary.get("national_weighted_avg") is not None:
        facts_lines.append(
            f"All-India Weighted Average (AGMARKNET 2.0 Public Dashboard): ₹{summary.get('national_weighted_avg')}/Quintal "
            f"on {summary.get('national_reporting_date')} (note: this national summary does not report min/max prices)."
        )
    if summary.get("min_price") is not None and summary.get("max_price") is not None:
        facts_lines.append(
            f"Mandi Price Summary across matched mandis on {summary.get('mandi_reporting_date')}: "
            f"Minimum ₹{summary.get('min_price')}, Maximum ₹{summary.get('max_price')}, Modal Average ₹{summary.get('modal_price_avg')} INR/Quintal."
        )
    if summary.get("stale_warning"):
        facts_lines.append(f"Stale Data Warning: {summary.get('stale_warning')}")

    facts_lines.append("\nTop Verified Retrieved Market Records:")
    for r in records[:6]:
        min_txt = f"₹{r['min_price']}" if r.get("min_price") is not None else "Missing"
        max_txt = f"₹{r['max_price']}" if r.get("max_price") is not None else "Missing"
        stale_txt = f"STALE ({r['age_days']} days old)" if r.get("is_stale") else "CURRENT"
        facts_lines.append(
            f"- Market: {r['market_name']} ({r['district']}, {r['state']}) | Variety: {r.get('variety') or 'Not specified'} | "
            f"Min: {min_txt} | Max: {max_txt} | Modal: ₹{r['modal_price']} INR/{r['unit']} | "
            f"Date: {r['reporting_date']} [{stale_txt}] | Source: {r['source']}"
        )

    lang_labels = {"en": "English", "hi": "Hindi", "kn": "Kannada", "mr": "Marathi", "ta": "Tamil", "te": "Telugu"}
    lang_label = lang_labels.get(language, "English")

    sys_prompt = (
        f"You are AgriConnect AI Price Explainer. Respond clearly in {lang_label}.\n"
        "STRICT RULES:\n"
        "1. Explain ONLY using the verified market numbers, markets, states/districts, sources, and reporting dates provided in the user prompt.\n"
        "2. Explicitly state the Market/Summary name, Reporting Date, Min, Max, Modal prices in INR/Quintal, and Source.\n"
        "3. Explicitly point out any missing fields (e.g. if Minimum/Maximum is Missing or Variety is Not specified) and repeat any Stale Data Warning prominently.\n"
        "4. Never estimate or invent any additional prices."
    )

    crop_disp = parsed_query.get("crop_name") or summary.get("crop_query") or ""
    q_disp = question or f"Explain verified prices for {crop_disp}"

    try:
        with httpx.Client(timeout=httpx.Timeout(connect=5.0, read=45.0, write=5.0, pool=5.0)) as client:
            resp = client.post(
                f"{base_url}/api/chat",
                json={
                    "model": model,
                    "messages": [
                        {"role": "system", "content": sys_prompt},
                        {
                            "role": "user",
                            "content": (
                                f"Farmer Question: {q_disp}\n\n"
                                + "\n".join(facts_lines)
                                + "\n\nProvide a concise, accurate explanation for the farmer citing these exact retrieved markets, prices, dates, missing fields, and stale notices."
                            ),
                        },
                    ],
                    "stream": False,
                    "options": {"temperature": 0.1, "num_predict": 350},
                },
            )
            if resp.status_code == 200:
                reply = ((resp.json().get("message") or {}).get("content") or "").strip()
                if reply:
                    return {
                        "parsed_query": parsed_query,
                        "explanation": reply,
                        "ollama_available": True,
                        "model_used": model,
                        "ai_error": None,
                        "search_result": search_result,
                    }
            ai_error = f"Ollama returned HTTP {resp.status_code}"
    except Exception as exc:
        logger.warning("Ollama explanation unavailable (%s); returning raw verified records independently.", exc)
        ai_error = f"Local Ollama AI service is currently unavailable ({exc}). Verified market records above are unaffected."

    # Deterministic, non-fabricated fallback summary ONLY citing verified status when Ollama is offline
    if status == "UNAVAILABLE":
        factual_notice = UNAVAILABLE_MSG
    elif status in ("NO_DATA", "INVALID_QUERY"):
        factual_notice = search_result.get("message") or NO_RECORDS_MSG
    else:
        factual_notice = (
            f"Ollama AI explanation is temporarily offline, but {len(records)} verified record(s) for "
            f"{summary.get('crop_query')} were retrieved directly from online sources "
            f"(latest reporting date: {summary.get('latest_reporting_date')}). "
            + (summary.get("stale_warning") or "")
        ).strip()

    return {
        "parsed_query": parsed_query,
        "explanation": factual_notice,
        "ollama_available": False,
        "model_used": model,
        "ai_error": ai_error,
        "search_result": search_result,
    }
