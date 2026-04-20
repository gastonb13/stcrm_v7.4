from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.schemas.user import UserCreate, UserUpdate, UserResponse
from app.utils.auth import get_current_admin, hash_password

router = APIRouter(prefix="/admin", tags=["Admin"])

DEFAULT_PERMISSIONS = {
    "clients": False, "inventaire": False, "factures": False,
    "paiements": False, "tickets": False, "documents": False,
    "transactions": False, "transferts": False,
}


def fix_permissions(user):
    if user.permissions is None:
        user.permissions = DEFAULT_PERMISSIONS.copy()
    perms = dict(user.permissions)
    for key in DEFAULT_PERMISSIONS:
        if key not in perms:
            perms[key] = False
    user.permissions = perms
    return user


@router.get("/users", response_model=list[UserResponse])
def get_users(db: Session = Depends(get_db), current_user: User = Depends(get_current_admin)):
    users = db.query(User).order_by(User.created_at.desc()).all()
    for u in users:
        fix_permissions(u)
    return users


@router.post("/users", response_model=UserResponse)
def create_user(user_in: UserCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_admin)):
    existing = db.query(User).filter(User.email == user_in.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email deja utilise")
    user = User(
        full_name=user_in.full_name,
        email=user_in.email,
        hashed_password=hash_password(user_in.password),
        is_admin=user_in.is_admin,
        is_commercial=user_in.is_commercial,
        is_active=True,
        permissions=user_in.permissions.model_dump(),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return fix_permissions(user)


@router.put("/users/{user_id}", response_model=UserResponse)
def update_user(user_id: int, user_in: UserUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_admin)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Utilisateur introuvable")
    if user_id == current_user.id:
        raise HTTPException(status_code=400, detail="Vous ne pouvez pas modifier votre propre compte ici")
    if user_in.full_name is not None:
        user.full_name = user_in.full_name
    if user_in.email is not None:
        user.email = user_in.email
    if user_in.password is not None:
        user.hashed_password = hash_password(user_in.password)
    if user_in.is_active is not None:
        user.is_active = user_in.is_active
    if user_in.is_admin is not None:
        user.is_admin = user_in.is_admin
    if user_in.is_commercial is not None:
        user.is_commercial = user_in.is_commercial
    if user_in.permissions is not None:
        user.permissions = user_in.permissions.model_dump()
    db.commit()
    db.refresh(user)
    return fix_permissions(user)


@router.delete("/users/{user_id}")
def delete_user(user_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_admin)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Utilisateur introuvable")
    if user_id == current_user.id:
        raise HTTPException(status_code=400, detail="Vous ne pouvez pas supprimer votre propre compte")
    db.delete(user)
    db.commit()
    return {"message": "Utilisateur supprime"}


@router.patch("/users/{user_id}/toggle")
def toggle_user(user_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_admin)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Utilisateur introuvable")
    if user_id == current_user.id:
        raise HTTPException(status_code=400, detail="Vous ne pouvez pas desactiver votre propre compte")
    user.is_active = not user.is_active
    db.commit()
    db.refresh(user)
    return {"message": "Utilisateur " + ("active" if user.is_active else "desactive"), "is_active": user.is_active}