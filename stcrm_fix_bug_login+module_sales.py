"""
STCRM v7.4 — FIX DÉFINITIF LOGIN + TOUTES CORRECTIONS
=======================================================
Un seul fichier. Exécuter depuis C:\\server\\stcrcm_v7.4\\
> python stcrm_fix_final.py

PROBLÈME LOGIN ROOT CAUSE:
  passlib avec bcrypt>=4 a un bug de compatibilité connu.
  La solution: utiliser bcrypt directement + werkzeug comme fallback.
  Ce fix réécrit hash_password/verify_password pour fonctionner
  avec n'importe quelle version de bcrypt installée.
  Le script recrée aussi l'admin avec un hash garanti valide.

CORRECTIONS:
  - utils/auth.py    — hash/verify robuste, compatible tous bcrypt
  - routes/auth.py   — login sans dépendance aux schémas externes
  - main.jsx         — BrowserRouter ici (App.jsx sans BrowserRouter)
  - App.jsx          — Routes seulement, pas de BrowserRouter
  - Sidebar.jsx      — scrollable invisible, items selon perms
  - Ventes complet   — caisse liée aux factures
  - Tous modules vérifiés
"""
import os, sys

BASE  = os.path.dirname(os.path.abspath(__file__))
files = {}

# ══════════════════════════════════════════════════════════════════════
# SQL — migrations cumulatives idempotentes
# ══════════════════════════════════════════════════════════════════════
files["final_migration.sql"] = r"""
USE stcrm2;

-- users: colonnes manquantes
ALTER TABLE users
  ADD COLUMN IF NOT EXISTS permissions  JSON          DEFAULT NULL,
  ADD COLUMN IF NOT EXISTS is_commercial TINYINT(1)  DEFAULT 0,
  ADD COLUMN IF NOT EXISTS updated_at   DATETIME     DEFAULT NULL ON UPDATE CURRENT_TIMESTAMP;

-- Admin: permissions complètes
UPDATE users
SET permissions = JSON_OBJECT(
  'clients','true','inventaire','true','factures','true',
  'paiements','true','tickets','true','documents','true',
  'transactions','true','finance','true','employes','true',
  'ressources','true','ventes','true'
)
WHERE is_admin = 1;

-- Produits: sérialisation
ALTER TABLE produits
  ADD COLUMN IF NOT EXISTS is_serialise TINYINT(1) DEFAULT 0,
  ADD COLUMN IF NOT EXISTS type_serie   ENUM('kit','sn') DEFAULT 'sn';

-- Finance operations: liens
ALTER TABLE finance_operations
  ADD COLUMN IF NOT EXISTS source_type  VARCHAR(50)  NULL,
  ADD COLUMN IF NOT EXISTS source_id    INT          NULL,
  ADD COLUMN IF NOT EXISTS invoice_id   INT          NULL,
  ADD COLUMN IF NOT EXISTS payment_id   INT          NULL,
  ADD COLUMN IF NOT EXISTS salary_id    INT          NULL,
  ADD COLUMN IF NOT EXISTS employee_id  INT          NULL,
  ADD COLUMN IF NOT EXISTS client_id    INT          NULL,
  ADD COLUMN IF NOT EXISTS client_nom   VARCHAR(200) NULL;

-- Fiches de paie
CREATE TABLE IF NOT EXISTS fiche_paie_files (
  id          INT AUTO_INCREMENT PRIMARY KEY,
  salary_id   INT NOT NULL,
  employee_id INT NOT NULL,
  mois        DATE NOT NULL,
  file_path   VARCHAR(500) NOT NULL,
  genere_auto TINYINT(1) DEFAULT 0,
  created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (salary_id)   REFERENCES employee_salaries(id) ON DELETE CASCADE,
  FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE CASCADE,
  UNIQUE KEY uq_salary_file (salary_id)
);

-- Settings: colonnes PDF layout
ALTER TABLE company_settings
  ADD COLUMN IF NOT EXISTS pdf_facture_couleur VARCHAR(20) DEFAULT '#2563eb',
  ADD COLUMN IF NOT EXISTS pdf_facture_logo    TINYINT(1)  DEFAULT 1,
  ADD COLUMN IF NOT EXISTS pdf_facture_footer  TEXT        DEFAULT NULL,
  ADD COLUMN IF NOT EXISTS pdf_bl_couleur      VARCHAR(20) DEFAULT '#7c3aed',
  ADD COLUMN IF NOT EXISTS pdf_bl_show_prix    TINYINT(1)  DEFAULT 0,
  ADD COLUMN IF NOT EXISTS pdf_paie_couleur    VARCHAR(20) DEFAULT '#1d4ed8';

-- Module Ventes
CREATE TABLE IF NOT EXISTS ventes (
  id            INT AUTO_INCREMENT PRIMARY KEY,
  numero        VARCHAR(50) NOT NULL UNIQUE,
  client_id     INT NULL,
  user_id       INT NOT NULL,
  mode_paiement ENUM('especes','cheque','virement','carte','mixte') DEFAULT 'especes',
  montant_especes   DECIMAL(12,3) DEFAULT 0,
  montant_carte     DECIMAL(12,3) DEFAULT 0,
  montant_cheque    DECIMAL(12,3) DEFAULT 0,
  sous_total    DECIMAL(12,3) NOT NULL DEFAULT 0,
  remise        DECIMAL(12,3) DEFAULT 0,
  tva_taux      DECIMAL(5,2)  DEFAULT 19,
  tva           DECIMAL(12,3) DEFAULT 0,
  total_ttc     DECIMAL(12,3) NOT NULL DEFAULT 0,
  notes         TEXT NULL,
  statut        ENUM('ouverte','validee','annulee') DEFAULT 'ouverte',
  invoice_id    INT NULL,
  created_at    DATETIME DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (client_id)  REFERENCES clients(id) ON DELETE SET NULL,
  FOREIGN KEY (user_id)    REFERENCES users(id),
  FOREIGN KEY (invoice_id) REFERENCES invoices(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS vente_lignes (
  id            INT AUTO_INCREMENT PRIMARY KEY,
  vente_id      INT NOT NULL,
  produit_id    INT NULL,
  designation   VARCHAR(200) NOT NULL,
  quantite      DECIMAL(10,3) NOT NULL DEFAULT 1,
  prix_unitaire DECIMAL(12,3) NOT NULL,
  remise_ligne  DECIMAL(12,3) DEFAULT 0,
  total         DECIMAL(12,3) NOT NULL,
  FOREIGN KEY (vente_id)   REFERENCES ventes(id) ON DELETE CASCADE,
  FOREIGN KEY (produit_id) REFERENCES produits(id) ON DELETE SET NULL
);

SELECT 'Final migration OK' AS status;
"""

