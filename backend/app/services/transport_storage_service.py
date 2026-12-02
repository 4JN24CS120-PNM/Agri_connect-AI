from datetime import datetime, timezone
from typing import List, Optional
from fastapi import HTTPException
from sqlalchemy.orm import Session
from app.models.models import (
    TransportRequest, TransportOffer, DeliveryTracking,
    StorageFacility, StorageBooking, SupportTicket, Notification, User
)

class TransportStorageService:
    @staticmethod
    def create_transport_request(db: Session, requester_id: int, data: dict) -> TransportRequest:
        req = TransportRequest(
            requester_id=requester_id,
            transaction_id=data.get("transaction_id"),
            crop_name=data["crop_name"],
            quantity=float(data["quantity"]),
            unit=data.get("unit", "quintal"),
            pickup_location=data["pickup_location"],
            delivery_location=data["delivery_location"],
            distance_km=float(data.get("distance_km", 50.0)),
            max_budget=float(data.get("max_budget", 3000.0)),
            status="OPEN"
        )
        db.add(req)
        db.commit()
        db.refresh(req)
        return req

    @staticmethod
    def submit_transport_offer(db: Session, provider_id: int, data: dict) -> TransportOffer:
        request = db.query(TransportRequest).filter(TransportRequest.id == data["request_id"]).first()
        if not request:
            raise HTTPException(status_code=404, detail="Transport request not found")

        offer = TransportOffer(
            request_id=request.id,
            provider_id=provider_id,
            quote_amount=float(data["quote_amount"]),
            vehicle_type=data.get("vehicle_type", "Mini Truck 2-Ton"),
            driver_name=data.get("driver_name", "Kisan Logistics Driver"),
            driver_phone=data.get("driver_phone", "+91 98765 00000"),
            estimated_pickup_time=data.get("estimated_pickup_time", "2026-11-30 16:00"),
            estimated_delivery_time=data.get("estimated_delivery_time", "2026-11-30 19:30"),
            remarks=data.get("remarks", "Direct farm pickup with tarpaulin and strapping"),
            status="PENDING"
        )
        db.add(offer)

        # Notify requester
        notif = Notification(
            user_id=request.requester_id,
            title="New Transport Carrier Quote",
            message=f"Carrier submitted quote of ₹{offer.quote_amount} for {request.crop_name} transport.",
            notification_type="SYSTEM",
            link="/transport"
        )
        db.add(notif)
        db.commit()
        db.refresh(offer)
        return offer

    @staticmethod
    def accept_transport_offer(db: Session, offer_id: int, user_id: int) -> TransportOffer:
        offer = db.query(TransportOffer).filter(TransportOffer.id == offer_id).first()
        if not offer:
            raise HTTPException(status_code=404, detail="Offer not found")

        request = offer.request
        if request.requester_id != user_id and user_id != 1:  # 1 is admin fallback
            raise HTTPException(status_code=403, detail="Not authorized to accept this offer")

        offer.status = "ACCEPTED"
        request.status = "OFFER_ACCEPTED"

        # Create live delivery tracking
        tracking = DeliveryTracking(
            request_id=request.id,
            current_stage="ASSIGNED",
            current_location=request.pickup_location,
            driver_contact=offer.driver_phone,
            damage_reported=False
        )
        db.add(tracking)

        # Notify carrier
        notif = Notification(
            user_id=offer.provider_id,
            title="Transport Quote Accepted! 🚚",
            message=f"Your quote of ₹{offer.quote_amount} for {request.crop_name} was accepted. Please prepare for pickup.",
            notification_type="SYSTEM",
            link="/transport/dashboard"
        )
        db.add(notif)
        db.commit()
        db.refresh(offer)
        return offer

    @staticmethod
    def update_delivery_tracking(db: Session, request_id: int, stage: str, location: str) -> DeliveryTracking:
        tracking = db.query(DeliveryTracking).filter(DeliveryTracking.request_id == request_id).first()
        if not tracking:
            raise HTTPException(status_code=404, detail="Tracking record not found")

        tracking.current_stage = stage
        tracking.current_location = location
        tracking.updated_at = datetime.now(timezone.utc)

        request = tracking.request
        if stage == "DELIVERED":
            request.status = "DELIVERED"

        db.commit()
        db.refresh(tracking)
        return tracking

    @staticmethod
    def report_damage(db: Session, request_id: int, description: str, photo_url: Optional[str] = None) -> DeliveryTracking:
        tracking = db.query(DeliveryTracking).filter(DeliveryTracking.request_id == request_id).first()
        if not tracking:
            raise HTTPException(status_code=404, detail="Tracking record not found")

        tracking.damage_reported = True
        tracking.damage_description = description
        tracking.damage_photo_url = photo_url or "/images/damage_proof.jpg"
        tracking.current_stage = "DAMAGE_REPORTED"

        # Automatically file support dispute ticket
        ticket_number = f"DISP-DMG-{request_id}-{datetime.now().strftime('%M%S')}"
        ticket = SupportTicket(
            user_id=tracking.request.requester_id,
            transaction_id=tracking.request.transaction_id,
            ticket_number=ticket_number,
            category="CROP_DAMAGE",
            subject=f"Transit Damage Report for {tracking.request.crop_name}",
            description=f"Transit damage reported: {description}",
            evidence_photo_url=tracking.damage_photo_url,
            priority="HIGH",
            status="OPEN"
        )
        db.add(ticket)
        db.commit()
        db.refresh(tracking)
        return tracking

    @staticmethod
    def book_storage_slot(db: Session, farmer_id: int, data: dict) -> StorageBooking:
        facility = db.query(StorageFacility).filter(StorageFacility.id == data["facility_id"]).first()
        if not facility:
            raise HTTPException(status_code=404, detail="Storage facility not found")

        qty_quintals = float(data["quantity_quintals"])
        qty_tonnes = qty_quintals / 10.0

        if facility.available_capacity_tonnes < qty_tonnes:
            raise HTTPException(status_code=400, detail=f"Insufficient capacity. Available: {facility.available_capacity_tonnes} tonnes.")

        duration = int(data.get("duration_days", 30))
        cost = round(qty_quintals * facility.daily_rate_per_quintal * duration, 2)

        booking = StorageBooking(
            facility_id=facility.id,
            farmer_id=farmer_id,
            crop_name=data["crop_name"],
            quantity_quintals=qty_quintals,
            start_date=data.get("start_date", datetime.now().strftime("%Y-%m-%d")),
            duration_days=duration,
            total_estimated_cost=cost,
            status="CONFIRMED"
        )
        facility.available_capacity_tonnes -= qty_tonnes
        db.add(booking)

        # Notify storage provider and farmer
        farmer_notif = Notification(
            user_id=farmer_id,
            title="Cold Storage Space Booked ❄️",
            message=f"Confirmed {qty_quintals} quintals for {duration} days at {facility.name}. Total cost: ₹{cost}.",
            notification_type="SYSTEM",
            link="/storage"
        )
        db.add(farmer_notif)
        db.commit()
        db.refresh(booking)
        return booking
