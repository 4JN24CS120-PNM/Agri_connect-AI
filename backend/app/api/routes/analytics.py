from collections import defaultdict
from typing import Any, Dict, List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.permissions import require_role
from app.db.database import get_db
from app.models.models import (
    Bid,
    CropListing,
    DeliveryTracking,
    RewardsLedger,
    StorageBooking,
    StorageFacility,
    Transaction,
    TransportOffer,
    TransportRequest,
    User,
    WalletAccount,
)

router = APIRouter(prefix="/analytics", tags=["Role Analytics"])

require_strict_farmer = require_role(["FARMER"])
require_strict_buyer = require_role(["BUYER"])
require_strict_warehouse = require_role(["STORAGE"])
require_strict_transport = require_role(["TRANSPORT"])


def _is_paid_status(status_val: str) -> bool:
    return (status_val or "").strip().lower() in {"paid", "paid (demo)"}


@router.get("/farmer")
def get_farmer_analytics(
    current_user: User = Depends(require_strict_farmer),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Return strictly scoped analytics for the authenticated FARMER account."""
    listings = (
        db.query(CropListing)
        .filter(CropListing.farmer_id == current_user.id)
        .order_by(CropListing.created_at.desc())
        .all()
    )
    listing_ids = [l.id for l in listings]

    bids: List[Bid] = (
        db.query(Bid).filter(Bid.listing_id.in_(listing_ids)).all()
        if listing_ids
        else []
    )
    transactions = (
        db.query(Transaction)
        .filter(Transaction.farmer_id == current_user.id)
        .order_by(Transaction.created_at.desc())
        .all()
    )
    rewards = (
        db.query(RewardsLedger)
        .filter(RewardsLedger.farmer_id == current_user.id)
        .all()
    )
    storage_bookings = (
        db.query(StorageBooking)
        .filter(StorageBooking.farmer_id == current_user.id)
        .all()
    )
    transport_requests = (
        db.query(TransportRequest)
        .filter(TransportRequest.requester_id == current_user.id)
        .all()
    )

    bids_by_listing: Dict[int, List[Bid]] = defaultdict(list)
    for b in bids:
        bids_by_listing[b.listing_id].append(b)

    tx_by_listing: Dict[int, List[Transaction]] = defaultdict(list)
    for t in transactions:
        tx_by_listing[t.listing_id].append(t)

    open_listings = sum(1 for l in listings if l.status == "OPEN")
    partial_listings = sum(1 for l in listings if l.status == "PARTIALLY_SOLD")
    closed_listings = sum(1 for l in listings if l.status == "CLOSED")
    total_listed_qty = round(sum(float(l.quantity or 0) for l in listings), 2)
    remaining_qty = round(
        sum(float(l.remaining_quantity if l.remaining_quantity is not None else l.quantity or 0) for l in listings),
        2,
    )

    active_bids = sum(1 for b in bids if b.status == "ACTIVE")
    accepted_bids = sum(1 for b in bids if b.status == "ACCEPTED")
    rejected_bids = sum(1 for b in bids if b.status == "REJECTED")

    total_revenue = round(sum(float(t.total_amount or 0) for t in transactions if t.order_confirmation_status != "CANCELLED"), 2)
    paid_revenue = round(sum(float(t.total_amount or 0) for t in transactions if _is_paid_status(t.payment_status)), 2)
    pending_revenue = round(max(total_revenue - paid_revenue, 0.0), 2)
    total_qty_sold = round(sum(float(t.quantity or 0) for t in transactions if t.order_confirmation_status != "CANCELLED"), 2)

    points_earned = sum(int(r.points) for r in rewards if (r.points or 0) > 0)
    points_redeemed = sum(abs(int(r.points)) for r in rewards if (r.points or 0) < 0)

    crop_agg: Dict[str, Dict[str, Any]] = {}
    for l in listings:
        crop = l.crop_name
        entry = crop_agg.setdefault(
            crop,
            {
                "crop_name": crop,
                "listings_count": 0,
                "listed_quantity": 0.0,
                "sold_quantity": 0.0,
                "bids_count": 0,
                "highest_bid": 0.0,
                "avg_expected_price": 0.0,
                "_expected_sum": 0.0,
                "revenue": 0.0,
            },
        )
        entry["listings_count"] += 1
        entry["listed_quantity"] = round(entry["listed_quantity"] + float(l.quantity or 0), 2)
        entry["_expected_sum"] += float(l.expected_price or 0)

        l_bids = bids_by_listing.get(l.id, [])
        entry["bids_count"] += len(l_bids)
        if l_bids:
            max_b = max(float(b.bid_amount or 0) for b in l_bids)
            entry["highest_bid"] = max(entry["highest_bid"], max_b)

        for t in tx_by_listing.get(l.id, []):
            if t.order_confirmation_status != "CANCELLED":
                entry["sold_quantity"] = round(entry["sold_quantity"] + float(t.quantity or 0), 2)
                entry["revenue"] = round(entry["revenue"] + float(t.total_amount or 0), 2)

    crop_breakdown = []
    for entry in crop_agg.values():
        cnt = entry["listings_count"] or 1
        entry["avg_expected_price"] = round(entry["_expected_sum"] / cnt, 2)
        entry.pop("_expected_sum", None)
        crop_breakdown.append(entry)
    crop_breakdown.sort(key=lambda x: x["revenue"], reverse=True)

    status_breakdown = [
        {"status": "OPEN", "count": open_listings},
        {"status": "PARTIALLY_SOLD", "count": partial_listings},
        {"status": "CLOSED", "count": closed_listings},
    ]

    recent_transactions = [
        {
            "id": t.id,
            "order_number": t.order_number or t.receipt_number,
            "crop_name": t.listing.crop_name if t.listing else "Crop",
            "quantity": t.quantity,
            "unit": t.unit or "quintal",
            "agreed_price": t.agreed_price,
            "total_amount": t.total_amount,
            "payment_status": t.payment_status,
            "delivery_status": t.delivery_status,
            "created_at": t.created_at,
        }
        for t in transactions[:10]
    ]

    return {
        "role": "FARMER",
        "user": {"id": current_user.id, "name": current_user.name, "location": current_user.location},
        "summary": {
            "total_listings": len(listings),
            "open_listings": open_listings,
            "partially_sold_listings": partial_listings,
            "closed_listings": closed_listings,
            "total_listed_quantity": total_listed_qty,
            "remaining_quantity": remaining_qty,
            "total_bids_received": len(bids),
            "active_bids": active_bids,
            "accepted_bids": accepted_bids,
            "rejected_bids": rejected_bids,
            "total_transactions": len(transactions),
            "total_quantity_sold": total_qty_sold,
            "total_revenue": total_revenue,
            "paid_revenue": paid_revenue,
            "pending_revenue": pending_revenue,
            "reward_points_balance": points_earned - points_redeemed,
            "storage_bookings_count": len(storage_bookings),
            "transport_requests_count": len(transport_requests),
        },
        "crop_breakdown": crop_breakdown,
        "status_breakdown": status_breakdown,
        "recent_transactions": recent_transactions,
    }


@router.get("/buyer")
def get_buyer_analytics(
    current_user: User = Depends(require_strict_buyer),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Return strictly scoped analytics for the authenticated BUYER account."""
    wallet = db.query(WalletAccount).filter(WalletAccount.buyer_id == current_user.id).first()
    bids = (
        db.query(Bid)
        .filter(Bid.buyer_id == current_user.id)
        .order_by(Bid.created_at.desc())
        .all()
    )
    transactions = (
        db.query(Transaction)
        .filter(Transaction.buyer_id == current_user.id)
        .order_by(Transaction.created_at.desc())
        .all()
    )

    active_bids = sum(1 for b in bids if b.status == "ACTIVE")
    accepted_bids = sum(1 for b in bids if b.status == "ACCEPTED")
    rejected_bids = sum(1 for b in bids if b.status == "REJECTED")
    win_rate = round((accepted_bids / len(bids)) * 100, 1) if bids else 0.0
    active_commitment = round(sum(float(b.total_bid_amount or 0) for b in bids if b.status == "ACTIVE"), 2)

    valid_orders = [t for t in transactions if t.order_confirmation_status != "CANCELLED"]
    paid_orders = [t for t in valid_orders if _is_paid_status(t.payment_status)]
    total_spend = round(sum(float(t.total_amount or 0) for t in valid_orders), 2)
    paid_spend = round(sum(float(t.total_amount or 0) for t in paid_orders), 2)
    total_qty_purchased = round(sum(float(t.quantity or 0) for t in valid_orders), 2)
    avg_price = round(total_spend / total_qty_purchased, 2) if total_qty_purchased > 0 else 0.0

    crop_agg: Dict[str, Dict[str, Any]] = {}
    for b in bids:
        crop = b.listing.crop_name if b.listing else "Unknown Crop"
        entry = crop_agg.setdefault(
            crop,
            {
                "crop_name": crop,
                "bids_placed": 0,
                "accepted_bids": 0,
                "_bid_sum": 0.0,
                "avg_bid_price": 0.0,
                "orders_count": 0,
                "quantity_purchased": 0.0,
                "total_spend": 0.0,
            },
        )
        entry["bids_placed"] += 1
        if b.status == "ACCEPTED":
            entry["accepted_bids"] += 1
        entry["_bid_sum"] += float(b.bid_amount or 0)

    for t in valid_orders:
        crop = t.listing.crop_name if t.listing else "Unknown Crop"
        entry = crop_agg.setdefault(
            crop,
            {
                "crop_name": crop,
                "bids_placed": 0,
                "accepted_bids": 0,
                "_bid_sum": 0.0,
                "avg_bid_price": 0.0,
                "orders_count": 0,
                "quantity_purchased": 0.0,
                "total_spend": 0.0,
            },
        )
        entry["orders_count"] += 1
        entry["quantity_purchased"] = round(entry["quantity_purchased"] + float(t.quantity or 0), 2)
        entry["total_spend"] = round(entry["total_spend"] + float(t.total_amount or 0), 2)

    crop_breakdown = []
    for entry in crop_agg.values():
        cnt = entry["bids_placed"]
        entry["avg_bid_price"] = round(entry["_bid_sum"] / cnt, 2) if cnt > 0 else 0.0
        entry.pop("_bid_sum", None)
        crop_breakdown.append(entry)
    crop_breakdown.sort(key=lambda x: (x["total_spend"], x["bids_placed"]), reverse=True)

    order_status_counts: Dict[str, int] = defaultdict(int)
    for t in transactions:
        order_status_counts[t.delivery_status or "PENDING_PICKUP"] += 1

    order_status_breakdown = [{"status": k, "count": v} for k, v in order_status_counts.items()]

    recent_orders = [
        {
            "id": t.id,
            "order_number": t.order_number or t.receipt_number,
            "crop_name": t.listing.crop_name if t.listing else "Crop",
            "quantity": t.quantity,
            "unit": t.unit or "quintal",
            "agreed_price": t.agreed_price,
            "total_amount": t.total_amount,
            "payment_status": t.payment_status,
            "delivery_status": t.delivery_status,
            "created_at": t.created_at,
        }
        for t in transactions[:10]
    ]

    return {
        "role": "BUYER",
        "user": {"id": current_user.id, "name": current_user.name, "location": current_user.location},
        "summary": {
            "wallet_balance": round(float(wallet.balance), 2) if wallet else 0.0,
            "total_bids_placed": len(bids),
            "active_bids": active_bids,
            "accepted_bids": accepted_bids,
            "rejected_bids": rejected_bids,
            "win_rate_percent": win_rate,
            "active_bid_commitment": active_commitment,
            "total_orders": len(transactions),
            "paid_orders": len(paid_orders),
            "total_quantity_purchased": total_qty_purchased,
            "total_spend": total_spend,
            "paid_spend": paid_spend,
            "avg_purchase_price": avg_price,
        },
        "crop_breakdown": crop_breakdown,
        "order_status_breakdown": order_status_breakdown,
        "recent_orders": recent_orders,
    }


@router.get("/warehouse")
def get_warehouse_analytics(
    current_user: User = Depends(require_strict_warehouse),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Return strictly scoped analytics for the authenticated Warehouse Holder (STORAGE) account."""
    facilities = (
        db.query(StorageFacility)
        .filter(StorageFacility.provider_id == current_user.id)
        .order_by(StorageFacility.created_at.desc())
        .all()
    )
    facility_ids = [f.id for f in facilities]

    bookings: List[StorageBooking] = (
        db.query(StorageBooking)
        .filter(StorageBooking.facility_id.in_(facility_ids))
        .order_by(StorageBooking.created_at.desc())
        .all()
        if facility_ids
        else []
    )

    total_cap = round(sum(float(f.total_capacity_tonnes or 0) for f in facilities), 2)
    avail_cap = round(sum(float(f.available_capacity_tonnes or 0) for f in facilities), 2)
    occupied_cap = round(max(total_cap - avail_cap, 0.0), 2)
    utilization_pct = round((occupied_cap / total_cap) * 100, 1) if total_cap > 0 else 0.0
    avg_daily_rate = (
        round(sum(float(f.daily_rate_per_quintal or 0) for f in facilities) / len(facilities), 2)
        if facilities
        else 0.0
    )

    active_bookings = sum(1 for b in bookings if b.status in ("REQUESTED", "CONFIRMED", "ACTIVE"))
    completed_bookings = sum(1 for b in bookings if b.status == "COMPLETED")
    cancelled_bookings = sum(1 for b in bookings if b.status == "CANCELLED")
    valid_bookings = [b for b in bookings if b.status != "CANCELLED"]
    total_stored_quintals = round(sum(float(b.quantity_quintals or 0) for b in valid_bookings), 2)
    estimated_revenue = round(sum(float(b.total_estimated_cost or 0) for b in valid_bookings), 2)

    bookings_by_facility: Dict[int, List[StorageBooking]] = defaultdict(list)
    for b in bookings:
        bookings_by_facility[b.facility_id].append(b)

    facilities_breakdown = []
    for f in facilities:
        f_total = float(f.total_capacity_tonnes or 0)
        f_avail = float(f.available_capacity_tonnes or 0)
        f_occ = round(max(f_total - f_avail, 0.0), 2)
        f_util = round((f_occ / f_total) * 100, 1) if f_total > 0 else 0.0
        f_bookings = [b for b in bookings_by_facility.get(f.id, []) if b.status != "CANCELLED"]
        facilities_breakdown.append(
            {
                "id": f.id,
                "name": f.name,
                "facility_type": f.facility_type,
                "location": f"{f.district}, {f.state}",
                "total_capacity_tonnes": round(f_total, 2),
                "available_capacity_tonnes": round(f_avail, 2),
                "occupied_capacity_tonnes": f_occ,
                "utilization_percent": f_util,
                "daily_rate_per_quintal": f.daily_rate_per_quintal,
                "bookings_count": len(f_bookings),
                "revenue": round(sum(float(b.total_estimated_cost or 0) for b in f_bookings), 2),
            }
        )

    crop_agg: Dict[str, Dict[str, Any]] = {}
    for b in valid_bookings:
        entry = crop_agg.setdefault(
            b.crop_name,
            {"crop_name": b.crop_name, "bookings_count": 0, "quantity_quintals": 0.0, "estimated_revenue": 0.0},
        )
        entry["bookings_count"] += 1
        entry["quantity_quintals"] = round(entry["quantity_quintals"] + float(b.quantity_quintals or 0), 2)
        entry["estimated_revenue"] = round(entry["estimated_revenue"] + float(b.total_estimated_cost or 0), 2)
    crop_breakdown = sorted(crop_agg.values(), key=lambda x: x["quantity_quintals"], reverse=True)

    facility_name_map = {f.id: f.name for f in facilities}
    recent_bookings = [
        {
            "id": b.id,
            "facility_name": facility_name_map.get(b.facility_id, f"Facility #{b.facility_id}"),
            "crop_name": b.crop_name,
            "quantity_quintals": b.quantity_quintals,
            "duration_days": b.duration_days,
            "total_estimated_cost": b.total_estimated_cost,
            "status": b.status,
            "start_date": b.start_date,
        }
        for b in bookings[:10]
    ]

    return {
        "role": "STORAGE",
        "user": {"id": current_user.id, "name": current_user.name, "location": current_user.location},
        "summary": {
            "total_facilities": len(facilities),
            "active_facilities": sum(1 for f in facilities if f.is_active),
            "total_capacity_tonnes": total_cap,
            "available_capacity_tonnes": avail_cap,
            "occupied_capacity_tonnes": occupied_cap,
            "utilization_percent": utilization_pct,
            "avg_daily_rate_per_quintal": avg_daily_rate,
            "total_bookings": len(bookings),
            "active_bookings": active_bookings,
            "completed_bookings": completed_bookings,
            "cancelled_bookings": cancelled_bookings,
            "total_stored_quintals": total_stored_quintals,
            "estimated_revenue": estimated_revenue,
        },
        "facilities_breakdown": facilities_breakdown,
        "crop_breakdown": crop_breakdown,
        "recent_bookings": recent_bookings,
    }


@router.get("/transport")
def get_transport_analytics(
    current_user: User = Depends(require_strict_transport),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Return strictly scoped analytics for the authenticated TRANSPORT account."""
    offers = (
        db.query(TransportOffer)
        .filter(TransportOffer.provider_id == current_user.id)
        .order_by(TransportOffer.created_at.desc())
        .all()
    )
    open_market_requests = db.query(TransportRequest).filter(TransportRequest.status == "OPEN").count()

    request_ids = list({o.request_id for o in offers})
    requests_by_id: Dict[int, TransportRequest] = {}
    tracking_by_request: Dict[int, DeliveryTracking] = {}
    if request_ids:
        for req in db.query(TransportRequest).filter(TransportRequest.id.in_(request_ids)).all():
            requests_by_id[req.id] = req
        for trk in db.query(DeliveryTracking).filter(DeliveryTracking.request_id.in_(request_ids)).all():
            tracking_by_request[trk.request_id] = trk

    accepted_offers = [o for o in offers if o.status == "ACCEPTED"]
    pending_offers = [o for o in offers if o.status == "PENDING"]
    rejected_offers = [o for o in offers if o.status == "REJECTED"]

    acceptance_rate = round((len(accepted_offers) / len(offers)) * 100, 1) if offers else 0.0
    contracted_revenue = round(sum(float(o.quote_amount or 0) for o in accepted_offers), 2)
    pending_quote_value = round(sum(float(o.quote_amount or 0) for o in pending_offers), 2)
    avg_quote_amount = round(sum(float(o.quote_amount or 0) for o in offers) / len(offers), 2) if offers else 0.0

    total_distance_km = round(
        sum(float(requests_by_id[o.request_id].distance_km or 0) for o in accepted_offers if o.request_id in requests_by_id),
        2,
    )
    avg_rate_per_km = round(contracted_revenue / total_distance_km, 2) if total_distance_km > 0 else 0.0

    delivered_count = 0
    in_transit_count = 0
    damage_count = 0
    stage_counts: Dict[str, int] = defaultdict(int)
    for o in accepted_offers:
        trk = tracking_by_request.get(o.request_id)
        req = requests_by_id.get(o.request_id)
        stage = trk.current_stage if trk else (req.status if req else "ASSIGNED")
        stage_counts[stage] += 1
        if stage == "DELIVERED":
            delivered_count += 1
        elif stage in ("PICKED_UP", "ON_ROUTE", "IN_TRANSIT"):
            in_transit_count += 1
        if trk and trk.damage_reported:
            damage_count += 1

    offer_status_breakdown = [
        {"status": "ACCEPTED", "count": len(accepted_offers)},
        {"status": "PENDING", "count": len(pending_offers)},
        {"status": "REJECTED", "count": len(rejected_offers)},
    ]

    route_agg: Dict[str, Dict[str, Any]] = {}
    for o in offers:
        req = requests_by_id.get(o.request_id)
        route_label = f"{req.pickup_location} → {req.delivery_location}" if req else f"Load #{o.request_id}"
        entry = route_agg.setdefault(
            route_label,
            {"route": route_label, "quotes_count": 0, "accepted_count": 0, "contracted_revenue": 0.0, "distance_km": 0.0},
        )
        entry["quotes_count"] += 1
        if req:
            entry["distance_km"] = max(entry["distance_km"], float(req.distance_km or 0))
        if o.status == "ACCEPTED":
            entry["accepted_count"] += 1
            entry["contracted_revenue"] = round(entry["contracted_revenue"] + float(o.quote_amount or 0), 2)
    route_breakdown = sorted(route_agg.values(), key=lambda x: (x["contracted_revenue"], x["quotes_count"]), reverse=True)

    recent_offers = []
    for o in offers[:10]:
        req = requests_by_id.get(o.request_id)
        trk = tracking_by_request.get(o.request_id)
        recent_offers.append(
            {
                "id": o.id,
                "request_id": o.request_id,
                "crop_name": req.crop_name if req else "Freight Load",
                "route": f"{req.pickup_location} → {req.delivery_location}" if req else "—",
                "distance_km": req.distance_km if req else 0.0,
                "quote_amount": o.quote_amount,
                "vehicle_type": o.vehicle_type,
                "status": o.status,
                "tracking_stage": trk.current_stage if trk else (req.status if req else "PENDING"),
                "created_at": o.created_at,
            }
        )

    return {
        "role": "TRANSPORT",
        "user": {"id": current_user.id, "name": current_user.name, "location": current_user.location},
        "summary": {
            "total_offers_submitted": len(offers),
            "accepted_offers": len(accepted_offers),
            "pending_offers": len(pending_offers),
            "rejected_offers": len(rejected_offers),
            "acceptance_rate_percent": acceptance_rate,
            "open_freight_requests_available": open_market_requests,
            "contracted_revenue": contracted_revenue,
            "pending_quote_value": pending_quote_value,
            "avg_quote_amount": avg_quote_amount,
            "total_distance_km_contracted": total_distance_km,
            "avg_rate_per_km": avg_rate_per_km,
            "delivered_count": delivered_count,
            "in_transit_count": in_transit_count,
            "damage_reported_count": damage_count,
        },
        "offer_status_breakdown": offer_status_breakdown,
        "delivery_stage_breakdown": [{"stage": k, "count": v} for k, v in stage_counts.items()],
        "route_breakdown": route_breakdown,
        "recent_offers": recent_offers,
    }
