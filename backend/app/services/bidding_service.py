import random
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from fastapi import HTTPException, status
from sqlalchemy import desc, func
from sqlalchemy.orm import Session, object_session

from app.core.config import settings
from app.models.models import (
    Bid,
    CropListing,
    HandoverProtection,
    Invoice,
    Notification,
    PaymentRecord,
    Transaction,
    User,
)
from app.schemas.schemas import BidCreate


def serialize_bid(bid: Bid, highest_active_amount: Optional[float] = None) -> Dict[str, Any]:
    listing = bid.listing
    buyer = bid.buyer
    bp = buyer.buyer_profile if buyer else None
    is_highest = bool(
        bid.status == "ACTIVE"
        and highest_active_amount is not None
        and highest_active_amount > 0
        and abs(bid.bid_amount - highest_active_amount) < 1e-6
    )
    return {
        "id": bid.id,
        "listing_id": bid.listing_id,
        "crop_name": listing.crop_name if listing else "Crop Produce",
        "listing_status": listing.status if listing else "OPEN",
        "listing_unit": listing.unit if listing else "quintal",
        "listing_quantity": listing.quantity if listing else bid.requested_quantity,
        "listing_remaining_quantity": (
            listing.remaining_quantity
            if (listing and listing.remaining_quantity is not None)
            else (listing.quantity if listing else bid.requested_quantity)
        ),
        "listing_allow_partial_sales": bool(listing.allow_partial_sales) if listing else False,
        "buyer_id": bid.buyer_id,
        "buyer_name": buyer.name if buyer else "Buyer",
        "buyer_business": bp.business_name if bp else (buyer.name if buyer else "Buyer Business"),
        "buyer_verification_status": bp.verification_status if bp else "PENDING",
        "buyer_location": (bp.business_location if bp and bp.business_location else (buyer.location if buyer else None)),
        "bid_amount": bid.bid_amount,
        "requested_quantity": bid.requested_quantity,
        "total_bid_amount": bid.total_bid_amount,
        "pickup_date": bid.pickup_date,
        "transport_arrangement": bid.transport_arrangement or "Buyer Arranged",
        "delivery_requirements": bid.delivery_requirements,
        "rejection_reason": bid.rejection_reason,
        "status": bid.status,
        "is_highest_bid": is_highest,
        "created_at": bid.created_at,
        "updated_at": bid.updated_at or bid.created_at,
    }


