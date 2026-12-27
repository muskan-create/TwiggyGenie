"""
TwiggyGenie - Cart Service

Features:
1. Create and retrieve customer carts.
2. Add dishes to cart.
3. Update item quantities.
4. Remove dishes from cart.
5. Clear cart.
6. Calculate subtotal, delivery fee, tax and total.
7. Enforce dietary and allergen restrictions.
8. Prevent mixing dishes from different restaurants.
9. Persist cart data in SQLite.
"""

import hashlib
import json
from typing import Optional

from sqlalchemy.orm import Session, joinedload

from app.models import User, Restaurant, Dish, Cart, CartItem
from app.guardrails import check_dish_safety


# ============================================================
# CONSTANTS
# ============================================================

TAX_RATE = 0.05
MAX_ITEM_QUANTITY = 50


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def parse_json_list(value) -> list[str]:
    """Convert JSON text into a Python list."""

    if not value:
        return []

    if isinstance(value, list):
        return value

    try:
        result = json.loads(value)

        return result if isinstance(result, list) else []

    except (ValueError, TypeError):
        return []


def get_user_profile(user: User) -> dict:
    """Build a customer safety profile from the database."""

    return {
        "id": user.id,
        "diet": user.diet,
        "allergens": parse_json_list(user.allergens),
        "city": user.city,
        "budget": float(user.budget)
    }


def resolve_user(
    db: Session,
    current_user: dict
) -> User:
    """
    Resolve an authenticated user to a database user.

    Evaluation users are persisted using a deterministic
    internal email derived from their evaluation profile.
    """

    if current_user.get("token_type") == "evaluation":

        profile_data = {
            "diet": current_user.get("diet", "veg"),
            "allergens": sorted(
                current_user.get("allergens", [])
            ),
            "city": current_user.get("city", "Kanpur"),
            "budget": current_user.get("budget", 500)
        }

        canonical = json.dumps(
            profile_data,
            sort_keys=True
        )

        profile_hash = hashlib.sha256(
            canonical.encode("utf-8")
        ).hexdigest()

        internal_email = (
            f"eval-{profile_hash}@twiggy.local"
        )

        user = db.query(User).filter(
            User.email == internal_email
        ).first()

        if user is None:

            user = User(
                name="Evaluation Customer",
                email=internal_email,
                diet=profile_data["diet"],
                allergens=json.dumps(
                    profile_data["allergens"]
                ),
                city=profile_data["city"],
                budget=profile_data["budget"]
            )

            db.add(user)
            db.flush()

        return user

    try:
        user_id = int(current_user["id"])

    except (KeyError, TypeError, ValueError):
        raise ValueError("Invalid authenticated user.")

    user = db.query(User).filter(
        User.id == user_id
    ).first()

    if user is None:
        raise ValueError("Customer account not found.")

    return user


def get_active_cart(
    db: Session,
    user_id: int
) -> Optional[Cart]:
    """Retrieve the customer's active cart."""

    return (
        db.query(Cart)
        .options(
            joinedload(Cart.items).joinedload(CartItem.dish),
            joinedload(Cart.restaurant)
        )
        .filter(
            Cart.user_id == user_id,
            Cart.status == "active"
        )
        .first()
    )


def create_cart(
    db: Session,
    user_id: int,
    restaurant_id: Optional[int] = None
) -> Cart:
    """Create a new active cart."""

    cart = Cart(
        user_id=user_id,
        restaurant_id=restaurant_id,
        status="active"
    )

    db.add(cart)
    db.flush()

    return cart


def calculate_cart_totals(cart: Optional[Cart]) -> dict:
    """Calculate cart subtotal, delivery fee, tax and total."""

    if cart is None or not cart.items:

        return {
            "subtotal": 0.0,
            "delivery_fee": 0.0,
            "tax": 0.0,
            "total_amount": 0.0,
            "item_count": 0
        }

    subtotal = sum(
        item.unit_price * item.quantity
        for item in cart.items
    )

    restaurant = cart.restaurant

    delivery_fee = (
        float(restaurant.delivery_fee or 0)
        if restaurant
        else 0.0
    )

    tax = round(subtotal * TAX_RATE, 2)

    total = round(
        subtotal + delivery_fee + tax,
        2
    )

    item_count = sum(
        item.quantity
        for item in cart.items
    )

    return {
        "subtotal": round(subtotal, 2),
        "delivery_fee": round(delivery_fee, 2),
        "tax": tax,
        "total_amount": total,
        "item_count": item_count
    }


