from sqlalchemy.orm import Session

from app.db.models import SupportTicket


def create_ticket(
    db: Session,
    customer_id: int,
    subject: str,
    description: str,
    order_id: int | None = None,
    priority: str = "normal",
):
    """
    Create a support ticket for the authenticated customer.
    """

    ticket = SupportTicket(
        customer_id=customer_id,
        order_id=order_id,
        subject=subject,
        description=description,
        status="open",
        priority=priority,
    )

    db.add(ticket)
    db.commit()
    db.refresh(ticket)

    return {
        "success": True,
        "ticket": {
            "id": ticket.id,
            "customer_id": ticket.customer_id,
            "order_id": ticket.order_id,
            "subject": ticket.subject,
            "description": ticket.description,
            "status": ticket.status,
            "priority": ticket.priority,
            "created_at": ticket.created_at,
        },
    }


def get_ticket(
    db: Session,
    ticket_id: int,
    customer_id: int,
):
    """
    Get a ticket only if it belongs to the authenticated customer.
    """

    ticket = (
        db.query(SupportTicket)
        .filter(
            SupportTicket.id == ticket_id,
            SupportTicket.customer_id == customer_id,
        )
        .first()
    )

    if not ticket:
        return {
            "success": False,
            "found": False,
            "message": "Support ticket not found.",
        }

    return {
        "success": True,
        "found": True,
        "ticket": {
            "id": ticket.id,
            "customer_id": ticket.customer_id,
            "order_id": ticket.order_id,
            "subject": ticket.subject,
            "description": ticket.description,
            "status": ticket.status,
            "priority": ticket.priority,
            "created_at": ticket.created_at,
            "updated_at": ticket.updated_at,
        },
    }


def list_my_tickets(
    db: Session,
    customer_id: int,
):
    """
    Return only tickets belonging to the authenticated customer.
    """

    tickets = (
        db.query(SupportTicket)
        .filter(
            SupportTicket.customer_id == customer_id
        )
        .order_by(
            SupportTicket.created_at.desc()
        )
        .all()
    )

    return {
        "success": True,
        "tickets": [
            {
                "id": ticket.id,
                "order_id": ticket.order_id,
                "subject": ticket.subject,
                "description": ticket.description,
                "status": ticket.status,
                "priority": ticket.priority,
                "created_at": ticket.created_at,
                "updated_at": ticket.updated_at,
            }
            for ticket in tickets
        ],
    }