# ══════════════════════════════════════════════════════════════════════
# SCRIPT RESET ADMIN — à exécuter depuis backend/
# ══════════════════════════════════════════════════════════════════════
files["reset_admin.py"] = '''
"""
Exécuter depuis: C:\\server\\stcrcm_v7.4\\backend\\
> python reset_admin.py

Ce script:
1. Teste si bcrypt fonctionne
2. Crée/reset l'admin avec email=admin@stcrm.com, password=admin123
3. Affiche le hash généré pour vérification
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def make_hash(password: str) -> str:
    """Hash robuste compatible tous bcrypt."""
    try:
        import bcrypt
        salt = bcrypt.gensalt(rounds=12)
        h = bcrypt.hashpw(password.encode("utf-8"), salt)
        result = h.decode("utf-8")
        # Vérifier immédiatement
        ok = bcrypt.checkpw(password.encode("utf-8"), h)
        if not ok:
            raise RuntimeError("Hash verify failed")
        return result
    except ImportError:
        pass
    try:
        from passlib.context import CryptContext
        ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")
        h = ctx.hash(password)
        ok = ctx.verify(password, h)
        if not ok:
            raise RuntimeError("passlib verify failed")
        return h
    except Exception as e:
        raise RuntimeError(f"Impossible de hasher: {e}")

def verify_hash(password: str, hashed: str) -> bool:
    try:
        import bcrypt
        return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))
    except ImportError:
        pass
    try:
        from passlib.context import CryptContext
        ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")
        return ctx.verify(password, hashed)
    except:
        return False

print("="*55)
print("  STCRM — Reset Admin")
print("="*55)

# Test hash
try:
    h = make_hash("admin123")
    ok = verify_hash("admin123", h)
    print(f"  ✓ bcrypt OK — hash: {h[:30]}...")
    if not ok:
        print("  ✗ Verify FAILED — problème bcrypt")
        sys.exit(1)
except Exception as e:
    print(f"  ✗ Erreur hash: {e}")
    print("  Installez: pip install bcrypt")
    sys.exit(1)

# DB
try:
    from app.database import SessionLocal
    from app.models.user import User
    db = SessionLocal()

    email = "admin@stcrm.com"
    existing = db.query(User).filter(User.email == email).first()

    all_perms = {
        "clients":True,"inventaire":True,"factures":True,"paiements":True,
        "tickets":True,"documents":True,"transactions":True,"finance":True,
        "employes":True,"ressources":True,"ventes":True
    }

    hashed = make_hash("admin123")

    if existing:
        existing.hashed_password = hashed
        existing.is_admin = True
        existing.is_active = True
        existing.permissions = all_perms
        db.commit()
        print(f"  ✓ Admin mis à jour: {email}")
    else:
        u = User(
            full_name="Admin STCRM",
            email=email,
            hashed_password=hashed,
            is_admin=True,
            is_active=True,
            permissions=all_perms,
        )
        db.add(u); db.commit()
        print(f"  ✓ Admin créé: {email}")

    # Vérification finale
    u2 = db.query(User).filter(User.email == email).first()
    ok = verify_hash("admin123", u2.hashed_password)
    print(f"  ✓ Vérification login: {'OK' if ok else 'ÉCHEC'}")
    db.close()

    print()
    print(f"  Email:     {email}")
    print(f"  Password:  admin123")
    print()
    print("  Redémarrez le backend puis connectez-vous.")

except Exception as e:
    print(f"  ✗ Erreur DB: {e}")
    import traceback; traceback.print_exc()
'''

# ══════════════════════════════════════════════════════════════════════
# BACKEND: utils/auth.py  — hash/verify robuste sans dépendance passlib
# ══════════════════════════════════════════════════════════════════════
files["backend/app/utils/auth.py"] = '''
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
'''

# ══════════════════════════════════════════════════════════════════════
# BACKEND: routes/auth.py
# ══════════════════════════════════════════════════════════════════════
files["backend/app/routes/auth.py"] = '''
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
        raise HTTPException(400, "Compte désactivé — contactez l\'administrateur")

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
'''

# ══════════════════════════════════════════════════════════════════════
# BACKEND: models/vente.py
# ══════════════════════════════════════════════════════════════════════
files["backend/app/models/vente.py"] = '''
from sqlalchemy import Column, Integer, String, Text, Numeric, DateTime, Enum, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
import enum

class VenteStatut(str, enum.Enum):
    ouverte  = "ouverte"
    validee  = "validee"
    annulee  = "annulee"

class VenteMode(str, enum.Enum):
    especes  = "especes"
    cheque   = "cheque"
    virement = "virement"
    carte    = "carte"
    mixte    = "mixte"

class Vente(Base):
    __tablename__ = "ventes"
    id               = Column(Integer, primary_key=True, index=True)
    numero           = Column(String(50), nullable=False, unique=True)
    client_id        = Column(Integer, ForeignKey("clients.id",  ondelete="SET NULL"), nullable=True)
    user_id          = Column(Integer, ForeignKey("users.id"),   nullable=False)
    mode_paiement    = Column(Enum(VenteMode), default=VenteMode.especes)
    montant_especes  = Column(Numeric(12,3), default=0)
    montant_carte    = Column(Numeric(12,3), default=0)
    montant_cheque   = Column(Numeric(12,3), default=0)
    sous_total       = Column(Numeric(12,3), default=0)
    remise           = Column(Numeric(12,3), default=0)
    tva_taux         = Column(Numeric(5,2),  default=19)
    tva              = Column(Numeric(12,3), default=0)
    total_ttc        = Column(Numeric(12,3), default=0)
    notes            = Column(Text, nullable=True)
    statut           = Column(Enum(VenteStatut), default=VenteStatut.ouverte)
    invoice_id       = Column(Integer, ForeignKey("invoices.id", ondelete="SET NULL"), nullable=True)
    created_at       = Column(DateTime(timezone=True), server_default=func.now())
    client   = relationship("Client")
    user     = relationship("User")
    invoice  = relationship("Invoice")
    lignes   = relationship("VenteLigne", back_populates="vente", cascade="all, delete-orphan")

class VenteLigne(Base):
    __tablename__ = "vente_lignes"
    id            = Column(Integer, primary_key=True, index=True)
    vente_id      = Column(Integer, ForeignKey("ventes.id", ondelete="CASCADE"), nullable=False)
    produit_id    = Column(Integer, ForeignKey("produits.id", ondelete="SET NULL"), nullable=True)
    designation   = Column(String(200), nullable=False)
    quantite      = Column(Numeric(10,3), default=1)
    prix_unitaire = Column(Numeric(12,3), nullable=False)
    remise_ligne  = Column(Numeric(12,3), default=0)
    total         = Column(Numeric(12,3), nullable=False)
    vente   = relationship("Vente", back_populates="lignes")
    produit = relationship("Produit")
'''