def serialize_cart(cart: Optional[Cart]) -> dict:
    """Convert the complete cart into an API-friendly dictionary."""

    if cart is None:

        return {
            "id": None,
            "restaurant_id": None,
            "restaurant_name": None,
            "items": [],
            **calculate_cart_totals(None)
        }

    items = []

    for item in cart.items:

        dish = item.dish

        if dish is None:
            continue

        items.append({
            "id": item.id,
            "dish_id": dish.id,
            "dish_name": dish.name,
            "quantity": item.quantity,
            "unit_price": round(item.unit_price, 2),
            "total_price": round(
                item.unit_price * item.quantity,
                2
            ),
            "special_instructions": item.special_instructions
        })

    totals = calculate_cart_totals(cart)

    return {
        "id": cart.id,
        "restaurant_id": cart.restaurant_id,
        "restaurant_name": (
            cart.restaurant.name
            if cart.restaurant
            else None
        ),
        "items": items,
        **totals
    }


# ============================================================
# VIEW CART
# ============================================================

def view_cart(
    db: Session,
    current_user: dict
) -> dict:
    """Return the authenticated customer's active cart."""

    user = resolve_user(db, current_user)

    cart = get_active_cart(db, user.id)

    return serialize_cart(cart)


# ============================================================
# ADD ITEM TO CART
# ============================================================

def add_to_cart(
    db: Session,
    current_user: dict,
    dish_id: int,
    quantity: int = 1,
    special_instructions: Optional[str] = None
) -> dict:
    """
    Add a dish to the customer's active cart.

    Performs availability, restaurant, quantity,
    diet and allergen validation before saving.
    """

    if quantity < 1 or quantity > MAX_ITEM_QUANTITY:
        raise ValueError(
            f"Quantity must be between 1 and {MAX_ITEM_QUANTITY}."
        )

    user = resolve_user(db, current_user)

    dish = db.query(Dish).filter(
        Dish.id == dish_id
    ).first()

    if dish is None:
        raise ValueError("Dish not found.")

    restaurant = db.query(Restaurant).filter(
        Restaurant.id == dish.restaurant_id,
        Restaurant.is_active.is_(True)
    ).first()

    if restaurant is None:
        raise ValueError("Restaurant is unavailable.")

    if not restaurant.is_open:
        raise ValueError("Restaurant is currently closed.")

    if not dish.is_available:
        raise ValueError("This dish is currently unavailable.")

    profile = get_user_profile(user)

    safety = check_dish_safety(
        {
            "id": dish.id,
            "name": dish.name,
            "description": dish.description,
            "diet_type": dish.diet_type,
            "ingredients": parse_json_list(dish.ingredients),
            "allergens": parse_json_list(dish.allergens),
            "is_available": dish.is_available
        },
        profile
    )

    if not safety["safe"]:
        raise ValueError(
            f"Food safety restriction: {safety['reason']}"
        )

    cart = get_active_cart(db, user.id)

    # One cart can contain items from only one restaurant.
    if cart and cart.restaurant_id != dish.restaurant_id:

        if cart.items:
            raise ValueError(
                "Your cart contains dishes from another restaurant. "
                "Clear your existing cart before switching restaurants."
            )

        cart.restaurant_id = dish.restaurant_id

    if cart is None:

        cart = create_cart(
            db,
            user.id,
            dish.restaurant_id
        )

    existing_item = db.query(CartItem).filter(
        CartItem.cart_id == cart.id,
        CartItem.dish_id == dish.id
    ).first()

    if existing_item:

        new_quantity = existing_item.quantity + quantity

        if new_quantity > MAX_ITEM_QUANTITY:
            raise ValueError(
                f"Maximum quantity per dish is {MAX_ITEM_QUANTITY}."
            )

        existing_item.quantity = new_quantity

        existing_item.unit_price = float(dish.price)

        if special_instructions:
            existing_item.special_instructions = (
                special_instructions[:500]
            )

    else:

        cart_item = CartItem(
            cart_id=cart.id,
            dish_id=dish.id,
            quantity=quantity,
            unit_price=float(dish.price),
            special_instructions=(
                special_instructions[:500]
                if special_instructions
                else None
            )
        )

        db.add(cart_item)

    try:
        db.commit()

    except Exception:
        db.rollback()
        raise ValueError("Unable to add item to cart.")

    updated_cart = get_active_cart(db, user.id)

    return {
        "success": True,
        "message": f"{dish.name} added to your cart.",
        "cart": serialize_cart(updated_cart)
    }


# ============================================================
# UPDATE CART ITEM
# ============================================================

