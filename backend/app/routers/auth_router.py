from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.db_models import User
from app.services.auth_service import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


class RegisterRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=80)
    phone_number: str | None = Field(default="", max_length=25)
    password: str = Field(min_length=6, max_length=128)
    preferred_language: str = "en"


class LoginRequest(BaseModel):
    email: EmailStr
    password: str
    remember_me: bool = True


class SettingsUpdateRequest(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=80)
    phone_number: str | None = Field(default=None, max_length=25)
    preferred_language: str | None = None
    family_simple_mode: bool | None = None
    alert_threshold: str | None = None


class PasswordChangeRequest(BaseModel):
    current_password: str
    new_password: str = Field(min_length=6, max_length=128)


def _user_dict(u: User) -> dict:
    return {
        "id": u.id,
        "email": u.email,
        "full_name": u.full_name,
        "phone_number": u.phone_number or "",
        "role": getattr(u, "role", "user") or "user",
        "preferred_language": u.preferred_language,
        "family_simple_mode": u.family_simple_mode,
        "alert_threshold": u.alert_threshold,
        "created_at": u.created_at.isoformat() if u.created_at else None,
    }


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register_user(payload: RegisterRequest, db: Session = Depends(get_db)):
    email_norm = payload.email.lower().strip()
    existing = db.query(User).filter(User.email == email_norm).first()
    if existing:
        raise HTTPException(status_code=400, detail="An account with this email already exists.")

    lang = payload.preferred_language if payload.preferred_language in ("en", "te", "hi", "ta", "kn", "ml", "bn") else "en"
    user = User(
        email=email_norm,
        full_name=payload.full_name.strip(),
        phone_number=(payload.phone_number or "").strip(),
        hashed_password=hash_password(payload.password),
        preferred_language=lang,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token({"sub": user.id})
    return {"access_token": token, "token_type": "bearer", "user": _user_dict(user)}


@router.post("/login")
def login_user(payload: LoginRequest, db: Session = Depends(get_db)):
    email_norm = payload.email.lower().strip()
    user = db.query(User).filter(User.email == email_norm).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    exp = timedelta(days=30) if payload.remember_me else timedelta(hours=12)
    token = create_access_token({"sub": user.id}, expires_delta=exp)
    return {"access_token": token, "token_type": "bearer", "user": _user_dict(user)}


@router.get("/me")
def get_profile(current_user: User = Depends(get_current_user)):
    return {"user": _user_dict(current_user)}


@router.patch("/settings")
def update_settings(
    payload: SettingsUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()
    if payload.phone_number is not None:
        current_user.phone_number = payload.phone_number.strip()
    if payload.preferred_language in ("en", "te", "hi", "ta", "kn", "ml", "bn"):
        current_user.preferred_language = payload.preferred_language
    if payload.family_simple_mode is not None:
        current_user.family_simple_mode = payload.family_simple_mode
    if payload.alert_threshold in ("LOW", "MEDIUM", "HIGH", "CRITICAL"):
        current_user.alert_threshold = payload.alert_threshold

    db.commit()
    db.refresh(current_user)
    return {"user": _user_dict(current_user)}


@router.post("/change-password")
def change_password(
    payload: PasswordChangeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.current_password, current_user.hashed_password):
        raise HTTPException(status_code=400, detail="Current password is incorrect.")
    current_user.hashed_password = hash_password(payload.new_password)
    db.commit()
    return {"message": "Password updated successfully."}