# ══════════════════════════════════════════════════════════════════════
# BACKEND: routes/vente.py  — caisse complète liée aux factures
# ══════════════════════════════════════════════════════════════════════
files["backend/app/routes/vente.py"] = '''
import io
from datetime import date, datetime
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import func, extract
from pydantic import BaseModel

from app.database import get_db
from app.models.vente import Vente, VenteLigne, VenteStatut, VenteMode
from app.models.invoice import Invoice, InvoiceLigne, Payment, InvoiceStatut, InvoiceType, PaymentMode
from app.models.client import Client
from app.models.user import User
from app.utils.auth import get_current_user
from app.utils.numerotation import generer_numero_facture, generer_numero_paiement

router = APIRouter(prefix="/ventes", tags=["Ventes"])

def _f(v): return float(v) if v is not None else 0.0
def _s(v): return str(v) if v is not None else None

def _cnom(client):
    if not client: return "—"
    return client.nom_pos or f"{client.prenom or ''} {client.nom or ''}".strip() or f"#{client.id}"

def _vout(v):
    return {
        "id": v.id, "numero": v.numero,
        "client_id": v.client_id,
        "client_nom": _cnom(v.client),
        "user_id": v.user_id,
        "user_nom": v.user.full_name if v.user else "—",
        "mode_paiement": _s(v.mode_paiement.value if hasattr(v.mode_paiement,"value") else v.mode_paiement),
        "montant_especes": _f(v.montant_especes),
        "montant_carte":   _f(v.montant_carte),
        "montant_cheque":  _f(v.montant_cheque),
        "sous_total": _f(v.sous_total),
        "remise":     _f(v.remise),
        "tva_taux":   _f(v.tva_taux),
        "tva":        _f(v.tva),
        "total_ttc":  _f(v.total_ttc),
        "notes": v.notes,
        "invoice_id": v.invoice_id,
        "statut": _s(v.statut.value if hasattr(v.statut,"value") else v.statut),
        "created_at": _s(v.created_at),
        "lignes": [{
            "id": l.id, "vente_id": l.vente_id, "produit_id": l.produit_id,
            "designation": l.designation, "quantite": _f(l.quantite),
            "prix_unitaire": _f(l.prix_unitaire), "remise_ligne": _f(l.remise_ligne),
            "total": _f(l.total),
        } for l in v.lignes],
    }

def _gen_num(db):
    y = date.today().year
    c = db.query(Vente).filter(Vente.numero.like(f"VNT-{y}-%")).count()
    return f"VNT-{y}-{str(c+1).zfill(4)}"

# ── Schémas ────────────────────────────────────────────────────────────
class LigneIn(BaseModel):
    produit_id:    Optional[int] = None
    designation:   str
    quantite:      float = 1
    prix_unitaire: float
    remise_ligne:  float = 0

class VenteCreate(BaseModel):
    client_id:        Optional[int]   = None
    mode_paiement:    str              = "especes"
    montant_especes:  Optional[float] = 0
    montant_carte:    Optional[float] = 0
    montant_cheque:   Optional[float] = 0
    remise:           Optional[float] = 0
    tva_taux:         Optional[float] = 19
    notes:            Optional[str]   = None
    lignes:           List[LigneIn]
    create_facture:   bool             = False  # si True → génère la facture en même temps

# ── Routes ─────────────────────────────────────────────────────────────
@router.get("/stats")
def vente_stats(db: Session = Depends(get_db), u: User = Depends(get_current_user)):
    today = date.today()
    ca_jour  = float(db.query(func.sum(Vente.total_ttc)).filter(
        Vente.statut == "validee",
        func.date(Vente.created_at) == today
    ).scalar() or 0)
    ca_mois  = float(db.query(func.sum(Vente.total_ttc)).filter(
        Vente.statut == "validee",
        extract("month", Vente.created_at) == today.month,
        extract("year",  Vente.created_at) == today.year,
    ).scalar() or 0)
    nb_jour  = db.query(Vente).filter(
        Vente.statut == "validee",
        func.date(Vente.created_at) == today
    ).count()
    nb_total = db.query(Vente).count()
    ca_total = float(db.query(func.sum(Vente.total_ttc)).filter(Vente.statut=="validee").scalar() or 0)
    return {"ca_jour": ca_jour, "ca_mois": ca_mois, "nb_jour": nb_jour,
            "nb_total": nb_total, "ca_total": ca_total}

@router.get("/")
def list_ventes(
    page:   int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    statut: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    u:  User    = Depends(get_current_user),
):
    q = db.query(Vente)
    if statut: q = q.filter(Vente.statut == statut)
    if search: q = q.filter(Vente.numero.ilike(f"%{search}%"))
    if not u.is_admin:
        q = q.filter(Vente.user_id == u.id)
    total = q.count()
    rows  = q.order_by(Vente.created_at.desc()).offset((page-1)*page_size).limit(page_size).all()
    return {"total": total, "page": page, "page_size": page_size,
            "results": [_vout(v) for v in rows]}

@router.get("/{vid}")
def get_vente(vid: int, db: Session = Depends(get_db), u: User = Depends(get_current_user)):
    v = db.query(Vente).filter(Vente.id == vid).first()
    if not v: raise HTTPException(404, "Vente introuvable")
    return _vout(v)

@router.post("/")
def create_vente(body: VenteCreate, db: Session = Depends(get_db), u: User = Depends(get_current_user)):
    if not body.lignes:
        raise HTTPException(400, "Au moins une ligne requise")

    # Calcul
    sous_total = sum(
        (l.quantite * l.prix_unitaire) - l.remise_ligne
        for l in body.lignes
    )
    remise   = body.remise or 0
    base     = sous_total - remise
    tva_taux = body.tva_taux or 19
    tva      = round(base * tva_taux / 100, 3)
    total_ttc = round(base + tva, 3)

    numero = _gen_num(db)
    v = Vente(
        numero=numero,
        client_id=body.client_id,
        user_id=u.id,
        mode_paiement=body.mode_paiement,
        montant_especes=body.montant_especes or 0,
        montant_carte=body.montant_carte   or 0,
        montant_cheque=body.montant_cheque or 0,
        sous_total=sous_total, remise=remise,
        tva_taux=tva_taux, tva=tva, total_ttc=total_ttc,
        notes=body.notes, statut=VenteStatut.ouverte,
    )
    db.add(v); db.flush()

    for l in body.lignes:
        tot = round((l.quantite * l.prix_unitaire) - l.remise_ligne, 3)
        db.add(VenteLigne(
            vente_id=v.id, produit_id=l.produit_id,
            designation=l.designation, quantite=l.quantite,
            prix_unitaire=l.prix_unitaire, remise_ligne=l.remise_ligne,
            total=tot,
        ))

    db.commit(); db.refresh(v)
    return _vout(v)

@router.post("/{vid}/valider")
def valider_vente(
    vid: int,
    generate_invoice: bool = False,  # query param optionnel
    db: Session = Depends(get_db),
    u:  User    = Depends(get_current_user),
):
    v = db.query(Vente).filter(Vente.id == vid).first()
    if not v: raise HTTPException(404, "Vente introuvable")
    if v.statut != VenteStatut.ouverte:
        raise HTTPException(400, "Vente déjà traitée")

    v.statut = VenteStatut.validee

    # ── Générer facture liée si demandé ou si client présent ──────────
    invoice_id = None
    if (generate_invoice or v.client_id):
        try:
            from app.utils.numerotation import generer_numero_facture
            inv_num = generer_numero_facture(db, "facture")
            sous_total = float(v.sous_total or 0)
            remise     = float(v.remise or 0)
            tva_taux   = float(v.tva_taux or 19)
            base       = sous_total - remise
            tva        = round(base * tva_taux / 100, 3)
            total_ttc  = float(v.total_ttc or 0)

            inv = Invoice(
                numero=inv_num,
                type=InvoiceType.facture,
                statut=InvoiceStatut.payee,  # directement payée en caisse
                client_id=v.client_id or 1,  # fallback si pas de client
                date_emission=date.today(),
                tva_taux=tva_taux,
                sous_total=base,
                tva=tva,
                total_ttc=total_ttc,
                total_paye=total_ttc,
                solde_restant=0,
                notes=f"Vente caisse {v.numero}",
            )
            db.add(inv); db.flush()

            for l in v.lignes:
                db.add(InvoiceLigne(
                    invoice_id=inv.id,
                    designation=l.designation,
                    quantite=float(l.quantite or 1),
                    prix_unitaire=float(l.prix_unitaire or 0),
                    total=float(l.total or 0),
                    produit_id=l.produit_id,
                ))

            # Paiement automatique
            pay_num = generer_numero_paiement(db)
            mode_map = {
                "especes":PaymentMode.especes,"cheque":PaymentMode.cheque,
                "virement":PaymentMode.virement,"carte":PaymentMode.carte,
            }
            pay_mode = mode_map.get(
                str(v.mode_paiement.value if hasattr(v.mode_paiement,"value") else v.mode_paiement),
                PaymentMode.especes
            )
            pay = Payment(
                numero=pay_num,
                invoice_id=inv.id,
                client_id=v.client_id or 1,
                montant=total_ttc,
                mode=pay_mode,
                date_paiement=date.today(),
                reference=v.numero,
            )
            db.add(pay)
            v.invoice_id = inv.id
            invoice_id = inv.id

            # Log finance
            try:
                from app.models.finance import FinanceOperation, FinanceType
                cn = _cnom(v.client) if v.client else "—"
                op = FinanceOperation(
                    type=FinanceType.recette, categorie="Ventes",
                    montant=total_ttc,
                    description=f"Vente caisse {v.numero} — {cn}",
                    date_op=date.today(), reference=v.numero,
                    source_type="vente", source_id=v.id,
                    client_id=v.client_id, client_nom=cn, user_id=u.id,
                )
                db.add(op)
            except Exception as ex:
                print(f"[Finance] {ex}")
        except Exception as ex:
            print(f"[Facture auto] Erreur: {ex}")

    db.commit(); db.refresh(v)
    return {**_vout(v), "invoice_id": invoice_id}

@router.post("/{vid}/annuler")
def annuler_vente(vid: int, db: Session = Depends(get_db), u: User = Depends(get_current_user)):
    v = db.query(Vente).filter(Vente.id == vid).first()
    if not v: raise HTTPException(404, "Introuvable")
    if v.statut == VenteStatut.validee:
        raise HTTPException(400, "Impossible d\'annuler une vente validée")
    v.statut = VenteStatut.annulee
    db.commit()
    return {"message": "Annulée"}

@router.delete("/{vid}")
def delete_vente(vid: int, db: Session = Depends(get_db), u: User = Depends(get_current_user)):
    if not u.is_admin: raise HTTPException(403, "Admin requis")
    v = db.query(Vente).filter(Vente.id == vid).first()
    if not v: raise HTTPException(404, "Introuvable")
    db.delete(v); db.commit()
    return {"message": "OK"}

@router.get("/{vid}/ticket")
def get_ticket_pdf(vid: int, db: Session = Depends(get_db), u: User = Depends(get_current_user)):
    """Ticket de caisse PDF A6."""
    from reportlab.pdfgen import canvas as rl_canvas
    from reportlab.lib.pagesizes import A6
    from reportlab.lib.units import mm
    from app.models.settings import CompanySettings

    v = db.query(Vente).filter(Vente.id == vid).first()
    if not v: raise HTTPException(404, "Introuvable")

    co = db.query(CompanySettings).first()
    def gs(o, a, d=""):
        try: x = getattr(o, a, None); return str(x) if x else d
        except: return d

    co_name  = gs(co, "company_name", "STCRM")
    co_phone = gs(co, "company_phone")
    currency = gs(co, "currency", "TND")

    buf = io.BytesIO()
    W, H = A6
    c = rl_canvas.Canvas(buf, pagesize=A6)
    L = 8*mm; R = W-8*mm; y = H-10*mm

    # Header
    c.setFont("Helvetica-Bold", 13); c.drawCentredString(W/2, y, co_name); y -= 7*mm
    if co_phone:
        c.setFont("Helvetica", 8); c.drawCentredString(W/2, y, f"Tél: {co_phone}"); y -= 5*mm
    c.setStrokeGray(0.6); c.line(L, y, R, y); y -= 5*mm

    c.setFont("Helvetica-Bold", 8); c.drawString(L, y, f"Ticket: {v.numero}")
    created = str(v.created_at)[:16] if v.created_at else str(date.today())
    c.drawRightString(R, y, created); y -= 4*mm
    if v.client:
        c.setFont("Helvetica", 7.5); c.drawString(L, y, f"Client: {_cnom(v.client)}"); y -= 4*mm
    c.line(L, y, R, y); y -= 4*mm

    # En-têtes lignes
    c.setFont("Helvetica-Bold", 7)
    c.drawString(L, y, "Article")
    c.drawString(W*0.52, y, "Qté")
    c.drawString(W*0.65, y, "PU")
    c.drawRightString(R, y, "Total")
    y -= 4*mm
    c.setFont("Helvetica", 7)

    for l in v.lignes:
        desc = l.designation[:24]
        c.drawString(L, y, desc)
        c.drawString(W*0.52, y, f"{float(l.quantite):g}")
        c.drawString(W*0.65, y, f"{float(l.prix_unitaire):.2f}")
        c.drawRightString(R, y, f"{float(l.total):.3f}")
        y -= 4*mm
        if y < 20*mm:
            c.showPage(); y = H - 10*mm

    c.line(L, y, R, y); y -= 4*mm
    c.setFont("Helvetica", 8)
    if float(v.remise or 0) > 0:
        c.drawString(L, y, "Remise:"); c.drawRightString(R, y, f"-{float(v.remise):.3f}"); y -= 4*mm
    c.drawString(L, y, f"TVA ({float(v.tva_taux or 19):.0f}%):")
    c.drawRightString(R, y, f"{float(v.tva or 0):.3f}"); y -= 4*mm

    c.setFont("Helvetica-Bold", 11)
    c.drawString(L, y, "TOTAL:")
    c.drawRightString(R, y, f"{float(v.total_ttc):.3f} {currency}"); y -= 6*mm

    c.setFont("Helvetica", 7.5)
    mode_str = str(v.mode_paiement.value if hasattr(v.mode_paiement,"value") else v.mode_paiement).upper()
    c.drawString(L, y, f"Paiement: {mode_str}")
    if float(v.montant_especes or 0) > 0:
        monnaie = float(v.montant_especes) - float(v.total_ttc)
        if monnaie > 0:
            c.drawRightString(R, y, f"Rendu: {monnaie:.3f}")
    y -= 4*mm
    if v.invoice_id:
        c.drawString(L, y, f"Facture: FAC-{v.invoice_id}"); y -= 4*mm

    c.line(L, y, R, y); y -= 4*mm
    c.setFont("Helvetica", 7)
    c.drawCentredString(W/2, y, "Merci pour votre achat!"); y -= 4*mm
    c.drawCentredString(W/2, y, "STCRM v7.4")
    c.save(); buf.seek(0)
    pdf = buf.read()

    return StreamingResponse(
        io.BytesIO(pdf), media_type="application/pdf",
        headers={
            "Content-Disposition": f'inline; filename="ticket_{v.numero}.pdf"',
            "Content-Length": str(len(pdf)),
            "Access-Control-Expose-Headers": "Content-Disposition",
        }
    )
'''

