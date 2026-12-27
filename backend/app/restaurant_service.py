"""
TwiggyGenie - Restaurant Service

Features:
1. Search restaurants by city and name.
2. Filter open restaurants.
3. Retrieve restaurant menus.
4. Search dishes by name and category.
5. Apply dietary and allergen safety filters.
6. Filter dishes by budget.
7. Return structured restaurant and menu data.
"""

import json
from typing import Optional

from sqlalchemy.orm import Session
from sqlalchemy import or_

from app.models import Restaurant, Dish
from app.guardrails import (
    check_dish_safety,
    filter_safe_dishes
)


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def parse_json_list(value) -> list:
    """Convert JSON database values into Python lists."""

    if value is None:
        return []

    if isinstance(value, list):
        return value

    try:
        result = json.loads(value)

        if isinstance(result, list):
            return result

        return []

    except (ValueError, TypeError):
        return []


def dish_to_dict(dish: Dish) -> dict:
    """Convert a Dish database object into a dictionary."""

    return {
        "id": dish.id,
        "restaurant_id": dish.restaurant_id,
        "name": dish.name,
        "description": dish.description,
        "category": dish.category,
        "price": float(dish.price),
        "diet_type": dish.diet_type,
        "allergens": parse_json_list(dish.allergens),
        "ingredients": parse_json_list(dish.ingredients),
        "is_available": dish.is_available,
        "is_popular": dish.is_popular,
        "preparation_time": dish.preparation_time
    }


def restaurant_to_dict(
    restaurant: Restaurant,
    include_dishes: bool = False
) -> dict:
    """Convert a Restaurant database object into a dictionary."""

    result = {
        "id": restaurant.id,
        "name": restaurant.name,
        "description": restaurant.description,
        "city": restaurant.city,
        "address": restaurant.address,
        "cuisine": restaurant.cuisine,
        "rating": float(restaurant.rating or 0),
        "delivery_time": restaurant.delivery_time,
        "delivery_fee": float(restaurant.delivery_fee or 0),
        "minimum_order": float(restaurant.minimum_order or 0),
        "is_open": restaurant.is_open,
        "is_active": restaurant.is_active
    }

    if include_dishes:
        result["dishes"] = [
            dish_to_dict(dish)
            for dish in restaurant.dishes
        ]

    return result


# ============================================================
# RESTAURANT SEARCH
# ============================================================

def search_restaurants(
    db: Session,
    city: Optional[str] = None,
    query: Optional[str] = None,
    cuisine: Optional[str] = None,
    only_open: bool = True,
    limit: int = 20
) -> list[dict]:
    """
    Search restaurants using city, name and cuisine.

    Only active restaurants are returned.
    """

    limit = max(1, min(limit, 100))

    restaurants_query = db.query(Restaurant).filter(
        Restaurant.is_active.is_(True)
    )

    if city:
        restaurants_query = restaurants_query.filter(
            Restaurant.city.ilike(city.strip())
        )

    if only_open:
        restaurants_query = restaurants_query.filter(
            Restaurant.is_open.is_(True)
        )

    if query:

        search_term = f"%{query.strip()}%"

        restaurants_query = restaurants_query.filter(
            or_(
                Restaurant.name.ilike(search_term),
                Restaurant.description.ilike(search_term),
                Restaurant.cuisine.ilike(search_term)
            )
        )

    if cuisine:

        restaurants_query = restaurants_query.filter(
            Restaurant.cuisine.ilike(f"%{cuisine.strip()}%")
        )

    restaurants = (
        restaurants_query
        .order_by(
            Restaurant.rating.desc(),
            Restaurant.name.asc()
        )
        .limit(limit)
        .all()
    )

    return [
        restaurant_to_dict(restaurant)
        for restaurant in restaurants
    ]


# ============================================================
# GET RESTAURANT BY ID
# ============================================================

def get_restaurant(
    db: Session,
    restaurant_id: int
) -> Optional[dict]:
    """Retrieve one active restaurant by its ID."""

    restaurant = db.query(Restaurant).filter(
        Restaurant.id == restaurant_id,
        Restaurant.is_active.is_(True)
    ).first()

    if restaurant is None:
        return None

    return restaurant_to_dict(restaurant)


# ============================================================
# GET RESTAURANT MENU
# ============================================================

