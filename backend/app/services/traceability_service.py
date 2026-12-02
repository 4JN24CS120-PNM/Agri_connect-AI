import uuid
from datetime import datetime, timezone
from typing import List, Optional
from fastapi import HTTPException
from sqlalchemy.orm import Session
from app.models.models import CropLot, TraceabilityEvent, CropListing, User

class TraceabilityService:
    @staticmethod
    def create_lot(db: Session, farmer_id: int, lot_data: dict) -> CropLot:
        farmer = db.query(User).filter(User.id == farmer_id).first()
        if not farmer:
            raise HTTPException(status_code=404, detail="Farmer not found")

        lot_code = f"LOT-{datetime.now().strftime('%Y%m')}-{uuid.uuid4().hex[:6].upper()}"
        qr_token = f"QR-{uuid.uuid4().hex[:12].upper()}"

        crop_lot = CropLot(
            lot_code=lot_code,
            listing_id=lot_data.get("listing_id"),
            farmer_id=farmer_id,
            crop_name=lot_data["crop_name"],
            variety=lot_data.get("variety", "Standard Desi"),
            harvest_date=lot_data.get("harvest_date", datetime.now().strftime("%Y-%m-%d")),
            farm_location=lot_data.get("farm_location", farmer.location or "Karnataka"),
            farming_method=lot_data.get("farming_method", "Natural / Organic Practices"),
            soil_type=lot_data.get("soil_type", "Red Loam"),
            irrigation_source=lot_data.get("irrigation_source", "Drip Irrigation"),
            qr_code_token=qr_token,
            quality_score=lot_data.get("quality_score", 92.0)
        )
        db.add(crop_lot)
        db.flush()

        # Add initial events
        events = [
            TraceabilityEvent(
                lot_id=crop_lot.id,
                event_stage="Field Sowing",
                description="Certified non-GMO seeds planted with bio-fertilizers and organic compost.",
                location=crop_lot.farm_location,
                recorded_by=farmer.name
            ),
            TraceabilityEvent(
                lot_id=crop_lot.id,
                event_stage="Crop Care & IPM",
                description="Neem oil spray & Trichoderma bio-agent applied for natural pest management.",
                location=crop_lot.farm_location,
                recorded_by=farmer.name
            ),
            TraceabilityEvent(
                lot_id=crop_lot.id,
                event_stage="Harvest & Sorting",
                description=f"Harvested at optimal maturity. Graded under standard moisture and quality parameters (Quality Score: {crop_lot.quality_score}%).",
                location=crop_lot.farm_location,
                recorded_by=farmer.name
            )
        ]
        db.add_all(events)
        db.commit()
        db.refresh(crop_lot)
        return crop_lot

    @staticmethod
    def add_event(db: Session, lot_id: int, stage: str, description: str, location: str, recorded_by: str) -> TraceabilityEvent:
        lot = db.query(CropLot).filter(CropLot.id == lot_id).first()
        if not lot:
            raise HTTPException(status_code=404, detail="Crop lot not found")

        event = TraceabilityEvent(
            lot_id=lot.id,
            event_stage=stage,
            description=description,
            location=location,
            recorded_by=recorded_by
        )
        db.add(event)
        db.commit()
        db.refresh(event)
        return event

    @staticmethod
    def get_by_qr_token(db: Session, qr_token: str) -> CropLot:
        lot = db.query(CropLot).filter(CropLot.qr_code_token == qr_token).first()
        if not lot:
            # Also check lot_code
            lot = db.query(CropLot).filter(CropLot.lot_code == qr_token).first()
        if not lot:
            raise HTTPException(status_code=404, detail="Crop Lot not found for this QR token")
        return lot
