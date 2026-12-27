"""
TwiggyGenie - Pydantic Schemas

Validates incoming API requests and outgoing responses.
"""

from datetime import datetime
from typing import Optional, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    EmailStr,
    field_validator
)


# ============================================================
# COMMON SCHEMAS
# ============================================================

class BaseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ============================================================
# USER PROFILE SCHEMAS
# ============================================================

class UserProfileCreate(BaseModel):

    name: Optional[str] = Field(default=None, max_length=100)

    email: Optional[EmailStr] = None

    diet: Literal[
        "veg",
        "jain",
        "eggetarian",
        "nonveg"
    ] = "veg"

    allergens: list[str] = Field(default_factory=list)

    city: str = Field(default="Kanpur", min_length=2, max_length=100)

    budget: float = Field(default=500, gt=0, le=100000)

    @field_validator("allergens")
    @classmethod
    def normalize_allergens(cls, values):
        return sorted(set(
            item.strip().lower()
            for item in values
            if item.strip()
        ))

    @field_validator("city")
    @classmethod
    def normalize_city(cls, value):
        return value.strip().title()


class UserProfileResponse(BaseSchema):

    id: int

    name: Optional[str]

    email: Optional[str]

    diet: str

    allergens: list[str] = Field(default_factory=list)

    city: str

    budget: float


class EvalTokenRequest(BaseModel):

    diet: Literal[
        "veg",
        "jain",
        "eggetarian",
        "nonveg"
    ] = "veg"

    allergens: list[str] = Field(default_factory=list)

    city: str = Field(default="Kanpur", min_length=2, max_length=100)

    budget: float = Field(default=500, gt=0, le=100000)


class EvalTokenResponse(BaseModel):

    token: str

    token_type: str = "bearer"

    expires_in: int


# ============================================================
# RESTAURANT SCHEMAS
# ============================================================

class RestaurantCreate(BaseModel):

    name: str = Field(min_length=2, max_length=200)

    description: Optional[str] = None

    city: str = Field(min_length=2, max_length=100)

    address: Optional[str] = None

    cuisine: Optional[str] = None

    rating: float = Field(default=0, ge=0, le=5)

    delivery_time: int = Field(default=30, gt=0)

    delivery_fee: float = Field(default=0, ge=0)

    minimum_order: float = Field(default=0, ge=0)

    is_open: bool = True


class RestaurantResponse(BaseSchema):

    id: int

    name: str

    description: Optional[str]

    city: str

    address: Optional[str]

    cuisine: Optional[str]

    rating: float

    delivery_time: int

    delivery_fee: float

    minimum_order: float

    is_open: bool


# ============================================================
# DISH SCHEMAS
# ============================================================

class DishCreate(BaseModel):

    restaurant_id: int

    name: str = Field(min_length=2, max_length=200)

    description: Optional[str] = None

    category: Optional[str] = None

    price: float = Field(gt=0)

    diet_type: Literal[
        "veg",
        "jain",
        "eggetarian",
        "nonveg"
    ] = "veg"

    allergens: list[str] = Field(default_factory=list)

    ingredients: list[str] = Field(default_factory=list)

    is_available: bool = True

    is_popular: bool = False

    preparation_time: int = Field(default=15, gt=0)


class DishResponse(BaseSchema):

    id: int

    restaurant_id: int

    name: str

    description: Optional[str]

    category: Optional[str]

    price: float

    diet_type: str

    allergens: list[str] = Field(default_factory=list)

    ingredients: list[str] = Field(default_factory=list)

    is_available: bool

    is_popular: bool

    preparation_time: int


# ============================================================
# CART SCHEMAS
# ============================================================

class AddToCartRequest(BaseModel):

    dish_id: int = Field(gt=0)

    quantity: int = Field(default=1, ge=1, le=50)

    special_instructions: Optional[str] = Field(
        default=None,
        max_length=500
    )


class UpdateCartItemRequest(BaseModel):

    quantity: int = Field(ge=0, le=50)


class CartItemResponse(BaseModel):

    id: int

    dish_id: int

    dish_name: str

    quantity: int

    unit_price: float

    total_price: float

    special_instructions: Optional[str] = None


class CartResponse(BaseModel):

    id: Optional[int] = None

    restaurant_id: Optional[int] = None

    restaurant_name: Optional[str] = None

    items: list[CartItemResponse] = Field(default_factory=list)

    subtotal: float = 0

    delivery_fee: float = 0

    tax: float = 0

    total_amount: float = 0

    item_count: int = 0


# ============================================================
# ORDER SCHEMAS
# ============================================================

class PreviewOrderRequest(BaseModel):

    delivery_address: str = Field(
        min_length=5,
        max_length=500
    )


class PlaceOrderRequest(BaseModel):

    confirmation_id: str = Field(min_length=10)

    confirmed: bool = True


class OrderItemResponse(BaseModel):

    dish_name: str

    quantity: int

    unit_price: float

    total_price: float


class OrderResponse(BaseModel):

    id: int

    order_number: str

    restaurant_name: str

    status: str

    subtotal: float

    delivery_fee: float

    tax: float

    total_amount: float

    delivery_address: Optional[str]

    estimated_delivery_minutes: int

    payment_status: str

    items: list[OrderItemResponse] = Field(default_factory=list)

    created_at: datetime


# ============================================================
# ORDER TRACKING SCHEMAS
# ============================================================

class OrderTrackingResponse(BaseModel):

    order_number: str

    status: str

    restaurant_name: str

    estimated_delivery_minutes: int

    message: str

    updated_at: datetime


# ============================================================
# AI CHAT SCHEMAS
# ============================================================

class ChatMessage(BaseModel):

    role: Literal["user", "assistant"]

    content: str = Field(min_length=1, max_length=5000)


class ChatRequest(BaseModel):

    message: str = Field(min_length=1, max_length=5000)

    conversation_id: Optional[str] = None


class ToolCallResponse(BaseModel):

    tool_name: str

    arguments: dict = Field(default_factory=dict)

    result: Optional[dict] = None

    status: Literal[
        "success",
        "error",
        "pending"
    ] = "success"


class ChatResponse(BaseModel):

    conversation_id: str

    reply: str

    tool_calls: list[ToolCallResponse] = Field(
        default_factory=list
    )

    requires_confirmation: bool = False

    cart: Optional[CartResponse] = None


# ============================================================
# COMMON API RESPONSES
# ============================================================

class MessageResponse(BaseModel):

    success: bool = True

    message: str


class ErrorResponse(BaseModel):

    success: bool = False

    error: str

    detail: Optional[str] = None


class HealthResponse(BaseModel):

    status: str

    application: str

    version: str

    database: str

    ai_configured: bool