# ══════════════════════════════════════════════════════════════════════
# BACKEND: main.py
# ══════════════════════════════════════════════════════════════════════
files["backend/main.py"] = '''
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.config import settings
from app.database import Base, engine, SessionLocal
from app.routes.auth        import router as auth_router
from app.routes.admin       import router as admin_router
from app.routes.client      import router as client_router
from app.routes.overview    import router as overview_router
from app.routes.inventory   import router as inventory_router
from app.routes.invoice     import router as invoice_router
from app.routes.ticket      import router as ticket_router
from app.routes.document    import router as document_router
from app.routes.transaction import router as transaction_router
from app.routes.settings    import router as settings_router
from app.routes.employee    import router as employee_router
from app.routes.employee    import res_router
from app.routes.finance     import router as finance_router
from app.routes.vente       import router as vente_router

Base.metadata.create_all(bind=engine)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Sync finance au démarrage
    db = SessionLocal()
    try:
        from app.utils.finance_sync import sync_all_payments, sync_all_salaries
        sync_all_payments(db)
        sync_all_salaries(db)
    except Exception as e:
        print(f"[Startup] Finance sync: {e}")
    finally:
        db.close()

    # Scheduler fiches de paie auto (1er du mois)
    try:
        from apscheduler.schedulers.asyncio import AsyncIOScheduler
        from apscheduler.triggers.cron import CronTrigger
        scheduler = AsyncIOScheduler()
        def _monthly():
            db2 = SessionLocal()
            try:
                from app.utils.finance_sync import generate_monthly_fiches
                generate_monthly_fiches(db2)
            except Exception as ex:
                print(f"[Scheduler] {ex}")
            finally:
                db2.close()
        scheduler.add_job(_monthly, CronTrigger(day=1, hour=6, minute=0))
        scheduler.start()
        app.state.scheduler = scheduler
        print("[Scheduler] Actif — fiches de paie auto le 1er/mois")
    except ImportError:
        print("[Scheduler] pip install apscheduler")
    except Exception as e:
        print(f"[Scheduler] {e}")

    yield

    if hasattr(app.state, "scheduler"):
        app.state.scheduler.shutdown()

app = FastAPI(title="STCRM API", version="7.4.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for d in [
    settings.UPLOAD_DIR,
    os.path.join("uploads", "employes"),
    os.path.join("uploads", "logo"),
    os.path.join("uploads", "backups"),
]:
    os.makedirs(d, exist_ok=True)

app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")

app.include_router(auth_router)
app.include_router(admin_router)
app.include_router(client_router)
app.include_router(overview_router)
app.include_router(inventory_router)
app.include_router(invoice_router)
app.include_router(ticket_router)
app.include_router(document_router)
app.include_router(transaction_router)
app.include_router(settings_router)
app.include_router(employee_router)
app.include_router(res_router)
app.include_router(finance_router)
app.include_router(vente_router)

@app.get("/")
def root():
    return {"message": "STCRM API v7.4"}
'''

