
"""
TwiggyGenie - Order Service

Features:
1. Preview orders before placement.
2. Generate secure order confirmation tokens.
3. Validate cart and food safety again.
4. Require customer confirmation.
5. Require additional confirmation for orders above ₹2,000.
6. Place orders and save order items.
7. Track order status.
8. Cancel eligible orders.
9. Maintain order history.
"""

import json
import hashlib
import secrets

from datetime import datetime, timedelta, timezone

import jwt

from sqlalchemy.orm import Session, joinedload

from app.config import settings

from app.models import (
    User,
    Restaurant,
    Dish,
    Cart,
    CartItem,
    Order,
    OrderItem
)

from app.cart_service import (
    resolve_user,
    get_active_cart,
    serialize_cart,
    validate_cart,
    parse_json_list,
    get_user_profile
)

from app.guardrails import (
    validate_order_before_placement,
    requires_order_confirmation
)


# ============================================================
# CONSTANTS
# ============================================================

HIGH_VALUE_LIMIT = 2000.0

CONFIRMATION_EXPIRY_MINUTES = 10

ORDER_STATUSES = {
    "placed",
    "confirmed",
    "preparing",
    "ready",
    "out_for_delivery",
    "delivered",
    "cancelled"
}

CANCELLABLE_STATUSES = {
    "placed",
    "confirmed"
}


# ============================================================
# HELPERS
# ============================================================

def utc_now():
    return datetime.now(timezone.utc)


def create_order_number() -> str:
    """Generate a unique human-readable order number."""

    return (
        "TG-"
        + datetime.now(timezone.utc).strftime("%Y%m%d")
        + "-"
        + secrets.token_hex(4).upper()
    )


def calculate_confirmation_hash(cart: Cart) -> str:
    """Create a fingerprint of the current cart."""

    items = []

    for item in sorted(cart.items, key=lambda x: x.dish_id):
        items.append({
            "dish_id": item.dish_id,
            "quantity": item.quantity,
            "unit_price": round(float(item.unit_price), 2)
        })

    payload = {
        "cart_id": cart.id,
        "restaurant_id": cart.restaurant_id,
        "items": items
    }

    canonical = json.dumps(payload, sort_keys=True)

    return hashlib.sha256(
        canonical.encode("utf-8")
    ).hexdigest()


def create_confirmation_token(
    user_id: int,
    cart: Cart,
    total_amount: float
) -> str:
    """Generate a short-lived signed checkout token."""

    now = utc_now()

    payload = {
        "sub": str(user_id),
        "purpose": "order_confirmation",
        "cart_id": cart.id,
        "cart_hash": calculate_confirmation_hash(cart),
        "total_amount": round(total_amount, 2),
        "jti": secrets.token_urlsafe(16),
        "iat": now,
        "exp": now + timedelta(
            minutes=CONFIRMATION_EXPIRY_MINUTES
        )
    }

    return jwt.encode(
        payload,
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM
    )


def verify_confirmation_token(
    token: str,
    user_id: int,
    cart: Cart,
    total_amount: float
) -> dict:
    """Verify checkout token against the current cart."""

    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM]
        )

    except jwt.ExpiredSignatureError:
        raise ValueError(
            "Order confirmation expired. Please preview your cart again."
        )

    except jwt.InvalidTokenError:
        raise ValueError(
            "Invalid order confirmation. Please preview your cart again."
        )

    if payload.get("purpose") != "order_confirmation":
        raise ValueError("Invalid confirmation token purpose.")

    if payload.get("sub") != str(user_id):
        raise ValueError("Confirmation belongs to another customer.")

    if payload.get("cart_id") != cart.id:
        raise ValueError(
            "Cart has changed. Please preview your order again."
        )

    current_hash = calculate_confirmation_hash(cart)

    if payload.get("cart_hash") != current_hash:
        raise ValueError(
            "Cart contents or prices changed. Please preview again."
        )

    token_total = float(payload.get("total_amount", -1))

    if round(token_total, 2) != round(total_amount, 2):
        raise ValueError(
            "Order amount changed. Please preview again."
        )

    return payload


