"""
TwiggyGenie - REST API Routes

Provides:
- Health endpoint
- Restaurant search
- Menu access
- Cart operations
- Order preview
- Order placement
- Order tracking
- Order cancellation
- AI chat
"""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from sqlalchemy.orm import Session

from app.database import get_db

from app.security import get_current_user

from app.chat_service import chat_service

from app.tool_service import (
    search_restaurants,
    get_menu,
    add_to_cart,
    view_cart,
    preview_order,
    place_order,
    track_order,
    cancel_order
)


router = APIRouter(
    prefix="/api",
    tags=["TwiggyGenie API"]
)


# ============================================================
# REQUEST MODELS
# ============================================================

class RestaurantSearchRequest(BaseModel):

    city: str | None = None

    cuisine: str | None = None

    query: str | None = None

    limit: int = Field(default=10, ge=1, le=30)


class AddToCartRequest(BaseModel):

    dish_id: int

    quantity: int = Field(default=1, ge=1, le=50)

    instructions: str | None = None


class PreviewRequest(BaseModel):

    delivery_address: str = Field(min_length=5)


class PlaceOrderRequest(BaseModel):

    confirmation_id: str

    delivery_address: str

    confirmed: bool = False


class TrackOrderRequest(BaseModel):

    order_number: str


class CancelOrderRequest(BaseModel):

    order_number: str

    reason: str = "Cancelled by customer"


class ChatRequestBody(BaseModel):

    message: str = Field(min_length=1, max_length=4000)

    history: list[dict] = Field(default_factory=list)


# ============================================================
# RESPONSE HELPER
# ============================================================

def handle_result(result: dict):

    if not result.get("success"):

        raise HTTPException(
            status_code=400,
            detail=result.get("error", "Request failed.")
        )

    return result.get("data", result)


# ============================================================
# HEALTH
# ============================================================

@router.get("/health")
def health_check():

    return {
        "success": True,
        "application": "TwiggyGenie",
        "status": "running"
    }


# ============================================================
# RESTAURANTS
# ============================================================

@router.get("/restaurants")
def restaurants(
    city: str | None = None,
    cuisine: str | None = None,
    query: str | None = None,
    limit: int = 10,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):

    result = search_restaurants(
        db=db,
        current_user=current_user,
        city=city,
        cuisine=cuisine,
        query=query,
        limit=limit
    )

    return handle_result(result)


# ============================================================
# MENU
# ============================================================

@router.get("/restaurants/{restaurant_id}/menu")
def restaurant_menu(
    restaurant_id: int,
    category: str | None = None,
    max_price: float | None = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):

    result = get_menu(
        db=db,
        current_user=current_user,
        restaurant_id=restaurant_id,
        category=category,
        max_price=max_price
    )

    return handle_result(result)


# ============================================================
# CART
# ============================================================

@router.post("/cart/add")
def add_cart_item(
    request: AddToCartRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):

    result = add_to_cart(
        db=db,
        current_user=current_user,
        dish_id=request.dish_id,
        quantity=request.quantity,
        instructions=request.instructions
    )

    return handle_result(result)


@router.get("/cart")
def get_cart(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):

    result = view_cart(
        db=db,
        current_user=current_user
    )

    return handle_result(result)


# ============================================================
# ORDER PREVIEW
# ============================================================

@router.post("/orders/preview")
def order_preview(
    request: PreviewRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):

    result = preview_order(
        db=db,
        current_user=current_user,
        delivery_address=request.delivery_address
    )

    return handle_result(result)


# ============================================================
# PLACE ORDER
# ============================================================

@router.post("/orders/place")
def order_placement(
    request: PlaceOrderRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):

    result = place_order(
        db=db,
        current_user=current_user,
        confirmation_id=request.confirmation_id,
        delivery_address=request.delivery_address,
        confirmed=request.confirmed
    )

    return handle_result(result)


# ============================================================
# TRACK ORDER
# ============================================================

@router.get("/orders/{order_number}")
def order_tracking(
    order_number: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):

    result = track_order(
        db=db,
        current_user=current_user,
        order_number=order_number
    )

    return handle_result(result)


# ============================================================
# CANCEL ORDER
# ============================================================

@router.post("/orders/cancel")
def order_cancellation(
    request: CancelOrderRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):

    result = cancel_order(
        db=db,
        current_user=current_user,
        order_number=request.order_number,
        reason=request.reason
    )

    return handle_result(result)


# ============================================================
# AI CHAT
# ============================================================

@router.post("/chat")
async def chat(
    request: ChatRequestBody,
    current_user: dict = Depends(get_current_user)
):

    result = await chat_service.generate_response(
        message=request.message,
        user_profile=current_user,
        history=request.history
    )

    if not result["success"]:

        raise HTTPException(
            status_code=503,
            detail=result["message"]
        )

    return result