# ══════════════════════════════════════════════════════════════════════
# FRONTEND: main.jsx  — BrowserRouter ICI, pas dans App.jsx
# ══════════════════════════════════════════════════════════════════════
files["frontend/src/main.jsx"] = r"""
import React from "react"
import ReactDOM from "react-dom/client"
import { BrowserRouter } from "react-router-dom"
import App from "./App.jsx"
import "./index.css"

ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <BrowserRouter>
      <App />
    </BrowserRouter>
  </React.StrictMode>
)
"""

# ══════════════════════════════════════════════════════════════════════
# FRONTEND: store/authStore.js
# ══════════════════════════════════════════════════════════════════════
files["frontend/src/store/authStore.js"] = r"""
import { create } from "zustand"
import { persist } from "zustand/middleware"

const ALL_MODULES = [
  "clients","inventaire","factures","paiements","tickets",
  "documents","transactions","finance","employes","ressources","ventes"
]

const useAuthStore = create(
  persist(
    (set, get) => ({
      token: null,
      user:  null,
      setAuth: (token, user) => set({ token, user }),
      logout: () => set({ token: null, user: null }),
      // Retourne true si l'user a accès à ce module
      hasPerm: (module) => {
        const { user } = get()
        if (!user) return false
        if (user.is_admin) return true
        const perms = user.permissions || {}
        const val = perms[module]
        if (typeof val === "string") return val.toLowerCase() === "true"
        return Boolean(val)
      },
    }),
    {
      name: "stcrm-auth",
      partialize: (s) => ({ token: s.token, user: s.user }),
    }
  )
)

export default useAuthStore
export { ALL_MODULES }
"""

