"""
TwiggyGenie - Authentication API

Features:
1. Evaluation token generation
2. User profile creation
3. Current user profile
4. Bearer token authentication
"""

import json
import logging

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)

from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User

from app.schemas import (
    EvalTokenRequest,
    UserProfileCreate,
)

from app.security import (
    create_eval_token,
    create_access_token,
    get_current_user,
)


logger = logging.getLogger("twiggygenie.auth")

router = APIRouter(tags=["Authentication"])


# ============================================================
# EVALUATION TOKEN
# ============================================================

@router.post("/api/eval/token")
def generate_evaluation_token(
    profile: EvalTokenRequest,
):
    """
    Generate an evaluation bearer token.

    Expected request:
    {
        "diet": "veg",
        "allergens": ["peanuts"],
        "city": "Kanpur",
        "budget": 500
    }

    Expected response:
    {
        "token": "JWT_TOKEN"
    }
    """

    try:
        profile_data = profile.model_dump()

        token = create_eval_token(profile_data)

        # Exact challenge response format.
        return {
            "token": token
        }

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(error),
        )

    except Exception:
        logger.exception("Evaluation token generation failed.")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not generate evaluation token.",
        )


# ============================================================
# CREATE OR UPDATE USER PROFILE
# ============================================================

@router.post(
    "/api/profile",
    status_code=status.HTTP_201_CREATED,
)
def create_user_profile(
    profile: UserProfileCreate,
    db: Session = Depends(get_db),
):
    """Create or update a customer profile."""

    profile_data = profile.model_dump()

    user = None

    if profile.email:
        user = db.query(User).filter(
            User.email == str(profile.email)
        ).first()

    try:

        if user is None:

            user = User(
                name=profile.name,
                email=(
                    str(profile.email)
                    if profile.email else None
                ),
                city=profile.city,
                diet=profile.diet,
                allergens=json.dumps(profile.allergens),
                budget=profile.budget,
            )

            db.add(user)

        else:

            user.name = profile.name
            user.city = profile.city
            user.diet = profile.diet
            user.allergens = json.dumps(
                profile.allergens
            )
            user.budget = profile.budget

        db.commit()
        db.refresh(user)

    except Exception:

        db.rollback()

        logger.exception("User profile creation failed.")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to save user profile.",
        )

    access_token = create_access_token({
        "sub": str(user.id),
        "id": user.id,
        "token_type": "access",
    })

    return {
        "success": True,
        "message": "User profile saved successfully.",
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "city": user.city,
            "diet": user.diet,
            "allergens": profile_data["allergens"],
            "budget": user.budget,
        },
        "access_token": access_token,
        "token_type": "bearer",
    }


# ============================================================
# GET CURRENT USER PROFILE
# ============================================================

@router.get("/api/auth/me")
def get_my_profile(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return the authenticated customer's profile."""

    if current_user["token_type"] == "evaluation":

        return {
            "success": True,
            "user": current_user,
        }

    try:
        user_id = int(current_user["id"])

    except (ValueError, TypeError):

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid user identity.",
        )

    user = db.query(User).filter(
        User.id == user_id
    ).first()

    if user is None:

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User profile not found.",
        )

    try:
        allergens = json.loads(
            user.allergens or "[]"
        )

    except (ValueError, TypeError):
        allergens = []

    return {
        "success": True,
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "city": user.city,
            "diet": user.diet,
            "allergens": allergens,
            "budget": user.budget,
        },
    }