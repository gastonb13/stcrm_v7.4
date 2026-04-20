"""
Auth utils — hash/verify robuste.
Tente bcrypt direct d'abord, puis passlib en fallback.
Compatible avec toutes versions de bcrypt/passlib.
"""
from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from app.config import settings
from app.database import get_db
from app.models.user import User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

ALL_PERMS = [
    "clients","inventaire","factures","paiements","tickets",
    "documents","transactions","finance","employes","ressources","ventes"
]

# ── Hash / Verify ──────────────────────────────────────────────────────
def _get_bcrypt():
    try:
        import bcrypt
        return bcrypt
    except ImportError:
        return None

def hash_password(password: str) -> str:
    bc = _get_bcrypt()
    if bc:
        salt = bc.gensalt(rounds=12)
        h = bc.hashpw(password.encode("utf-8"), salt)
        return h.decode("utf-8")
    # fallback passlib
    try:
        from passlib.context import CryptContext
        ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")
        return ctx.hash(password)
    except Exception as e:
        raise RuntimeError(f"Impossible de hasher le mot de passe: {e}")

def verify_password(plain: str, hashed: str) -> bool:
    if not plain or not hashed:
        return False
    bc = _get_bcrypt()
    if bc:
        try:
            return bc.checkpw(
                plain.encode("utf-8"),
                hashed.encode("utf-8")
            )
        except Exception:
            pass
    # fallback passlib
    try:
        from passlib.context import CryptContext
        ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")
        return ctx.verify(plain, hashed)
    except Exception:
        return False

# ── JWT ────────────────────────────────────────────────────────────────
def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(
        minutes=getattr(settings, "ACCESS_TOKEN_EXPIRE_MINUTES", 480)
    ))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.SECRET_KEY,
                      algorithm=getattr(settings, "ALGORITHM", "HS256"))

def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
) -> User:
    exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Token invalide ou expiré",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(
            token, settings.SECRET_KEY,
            algorithms=[getattr(settings, "ALGORITHM", "HS256")]
        )
        email: str = payload.get("sub")
        if not email:
            raise exc
    except JWTError:
        raise exc
    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise exc
    if not user.is_active:
        raise HTTPException(400, "Compte désactivé")
    return user

def get_current_admin(u: User = Depends(get_current_user)) -> User:
    if not u.is_admin:
        raise HTTPException(403, "Accès admin requis")
    return u

def has_perm(user: User, module: str) -> bool:
    if user.is_admin:
        return True
    perms = user.permissions or {}
    val = perms.get(module, False)
    # JSON stocke parfois comme string "true"/"false"
    if isinstance(val, str):
        return val.lower() in ("true", "1", "yes")
    return bool(val)

def require_permission(module: str):
    def checker(u: User = Depends(get_current_user)) -> User:
        if not has_perm(u, module):
            raise HTTPException(403, f"Accès au module '{module}' non autorisé")
        return u
    return checker
