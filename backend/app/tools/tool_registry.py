from app.tools.order_tools import (
    get_order,
    track_shipment,
    calculate_refund,
    list_my_orders,
    check_return_eligibility,
    request_return,
    cancel_order,

)

from app.tools.ticket_tools import (
    create_ticket,
    get_ticket,
    list_my_tickets,
)

from app.services.knowledge_base import KnowledgeBase


class ToolRegistry:

    def __init__(
        self,
        knowledge_base: KnowledgeBase,
    ):
        self.knowledge_base = knowledge_base

        self.tools = {
            "get_order": self.get_order,
            "list_my_orders": self.list_my_orders,
            "track_shipment": self.track_shipment,
            "calculate_refund": self.calculate_refund,
            "search_knowledge_base": self.search_knowledge_base,
            "cancel_order": self.cancel_order,
            "create_ticket": self.create_ticket,
            "get_ticket": self.get_ticket,
            "list_my_tickets": self.list_my_tickets,
            "check_return_eligibility": self.check_return_eligibility,
            "request_return": self.request_return,
        }

    def execute(
        self,
        tool_name: str,
        arguments: dict,
        customer_id: int | None = None,
    ):

        if tool_name not in self.tools:
            return {
                "success": False,
                "error": f"Unknown tool: {tool_name}",
            }

        try:

            customer_tools = {
                "get_order",
                "list_my_orders",
                "track_shipment",
                "calculate_refund",
                "request_return",
                "create_ticket",
                "get_ticket",
                "list_my_tickets",
                "check_return_eligibility",
                "cancel_order",
            }

            if tool_name in customer_tools:

                if customer_id is None:
                    return {
                        "success": False,
                        "error": (
                            "Authentication required "
                            "for this tool."
                        ),
                    }

                arguments = {
                    **arguments,
                    "customer_id": customer_id,
                }

            return self.tools[tool_name](**arguments)

        except Exception as exc:

            return {
                "success": False,
                "error": str(exc),
            }

    def get_order(
        self,
        order_id: int,
        customer_id: int,
    ):

        from app.db.database import SessionLocal

        db = SessionLocal()

        try:
            return get_order(
                db=db,
                order_id=order_id,
                customer_id=customer_id,
            )
        finally:
            db.close()

    def list_my_orders(self, customer_id: int):
        from app.db.database import SessionLocal

        db = SessionLocal()

        try:
            return list_my_orders(
                db=db,
                customer_id=customer_id,
            )
        finally:
            db.close()

    def track_shipment(
        self,
        order_id: int,
        customer_id: int,
    ):

        from app.db.database import SessionLocal

        db = SessionLocal()

        try:
            return track_shipment(
                db=db,
                order_id=order_id,
                customer_id=customer_id,
            )
        finally:
            db.close()


    def cancel_order(self, order_id: int, customer_id: int):
        from app.db.database import SessionLocal
        db = SessionLocal()

        try:
            return cancel_order(
                db=db,
                order_id=order_id,
                customer_id=customer_id,
            )
        finally:
            db.close()

    def check_return_eligibility(
    self,
    order_id: int,
    customer_id: int,
):
        from app.db.database import SessionLocal

        db = SessionLocal()

        try:
            return check_return_eligibility(
                db=db,
                order_id=order_id,
                customer_id=customer_id,
            )
        finally:
            db.close()

    def request_return(
    self,
    order_id: int,
    customer_id: int,
):
        from app.db.database import SessionLocal

        db = SessionLocal()

        try:
            return request_return(
                db=db,
                order_id=order_id,
                customer_id=customer_id,
            )
        finally:
            db.close()

    def calculate_refund(
        self,
        order_id: int,
        customer_id: int,
    ):

        from app.db.database import SessionLocal

        db = SessionLocal()

        try:
            return calculate_refund(
                db=db,
                order_id=order_id,
                customer_id=customer_id,
            )
        finally:
            db.close()

    def search_knowledge_base(
        self,
        query: str,
        category: str | None = None,
    ):

        results = self.knowledge_base.search(
            query=query,
            top_k=5,
            category=category,
        )

        return {
            "success": True,
            "results": results,
        }

    def create_ticket(
        self,
        subject: str,
        description: str,
        customer_id: int,
        order_id: int | None = None,
        priority: str = "normal",
    ):

        from app.db.database import SessionLocal

        db = SessionLocal()

        try:
            return create_ticket(
                db=db,
                customer_id=customer_id,
                subject=subject,
                description=description,
                order_id=order_id,
                priority=priority,
            )
        finally:
            db.close()

    def get_ticket(
        self,
        ticket_id: int,
        customer_id: int,
    ):

        from app.db.database import SessionLocal

        db = SessionLocal()

        try:
            return get_ticket(
                db=db,
                ticket_id=ticket_id,
                customer_id=customer_id,
            )
        finally:
            db.close()

    def list_my_tickets(
        self,
        customer_id: int,
    ):

        from app.db.database import SessionLocal

        db = SessionLocal()

        try:
            return list_my_tickets(
                db=db,
                customer_id=customer_id,
            )
        finally:
            db.close()