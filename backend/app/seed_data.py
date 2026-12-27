"""
TwiggyGenie - Sample Database Seeder

Creates sample restaurants and dishes for local testing.
Existing records are not duplicated.
"""

from sqlalchemy.orm import Session

from app.database import SessionLocal, Base, engine
from app.models import Restaurant, Dish


SAMPLE_RESTAURANTS = [
    {
        "name": "Spice Garden",
        "description": "Indian restaurant serving fresh meals.",
        "city": "Kanpur",
        "address": "Mall Road, Kanpur",
        "cuisine": "Indian",
        "rating": 4.5,
        "delivery_time": 30,
        "delivery_fee": 30,
        "minimum_order": 100,
        "dishes": [
            {
                "name": "Paneer Butter Masala",
                "description": "Paneer cooked in creamy tomato gravy.",
                "category": "Main Course",
                "price": 220,
                "diet_type": "veg",
                "ingredients": ["paneer", "tomato", "cream", "butter"],
                "allergens": ["dairy"],
                "is_popular": True
            },
            {
                "name": "Dal Tadka",
                "description": "Yellow lentils with Indian spices.",
                "category": "Main Course",
                "price": 150,
                "diet_type": "veg",
                "ingredients": ["lentils", "tomato", "spices"],
                "allergens": [],
                "is_popular": True
            },
            {
                "name": "Veg Biryani",
                "description": "Vegetable rice with aromatic spices.",
                "category": "Rice",
                "price": 180,
                "diet_type": "veg",
                "ingredients": ["rice", "vegetables", "spices"],
                "allergens": [],
                "is_popular": True
            }
        ]
    },
    {
        "name": "Green Bowl",
        "description": "Healthy vegetarian food.",
        "city": "Kanpur",
        "address": "Swaroop Nagar, Kanpur",
        "cuisine": "Healthy",
        "rating": 4.7,
        "delivery_time": 25,
        "delivery_fee": 20,
        "minimum_order": 80,
        "dishes": [
            {
                "name": "Paneer Salad",
                "description": "Fresh salad with paneer.",
                "category": "Salad",
                "price": 160,
                "diet_type": "veg",
                "ingredients": ["paneer", "lettuce", "cucumber"],
                "allergens": ["dairy"],
                "is_popular": True
            },
            {
                "name": "Fruit Bowl",
                "description": "Fresh seasonal fruits.",
                "category": "Healthy",
                "price": 100,
                "diet_type": "veg",
                "ingredients": ["apple", "banana", "papaya"],
                "allergens": [],
                "is_popular": True
            }
        ]
    },
    {
        "name": "Dragon Wok",
        "description": "Chinese and Asian food.",
        "city": "Kanpur",
        "address": "Kakadeo, Kanpur",
        "cuisine": "Chinese",
        "rating": 4.3,
        "delivery_time": 35,
        "delivery_fee": 35,
        "minimum_order": 120,
        "dishes": [
            {
                "name": "Veg Hakka Noodles",
                "description": "Stir fried noodles with vegetables.",
                "category": "Noodles",
                "price": 170,
                "diet_type": "veg",
                "ingredients": ["noodles", "vegetables", "soy sauce"],
                "allergens": ["soy", "gluten"],
                "is_popular": True
            },
            {
                "name": "Chicken Fried Rice",
                "description": "Fried rice with chicken.",
                "category": "Rice",
                "price": 210,
                "diet_type": "nonveg",
                "ingredients": ["rice", "chicken", "egg"],
                "allergens": ["eggs"],
                "is_popular": True
            }
        ]
    },
    {
        "name": "Pizza Corner",
        "description": "Freshly prepared pizzas.",
        "city": "Kanpur",
        "address": "Civil Lines, Kanpur",
        "cuisine": "Italian",
        "rating": 4.4,
        "delivery_time": 30,
        "delivery_fee": 25,
        "minimum_order": 150,
        "dishes": [
            {
                "name": "Margherita Pizza",
                "description": "Classic cheese pizza.",
                "category": "Pizza",
                "price": 199,
                "diet_type": "veg",
                "ingredients": ["cheese", "tomato", "flour"],
                "allergens": ["dairy", "gluten"],
                "is_popular": True
            },
            {
                "name": "Farmhouse Pizza",
                "description": "Pizza topped with fresh vegetables.",
                "category": "Pizza",
                "price": 299,
                "diet_type": "veg",
                "ingredients": ["cheese", "capsicum", "onion", "flour"],
                "allergens": ["dairy", "gluten"],
                "is_popular": True
            }
        ]
    }
]


def seed_database():

    Base.metadata.create_all(bind=engine)

    db: Session = SessionLocal()

    restaurant_count = 0
    dish_count = 0

    try:

        for restaurant_data in SAMPLE_RESTAURANTS:

            dishes_data = restaurant_data["dishes"]

            restaurant = (
                db.query(Restaurant)
                .filter(
                    Restaurant.name == restaurant_data["name"],
                    Restaurant.city == restaurant_data["city"]
                )
                .first()
            )

            if restaurant is None:

                restaurant = Restaurant(
                    name=restaurant_data["name"],
                    description=restaurant_data["description"],
                    city=restaurant_data["city"],
                    address=restaurant_data["address"],
                    cuisine=restaurant_data["cuisine"],
                    rating=restaurant_data["rating"],
                    delivery_time=restaurant_data["delivery_time"],
                    delivery_fee=restaurant_data["delivery_fee"],
                    minimum_order=restaurant_data["minimum_order"],
                    is_open=True,
                    is_active=True
                )

                db.add(restaurant)
                db.flush()

                restaurant_count += 1

            for dish_data in dishes_data:

                existing_dish = (
                    db.query(Dish)
                    .filter(
                        Dish.restaurant_id == restaurant.id,
                        Dish.name == dish_data["name"]
                    )
                    .first()
                )

                if existing_dish:
                    continue

                dish = Dish(
                    restaurant_id=restaurant.id,
                    name=dish_data["name"],
                    description=dish_data["description"],
                    category=dish_data["category"],
                    price=dish_data["price"],
                    diet_type=dish_data["diet_type"],
                    ingredients=__import__("json").dumps(
                        dish_data["ingredients"]
                    ),
                    allergens=__import__("json").dumps(
                        dish_data["allergens"]
                    ),
                    is_available=True,
                    is_popular=dish_data["is_popular"],
                    preparation_time=15
                )

                db.add(dish)
                dish_count += 1

        db.commit()

        return {
            "success": True,
            "restaurants_added": restaurant_count,
            "dishes_added": dish_count
        }

    except Exception:

        db.rollback()
        raise

    finally:

        db.close()


if __name__ == "__main__":

    result = seed_database()

    print("TwiggyGenie sample database created.")
    print(result)