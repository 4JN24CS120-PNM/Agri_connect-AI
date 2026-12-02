"""Reusable Cashfree Payment Gateway PG API client (v2026-01-01 / configurable).

Security & Reliability:
- Never hardcodes API keys; reads strictly from configured environment settings at runtime.
- Never logs CASHFREE_SECRET_KEY or payment_session_id tokens.
- Uses official documented HMAC-SHA256 webhook signature verification over (timestamp + raw_body).
- Zero mock payments or fake success responses: if credentials or Easy Split are unavailable, reports honestly.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import logging
import time
from typing import Any, Dict, List, Optional, Tuple

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)


class CashfreeConfigError(Exception):
    """Raised when Cashfree credentials are missing or invalid."""


class CashfreeAPIError(Exception):
    """Raised when Cashfree upstream returns a non-success response or network failure."""

    def __init__(self, message: str, status_code: int = 502, code: Optional[str] = None, raw_body: Optional[Dict[str, Any]] = None):
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.raw_body = raw_body or {}


def get_cashfree_runtime_config() -> Dict[str, Any]:
    """Read live Cashfree configuration cleanly from Settings / OS environment without exposing secrets."""
    import os

    app_id = (
        os.environ["CASHFREE_APP_ID"]
        if "CASHFREE_APP_ID" in os.environ
        else (settings.CASHFREE_APP_ID or "")
    ).strip()
    secret_key = (
        os.environ["CASHFREE_SECRET_KEY"]
        if "CASHFREE_SECRET_KEY" in os.environ
        else (settings.CASHFREE_SECRET_KEY or "")
    ).strip()
    env = (os.getenv("CASHFREE_ENV") or settings.CASHFREE_ENV or "SANDBOX").strip().upper()
    if env not in ("SANDBOX", "PRODUCTION"):
        env = "SANDBOX"
    api_version = (os.getenv("CASHFREE_API_VERSION") or settings.CASHFREE_API_VERSION or "2026-01-01").strip()
    webhook_secret = (
        os.environ["CASHFREE_WEBHOOK_SECRET"]
        if "CASHFREE_WEBHOOK_SECRET" in os.environ
        else (settings.CASHFREE_WEBHOOK_SECRET or secret_key)
    ).strip()
    base_url = "https://api.cashfree.com/pg" if env == "PRODUCTION" else "https://sandbox.cashfree.com/pg"
    commission_pct = float(
        os.getenv("CASHFREE_PLATFORM_COMMISSION_PERCENT")
        or settings.CASHFREE_PLATFORM_COMMISSION_PERCENT
        or 2.5
    )
    buyer_fee_pct = float(
        os.getenv("CASHFREE_BUYER_PLATFORM_FEE_PERCENT")
        or settings.CASHFREE_BUYER_PLATFORM_FEE_PERCENT
        or 0.0
    )
    frontend_base = (os.getenv("FRONTEND_BASE_URL") or settings.FRONTEND_BASE_URL or "http://127.0.0.1:5173").rstrip("/")
    backend_public = (os.getenv("BACKEND_PUBLIC_URL") or settings.BACKEND_PUBLIC_URL or "http://127.0.0.1:8000").rstrip("/")

    # Treat obvious template strings cleanly as unconfigured
    is_placeholder = app_id in ("", "your_app_id") or secret_key in ("", "your_secret_key")

    return {
        "configured": bool(app_id and secret_key and not is_placeholder),
        "app_id": app_id,
        "secret_key": secret_key,
        "webhook_secret": webhook_secret,
        "env": env,
        "checkout_mode": "production" if env == "PRODUCTION" else "sandbox",
        "api_version": api_version,
        "base_url": base_url,
        "platform_commission_percent": commission_pct,
        "buyer_platform_fee_percent": buyer_fee_pct,
        "frontend_base_url": frontend_base,
        "backend_public_url": backend_public,
    }


def _headers(cfg: Dict[str, Any]) -> Dict[str, str]:
    return {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "x-api-version": cfg["api_version"],
        "x-client-id": cfg["app_id"],
        "x-client-secret": cfg["secret_key"],
    }


def _request_cashfree(
    method: str,
    path: str,
    *,
    json_body: Optional[Dict[str, Any]] = None,
    timeout_seconds: float = 20.0,
) -> Tuple[int, Dict[str, Any]]:
    cfg = get_cashfree_runtime_config()
    if not cfg["configured"]:
        raise CashfreeConfigError(
            "Cashfree credentials (CASHFREE_APP_ID and CASHFREE_SECRET_KEY) are not configured in backend environment."
        )

    url = f"{cfg['base_url']}/{path.lstrip('/')}"
    timeout = httpx.Timeout(connect=8.0, read=timeout_seconds, write=10.0, pool=8.0)

    try:
        with httpx.Client(timeout=timeout) as client:
            resp = client.request(
                method=method.upper(),
                url=url,
                headers=_headers(cfg),
                json=json_body,
            )
    except httpx.RequestError as exc:
        logger.error("Cashfree network error calling %s %s: %s", method, path, type(exc).__name__)
        raise CashfreeAPIError(f"Unable to reach Cashfree PG servers: {exc}", status_code=502) from exc

    try:
        data = resp.json() if resp.content else {}
    except Exception:
        data = {"raw_text": resp.text[:300]}

    if resp.status_code >= 400:
        err_msg = (
            (data.get("message") if isinstance(data, dict) else None)
            or f"Cashfree API returned HTTP {resp.status_code}"
        )
        err_code = data.get("code") if isinstance(data, dict) else None
        logger.warning(
            "Cashfree API %s %s returned HTTP %s (code=%s, message=%s)",
            method,
            path,
            resp.status_code,
            err_code,
            err_msg,
        )
        raise CashfreeAPIError(err_msg, status_code=resp.status_code, code=err_code, raw_body=data if isinstance(data, dict) else {})

    return resp.status_code, data if isinstance(data, dict) else {"items": data}


class CashfreeService:
    """Wrapper over official Cashfree PG APIs (Orders, Payments, Refunds, Easy Split, Webhooks)."""

    @staticmethod
    def verify_webhook_signature(
        raw_body_bytes: bytes,
        signature_header: Optional[str],
        timestamp_header: Optional[str],
        *,
        max_age_seconds: int = 900,
    ) -> Tuple[bool, Optional[str]]:
        """Verify Cashfree webhook signature per official docs: Base64(HMAC_SHA256(secret, timestamp + rawBody))."""
        cfg = get_cashfree_runtime_config()
        secret = cfg.get("webhook_secret") or cfg.get("secret_key")
        if not secret:
            return False, "Cashfree webhook secret is not configured."
        if not signature_header or not timestamp_header:
            return False, "Missing x-webhook-signature or x-webhook-timestamp header."

        try:
            # Cashfree timestamps are milliseconds since epoch (or seconds if 10 digits)
            ts_num = int(str(timestamp_header).strip())
            if ts_num > 10_000_000_000:
                ts_sec = ts_num / 1000.0
            else:
                ts_sec = float(ts_num)
            if abs(time.time() - ts_sec) > max_age_seconds:
                return False, "Webhook timestamp outside allowed tolerance window."
        except ValueError:
            return False, "Malformed x-webhook-timestamp header."

        try:
            raw_str = raw_body_bytes.decode("utf-8")
        except UnicodeDecodeError:
            return False, "Invalid UTF-8 webhook payload."

        signed_payload = f"{timestamp_header}{raw_str}".encode("utf-8")
        expected_sig = base64.b64encode(
            hmac.new(secret.encode("utf-8"), signed_payload, hashlib.sha256).digest()
        ).decode("utf-8")

        if not hmac.compare_digest(expected_sig, signature_header.strip()):
            return False, "Invalid webhook signature."
        return True, None

    @staticmethod
    def check_easy_split_status() -> Dict[str, Any]:
        """Check Cashfree Easy Split account capability honestly without assuming it is enabled."""
        cfg = get_cashfree_runtime_config()
        if not cfg["configured"]:
            return {
                "enabled": False,
                "status": "NOT_CONFIGURED",
                "message": "Cashfree credentials are not configured.",
            }
        try:
            _, data = _request_cashfree("GET", "/easy-split/status", timeout_seconds=12.0)
            raw_status = str(data.get("status") or data.get("easy_split_status") or "UNKNOWN").upper()
            enabled = raw_status == "ACTIVE"
            return {
                "enabled": enabled,
                "status": raw_status,
                "message": (
                    "Cashfree Easy Split is ACTIVE on this merchant account."
                    if enabled
                    else f"Cashfree Easy Split status is '{raw_status}'. Automated seller split payouts are disabled until activated on Cashfree."
                ),
            }
        except CashfreeAPIError as exc:
            return {
                "enabled": False,
                "status": "NOT_ENABLED" if exc.status_code in (400, 403, 404) else "UNAVAILABLE",
                "message": (
                    f"Easy Split is not enabled/activated on this Cashfree account ({exc}). "
                    "Standard single-merchant payment collection can still be used in Sandbox, without automated split settlement."
                ),
            }

    @staticmethod
    def create_order(
        *,
        order_id: str,
        order_amount: float,
        customer_id: str,
        customer_name: str,
        customer_email: str,
        customer_phone: str,
        return_url: str,
        notify_url: Optional[str] = None,
        order_note: Optional[str] = None,
        order_splits: Optional[List[Dict[str, Any]]] = None,
        order_tags: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "order_id": order_id,
            "order_amount": round(float(order_amount), 2),
            "order_currency": "INR",
            "customer_details": {
                "customer_id": customer_id,
                "customer_name": customer_name[:100],
                "customer_email": customer_email,
                "customer_phone": customer_phone,
            },
            "order_meta": {
                "return_url": return_url,
            },
        }
        if notify_url and notify_url.startswith("https://"):
            # Cashfree production/sandbox notify_url requires public HTTPS
            payload["order_meta"]["notify_url"] = notify_url
        if order_note:
            payload["order_note"] = order_note[:250]
        if order_splits:
            payload["order_splits"] = order_splits
        if order_tags:
            payload["order_tags"] = {str(k): str(v)[:250] for k, v in order_tags.items()}

        logger.info("Creating Cashfree order order_id=%s amount=INR %.2f splits=%s", order_id, order_amount, bool(order_splits))
        _, data = _request_cashfree("POST", "/orders", json_body=payload)
        return data

    @staticmethod
    def fetch_order(order_id: str) -> Dict[str, Any]:
        _, data = _request_cashfree("GET", f"/orders/{order_id}")
        return data

    @staticmethod
    def fetch_order_payments(order_id: str) -> List[Dict[str, Any]]:
        _, data = _request_cashfree("GET", f"/orders/{order_id}/payments")
        if "items" in data and isinstance(data["items"], list):
            return data["items"]
        if isinstance(data, list):
            return data
        return []

    @staticmethod
    def create_refund(order_id: str, refund_id: str, refund_amount: float, refund_note: str) -> Dict[str, Any]:
        payload = {
            "refund_id": refund_id,
            "refund_amount": round(float(refund_amount), 2),
            "refund_note": refund_note[:200],
        }
        logger.info("Initiating Cashfree refund order_id=%s refund_id=%s amount=INR %.2f", order_id, refund_id, refund_amount)
        _, data = _request_cashfree("POST", f"/orders/{order_id}/refunds", json_body=payload)
        return data

    @staticmethod
    def create_vendor(vendor_payload: Dict[str, Any]) -> Dict[str, Any]:
        logger.info("Creating Cashfree Easy Split vendor vendor_id=%s", vendor_payload.get("vendor_id"))
        _, data = _request_cashfree("POST", "/easy-split/vendors", json_body=vendor_payload)
        return data

    @staticmethod
    def fetch_vendor(vendor_id: str) -> Dict[str, Any]:
        _, data = _request_cashfree("GET", f"/easy-split/vendors/{vendor_id}")
        return data

    @staticmethod
    def fetch_order_splits(order_id: str) -> Dict[str, Any]:
        _, data = _request_cashfree("GET", f"/easy-split/orders/{order_id}/splits")
        return data