# ══════════════════════════════════════════════════════════════════════
# FRONTEND: App.jsx  — PAS de BrowserRouter (déjà dans main.jsx)
# ══════════════════════════════════════════════════════════════════════
files["frontend/src/App.jsx"] = r"""
import { Routes, Route, Navigate } from "react-router-dom"
import useAuthStore from "./store/authStore"
import Layout from "./components/layout/Layout"
import Login from "./pages/Login"
import Dashboard from "./pages/Dashboard"
import ClientsList     from "./pages/clients/ClientsList"
import ClientDetail    from "./pages/clients/ClientDetail"
import InventoryList   from "./pages/inventory/InventoryList"
import InvoicesList    from "./pages/invoices/InvoicesList"
import InvoiceDetail   from "./pages/invoices/InvoiceDetail"
import TicketsList     from "./pages/tickets/TicketsList"
import TicketDetail    from "./pages/tickets/TicketDetail"
import DocumentsList   from "./pages/documents/DocumentsList"
import TransactionsList from "./pages/transactions/TransactionsList"
import AdminUsers      from "./pages/admin/AdminUsers"
import Settings        from "./pages/admin/Settings"
import EmployeesList   from "./pages/employees/EmployeesList"
import EmployeeDetail  from "./pages/employees/EmployeeDetail"
import ResourcesList   from "./pages/resources/ResourcesList"
import FinanceList     from "./pages/finance/FinanceList"
import VentesList      from "./pages/sales/VentesList"

// ── Guards ────────────────────────────────────────────────────────────
function PrivateRoute({ children }) {
  const { token } = useAuthStore()
  return token ? children : <Navigate to="/login" replace />
}

function AdminRoute({ children }) {
  const { user } = useAuthStore()
  if (!user?.is_admin) return <Navigate to="/" replace />
  return children
}

function PermRoute({ module, children }) {
  const hasPerm = useAuthStore(s => s.hasPerm)
  if (!hasPerm(module)) {
    return (
      <div className="flex flex-col items-center justify-center h-64 gap-4 text-center">
        <span className="text-5xl">🔒</span>
        <p className="text-gray-600 dark:text-gray-300 font-semibold">
          Accès refusé — module <code className="bg-gray-100 dark:bg-gray-800 px-2 py-0.5 rounded">{module}</code>
        </p>
        <p className="text-gray-400 text-sm">Contactez votre administrateur pour obtenir l'accès.</p>
      </div>
    )
  }
  return children
}

// ── Routes app — PAS de BrowserRouter ici (il est dans main.jsx) ──────
export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />

      <Route path="/" element={<PrivateRoute><Layout /></PrivateRoute>}>
        <Route index element={<Dashboard />} />

        <Route path="clients"      element={<PermRoute module="clients"><ClientsList /></PermRoute>} />
        <Route path="clients/:id"  element={<PermRoute module="clients"><ClientDetail /></PermRoute>} />

        <Route path="inventaire"   element={<PermRoute module="inventaire"><InventoryList /></PermRoute>} />

        <Route path="factures"     element={<PermRoute module="factures"><InvoicesList /></PermRoute>} />
        <Route path="factures/:id" element={<PermRoute module="factures"><InvoiceDetail /></PermRoute>} />

        <Route path="tickets"      element={<PermRoute module="tickets"><TicketsList /></PermRoute>} />
        <Route path="tickets/:id"  element={<PermRoute module="tickets"><TicketDetail /></PermRoute>} />

        <Route path="documents"    element={<PermRoute module="documents"><DocumentsList /></PermRoute>} />
        <Route path="transactions" element={<PermRoute module="transactions"><TransactionsList /></PermRoute>} />

        <Route path="finance"      element={<PermRoute module="finance"><FinanceList /></PermRoute>} />

        <Route path="ventes"       element={<PermRoute module="ventes"><VentesList /></PermRoute>} />

        <Route path="employes"     element={<PermRoute module="employes"><EmployeesList /></PermRoute>} />
        <Route path="employes/:id" element={<PermRoute module="employes"><EmployeeDetail /></PermRoute>} />

        <Route path="ressources"   element={<PermRoute module="ressources"><ResourcesList /></PermRoute>} />

        <Route path="settings"     element={<AdminRoute><Settings /></AdminRoute>} />
        <Route path="admin"        element={<AdminRoute><AdminUsers /></AdminRoute>} />
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
"""

