import json
import re
import uuid
from typing import Any

from .base import BaseLLMProvider, LLMResponse, ToolCall


class RuleBasedMockLLMProvider(BaseLLMProvider):
    """
    Deterministic rule-based NLP intent matcher and tool-caller for testing,
    sandboxed CI runs, and offline fallbacks.
    """

    @property
    def provider_name(self) -> str:
        return "RULE_BASED_MOCK"

    def generate_response(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
    ) -> LLMResponse:
        if not messages:
            return LLMResponse(content="Hello! How can I assist you with CommerceForge today?")

        last_msg = messages[-1]

        # 1. If previous turn was a TOOL result, synthesize final assistant answer
        if last_msg.get("role") == "tool":
            content_str = last_msg.get("content", "{}")
            try:
                data = json.loads(content_str)
            except Exception:
                data = {}

            tool_name = last_msg.get("name", "")
            if "error" in data:
                return LLMResponse(content=f"I encountered an issue: {data['error']}")

            if tool_name == "search_products":
                prods = data.get("products", [])
                if not prods:
                    return LLMResponse(
                        content="I couldn't find any products matching your search criteria."
                    )
                prod_lines = "\n".join([f"- **{p['name']}** ({p['price']})" for p in prods[:5]])
                return LLMResponse(content=f"Here are the products I found:\n{prod_lines}")

            elif tool_name == "get_product_details":
                return LLMResponse(
                    content=f"**{data.get('name')}** is available for **{data.get('base_price')}**.\n{data.get('description', '')}"
                )

            elif tool_name == "get_order_status":
                items_str = ", ".join(
                    [f"{it['quantity']}x {it['product_name']}" for it in data.get("items", [])]
                )
                return LLMResponse(
                    content=f"Order **{data.get('order_number')}** is currently **{data.get('status')}** (Total: {data.get('total_amount')}). Contains: {items_str}."
                )

            elif tool_name == "get_shipment_status":
                return LLMResponse(
                    content=f"Shipment **{data.get('tracking_number')}** with carrier {data.get('carrier')} is **{data.get('status')}**. Estimated delivery: {data.get('estimated_delivery') or 'Pending'}."
                )

            elif tool_name == "get_refund_policy":
                return LLMResponse(
                    content=f"Our return policy allows refunds within **{data.get('refund_window_days', 30)} days** of purchase for eligible defective or incorrect items."
                )

            elif tool_name == "get_shipping_policy":
                return LLMResponse(
                    content="We offer Standard Delivery (3-5 business days) and Express Delivery (1-2 business days). Shipping is free on orders over $100."
                )

            elif tool_name == "create_support_ticket":
                return LLMResponse(
                    content=f"I've opened support ticket **{data.get('ticket_number')}** for our customer care team. A human agent will get back to you shortly!"
                )

            return LLMResponse(content="I have retrieved the requested information.")

        # 2. Inspect latest user message text for intents
        user_text = last_msg.get("content", "").strip()
        lower_text = user_text.lower()

        # Check Order intent
        order_match = re.search(r"ORD-[A-Za-z0-9\-]+", user_text)
        if order_match or "order status" in lower_text or "my order" in lower_text:
            ord_num = order_match.group(0) if order_match else "ORD-2026-0001"
            return LLMResponse(
                tool_calls=[
                    ToolCall(
                        id=f"call_{uuid.uuid4().hex[:8]}",
                        name="get_order_status",
                        arguments={"order_number": ord_num},
                    )
                ]
            )

        # Check Shipment intent
        trk_match = re.search(r"TRK-[A-Za-z0-9\-]+", user_text)
        if trk_match or "tracking" in lower_text or "shipment" in lower_text:
            trk_num = trk_match.group(0) if trk_match else "TRK-2026-0001"
            return LLMResponse(
                tool_calls=[
                    ToolCall(
                        id=f"call_{uuid.uuid4().hex[:8]}",
                        name="get_shipment_status",
                        arguments={"tracking_number": trk_num},
                    )
                ]
            )

        # Check Human Escalation intent
        if any(
            w in lower_text
            for w in ["human", "agent", "ticket", "escalate", "representative", "support team"]
        ):
            return LLMResponse(
                tool_calls=[
                    ToolCall(
                        id=f"call_{uuid.uuid4().hex[:8]}",
                        name="create_support_ticket",
                        arguments={"subject": "Customer inquiry", "description": user_text},
                    )
                ]
            )

        # Check Refund policy
        if "refund" in lower_text or "return policy" in lower_text:
            return LLMResponse(
                tool_calls=[
                    ToolCall(
                        id=f"call_{uuid.uuid4().hex[:8]}",
                        name="get_refund_policy",
                        arguments={},
                    )
                ]
            )

        # Check Shipping policy
        if "shipping" in lower_text or "delivery policy" in lower_text or "how long" in lower_text:
            return LLMResponse(
                tool_calls=[
                    ToolCall(
                        id=f"call_{uuid.uuid4().hex[:8]}",
                        name="get_shipping_policy",
                        arguments={},
                    )
                ]
            )

        # Check Product search / detail intent
        if any(
            w in lower_text
            for w in [
                "search",
                "find",
                "looking for",
                "buy",
                "product",
                "shirt",
                "shoes",
                "dress",
                "watch",
                "headphones",
                "backpack",
                "jacket",
            ]
        ):
            # Extract clean keyword
            clean_query = re.sub(r"[^\w\s]", "", lower_text)
            clean_query = re.sub(
                r"\b(can|you|please|search|find|looking|for|buy|product|a|an|the|show|me)\b",
                "",
                clean_query,
                flags=re.IGNORECASE,
            ).strip()
            return LLMResponse(
                tool_calls=[
                    ToolCall(
                        id=f"call_{uuid.uuid4().hex[:8]}",
                        name="search_products",
                        arguments={"query": clean_query or user_text},
                    )
                ]
            )

        return LLMResponse(
            content="I can help you search products, check order status, track shipments, look up store return policies, or connect you with a human agent. What would you like assistance with?"
        )