def serialize_order(order: Order) -> dict:
    """Convert an order into an API-friendly dictionary."""

    items = []

    for item in order.items:
        items.append({
            "dish_name": item.dish_name,
            "quantity": item.quantity,
            "unit_price": float(item.unit_price),
            "total_price": float(item.total_price)
        })

    return {
        "id": order.id,
        "order_number": order.order_number,
        "restaurant_name": order.restaurant.name,
        "status": order.status,
        "subtotal": float(order.subtotal),
        "delivery_fee": float(order.delivery_fee),
        "tax": float(order.tax),
        "total_amount": float(order.total_amount),
        "delivery_address": order.delivery_address,
        "estimated_delivery_minutes": order.estimated_delivery_minutes,
        "payment_status": order.payment_status,
        "items": items,
        "created_at": order.created_at.isoformat()
    }


def get_order_for_user(
    db: Session,
    user_id: int,
    order_number: str
) -> Order | None:
    """Retrieve an order belonging to the authenticated user."""

    return (
        db.query(Order)
        .options(
            joinedload(Order.restaurant),
            joinedload(Order.items)
        )
        .filter(
            Order.user_id == user_id,
            Order.order_number == order_number
        )
        .first()
    )


# ============================================================
# ORDER PREVIEW
# ============================================================

def preview_order(
    db: Session,
    current_user: dict,
    delivery_address: str
) -> dict:
    """Generate a checkout preview without placing the order."""

    if not delivery_address or len(delivery_address.strip()) < 5:
        raise ValueError("Please provide a valid delivery address.")

    user = resolve_user(db, current_user)

    cart = get_active_cart(db, user.id)

    if cart is None or not cart.items:
        raise ValueError("Your cart is empty.")

    if cart.restaurant is None:
        raise ValueError("Restaurant information is missing.")

    if not cart.restaurant.is_open:
        raise ValueError("Restaurant is currently closed.")

    validation = validate_cart(db, current_user)

    if not validation["valid"]:
        raise ValueError(
            validation["message"] + " "
            + json.dumps(validation["issues"])
        )

    cart = get_active_cart(db, user.id)

    if cart is None or not cart.items:
        raise ValueError("Your cart is empty.")

    totals = validation["totals"]

    if totals["subtotal"] < float(
        cart.restaurant.minimum_order or 0
    ):
        raise ValueError(
            f"Minimum order amount is ₹"
            f"{cart.restaurant.minimum_order:.2f}."
        )

    cart_items = []

    for item in cart.items:
        dish = item.dish

        cart_items.append({
            "dish": {
                "id": dish.id,
                "name": dish.name,
                "description": dish.description,
                "diet_type": dish.diet_type,
                "ingredients": parse_json_list(dish.ingredients),
                "allergens": parse_json_list(dish.allergens),
                "is_available": dish.is_available
            },
            "quantity": item.quantity
        })

    safety_result = validate_order_before_placement(
        cart_items=cart_items,
        user_profile=get_user_profile(user),
        total_amount=totals["total_amount"]
    )

    if not safety_result["approved"]:
        raise ValueError(
            "Order failed safety validation: "
            + json.dumps(safety_result["violations"])
        )

    confirmation_id = create_confirmation_token(
        user_id=user.id,
        cart=cart,
        total_amount=totals["total_amount"]
    )

    high_value = requires_order_confirmation(
        totals["total_amount"],
        HIGH_VALUE_LIMIT
    )

    return {
        "success": True,
        "message": "Please review your order and confirm before placing it.",
        "restaurant": cart.restaurant.name,
        "delivery_address": delivery_address.strip(),
        "items": serialize_cart(cart)["items"],
        "subtotal": totals["subtotal"],
        "delivery_fee": totals["delivery_fee"],
        "tax": totals["tax"],
        "total_amount": totals["total_amount"],
        "currency": "INR",
        "requires_confirmation": True,
        "requires_additional_high_value_confirmation": high_value,
        "high_value_threshold": HIGH_VALUE_LIMIT,
        "confirmation_id": confirmation_id,
        "confirmation_expires_in_seconds": (
            CONFIRMATION_EXPIRY_MINUTES * 60
        )
    }