# ══════════════════════════════════════════════════════════════════════
# FRONTEND: Sidebar.jsx  — scrollbar invisible, tous items + perms
# ══════════════════════════════════════════════════════════════════════
files["frontend/src/components/layout/Sidebar.jsx"] = r"""
import { useEffect } from "react"
import { NavLink, useNavigate, useLocation } from "react-router-dom"
import useAuthStore from "../../store/authStore"

const _ev = {}
export const sidebarEvents = {
  on:   (e, cb) => { if (!_ev[e]) _ev[e] = []; _ev[e].push(cb) },
  off:  (e, cb) => { if (_ev[e]) _ev[e] = _ev[e].filter(f => f !== cb) },
  emit: (e)     => { if (_ev[e]) _ev[e].forEach(cb => cb()) },
}

// Navigation — perm:null = toujours visible
// sub:true = action rapide (caché en mode collapsed)
const SECTIONS = [
  { label: null, items: [
    { to: "/", exact: true, icon: "📊", label: "Dashboard" },
  ]},
  { label: "Clients", perm: "clients", items: [
    { to: "/clients", icon: "👥", label: "Clients" },
    { action: "new-client", path: "/clients", icon: "➕", label: "Nouveau client", sub: true },
  ]},
  { label: "Inventaire", perm: "inventaire", items: [
    { to: "/inventaire", icon: "📦", label: "Stock & Séries" },
    { action: "new-produit",  path: "/inventaire", icon: "➕", label: "Nouveau produit", sub: true },
    { action: "new-lot",      path: "/inventaire", icon: "📋", label: "Lot kit",          sub: true },
    { action: "new-lot-sn",   path: "/inventaire", icon: "🔢", label: "Lot S/N (IMEI)",   sub: true },
  ]},
  { label: "Factures", perm: "factures", items: [
    { to: "/factures", icon: "🧾", label: "Factures & Devis" },
    { action: "new-facture", path: "/factures", icon: "➕", label: "Nouvelle facture", sub: true },
    { action: "new-devis",   path: "/factures", icon: "📄", label: "Nouveau devis",   sub: true },
  ]},
  { label: "Caisse", perm: "ventes", items: [
    { to: "/ventes", icon: "🛒", label: "Ventes / Caisse" },
    { action: "new-vente", path: "/ventes", icon: "➕", label: "Nouvelle vente", sub: true },
  ]},
  { label: "Finance", perm: "finance", items: [
    { to: "/finance", icon: "💳", label: "Finance" },
    { action: "new-op", path: "/finance", icon: "➕", label: "Nouvelle opération", sub: true },
  ]},
  { label: "Support", perm: "tickets", items: [
    { to: "/tickets", icon: "🎫", label: "Tickets" },
    { action: "new-ticket", path: "/tickets", icon: "➕", label: "Nouveau ticket", sub: true },
  ]},
  { label: "Documents", perm: "documents", items: [
    { to: "/documents", icon: "📁", label: "Documents" },
  ]},
  { label: "Historique", perm: "transactions", items: [
    { to: "/transactions", icon: "📋", label: "Transactions" },
  ]},
  { label: "Employés", perm: "employes", items: [
    { to: "/employes", icon: "👔", label: "Employés" },
    { action: "new-employe", path: "/employes", icon: "➕", label: "Nouvel employé", sub: true },
  ]},
  { label: "Ressources", perm: "ressources", items: [
    { to: "/ressources", icon: "🚗", label: "Ressources" },
    { action: "new-ressource", path: "/ressources", icon: "➕", label: "Nouvelle ressource", sub: true },
  ]},
]

const ADMIN_ITEMS = [
  { to: "/settings", icon: "⚙️",  label: "Paramètres" },
  { to: "/admin",    icon: "🛡️", label: "Utilisateurs" },
]

export default function Sidebar({ collapsed, onToggle, onClose }) {
  const { user, logout, hasPerm } = useAuthStore()
  const navigate  = useNavigate()
  const location  = useLocation()

  useEffect(() => {
    localStorage.setItem("sidebar_collapsed", collapsed ? "1" : "0")
  }, [collapsed])

  const go = (action, path) => {
    onClose?.()
    navigate(path)
    setTimeout(() => sidebarEvents.emit(action), 200)
  }

  // Classes d'un item nav
  const ic = (active, sub = false) => {
    const base = "flex items-center rounded-lg transition-colors duration-100 select-none"
    const size = collapsed
      ? "justify-center p-2 w-8 h-8 mx-auto"
      : sub
        ? "gap-2 px-2 py-1.5 ml-5 text-[11px]"
        : "gap-2.5 px-2.5 py-2 text-xs font-medium"
    const color = active
      ? "bg-blue-50 dark:bg-blue-900/20 text-blue-700 dark:text-blue-400 font-semibold"
      : sub
        ? "text-gray-400 hover:text-gray-600 dark:hover:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-800"
        : "text-gray-600 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-800 hover:text-gray-900 dark:hover:text-gray-100"
    return `${base} ${size} ${color}`
  }

  const bc = (sub = false) =>
    `w-full flex items-center rounded-lg transition-colors duration-100 cursor-pointer ` +
    `text-gray-400 hover:text-gray-600 dark:hover:text-gray-200 hover:bg-gray-100 dark:hover:bg-gray-800 ` +
    (collapsed
      ? "justify-center p-2 w-8 h-8 mx-auto"
      : sub ? "gap-2 px-2 py-1.5 ml-5 text-[11px]" : "gap-2.5 px-2.5 py-2 text-xs font-medium")

  const visible = SECTIONS.filter(s => !s.perm || hasPerm(s.perm))

  return (
    <div className={[
      "flex flex-col h-full bg-white dark:bg-gray-900",
      "border-r border-gray-200 dark:border-gray-800 transition-all duration-200",
      collapsed ? "w-[52px]" : "w-[220px]",
    ].join(" ")}>

      {/* Logo + toggle */}
      <div className="flex-shrink-0 flex items-center h-12 px-2 border-b border-gray-200 dark:border-gray-800">
        {!collapsed && (
          <div className="flex items-center gap-2 flex-1 min-w-0">
            <div className="w-7 h-7 flex-shrink-0 bg-gradient-to-br from-blue-600 to-blue-800 rounded-lg flex items-center justify-center text-white font-bold text-[10px] shadow">ST</div>
            <div className="min-w-0">
              <p className="font-bold text-gray-900 dark:text-white text-xs leading-tight">STCRM</p>
              <p className="text-[9px] text-gray-400">v7.4 Pro</p>
            </div>
          </div>
        )}
        {collapsed && (
          <div className="w-7 h-7 mx-auto flex-shrink-0 bg-gradient-to-br from-blue-600 to-blue-800 rounded-lg flex items-center justify-center text-white font-bold text-[10px] shadow">ST</div>
        )}
        <button
          onClick={onToggle}
          className="flex-shrink-0 ml-auto flex items-center justify-center w-6 h-6 rounded-md text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors"
          title={collapsed ? "Agrandir" : "Réduire"}
        >
          <svg className={`w-3.5 h-3.5 transition-transform duration-200 ${collapsed ? "rotate-180" : ""}`}
            fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M11 19l-7-7 7-7m8 14l-7-7 7-7" />
          </svg>
        </button>
      </div>

      {/* Navigation — scrollable, barre invisible */}
      <nav
        className="flex-1 min-h-0 overflow-y-auto overflow-x-hidden py-1.5 px-1.5"
        style={{ scrollbarWidth: "none", msOverflowStyle: "none" }}
      >
        <style>{`nav::-webkit-scrollbar { display: none; }`}</style>

        <div className="space-y-px">
          {visible.map((sec, si) => (
            <div key={si} className="mb-0.5">
              {sec.label && !collapsed && (
                <p className="px-2 pt-2.5 pb-0.5 text-[9px] font-bold text-gray-400 uppercase tracking-widest select-none">
                  {sec.label}
                </p>
              )}
              {sec.label && collapsed && si > 0 && (
                <div className="border-t border-gray-100 dark:border-gray-800 mx-1 my-1" />
              )}
              <div className="space-y-px">
                {sec.items.map((item, ii) => {
                  if (item.to) {
                    const active = item.exact
                      ? location.pathname === item.to
                      : location.pathname.startsWith(item.to)
                    return (
                      <NavLink
                        key={ii}
                        to={item.to}
                        end={item.exact}
                        onClick={onClose}
                        className={ic(active, item.sub)}
                        title={collapsed || item.sub ? item.label : undefined}
                      >
                        <span className="text-sm flex-shrink-0 leading-none">{item.icon}</span>
                        {!collapsed && <span className="truncate">{item.label}</span>}
                      </NavLink>
                    )
                  }
                  // Bouton action rapide — caché en collapsed
                  if (item.sub && collapsed) return null
                  return (
                    <button
                      key={ii}
                      className={bc(item.sub)}
                      onClick={() => go(item.action, item.path)}
                      title={item.label}
                    >
                      <span className="text-sm flex-shrink-0 leading-none">{item.icon}</span>
                      {!collapsed && <span className="truncate">{item.label}</span>}
                    </button>
                  )
                })}
              </div>
            </div>
          ))}

          {/* Section Admin */}
          {user?.is_admin && (
            <div className="mb-0.5">
              <div className="border-t border-gray-200 dark:border-gray-700 mx-0 my-2" />
              {!collapsed && (
                <p className="px-2 pb-0.5 text-[9px] font-bold text-gray-400 uppercase tracking-widest">
                  Admin
                </p>
              )}
              <div className="space-y-px">
                {ADMIN_ITEMS.map((item, i) => {
                  const active = location.pathname.startsWith(item.to)
                  return (
                    <NavLink
                      key={i}
                      to={item.to}
                      onClick={onClose}
                      title={collapsed ? item.label : undefined}
                      className={ic(active)}
                    >
                      <span className="text-sm flex-shrink-0 leading-none">{item.icon}</span>
                      {!collapsed && <span className="truncate">{item.label}</span>}
                    </NavLink>
                  )
                })}
              </div>
            </div>
          )}
        </div>
      </nav>

      {/* User footer */}
      <div className="flex-shrink-0 border-t border-gray-200 dark:border-gray-800 px-1.5 py-2">
        {collapsed ? (
          <div className="flex flex-col items-center gap-1.5">
            <div className={`w-7 h-7 rounded-lg flex items-center justify-center text-white text-[10px] font-bold ${user?.is_admin ? "bg-purple-600" : "bg-gray-500"}`}>
              {user?.full_name?.charAt(0)?.toUpperCase() || "U"}
            </div>
            <button
              onClick={() => { logout(); onClose?.() }}
              title="Déconnexion"
              className="p-1 text-gray-400 hover:text-red-500 hover:bg-red-50 dark:hover:bg-red-900/20 rounded-lg transition-colors"
            >
              <svg className="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                  d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1" />
              </svg>
            </button>
          </div>
        ) : (
          <div className="flex items-center gap-2">
            <div className={`w-7 h-7 flex-shrink-0 rounded-lg flex items-center justify-center text-white text-[10px] font-bold ${user?.is_admin ? "bg-purple-600" : user?.is_commercial ? "bg-blue-600" : "bg-gray-500"}`}>
              {user?.full_name?.charAt(0)?.toUpperCase() || "U"}
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-[11px] font-semibold text-gray-900 dark:text-white truncate">{user?.full_name}</p>
              <p className="text-[9px] text-gray-400">
                {user?.is_admin ? "Admin" : user?.is_commercial ? "Commercial" : "Utilisateur"}
              </p>
            </div>
            <button
              onClick={() => { logout(); onClose?.() }}
              title="Déconnexion"
              className="flex-shrink-0 p-1 text-gray-400 hover:text-red-500 hover:bg-red-50 dark:hover:bg-red-900/20 rounded-lg transition-colors"
            >
              <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                  d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1" />
              </svg>
            </button>
          </div>
        )}
      </div>
    </div>
  )
}
"""

