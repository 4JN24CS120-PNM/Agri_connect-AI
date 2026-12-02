import asyncio
import json
import os
import time
from datetime import datetime, timezone
from typing import Any, AsyncGenerator, Dict, List, Optional, Tuple

import httpx
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.models import (
    AIChatMessage,
    AIChatSession,
    AIUsageRecord,
    Bid,
    CropListing,
    EquipmentProduct,
    MarketPrice,
    RewardsLedger,
    StorageBooking,
    StorageFacility,
    Transaction,
    TransportOffer,
    TransportRequest,
    User,
)

UNAVAILABLE_MSG = (
    "Local AI service is unavailable. Please start Ollama and ensure the selected model is installed."
)

LANGUAGE_MAP = {
    "en": "English",
    "hi": "Hindi (हिन्दी)",
    "kn": "Kannada (ಕನ್ನಡ)",
    "ta": "Tamil (தமிழ்)",
    "te": "Telugu (తెలుగు)",
    "ml": "Malayalam (മലയാളം)",
    "mr": "Marathi (मराठी)",
    "gu": "Gujarati (ગુજરાતી)",
    "bn": "Bengali (বাংলা)",
    "pa": "Punjabi (ਪੰਜਾਬੀ)",
    "or": "Odia (ଓଡ଼ିଆ)",
    "as": "Assamese (অসমীয়া)",
    "ur": "Urdu (اردو)",
}


class OllamaServiceError(Exception):
    """Structured error from local Ollama integration."""

    def __init__(self, message: str, error_type: str = "ollama_offline", retryable: bool = True):
        super().__init__(message)
        self.message = message
        self.error_type = error_type
        self.retryable = retryable


def get_ollama_base_url() -> str:
    return (
        os.getenv("OLLAMA_BASE_URL")
        or getattr(settings, "OLLAMA_BASE_URL", "http://localhost:11434")
        or "http://localhost:11434"
    ).strip().rstrip("/")


def get_ollama_model() -> str:
    return (
        os.getenv("OLLAMA_MODEL")
        or getattr(settings, "OLLAMA_MODEL", "qwen2.5:3b")
        or "qwen2.5:3b"
    ).strip()


def get_ollama_timeout() -> float:
    try:
        return float(
            os.getenv("OLLAMA_TIMEOUT_SECONDS")
            or getattr(settings, "OLLAMA_TIMEOUT_SECONDS", 60)
            or 60
        )
    except ValueError:
        return 60.0


def _model_matches(installed_name: str, target_model: str) -> bool:
    inst = (installed_name or "").strip().lower()
    tgt = (target_model or "").strip().lower()
    if not inst or not tgt:
        return False
    if inst == tgt:
        return True
    if ":" not in tgt and inst == f"{tgt}:latest":
        return True
    if tgt.endswith(":latest") and inst == tgt:
        return True
    return inst.split(":")[0] == tgt.split(":")[0] and ":" not in tgt


async def check_ollama_health() -> Dict[str, Any]:
    """Check local Ollama HTTP connectivity and verify whether the configured model is pulled."""
    base_url = get_ollama_base_url()
    model = get_ollama_model()
    try:
        async with httpx.AsyncClient(timeout=4.0) as client:
            resp = await client.get(f"{base_url}/api/tags")
            if resp.status_code != 200:
                return {
                    "status": "ollama_offline",
                    "healthy": False,
                    "provider": "ollama",
                    "base_url": base_url,
                    "model": model,
                    "model_installed": False,
                    "installed_models": [],
                    "message": UNAVAILABLE_MSG,
                }
            data = resp.json()
            models_raw = data.get("models") or []
            installed = [str(m.get("name", "")) for m in models_raw if m.get("name")]
            has_model = any(_model_matches(m, model) for m in installed)
            if has_model:
                return {
                    "status": "connected",
                    "healthy": True,
                    "provider": "ollama",
                    "base_url": base_url,
                    "model": model,
                    "model_installed": True,
                    "installed_models": installed,
                    "message": f"Connected to local Ollama ({model}).",
                }
            return {
                "status": "model_unavailable",
                "healthy": False,
                "provider": "ollama",
                "base_url": base_url,
                "model": model,
                "model_installed": False,
                "installed_models": installed,
                "message": UNAVAILABLE_MSG,
            }
    except (httpx.ConnectError, httpx.ConnectTimeout, httpx.TimeoutException, OSError):
        return {
            "status": "ollama_offline",
            "healthy": False,
            "provider": "ollama",
            "base_url": base_url,
            "model": model,
            "model_installed": False,
            "installed_models": [],
            "message": UNAVAILABLE_MSG,
        }


async def list_ollama_models() -> Dict[str, Any]:
    health = await check_ollama_health()
    return {
        "provider": "ollama",
        "base_url": health["base_url"],
        "configured_model": health["model"],
        "status": health["status"],
        "model_installed": health["model_installed"],
        "models": health["installed_models"],
        "message": health["message"],
    }


def _record_usage(
    db: Session,
    user: Optional[User],
    session_id: Optional[int],
    endpoint: str,
    model_name: str,
    prompt_tokens: int = 0,
    output_tokens: int = 0,
    total_tokens: int = 0,
    latency_ms: int = 0,
    status: str = "SUCCESS",
    error_code: Optional[str] = None,
) -> None:
    try:
        db.add(
            AIUsageRecord(
                user_id=user.id if user else None,
                session_id=session_id,
                endpoint=endpoint,
                provider="ollama",
                model_name=model_name,
                prompt_tokens=prompt_tokens,
                output_tokens=output_tokens,
                total_tokens=total_tokens,
                latency_ms=latency_ms,
                status=status,
                error_code=error_code,
            )
        )
        db.commit()
    except Exception:
        db.rollback()