def serialize_transaction(t: Transaction) -> Dict[str, Any]:
    listing = t.listing
    farmer = t.farmer
    buyer = t.buyer
    bp = buyer.buyer_profile if buyer else None
    inv_id = None
    inv_num = None
    inv_status = None
    pay_id = None
    settlement_status = t.settlement_status or "NOT_APPLICABLE"
    settlement_note = None
    sess = object_session(t)
    if sess is not None:
        pay = (
            sess.query(PaymentRecord)
            .filter(PaymentRecord.crop_transaction_id == t.id)
            .order_by(desc(PaymentRecord.verified_at), desc(PaymentRecord.created_at))
            .first()
        )
        if pay:
            pay_id = pay.id
            settlement_status = pay.settlement_status or settlement_status
            settlement_note = pay.settlement_note
            pst = (pay.payment_status or "").upper()
            if pst in ("PAID", "PARTIALLY_REFUNDED", "REFUNDED") or (pst == "REFUND_PENDING" and pay.verified_at is not None):
                inv = sess.query(Invoice).filter(Invoice.payment_id == pay.id).first()
                if not inv:
                    try:
                        from app.services.invoice_service import InvoiceService
                        inv = InvoiceService.ensure_invoice_for_payment(sess, pay)
                    except Exception:
                        inv = None
                if inv:
                    inv_id = inv.id
                    inv_num = inv.invoice_number
                    inv_status = inv.invoice_status

    return {
        "id": t.id,
        "order_number": t.order_number or f"ORD-{t.receipt_number}",
        "listing_id": t.listing_id,
        "crop_name": listing.crop_name if listing else "Crop Produce",
        "accepted_bid_id": t.accepted_bid_id,
        "farmer_id": t.farmer_id,
        "farmer_name": farmer.name if farmer else "Farmer",
        "buyer_id": t.buyer_id,
        "buyer_name": buyer.name if buyer else "Buyer",
        "buyer_business": bp.business_name if bp else (buyer.name if buyer else "Buyer Business"),
        "quantity": t.quantity,
        "unit": t.unit or (listing.unit if listing else "quintal"),
        "agreed_price": t.agreed_price,
        "total_amount": t.total_amount,
        "is_partial_sale": bool(t.is_partial_sale),
        "payment_status": t.payment_status,
        "payment_method": t.payment_method or "Cashfree Payment Gateway",
        "is_demo_payment": bool(t.is_demo_payment if t.is_demo_payment is not None else False),
        "payment_type": t.payment_type or "CROP_AUCTION_PURCHASE",
        "delivery_charge": float(t.delivery_charge or 0.0),
        "platform_charge": float(t.platform_charge or 0.0),
        "payable_amount": float(t.payable_amount if t.payable_amount is not None else t.total_amount or 0.0),
        "cashfree_order_id": t.cashfree_order_id,
        "cashfree_payment_id": t.cashfree_payment_id,
        "settlement_status": settlement_status,
        "settlement_note": settlement_note,
        "seller_share_amount": t.seller_share_amount,
        "platform_commission_amount": t.platform_commission_amount,
        "payment_id": pay_id,
        "invoice_id": inv_id,
        "invoice_number": inv_num,
        "invoice_status": inv_status,
        "order_source": t.order_source or ("AUCTION" if t.accepted_bid_id else "DIRECT_PURCHASE"),
        "order_confirmation_status": t.order_confirmation_status or "PENDING_BUYER_CONFIRMATION",
        "confirmation_deadline": t.confirmation_deadline,
        "buyer_confirmed_at": t.buyer_confirmed_at,
        "pickup_scheduled_at": t.pickup_scheduled_at,
        "pickup_location": t.pickup_location or (listing.location if listing else None),
        "transport_arrangement": t.transport_arrangement or "Buyer Arranged",
        "pickup_change_request": t.pickup_change_request,
        "delivery_status": t.delivery_status or "PENDING_PICKUP",
        "delivery_confirmed_at": t.delivery_confirmed_at,
        "transaction_status": t.transaction_status,
        "receipt_number": t.receipt_number,
        "notes": t.notes,
        "cancelled_at": t.cancelled_at,
        "cancellation_reason": t.cancellation_reason,
        "created_at": t.created_at,
        "updated_at": t.updated_at,
    }


