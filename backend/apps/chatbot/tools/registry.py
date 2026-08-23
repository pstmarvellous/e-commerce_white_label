from typing import Any

CHATBOT_TOOL_DEFINITIONS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "search_products",
            "description": "Search active store catalog products by keywords, optional category, and price filters.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search keyword or product name."},
                    "category": {
                        "type": "string",
                        "description": "Optional category name or slug.",
                    },
                    "min_price": {"type": "number", "description": "Minimum product price."},
                    "max_price": {"type": "number", "description": "Maximum product price."},
                    "limit": {
                        "type": "integer",
                        "description": "Maximum number of results to return (default 5).",
                    },
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_product_details",
            "description": "Retrieve comprehensive details, pricing, variants, and stock status for a specific product.",
            "parameters": {
                "type": "object",
                "properties": {
                    "product_id_or_slug": {
                        "type": "string",
                        "description": "Product UUID or unique URL slug.",
                    },
                },
                "required": ["product_id_or_slug"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_order_status",
            "description": "Look up recent order details, status, payment status, and line items. Requires order number and checks customer authorization.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_number": {
                        "type": "string",
                        "description": "Unique order identifier (e.g. ORD-20260820-XXXX).",
                    },
                },
                "required": ["order_number"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_shipment_status",
            "description": "Track a shipment consignment by tracking number and return latest delivery events and milestones.",
            "parameters": {
                "type": "object",
                "properties": {
                    "tracking_number": {
                        "type": "string",
                        "description": "Shipment tracking number (e.g. TRK-20260820-XXXX).",
                    },
                },
                "required": ["tracking_number"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_refund_policy",
            "description": "Retrieve the official store refund window, eligibility conditions, and return guidelines.",
            "parameters": {
                "type": "object",
                "properties": {},
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_shipping_policy",
            "description": "Retrieve store delivery carriers, shipping options, estimated delivery timeframes, and rates.",
            "parameters": {
                "type": "object",
                "properties": {},
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_support_ticket",
            "description": "Escalate the inquiry to human customer care staff and create a support ticket in the agent queue.",
            "parameters": {
                "type": "object",
                "properties": {
                    "subject": {
                        "type": "string",
                        "description": "Short summary of customer issue.",
                    },
                    "description": {
                        "type": "string",
                        "description": "Detailed explanation of customer inquiry or problem.",
                    },
                    "priority": {
                        "type": "string",
                        "enum": ["LOW", "MEDIUM", "HIGH", "URGENT"],
                        "description": "Urgency of support request (default MEDIUM).",
                    },
                },
                "required": ["subject", "description"],
            },
        },
    },
]