# ---------------------------------------------------------------------------
# Authenticated, Injection-Safe Context & Backend Tools
# ---------------------------------------------------------------------------
def build_authorized_user_snapshot(db: Session, user: Optional[User]) -> Dict[str, Any]:
    """Build strictly scoped, non-sensitive summary for the signed-in user."""
    if not user:
        return {
            "authenticated": False,
            "role": "GUEST",
            "note": "Unauthenticated visitor browsing public marketplace overview. Private listings/bids/orders are unavailable until login.",
        }

    snapshot: Dict[str, Any] = {
        "authenticated": True,
        "user_id": user.id,
        "name": user.name,
        "role": user.role,
        "location": user.location,
        "preferred_language": user.preferred_language,
        "is_verified": bool(user.is_verified),
    }

    if user.role == "FARMER":
        if user.farmer_profile:
            fp = user.farmer_profile
            snapshot["farmer_profile"] = {
                "farm_name": fp.farm_name,
                "village": fp.village,
                "district": fp.district,
                "state": fp.state,
                "farm_size": f"{fp.farm_size_acres} {fp.land_unit or 'acres'}",
                "primary_crops": fp.primary_crops,
                "irrigation_type": fp.irrigation_type,
                "farming_method": fp.farming_method,
            }
        listings = db.query(CropListing).filter(CropListing.farmer_id == user.id).order_by(desc(CropListing.created_at)).limit(8).all()
        snapshot["my_listings_summary"] = [
            {
                "listing_id": l.id,
                "crop_name": l.crop_name,
                "quantity": l.quantity,
                "remaining_quantity": l.remaining_quantity if l.remaining_quantity is not None else l.quantity,
                "unit": l.unit,
                "minimum_price": l.minimum_price,
                "expected_price": l.expected_price,
                "status": l.status,
                "bids_count": len(l.bids),
            }
            for l in listings
        ]
    elif user.role == "BUYER":
        if user.buyer_profile:
            bp = user.buyer_profile
            snapshot["buyer_profile"] = {
                "business_name": bp.business_name,
                "business_type": bp.business_type,
                "verification_status": bp.verification_status,
                "preferred_crops": bp.preferred_crops,
                "delivery_locations": bp.delivery_locations,
            }
    elif user.role == "TRANSPORT" and user.transport_profile:
        tp = user.transport_profile
        snapshot["transport_profile"] = {
            "company_name": tp.company_name,
            "vehicle_type": tp.vehicle_type,
            "service_areas": tp.service_areas,
            "verification_status": tp.verification_status,
        }
    elif user.role == "STORAGE" and user.storage_profile:
        sp = user.storage_profile
        snapshot["storage_profile"] = {
            "facility_name": sp.facility_name,
            "warehouse_type": sp.warehouse_type,
            "available_capacity_tonnes": sp.available_capacity_tonnes,
            "verification_status": sp.verification_status,
        }
    elif user.role == "EQUIPMENT_OWNER":
        eop = user.equipment_owner_profile
        if eop:
            snapshot["equipment_owner_profile"] = {
                "business_name": eop.business_name,
                "owner_type": eop.owner_type,
                "service_areas": eop.service_areas,
                "verification_status": eop.verification_status,
            }
        owned = db.query(EquipmentProduct).filter(EquipmentProduct.owner_id == user.id).limit(8).all()
        snapshot["my_equipment_summary"] = [
            {
                "id": e.id,
                "name": e.name,
                "listing_mode": e.listing_mode,
                "daily_rate": e.daily_rate,
                "selling_price": e.selling_price,
                "availability_status": e.availability_status,
            }
            for e in owned
        ]
    return snapshot


def _get_ollama_tools_schema() -> List[Dict[str, Any]]:
    """OpenAI-compatible JSON tool schema accepted by Ollama /api/chat."""
    def _fn(name: str, desc_str: str, props: Dict[str, Any], req: Optional[List[str]] = None) -> Dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": name,
                "description": desc_str,
                "parameters": {
                    "type": "object",
                    "properties": props,
                    "required": req or [],
                },
            },
        }

    return [
        _fn("get_my_profile", "Fetch the authenticated user's own AgriConnect profile and role summary.", {}),
        _fn(
            "get_crop_listings",
            "Search available crop listings on AgriConnect marketplace or view the signed-in farmer's own listings.",
            {
                "crop_name": {"type": "string", "description": "Filter by crop name such as Tomato or Onion"},
                "state": {"type": "string", "description": "Optional location/state filter"},
                "only_my_listings": {"type": "boolean", "description": "True to retrieve only listings owned by the signed-in farmer"},
                "status": {"type": "string", "description": "OPEN, PARTIALLY_SOLD, CLOSED, or ALL"},
                "limit": {"type": "integer", "description": "Maximum records up to 15"},
            },
        ),
        _fn(
            "get_farmer_highest_bids",
            "Inspect bids received across the signed-in farmer's crop listings, highlighting highest buyer offers and verification status.",
            {
                "listing_id": {"type": "integer", "description": "Optional specific listing ID"},
            },
        ),
        _fn(
            "get_bids_on_listing",
            "Get bids on a specific crop listing (farmers see bids on their own listings; buyers see their own bids).",
            {"listing_id": {"type": "integer", "description": "CropListing ID"}},
            ["listing_id"],
        ),
        _fn(
            "get_my_orders_and_transactions",
            "Fetch current orders, buyer confirmation status, payment status (DEMO sandbox), pickup schedule, and delivery status for the signed-in user.",
            {"limit": {"type": "integer", "description": "Maximum records up to 15"}},
        ),
        _fn(
            "get_market_prices",
            "Fetch verified real-time/online agricultural crop prices from configured public sources (AGMARKNET / OGD XML). Returns strictly verified online records with reporting dates, min/max/modal prices, and stale warnings (never demo data).",
            {
                "crop_name": {"type": "string", "description": "Crop or commodity name e.g. Tomato, Onion, Potato, Mango, Banana"},
                "state": {"type": "string"},
                "district": {"type": "string"},
                "market": {"type": "string"},
            },
        ),
        _fn(
            "search_live_crop_prices",
            "Fetch verified real-time/online crop market prices from AGMARKNET and Government Open Data sources with strict validation and reporting dates.",
            {
                "crop_name": {"type": "string", "description": "Crop name to look up online"},
                "state": {"type": "string"},
                "district": {"type": "string"},
                "market": {"type": "string"},
            },
            ["crop_name"],
        ),
        _fn(
            "search_transport_requests_and_offers",
            "View authorized transport requests and freight quotes.",
            {"only_mine": {"type": "boolean"}},
        ),
        _fn(
            "search_storage_facilities",
            "Search active cold storage warehouses and the user's storage bookings.",
            {
                "district": {"type": "string"},
                "facility_type": {"type": "string"},
            },
        ),
        _fn("get_farmer_rewards_and_equipment", "Get farmer reward points balance and available farming equipment items.", {}),
        _fn(
            "propose_accept_bid",
            "Stage a bid acceptance confirmation request (NEVER executes until explicit user confirmation).",
            {
                "bid_id": {"type": "integer"},
                "partial_quantity": {"type": "number"},
                "notes": {"type": "string"},
            },
            ["bid_id"],
        ),
        _fn(
            "propose_reject_bid",
            "Stage a bid rejection confirmation request.",
            {"bid_id": {"type": "integer"}, "reason": {"type": "string"}},
            ["bid_id"],
        ),
        _fn(
            "propose_confirm_order",
            "Stage a buyer order confirmation request.",
            {"transaction_id": {"type": "integer"}, "pickup_date": {"type": "string"}},
            ["transaction_id"],
        ),
    ]


