from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from datetime import datetime

from app.database import get_db
from app.models.user import User
from app.utils.auth import (hash_password, verify_password,
                             create_access_token, get_current_user, ALL_PERMS)

router = APIRouter(prefix="/auth", tags=["Auth"])

# ── Schémas locaux ─────────────────────────────────────────────────────
class UserOut(BaseModel):
    id:            int
    full_name:     str
    email:         str
    is_active:     bool
    is_admin:      bool
    is_commercial: bool = False
    permissions:   dict = {}
    created_at:    datetime
    updated_at:    Optional[datetime] = None

    class Config:
        from_attributes = True

class TokenResponse(BaseModel):
    access_token: str
    token_type:   str
    user:         UserOut

class RegisterIn(BaseModel):
    full_name: str
    email:     str
    password:  str
    is_admin:  bool = False

def _uout(u: User) -> dict:
    """Convertit un User en dict propre, gère les valeurs manquantes."""
    perms = u.permissions or {}
    # Normalise les permissions (string "true" → bool)
    normalized = {}
    for k, v in perms.items():
        if isinstance(v, str):
            normalized[k] = v.lower() in ("true","1","yes")
        else:
            normalized[k] = bool(v)
    return {
        "id":            u.id,
        "full_name":     u.full_name,
        "email":         u.email,
        "is_active":     bool(u.is_active),
        "is_admin":      bool(u.is_admin),
        "is_commercial": bool(getattr(u, "is_commercial", False)),
        "permissions":   normalized,
        "created_at":    u.created_at,
        "updated_at":    getattr(u, "updated_at", None),
    }

# ── Routes ─────────────────────────────────────────────────────────────
@router.post("/login", response_model=TokenResponse)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.email == form_data.username).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email ou mot de passe incorrect",
        )
    if not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email ou mot de passe incorrect",
        )
    if not user.is_active:
        raise HTTPException(400, "Compte désactivé — contactez l'administrateur")

    token = create_access_token({"sub": user.email})
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": _uout(user),
    }

@router.post("/register", response_model=UserOut)
def register(body: RegisterIn, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == body.email).first():
        raise HTTPException(400, "Email déjà utilisé")
    perms = {k: True for k in ALL_PERMS} if body.is_admin else {}
    u = User(
        full_name=body.full_name,
        email=body.email,
        hashed_password=hash_password(body.password),
        is_admin=body.is_admin,
        is_active=True,
        permissions=perms,
    )
    db.add(u); db.commit(); db.refresh(u)
    return _uout(u)

@router.get("/me", response_model=UserOut)
def me(u: User = Depends(get_current_user)):
    return _uout(u)

@router.post("/change-password")
def change_password(
    body: dict,
    u: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    old = body.get("old_password","")
    new = body.get("new_password","")
    if not verify_password(old, u.hashed_password):
        raise HTTPException(400, "Ancien mot de passe incorrect")
    if len(new) < 4:
        raise HTTPException(400, "Nouveau mot de passe trop court (min 4 car.)")
    u.hashed_password = hash_password(new)
    db.commit()
    return {"message": "Mot de passe modifié"}
