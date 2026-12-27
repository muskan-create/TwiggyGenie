"""
TwiggyGenie - Authentication Middleware

Protects MCP endpoints using Bearer tokens.
"""

import json
from contextvars import ContextVar

from app.security import decode_access_token


# ============================================================
# AUTHENTICATED USER CONTEXT
# ============================================================

current_user_context = ContextVar(
    "current_user_context",
    default=None
)


def get_authenticated_user():
    """Return the authenticated user for the current request."""

    user = current_user_context.get()

    if user is None:
        raise PermissionError(
            "Authentication required. Provide a valid Bearer token."
        )

    return user


# ============================================================
# BEARER AUTHENTICATION MIDDLEWARE
# ============================================================

class BearerAuthMiddleware:
    """
    Protect MCP endpoints using Bearer token authentication.
    """

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):

        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path = scope.get("path", "")

        # Protect MCP endpoint and its subpaths.
        is_mcp_request = (
            path == "/mcp"
            or path.startswith("/mcp/")
        )

        if not is_mcp_request:
            await self.app(scope, receive, send)
            return

        # Allow CORS preflight requests.
        if scope.get("method") == "OPTIONS":
            await self.app(scope, receive, send)
            return

        headers = dict(scope.get("headers", []))

        authorization = headers.get(
            b"authorization",
            b""
        ).decode("utf-8").strip()

        if not authorization.startswith("Bearer "):

            await self.send_error(
                send,
                401,
                "Missing Bearer token."
            )
            return

        token = authorization[7:].strip()

        if not token:

            await self.send_error(
                send,
                401,
                "Empty authentication token."
            )
            return

        # Validate token.
        try:

            payload = decode_access_token(token)

            if not isinstance(payload, dict):
                raise ValueError("Invalid token payload.")

            user = {
                "id": payload.get("id"),
                "sub": payload.get("sub"),
                "diet": payload.get("diet", "veg"),
                "allergens": payload.get("allergens", []),
                "city": payload.get("city"),
                "budget": payload.get("budget", 500),
                "token_type": payload.get("token_type"),
            }

            # Evaluation tokens must contain a city.
            if (
                user.get("token_type") == "evaluation"
                and not user.get("city")
            ):
                raise ValueError(
                    "City is missing from evaluation token."
                )

            # Validate allergens format.
            if not isinstance(user["allergens"], list):
                raise ValueError("Invalid allergen information.")

        except Exception:

            await self.send_error(
                send,
                401,
                "Invalid or expired authentication token."
            )
            return

        # Set user context for MCP tool execution.
        context_token = current_user_context.set(user)

        try:

            await self.app(scope, receive, send)

        finally:

            current_user_context.reset(context_token)

    # ========================================================
    # ERROR RESPONSE
    # ========================================================

    @staticmethod
    async def send_error(send, status_code, message):

        body = json.dumps({
            "success": False,
            "error": message
        }).encode("utf-8")

        await send({
            "type": "http.response.start",
            "status": status_code,
            "headers": [
                (b"content-type", b"application/json"),
                (
                    b"content-length",
                    str(len(body)).encode("utf-8")
                )
            ]
        })

        await send({
            "type": "http.response.body",
            "body": body
        })