def _execute_safe_tool(
    db: Session,
    user: Optional[User],
    tool_name: str,
    args: Dict[str, Any],
) -> Tuple[Dict[str, Any], Optional[Dict[str, Any]], List[str]]:
    """Execute strictly scoped ORM backend tools on behalf of the authenticated user."""
    args = args or {}
    sources: List[str] = []

    if tool_name == "get_my_profile":
        if not user:
            return {"error": "Sign in required to access personal profile details."}, None, sources
        return build_authorized_user_snapshot(db, user), None, ["AgriConnect User Profile DB"]

    if tool_name == "get_crop_listings":
        limit = min(max(int(args.get("limit") or 10), 1), 15)
        query = db.query(CropListing)
        status = str(args.get("status") or "OPEN").upper()
        if status == "OPEN":
            query = query.filter(CropListing.status.in_(["OPEN", "PARTIALLY_SOLD"]))
        elif status != "ALL":
            query = query.filter(CropListing.status == status)
        if args.get("only_my_listings"):
            if not user:
                return {"error": "Sign in required to view your own listings."}, None, sources
            query = query.filter(CropListing.farmer_id == user.id)
        if args.get("crop_name"):
            query = query.filter(CropListing.crop_name.ilike(f"%{args['crop_name']}%"))
        if args.get("state"):
            query = query.filter(CropListing.location.ilike(f"%{args['state']}%"))
        rows = query.order_by(desc(CropListing.created_at)).limit(limit).all()
        items = []
        for l in rows:
            active_bids = [b for b in l.bids if b.status == "ACTIVE"]
            highest = max((b.bid_amount for b in active_bids), default=None)
            items.append(
                {
                    "id": l.id,
                    "crop_name": l.crop_name,
                    "quality": l.quality,
                    "quantity": l.quantity,
                    "remaining_quantity": l.remaining_quantity if l.remaining_quantity is not None else l.quantity,
                    "allow_partial_sales": bool(l.allow_partial_sales),
                    "unit": l.unit,
                    "expected_price": l.expected_price,
                    "minimum_price": l.minimum_price,
                    "highest_active_bid": highest,
                    "active_bids_count": len(active_bids),
                    "location": l.location,
                    "status": l.status,
                }
            )
        sources.append(f"AgriConnect CropListings ({len(items)} records)")
        return {"listings": items}, None, sources

    if tool_name == "get_farmer_highest_bids":
        if not user:
            return {"error": "Sign in required to view bids on your listings."}, None, sources
        if user.role != "FARMER" and user.role != "ADMIN":
            return {"error": "Only farmers can query received bids across their listings."}, None, sources
        l_query = db.query(CropListing)
        if user.role == "FARMER":
            l_query = l_query.filter(CropListing.farmer_id == user.id)
        if args.get("listing_id"):
            l_query = l_query.filter(CropListing.id == int(args["listing_id"]))
        listings = l_query.all()
        if not listings:
            return {"bids": [], "note": "No matching farmer crop listings found."}, None, sources
        l_ids = [l.id for l in listings]
        bids = (
            db.query(Bid)
            .filter(Bid.listing_id.in_(l_ids))
            .order_by(desc(Bid.bid_amount), desc(Bid.created_at))
            .limit(15)
            .all()
        )
        out = []
        for b in bids:
            bp = b.buyer.buyer_profile if b.buyer else None
            out.append(
                {
                    "bid_id": b.id,
                    "listing_id": b.listing_id,
                    "crop_name": b.listing.crop_name if b.listing else "Crop",
                    "buyer_name": b.buyer.name if b.buyer else "Buyer",
                    "buyer_business": bp.business_name if bp else (b.buyer.name if b.buyer else "Buyer"),
                    "buyer_verification": bp.verification_status if bp else "PENDING",
                    "bid_amount_per_unit": b.bid_amount,
                    "requested_quantity": b.requested_quantity,
                    "total_value": b.total_bid_amount,
                    "pickup_date": b.pickup_date,
                    "transport_arrangement": b.transport_arrangement,
                    "status": b.status,
                }
            )
        sources.append(f"AgriConnect Farmer Bids ({len(out)} records)")
        return {"bids": out}, None, sources

    if tool_name == "get_bids_on_listing":
        if not user:
            return {"error": "Sign in required to inspect detailed bids."}, None, sources
        listing_id = int(args.get("listing_id") or 0)
        listing = db.query(CropListing).filter(CropListing.id == listing_id).first()
        if not listing:
            return {"error": f"Listing #{listing_id} not found."}, None, sources
        if user.role == "FARMER" and listing.farmer_id != user.id:
            return {"error": "You may only inspect detailed bids on your own listings."}, None, sources
        q = db.query(Bid).filter(Bid.listing_id == listing_id).order_by(desc(Bid.bid_amount))
        if user.role == "BUYER":
            q = q.filter(Bid.buyer_id == user.id)
        bids = q.all()
        highest_val = max((b.bid_amount for b in bids if b.status == "ACTIVE"), default=None)
        data = [
            {
                "bid_id": b.id,
                "buyer_name": b.buyer.buyer_profile.business_name if (b.buyer and b.buyer.buyer_profile) else (b.buyer.name if b.buyer else "Buyer"),
                "bid_amount_per_unit": b.bid_amount,
                "requested_quantity": b.requested_quantity,
                "total_value": b.total_bid_amount,
                "status": b.status,
                "is_highest_active_bid": bool(b.status == "ACTIVE" and highest_val and b.bid_amount == highest_val),
            }
            for b in bids
        ]
        sources.append(f"AgriConnect Listing #{listing_id} Bids")
        return {"listing_id": listing_id, "crop_name": listing.crop_name, "bids": data}, None, sources

    if tool_name == "get_my_orders_and_transactions":
        if not user:
            return {"error": "Sign in required to check your order status."}, None, sources
        limit = min(max(int(args.get("limit") or 10), 1), 15)
        q = db.query(Transaction)
        if user.role == "FARMER":
            q = q.filter(Transaction.farmer_id == user.id)
        elif user.role == "BUYER":
            q = q.filter(Transaction.buyer_id == user.id)
        elif user.role != "ADMIN":
            return {"orders": [], "note": f"Role {user.role} has no crop orders."}, None, sources
        txs = q.order_by(desc(Transaction.created_at)).limit(limit).all()
        out = [
            {
                "transaction_id": t.id,
                "order_number": t.order_number or t.receipt_number,
                "crop_name": t.listing.crop_name if t.listing else "Crop",
                "quantity": t.quantity,
                "unit": t.unit or "quintal",
                "agreed_price": t.agreed_price,
                "total_amount": t.total_amount,
                "order_confirmation_status": t.order_confirmation_status,
                "payment_status": t.payment_status,
                "is_demo_payment": bool(t.is_demo_payment),
                "delivery_status": t.delivery_status,
                "transaction_status": t.transaction_status,
                "pickup_scheduled_at": t.pickup_scheduled_at,
            }
            for t in txs
        ]
        sources.append("AgriConnect Orders & Transactions DB")
        return {"orders": out}, None, sources

    if tool_name in ("get_market_prices", "search_live_crop_prices"):
        from app.services.ollama_market_tools import execute_live_market_tool

        payload, tool_sources = execute_live_market_tool(db, args)
        return payload, None, (tool_sources or ["AGMARKNET / OGD Online Sources"])

    if tool_name == "search_transport_requests_and_offers":
        if not user:
            return {"error": "Sign in required for transport requests."}, None, sources
        if user.role in ("FARMER", "BUYER"):
            reqs = db.query(TransportRequest).filter(TransportRequest.requester_id == user.id).order_by(desc(TransportRequest.created_at)).limit(8).all()
        elif user.role == "TRANSPORT":
            reqs = db.query(TransportRequest).filter(TransportRequest.status == "OPEN").order_by(desc(TransportRequest.created_at)).limit(8).all()
        else:
            reqs = db.query(TransportRequest).order_by(desc(TransportRequest.created_at)).limit(8).all()
        sources.append("AgriConnect Transport Marketplace")
        return {
            "requests": [
                {
                    "id": r.id,
                    "crop_name": r.crop_name,
                    "quantity": f"{r.quantity} {r.unit}",
                    "pickup": r.pickup_location,
                    "delivery": r.delivery_location,
                    "max_budget": r.max_budget,
                    "status": r.status,
                }
                for r in reqs
            ]
        }, None, sources

    if tool_name == "search_storage_facilities":
        q = db.query(StorageFacility).filter(StorageFacility.is_active == True)  # noqa: E712
        if args.get("district"):
            q = q.filter(StorageFacility.district.ilike(f"%{args['district']}%"))
        if args.get("facility_type"):
            q = q.filter(StorageFacility.facility_type.ilike(f"%{args['facility_type']}%"))
        facilities = q.limit(8).all()
        my_bookings = []
        if user:
            bs = db.query(StorageBooking).filter(StorageBooking.farmer_id == user.id).limit(5).all()
            my_bookings = [{"booking_id": b.id, "crop_name": b.crop_name, "status": b.status} for b in bs]
        sources.append("AgriConnect Storage Facilities DB")
        return {
            "facilities": [
                {
                    "id": f.id,
                    "name": f.name,
                    "type": f.facility_type,
                    "district": f.district,
                    "available_tonnes": f.available_capacity_tonnes,
                    "daily_rate_per_quintal": f.daily_rate_per_quintal,
                }
                for f in facilities
            ],
            "my_bookings": my_bookings,
        }, None, sources

    if tool_name == "get_farmer_rewards_and_equipment":
        equipment = db.query(EquipmentProduct).filter(EquipmentProduct.is_active == True).limit(8).all()  # noqa: E712
        pts = None
        if user and user.role == "FARMER":
            ledgers = db.query(RewardsLedger).filter(RewardsLedger.farmer_id == user.id).all()
            pts = {"available_points": sum(r.points for r in ledgers)}
        sources.append("AgriConnect Rewards & Equipment DB")
        return {
            "rewards": pts,
            "equipment": [
                {
                    "id": e.id,
                    "name": e.name,
                    "category": e.category,
                    "listing_mode": e.listing_mode or "SALE",
                    "price": e.price,
                    "daily_rate": e.daily_rate,
                    "selling_price": e.selling_price,
                    "location": e.location,
                }
                for e in equipment
            ],
        }, None, sources

    if tool_name == "propose_accept_bid":
        if not user or user.role != "FARMER":
            return {"error": "Only the farmer owning the listing can propose accepting a bid."}, None, sources
        bid = db.query(Bid).filter(Bid.id == int(args.get("bid_id") or 0)).first()
        if not bid or not bid.listing or bid.listing.farmer_id != user.id:
            return {"error": "Bid not found or unauthorized."}, None, sources
        qty = float(args.get("partial_quantity") or bid.requested_quantity)
        pending = {
            "tool_name": "accept_bid",
            "arguments": {"bid_id": bid.id, "partial_quantity": qty, "notes": args.get("notes") or "Accepted via Ollama AI Assistant"},
            "requires_confirmation": True,
            "executed": False,
            "confirmation_prompt": f"Confirm accepting Bid #{bid.id} for {qty} {bid.listing.unit} of {bid.listing.crop_name} at ₹{bid.bid_amount}/unit?",
        }
        return {"status": "AWAITING_USER_CONFIRMATION", "proposal": pending}, pending, sources

    if tool_name == "propose_reject_bid":
        if not user or user.role != "FARMER":
            return {"error": "Only the listing owner can reject a bid."}, None, sources
        bid = db.query(Bid).filter(Bid.id == int(args.get("bid_id") or 0)).first()
        if not bid or not bid.listing or bid.listing.farmer_id != user.id:
            return {"error": "Bid not found or unauthorized."}, None, sources
        pending = {
            "tool_name": "reject_bid",
            "arguments": {"bid_id": bid.id, "reason": args.get("reason") or "Farmer declined bid"},
            "requires_confirmation": True,
            "executed": False,
            "confirmation_prompt": f"Confirm rejecting Bid #{bid.id} (₹{bid.bid_amount}/unit)?",
        }
        return {"status": "AWAITING_USER_CONFIRMATION", "proposal": pending}, pending, sources

    if tool_name == "propose_confirm_order":
        if not user or user.role != "BUYER":
            return {"error": "Only the assigned buyer can confirm an order."}, None, sources
        tx = db.query(Transaction).filter(Transaction.id == int(args.get("transaction_id") or 0), Transaction.buyer_id == user.id).first()
        if not tx:
            return {"error": "Order not found for your buyer account."}, None, sources
        pending = {
            "tool_name": "confirm_order",
            "arguments": {"transaction_id": tx.id, "pickup_date": args.get("pickup_date") or tx.pickup_scheduled_at},
            "requires_confirmation": True,
            "executed": False,
            "confirmation_prompt": f"Confirm Order {tx.order_number or tx.receipt_number} for ₹{tx.total_amount:,}?",
        }
        return {"status": "AWAITING_USER_CONFIRMATION", "proposal": pending}, pending, sources

    return {"error": f"Unknown tool: {tool_name}"}, None, sources


