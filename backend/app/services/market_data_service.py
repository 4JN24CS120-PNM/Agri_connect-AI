import os
import csv
import io
from typing import List, Dict, Optional, Any
from datetime import datetime, timezone
from fastapi import HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
import httpx
from app.models.models import MarketPrice
from app.schemas.schemas import MarketRecommendationRequest, MarketRecommendationResponse
from app.core.config import settings

class MarketDataService:
    @staticmethod
    def get_market_prices(
        db: Session,
        crop_name: Optional[str] = None,
        state: Optional[str] = None,
        district: Optional[str] = None,
        limit: int = 100
    ) -> List[MarketPrice]:
        query = db.query(MarketPrice)
        if crop_name:
            query = query.filter(MarketPrice.crop_name.ilike(f"%{crop_name}%"))
        if state:
            query = query.filter(MarketPrice.state.ilike(f"%{state}%"))
        if district:
            query = query.filter(MarketPrice.district.ilike(f"%{district}%"))
        return query.order_by(MarketPrice.reporting_date.desc()).limit(limit).all()

    @staticmethod
    def get_crop_summary(db: Session, crop_name: str) -> Dict[str, Any]:
        records = db.query(MarketPrice).filter(MarketPrice.crop_name.ilike(f"%{crop_name}%")).all()
        if not records:
            return {
                "crop_name": crop_name,
                "record_count": 0,
                "avg_modal_price": 0.0,
                "min_price": 0.0,
                "max_price": 0.0,
                "markets": []
            }

        modal_prices = [r.modal_price for r in records]
        min_prices = [r.min_price for r in records]
        max_prices = [r.max_price for r in records]

        return {
            "crop_name": crop_name,
            "record_count": len(records),
            "avg_modal_price": round(sum(modal_prices) / len(modal_prices), 2),
            "min_price": min(min_prices),
            "max_price": max(max_prices),
            "markets": [
                {
                    "market_name": r.market_name,
                    "district": r.district,
                    "state": r.state,
                    "modal_price": r.modal_price,
                    "min_price": r.min_price,
                    "max_price": r.max_price,
                    "date": r.reporting_date,
                    "source": r.source,
                    "is_demo_data": r.is_demo_data
                }
                for r in records[:10]
            ]
        }

    @staticmethod
    def compute_market_recommendation(
        db: Session,
        req: MarketRecommendationRequest
    ) -> MarketRecommendationResponse:
        # Location-scoped genuine recommendation when state/district/market_name are provided
        has_loc_scope = bool(
            (req.state and req.state.strip())
            or (req.district and req.district.strip())
            or (req.market_name and req.market_name.strip())
        )

        distance = req.estimated_distance_km or 40.0
        rate = req.transport_rate_per_km_quintal or 2.5
        other_costs = req.other_costs if req.other_costs is not None else 400.0

        if has_loc_scope:
            from app.services.market_location_service import get_market_intelligence_for_location

            intel = get_market_intelligence_for_location(
                db,
                crop_name=req.crop_name,
                state=req.state,
                district=req.district,
                market_name=req.market_name,
            )
            pool = intel.get("records") or []
            if not pool:
                raise HTTPException(
                    status_code=404,
                    detail=intel.get("message")
                    or f"No verified price records exist for {req.crop_name} at the selected location.",
                )

            sorted_pool = sorted(pool, key=lambda r: float(r.get("modal_price") or 0.0), reverse=True)
            best = sorted_pool[0]
            base_price = float(best["modal_price"])
            best_market_name = f"{best['market_name']} ({best['district']}, {best['state']})"
            transport_cost = round(distance * rate * req.quantity, 2)
            gross_amount = round(base_price * req.quantity, 2)
            net_amount = round(gross_amount - transport_cost - other_costs, 2)

            comparison = []
            for r in sorted_pool[:5]:
                m_gross = round(float(r["modal_price"]) * req.quantity, 2)
                m_transport = round(distance * rate * req.quantity, 2)
                m_net = round(m_gross - m_transport - other_costs, 2)
                comparison.append({
                    "market_name": r["market_name"],
                    "location": f"{r['district']}, {r['state']}",
                    "modal_price": r["modal_price"],
                    "gross_amount": m_gross,
                    "transport_cost": m_transport,
                    "estimated_net": m_net,
                    "reporting_date": r.get("reporting_date"),
                    "source": r.get("source"),
                    "is_demo_data": False,
                })

            rationale = (
                f"Based on verified records for your selected location, {best_market_name} reports a modal price "
                f"of ₹{base_price:,.2f} per {req.unit} (reported {best.get('reporting_date')}). "
                f"With {distance} km transit (₹{transport_cost:,.2f}) and handling costs (₹{other_costs:,.2f}), "
                f"the projected net return is ₹{net_amount:,.2f} for {req.quantity} {req.unit}."
            )
            disclaimer = (
                "NOTICE: Net estimates are calculated strictly from retrieved market records. "
                "Actual mandi rates fluctuate with daily arrival volumes, grading quality, and commission."
            )
            return MarketRecommendationResponse(
                crop_name=req.crop_name,
                quantity=req.quantity,
                unit=req.unit,
                recommended_market=best_market_name,
                reported_modal_price=base_price,
                gross_amount=gross_amount,
                estimated_transport_cost=transport_cost,
                other_costs=other_costs,
                estimated_net_amount=net_amount,
                comparison_markets=comparison,
                rationale=rationale,
                disclaimer=disclaimer,
            )

        # Legacy un-scoped recommendation behavior (preserved for backward compatibility)
        records = db.query(MarketPrice).filter(
            MarketPrice.crop_name.ilike(f"%{req.crop_name}%"),
            MarketPrice.is_demo_data == False,  # noqa: E712
        ).order_by(MarketPrice.modal_price.desc()).all()

        if not records:
            raise HTTPException(
                status_code=404,
                detail=f"No verified market price records found for {req.crop_name}.",
            )

        best_record = records[0]
        base_price = best_record.modal_price
        best_market_name = f"{best_record.market_name} ({best_record.district}, {best_record.state})"

        transport_cost = round(distance * rate * req.quantity, 2)
        gross_amount = round(base_price * req.quantity, 2)
        net_amount = round(gross_amount - transport_cost - other_costs, 2)

        comparison = []
        for r in records[:5]:
            m_transport = round((distance + (10 if r.market_name != best_market_name else 0)) * rate * req.quantity, 2)
            m_gross = round(r.modal_price * req.quantity, 2)
            m_net = round(m_gross - m_transport - other_costs, 2)
            comparison.append({
                "market_name": r.market_name,
                "location": f"{r.district}, {r.state}",
                "modal_price": r.modal_price,
                "gross_amount": m_gross,
                "transport_cost": m_transport,
                "estimated_net": m_net,
                "reporting_date": r.reporting_date,
                "source": r.source,
                "is_demo_data": r.is_demo_data
            })

        rationale = (
            f"Based on reported modal prices, {best_market_name} offers the highest current valuation "
            f"at ₹{base_price:,.2f} per {req.unit}. Taking into account {distance} km estimated transit "
            f"(₹{transport_cost:,.2f}) and handling costs (₹{other_costs:,.2f}), the projected net return "
            f"is ₹{net_amount:,.2f} for your {req.quantity} {req.unit} lot."
        )

        disclaimer = (
            "NOTICE: Net estimates are calculated from reported historical/mandated market prices. "
            "Actual mandi rates fluctuate with daily arrival volumes, grading quality, and commission. "
            "AgriConnect does not guarantee fixed spot prices at third-party APMCs."
        )

        return MarketRecommendationResponse(
            crop_name=req.crop_name,
            quantity=req.quantity,
            unit=req.unit,
            recommended_market=best_market_name,
            reported_modal_price=base_price,
            gross_amount=gross_amount,
            estimated_transport_cost=transport_cost,
            other_costs=other_costs,
            estimated_net_amount=net_amount,
            comparison_markets=comparison,
            rationale=rationale,
            disclaimer=disclaimer
        )

    @staticmethod
    def import_from_csv(db: Session, csv_content: str, source_label: str = "CSV Import") -> int:
        reader = csv.DictReader(io.StringIO(csv_content))
        count = 0
        for row in reader:
            try:
                mp = MarketPrice(
                    crop_name=row.get("crop_name", "Tomato").strip(),
                    state=row.get("state", "Karnataka").strip(),
                    district=row.get("district", "Kolar").strip(),
                    market_name=row.get("market_name", "Kolar APMC").strip(),
                    min_price=float(row.get("min_price", 1800)),
                    max_price=float(row.get("max_price", 2600)),
                    modal_price=float(row.get("modal_price", 2200)),
                    unit=row.get("unit", "Quintal").strip(),
                    reporting_date=row.get("reporting_date", datetime.now().strftime("%Y-%m-%d")),
                    source=source_label,
                    is_demo_data=False,
                    imported_at=datetime.now(timezone.utc)
                )
                db.add(mp)
                count += 1
            except Exception:
                continue
        db.commit()
        return count
