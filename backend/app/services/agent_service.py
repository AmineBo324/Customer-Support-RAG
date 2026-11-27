import json
import re

from app.services.conversation_store import ConversationStore
from app.services.llm_service import LLMService
from app.services.knowledge_base import KnowledgeBase
from app.tools.tool_registry import ToolRegistry
from app.tools.tool_schemas import TOOL_SCHEMAS


class AgentService:

    def __init__(
        self,
        tool_registry: ToolRegistry,
        conversation_store: ConversationStore,
    ):
        self.tool_registry = tool_registry
        self.conversation_store = conversation_store

        self.knowledge_base: KnowledgeBase = (
            tool_registry.knowledge_base
        )

        self.llm = LLMService()

    # ============================================================
    # MAIN AGENT ENTRY POINT
    # ============================================================

    def run(
        self,
        conversation_id: str,
        user_message: str,
        customer_id: int,
    ):

        # --------------------------------------------------------
        # Store user message
        # --------------------------------------------------------

        self.conversation_store.add_message(
            conversation_id,
            "user",
            user_message,
            customer_id,
        )

        # --------------------------------------------------------
        # Get conversation state
        # --------------------------------------------------------

        state = self.conversation_store.get_state(
            conversation_id,
            customer_id,
        )

        if state is None:
            state = {
                "conversation_id": conversation_id,
                "customer_id": customer_id,
                "intent": None,
                "order_id": None,
                "waiting_for": None,
                "ticket_subject": None,
                "ticket_description": None,
                "ticket_priority": None,
                "status": "active",
            }

        # --------------------------------------------------------
        # Extract and validate order ID
        # --------------------------------------------------------
        #
        # If the customer explicitly provides an order number,
        # validate it and make it the current conversation order.
        #
        # If no order number is provided, reuse the order already
        # stored in conversation state. This allows follow-up
        # messages such as:
        #
        #   "Where is order #48292?"
        #   "Is it delayed?"
        #
        # to keep working with order #48292 without asking for it
        # again.
        # --------------------------------------------------------

        explicit_order_id = self._extract_order_id(
            user_message
        )

        if explicit_order_id is not None:

            order_result = self.tool_registry.execute(
                "get_order",
                {
                    "order_id": explicit_order_id,
                },
                customer_id=customer_id,
            )

            # ----------------------------------------------------
            # Order exists and belongs to customer
            # ----------------------------------------------------

            if order_result.get("found", False):

                self.conversation_store.update_state(
                    conversation_id,
                    customer_id,
                    order_id=explicit_order_id,
                )

                state["order_id"] = explicit_order_id

            # ----------------------------------------------------
            # Order does not exist / inaccessible
            # ----------------------------------------------------

            else:

                answer = (
                    f"I couldn't find order #{explicit_order_id} "
                    "in your account. Please check the order "
                    "number and try again."
                )

                self._store_assistant_message(
                    conversation_id,
                    answer,
                    customer_id,
                )

                return {
                    "conversation_id": conversation_id,
                    "answer": answer,
                    "order_id": explicit_order_id,
                    "status": "order_not_found",
                }

        # --------------------------------------------------------
        # Reuse saved order context when no new order was supplied
        # --------------------------------------------------------

        order_id = state.get("order_id")

        # --------------------------------------------------------
        # Detect explicit new intent BEFORE waiting state
        # --------------------------------------------------------

        intent = self._detect_intent(
            user_message
        )

        if intent:

            self.conversation_store.update_state(
                conversation_id,
                customer_id,
                intent=intent,
            )

            state["intent"] = intent

        # --------------------------------------------------------
        # Continue existing conversation state
        # --------------------------------------------------------

        if state.get("waiting_for"):

            return self._continue_conversation(
                conversation_id=conversation_id,
                user_message=user_message,
                state=state,
                customer_id=customer_id,
            )

        # ========================================================
        # REFUND WORKFLOW
        # ========================================================

        if state.get("intent") == "refund":

            if state.get("order_id") is None:

                return self._ask_for_information(
                    conversation_id=conversation_id,
                    customer_id=customer_id,
                    waiting_for="order_id",
                    question=(
                        "Sure. Could you provide your "
                        "ShopAI order number so I can "
                        "check the refund eligibility?"
                    ),
                )

            return self._handle_refund_workflow(
                conversation_id=conversation_id,
                order_id=state["order_id"],
                customer_id=customer_id,
            )

        # ========================================================
        # SHIPPING WORKFLOW
        # ========================================================

        if state.get("intent") == "shipping":

            if state.get("order_id") is None:

                return self._ask_for_information(
                    conversation_id=conversation_id,
                    customer_id=customer_id,
                    waiting_for="order_id",
                    question=(
                        "Sure. Could you provide your "
                        "ShopAI order number so I can "
                        "check the shipping status?"
                    ),
                )

            return self._run_normal_agent(
                conversation_id=conversation_id,
                user_message=user_message,
                customer_id=customer_id,
            )

        # ========================================================
        # RETURN WORKFLOW
        # ========================================================

        if state.get("intent") == "return":

            if state.get("order_id") is None:

                return self._ask_for_information(
                    conversation_id=conversation_id,
                    customer_id=customer_id,
                    waiting_for="order_id",
                    question=(
                        "Sure. Could you provide your "
                        "ShopAI order number so I can check "
                        "whether it is eligible for return?"
                    ),
                )

            return self._handle_return_workflow(
                conversation_id=conversation_id,
                order_id=state["order_id"],
                customer_id=customer_id,
            )

        # ========================================================
        # CANCELLATION WORKFLOW
        # ========================================================

        if state.get("intent") == "cancellation":

            if state.get("order_id") is None:

                return self._ask_for_information(
                    conversation_id=conversation_id,
                    customer_id=customer_id,
                    waiting_for="order_id",
                    question=(
                        "Sure. Could you provide your "
                        "ShopAI order number so I can check "
                        "whether it can be cancelled?"
                    ),
                )

            return self._handle_cancellation_workflow(
                conversation_id=conversation_id,
                order_id=state["order_id"],
                customer_id=customer_id,
            )

        # ========================================================
        # SUPPORT TICKET WORKFLOW
        # ========================================================

        if state.get("intent") == "support_ticket":

            return self._handle_support_ticket(
                conversation_id=conversation_id,
                user_message=user_message,
                order_id=state.get("order_id"),
                customer_id=customer_id,
                state=state,
            )

        # ========================================================
        # POLICY
        # ========================================================

        if state.get("intent") == "policy":

            return self._run_normal_agent(
                conversation_id=conversation_id,
                user_message=user_message,
                customer_id=customer_id,
            )

        # ========================================================
        # DEFAULT AGENTIC RAG FLOW
        # ========================================================

        return self._run_normal_agent(
            conversation_id=conversation_id,
            user_message=user_message,
            customer_id=customer_id,
        )

    # ============================================================
    # INTENT DETECTION
    # ============================================================

    def _detect_intent(
        self,
        message: str,
    ) -> str | None:

        message = message.lower().strip()

        # --------------------------------------------------------
        # POLICY QUESTIONS FIRST
        # --------------------------------------------------------

        policy_keywords = [
            "policy",
            "how long do i have",
            "return period",
            "refund policy",
            "shipping policy",
            "payment policy",
            "faq",
            "do you accept",
            "what is the return period",
            "what's the return period",
            "what are the return rules",
            "what is your return policy",
            "what's your return policy",
            "what is your refund policy",
            "what's your refund policy",
            "what is your shipping policy",
            "what's your shipping policy",
        ]

        if any(
            keyword in message
            for keyword in policy_keywords
        ):
            return "policy"

        # --------------------------------------------------------
        # Refund
        # --------------------------------------------------------

        refund_keywords = [
            "refund",
            "money back",
            "reimbursement",
            "reimburse",
            "return my money",
        ]

        if any(
            keyword in message
            for keyword in refund_keywords
        ):
            return "refund"

        # --------------------------------------------------------
        # Shipping
        # --------------------------------------------------------

        shipping_keywords = [
            "where is my order",
            "where's my order",
            "where is my package",
            "where's my package",
            "track my order",
            "tracking",
            "shipment",
            "hasn't arrived",
            "has not arrived",
            "not arrived",
            "delivery status",
            "where is my delivery",
            "where's my delivery",
        ]

        if any(
            keyword in message
            for keyword in shipping_keywords
        ):
            return "shipping"

        # --------------------------------------------------------
        # Cancellation
        # --------------------------------------------------------

        cancellation_keywords = [
            "cancel my order",
            "cancel order",
            "cancellation",
            "cancel it",
            "i want to cancel",
            "i need to cancel",
            "i'd like to cancel",
            "i would like to cancel",
            "please cancel",
            "cancel this order",
            "stop my order",
        ]

        if any(
            keyword in message
            for keyword in cancellation_keywords
        ):
            return "cancellation"

        # --------------------------------------------------------
        # Return
        # --------------------------------------------------------

        return_keywords = [
            "return my order",
            "return this",
            "return the product",
            "return an item",
            "i want to return",
            "i need to return",
            "i'd like to return",
            "i would like to return",
            "send this back",
            "send it back",
        ]

        if any(
            keyword in message
            for keyword in return_keywords
        ):
            return "return"

        # --------------------------------------------------------
        # Support Ticket
        # --------------------------------------------------------

        ticket_keywords = [
            "contact support",
            "contact customer support",
            "talk to support",
            "speak to support",
            "support ticket",
            "open a ticket",
            "create a ticket",
            "create support ticket",
            "contact customer service",
            "talk to customer service",
            "customer service",
            "complaint",
            "file a complaint",
            "report a problem",
            "report an issue",
            "i have a problem",
            "i have an issue",
            "i need help",
            "problem with my order",
            "issue with my order",
        ]

        if any(
            keyword in message
            for keyword in ticket_keywords
        ):
            return "support_ticket"

        return None

    # ============================================================
    # CONTINUE CONVERSATION
    # ============================================================

    def _continue_conversation(
        self,
        conversation_id: str,
        user_message: str,
        state: dict,
        customer_id: int,
    ):

        waiting_for = state.get(
            "waiting_for"
        )

        # ========================================================
        # WAITING FOR ORDER ID
        # ========================================================

        if waiting_for == "order_id":

            order_id = self._extract_order_id(
                user_message
            )

            if order_id is None:

                return self._ask_for_information(
                    conversation_id=conversation_id,
                    customer_id=customer_id,
                    waiting_for="order_id",
                    question=(
                        "I still need your ShopAI order "
                        "number. For example: #48291."
                    ),
                )

            order_result = self.tool_registry.execute(
                "get_order",
                {
                    "order_id": order_id,
                },
                customer_id=customer_id,
            )

            if not order_result.get(
                "found",
                False,
            ):

                answer = (
                    f"I couldn't find order #{order_id} "
                    "in your account. Please check the "
                    "order number and try again."
                )

                self._store_assistant_message(
                    conversation_id,
                    answer,
                    customer_id,
                )

                self.conversation_store.update_state(
                    conversation_id,
                    customer_id,
                    waiting_for="order_id",
                    status="waiting_for_user",
                )

                return {
                    "conversation_id": conversation_id,
                    "answer": answer,
                    "order_id": order_id,
                    "status": "order_not_found",
                }

            self.conversation_store.update_state(
                conversation_id,
                customer_id,
                order_id=order_id,
                waiting_for="",
                status="active",
            )

            state["order_id"] = order_id
            state["waiting_for"] = ""

            if state.get("intent") == "refund":

                return self._handle_refund_workflow(
                    conversation_id=conversation_id,
                    order_id=order_id,
                    customer_id=customer_id,
                )

            if state.get("intent") == "shipping":

                return self._run_normal_agent(
                    conversation_id=conversation_id,
                    user_message=(
                        f"Please help me with order "
                        f"#{order_id}."
                    ),
                    customer_id=customer_id,
                )

            if state.get("intent") == "return":

                return self._handle_return_workflow(
                    conversation_id=conversation_id,
                    order_id=order_id,
                    customer_id=customer_id,
                )

            if state.get("intent") == "cancellation":

                return self._handle_cancellation_workflow(
                    conversation_id=conversation_id,
                    order_id=order_id,
                    customer_id=customer_id,
                )

            if state.get("intent") == "support_ticket":

                return self._handle_support_ticket(
                    conversation_id=conversation_id,
                    user_message="",
                    order_id=order_id,
                    customer_id=customer_id,
                    state=state,
                )

        # ========================================================
        # WAITING FOR RETURN CONFIRMATION
        # ========================================================

        if waiting_for == "return_confirmation":

            if self._is_confirmation(
                user_message
            ):

                order_id = state.get(
                    "order_id"
                )

                if not order_id:

                    answer = (
                        "I could not identify the order "
                        "for the return request."
                    )

                    self.conversation_store.update_state(
                        conversation_id,
                        customer_id,
                        waiting_for="",
                        status="completed",
                    )

                    self._store_assistant_message(
                        conversation_id,
                        answer,
                        customer_id,
                    )

                    return {
                        "conversation_id": conversation_id,
                        "answer": answer,
                        "status": "return_error",
                    }

                result = self.tool_registry.execute(
                    "request_return",
                    {
                        "order_id": order_id,
                    },
                    customer_id=customer_id,
                )

                self.conversation_store.update_state(
                    conversation_id,
                    customer_id,
                    waiting_for="",
                    status="active",
                )

                if result.get(
                    "requested",
                    False,
                ):

                    answer = (
                        f"Your return request for order "
                        f"#{order_id} has been submitted "
                        "successfully."
                    )

                    self._store_assistant_message(
                        conversation_id,
                        answer,
                        customer_id,
                    )

                    self.conversation_store.update_state(
                        conversation_id,
                        customer_id,
                        status="completed",
                    )

                    return {
                        "conversation_id": conversation_id,
                        "answer": answer,
                        "order_id": order_id,
                        "status": "return_requested",
                        "tool_calls": [
                            {
                                "tool": "request_return",
                                "arguments": {
                                    "order_id": order_id,
                                },
                            }
                        ],
                    }

                answer = result.get(
                    "message",
                    "I could not submit the return request.",
                )

                self._store_assistant_message(
                    conversation_id,
                    answer,
                    customer_id,
                )

                self.conversation_store.update_state(
                    conversation_id,
                    customer_id,
                    status="completed",
                )

                return {
                    "conversation_id": conversation_id,
                    "answer": answer,
                    "order_id": order_id,
                    "status": "return_request_failed",
                }

            if self._is_rejection(
                user_message
            ):

                answer = (
                    "No problem. I won't submit the "
                    "return request."
                )

                self.conversation_store.update_state(
                    conversation_id,
                    customer_id,
                    waiting_for="",
                    status="completed",
                )

                self._store_assistant_message(
                    conversation_id,
                    answer,
                    customer_id,
                )

                return {
                    "conversation_id": conversation_id,
                    "answer": answer,
                    "order_id": state.get("order_id"),
                    "status": "return_cancelled",
                }

            answer = (
                "Please confirm whether you want me to "
                "submit the return request. You can reply "
                "'yes' or 'no'."
            )

            self._store_assistant_message(
                conversation_id,
                answer,
                customer_id,
            )

            self.conversation_store.update_state(
                conversation_id,
                customer_id,
                waiting_for="return_confirmation",
                status="waiting_for_user",
            )

            return {
                "conversation_id": conversation_id,
                "answer": answer,
                "order_id": state.get("order_id"),
                "status": "waiting_for_confirmation",
            }

        # ========================================================
        # WAITING FOR CANCELLATION CONFIRMATION
        # ========================================================

        if waiting_for == "cancellation_confirmation":

            if self._is_confirmation(
                user_message
            ):

                order_id = state.get(
                    "order_id"
                )

                if not order_id:

                    answer = (
                        "I could not identify the order "
                        "you want to cancel."
                    )

                    self.conversation_store.update_state(
                        conversation_id,
                        customer_id,
                        waiting_for="",
                        status="completed",
                    )

                    self._store_assistant_message(
                        conversation_id,
                        answer,
                        customer_id,
                    )

                    return {
                        "conversation_id": conversation_id,
                        "answer": answer,
                        "status": "cancellation_error",
                    }

                result = self.tool_registry.execute(
                    "cancel_order",
                    {
                        "order_id": order_id,
                    },
                    customer_id=customer_id,
                )

                self.conversation_store.update_state(
                    conversation_id,
                    customer_id,
                    waiting_for="",
                    status="active",
                )

                if result.get(
                    "cancelled",
                    False,
                ):

                    answer = (
                        f"Order #{order_id} has been "
                        "cancelled successfully."
                    )

                    self._store_assistant_message(
                        conversation_id,
                        answer,
                        customer_id,
                    )

                    self.conversation_store.update_state(
                        conversation_id,
                        customer_id,
                        status="completed",
                    )

                    return {
                        "conversation_id": conversation_id,
                        "answer": answer,
                        "order_id": order_id,
                        "status": "order_cancelled",
                        "tool_calls": [
                            {
                                "tool": "cancel_order",
                                "arguments": {
                                    "order_id": order_id,
                                },
                            }
                        ],
                    }

                answer = result.get(
                    "message",
                    result.get(
                        "reason",
                        "I could not cancel the order.",
                    ),
                )

                self._store_assistant_message(
                    conversation_id,
                    answer,
                    customer_id,
                )

                self.conversation_store.update_state(
                    conversation_id,
                    customer_id,
                    status="completed",
                )

                return {
                    "conversation_id": conversation_id,
                    "answer": answer,
                    "order_id": order_id,
                    "status": "cancellation_failed",
                }

            if self._is_rejection(
                user_message
            ):

                answer = (
                    "No problem. I won't cancel the order."
                )

                self.conversation_store.update_state(
                    conversation_id,
                    customer_id,
                    waiting_for="",
                    status="completed",
                )

                self._store_assistant_message(
                    conversation_id,
                    answer,
                    customer_id,
                )

                return {
                    "conversation_id": conversation_id,
                    "answer": answer,
                    "order_id": state.get("order_id"),
                    "status": "cancellation_rejected",
                }

            answer = (
                "Please confirm whether you want me to "
                "cancel the order. You can reply "
                "'yes' or 'no'."
            )

            self._store_assistant_message(
                conversation_id,
                answer,
                customer_id,
            )

            self.conversation_store.update_state(
                conversation_id,
                customer_id,
                waiting_for="cancellation_confirmation",
                status="waiting_for_user",
            )

            return {
                "conversation_id": conversation_id,
                "answer": answer,
                "order_id": state.get("order_id"),
                "status": "waiting_for_confirmation",
            }

        # ========================================================
        # WAITING FOR TICKET ISSUE
        # ========================================================

        if waiting_for == "ticket_issue":

            issue = user_message.strip()

            if not issue:

                answer = (
                    "Could you please describe the issue "
                    "you're experiencing?"
                )

                self._store_assistant_message(
                    conversation_id,
                    answer,
                    customer_id,
                )

                return {
                    "conversation_id": conversation_id,
                    "answer": answer,
                    "order_id": state.get("order_id"),
                    "status": "waiting_for_issue",
                }

            return self._prepare_ticket_confirmation(
                conversation_id=conversation_id,
                customer_id=customer_id,
                issue=issue,
                order_id=state.get("order_id"),
            )

        # ========================================================
        # WAITING FOR TICKET CONFIRMATION
        # ========================================================

        if waiting_for == "ticket_confirmation":

            # ----------------------------------------------------
            # Customer confirmed
            # ----------------------------------------------------

            if self._is_confirmation(
                user_message
            ):

                description = state.get(
                    "ticket_description"
                )

                subject = state.get(
                    "ticket_subject"
                )

                priority = state.get(
                    "ticket_priority"
                ) or "normal"

                order_id = state.get(
                    "order_id"
                )

                if not description:

                    answer = (
                        "I couldn't identify the issue "
                        "for the support ticket. "
                        "Please describe the problem again."
                    )

                    self.conversation_store.update_state(
                        conversation_id,
                        customer_id,
                        waiting_for="ticket_issue",
                        status="waiting_for_user",
                    )

                    self._store_assistant_message(
                        conversation_id,
                        answer,
                        customer_id,
                    )

                    return {
                        "conversation_id": conversation_id,
                        "answer": answer,
                        "order_id": order_id,
                        "status": "waiting_for_issue",
                    }

                # ------------------------------------------------
                # IMPORTANT:
                # create_ticket is executed ONLY after
                # explicit customer confirmation.
                # ------------------------------------------------

                result = self.tool_registry.execute(
                    "create_ticket",
                    {
                        "subject": (
                            subject
                            or "Customer Support Request"
                        ),
                        "description": description,
                        "order_id": order_id,
                        "priority": priority,
                    },
                    customer_id=customer_id,
                )

                # ------------------------------------------------
                # Ticket creation failed
                # ------------------------------------------------

                if not result.get(
                    "success",
                    False,
                ):

                    answer = (
                        "I'm sorry, but I wasn't able to "
                        "create your support ticket. "
                        "Please try again."
                    )

                    self._store_assistant_message(
                        conversation_id,
                        answer,
                        customer_id,
                    )

                    self.conversation_store.update_state(
                        conversation_id,
                        customer_id,
                        waiting_for="",
                        status="completed",
                    )

                    return {
                        "conversation_id": conversation_id,
                        "answer": answer,
                        "order_id": order_id,
                        "status": "ticket_creation_failed",
                    }

                # ------------------------------------------------
                # Ticket created successfully
                # ------------------------------------------------

                ticket = result.get(
                    "ticket",
                    {},
                )

                ticket_id = ticket.get(
                    "id"
                )

                answer = (
                    "Your support ticket has been created "
                    f"successfully. Your ticket number is "
                    f"#{ticket_id}."
                )

                self._store_assistant_message(
                    conversation_id,
                    answer,
                    customer_id,
                )

                self.conversation_store.update_state(
                    conversation_id,
                    customer_id,
                    waiting_for="",
                    status="completed",
                )

                return {
                    "conversation_id": conversation_id,
                    "answer": answer,
                    "ticket_id": ticket_id,
                    "order_id": order_id,
                    "status": "ticket_created",
                    "tool_calls": [
                        {
                            "tool": "create_ticket",
                            "arguments": {
                                "subject": (
                                    subject
                                    or "Customer Support Request"
                                ),
                                "description": description,
                                "order_id": order_id,
                                "priority": priority,
                            },
                        }
                    ],
                }

            # ----------------------------------------------------
            # Customer rejected
            # ----------------------------------------------------

            if self._is_rejection(
                user_message
            ):

                answer = (
                    "No problem. I won't create the "
                    "support ticket."
                )

                self.conversation_store.update_state(
                    conversation_id,
                    customer_id,
                    waiting_for="",
                    status="completed",
                )

                self._store_assistant_message(
                    conversation_id,
                    answer,
                    customer_id,
                )

                return {
                    "conversation_id": conversation_id,
                    "answer": answer,
                    "order_id": state.get("order_id"),
                    "status": "ticket_creation_rejected",
                }

            # ----------------------------------------------------
            # Ambiguous response
            # ----------------------------------------------------

            answer = (
                "Please confirm whether you want me to "
                "create the support ticket. You can reply "
                "'yes' or 'no'."
            )

            self._store_assistant_message(
                conversation_id,
                answer,
                customer_id,
            )

            self.conversation_store.update_state(
                conversation_id,
                customer_id,
                waiting_for="ticket_confirmation",
                status="waiting_for_user",
            )

            return {
                "conversation_id": conversation_id,
                "answer": answer,
                "order_id": state.get("order_id"),
                "status": "waiting_for_confirmation",
            }

        # ========================================================
        # UNKNOWN WAITING STATE
        # ========================================================

        self.conversation_store.update_state(
            conversation_id,
            customer_id,
            waiting_for="",
            status="active",
        )

        return self._run_normal_agent(
            conversation_id=conversation_id,
            user_message=user_message,
            customer_id=customer_id,
        )

    # ============================================================
    # ASK FOR INFORMATION
    # ============================================================

    def _ask_for_information(
        self,
        conversation_id: str,
        customer_id: int,
        waiting_for: str,
        question: str,
    ):

        self.conversation_store.update_state(
            conversation_id,
            customer_id,
            waiting_for=waiting_for,
            status="waiting_for_user",
        )

        self._store_assistant_message(
            conversation_id,
            question,
            customer_id,
        )

        state = self.conversation_store.get_state(
            conversation_id,
            customer_id,
        )

        return {
            "conversation_id": conversation_id,
            "answer": question,
            "state": state,
        }

    # ============================================================
    # RETURN WORKFLOW
    # ============================================================

    def _handle_return_workflow(
        self,
        conversation_id: str,
        order_id: int,
        customer_id: int,
    ):

        order_result = self.tool_registry.execute(
            "get_order",
            {
                "order_id": order_id,
            },
            customer_id=customer_id,
        )

        if not order_result.get(
            "found",
            False,
        ):

            answer = (
                order_result.get(
                    "message",
                    f"Order #{order_id} was not found.",
                )
            )

            self._store_assistant_message(
                conversation_id,
                answer,
                customer_id,
            )

            self.conversation_store.update_state(
                conversation_id,
                customer_id,
                waiting_for="",
                status="completed",
            )

            return {
                "conversation_id": conversation_id,
                "answer": answer,
                "order_id": order_id,
                "status": "order_not_found",
            }

        eligibility_result = self.tool_registry.execute(
            "check_return_eligibility",
            {
                "order_id": order_id,
            },
            customer_id=customer_id,
        )

        if not eligibility_result.get(
            "success",
            False,
        ):

            answer = (
                "I'm sorry, but I wasn't able to check "
                "the return eligibility for this order."
            )

            self._store_assistant_message(
                conversation_id,
                answer,
                customer_id,
            )

            self.conversation_store.update_state(
                conversation_id,
                customer_id,
                waiting_for="",
                status="completed",
            )

            return {
                "conversation_id": conversation_id,
                "answer": answer,
                "order_id": order_id,
                "status": "return_eligibility_check_failed",
            }

        if not eligibility_result.get(
            "eligible",
            False,
        ):

            reason = eligibility_result.get(
                "reason",
                "The order is not currently eligible for return.",
            )

            answer = (
                f"Order #{order_id} is not currently "
                f"eligible for return. {reason}"
            )

            self._store_assistant_message(
                conversation_id,
                answer,
                customer_id,
            )

            self.conversation_store.update_state(
                conversation_id,
                customer_id,
                waiting_for="",
                status="completed",
            )

            return {
                "conversation_id": conversation_id,
                "answer": answer,
                "order_id": order_id,
                "status": "return_not_eligible",
                "tool_calls": [
                    {
                        "tool": "get_order",
                        "arguments": {
                            "order_id": order_id,
                        },
                    },
                    {
                        "tool": "check_return_eligibility",
                        "arguments": {
                            "order_id": order_id,
                        },
                    },
                ],
            }

        return_deadline = eligibility_result.get(
            "return_deadline"
        )

        if return_deadline:

            deadline_text = str(
                return_deadline
            )

            question = (
                f"Order #{order_id} is eligible for return. "
                f"The return window currently ends on "
                f"{deadline_text}. "
                "Would you like me to submit the return request?"
            )

        else:

            question = (
                f"Order #{order_id} is eligible for return. "
                "Would you like me to submit the return request?"
            )

        self.conversation_store.update_state(
            conversation_id,
            customer_id,
            intent="return",
            order_id=order_id,
            waiting_for="return_confirmation",
            status="waiting_for_user",
        )

        self._store_assistant_message(
            conversation_id,
            question,
            customer_id,
        )

        return {
            "conversation_id": conversation_id,
            "answer": question,
            "order_id": order_id,
            "status": "waiting_for_confirmation",
            "tool_calls": [
                {
                    "tool": "get_order",
                    "arguments": {
                        "order_id": order_id,
                    },
                },
                {
                    "tool": "check_return_eligibility",
                    "arguments": {
                        "order_id": order_id,
                    },
                },
            ],
        }

    # ============================================================
    # CANCELLATION WORKFLOW
    # ============================================================

    def _handle_cancellation_workflow(
        self,
        conversation_id: str,
        order_id: int,
        customer_id: int,
    ):

        order_result = self.tool_registry.execute(
            "get_order",
            {
                "order_id": order_id,
            },
            customer_id=customer_id,
        )

        if not order_result.get(
            "found",
            False,
        ):

            answer = (
                order_result.get(
                    "message",
                    f"Order #{order_id} was not found.",
                )
            )

            self._store_assistant_message(
                conversation_id,
                answer,
                customer_id,
            )

            self.conversation_store.update_state(
                conversation_id,
                customer_id,
                waiting_for="",
                status="completed",
            )

            return {
                "conversation_id": conversation_id,
                "answer": answer,
                "order_id": order_id,
                "status": "order_not_found",
            }

        order = order_result.get(
            "order",
            {},
        )

        status = str(
            order.get(
                "status",
                "",
            )
        ).lower()

        shipping_status = str(
            order.get(
                "shipping_status",
                "",
            )
        ).lower()

        if (
            status == "cancelled"
            or shipping_status == "cancelled"
        ):

            answer = (
                f"Order #{order_id} has already been cancelled."
            )

            self._store_assistant_message(
                conversation_id,
                answer,
                customer_id,
            )

            self.conversation_store.update_state(
                conversation_id,
                customer_id,
                waiting_for="",
                status="completed",
            )

            return {
                "conversation_id": conversation_id,
                "answer": answer,
                "order_id": order_id,
                "status": "already_cancelled",
            }

        if (
            status == "delivered"
            or shipping_status == "delivered"
        ):

            answer = (
                f"Order #{order_id} cannot be cancelled "
                "because it has already been delivered."
            )

            self._store_assistant_message(
                conversation_id,
                answer,
                customer_id,
            )

            self.conversation_store.update_state(
                conversation_id,
                customer_id,
                waiting_for="",
                status="completed",
            )

            return {
                "conversation_id": conversation_id,
                "answer": answer,
                "order_id": order_id,
                "status": "cancellation_not_allowed",
            }

        question = (
            f"Order #{order_id} can currently be cancelled. "
            "Would you like me to cancel it?"
        )

        self.conversation_store.update_state(
            conversation_id,
            customer_id,
            intent="cancellation",
            order_id=order_id,
            waiting_for="cancellation_confirmation",
            status="waiting_for_user",
        )

        self._store_assistant_message(
            conversation_id,
            question,
            customer_id,
        )

        return {
            "conversation_id": conversation_id,
            "answer": question,
            "order_id": order_id,
            "status": "waiting_for_confirmation",
            "tool_calls": [
                {
                    "tool": "get_order",
                    "arguments": {
                        "order_id": order_id,
                    },
                }
            ],
        }

    # ============================================================
    # SUPPORT TICKET WORKFLOW
    # ============================================================

    def _handle_support_ticket(
        self,
        conversation_id: str,
        user_message: str,
        order_id: int | None,
        customer_id: int,
        state: dict,
    ):

        waiting_for = state.get(
            "waiting_for"
        )

        # --------------------------------------------------------
        # Already waiting for issue
        # --------------------------------------------------------

        if waiting_for == "ticket_issue":

            return self._continue_conversation(
                conversation_id=conversation_id,
                user_message=user_message,
                state=state,
                customer_id=customer_id,
            )

        # --------------------------------------------------------
        # Already waiting for confirmation
        # --------------------------------------------------------

        if waiting_for == "ticket_confirmation":

            return self._continue_conversation(
                conversation_id=conversation_id,
                user_message=user_message,
                state=state,
                customer_id=customer_id,
            )

        # --------------------------------------------------------
        # Check whether this message contains an actual issue.
        # --------------------------------------------------------

        issue = self._extract_ticket_issue(
            user_message
        )

        # --------------------------------------------------------
        # NO ISSUE PROVIDED
        #
        # Example:
        #
        # "I want to contact support"
        #
        # We ask for the actual problem.
        # --------------------------------------------------------

        if not issue:

            question = (
                "Sure. Please describe the issue you're "
                "experiencing so I can create the support ticket."
            )

            self.conversation_store.update_state(
                conversation_id,
                customer_id,
                intent="support_ticket",
                order_id=order_id,
                waiting_for="ticket_issue",
                status="waiting_for_user",
            )

            self._store_assistant_message(
                conversation_id,
                question,
                customer_id,
            )

            return {
                "conversation_id": conversation_id,
                "answer": question,
                "order_id": order_id,
                "status": "waiting_for_issue",
            }

        # --------------------------------------------------------
        # ISSUE WAS PROVIDED
        # --------------------------------------------------------

        return self._prepare_ticket_confirmation(
            conversation_id=conversation_id,
            customer_id=customer_id,
            issue=issue,
            order_id=order_id,
        )

    # ============================================================
    # PREPARE TICKET CONFIRMATION
    # ============================================================

    def _prepare_ticket_confirmation(
        self,
        conversation_id: str,
        customer_id: int,
        issue: str,
        order_id: int | None,
    ):

        subject = self._generate_ticket_subject(
            issue
        )

        priority = self._determine_ticket_priority(
            issue
        )

        question = (
            "I can create a support ticket for this issue:\n\n"
            f"Subject: {subject}\n"
            f"Issue: {issue}\n"
        )

        if order_id:

            question += (
                f"Order: #{order_id}\n"
            )

        question += (
            "\nWould you like me to submit the ticket?"
        )

        # --------------------------------------------------------
        # Store ticket information BEFORE asking confirmation.
        # --------------------------------------------------------

        self.conversation_store.update_state(
            conversation_id,
            customer_id,
            intent="support_ticket",
            order_id=order_id,
            waiting_for="ticket_confirmation",
            status="waiting_for_user",
            ticket_subject=subject,
            ticket_description=issue,
            ticket_priority=priority,
        )

        self._store_assistant_message(
            conversation_id,
            question,
            customer_id,
        )

        return {
            "conversation_id": conversation_id,
            "answer": question,
            "order_id": order_id,
            "status": "waiting_for_confirmation",
        }

    # ============================================================
    # EXTRACT TICKET ISSUE
    # ============================================================

    def _extract_ticket_issue(
        self,
        message: str,
    ) -> str | None:

        text = message.strip()

        if not text:
            return None

        # Normalize spaces and punctuation.
        normalized = re.sub(
            r"\s+",
            " ",
            text.lower(),
        ).strip()

        normalized = normalized.rstrip(
            ".!?"
        )

        # --------------------------------------------------------
        # IMPORTANT:
        #
        # These messages indicate ONLY that the customer wants
        # support. They do NOT describe an issue.
        #
        # "I want to contact support"
        # must therefore return None.
        # --------------------------------------------------------

        support_only_messages = {
            "contact support",
            "contact customer support",
            "contact customer service",

            "talk to support",
            "talk to customer support",
            "talk to customer service",

            "speak to support",
            "speak to customer support",
            "speak to customer service",

            "reach support",
            "reach customer support",
            "reach customer service",

            "i want to contact support",
            "i need to contact support",
            "i'd like to contact support",
            "i would like to contact support",

            "i want to contact customer support",
            "i need to contact customer support",
            "i'd like to contact customer support",
            "i would like to contact customer support",

            "i want to contact customer service",
            "i need to contact customer service",
            "i'd like to contact customer service",
            "i would like to contact customer service",

            "i want to talk to support",
            "i need to talk to support",
            "i'd like to talk to support",
            "i would like to talk to support",

            "i want to speak to support",
            "i need to speak to support",
            "i'd like to speak to support",
            "i would like to speak to support",

            "i want support",
            "i need support",
            "i need help",
            "i want help",
            "help me",

            "support ticket",
            "open a ticket",
            "open support ticket",
            "open a support ticket",

            "create a ticket",
            "create support ticket",
            "create a support ticket",

            "i want to open a ticket",
            "i need to open a ticket",
            "i'd like to open a ticket",
            "i would like to open a ticket",

            "i want to create a ticket",
            "i need to create a ticket",
            "i'd like to create a ticket",
            "i would like to create a ticket",

            "customer service",
            "complaint",
            "file a complaint",
            "i have a problem",
            "i have an issue",
        }

        if normalized in support_only_messages:
            return None

        # --------------------------------------------------------
        # Handle common "I want to contact support because..."
        # patterns.
        #
        # Example:
        #
        # "I want to contact support because my headphones
        # are broken."
        #
        # We extract only the actual issue.
        # --------------------------------------------------------

        issue_prefixes = [
            "i want to contact support because",
            "i need to contact support because",
            "i'd like to contact support because",
            "i would like to contact support because",

            "i want to contact customer support because",
            "i need to contact customer support because",
            "i'd like to contact customer support because",
            "i would like to contact customer support because",

            "i want to contact customer service because",
            "i need to contact customer service because",
            "i'd like to contact customer service because",
            "i would like to contact customer service because",

            "i want to talk to support because",
            "i need to talk to support because",
            "i'd like to talk to support because",
            "i would like to talk to support because",

            "i want to speak to support because",
            "i need to speak to support because",
            "i'd like to speak to support because",
            "i would like to speak to support because",

            "i want to create a ticket because",
            "i need to create a ticket because",
            "i'd like to create a ticket because",
            "i would like to create a ticket because",

            "i want to open a ticket because",
            "i need to open a ticket because",
            "i'd like to open a ticket because",
            "i would like to open a ticket because",

            "i want to report that",
            "i need to report that",
            "i'd like to report that",
            "i would like to report that",

            "i want to report",
            "i need to report",
            "i'd like to report",
            "i would like to report",

            "report a problem with",
            "report an issue with",
        ]

        for prefix in issue_prefixes:

            if normalized.startswith(prefix):

                issue = text[
                    len(prefix):
                ].strip()

                if issue:
                    return issue

                return None

        # --------------------------------------------------------
        # Handle:
        #
        # "I want to contact support about my damaged order."
        # --------------------------------------------------------

        about_prefixes = [
            "i want to contact support about",
            "i need to contact support about",
            "i'd like to contact support about",
            "i would like to contact support about",

            "i want to contact customer support about",
            "i need to contact customer support about",
            "i'd like to contact customer support about",
            "i would like to contact customer support about",

            "i want to contact customer service about",
            "i need to contact customer service about",
            "i'd like to contact customer service about",
            "i would like to contact customer service about",

            "i want to talk to support about",
            "i need to talk to support about",
            "i'd like to talk to support about",
            "i would like to talk to support about",

            "i want to speak to support about",
            "i need to speak to support about",
            "i'd like to speak to support about",
            "i would like to speak to support about",
        ]

        for prefix in about_prefixes:

            if normalized.startswith(prefix):

                issue = text[
                    len(prefix):
                ].strip()

                if issue:
                    return issue

                return None

        # --------------------------------------------------------
        # Explicitly reject messages that are only generic
        # support requests.
        #
        # This is intentionally done BEFORE the generic
        # "5 words" rule.
        # --------------------------------------------------------

        generic_support_patterns = [
            r"^i\s+(want|need)\s+(to\s+)?contact\s+(customer\s+)?support$",
            r"^i\s+(want|need)\s+(to\s+)?talk\s+to\s+(customer\s+)?support$",
            r"^i\s+(want|need)\s+(to\s+)?speak\s+to\s+(customer\s+)?support$",
            r"^i\s+(want|need)\s+(to\s+)?reach\s+(customer\s+)?support$",
            r"^i\s+(want|need)\s+support$",
            r"^i\s+(want|need)\s+help$",
            r"^i\s+(want|need)\s+(to\s+)?open\s+(a\s+)?(support\s+)?ticket$",
            r"^i\s+(want|need)\s+(to\s+)?create\s+(a\s+)?(support\s+)?ticket$",
        ]

        for pattern in generic_support_patterns:

            if re.fullmatch(
                pattern,
                normalized,
            ):
                return None

        # --------------------------------------------------------
        # If the message contains a real description, use it.
        #
        # Examples:
        #
        # "My headphones arrived damaged"
        # "My order is missing an item"
        # "I was charged twice for my order"
        # --------------------------------------------------------

        return text

    # ============================================================
    # GENERATE TICKET SUBJECT
    # ============================================================

    def _generate_ticket_subject(
        self,
        issue: str,
    ) -> str:

        issue_lower = issue.lower()

        if (
            "damaged" in issue_lower
            or "damage" in issue_lower
            or "broken" in issue_lower
        ):
            return "Damaged or defective product"

        if (
            "wrong item" in issue_lower
            or "wrong product" in issue_lower
            or "incorrect item" in issue_lower
        ):
            return "Wrong item received"

        if (
            "missing" in issue_lower
            or "not received" in issue_lower
            or "didn't receive" in issue_lower
            or "did not receive" in issue_lower
        ):
            return "Missing item"

        if (
            "payment" in issue_lower
            or "charged" in issue_lower
            or "billing" in issue_lower
        ):
            return "Payment or billing issue"

        if (
            "delivery" in issue_lower
            or "shipping" in issue_lower
            or "shipment" in issue_lower
        ):
            return "Shipping or delivery issue"

        if (
            "refund" in issue_lower
            or "money back" in issue_lower
        ):
            return "Refund issue"

        if "return" in issue_lower:
            return "Return issue"

        return "Customer Support Request"

    # ============================================================
    # DETERMINE TICKET PRIORITY
    # ============================================================

    def _determine_ticket_priority(
        self,
        issue: str,
    ) -> str:

        issue_lower = issue.lower()

        high_priority_keywords = [
            "fraud",
            "stolen",
            "security",
            "account hacked",
            "charged twice",
            "charged multiple times",
            "urgent",
            "emergency",
        ]

        if any(
            keyword in issue_lower
            for keyword in high_priority_keywords
        ):
            return "high"

        return "normal"

    # ============================================================
    # CONFIRMATION HELPERS
    # ============================================================

    def _is_confirmation(
        self,
        message: str,
    ) -> bool:

        normalized = (
            message
            .strip()
            .lower()
        )

        confirmations = {
            "yes",
            "yes please",
            "yes, please",
            "yeah",
            "yeah please",
            "yep",
            "yup",
            "sure",
            "sure please",
            "confirm",
            "confirmed",
            "go ahead",
            "do it",
            "please do",
            "please go ahead",
            "okay",
            "ok",
            "proceed",
        }

        return normalized in confirmations

    def _is_rejection(
        self,
        message: str,
    ) -> bool:

        normalized = (
            message
            .strip()
            .lower()
        )

        rejections = {
            "no",
            "no thanks",
            "no thank you",
            "not now",
            "cancel",
            "cancel it",
            "don't",
            "do not",
            "don't do it",
            "stop",
            "never mind",
            "nevermind",
        }

        return normalized in rejections

    # ============================================================
    # REFUND WORKFLOW
    # ============================================================

    def _handle_refund_workflow(
        self,
        conversation_id: str,
        order_id: int,
        customer_id: int,
    ):

        order_result = self.tool_registry.execute(
            "get_order",
            {
                "order_id": order_id,
            },
            customer_id=customer_id,
        )

        if not order_result.get(
            "found",
            False,
        ):

            answer = order_result.get(
                "message",
                f"Order #{order_id} was not found.",
            )

            self._store_assistant_message(
                conversation_id,
                answer,
                customer_id,
            )

            self.conversation_store.update_state(
                conversation_id,
                customer_id,
                status="completed",
                waiting_for="",
            )

            return {
                "conversation_id": conversation_id,
                "answer": answer,
                "order_id": order_id,
                "status": "order_not_found",
            }

        policy_result = self.tool_registry.execute(
            "search_knowledge_base",
            {
                "query": (
                    "damaged product refund eligibility "
                    "return policy"
                ),
                "category": None,
            },
            customer_id=customer_id,
        )

        refund_result = self.tool_registry.execute(
            "calculate_refund",
            {
                "order_id": order_id,
            },
            customer_id=customer_id,
        )

        answer = self._generate_refund_answer(
            order_result,
            policy_result,
            refund_result,
        )

        self._store_assistant_message(
            conversation_id,
            answer,
            customer_id,
        )

        self.conversation_store.update_state(
            conversation_id,
            customer_id,
            status="completed",
            waiting_for="",
        )

        return {
            "conversation_id": conversation_id,
            "answer": answer,
            "order_id": order_id,
            "status": refund_result.get(
                "status",
                "unknown",
            ),
            "tool_calls": [
                {
                    "tool": "get_order",
                    "arguments": {
                        "order_id": order_id,
                    },
                },
                {
                    "tool": "search_knowledge_base",
                    "arguments": {
                        "query": (
                            "damaged product refund "
                            "eligibility return policy"
                        ),
                        "category": None,
                    },
                },
                {
                    "tool": "calculate_refund",
                    "arguments": {
                        "order_id": order_id,
                    },
                },
            ],
        }

    # ============================================================
    # REFUND ANSWER GENERATION
    # ============================================================

    def _generate_refund_answer(
        self,
        order_result: dict,
        policy_result: dict,
        refund_result: dict,
    ):

        order = order_result.get(
            "order",
            {},
        )

        policy_results = policy_result.get(
            "results",
            [],
        )

        policy_context_parts = []

        for index, result in enumerate(
            policy_results,
            start=1,
        ):

            metadata = result.get(
                "metadata",
                {},
            )

            text = result.get(
                "text",
                "",
            )

            policy_context_parts.append(
                f"""
[Source {index}]
Document: {metadata.get("source")}
Section: {metadata.get("section")}
Content:
{text}
""".strip()
            )

        policy_context = "\n\n".join(
            policy_context_parts
        )

        system_prompt = """
You are the ShopAI customer support assistant.

Use ONLY the provided order data, policy information,
and backend refund result.

Rules:

1. Never invent information.

2. Never change numbers, dates, deadlines, or conditions.

3. The backend refund result is authoritative.

4. Never decide refund eligibility yourself.

5. Never claim that a refund has been issued,
initiated, submitted, or processed.

6. calculate_refund only determines eligibility
and amount.

7. If the order is not eligible, explain why.

8. If information is missing, explain what is missing.

9. You may mention normal policy processing times.

10. Do not mention internal tools or implementation.

11. Keep the answer concise and professional.
"""

        user_prompt = f"""
Order:

{json.dumps(order, indent=2, default=str)}

Backend refund result:

{json.dumps(refund_result, indent=2, default=str)}

Relevant policy:

{policy_context}

Write the final customer-facing answer.
"""

        return self.llm.generate(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
        )

    # ============================================================
    # NORMAL AGENTIC RAG
    # ============================================================

    def _run_normal_agent(
        self,
        conversation_id: str,
        user_message: str,
        customer_id: int,
    ):

        history = self.conversation_store.get_messages(
            conversation_id,
            customer_id,
        )

        messages = [
            {
                "role": "system",
                "content": self._agent_system_prompt(),
            }
        ]

        for message in history:

            messages.append(
                {
                    "role": message["role"],
                    "content": message["content"],
                }
            )

        max_iterations = 5

        for _ in range(max_iterations):

            response = self.llm.chat(
                messages=messages,
                tools=TOOL_SCHEMAS,
            )

            message = response["message"]

            if not message.get(
                "tool_calls"
            ):

                answer = message.get(
                    "content",
                    "",
                ).strip()

                self._store_assistant_message(
                    conversation_id,
                    answer,
                    customer_id,
                )

                self.conversation_store.update_state(
                    conversation_id,
                    customer_id,
                    status="completed",
                )

                return {
                    "conversation_id": conversation_id,
                    "answer": answer,
                }

            messages.append(
                message
            )

            for tool_call in message[
                "tool_calls"
            ]:

                function = tool_call[
                    "function"
                ]

                tool_name = function[
                    "name"
                ]

                arguments = function.get(
                    "arguments",
                    {},
                )

                if isinstance(
                    arguments,
                    str,
                ):

                    try:

                        arguments = json.loads(
                            arguments
                        )

                    except json.JSONDecodeError:

                        result = {
                            "success": False,
                            "error": (
                                "Invalid tool arguments."
                            ),
                        }

                        messages.append(
                            {
                                "role": "tool",
                                "tool_name": tool_name,
                                "content": json.dumps(
                                    result
                                ),
                            }
                        )

                        continue

                if not isinstance(
                    arguments,
                    dict,
                ):

                    result = {
                        "success": False,
                        "error": (
                            "Tool arguments must be "
                            "a JSON object."
                        ),
                    }

                else:

                    result = self.tool_registry.execute(
                        tool_name,
                        arguments,
                        customer_id=customer_id,
                    )

                messages.append(
                    {
                        "role": "tool",
                        "tool_name": tool_name,
                        "content": json.dumps(
                            result,
                            default=str,
                        ),
                    }
                )

        # ========================================================
        # MAXIMUM ITERATIONS REACHED
        # ========================================================

        answer = (
            "I'm sorry, but I wasn't able to complete "
            "your request. Please try again."
        )

        self._store_assistant_message(
            conversation_id,
            answer,
            customer_id,
        )

        self.conversation_store.update_state(
            conversation_id,
            customer_id,
            status="completed",
        )

        return {
            "conversation_id": conversation_id,
            "answer": answer,
            "status": "max_iterations_reached",
        }

    # ============================================================
    # AGENT SYSTEM PROMPT
    # ============================================================

    def _agent_system_prompt(
        self,
    ):

        return """
You are the ShopAI customer support agent.

You help customers with:

- orders
- shipping
- returns
- refunds
- cancellations
- payments
- ShopAI policies
- support requests
- support tickets

Rules:

1. Never invent information.

2. Use tools when reliable information is required.

3. If the customer provides an order ID,
use the appropriate order tool.

4. For shipping questions, use track_shipment.

5. For policy questions, use search_knowledge_base.

6. Never independently decide refund eligibility.

7. Never claim money was refunded unless a dedicated
refund-execution tool confirms it.

8. Never expose internal tools or implementation details.

9. If required information is missing, ask the customer
for that information.

10. Do not guess missing order numbers.

11. Keep responses concise and professional.

12. For return requests, use check_return_eligibility
before taking any return action.

13. request_return is a side-effect operation.

14. Never call request_return unless the customer has
explicitly confirmed that they want to submit the return.

15. Never invent a ticket number. Use the ticket ID returned
by create_ticket.

16. Use create_ticket when a support ticket should be created.

17. NEVER call create_ticket before the customer explicitly
confirms that they want the ticket created.

18. If the customer wants to create a support ticket but
has not described the issue, ask them to describe the issue.

19. Before creating a ticket, clearly summarize the issue
and ask the customer for explicit confirmation.

20. Never expose customer IDs or internal database information.

21. Use get_ticket when the customer asks about a specific
support ticket.

22. Use list_my_tickets when the customer asks to see
their support tickets.

23. Use list_my_orders when the customer asks to see
their orders, recent orders, purchases, or order list.

24. Never access or reveal another customer's orders or tickets.

25. Use check_return_eligibility when the customer asks
whether an order can be returned.

26. Never claim that a return was submitted unless
request_return successfully confirms it.

27. Cancellation is a side-effect operation.

28. Never call cancel_order unless the customer has
explicitly confirmed that they want to cancel the order.

29. Never claim an order was cancelled unless cancel_order
successfully confirms the cancellation.
"""

    # ============================================================
    # ORDER ID EXTRACTION
    # ============================================================

    def _extract_order_id(
        self,
        message: str,
    ) -> int | None:

        match = re.search(
            r"(?:order\s*#?\s*|#)(\d+)",
            message,
            re.IGNORECASE,
        )

        if match:

            return int(
                match.group(1)
            )

        stripped = message.strip()

        if stripped.isdigit():

            return int(
                stripped
            )

        return None

    # ============================================================
    # STORE ASSISTANT MESSAGE
    # ============================================================

    def _store_assistant_message(
        self,
        conversation_id: str,
        answer: str,
        customer_id: int,
    ):

        self.conversation_store.add_message(
            conversation_id,
            "assistant",
            answer,
            customer_id,
        )