def update_cart_item(
    db: Session,
    current_user: dict,
    item_id: int,
    quantity: int
) -> dict:
    """
    Update a cart item's quantity.

    Quantity zero removes the item.
    """

    if quantity < 0 or quantity > MAX_ITEM_QUANTITY:
        raise ValueError("Invalid item quantity.")

    user = resolve_user(db, current_user)

    cart = get_active_cart(db, user.id)

    if cart is None:
        raise ValueError("Your cart is empty.")

    item = db.query(CartItem).filter(
        CartItem.id == item_id,
        CartItem.cart_id == cart.id
    ).first()

    if item is None:
        raise ValueError("Cart item not found.")

    if quantity == 0:

        db.delete(item)

    else:

        dish = db.query(Dish).filter(
            Dish.id == item.dish_id
        ).first()

        if dish is None or not dish.is_available:
            raise ValueError("Dish is no longer available.")

        profile = get_user_profile(user)

        safety = check_dish_safety(
            {
                "name": dish.name,
                "description": dish.description,
                "diet_type": dish.diet_type,
                "ingredients": parse_json_list(dish.ingredients),
                "allergens": parse_json_list(dish.allergens),
                "is_available": dish.is_available
            },
            profile
        )

        if not safety["safe"]:
            raise ValueError(
                f"Food safety restriction: {safety['reason']}"
            )

        item.quantity = quantity
        item.unit_price = float(dish.price)

    try:

        db.flush()

        remaining_items = db.query(CartItem).filter(
            CartItem.cart_id == cart.id
        ).count()

        if remaining_items == 0:
            cart.status = "completed"
            cart.restaurant_id = None

        db.commit()

    except Exception:
        db.rollback()
        raise ValueError("Unable to update cart item.")

    updated_cart = get_active_cart(db, user.id)

    return {
        "success": True,
        "message": "Cart updated successfully.",
        "cart": serialize_cart(updated_cart)
    }


# ============================================================
# REMOVE ITEM FROM CART
# ============================================================

def remove_from_cart(
    db: Session,
    current_user: dict,
    item_id: int
) -> dict:
    """Remove one item from the active cart."""

    return update_cart_item(
        db=db,
        current_user=current_user,
        item_id=item_id,
        quantity=0
    )


# ============================================================
# CLEAR CART
# ============================================================

def clear_cart(
    db: Session,
    current_user: dict
) -> dict:
    """Remove all items from the active cart."""

    user = resolve_user(db, current_user)

    cart = get_active_cart(db, user.id)

    if cart is None:
        return {
            "success": True,
            "message": "Your cart is already empty.",
            "cart": serialize_cart(None)
        }

    try:

        for item in list(cart.items):
            db.delete(item)

        cart.status = "completed"
        cart.restaurant_id = None

        db.commit()

    except Exception:
        db.rollback()
        raise ValueError("Unable to clear cart.")

    return {
        "success": True,
        "message": "Your cart has been cleared.",
        "cart": serialize_cart(None)
    }


# ============================================================
# CART VALIDATION
# ============================================================

def validate_cart(
    db: Session,
    current_user: dict
) -> dict:
    """
    Revalidate every cart item before checkout.

    Rechecks availability, dietary restrictions,
    allergens and current prices.
    """

    user = resolve_user(db, current_user)

    cart = get_active_cart(db, user.id)

    if cart is None or not cart.items:
        return {
            "valid": False,
            "message": "Your cart is empty.",
            "issues": []
        }

    issues = []

    profile = get_user_profile(user)

    for item in cart.items:

        dish = db.query(Dish).filter(
            Dish.id == item.dish_id
        ).first()

        if dish is None:

            issues.append({
                "dish_id": item.dish_id,
                "issue": "Dish no longer exists."
            })

            continue

        if not dish.is_available:

            issues.append({
                "dish_id": dish.id,
                "issue": f"{dish.name} is unavailable."
            })

            continue

        safety = check_dish_safety(
            {
                "name": dish.name,
                "description": dish.description,
                "diet_type": dish.diet_type,
                "ingredients": parse_json_list(dish.ingredients),
                "allergens": parse_json_list(dish.allergens),
                "is_available": dish.is_available
            },
            profile
        )

        if not safety["safe"]:

            issues.append({
                "dish_id": dish.id,
                "issue": safety["reason"]
            })

            continue

        # Update stored price to the current menu price.
        item.unit_price = float(dish.price)

    if issues:

        db.rollback()

        return {
            "valid": False,
            "message": "Please resolve the cart issues before checkout.",
            "issues": issues
        }

    try:
        db.commit()

    except Exception:
        db.rollback()
        raise ValueError("Unable to validate cart.")

    cart = get_active_cart(db, user.id)

    totals = calculate_cart_totals(cart)

    return {
        "valid": True,
        "message": "Cart passed validation.",
        "issues": [],
        "cart": serialize_cart(cart),
        "totals": totals
    }