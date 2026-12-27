from datetime import datetime, timedelta, timezone
from uuid import uuid4
import jwt
from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session
from .config import settings
from .db import get_db
from .email_service import send_verification_email
from .models import EmailVerificationToken, User
from .schemas import LoginRequest, RegisterRequest, TokenResponse, UserResponse
from .security import (
    create_access_token, decode_access_token, digest_token,
    hash_password, new_opaque_token, verify_password,
)

router = APIRouter(prefix="/auth", tags=["authentication"])


def _bearer(token_header: str | None) -> str:
    if not token_header or not token_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Authentication required")
    return token_header[7:]


@router.post("/register", status_code=202)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    email = str(payload.email).lower()
    existing = db.scalar(select(User).where(User.email == email))
    if existing:
        # Do not disclose whether an address is registered.
        return {"message": "If the address can be registered, a verification email will be sent."}

    user = User(
        id=str(uuid4()),
        email=email,
        password_hash=hash_password(payload.password),
        display_name=payload.display_name.strip(),
        email_verified=False,
    )
    raw_token = new_opaque_token()
    verification = EmailVerificationToken(
        id=str(uuid4()),
        user_id=user.id,
        token_hash=digest_token(raw_token),
        expires_at=datetime.now(timezone.utc) + timedelta(hours=24),
    )
    db.add(user)
    db.add(verification)
    db.commit()
    try:
        send_verification_email(email, raw_token)
    except Exception as exc:
        # Account remains unverified; no fake success is returned.
        raise HTTPException(
            status_code=503,
            detail="Account created but email delivery is unavailable. Contact support to resend verification.",
        ) from exc
    return {"message": "Verification email sent. Verify your address before signing in."}


@router.post("/verify")
def verify_email(token: str, db: Session = Depends(get_db)):
    verification = db.scalar(
        select(EmailVerificationToken).where(
            EmailVerificationToken.token_hash == digest_token(token),
            EmailVerificationToken.consumed_at.is_(None),
        )
    )
    now = datetime.now(timezone.utc)
    if not verification or verification.expires_at <= now:
        raise HTTPException(status_code=400, detail="Invalid or expired verification token")
    user = db.get(User, verification.user_id)
    if not user or not user.is_active:
        raise HTTPException(status_code=400, detail="Invalid or expired verification token")
    user.email_verified = True
    verification.consumed_at = now
    db.commit()
    return {"message": "Email address verified."}


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == str(payload.email).lower()))
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account disabled")
    if not user.email_verified:
        raise HTTPException(status_code=403, detail="Verify your email address before signing in")
    return TokenResponse(
        access_token=create_access_token(user.id),
        expires_in_seconds=settings.access_token_minutes * 60,
        user=UserResponse.model_validate(user),
    )


@router.get("/me", response_model=UserResponse)
def me(authorization: str | None = Header(default=None), db: Session = Depends(get_db)):
    try:
        payload = decode_access_token(_bearer(authorization))
    except jwt.PyJWTError as exc:
        raise HTTPException(status_code=401, detail="Invalid or expired access token") from exc
    user = db.get(User, payload["sub"])
    if not user or not user.is_active or not user.email_verified:
        raise HTTPException(status_code=401, detail="Account is unavailable")
    return UserResponse.model_validate(user)
