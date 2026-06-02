"""
auth_routes.py
--------------
HTTP route handlers for authentication.

Endpoints:
  POST /auth/register   Create a new user account
  POST /auth/login      Authenticate and receive a JWT
  GET  /auth/me         Return the current user's profile

Rate limits are applied to login and register to prevent brute-force
attacks and spam account creation.
"""

import logging

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.databases.connection import get_db
from app.models.user_model import User
from app.schemas.user_schema import (
    UserRegister,
    UserResponse,
    UserLogin,
)
from app.utils.auth_utils import (
    hash_password,
    verify_password,
    create_access_token,
    get_current_user,
)

logger = logging.getLogger(__name__)

limiter = Limiter(key_func=get_remote_address)

router = APIRouter(
    prefix="/auth",
    tags=["Auth"],
)


@router.post(
    "/register",
    response_model=UserResponse,
)
@limiter.limit("5/minute")
async def register_user(
    request: Request,
    user: UserRegister,
    db: Session = Depends(get_db),
):
    """
    Create a new user account.

    Rate limited to 5 requests/minute per IP to prevent spam registrations.
    Password is hashed with bcrypt before storage.
    """
    existing_user = db.query(User).filter(
        User.email == user.email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="Email already registered",
        )

    hashed_pw = hash_password(user.password)

    new_user = User(
        name=user.name,
        email=user.email,
        password_hash=hashed_pw,
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    logger.info("New user registered: id=%d email=%s", new_user.id, new_user.email)
    return new_user


@router.post("/login")
@limiter.limit("10/minute")
async def login_user(
    request: Request,
    user: UserLogin,
    db: Session = Depends(get_db),
):
    """
    Authenticate a user and return a JWT access token.

    Rate limited to 10 requests/minute per IP to prevent brute-force attacks.
    Returns the same error message for both "user not found" and "wrong password"
    to prevent user enumeration.
    """
    existing_user = db.query(User).filter(
        User.email == user.email
    ).first()

    if not existing_user:
        raise HTTPException(
            status_code=401,
            detail="Invalid credentials",
        )

    valid_password = verify_password(
        user.password,
        existing_user.password_hash,
    )

    if not valid_password:
        logger.warning("Failed login attempt for email=%s", user.email)
        raise HTTPException(
            status_code=401,
            detail="Invalid credentials",
        )

    token = create_access_token({
        "sub": str(existing_user.id),
    })

    logger.info("User logged in: id=%d", existing_user.id)
    return {
        "access_token": token,
        "token_type": "bearer",
    }


@router.get("/me")
async def get_me(
    current_user: User = Depends(get_current_user),
):
    """Return the authenticated user's profile."""
    return {
        "id": current_user.id,
        "name": current_user.name,
        "email": current_user.email,
    }
