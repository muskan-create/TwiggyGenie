"""
TwiggyGenie - AI Orchestrator

Connects natural language intent detection
with the backend tool services.

The orchestrator never places an order
without explicit confirmation.
"""

from sqlalchemy.orm import Session

from app.intent_router import (
    detect_intent,
    extract_quantity
)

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


class AIOrchestrator:

    def __init__(self):

        self.pending_confirmation = {}

    def process_message(
        self,
        db: Session,
        current_user: dict,
        message: str,
        context: dict | None = None
    ) -> dict:

        context = context or {}

        detected = detect_intent(message)

        intent = detected["intent"]

        tool_result = None

        if intent == "search_restaurants":

            tool_result = search_restaurants(
                db=db,
                current_user=current_user,
                city=current_user.get("city"),
                query=None,
                limit=10
            )

        elif intent == "get_menu":

            restaurant_id = context.get("restaurant_id")

            if not restaurant_id:

                return {
                    "success": True,
                    "intent": intent,
                    "message": (
                        "Which restaurant would you like to explore?"
                    ),
                    "needs_clarification": True
                }

            tool_result = get_menu(
                db=db,
                current_user=current_user,
                restaurant_id=restaurant_id
            )

        elif intent == "add_to_cart":

            dish_id = context.get("dish_id")

            if not dish_id:

                return {
                    "success": True,
                    "intent": intent,
                    "message": (
                        "Which dish would you like to add? "
                        "Please select a dish from the menu."
                    ),
                    "needs_clarification": True
                }

            tool_result = add_to_cart(
                db=db,
                current_user=current_user,
                dish_id=dish_id,
                quantity=extract_quantity(message)
            )

        elif intent == "view_cart":

            tool_result = view_cart(
                db=db,
                current_user=current_user
            )

        elif intent == "preview_order":

            address = context.get("delivery_address")

            if not address:

                return {
                    "success": True,
                    "intent": intent,
                    "message": (
                        "Please provide your complete delivery address."
                    ),
                    "needs_clarification": True
                }

            tool_result = preview_order(
                db=db,
                current_user=current_user,
                delivery_address=address
            )

            if tool_result.get("success"):

                data = tool_result.get("data", {})

                self.pending_confirmation[
                    str(current_user.get("id"))
                ] = data.get("confirmation_id")

        elif intent == "place_order":

            user_key = str(current_user.get("id"))

            confirmation_id = self.pending_confirmation.get(
                user_key
            )

            address = context.get("delivery_address")

            if not confirmation_id or not address:

                return {
                    "success": True,
                    "intent": intent,
                    "message": (
                        "Please preview your order first "
                        "and confirm your delivery address."
                    ),
                    "needs_clarification": True
                }

            # A separate confirmation is mandatory.
            if context.get("confirmed") is not True:

                return {
                    "success": True,
                    "intent": intent,
                    "message": (
                        "Please confirm explicitly before "
                        "I place your order."
                    ),
                    "confirmation_required": True
                }

            tool_result = place_order(
                db=db,
                current_user=current_user,
                confirmation_id=confirmation_id,
                delivery_address=address,
                confirmed=True
            )

            if tool_result.get("success"):

                self.pending_confirmation.pop(
                    user_key,
                    None
                )

        elif intent == "track_order":

            order_number = context.get("order_number")

            if not order_number:

                return {
                    "success": True,
                    "intent": intent,
                    "message": "Please provide your order number.",
                    "needs_clarification": True
                }

            tool_result = track_order(
                db=db,
                current_user=current_user,
                order_number=order_number
            )

        elif intent == "cancel_order":

            order_number = context.get("order_number")

            if not order_number:

                return {
                    "success": True,
                    "intent": intent,
                    "message": "Please provide your order number.",
                    "needs_clarification": True
                }

            tool_result = cancel_order(
                db=db,
                current_user=current_user,
                order_number=order_number
            )

        else:

            return {
                "success": True,
                "intent": "general_chat",
                "message": (
                    "Hi! I'm TwiggyGenie. I can help you "
                    "find restaurants, explore menus, "
                    "manage your cart and track orders."
                )
            }

        if tool_result is None:

            return {
                "success": False,
                "message": "Unable to execute the requested action."
            }

        return {
            "success": tool_result.get("success", False),
            "intent": intent,
            "tool_result": tool_result,
            "needs_clarification": False
        }


ai_orchestrator = AIOrchestrator()