def get_restaurant_menu(
    db: Session,
    restaurant_id: int,
    user_profile: Optional[dict] = None,
    category: Optional[str] = None,
    max_price: Optional[float] = None,
    include_unavailable: bool = False
) -> dict:
    """
    Retrieve restaurant menu.

    If a user profile is provided, unsafe dishes are excluded.
    """

    restaurant = db.query(Restaurant).filter(
        Restaurant.id == restaurant_id,
        Restaurant.is_active.is_(True)
    ).first()

    if restaurant is None:
        return {
            "success": False,
            "message": "Restaurant not found.",
            "restaurant": None,
            "dishes": []
        }

    if not restaurant.is_open:
        return {
            "success": False,
            "message": "Restaurant is currently closed.",
            "restaurant": restaurant_to_dict(restaurant),
            "dishes": []
        }

    dishes_query = db.query(Dish).filter(
        Dish.restaurant_id == restaurant_id
    )

    if not include_unavailable:
        dishes_query = dishes_query.filter(
            Dish.is_available.is_(True)
        )

    if category:
        dishes_query = dishes_query.filter(
            Dish.category.ilike(f"%{category.strip()}%")
        )

    if max_price is not None:
        dishes_query = dishes_query.filter(
            Dish.price <= max_price
        )

    dishes = dishes_query.order_by(
        Dish.is_popular.desc(),
        Dish.price.asc()
    ).all()

    dish_data = [
        dish_to_dict(dish)
        for dish in dishes
    ]

    # Apply safety filtering for a customer.
    if user_profile is not None:

        dish_data = filter_safe_dishes(
            dish_data,
            user_profile
        )

    return {
        "success": True,
        "message": "Menu retrieved successfully.",
        "restaurant": restaurant_to_dict(restaurant),
        "dishes": dish_data,
        "total_dishes": len(dish_data)
    }


# ============================================================
# SEARCH DISHES
# ============================================================

def search_dishes(
    db: Session,
    city: Optional[str] = None,
    query: Optional[str] = None,
    category: Optional[str] = None,
    user_profile: Optional[dict] = None,
    max_price: Optional[float] = None,
    restaurant_id: Optional[int] = None,
    limit: int = 30
) -> list[dict]:
    """
    Search dishes across restaurants.

    Supports:
    - Dish name
    - Category
    - City
    - Restaurant
    - Maximum price
    - Dietary restrictions
    - Allergens
    """

    limit = max(1, min(limit, 100))

    dishes_query = (
        db.query(Dish)
        .join(Restaurant)
        .filter(
            Restaurant.is_active.is_(True),
            Restaurant.is_open.is_(True),
            Dish.is_available.is_(True)
        )
    )

    if city:
        dishes_query = dishes_query.filter(
            Restaurant.city.ilike(city.strip())
        )

    if restaurant_id is not None:
        dishes_query = dishes_query.filter(
            Dish.restaurant_id == restaurant_id
        )

    if query:

        search_term = f"%{query.strip()}%"

        dishes_query = dishes_query.filter(
            or_(
                Dish.name.ilike(search_term),
                Dish.description.ilike(search_term),
                Dish.ingredients.ilike(search_term)
            )
        )

    if category:

        dishes_query = dishes_query.filter(
            Dish.category.ilike(f"%{category.strip()}%")
        )

    if max_price is not None:
        dishes_query = dishes_query.filter(
            Dish.price <= max_price
        )

    dishes = (
        dishes_query
        .order_by(
            Dish.is_popular.desc(),
            Dish.price.asc()
        )
        .limit(limit * 3 if user_profile else limit)
        .all()
    )

    results = []

    for dish in dishes:

        data = dish_to_dict(dish)

        if user_profile:

            safety = check_dish_safety(
                data,
                user_profile
            )

            if not safety["safe"]:
                continue

        restaurant = dish.restaurant

        data["restaurant"] = {
            "id": restaurant.id,
            "name": restaurant.name,
            "city": restaurant.city,
            "cuisine": restaurant.cuisine,
            "rating": float(restaurant.rating or 0),
            "delivery_time": restaurant.delivery_time,
            "delivery_fee": float(restaurant.delivery_fee or 0)
        }

        results.append(data)

        if len(results) >= limit:
            break

    return results


# ============================================================
# GET POPULAR DISHES
# ============================================================

def get_popular_dishes(
    db: Session,
    city: Optional[str] = None,
    user_profile: Optional[dict] = None,
    limit: int = 10
) -> list[dict]:
    """Return popular dishes from available restaurants."""

    return search_dishes(
        db=db,
        city=city,
        user_profile=user_profile,
        limit=limit
    )


# ============================================================
# GET RESTAURANT CATEGORIES
# ============================================================

def get_restaurant_cuisines(
    db: Session,
    city: Optional[str] = None
) -> list[str]:
    """Return distinct cuisine categories."""

    query = db.query(
        Restaurant.cuisine
    ).filter(
        Restaurant.is_active.is_(True),
        Restaurant.is_open.is_(True),
        Restaurant.cuisine.isnot(None)
    )

    if city:
        query = query.filter(
            Restaurant.city.ilike(city.strip())
        )

    cuisines = query.distinct().all()

    return sorted({
        cuisine[0]
        for cuisine in cuisines
        if cuisine[0]
    })


# ============================================================
# RESTAURANT AVAILABILITY
# ============================================================

def check_restaurant_availability(
    db: Session,
    restaurant_id: int
) -> dict:
    """Check whether a restaurant is currently accepting orders."""

    restaurant = db.query(Restaurant).filter(
        Restaurant.id == restaurant_id,
        Restaurant.is_active.is_(True)
    ).first()

    if restaurant is None:
        return {
            "available": False,
            "message": "Restaurant does not exist."
        }

    if not restaurant.is_open:
        return {
            "available": False,
            "message": "Restaurant is currently closed.",
            "restaurant_name": restaurant.name
        }

    return {
        "available": True,
        "message": "Restaurant is open and accepting orders.",
        "restaurant_name": restaurant.name,
        "delivery_time": restaurant.delivery_time
    }