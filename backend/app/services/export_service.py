import csv
import io
import json
from fastapi import HTTPException
from sqlalchemy.orm import Session
from app.models.models import User, CropListing, Bid, Transaction, RewardsLedger, FarmerProfile

class ExportService:
    @staticmethod
    def export_farmer_json(db: Session, farmer_id: int) -> dict:
        user = db.query(User).filter(User.id == farmer_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="Farmer not found")

        listings = db.query(CropListing).filter(CropListing.farmer_id == farmer_id).all()
        transactions = db.query(Transaction).filter(Transaction.farmer_id == farmer_id).all()
        rewards = db.query(RewardsLedger).filter(RewardsLedger.farmer_id == farmer_id).all()

        return {
            "platform": "AgriConnect AI",
            "export_type": "Personal Farmer Data Export (Portability Compliance)",
            "farmer_profile": {
                "name": user.name,
                "mobile": user.mobile,
                "email": user.email,
                "location": user.location,
                "preferred_language": user.preferred_language,
                "farm_size_acres": user.farmer_profile.farm_size_acres if user.farmer_profile else None,
                "primary_crops": user.farmer_profile.primary_crops if user.farmer_profile else None,
                "joined_at": str(user.created_at)
            },
            "listings_history": [
                {
                    "crop_name": l.crop_name,
                    "category": l.category,
                    "quantity": l.quantity,
                    "unit": l.unit,
                    "expected_price": l.expected_price,
                    "minimum_price": l.minimum_price,
                    "harvest_date": l.harvest_date,
                    "status": l.status,
                    "created_at": str(l.created_at)
                }
                for l in listings
            ],
            "sales_transactions": [
                {
                    "receipt_number": t.receipt_number,
                    "quantity": t.quantity,
                    "agreed_price": t.agreed_price,
                    "total_amount": t.total_amount,
                    "payment_status": t.payment_status,
                    "transaction_status": t.transaction_status,
                    "date": str(t.created_at)
                }
                for t in transactions
            ],
            "reward_points_ledger": [
                {
                    "activity": r.activity_type,
                    "points": r.points,
                    "description": r.description,
                    "date": str(r.created_at)
                }
                for r in rewards
            ]
        }

    @staticmethod
    def export_farmer_csv(db: Session, farmer_id: int) -> str:
        transactions = db.query(Transaction).filter(Transaction.farmer_id == farmer_id).all()
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["Receipt Number", "Quantity", "Agreed Price per Unit", "Total Amount (INR)", "Payment Status", "Status", "Date"])

        for t in transactions:
            writer.writerow([
                t.receipt_number,
                t.quantity,
                t.agreed_price,
                t.total_amount,
                t.payment_status,
                t.transaction_status,
                str(t.created_at)
            ])
        return output.getvalue()