# ============================================================
# PLACE ORDER
# ============================================================

def place_order(
    db: Session,
    current_user: dict,
    confirmation_id: str,
    confirmed: bool,
    delivery_address: str,
    high_value_confirmed: bool = False
) -> dict:
    """Place an order after customer confirmation."""

    if not confirmed:
        raise ValueError(
            "Customer confirmation is required before placing an order."
        )

    if not confirmation_id:
        raise ValueError(
            "A valid order confirmation ID is required."
        )

    if not delivery_address or len(delivery_address.strip()) < 5:
        raise ValueError("Please provide a valid delivery address.")

    user = resolve_user(db, current_user)

    cart = get_active_cart(db, user.id)

    if cart is None or not cart.items:
        raise ValueError("Your cart is empty.")

    if cart.restaurant is None or not cart.restaurant.is_open:
        raise ValueError("Restaurant is currently unavailable.")

    validation = validate_cart(db, current_user)

    if not validation["valid"]:
        raise ValueError(
            "Cart validation failed: "
            + json.dumps(validation["issues"])
        )

    cart = get_active_cart(db, user.id)

    totals = validation["totals"]

    verify_confirmation_token(
        token=confirmation_id,
        user_id=user.id,
        cart=cart,
        total_amount=totals["total_amount"]
    )

    # Additional confirmation for orders above ₹2,000.
    if (
        requires_order_confirmation(
            totals["total_amount"],
            HIGH_VALUE_LIMIT
        )
        and high_value_confirmed is not True
    ):
        raise ValueError(
            "This order exceeds ₹2,000. "
            "Please provide additional confirmation."
        )

    # Final food safety validation.
    profile = get_user_profile(user)

    cart_items = []

    for item in cart.items:
        dish = item.dish

        cart_items.append({
            "dish": {
                "id": dish.id,
                "name": dish.name,
                "description": dish.description,
                "diet_type": dish.diet_type,
                "ingredients": parse_json_list(dish.ingredients),
                "allergens": parse_json_list(dish.allergens),
                "is_available": dish.is_available
            },
            "quantity": item.quantity
        })

    final_validation = validate_order_before_placement(
        cart_items=cart_items,
        user_profile=profile,
        total_amount=totals["total_amount"]
    )

    if not final_validation["approved"]:
        raise ValueError(
            "Order safety validation failed: "
            + json.dumps(final_validation["violations"])
        )

    restaurant = cart.restaurant

    order = Order(
        order_number=create_order_number(),
        user_id=user.id,
        restaurant_id=restaurant.id,
        subtotal=totals["subtotal"],
        delivery_fee=totals["delivery_fee"],
        tax=totals["tax"],
        total_amount=totals["total_amount"],
        status="placed",
        payment_status="pending",
        delivery_address=delivery_address.strip(),
        estimated_delivery_minutes=(
            restaurant.delivery_time
            or settings.DEFAULT_DELIVERY_MINUTES
        )
    )

    db.add(order)
    db.flush()

    for cart_item in cart.items:
        dish = cart_item.dish

        order_item = OrderItem(
            order_id=order.id,
            dish_id=dish.id,
            dish_name=dish.name,
            quantity=cart_item.quantity,
            unit_price=float(cart_item.unit_price),
            total_price=round(
                float(cart_item.unit_price) * cart_item.quantity,
                2
            )
        )

        db.add(order_item)

    cart.status = "completed"

    try:
        db.commit()
        db.refresh(order)

    except Exception:
        db.rollback()
        raise ValueError(
            "Order could not be placed. Please try again."
        )

    order = (
        db.query(Order)
        .options(
            joinedload(Order.restaurant),
            joinedload(Order.items)
        )
        .filter(Order.id == order.id)
        .first()
    )

    return {
        "success": True,
        "message": "Your order has been placed successfully!",
        "order": serialize_order(order)
    }


# ============================================================
# TRACK ORDER
# ============================================================

