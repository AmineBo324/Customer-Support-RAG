TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "get_order",
            "description": (
                "Get detailed information about a ShopAI order. "
                "Use this when the customer asks about a specific "
                "order or provides an order ID."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {
                        "type": "integer",
                        "description": "The ShopAI order ID.",
                    }
                },
                "required": ["order_id"],
            },
        },
    },
    {
    "type": "function",
    "function": {
        "name": "list_my_orders",
        "description": (
            "List all orders belonging to the authenticated customer. "
            "Use this when the customer asks to see their orders, "
            "recent orders, purchases, or order list."
        ),
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
        },
    },
},


    {
        "type": "function",
        "function": {
            "name": "track_shipment",
            "description": (
                "Track the shipping status of a ShopAI order. "
                "Use this when the customer asks where an order is, "
                "whether it has shipped, or asks for tracking information."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {
                        "type": "integer",
                        "description": "The ShopAI order ID.",
                    }
                },
                "required": ["order_id"],
            },
        },
    },
    {
    "type": "function",
    "function": {
        "name": "check_return_eligibility",
        "description": (
            "Check whether an authenticated customer's order "
            "is eligible for return under the ShopAI return policy. "
            "Use this when the customer asks whether they can return "
            "an order or whether an order is still within the return window."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "order_id": {
                    "type": "integer",
                    "description": "The order ID to check.",
                },
            },
            "required": ["order_id"],
        },
    },
},

{
    "type": "function",
    "function": {
        "name": "request_return",
        "description": (
            "Create a return request for an authenticated customer's order. "
            "This is a side-effect operation that changes the order state. "
            "Only use this tool after the customer has explicitly confirmed "
            "that they want to request the return."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "order_id": {
                    "type": "integer",
                    "description": "The order ID for which the customer wants to request a return.",
                },
            },
            "required": ["order_id"],
        },
    },
},
{
    "type": "function",
    "function": {
        "name": "cancel_order",
        "description": (
            "Cancel a ShopAI order. The backend verifies whether the order "
            "can be cancelled using the order's actual data. "
            "Never assume cancellation eligibility yourself. "
            "This tool performs a side effect and must only be called "
            "after the customer explicitly confirms the cancellation."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "order_id": {
                    "type": "integer",
                    "description": "The ShopAI order ID.",
                }
            },
            "required": ["order_id"],
        },
    },
},
    {
        "type": "function",
        "function": {
            "name": "calculate_refund",
            "description": (
                "Determine whether a ShopAI order is eligible for a refund "
                "and calculate the refund amount. The backend evaluates "
                "refund eligibility using the order's actual data. "
                "Never provide eligibility or refund percentage yourself."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {
                        "type": "integer",
                        "description": "The ShopAI order ID.",
                    }
                },
                "required": ["order_id"],
            },
        },
    },

    {
        "type": "function",
        "function": {
            "name": "search_knowledge_base",
            "description": (
                "Search ShopAI policies, FAQs, and other knowledge-base "
                "documents. Use this when the customer asks about policies, "
                "returns, refunds, shipping, cancellations, payments, "
                "or FAQs."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": (
                            "A precise search query describing "
                            "the information needed."
                        ),
                    },
                    "category": {
                        "type": ["string", "null"],
                        "description": (
                            "Optional knowledge-base category filter."
                        ),
                    },
                },
                "required": ["query"],
            },
        },
    },
    {
    "type": "function",
    "function": {
        "name": "create_ticket",
        "description": (
            "Create a customer support ticket when the "
            "customer needs help from ShopAI support."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "subject": {
                    "type": "string",
                    "description": "Short subject of the support request.",
                },
                "description": {
                    "type": "string",
                    "description": "Detailed description of the customer's issue.",
                },
                "order_id": {
                    "type": "integer",
                    "description": "Related ShopAI order ID if applicable.",
                },
                "priority": {
                    "type": "string",
                    "enum": [
                        "low",
                        "normal",
                        "high",
                    ],
                    "description": "Priority of the support request.",
                },
            },
            "required": [
                "subject",
                "description",
            ],
        },
    },
},
{
    "type": "function",
    "function": {
        "name": "get_ticket",
        "description": (
            "Get the status and details of a customer's "
            "support ticket."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "ticket_id": {
                    "type": "integer",
                    "description": "Support ticket ID.",
                },
            },
            "required": [
                "ticket_id",
            ],
        },
    },
},
{
    "type": "function",
    "function": {
        "name": "list_my_tickets",
        "description": (
            "List all support tickets belonging to "
            "the authenticated customer."
        ),
        "parameters": {
            "type": "object",
            "properties": {},
        },
    },
},
]