def execute_confirmed_action(db: Session, user: User, tool_call_data: Dict[str, Any]) -> Dict[str, Any]:
    if not user:
        raise OllamaServiceError("Authentication required to confirm action.", error_type="unauthorized", retryable=False)

    tool_name = (tool_call_data or {}).get("tool_name")
    args = (tool_call_data or {}).get("arguments") or {}

    if tool_name == "accept_bid":
        from app.services.bidding_service import BiddingService

        tx = BiddingService.accept_bid(
            db=db,
            farmer=user,
            bid_id=int(args["bid_id"]),
            notes=args.get("notes") or "Accepted via AgriConnect Local AI",
            partial_quantity=args.get("partial_quantity"),
        )
        return {
            "tool_name": tool_name,
            "executed": True,
            "result_summary": f"Bid #{args['bid_id']} accepted. Order {tx.order_number or tx.receipt_number} created.",
            "order_id": tx.id,
        }

    if tool_name == "reject_bid":
        from app.services.bidding_service import BiddingService

        bid = BiddingService.reject_bid(
            db=db,
            farmer=user,
            bid_id=int(args["bid_id"]),
            reason=args.get("reason") or "Declined by farmer",
        )
        return {"tool_name": tool_name, "executed": True, "result_summary": f"Bid #{bid.id} has been rejected."}

    if tool_name == "confirm_order":
        from app.services.order_service import OrderLifecycleService

        tx = OrderLifecycleService.confirm_order_by_buyer(
            db=db,
            transaction_id=int(args["transaction_id"]),
            buyer_id=user.id,
            pickup_date=args.get("pickup_date"),
        )
        return {"tool_name": tool_name, "executed": True, "result_summary": f"Order {tx.order_number or tx.receipt_number} confirmed."}

    raise OllamaServiceError(f"Unsupported confirmed tool: {tool_name}", error_type="validation", retryable=False)


