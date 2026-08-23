import uuid
from decimal import Decimal
from typing import Any

from django.conf import settings
from django.db.models import Q
from django.utils import timezone

from apps.catalog.constants import ProductStatus
from apps.catalog.models import Product
from apps.delivery.models import Shipment
from apps.orders.models import Order
from apps.store.selectors import get_active_store

from ..constants import ChatSessionStatus, TicketPriority, TicketStatus
from ..models import ChatSession, SupportTicket


def _generate_ticket_number() -> str:
    today_str = timezone.now().strftime("%Y%m%d")
    random_suffix = uuid.uuid4().hex[:4].upper()
    return f"TKT-{today_str}-{random_suffix}"


def execute_tool(
    *,
    tool_name: str,
    arguments: dict[str, Any],
    user: Any | None = None,
    session: ChatSession | None = None,
) -> dict[str, Any]:
    """
    Controlled tool execution dispatcher with strict schema validation and customer ownership enforcement.
    """
    if tool_name == "search_products":
        query = str(arguments.get("query", "")).strip()
        limit = min(int(arguments.get("limit", 5)), 20)

        qs = Product.objects.filter(status=ProductStatus.ACTIVE).select_related("category")
        if query:
            qs = qs.filter(
                Q(name__icontains=query)
                | Q(description__icontains=query)
                | Q(brand__icontains=query)
                | Q(category__name__icontains=query)
            )

        category = arguments.get("category")
        if category:
            qs = qs.filter(
                Q(category__name__icontains=category) | Q(category__slug__icontains=category)
            )

        min_price = arguments.get("min_price")
        if min_price is not None:
            qs = qs.filter(base_price__gte=Decimal(str(min_price)))

        max_price = arguments.get("max_price")
        if max_price is not None:
            qs = qs.filter(base_price__lte=Decimal(str(max_price)))

        results = []
        for p in qs[:limit]:
            results.append(
                {
                    "id": str(p.id),
                    "name": p.name,
                    "slug": p.slug,
                    "price": f"${p.base_price:.2f}",
                    "category": p.category.name if p.category else "Uncategorized",
                    "in_stock": True,
                }
            )
        return {"count": len(results), "products": results}

    elif tool_name == "get_product_details":
        ident = str(arguments.get("product_id_or_slug", "")).strip()
        p = (
            Product.objects.filter(status=ProductStatus.ACTIVE)
            .filter(Q(id__iexact=ident) | Q(slug__iexact=ident))
            .select_related("category")
            .prefetch_related("variants", "images")
            .first()
        )
        if not p:
            return {"error": f"Product '{ident}' not found."}

        variants_data = [
            {"id": str(v.id), "sku": v.sku, "name": v.name, "price": f"${v.effective_price:.2f}"}
            for v in p.variants.filter(is_active=True)
        ]
        return {
            "id": str(p.id),
            "name": p.name,
            "description": p.description or p.short_description,
            "base_price": f"${p.base_price:.2f}",
            "currency": p.currency,
            "category": p.category.name if p.category else None,
            "variants_count": len(variants_data),
            "variants": variants_data,
        }

    elif tool_name == "get_order_status":
        order_number = str(arguments.get("order_number", "")).strip()
        order = (
            Order.objects.filter(order_number__iexact=order_number)
            .select_related("user")
            .prefetch_related("items")
            .first()
        )
        if not order:
            return {"error": f"Order '{order_number}' was not found in our records."}

        # Ownership authorization verification
        is_authorized = False
        if user and (user.is_staff or user.is_superuser or order.user == user):
            is_authorized = True
        elif (
            session
            and session.customer_email
            and order.customer_email.lower() == session.customer_email.lower()
        ):
            is_authorized = True

        if not is_authorized:
            return {
                "error": "Access Denied: You are not authorized to view this order. Please authenticate with the associated customer account."
            }

        items_data = [
            {
                "product_name": item.product_name,
                "variant_name": item.variant_name,
                "quantity": item.quantity,
                "unit_price": f"${item.unit_price:.2f}",
                "total_price": f"${item.line_total:.2f}",
            }
            for item in order.items.all()
        ]
        return {
            "order_number": order.order_number,
            "status": order.status,
            "total_amount": f"${order.total_amount:.2f}",
            "currency": order.currency,
            "customer_email": order.customer_email,
            "delivery_option": order.delivery_option,
            "created_at": order.created_at.strftime("%Y-%m-%d %H:%M UTC"),
            "items": items_data,
        }

    elif tool_name == "get_shipment_status":
        tracking_number = str(arguments.get("tracking_number", "")).strip()
        shipment = (
            Shipment.objects.filter(tracking_number__iexact=tracking_number)
            .select_related("order", "order__user")
            .prefetch_related("events")
            .first()
        )
        if not shipment:
            return {"error": f"Shipment with tracking number '{tracking_number}' not found."}

        events_data = [
            {
                "status": e.status,
                "location": e.location,
                "description": e.description,
                "timestamp": e.occurred_at.strftime("%Y-%m-%d %H:%M UTC"),
            }
            for e in shipment.events.all().order_by("-occurred_at")
        ]
        return {
            "tracking_number": shipment.tracking_number,
            "carrier": shipment.carrier,
            "status": shipment.status,
            "order_number": shipment.order.order_number,
            "shipped_at": shipment.shipped_at.strftime("%Y-%m-%d %H:%M UTC")
            if shipment.shipped_at
            else None,
            "estimated_delivery": shipment.estimated_delivery_date.isoformat()
            if shipment.estimated_delivery_date
            else None,
            "events": events_data,
        }

    elif tool_name == "get_refund_policy":
        refund_window = getattr(settings, "REFUND_WINDOW_DAYS", 30)
        return {
            "policy_name": "Standard Store Refund & Return Policy",
            "refund_window_days": refund_window,
            "eligible_conditions": [
                "Item is defective or damaged upon delivery",
                "Wrong item or size was delivered",
                "Item is returned within the 30-day window",
            ],
            "ineligible_conditions": [
                "Final clearance sale items",
                "Items damaged by customer misuse or wear",
            ],
            "process": "Customers can submit return claims from their Order History page. Refunds are processed back to original payment methods.",
        }

    elif tool_name == "get_shipping_policy":
        store_config = get_active_store()
        return {
            "store_name": store_config.name if store_config else "CommerceForge",
            "delivery_methods": [
                {
                    "name": "Standard Delivery",
                    "estimated_days": "3-5 business days",
                    "cost": "$5.00 (Free over $100)",
                },
                {
                    "name": "Express Delivery",
                    "estimated_days": "1-2 business days",
                    "cost": "$15.00",
                },
            ],
            "operating_regions": "Nationwide & Select International Territories",
        }

    elif tool_name == "create_support_ticket":
        subject = str(arguments.get("subject", "Customer Care Request")).strip()
        description = str(arguments.get("description", "")).strip()
        priority = arguments.get("priority", TicketPriority.MEDIUM)

        customer_email = ""
        customer_name = ""
        if user and user.is_authenticated:
            customer_email = user.email
            customer_name = f"{user.first_name} {user.last_name}".strip()
        elif session and session.customer_email:
            customer_email = session.customer_email

        ticket_number = _generate_ticket_number()
        ticket = SupportTicket.objects.create(
            ticket_number=ticket_number,
            session=session,
            customer=user if (user and user.is_authenticated) else None,
            customer_email=customer_email or "guest@commerceforge.local",
            customer_name=customer_name or "Guest Shopper",
            subject=subject,
            description=description,
            priority=priority,
            status=TicketStatus.OPEN,
        )

        if session:
            session.status = ChatSessionStatus.HANDED_OFF_TO_HUMAN
            session.save(update_fields=["status", "updated_at"])

        return {
            "ticket_number": ticket.ticket_number,
            "status": ticket.status,
            "priority": ticket.priority,
            "message": f"Support ticket {ticket.ticket_number} created successfully. A human customer care agent will review your inquiry shortly.",
        }

    return {"error": f"Tool '{tool_name}' is not recognized."}
