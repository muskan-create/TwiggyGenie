"""
TwiggyGenie - Database Models

Contains all database tables:
1. User
2. Restaurant
3. Dish
4. Cart
5. CartItem
6. Order
7. OrderItem
"""

from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Index
)

from sqlalchemy.orm import relationship

from app.database import Base


def utc_now():
    """Return current UTC datetime."""
    return datetime.now(timezone.utc)


# ============================================================
# USER MODEL
# ============================================================

class User(Base):

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)

    name = Column(String(100), nullable=True)

    email = Column(String(255), unique=True, index=True, nullable=True)

    city = Column(String(100), nullable=False, default="Kanpur")

    diet = Column(
        String(30),
        nullable=False,
        default="veg"
    )

    allergens = Column(Text, nullable=False, default="[]")

    budget = Column(Float, nullable=False, default=500.0)

    created_at = Column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )

    carts = relationship(
        "Cart",
        back_populates="user",
        cascade="all, delete-orphan"
    )

    orders = relationship(
        "Order",
        back_populates="user"
    )


# ============================================================
# RESTAURANT MODEL
# ============================================================

class Restaurant(Base):

    __tablename__ = "restaurants"

    id = Column(Integer, primary_key=True, index=True)

    name = Column(String(200), nullable=False, index=True)

    description = Column(Text, nullable=True)

    city = Column(String(100), nullable=False, index=True)

    address = Column(Text, nullable=True)

    cuisine = Column(String(100), nullable=True)

    rating = Column(Float, default=0.0)

    delivery_time = Column(Integer, default=30)

    delivery_fee = Column(Float, default=0.0)

    minimum_order = Column(Float, default=0.0)

    is_open = Column(Boolean, default=True, nullable=False)

    is_active = Column(Boolean, default=True, nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        default=utc_now
    )

    dishes = relationship(
        "Dish",
        back_populates="restaurant",
        cascade="all, delete-orphan"
    )

    orders = relationship(
        "Order",
        back_populates="restaurant"
    )


# ============================================================
# DISH MODEL
# ============================================================

class Dish(Base):

    __tablename__ = "dishes"

    id = Column(Integer, primary_key=True, index=True)

    restaurant_id = Column(
        Integer,
        ForeignKey("restaurants.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    name = Column(String(200), nullable=False, index=True)

    description = Column(Text, nullable=True)

    category = Column(String(100), nullable=True)

    price = Column(Float, nullable=False)

    diet_type = Column(
        String(30),
        nullable=False,
        default="veg"
    )

    allergens = Column(Text, nullable=False, default="[]")

    ingredients = Column(Text, nullable=False, default="[]")

    is_available = Column(Boolean, default=True, nullable=False)

    is_popular = Column(Boolean, default=False)

    preparation_time = Column(Integer, default=15)

    restaurant = relationship(
        "Restaurant",
        back_populates="dishes"
    )

    cart_items = relationship(
        "CartItem",
        back_populates="dish"
    )

    order_items = relationship(
        "OrderItem",
        back_populates="dish"
    )


# ============================================================
# CART MODEL
# ============================================================

class Cart(Base):

    __tablename__ = "carts"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    restaurant_id = Column(
        Integer,
        ForeignKey("restaurants.id"),
        nullable=True
    )

    status = Column(
        String(30),
        default="active",
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        default=utc_now
    )

    updated_at = Column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now
    )

    user = relationship(
        "User",
        back_populates="carts"
    )

    items = relationship(
        "CartItem",
        back_populates="cart",
        cascade="all, delete-orphan"
    )

    restaurant = relationship("Restaurant")


# ============================================================
# CART ITEM MODEL
# ============================================================

class CartItem(Base):

    __tablename__ = "cart_items"

    id = Column(Integer, primary_key=True, index=True)

    cart_id = Column(
        Integer,
        ForeignKey("carts.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    dish_id = Column(
        Integer,
        ForeignKey("dishes.id"),
        nullable=False
    )

    quantity = Column(Integer, nullable=False, default=1)

    unit_price = Column(Float, nullable=False)

    special_instructions = Column(Text, nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        default=utc_now
    )

    cart = relationship(
        "Cart",
        back_populates="items"
    )

    dish = relationship(
        "Dish",
        back_populates="cart_items"
    )

    __table_args__ = (
        UniqueConstraint(
            "cart_id",
            "dish_id",
            name="unique_cart_dish"
        ),
    )


# ============================================================
# ORDER MODEL
# ============================================================

class Order(Base):

    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)

    order_number = Column(
        String(50),
        unique=True,
        nullable=False,
        index=True
    )

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    restaurant_id = Column(
        Integer,
        ForeignKey("restaurants.id"),
        nullable=False
    )

    subtotal = Column(Float, nullable=False)

    delivery_fee = Column(Float, default=0.0)

    tax = Column(Float, default=0.0)

    total_amount = Column(Float, nullable=False)

    status = Column(
        String(30),
        default="placed",
        nullable=False
    )

    payment_status = Column(
        String(30),
        default="pending"
    )

    delivery_address = Column(Text, nullable=True)

    estimated_delivery_minutes = Column(Integer, default=30)

    cancellation_reason = Column(Text, nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )

    updated_at = Column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now
    )

    user = relationship(
        "User",
        back_populates="orders"
    )

    restaurant = relationship(
        "Restaurant",
        back_populates="orders"
    )

    items = relationship(
        "OrderItem",
        back_populates="order",
        cascade="all, delete-orphan"
    )


# ============================================================
# ORDER ITEM MODEL
# ============================================================

class OrderItem(Base):

    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True, index=True)

    order_id = Column(
        Integer,
        ForeignKey("orders.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    dish_id = Column(
        Integer,
        ForeignKey("dishes.id"),
        nullable=False
    )

    dish_name = Column(String(200), nullable=False)

    quantity = Column(Integer, nullable=False)

    unit_price = Column(Float, nullable=False)

    total_price = Column(Float, nullable=False)

    order = relationship(
        "Order",
        back_populates="items"
    )

    dish = relationship(
        "Dish",
        back_populates="order_items"
    )


# ============================================================
# DATABASE INDEXES
# ============================================================

Index(
    "idx_restaurant_city_open",
    Restaurant.city,
    Restaurant.is_open
)

Index(
    "idx_dish_restaurant_available",
    Dish.restaurant_id,
    Dish.is_available
)

Index(
    "idx_order_user_created",
    Order.user_id,
    Order.created_at
)