def _detect_chat_intent(query: str) -> str:
    q = (query or "").lower()
    profile_phrases = [
        "create profile", "create my profile", "update profile", "update my profile",
        "edit profile", "edit my profile", "voice profile", "profile builder",
        "ಪ್ರೊಫೈಲ್", "प्रोफ़ाइल", "प्रोफाइल",
    ]
    if any(p in q for p in profile_phrases) or ("profile" in q and any(w in q for w in ["voice", "create", "update", "edit", "build", "setup"])):
        return "PROFILE_BUILDER"
    return "GENERAL"


def _build_system_instruction(user: Optional[User], language: str, snapshot: Dict[str, Any]) -> str:
    lang_label = LANGUAGE_MAP.get(language, "English")
    return f"""You are AgriConnect AI, the local intelligent agricultural assistant running on Ollama inside the AgriConnect Farmer-to-Market Direct Trading and Bidding Platform.

YOUR RESPONSIBILITIES:
1. Farmer Assistance: profile creation, adding and managing crop listings, quantities and pricing (expected vs minimum floor price), viewing buyer bids, accepting/rejecting bids cleanly, confirming orders, and farm-to-market transport & cold storage guidance.
2. Buyer Assistance: buyer verification & profile setup, searching available crop listings, competitive bidding, comparing offers, confirming purchases, tracking orders, and delivery/payment workflow guidance.
3. General Agriculture & Platform Help: crop cultivation guidance, harvest preparation, seasonal crop advice, storage preservation, basic market insights, and platform navigation.

STRICT ACCURACY & SECURITY RULES:
- Respond in {lang_label} (language code: {language}), or match the language written by the user cleanly.
- NEVER invent, guess, or fabricate live market prices, bids, payments, listings, or order statuses. Use `search_live_crop_prices` / `get_market_prices` (and `get_crop_listings`, `get_farmer_highest_bids`, `get_my_orders_and_transactions`, etc.) to inspect verified online/database records first. When explaining market prices, state the market, reporting date, source, min/max/modal prices (or explicitly note missing fields and stale-data warnings), and NEVER treat your generated text as a verified market record.
- Respect user boundaries: never bypass authentication, never claim to execute SQL, and never accept/reject/confirm transactions silently without explicit confirmation (`propose_*` tools only).
- Tag sandbox wallet payments clearly as DEMO.

AUTHENTICATED USER CONTEXT:
{json.dumps(snapshot, ensure_ascii=False)}"""


