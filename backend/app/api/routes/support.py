import uuid
from typing import List
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.core.permissions import get_current_user
from app.models.models import User, SupportTicket, Notification
from app.schemas.schemas import SupportTicketCreate, SupportTicketResolveRequest, SupportTicketResponse

router = APIRouter(prefix="/support", tags=["Support & Dispute Grievance Redressal"])

@router.get("/tickets", response_model=List[SupportTicketResponse])
def get_user_tickets(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role == "ADMIN":
        return db.query(SupportTicket).order_by(SupportTicket.created_at.desc()).all()
    return db.query(SupportTicket).filter(SupportTicket.user_id == current_user.id).order_by(SupportTicket.created_at.desc()).all()

@router.post("/tickets", response_model=SupportTicketResponse)
def create_support_ticket(
    payload: SupportTicketCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    ticket_no = f"TKT-{uuid.uuid4().hex[:8].upper()}"
    ticket = SupportTicket(
        user_id=current_user.id,
        transaction_id=payload.transaction_id,
        ticket_number=ticket_no,
        category=payload.category,
        subject=payload.subject,
        description=payload.description,
        evidence_photo_url=payload.evidence_photo_url,
        priority=payload.priority or "HIGH",
        status="OPEN"
    )
    db.add(ticket)

    # Acknowledge user
    notif = Notification(
        user_id=current_user.id,
        title=f"Support Ticket #{ticket_no} Created",
        message=f"Your grievance on '{payload.subject}' has been logged. Our grievance officer will review within 24 hours.",
        notification_type="DISPUTE",
        link="/support"
    )
    db.add(notif)
    db.commit()
    db.refresh(ticket)
    return ticket

@router.post("/tickets/{ticket_id}/resolve", response_model=SupportTicketResponse)
def resolve_ticket(
    ticket_id: int,
    payload: SupportTicketResolveRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "ADMIN":
        raise HTTPException(status_code=403, detail="Only administrators can resolve support tickets")

    ticket = db.query(SupportTicket).filter(SupportTicket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    ticket.status = payload.status
    ticket.admin_resolution = payload.admin_resolution
    ticket.updated_at = datetime.now(timezone.utc)

    # Notify creator
    notif = Notification(
        user_id=ticket.user_id,
        title=f"Ticket #{ticket.ticket_number} Updated: {payload.status}",
        message=f"Resolution: {payload.admin_resolution}",
        notification_type="DISPUTE",
        link="/support"
    )
    db.add(notif)
    db.commit()
    db.refresh(ticket)
    return ticket
