from datetime import timedelta

from sqlalchemy.orm import Session

from app.db.models import Order
from datetime import datetime

def get_order(
    db: Session,
    order_id: int,
    customer_id: int,
):
    """
    Retrieve an order belonging to the authenticated customer.

    Customer ownership is enforced directly in the database query.
    """

    order = (
        db.query(Order)
        .filter(
            Order.id == order_id,
            Order.customer_id == customer_id,
        )
        .first()
    )

    if order is None:
        return {
            "found": False,
            "message": f"Order #{order_id} was not found.",
        }

    return {
        "found": True,
        "order": {
            "order_id": order.id,
            "customer_id": order.customer_id,
            "product_name": order.product_name,
            "amount": order.amount,
            "status": order.status,
            "shipping_status": order.shipping_status,
            "tracking_number": order.tracking_number,

            "order_date": (
                order.order_date.isoformat()
                if order.order_date
                else None
            ),

            "delivery_date": (
                order.delivery_date.isoformat()
                if order.delivery_date
                else None
            ),

            "damage_reported_at": (
                order.damage_reported_at.isoformat()
                if order.damage_reported_at
                else None
            ),

            "return_requested_at": (
                order.return_requested_at.isoformat()
                if order.return_requested_at
                else None
            ),

            "return_received_at": (
                order.return_received_at.isoformat()
                if order.return_received_at
                else None
            ),

            "inspection_status": order.inspection_status,
        },
    }


def track_shipment(
    db: Session,
    order_id: int,
    customer_id: int,
):
    """
    Track an order belonging to the authenticated customer.
    """

    order = (
        db.query(Order)
        .filter(
            Order.id == order_id,
            Order.customer_id == customer_id,
        )
        .first()
    )

    if order is None:
        return {
            "found": False,
            "message": f"Order #{order_id} was not found.",
        }

    if not order.tracking_number:
        return {
            "found": True,
            "order_id": order.id,
            "shipping_status": order.shipping_status,
            "tracking_number": None,
            "message": "No tracking number is available yet.",
        }

    return {
        "found": True,
        "order_id": order.id,
        "shipping_status": order.shipping_status,
        "tracking_number": order.tracking_number,
    }


def check_refund_eligibility(
    db: Session,
    order_id: int,
    customer_id: int,
):
    """
    Deterministically evaluate refund eligibility.

    The LLM does NOT decide whether the order is eligible.

    The order must also belong to the authenticated customer.
    """

    order = (
        db.query(Order)
        .filter(
            Order.id == order_id,
            Order.customer_id == customer_id,
        )
        .first()
    )

    if order is None:
        return {
            "found": False,
            "eligible": False,
            "status": "order_not_found",
            "message": f"Order #{order_id} was not found.",
        }

    # ---------------------------------------------------------
    # 1. Delivery date
    # ---------------------------------------------------------

    if not order.delivery_date:
        return {
            "found": True,
            "eligible": False,
            "status": "missing_information",
            "missing": ["delivery_date"],
            "message": "The delivery date is not available.",
        }

    # ---------------------------------------------------------
    # 2. Damage reported date
    # ---------------------------------------------------------

    if not order.damage_reported_at:
        return {
            "found": True,
            "eligible": False,
            "status": "missing_information",
            "missing": ["damage_reported_at"],
            "message": "The damage report date is not available.",
        }

    # ---------------------------------------------------------
    # 3. Damaged-on-arrival reporting deadline
    #
    # ShopAI policy:
    # Damage must be reported within 7 days of delivery.
    # ---------------------------------------------------------

    damage_deadline = (
        order.delivery_date + timedelta(days=7)
    )

    if order.damage_reported_at > damage_deadline:
        return {
            "found": True,
            "eligible": False,
            "status": "deadline_exceeded",
            "message": (
                "The damage was reported more than "
                "7 days after delivery."
            ),
            "delivery_date": (
                order.delivery_date.isoformat()
            ),
            "damage_reported_at": (
                order.damage_reported_at.isoformat()
            ),
            "deadline": damage_deadline.isoformat(),
        }

    # ---------------------------------------------------------
    # 4. Return must have been requested
    # ---------------------------------------------------------

    if not order.return_requested_at:
        return {
            "found": True,
            "eligible": False,
            "status": "return_not_requested",
            "missing": ["return_requested_at"],
            "message": (
                "The return has not been requested yet."
            ),
        }

    # ---------------------------------------------------------
    # 5. Product must have been received by ShopAI
    # ---------------------------------------------------------

    if not order.return_received_at:
        return {
            "found": True,
            "eligible": False,
            "status": "return_not_received",
            "missing": ["return_received_at"],
            "message": (
                "The returned product has not yet "
                "been received by ShopAI."
            ),
        }

    # ---------------------------------------------------------
    # 6. Product must have been inspected
    # ---------------------------------------------------------

    if not order.inspection_status:
        return {
            "found": True,
            "eligible": False,
            "status": "inspection_pending",
            "missing": ["inspection_status"],
            "message": (
                "The returned product has not yet "
                "been inspected."
            ),
        }

    # ---------------------------------------------------------
    # 7. Inspection result
    # ---------------------------------------------------------

    inspection_status = (
        order.inspection_status.lower()
    )

    if inspection_status != "approved":
        return {
            "found": True,
            "eligible": False,
            "status": "inspection_failed",
            "inspection_status": order.inspection_status,
            "message": (
                "The returned product did not pass "
                "the required inspection."
            ),
        }

    # ---------------------------------------------------------
    # All conditions satisfied
    # ---------------------------------------------------------

    return {
        "found": True,
        "eligible": True,
        "status": "eligible",
        "message": (
            "The order satisfies the available "
            "refund eligibility conditions."
        ),
    }