def _prepare_history_messages(db: Session, session_id: Optional[int], limit: int = 14) -> List[Dict[str, str]]:
    if not session_id:
        return []
    prior = (
        db.query(AIChatMessage)
        .filter(AIChatMessage.session_id == session_id, AIChatMessage.status == "COMPLETED")
        .order_by(AIChatMessage.created_at.desc(), AIChatMessage.id.desc())
        .limit(limit)
        .all()
    )
    prior.reverse()
    msgs: List[Dict[str, str]] = []
    for m in prior:
        role = "user" if m.sender == "user" else "assistant"
        if m.message:
            msgs.append({"role": role, "content": m.message})
    return msgs


def _classify_ollama_http_error(exc_or_status: Any, body_text: str = "") -> OllamaServiceError:
    if isinstance(exc_or_status, OllamaServiceError):
        return exc_or_status
    if isinstance(exc_or_status, (httpx.ConnectError, httpx.ConnectTimeout, OSError)):
        return OllamaServiceError(UNAVAILABLE_MSG, error_type="ollama_offline", retryable=True)
    if isinstance(exc_or_status, (httpx.ReadTimeout, httpx.TimeoutException, asyncio.TimeoutError)):
        return OllamaServiceError(
            "Local Ollama request timed out while waiting for the model. Please retry.",
            error_type="timeout",
            retryable=True,
        )
    lower = (body_text or str(exc_or_status)).lower()
    if "not found" in lower or "pull" in lower or exc_or_status == 404:
        return OllamaServiceError(UNAVAILABLE_MSG, error_type="model_unavailable", retryable=True)
    return OllamaServiceError(UNAVAILABLE_MSG, error_type="ollama_error", retryable=True)