def track_order(
    db: Session,
    current_user: dict,
    order_number: str
) -> dict:
    """Track order status belonging to the authenticated customer."""

    user = resolve_user(db, current_user)

    order = get_order_for_user(
        db,
        user.id,
        order_number
    )

    if order is None:
        raise ValueError("Order not found.")

    status_messages = {
        "placed": "Your order has been received.",
        "confirmed": "Restaurant has confirmed your order.",
        "preparing": "Your food is being prepared.",
        "ready": "Your order is ready for pickup.",
        "out_for_delivery": "Your order is on its way.",
        "delivered": "Your order has been delivered.",
        "cancelled": "Your order has been cancelled."
    }

    return {
        "success": True,
        "order_number": order.order_number,
        "restaurant_name": order.restaurant.name,
        "status": order.status,
        "message": status_messages.get(
            order.status,
            "Order status is being updated."
        ),
        "estimated_delivery_minutes": order.estimated_delivery_minutes,
        "updated_at": order.updated_at.isoformat()
    }


# ============================================================
# CANCEL ORDER
# ============================================================

def cancel_order(
    db: Session,
    current_user: dict,
    order_number: str,
    reason: str = "Cancelled by customer"
) -> dict:
    """Cancel an order if it has not entered preparation."""

    user = resolve_user(db, current_user)

    order = get_order_for_user(
        db,
        user.id,
        order_number
    )

    if order is None:
        raise ValueError("Order not found.")

    if order.status not in CANCELLABLE_STATUSES:
        raise ValueError(
            f"Order cannot be cancelled in its current status: "
            f"{order.status}."
        )

    order.status = "cancelled"

    order.cancellation_reason = (
        reason.strip()[:500]
        if reason
        else "Cancelled by customer"
    )

    order.payment_status = (
        "refund_pending"
        if order.payment_status == "paid"
        else "cancelled"
    )

    try:
        db.commit()

    except Exception:
        db.rollback()
        raise ValueError("Unable to cancel order.")

    return {
        "success": True,
        "message": "Your order has been cancelled.",
        "order_number": order.order_number,
        "status": order.status,
        "payment_status": order.payment_status
    }


# ============================================================
# ORDER HISTORY
# ============================================================

def get_order_history(
    db: Session,
    current_user: dict,
    limit: int = 20
) -> list[dict]:
    """Return recent orders belonging to the customer."""

    user = resolve_user(db, current_user)

    limit = max(1, min(limit, 100))

    orders = (
        db.query(Order)
        .options(
            joinedload(Order.restaurant),
            joinedload(Order.items)
        )
        .filter(Order.user_id == user.id)
        .order_by(Order.created_at.desc())
        .limit(limit)
        .all()
    )

    return [
        serialize_order(order)
        for order in orders
    ]


# ============================================================
# ORDER STATUS SIMULATOR
# ============================================================

def advance_order_status(
    db: Session,
    order_number: str
) -> dict:
    """Advance an order to its next simulated status."""

    order = (
        db.query(Order)
        .options(joinedload(Order.restaurant))
        .filter(Order.order_number == order_number)
        .first()
    )

    if order is None:
        raise ValueError("Order not found.")

    transitions = {
        "placed": "confirmed",
        "confirmed": "preparing",
        "preparing": "ready",
        "ready": "out_for_delivery",
        "out_for_delivery": "delivered"
    }

    previous_status = order.status
    next_status = transitions.get(previous_status)

    if next_status is None:
        raise ValueError(
            f"Order cannot advance from status '{previous_status}'."
        )

    order.status = next_status

    if next_status == "delivered":
        order.estimated_delivery_minutes = 0
    else:
        order.estimated_delivery_minutes = max(
            0,
            order.estimated_delivery_minutes - 5
        )

    try:
        db.commit()

    except Exception:
        db.rollback()
        raise ValueError("Unable to update order status.")

    return {
        "success": True,
        "order_number": order.order_number,
        "previous_status": previous_status,
        "current_status": order.status,
        "message": f"Order status updated to {order.status}."
    }
