from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.core.permissions import get_current_user
from app.models.models import User
from app.services.export_service import ExportService

router = APIRouter(prefix="/export", tags=["Farmer Data Privacy & Portability"])

@router.get("/farmer/json")
def export_farmer_json(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    data = ExportService.export_farmer_json(db=db, farmer_id=current_user.id)
    return data

@router.get("/farmer/csv")
def export_farmer_csv(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    csv_data = ExportService.export_farmer_csv(db=db, farmer_id=current_user.id)
    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=farmer_data_{current_user.id}.csv"}
    )