# ---------------------------------------------------------------------------
# Synchronous Structured JSON Helper (Optional Voice Profile Extraction)
# ---------------------------------------------------------------------------
def ollama_generate_json(prompt: str, system_instruction: str) -> Optional[Dict[str, Any]]:
    """Best-effort local structured JSON extraction via Ollama when running; returns None if offline."""
    base_url = get_ollama_base_url()
    model = get_ollama_model()
    try:
        with httpx.Client(timeout=8.0) as client:
            resp = client.post(
                f"{base_url}/api/chat",
                json={
                    "model": model,
                    "format": "json",
                    "stream": False,
                    "messages": [
                        {"role": "system", "content": system_instruction},
                        {"role": "user", "content": prompt},
                    ],
                },
            )
            if resp.status_code != 200:
                return None
            content = (resp.json().get("message") or {}).get("content") or "{}"
            return json.loads(content)
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Streaming & Non-Streaming Ollama Chat Engine
# ---------------------------------------------------------------------------
async def stream_ollama_chat(
    db: Session,
    user: Optional[User],
    query: str,
    session_id: Optional[int] = None,
    language: str = "en",
    persist_user_message: bool = True,
) -> AsyncGenerator[Dict[str, Any], None]:
    """Stream real responses from local Ollama `/api/chat` with tool calling and multi-turn history."""
    base_url = get_ollama_base_url()
    model_name = get_ollama_model()
    timeout_s = get_ollama_timeout()

    active_session_id = session_id
    if user:
        session = None
        if active_session_id:
            session = db.query(AIChatSession).filter(AIChatSession.id == active_session_id, AIChatSession.user_id == user.id).first()
        if not session:
            title_snippet = (query or "AgriConnect Inquiry").strip()[:60]
            session = AIChatSession(
                user_id=user.id,
                title=title_snippet or "AgriConnect Inquiry",
                role_context=user.role,
                language=language,
                model_name=model_name,
            )
            db.add(session)
            db.commit()
            db.refresh(session)
        active_session_id = session.id

        if persist_user_message and query.strip():
            db.add(
                AIChatMessage(
                    session_id=active_session_id,
                    sender="user",
                    message=query,
                    language=language,
                    provider="user",
                    status="COMPLETED",
                )
            )
            db.commit()

    yield {
        "type": "session",
        "session_id": active_session_id or 0,
        "model_name": model_name,
        "provider": "ollama",
    }

    started = time.monotonic()
    accumulated_text = ""

    try:
        snapshot = build_authorized_user_snapshot(db, user)
        system_prompt = _build_system_instruction(user, language, snapshot)
        history_msgs = _prepare_history_messages(db, active_session_id, limit=14)
        messages: List[Dict[str, Any]] = [{"role": "system", "content": system_prompt}, *history_msgs]
        if not history_msgs or history_msgs[-1]["role"] != "user":
            messages.append({"role": "user", "content": query})

        tools = _get_ollama_tools_schema()
        all_sources: List[str] = []
        tool_actions: List[Dict[str, Any]] = []
        pending_confirmation: Optional[Dict[str, Any]] = None
        prompt_tokens = 0
        output_tokens = 0
        use_tools = True

        async with httpx.AsyncClient(timeout=timeout_s) as client:
            for _hop in range(4):
                payload: Dict[str, Any] = {
                    "model": model_name,
                    "messages": messages,
                    "stream": True,
                }
                if use_tools and tools:
                    payload["tools"] = tools

                hop_tool_calls: List[Dict[str, Any]] = []
                hop_text = ""

                async with client.stream("POST", f"{base_url}/api/chat", json=payload) as resp:
                    if resp.status_code != 200:
                        err_body = (await resp.aread()).decode("utf-8", errors="ignore")
                        if use_tools and "tool" in err_body.lower() and resp.status_code == 400:
                            # Model variant doesn't support tools; retry once cleanly without tools
                            use_tools = False
                            continue
                        raise _classify_ollama_http_error(resp.status_code, err_body)

                    async for line in resp.aiter_lines():
                        if not line or not line.strip():
                            continue
                        try:
                            chunk = json.loads(line)
                        except json.JSONDecodeError:
                            continue

                        if chunk.get("error"):
                            raise _classify_ollama_http_error(400, str(chunk["error"]))

                        msg_obj = chunk.get("message") or {}
                        if msg_obj.get("tool_calls"):
                            hop_tool_calls.extend(msg_obj["tool_calls"])
                        delta_txt = msg_obj.get("content") or ""
                        if delta_txt:
                            hop_text += delta_txt
                            accumulated_text += delta_txt
                            yield {"type": "delta", "text": delta_txt}

                        if chunk.get("done"):
                            prompt_tokens += int(chunk.get("prompt_eval_count") or 0)
                            output_tokens += int(chunk.get("eval_count") or 0)

                if not hop_tool_calls:
                    break

                # Record assistant tool call turn and execute secure backend ORM tools
                messages.append({"role": "assistant", "content": hop_text, "tool_calls": hop_tool_calls})
                for tc in hop_tool_calls:
                    fn = tc.get("function") or {}
                    t_name = fn.get("name", "")
                    raw_args = fn.get("arguments") or {}
                    if isinstance(raw_args, str):
                        try:
                            raw_args = json.loads(raw_args)
                        except Exception:
                            raw_args = {}
                    yield {"type": "tool_call", "tool_name": t_name, "status": "running"}
                    result_payload, pending, srcs = _execute_safe_tool(db, user, t_name, raw_args)
                    all_sources.extend(srcs)
                    tool_actions.append({"tool_name": t_name, "arguments": raw_args, "sources": srcs})
                    if pending:
                        pending_confirmation = pending
                        yield {"type": "pending_confirmation", "action": pending}
                    messages.append(
                        {
                            "role": "tool",
                            "content": json.dumps(result_payload, ensure_ascii=False),
                        }
                    )

        total_tokens = prompt_tokens + output_tokens
        dedup_sources = list(dict.fromkeys(all_sources)) or [f"Ollama Local AI ({model_name})"]
        msg_id = None
        if active_session_id:
            ai_msg = AIChatMessage(
                session_id=active_session_id,
                sender="assistant",
                message=accumulated_text.strip() or "(No text generated)",
                language=language,
                is_demo_fallback=False,
                model_name=model_name,
                provider="ollama",
                status="COMPLETED",
                tool_calls_json=json.dumps(tool_actions) if tool_actions else None,
                prompt_tokens=prompt_tokens,
                output_tokens=output_tokens,
                total_tokens=total_tokens,
                sources_json=json.dumps(dedup_sources),
            )
            db.add(ai_msg)
            sess = db.query(AIChatSession).filter(AIChatSession.id == active_session_id).first()
            if sess:
                sess.updated_at = datetime.now(timezone.utc)
                sess.model_name = model_name
            db.commit()
            db.refresh(ai_msg)
            msg_id = ai_msg.id

        _record_usage(
            db=db,
            user=user,
            session_id=active_session_id,
            endpoint="/api/ai/chat/stream",
            model_name=model_name,
            prompt_tokens=prompt_tokens,
            output_tokens=output_tokens,
            total_tokens=total_tokens,
            latency_ms=int((time.monotonic() - started) * 1000),
            status="SUCCESS",
        )

        yield {
            "type": "done",
            "session_id": active_session_id or 0,
            "message_id": msg_id,
            "is_demo_fallback": False,
            "provider": "ollama",
            "model_name": model_name,
            "sources": dedup_sources,
            "pending_confirmation": pending_confirmation,
            "tool_actions": tool_actions,
            "usage": {
                "prompt_tokens": prompt_tokens,
                "output_tokens": output_tokens,
                "total_tokens": total_tokens,
            },
        }

    except asyncio.CancelledError:
        if active_session_id:
            db.add(
                AIChatMessage(
                    session_id=active_session_id,
                    sender="assistant",
                    message=(accumulated_text + "\n[Generation stopped by user]").strip(),
                    language=language,
                    is_demo_fallback=False,
                    model_name=model_name,
                    provider="ollama",
                    status="STOPPED",
                )
            )
            db.commit()
        raise
    except Exception as exc:
        err = _classify_ollama_http_error(exc)
        if active_session_id:
            db.add(
                AIChatMessage(
                    session_id=active_session_id,
                    sender="assistant",
                    message=err.message,
                    language=language,
                    is_demo_fallback=False,
                    model_name=model_name,
                    provider="ollama",
                    status="ERROR",
                    error_message=err.error_type,
                )
            )
            db.commit()
        _record_usage(
            db=db,
            user=user,
            session_id=active_session_id,
            endpoint="/api/ai/chat/stream",
            model_name=model_name,
            latency_ms=int((time.monotonic() - started) * 1000),
            status="ERROR",
            error_code=err.error_type,
        )
        yield {
            "type": "error",
            "error_type": err.error_type,
            "message": err.message,
            "retryable": err.retryable,
            "session_id": active_session_id or 0,
        }


