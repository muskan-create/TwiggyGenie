"""
TwiggyGenie - MCP Tool Service

Central service layer connecting AI tools
with restaurant, cart and order services.
"""

from sqlalchemy.orm import Session

from app.restaurant_service import (
    search_restaurants as restaurant_search,
    get_restaurant_menu,
    get_restaurant
)

from app.cart_service import (
    add_to_cart as cart_add,
    view_cart as cart_view
)

from app.order_service import (
    preview_order as order_preview,
    place_order as order_place,
    track_order as order_track,
    cancel_order as order_cancel
)


# ============================================================
# RESPONSE HELPERS
# ============================================================

def success_response(data: dict) -> dict:
    return {
        "success": True,
        "data": data
    }


def error_response(message: str) -> dict:
    return {
        "success": False,
        "error": str(message)
    }


# ============================================================
# TOOL 1: SEARCH RESTAURANTS
# ============================================================

def search_restaurants(
    db: Session,
    current_user: dict,
    city: str | None = None,
    cuisine: str | None = None,
    query: str | None = None,
    limit: int = 10
) -> dict:

    try:
        city = city or current_user.get("city")

        if not city:
            return error_response(
                "Please provide your city to find restaurants."
            )

        limit = max(1, min(int(limit), 30))

        restaurants = restaurant_search(
            db=db,
            city=city,
            cuisine=cuisine,
            query=query,
            only_open=True,
            limit=limit
        )

        return success_response({
            "restaurants": restaurants,
            "count": len(restaurants),
            "city": city
        })

    except Exception as exc:
        return error_response(exc)


# ============================================================
# TOOL 2: GET MENU
# ============================================================

def get_menu(
    db: Session,
    current_user: dict,
    restaurant_id: int,
    category: str | None = None,
    max_price: float | None = None
) -> dict:

    try:
        restaurant = get_restaurant(
            db=db,
            restaurant_id=restaurant_id
        )

        if restaurant is None:
            return error_response("Restaurant not found.")

        menu = get_restaurant_menu(
            db=db,
            restaurant_id=restaurant_id,
            user_profile=current_user,
            category=category,
            max_price=max_price
        )

        if not menu.get("success", False):
            return error_response(
                menu.get("message", "Unable to retrieve menu.")
            )

        dishes = menu.get("dishes", [])

        return success_response({
            "restaurant": restaurant,
            "dishes": dishes,
            "count": len(dishes),
            "message": menu.get("message")
        })

    except Exception as exc:
        return error_response(exc)


# ============================================================
# TOOL 3: ADD TO CART
# ============================================================

def add_to_cart(
    db: Session,
    current_user: dict,
    dish_id: int,
    quantity: int = 1,
    instructions: str | None = None
) -> dict:

    try:
        if quantity < 1 or quantity > 50:
            return error_response(
                "Quantity must be between 1 and 50."
            )

        result = cart_add(
            db=db,
            current_user=current_user,
            dish_id=dish_id,
            quantity=quantity,
            special_instructions=instructions
        )

        if isinstance(result, dict) and result.get("success") is False:
            return error_response(
                result.get("message", "Unable to add item to cart.")
            )

        return success_response(result)

    except Exception as exc:
        return error_response(exc)


# ============================================================
# TOOL 4: VIEW CART
# ============================================================

def view_cart(
    db: Session,
    current_user: dict
) -> dict:

    try:
        result = cart_view(
            db=db,
            current_user=current_user
        )

        if isinstance(result, dict) and result.get("success") is False:
            return error_response(
                result.get("message", "Unable to retrieve cart.")
            )

        return success_response(result)

    except Exception as exc:
        return error_response(exc)


# ============================================================
# TOOL 5: PREVIEW ORDER
# ============================================================

def preview_order(
    db: Session,
    current_user: dict,
    delivery_address: str
) -> dict:

    try:
        if not delivery_address or len(delivery_address.strip()) < 5:
            return error_response(
                "Please provide a valid delivery address."
            )

        result = order_preview(
            db=db,
            current_user=current_user,
            delivery_address=delivery_address.strip()
        )

        if isinstance(result, dict) and result.get("success") is False:
            return error_response(
                result.get("message", "Unable to preview order.")
            )

        return success_response(result)

    except Exception as exc:
        return error_response(exc)


# ============================================================
# TOOL 6: PLACE ORDER
# ============================================================

def place_order(
    db: Session,
    current_user: dict,
    confirmation_id: str,
    delivery_address: str,
    confirmed: bool = False,
    high_value_confirmed: bool = False
) -> dict:

    try:
        if confirmed is not True:
            return error_response(
                "Please explicitly confirm the order before placement."
            )

        if not confirmation_id:
            return error_response(
                "A valid order confirmation ID is required."
            )

        result = order_place(
            db=db,
            current_user=current_user,
            confirmation_id=confirmation_id,
            confirmed=confirmed,
            delivery_address=delivery_address,
            high_value_confirmed=high_value_confirmed
        )

        if isinstance(result, dict) and result.get("success") is False:
            return error_response(
                result.get("message", "Unable to place order.")
            )

        return success_response(result)

    except TypeError as exc:
        return error_response(
            f"Order service integration error: {exc}"
        )

    except Exception as exc:
        return error_response(exc)


# ============================================================
# TOOL 7: TRACK ORDER
# ============================================================

def track_order(
    db: Session,
    current_user: dict,
    order_number: str
) -> dict:

    try:
        if not order_number:
            return error_response(
                "Please provide an order number."
            )

        result = order_track(
            db=db,
            current_user=current_user,
            order_number=order_number
        )

        return success_response(result)

    except Exception as exc:
        return error_response(exc)


# ============================================================
# TOOL 8: CANCEL ORDER
# ============================================================

def cancel_order(
    db: Session,
    current_user: dict,
    order_number: str,
    reason: str = "Cancelled by customer"
) -> dict:

    try:
        if not order_number:
            return error_response(
                "Please provide an order number."
            )

        result = order_cancel(
            db=db,
            current_user=current_user,
            order_number=order_number,
            reason=reason
        )

        return success_response(result)

    except Exception as exc:
        return error_response(exc)


# ============================================================
# MCP TOOL REGISTRY
# ============================================================

TOOL_NAMES = [
    "search_restaurants",
    "get_menu",
    "add_to_cart",
    "view_cart",
    "preview_order",
    "place_order",
    "track_order",
    "cancel_order"
]


def get_tool_names() -> list[str]:
    return TOOL_NAMES.copy()