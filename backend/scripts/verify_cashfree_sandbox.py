"""Live Cashfree Sandbox Verification Runner (uses REAL configured environment credentials ONLY).

Never fakes success responses: exits cleanly with instructions if credentials are missing.
"""

from __future__ import annotations

import os
import sys
import uuid

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.cashfree_service import CashfreeAPIError, CashfreeService, get_cashfree_runtime_config


def main() -> int:
    cfg = get_cashfree_runtime_config()
    print("=== Cashfree Environment Check ===")
    print("Configured:", cfg["configured"])
    print("Environment:", cfg["env"])
    print("API Version:", cfg["api_version"])
    print("Base URL:", cfg["base_url"])

    if not cfg["configured"]:
        print("\nBLOCKED: CASHFREE_APP_ID and CASHFREE_SECRET_KEY are not configured yet in backend/.env or environment.")
        print("Live Cashfree Sandbox calls cannot execute without valid credentials (mock responses disabled).")
        return 2

    print("\n=== Checking Easy Split Capability ===")
    es = CashfreeService.check_easy_split_status()
    print("Easy Split Result:", es)

    print("\n=== Testing Real Create Order + Fetch Order + Fetch Payments ===")
    test_oid = f"CF_SANDBOX_SMOKE_{uuid.uuid4().hex[:8].upper()}"
    try:
        order = CashfreeService.create_order(
            order_id=test_oid,
            order_amount=100.0,
            customer_id="SANDBOX_SMOKE_USER",
            customer_name="AgriConnect Sandbox Tester",
            customer_email="sandbox-tester@agriconnect.local",
            customer_phone="9876543210",
            return_url=f"{cfg['frontend_base_url']}/payments/cashfree-return?order_id={{order_id}}",
            order_note="AgriConnect Sandbox Verification Order",
        )
        print("Created Cashfree Order OK -> order_id:", order.get("order_id"), "| cf_order_id:", order.get("cf_order_id"), "| status:", order.get("order_status"), "| has_payment_session_id:", bool(order.get("payment_session_id")))
        fetched = CashfreeService.fetch_order(test_oid)
        print("Fetched Order Status:", fetched.get("order_status"))
        pmts = CashfreeService.fetch_order_payments(test_oid)
        print("Fetched Order Payments count:", len(pmts))
        return 0
    except CashfreeAPIError as exc:
        print("Cashfree API Error:", exc.status_code, exc)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