async def run_ollama_chat(
    db: Session,
    user: Optional[User],
    query: str,
    session_id: Optional[int] = None,
    language: str = "en",
    confirm_action: bool = False,
    confirmed_tool_call: Optional[Dict[str, Any]] = None,
    persist_user_message: bool = True,
) -> Dict[str, Any]:
    """Non-streaming local Ollama chat returning complete structured AIChatResponse."""
    model_name = get_ollama_model()

    if confirm_action and confirmed_tool_call:
        if not user:
            raise OllamaServiceError("Authentication required to confirm action.", error_type="unauthorized", retryable=False)
        res = execute_confirmed_action(db, user, confirmed_tool_call)
        msg_text = res["result_summary"]
        if session_id:
            sess = db.query(AIChatSession).filter(AIChatSession.id == session_id, AIChatSession.user_id == user.id).first()
        else:
            sess = AIChatSession(user_id=user.id, title=msg_text[:60], role_context=user.role, language=language, model_name=model_name)
            db.add(sess)
            db.commit()
            db.refresh(sess)
        ai_msg = AIChatMessage(
            session_id=sess.id,
            sender="assistant",
            message=msg_text,
            language=language,
            is_demo_fallback=False,
            model_name=model_name,
            provider="agriconnect",
            status="COMPLETED",
            tool_calls_json=json.dumps([res]),
            sources_json=json.dumps(["AgriConnect Verified Action Execution"]),
        )
        db.add(ai_msg)
        db.commit()
        db.refresh(ai_msg)
        return {
            "session_id": sess.id,
            "message_id": ai_msg.id,
            "reply": msg_text,
            "language": language,
            "is_demo_fallback": False,
            "provider": "ollama",
            "model_name": model_name,
            "audio_base64": None,
            "sources": ["AgriConnect Verified Action Execution"],
            "intent": _detect_chat_intent(query),
            "status": "COMPLETED",
            "error_message": None,
            "pending_confirmation": None,
            "tool_actions": [res],
            "usage": None,
            "created_at": ai_msg.created_at,
        }

    text_chunks: List[str] = []
    done_meta: Dict[str, Any] = {}
    err_meta: Optional[Dict[str, Any]] = None
    pending_confirmation = None
    tool_actions: List[Dict[str, Any]] = []

    async for event in stream_ollama_chat(
        db=db,
        user=user,
        query=query,
        session_id=session_id,
        language=language,
        persist_user_message=persist_user_message,
    ):
        etype = event.get("type")
        if etype == "delta":
            text_chunks.append(event["text"])
        elif etype == "pending_confirmation":
            pending_confirmation = event["action"]
        elif etype == "done":
            done_meta = event
            if event.get("tool_actions"):
                tool_actions = event["tool_actions"]
        elif etype == "error":
            err_meta = event

    if err_meta:
        return {
            "session_id": err_meta.get("session_id") or 0,
            "message_id": None,
            "reply": err_meta["message"],
            "language": language,
            "is_demo_fallback": False,
            "provider": "ollama",
            "model_name": model_name,
            "audio_base64": None,
            "sources": [],
            "intent": _detect_chat_intent(query),
            "status": "ERROR",
            "error_message": err_meta.get("error_type") or "ollama_offline",
            "pending_confirmation": None,
            "tool_actions": [],
            "usage": None,
            "created_at": datetime.now(timezone.utc),
        }

    return {
        "session_id": done_meta.get("session_id") or 0,
        "message_id": done_meta.get("message_id"),
        "reply": "".join(text_chunks).strip(),
        "language": language,
        "is_demo_fallback": False,
        "provider": "ollama",
        "model_name": done_meta.get("model_name", model_name),
        "audio_base64": None,
        "sources": done_meta.get("sources", []),
        "intent": _detect_chat_intent(query),
        "status": "COMPLETED",
        "error_message": None,
        "pending_confirmation": pending_confirmation,
        "tool_actions": tool_actions,
        "usage": done_meta.get("usage"),
        "created_at": datetime.now(timezone.utc),
    }