def calculate_refund(
    db: Session,
    order_id: int,
    customer_id: int,
):
    """
    Calculate the refund amount.

    Eligibility is determined by the backend,
    not by the LLM.

    The order must belong to the authenticated customer.

    This function calculates the refund only.
    It does NOT issue or process the refund.
    """

    order = (
        db.query(Order)
        .filter(
            Order.id == order_id,
            Order.customer_id == customer_id,
        )
        .first()
    )

    if order is None:
        return {
            "found": False,
            "eligible": False,
            "status": "order_not_found",
            "message": f"Order #{order_id} was not found.",
        }

    eligibility = check_refund_eligibility(
        db=db,
        order_id=order_id,
        customer_id=customer_id,
    )

    if not eligibility["eligible"]:
        return {
            "found": True,
            "order_id": order.id,
            "eligible": False,
            "status": eligibility["status"],
            "refund_percentage": 0.0,
            "refund_amount": 0.0,
            "currency": "USD",
            "message": eligibility["message"],
        }

    refund_amount = round(order.amount, 2)

    return {
        "found": True,
        "order_id": order.id,
        "eligible": True,
        "original_amount": order.amount,
        "refund_percentage": 100.0,
        "refund_amount": refund_amount,
        "currency": "USD",
        "message": (
            "The order is eligible for a full refund."
        ),
    }

def check_return_eligibility(
    db: Session,
    order_id: int,
    customer_id: int,
):
    order = (
        db.query(Order)
        .filter(
            Order.id == order_id,
            Order.customer_id == customer_id,
        )
        .first()
    )

    if not order:
        return {
            "success": False,
            "found": False,
            "message": "Order not found.",
        }

    if not order.delivery_date:
        return {
            "success": True,
            "eligible": False,
            "reason": "The order has not been delivered yet.",
        }

    today = datetime.utcnow()

    return_deadline = order.delivery_date + timedelta(days=30)

    if today > return_deadline:
        return {
            "success": True,
            "eligible": False,
            "reason": "The 30-day return period has expired.",
            "return_deadline": return_deadline,
        }

    if order.return_requested_at:
        return {
            "success": True,
            "eligible": False,
            "reason": "A return has already been requested for this order.",
        }

    return {
        "success": True,
        "eligible": True,
        "reason": "The order is within the 30-day return period.",
        "return_deadline": return_deadline,
    }

def list_my_orders(
    db: Session,
    customer_id: int,
):
    orders = (
        db.query(Order)
        .filter(Order.customer_id == customer_id)
        .order_by(Order.order_date.desc())
        .all()
    )

    return {
        "success": True,
        "orders": [
            {
                "id": order.id,
                "product_name": order.product_name,
                "amount": float(order.amount),
                "status": order.status,
                "shipping_status": order.shipping_status,
                "tracking_number": order.tracking_number,
                "order_date": order.order_date,
                "delivery_date": order.delivery_date,
            }
            for order in orders
        ],
    }

def request_return(
    db: Session,
    order_id: int,
    customer_id: int,
):
    order = (
        db.query(Order)
        .filter(
            Order.id == order_id,
            Order.customer_id == customer_id,
        )
        .first()
    )

    if not order:
        return {
            "success": False,
            "found": False,
            "message": "Order not found.",
        }

    if not order.delivery_date:
        return {
            "success": True,
            "requested": False,
            "message": "The order has not been delivered yet.",
        }

    today = datetime.utcnow()
    return_deadline = order.delivery_date + timedelta(days=30)

    if today > return_deadline:
        return {
            "success": True,
            "requested": False,
            "message": "The 30-day return period has expired.",
            "return_deadline": return_deadline,
        }

    if order.return_requested_at:
        return {
            "success": True,
            "requested": False,
            "message": "A return has already been requested for this order.",
            "return_requested_at": order.return_requested_at,
        }

    order.return_requested_at = today

    db.commit()
    db.refresh(order)

    return {
        "success": True,
        "requested": True,
        "order_id": order.id,
        "return_requested_at": order.return_requested_at,
        "message": "Return request created successfully.",
    }

from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.db.models import Order


def cancel_order(
    db: Session,
    order_id: int,
    customer_id: int,
):
    order = (
        db.query(Order)
        .filter(
            Order.id == order_id,
            Order.customer_id == customer_id,
        )
        .first()
    )

    if not order:
        return {
            "success": False,
            "found": False,
            "message": "Order not found.",
        }

    if order.status == "cancelled":
        return {
            "success": True,
            "cancelled": False,
            "already_cancelled": True,
            "message": "This order has already been cancelled.",
        }

    if order.shipping_status == "delivered" or order.status == "delivered":
        return {
            "success": True,
            "cancelled": False,
            "reason": "The order has already been delivered and cannot be cancelled.",
        }

    if order.return_requested_at:
        return {
            "success": True,
            "cancelled": False,
            "reason": "A return has already been requested for this order.",
        }

    order.status = "cancelled"
    order.shipping_status = "cancelled"

    db.commit()
    db.refresh(order)

    return {
        "success": True,
        "cancelled": True,
        "order_id": order.id,
        "product_name": order.product_name,
        "message": "Order cancelled successfully.",
    }