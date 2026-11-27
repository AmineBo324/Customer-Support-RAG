from datetime import datetime

from sqlalchemy.orm import Session

from app.db.database import SessionLocal
from app.db.models import Conversation, ConversationMessage


_UNSET = object()


class ConversationStore:

    # ============================================================
    # GET OR CREATE CONVERSATION
    # ============================================================

    def get_or_create(
        self,
        conversation_id: str,
        customer_id: int,
    ) -> Conversation:

        db: Session = SessionLocal()

        try:
            conversation = (
                db.query(Conversation)
                .filter(
                    Conversation.conversation_id == conversation_id,
                    Conversation.customer_id == customer_id,
                )
                .first()
            )

            if conversation:
                return conversation

            conversation = Conversation(
                conversation_id=conversation_id,
                customer_id=customer_id,
                status="active",
            )

            db.add(conversation)
            db.commit()
            db.refresh(conversation)

            return conversation

        finally:
            db.close()

    # ============================================================
    # ADD MESSAGE
    # ============================================================

    def add_message(
        self,
        conversation_id: str,
        role: str,
        content: str,
        customer_id: int,
    ) -> None:

        db: Session = SessionLocal()

        try:
            conversation = (
                db.query(Conversation)
                .filter(
                    Conversation.conversation_id == conversation_id,
                    Conversation.customer_id == customer_id,
                )
                .first()
            )

            if not conversation:
                conversation = Conversation(
                    conversation_id=conversation_id,
                    customer_id=customer_id,
                    status="active",
                )

                db.add(conversation)
                db.flush()

            message = ConversationMessage(
                conversation_id=conversation.id,
                role=role,
                content=content,
            )

            db.add(message)

            conversation.updated_at = datetime.utcnow()

            db.commit()

        finally:
            db.close()

    # ============================================================
    # UPDATE CONVERSATION STATE
    # ============================================================

    def update_state(
        self,
        conversation_id: str,
        customer_id: int,
        intent: str | None = None,
        order_id: int | None = None,
        waiting_for=_UNSET,
        status: str | None = None,
        ticket_subject: str | None = None,
        ticket_description: str | None = None,
        ticket_priority: str | None = None,
    ) -> None:

        db: Session = SessionLocal()

        try:
            conversation = (
                db.query(Conversation)
                .filter(
                    Conversation.conversation_id == conversation_id,
                    Conversation.customer_id == customer_id,
                )
                .first()
            )

            if not conversation:
                conversation = Conversation(
                    conversation_id=conversation_id,
                    customer_id=customer_id,
                    status=status or "active",
                )

                db.add(conversation)
                db.flush()

            # ----------------------------------------------------
            # Standard conversation state
            # ----------------------------------------------------

            if intent is not None:
                conversation.intent = intent

            if order_id is not None:
                conversation.order_id = order_id

            # ----------------------------------------------------
            # waiting_for
            #
            # Unlike the old implementation, this allows us to
            # explicitly clear the value with:
            #
            # waiting_for=None
            # ----------------------------------------------------

            if waiting_for is not _UNSET:
                conversation.waiting_for = waiting_for

            if status is not None:
                conversation.status = status

            # ----------------------------------------------------
            # Support ticket state
            # ----------------------------------------------------

            if ticket_subject is not None:
                conversation.ticket_subject = ticket_subject

            if ticket_description is not None:
                conversation.ticket_description = ticket_description

            if ticket_priority is not None:
                conversation.ticket_priority = ticket_priority

            # ----------------------------------------------------
            # Update timestamp
            # ----------------------------------------------------

            conversation.updated_at = datetime.utcnow()

            db.commit()

        finally:
            db.close()

    # ============================================================
    # GET CONVERSATION STATE
    # ============================================================

    def get_state(
        self,
        conversation_id: str,
        customer_id: int,
    ):

        db: Session = SessionLocal()

        try:
            conversation = (
                db.query(Conversation)
                .filter(
                    Conversation.conversation_id == conversation_id,
                    Conversation.customer_id == customer_id,
                )
                .first()
            )

            if not conversation:
                return None

            return {
                "intent": conversation.intent,
                "order_id": conversation.order_id,
                "waiting_for": conversation.waiting_for,
                "ticket_subject": conversation.ticket_subject,
                "ticket_description": conversation.ticket_description,
                "ticket_priority": conversation.ticket_priority,
                "status": conversation.status,
            }

        finally:
            db.close()

    # ============================================================
    # GET MESSAGE HISTORY
    # ============================================================

    def get_messages(
        self,
        conversation_id: str,
        customer_id: int,
    ):

        db: Session = SessionLocal()

        try:
            conversation = (
                db.query(Conversation)
                .filter(
                    Conversation.conversation_id == conversation_id,
                    Conversation.customer_id == customer_id,
                )
                .first()
            )

            if not conversation:
                return []

            messages = (
                db.query(ConversationMessage)
                .filter(
                    ConversationMessage.conversation_id
                    == conversation.id
                )
                .order_by(
                    ConversationMessage.created_at.asc(),
                    ConversationMessage.id.asc(),
                )
                .all()
            )

            return [
                {
                    "role": message.role,
                    "content": message.content,
                }
                for message in messages
            ]

        finally:
            db.close()

    # ============================================================
    # CLEAR CONVERSATION
    # ============================================================

    def clear(
        self,
        conversation_id: str,
        customer_id: int,
    ) -> bool:

        db: Session = SessionLocal()

        try:
            conversation = (
                db.query(Conversation)
                .filter(
                    Conversation.conversation_id == conversation_id,
                    Conversation.customer_id == customer_id,
                )
                .first()
            )

            if not conversation:
                return False

            db.delete(conversation)
            db.commit()

            return True

        finally:
            db.close()
