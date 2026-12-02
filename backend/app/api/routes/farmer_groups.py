from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.core.permissions import get_current_user
from app.models.models import User, FarmerGroup, GroupMember, GroupContribution
from app.schemas.schemas import (
    FarmerGroupCreate, FarmerGroupResponse,
    GroupContributionCreate, GroupContributionResponse
)
from app.services.group_service import GroupSellingService

router = APIRouter(prefix="/farmer-groups", tags=["Farmer Groups & Collective Selling"])

@router.get("", response_model=List[FarmerGroupResponse])
def get_all_farmer_groups(db: Session = Depends(get_db)):
    groups = db.query(FarmerGroup).all()
    return groups

@router.post("", response_model=FarmerGroupResponse)
def create_farmer_group(
    payload: FarmerGroupCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    group = GroupSellingService.create_group(db=db, leader_id=current_user.id, data=payload.dict())
    return group

@router.post("/{group_id}/join")
def join_farmer_group(
    group_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    member = GroupSellingService.join_group(db=db, group_id=group_id, farmer_id=current_user.id)
    return {"status": "success", "message": f"Successfully joined group #{group_id}"}

@router.post("/{group_id}/contribute", response_model=GroupContributionResponse)
def add_contribution(
    group_id: int,
    payload: GroupContributionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    contrib = GroupSellingService.add_contribution(
        db=db,
        group_id=group_id,
        farmer_id=current_user.id,
        data=payload.dict()
    )
    return contrib

@router.post("/{group_id}/settle", response_model=List[GroupContributionResponse])
def settle_group(
    group_id: int,
    total_realized_revenue: float,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    settled = GroupSellingService.settle_group_revenue(
        db=db,
        group_id=group_id,
        total_realized_revenue=total_realized_revenue
    )
    return settled