class BiddingService:
    @staticmethod
    def get_highest_bid(db: Session, listing_id: int) -> float:
        highest = (
            db.query(func.max(Bid.bid_amount))
            .filter(
                Bid.listing_id == listing_id,
                Bid.status.in_(["ACTIVE"]),
            )
            .scalar()
        )
        if highest is None:
            highest = (
                db.query(func.max(Bid.bid_amount))
                .filter(
                    Bid.listing_id == listing_id,
                    Bid.status.in_(["ACTIVE", "ACCEPTED"]),
                )
                .scalar()
            )
        return float(highest) if highest is not None else 0.0

    @staticmethod
    def get_highest_active_bid_obj(db: Session, listing_id: int) -> Optional[Bid]:
        return (
            db.query(Bid)
            .filter(Bid.listing_id == listing_id, Bid.status == "ACTIVE")
            .order_by(desc(Bid.bid_amount), Bid.created_at.asc())
            .first()
        )

    @staticmethod
    def place_bid(db: Session, buyer: User, bid_data: BidCreate) -> Bid:
        listing = db.query(CropListing).filter(CropListing.id == bid_data.listing_id).first()
        if not listing:
            raise HTTPException(status_code=404, detail="Crop listing not found")

        if listing.status.upper() not in ("OPEN", "PARTIALLY_SOLD"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot place bid. This listing is currently {listing.status}.",
            )

        if listing.farmer_id == buyer.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Farmers cannot place bids on their own produce listings.",
            )

        available_qty = float(
            listing.remaining_quantity if listing.remaining_quantity is not None else listing.quantity
        )
        if available_qty <= 0:
            raise HTTPException(status_code=400, detail="No remaining quantity available for this listing.")

        if bid_data.bid_amount < listing.minimum_price:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Bid amount (₹{bid_data.bid_amount}) cannot be lower than farmer's minimum acceptable price (₹{listing.minimum_price}).",
            )

        requested_qty = (
            float(bid_data.requested_quantity)
            if (bid_data.requested_quantity and bid_data.requested_quantity > 0)
            else available_qty
        )

        if requested_qty > available_qty + 1e-6:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Requested quantity ({requested_qty} {listing.unit}) exceeds remaining available quantity ({available_qty} {listing.unit}).",
            )

        if not listing.allow_partial_sales and requested_qty < available_qty - 1e-6:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This listing does not allow partial quantity purchases. Please bid on the full available quantity.",
            )

        # In standard whole-lot auctions (partial sales disabled), enforce strictly rising competitive bids
        if not listing.allow_partial_sales:
            current_highest = BiddingService.get_highest_bid(db, listing.id)
            if current_highest > 0 and bid_data.bid_amount <= current_highest:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Bid must be strictly higher than the current highest bid of ₹{current_highest:,.2f} per {listing.unit}.",
                )

        total_amount = round(bid_data.bid_amount * requested_qty, 2)

        bid = Bid(
            listing_id=listing.id,
            buyer_id=buyer.id,
            bid_amount=bid_data.bid_amount,
            requested_quantity=requested_qty,
            total_bid_amount=total_amount,
            pickup_date=bid_data.pickup_date or listing.harvest_date,
            transport_arrangement=bid_data.transport_arrangement or "Buyer Arranged",
            delivery_requirements=bid_data.delivery_requirements or "Standard APMC Mandi Pickup",
            status="ACTIVE",
        )
        db.add(bid)

        farmer_note = Notification(
            user_id=listing.farmer_id,
            title="New Competitive Bid Received! 🔔",
            message=f"{buyer.name} offered ₹{bid_data.bid_amount:,.2f}/{listing.unit} for {requested_qty} {listing.unit} of {listing.crop_name}.",
            notification_type="BID_RECEIVED",
            link=f"/farmer/bids",
        )
        db.add(farmer_note)

        db.commit()
        db.refresh(bid)
        return bid

    @staticmethod
    def compare_listing_bids(db: Session, listing_id: int, actor: User) -> Dict[str, Any]:
        """Provide ranked comparison and highest-bid insight for a farmer without auto-accepting."""
        listing = db.query(CropListing).filter(CropListing.id == listing_id).first()
        if not listing:
            raise HTTPException(status_code=404, detail="Crop listing not found")
        if listing.farmer_id != actor.id and actor.role.upper() != "ADMIN":
            raise HTTPException(status_code=403, detail="Only the listing owner can access bid comparison insights")

        active_bids = (
            db.query(Bid)
            .filter(Bid.listing_id == listing_id, Bid.status == "ACTIVE")
            .order_by(desc(Bid.bid_amount), desc(Bid.total_bid_amount))
            .all()
        )
        all_bids = db.query(Bid).filter(Bid.listing_id == listing_id).order_by(desc(Bid.bid_amount)).all()
        highest_val = active_bids[0].bid_amount if active_bids else None
        highest_bid = active_bids[0] if active_bids else None

        # Best overall value score considering price + verified buyer preference (purely advisory!)
        advisory_best = None
        if active_bids:
            advisory_best = max(
                active_bids,
                key=lambda b: (
                    b.bid_amount,
                    1 if (b.buyer and b.buyer.buyer_profile and b.buyer.buyer_profile.verification_status == "VERIFIED") else 0,
                    b.total_bid_amount,
                ),
            )

        return {
            "listing_id": listing.id,
            "crop_name": listing.crop_name,
            "quantity": listing.quantity,
            "remaining_quantity": listing.remaining_quantity if listing.remaining_quantity is not None else listing.quantity,
            "allow_partial_sales": bool(listing.allow_partial_sales),
            "unit": listing.unit,
            "expected_price": listing.expected_price,
            "minimum_price": listing.minimum_price,
            "highest_active_bid_id": highest_bid.id if highest_bid else None,
            "highest_active_price": highest_val or 0.0,
            "advisory_recommended_bid_id": advisory_best.id if advisory_best else None,
            "advisory_reason": (
                f"Bid #{advisory_best.id} offers ₹{advisory_best.bid_amount:,.2f}/{listing.unit} "
                f"for {advisory_best.requested_quantity} {listing.unit} "
                f"({'Verified Buyer' if advisory_best.buyer and advisory_best.buyer.buyer_profile and advisory_best.buyer.buyer_profile.verification_status == 'VERIFIED' else 'Pending Verification'}). "
                "Farmer explicit approval is required before accepting."
                if advisory_best
                else "No active bids available for comparison."
            ),
            "auto_accept_enabled": False,
            "bids": [serialize_bid(b, highest_val) for b in all_bids],
        }

    @staticmethod
    def accept_bid(
        db: Session,
        farmer: User,
        bid_id: int,
        notes: Optional[str] = None,
        partial_quantity: Optional[float] = None,
        pickup_location: Optional[str] = None,
        confirmation_hours: Optional[int] = None,
    ) -> Transaction:
        bid = db.query(Bid).filter(Bid.id == bid_id).first()
        if not bid:
            raise HTTPException(status_code=404, detail="Bid not found")

        listing = db.query(CropListing).filter(CropListing.id == bid.listing_id).first()
        if not listing:
            raise HTTPException(status_code=404, detail="Associated crop listing not found")

        if listing.farmer_id != farmer.id and farmer.role.upper() != "ADMIN":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only accept bids on your own produce listings.",
            )

        if listing.status.upper() not in ("OPEN", "PARTIALLY_SOLD"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"This listing is already {listing.status}. Cannot accept further bids.",
            )

        if bid.status != "ACTIVE":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Cannot accept this bid because its status is already {bid.status}.",
            )

        available_qty = float(
            listing.remaining_quantity if listing.remaining_quantity is not None else listing.quantity
        )
        accepted_qty = float(partial_quantity) if (partial_quantity and partial_quantity > 0) else float(bid.requested_quantity)

        if accepted_qty <= 0 or accepted_qty > available_qty + 1e-6:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Accepted quantity ({accepted_qty}) exceeds available remaining stock ({available_qty} {listing.unit}).",
            )
        if accepted_qty > bid.requested_quantity + 1e-6:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Accepted quantity ({accepted_qty}) cannot exceed buyer's requested quantity ({bid.requested_quantity}).",
            )
        if abs(accepted_qty - available_qty) > 1e-6 and not listing.allow_partial_sales:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Partial quantity acceptance is disabled on this listing.",
            )

        now = datetime.now(timezone.utc)

        # Atomic optimistic concurrency lock on Bid row (prevents duplicate parallel order creation)
        bid_updated = (
            db.query(Bid)
            .filter(Bid.id == bid_id, Bid.status == "ACTIVE")
            .update({"status": "ACCEPTED", "updated_at": now}, synchronize_session=False)
        )
        if bid_updated == 0:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Bid was already accepted or processed by another request.",
            )

        new_remaining = round(max(0.0, available_qty - accepted_qty), 4)
        new_listing_status = "CLOSED" if new_remaining <= 1e-4 else "PARTIALLY_SOLD"

        # Atomic conditional stock update on CropListing
        listing_updated = (
            db.query(CropListing)
            .filter(
                CropListing.id == listing.id,
                CropListing.status.in_(["OPEN", "PARTIALLY_SOLD"]),
                func.coalesce(CropListing.remaining_quantity, CropListing.quantity) >= accepted_qty - 1e-6,
            )
            .update(
                {
                    "remaining_quantity": 0.0 if new_listing_status == "CLOSED" else new_remaining,
                    "status": new_listing_status,
                    "updated_at": now,
                },
                synchronize_session=False,
            )
        )
        if listing_updated == 0:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Insufficient remaining listing inventory or listing was closed concurrently.",
            )

        db.refresh(bid)
        db.refresh(listing)

        # Reject incompatible / competing bids only if listing is now fully sold
        if new_listing_status == "CLOSED":
            other_bids = (
                db.query(Bid)
                .filter(Bid.listing_id == listing.id, Bid.id != bid.id, Bid.status == "ACTIVE")
                .all()
            )
            for other_bid in other_bids:
                other_bid.status = "REJECTED"
                other_bid.rejection_reason = "Listing stock fully sold to another bidder"
                other_bid.updated_at = now
                db.add(
                    Notification(
                        user_id=other_bid.buyer_id,
                        title="Bidding Closed on Crop Listing",
                        message=f"The listing for {listing.crop_name} was closed. Your bid of ₹{other_bid.bid_amount:,.2f} was not selected.",
                        notification_type="BID_REJECTED",
                        link="/buyer/bids",
                    )
                )

        # Generate unique order & transaction identifiers
        uid_hex = uuid.uuid4().hex[:6].upper()
        date_str = now.strftime("%Y%m%d")
        order_no = f"ORD-{date_str}-{uid_hex}"
        receipt_no = f"AGRI-TXN-{date_str}-{uid_hex}"
        conf_hours = confirmation_hours or int(getattr(settings, "ORDER_CONFIRMATION_HOURS", 24) or 24)
        deadline_dt = now + timedelta(hours=conf_hours)
        agreed_total = round(bid.bid_amount * accepted_qty, 2)

        transaction = Transaction(
            order_number=order_no,
            listing_id=listing.id,
            accepted_bid_id=bid.id,
            farmer_id=listing.farmer_id,
            buyer_id=bid.buyer_id,
            quantity=accepted_qty,
            unit=listing.unit,
            agreed_price=bid.bid_amount,
            total_amount=agreed_total,
            is_partial_sale=(accepted_qty < listing.quantity - 1e-6),
            payment_status="Pending Payment",
            payment_method="Wallet Sandbox (DEMO)",
            is_demo_payment=True,
            order_confirmation_status="PENDING_BUYER_CONFIRMATION",
            confirmation_deadline=deadline_dt,
            pickup_scheduled_at=bid.pickup_date or listing.harvest_date,
            pickup_location=pickup_location or listing.location,
            transport_arrangement=bid.transport_arrangement or "Buyer Arranged",
            delivery_status="PENDING_PICKUP",
            transaction_status="Pending Buyer Confirmation",
            receipt_number=receipt_no,
            notes=notes or "Agreed via AgriConnect Live Auction",
        )
        db.add(transaction)
        db.flush()

        # Automatically initialize HandoverProtection OTP record
        otp = "".join(str(random.randint(0, 9)) for _ in range(6))
        qr_token = f"AGRI-HANDOVER-{uuid.uuid4().hex[:8].upper()}"
        penalty = round(agreed_total * 0.05, 2)
        db.add(
            HandoverProtection(
                transaction_id=transaction.id,
                pickup_time=transaction.pickup_scheduled_at or now.strftime("%Y-%m-%d %H:%M"),
                grace_period_hours=24,
                deadline_time=deadline_dt.strftime("%Y-%m-%d %H:%M UTC"),
                otp_code=otp,
                qr_token=qr_token,
                status="PENDING_PICKUP",
                penalty_deposit_amount=penalty,
            )
        )

        # Notify winning buyer & farmer
        db.add(
            Notification(
                user_id=bid.buyer_id,
                title="Bid Accepted! Confirm Your Order 🎉",
                message=(
                    f"Farmer {farmer.name} accepted your bid of ₹{bid.bid_amount:,.2f}/{listing.unit} "
                    f"for {accepted_qty} {listing.unit} of {listing.crop_name}. Order {order_no} awaits confirmation."
                ),
                notification_type="BID_ACCEPTED",
                link="/buyer/transactions",
            )
        )
        db.add(
            Notification(
                user_id=farmer.id,
                title="Bid Accepted & Order Created 📄",
                message=(
                    f"Order {order_no} created for {accepted_qty} {listing.unit} of {listing.crop_name} "
                    f"(Remaining stock: {listing.remaining_quantity or 0} {listing.unit})."
                ),
                notification_type="TRANSACTION_UPDATE",
                link="/farmer/transactions",
            )
        )

        db.commit()
        db.refresh(transaction)
        return transaction

    @staticmethod
    def reject_bid(
        db: Session,
        farmer: User,
        bid_id: int,
        reason: str = "Farmer declined this offer",
    ) -> Bid:
        bid = db.query(Bid).filter(Bid.id == bid_id).first()
        if not bid:
            raise HTTPException(status_code=404, detail="Bid not found")

        listing = bid.listing
        if not listing or (listing.farmer_id != farmer.id and farmer.role.upper() != "ADMIN"):
            raise HTTPException(status_code=403, detail="You can only reject bids on your own listings")

        if bid.status != "ACTIVE":
            raise HTTPException(status_code=400, detail=f"Bid is already {bid.status} and cannot be rejected")

        now = datetime.now(timezone.utc)
        bid.status = "REJECTED"
        bid.rejection_reason = reason
        bid.updated_at = now

        db.add(
            Notification(
                user_id=bid.buyer_id,
                title="Bid Declined by Farmer",
                message=f"Your bid of ₹{bid.bid_amount:,.2f}/{listing.unit} on {listing.crop_name} was declined ({reason}).",
                notification_type="BID_REJECTED",
                link="/buyer/bids",
            )
        )
        db.commit()
        db.refresh(bid)
        return bid
