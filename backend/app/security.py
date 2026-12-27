"""
TwiggyGenie - Security Module

Handles:
1. JWT token generation
2. Token verification
3. User authentication
4. Evaluation token generation
5. Password hashing utilities
"""

from datetime import datetime, timedelta, timezone
from typing import Optional

import jwt

from fastapi import HTTPException, status, Depends
from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials,
)

from passlib.context import CryptContext

from app.config import settings


# ============================================================
# SECURITY CONFIGURATION
# ============================================================

pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
)

bearer_scheme = HTTPBearer(auto_error=False)

JWT_ALGORITHM = settings.ALGORITHM


# ============================================================
# PASSWORD HASHING
# ============================================================

def hash_password(password: str) -> str:
    """Securely hash a user password."""

    if not password or len(password) < 8:
        raise ValueError(
            "Password must contain at least 8 characters."
        )

    return pwd_context.hash(password)


def verify_password(
    plain_password: str,
    hashed_password: str,
) -> bool:
    """Verify a password against its stored hash."""

    try:
        return pwd_context.verify(
            plain_password,
            hashed_password,
        )
    except Exception:
        return False


# ============================================================
# ACCESS TOKEN GENERATION
# ============================================================

def create_access_token(
    data: dict,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """Generate a signed JWT access token."""

    payload = data.copy()

    now = datetime.now(timezone.utc)

    expiry = (
        now + expires_delta
        if expires_delta
        else now + timedelta(
            minutes=settings.TOKEN_EXPIRE_MINUTES
        )
    )

    payload.update({
        "iat": now,
        "exp": expiry,
    })

    payload.setdefault("token_type", "access")

    return jwt.encode(
        payload,
        settings.SECRET_KEY,
        algorithm=JWT_ALGORITHM,
    )


# ============================================================
# EVALUATION TOKEN GENERATION
# ============================================================

def create_eval_token(profile: dict) -> str:
    """
    Generate an evaluation token.

    Required profile:
    diet, allergens, city, budget.
    """

    required_fields = [
        "diet",
        "allergens",
        "city",
        "budget",
    ]

    for field in required_fields:
        if field not in profile:
            raise ValueError(
                f"Missing evaluation profile field: {field}"
            )

    if not isinstance(profile["allergens"], list):
        raise ValueError(
            "Allergens must be a list."
        )

    if not profile["city"]:
        raise ValueError(
            "City is required."
        )

    if float(profile["budget"]) <= 0:
        raise ValueError(
            "Budget must be greater than zero."
        )

    now = datetime.now(timezone.utc)

    payload = {
        "sub": "twiggy-evaluation-user",
        "token_type": "evaluation",
        "diet": profile["diet"],
        "allergens": profile["allergens"],
        "city": profile["city"],
        "budget": profile["budget"],
        "iat": now,
        "exp": now + timedelta(
            minutes=settings.TOKEN_EXPIRE_MINUTES
        ),
    }

    return jwt.encode(
        payload,
        settings.SECRET_KEY,
        algorithm=JWT_ALGORITHM,
    )


# ============================================================
# TOKEN VERIFICATION
# ============================================================

def decode_access_token(token: str) -> dict:
    """Decode and verify a JWT token."""

    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[JWT_ALGORITHM],
            options={
                "require": ["exp", "iat", "sub"],
            },
        )

        return payload

    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token has expired.",
        )

    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
        )


# ============================================================
# TOKEN PAYLOAD
# ============================================================

def get_token_payload(
    credentials: Optional[
        HTTPAuthorizationCredentials
    ] = Depends(bearer_scheme),
) -> dict:
    """Extract and verify the Bearer token."""

    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Bearer authentication token is required.",
            headers={
                "WWW-Authenticate": "Bearer",
            },
        )

    return decode_access_token(
        credentials.credentials
    )


# ============================================================
# CURRENT USER
# ============================================================

def get_current_user(
    payload: dict = Depends(get_token_payload),
) -> dict:
    """Return authenticated user information."""

    token_type = payload.get("token_type")

    if token_type == "evaluation":

        return {
            "id": payload.get("sub"),
            "sub": payload.get("sub"),
            "token_type": "evaluation",
            "diet": payload.get("diet", "veg"),
            "allergens": payload.get("allergens", []),
            "city": payload.get("city"),
            "budget": payload.get("budget", 500),
        }

    if token_type != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unsupported authentication token.",
        )

    return {
        "id": payload.get("id") or payload.get("sub"),
        "sub": payload.get("sub"),
        "token_type": "access",
    }


# ============================================================
# EVALUATION USER REQUIREMENT
# ============================================================

def require_eval_user(
    user: dict = Depends(get_current_user),
) -> dict:
    """Allow only evaluation users."""

    if user.get("token_type") != "evaluation":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="An evaluation token is required.",
        )

    return user