# ══════════════════════════════════════════════════════════════════════
# WRITER
# ══════════════════════════════════════════════════════════════════════
def write():
    ok = fail = 0
    for rel_path, content in files.items():
        full = os.path.join(BASE, rel_path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        try:
            with open(full, "w", encoding="utf-8") as f:
                f.write(content.lstrip("\n"))
            print(f"  ✓  {rel_path}")
            ok += 1
        except Exception as e:
            print(f"  ✗  {rel_path}  →  {e}")
            fail += 1

    print()
    print("=" * 65)
    print(f"  {ok} fichiers écrits,  {fail} erreurs")
    print("=" * 65)
    print()
    print("ÉTAPES — À SUIVRE DANS CET ORDRE:")
    print()
    print("  1. Adminer → stcrm2 → final_migration.sql")
    print()
    print("  2. Vérifier bcrypt installé:")
    print("     cd backend")
    print("     pip install bcrypt")
    print("     pip install apscheduler")
    print()
    print("  3. Reset admin (OBLIGATOIRE si login ne marche pas):")
    print("     cd backend")
    print("     python reset_admin.py")
    print("     → Doit afficher: ✓ Vérification login: OK")
    print()
    print("  4. Démarrer backend:")
    print("     python -m uvicorn main:app --reload --port 8800")
    print()
    print("  5. Frontend:")
    print("     cd ../frontend && npm run dev")
    print()
    print("  Connexion: admin@stcrm.com / admin123")


if __name__ == "__main__":
    write()