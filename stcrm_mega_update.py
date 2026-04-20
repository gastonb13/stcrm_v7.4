"""
STCRM v7.4 — MEGA UPDATE COMPLET
==================================
Un seul fichier. Exécuter depuis C:\\server\\stcrcm_v7.4\\
> python stcrm_mega_update.py

Contenu:
  SQL:
    - permissions dans users (si pas encore fait)
    - produits: is_serialise, type_serie (kit/sn)
    - finance: colonnes liens déjà faites (idempotent)
    - fiche_paie_files

  Backend:
    - utils/auth.py          permissions enforce backend
    - models/user.py         is_commercial + permissions
    - models/inventory.py    is_serialise, type_serie sur Produit
    - routes/client.py       liste clients pour selects (sans perm)
    - routes/inventory.py    produits avec serialisation
    - routes/finance.py      filtres complets + widgets
    - routes/employee.py     fiche de paie fixed
    - main.py                lifespan sync

  Frontend:
    - store/authStore.js     expose permissions
    - components/ui/PermGuard.jsx  composant garde permission
    - components/layout/Sidebar.jsx  scrollable, items selon perms
    - App.jsx                PermRoute fonctionnel
    - pages/inventory/InventoryList.jsx  produit serialise/sn/kit
    - pages/invoices/InvoicesList.jsx    clients depuis /clients/liste
    - pages/finance/FinanceList.jsx      filtres + widgets améliorés
    - pages/admin/AdminUsers.jsx         gestion permissions
"""
import os
BASE = os.path.dirname(os.path.abspath(__file__))
files = {}

# ══════════════════════════════════════════════════════════════════════
# SQL
# ══════════════════════════════════════════════════════════════════════
files["mega_update_migration.sql"] = r"""
USE stcrm2;

-- Permissions + is_commercial sur users
ALTER TABLE users
  ADD COLUMN IF NOT EXISTS permissions JSON DEFAULT NULL,
  ADD COLUMN IF NOT EXISTS is_commercial TINYINT(1) DEFAULT 0,
  ADD COLUMN IF NOT EXISTS updated_at DATETIME DEFAULT NULL ON UPDATE CURRENT_TIMESTAMP;

-- Mettre les permissions à TRUE pour les admins existants
UPDATE users SET permissions = JSON_OBJECT(
  'clients',      true, 'inventaire', true, 'factures',     true,
  'paiements',    true, 'tickets',    true, 'documents',    true,
  'transactions', true, 'finance',    true, 'employes',     true,
  'ressources',   true
) WHERE is_admin = 1 AND (permissions IS NULL OR JSON_LENGTH(permissions) = 0);

-- Produits: serialisation
ALTER TABLE produits
  ADD COLUMN IF NOT EXISTS is_serialise TINYINT(1) DEFAULT 0,
  ADD COLUMN IF NOT EXISTS type_serie   ENUM('kit','sn') DEFAULT 'sn';

-- Finance operations: liens (idempotent)
ALTER TABLE finance_operations
  ADD COLUMN IF NOT EXISTS source_type  VARCHAR(50)  NULL,
  ADD COLUMN IF NOT EXISTS source_id    INT          NULL,
  ADD COLUMN IF NOT EXISTS invoice_id   INT          NULL,
  ADD COLUMN IF NOT EXISTS payment_id   INT          NULL,
  ADD COLUMN IF NOT EXISTS salary_id    INT          NULL,
  ADD COLUMN IF NOT EXISTS employee_id  INT          NULL,
  ADD COLUMN IF NOT EXISTS client_id    INT          NULL,
  ADD COLUMN IF NOT EXISTS client_nom   VARCHAR(200) NULL;

-- Index finance
CREATE INDEX IF NOT EXISTS idx_fo_payment  ON finance_operations(payment_id);
CREATE INDEX IF NOT EXISTS idx_fo_salary   ON finance_operations(salary_id);
CREATE INDEX IF NOT EXISTS idx_fo_date     ON finance_operations(date_op);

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

SELECT 'Mega Update Migration OK' AS status;
"""

# ══════════════════════════════════════════════════════════════════════
# BACKEND: models/user.py
# ══════════════════════════════════════════════════════════════════════
files["backend/app/models/user.py"] = '''
from sqlalchemy import Column, Integer, String, Boolean, DateTime, JSON
from sqlalchemy.sql import func
from app.database import Base

class User(Base):
    __tablename__ = "users"
    id              = Column(Integer, primary_key=True, index=True)
    full_name       = Column(String(100), nullable=False)
    email           = Column(String(100), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    is_active       = Column(Boolean, default=True)
    is_admin        = Column(Boolean, default=False)
    is_commercial   = Column(Boolean, default=False)
    permissions     = Column(JSON, default={})
    created_at      = Column(DateTime(timezone=True), server_default=func.now())
    updated_at      = Column(DateTime(timezone=True), onupdate=func.now())
'''

# ══════════════════════════════════════════════════════════════════════
# BACKEND: utils/auth.py  — permissions enforcement
# ══════════════════════════════════════════════════════════════════════
files["backend/app/utils/auth.py"] = '''
from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from app.config import settings
from app.database import get_db
from app.models.user import User

pwd_context   = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

ALL_PERMS = ["clients","inventaire","factures","paiements","tickets",
             "documents","transactions","finance","employes","ressources"]

def hash_password(p: str) -> str:     return pwd_context.hash(p)
def verify_password(p, h) -> bool:    return pwd_context.verify(p, h)

def create_access_token(data: dict, expires_delta: Optional[timedelta]=None) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)

def get_current_user(token: str=Depends(oauth2_scheme), db: Session=Depends(get_db)) -> User:
    exc = HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                        detail="Token invalide ou expiré",
                        headers={"WWW-Authenticate":"Bearer"})
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        email: str = payload.get("sub")
        if not email: raise exc
    except JWTError:
        raise exc
    user = db.query(User).filter(User.email==email).first()
    if not user:        raise exc
    if not user.is_active: raise HTTPException(400, "Utilisateur inactif")
    return user

def get_current_admin(u: User=Depends(get_current_user)) -> User:
    if not u.is_admin: raise HTTPException(403,"Accès admin requis")
    return u

def has_perm(user: User, module: str) -> bool:
    """Vérifie si l'utilisateur a accès à un module."""
    if user.is_admin: return True
    perms = user.permissions or {}
    return bool(perms.get(module, False))

def require_permission(module: str):
    """Dépendance FastAPI — lève 403 si pas la permission."""
    def checker(u: User=Depends(get_current_user)) -> User:
        if not has_perm(u, module):
            raise HTTPException(403, f"Accès au module '{module}' non autorisé")
        return u
    return checker
'''

# ══════════════════════════════════════════════════════════════════════
# BACKEND: models/inventory.py  (ajout is_serialise + type_serie)
# ══════════════════════════════════════════════════════════════════════
files["backend/app/models/inventory.py"] = '''
from sqlalchemy import Column, Integer, String, Text, Float, DateTime, Enum, ForeignKey, Date, Boolean, SmallInteger
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
import enum

class SerieStatut(str, enum.Enum):
    disponible = "disponible"
    transfere  = "transfere"
    injecte    = "injecte"

class TransfertSens(str, enum.Enum):
    entrepot_commercial = "entrepot_commercial"
    commercial_pos      = "commercial_pos"

class TypeSerie(str, enum.Enum):
    kit = "kit"
    sn  = "sn"

class Depot(Base):
    __tablename__ = "depots"
    id          = Column(Integer, primary_key=True, index=True)
    nom         = Column(String(200), nullable=False)
    adresse     = Column(Text, nullable=True)
    responsable = Column(String(200), nullable=True)
    actif       = Column(Boolean, nullable=True, default=True)
    created_at  = Column(DateTime(timezone=True), server_default=func.now())
    lots        = relationship("Lot", back_populates="depot")

class Categorie(Base):
    __tablename__ = "categories"
    id          = Column(Integer, primary_key=True, index=True)
    nom         = Column(String(100), nullable=False, unique=True)
    description = Column(Text, nullable=True)
    created_at  = Column(DateTime(timezone=True), server_default=func.now())
    produits    = relationship("Produit", back_populates="categorie")

class Produit(Base):
    __tablename__ = "produits"
    id            = Column(Integer, primary_key=True, index=True)
    nom           = Column(String(150), nullable=False)
    description   = Column(Text, nullable=True)
    reference     = Column(String(100), nullable=True)
    prix_unitaire = Column(Float, nullable=True)
    prix_achat    = Column(Float, nullable=True)
    prix_vente    = Column(Float, nullable=True)
    categorie_id  = Column(Integer, ForeignKey("categories.id"), nullable=True)
    code_barres   = Column(String(255), nullable=True)
    fournisseur   = Column(String(255), nullable=True)
    unite         = Column(String(50), nullable=True)
    emplacement   = Column(String(255), nullable=True)
    stock_minimum = Column(Integer, nullable=True, default=0)
    notes         = Column(Text, nullable=True)
    actif         = Column(Boolean, nullable=True, default=True)
    # Serialisation
    is_serialise  = Column(SmallInteger, nullable=True, default=0)
    type_serie    = Column(Enum(TypeSerie), nullable=True, default=TypeSerie.sn)
    created_at    = Column(DateTime(timezone=True), server_default=func.now())
    updated_at    = Column(DateTime(timezone=True), onupdate=func.now())
    categorie     = relationship("Categorie", back_populates="produits")
    lots          = relationship("Lot", back_populates="produit", cascade="all, delete-orphan")

class Lot(Base):
    __tablename__ = "lots"
    id         = Column(Integer, primary_key=True, index=True)
    produit_id = Column(Integer, ForeignKey("produits.id"), nullable=False)
    depot_id   = Column(Integer, ForeignKey("depots.id"), nullable=True)
    kit_debut  = Column(String(50), nullable=False)
    kit_fin    = Column(String(50), nullable=False)
    quantite   = Column(Integer, nullable=False)
    date_lot   = Column(Date, nullable=True)
    notes      = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    produit    = relationship("Produit", back_populates="lots")
    depot      = relationship("Depot", back_populates="lots")
    series     = relationship("Serie", back_populates="lot", cascade="all, delete-orphan")

class Serie(Base):
    __tablename__ = "series"
    id                    = Column(Integer, primary_key=True, index=True)
    lot_id                = Column(Integer, ForeignKey("lots.id"), nullable=False)
    produit_id            = Column(Integer, ForeignKey("produits.id"), nullable=False)
    numero                = Column(String(50), nullable=False, index=True)
    statut                = Column(Enum(SerieStatut), default=SerieStatut.disponible)
    client_id             = Column(Integer, ForeignKey("clients.id"), nullable=True)
    destination_injection = Column(String(200), nullable=True)
    date_transfert        = Column(Date, nullable=True)
    date_injection        = Column(Date, nullable=True)
    notes                 = Column(Text, nullable=True)
    commercial_id         = Column(Integer, ForeignKey("users.id"), nullable=True)
    depot_id              = Column(Integer, ForeignKey("depots.id"), nullable=True)
    pos_client_id         = Column(Integer, ForeignKey("clients.id"), nullable=True)
    created_at            = Column(DateTime(timezone=True), server_default=func.now())
    updated_at            = Column(DateTime(timezone=True), onupdate=func.now())
    lot        = relationship("Lot", back_populates="series")
    produit    = relationship("Produit")
    client     = relationship("Client", foreign_keys=[client_id])
    commercial = relationship("User",   foreign_keys=[commercial_id])
    pos_client = relationship("Client", foreign_keys=[pos_client_id])

class Transfert(Base):
    __tablename__ = "transferts"
    id                         = Column(Integer, primary_key=True, index=True)
    numero                     = Column(String(50), unique=True, nullable=False, index=True)
    sens                       = Column(Enum(TransfertSens), nullable=True)
    statut                     = Column(String(20), nullable=True, default="confirme")
    produit_id                 = Column(Integer, ForeignKey("produits.id"), nullable=False)
    lot_id                     = Column(Integer, ForeignKey("lots.id"), nullable=True)
    expediteur_id              = Column(Integer, ForeignKey("users.id"), nullable=False)
    destinataire_commercial_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    destinataire_client_id     = Column(Integer, ForeignKey("clients.id"), nullable=True)
    quantite                   = Column(Integer, nullable=False)
    date_transfert             = Column(Date, nullable=False)
    notes                      = Column(Text, nullable=True)
    series                     = Column(Text, nullable=True)
    direction                  = Column(String(50), nullable=True)
    depot_id                   = Column(Integer, ForeignKey("depots.id"), nullable=True)
    from_user_id               = Column(Integer, ForeignKey("users.id"), nullable=True)
    to_user_id                 = Column(Integer, ForeignKey("users.id"), nullable=True)
    to_client_id               = Column(Integer, ForeignKey("clients.id"), nullable=True)
    series_ids                 = Column(Text, nullable=True)
    created_at                 = Column(DateTime(timezone=True), server_default=func.now())
    updated_at                 = Column(DateTime(timezone=True), onupdate=func.now())
    produit                  = relationship("Produit")
    lot                      = relationship("Lot")
    depot                    = relationship("Depot")
    expediteur               = relationship("User", foreign_keys=[expediteur_id])
    from_user                = relationship("User", foreign_keys=[from_user_id])
    to_user                  = relationship("User", foreign_keys=[to_user_id])
    to_client                = relationship("Client", foreign_keys=[to_client_id])
    destinataire_commercial  = relationship("User",   foreign_keys=[destinataire_commercial_id])
    destinataire_client      = relationship("Client", foreign_keys=[destinataire_client_id])
'''

# ══════════════════════════════════════════════════════════════════════
# BACKEND: routes/client.py  — liste légère pour selects
# ══════════════════════════════════════════════════════════════════════
files["backend/app/routes/client.py"] = '''
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional
from pydantic import BaseModel
from datetime import date, datetime
from app.database import get_db
from app.models.client import Client, ClientType
from app.utils.auth import get_current_user, require_permission
from app.models.user import User

router = APIRouter(prefix="/clients", tags=["Clients"])

def _cnom(c):
    if c.type == ClientType.pos or str(c.type) == "pos":
        return c.nom_pos or c.code_pos or f"POS #{c.id}"
    return f"{c.prenom or ''} {c.nom or ''}".strip() or f"Client #{c.id}"

def _out(c):
    return {
        "id":c.id,"type":str(c.type.value if hasattr(c.type,"value") else c.type),
        "nom":c.nom,"prenom":c.prenom,"nom_pos":c.nom_pos,"code_pos":c.code_pos,
        "telephone":c.telephone,"email":c.email,"adresse":c.adresse,
        "zone":c.zone,"secteur":c.secteur,"responsable":c.responsable,
        "cin_responsable":c.cin_responsable,"rne":c.rne,"matricule_fiscale":c.matricule_fiscale,
        "date_creation":str(c.date_creation) if c.date_creation else None,
        "date_suspension":str(c.date_suspension) if c.date_suspension else None,
        "created_at":str(c.created_at),
        "display_name": _cnom(c),
    }

class ClientCreate(BaseModel):
    type: str
    nom: Optional[str]=None; prenom: Optional[str]=None
    code_pos: Optional[str]=None; nom_pos: Optional[str]=None
    date_creation: Optional[date]=None; date_suspension: Optional[date]=None
    zone: Optional[str]=None; secteur: Optional[str]=None; adresse: Optional[str]=None
    responsable: Optional[str]=None; cin_responsable: Optional[str]=None
    rne: Optional[str]=None; matricule_fiscale: Optional[str]=None
    telephone: Optional[str]=None; email: Optional[str]=None

class ClientUpdate(BaseModel):
    type: Optional[str]=None; nom: Optional[str]=None; prenom: Optional[str]=None
    code_pos: Optional[str]=None; nom_pos: Optional[str]=None
    date_creation: Optional[date]=None; date_suspension: Optional[date]=None
    zone: Optional[str]=None; secteur: Optional[str]=None; adresse: Optional[str]=None
    responsable: Optional[str]=None; cin_responsable: Optional[str]=None
    rne: Optional[str]=None; matricule_fiscale: Optional[str]=None
    telephone: Optional[str]=None; email: Optional[str]=None

# ── Endpoint léger pour tous les selects — pas de restriction perm (lecture seule)
@router.get("/liste")
def liste_clients(db: Session=Depends(get_db), u: User=Depends(get_current_user)):
    """Retourne tous les clients en format minimal pour les <select>."""
    rows = db.query(Client).order_by(Client.nom_pos, Client.nom).all()
    return [{"id":c.id,"type":str(c.type.value if hasattr(c.type,"value") else c.type),
             "display_name":_cnom(c),"telephone":c.telephone or "",
             "code_pos":c.code_pos or ""} for c in rows]

@router.get("/")
def get_clients(
    page:int=Query(1,ge=1), page_size:int=Query(20,ge=1,le=500),
    search:Optional[str]=Query(None), type:Optional[str]=Query(None),
    zone:Optional[str]=Query(None),
    db:Session=Depends(get_db), u:User=Depends(require_permission("clients"))
):
    q = db.query(Client)
    if search: q=q.filter(Client.nom.ilike(f"%{search}%")|Client.prenom.ilike(f"%{search}%")|Client.nom_pos.ilike(f"%{search}%")|Client.code_pos.ilike(f"%{search}%")|Client.telephone.ilike(f"%{search}%"))
    if type:   q=q.filter(Client.type==type)
    if zone:   q=q.filter(Client.zone.ilike(f"%{zone}%"))
    total=q.count()
    return {"total":total,"page":page,"page_size":page_size,
            "results":[_out(c) for c in q.offset((page-1)*page_size).limit(page_size).all()]}

@router.get("/{cid}")
def get_client(cid:int, db:Session=Depends(get_db), u:User=Depends(require_permission("clients"))):
    c=db.query(Client).filter(Client.id==cid).first()
    if not c: raise HTTPException(404,"Client introuvable")
    return _out(c)

@router.post("/")
def create_client(body:ClientCreate, db:Session=Depends(get_db), u:User=Depends(require_permission("clients"))):
    c=Client(**body.model_dump()); db.add(c); db.commit(); db.refresh(c); return _out(c)

@router.put("/{cid}")
def update_client(cid:int, body:ClientUpdate, db:Session=Depends(get_db), u:User=Depends(require_permission("clients"))):
    c=db.query(Client).filter(Client.id==cid).first()
    if not c: raise HTTPException(404,"Introuvable")
    for k,v in body.model_dump(exclude_unset=True).items(): setattr(c,k,v)
    db.commit(); db.refresh(c); return _out(c)

@router.delete("/{cid}")
def delete_client(cid:int, db:Session=Depends(get_db), u:User=Depends(require_permission("clients"))):
    c=db.query(Client).filter(Client.id==cid).first()
    if not c: raise HTTPException(404,"Introuvable")
    db.delete(c); db.commit(); return {"message":"Client supprimé"}
'''

# ══════════════════════════════════════════════════════════════════════
# BACKEND: routes/inventory.py  — produits sérialisés
# ══════════════════════════════════════════════════════════════════════
files["backend/app/routes/inventory.py"] = '''
import io, json
from datetime import date
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import Optional, List
from pydantic import BaseModel

from app.database import get_db
from app.models.inventory import (Categorie, Produit, Lot, Serie, SerieStatut,
                                   Transfert, TransfertSens, Depot, TypeSerie)
from app.models.user import User
from app.utils.auth import get_current_user, require_permission, has_perm

router = APIRouter(prefix="/inventaire", tags=["Inventaire"])

def _perm(u): return require_permission("inventaire")

def _pout(p):
    return {"id":p.id,"nom":p.nom,"description":p.description,"reference":p.reference,
            "code_barres":p.code_barres,"categorie_id":p.categorie_id,
            "prix_unitaire":p.prix_unitaire,"prix_achat":float(p.prix_achat) if p.prix_achat else None,
            "prix_vente":float(p.prix_vente) if p.prix_vente else None,
            "unite":p.unite,"emplacement":p.emplacement,"fournisseur":p.fournisseur,
            "stock_minimum":p.stock_minimum,"actif":p.actif,"notes":p.notes,
            "is_serialise":bool(p.is_serialise),
            "type_serie":str(p.type_serie.value if hasattr(p.type_serie,"value") else (p.type_serie or "sn"))}

def _lot_stats(lot):
    s=lot.series
    return {"total_disponible":sum(1 for x in s if x.statut==SerieStatut.disponible),
            "total_transfere":sum(1 for x in s if x.statut==SerieStatut.transfere),
            "total_injecte":sum(1 for x in s if x.statut==SerieStatut.injecte)}

def _lout(lot):
    d={c.name:getattr(lot,c.name) for c in lot.__table__.columns}
    d.update(_lot_stats(lot)); return d

def _sout(s):
    return {"id":s.id,"lot_id":s.lot_id,"produit_id":s.produit_id,"numero":s.numero,
            "statut":str(s.statut.value if hasattr(s.statut,"value") else s.statut),
            "depot_id":s.depot_id,"commercial_id":s.commercial_id,"pos_client_id":s.pos_client_id,
            "destination_injection":s.destination_injection,
            "date_transfert":str(s.date_transfert) if s.date_transfert else None,
            "date_injection":str(s.date_injection) if s.date_injection else None}

def _tout(t):
    return {"id":t.id,"numero":t.numero,
            "sens":str(t.sens.value if hasattr(t.sens,"value") else t.sens) if t.sens else None,
            "direction":t.direction,"statut":t.statut,"produit_id":t.produit_id,"lot_id":t.lot_id,
            "depot_id":t.depot_id,"expediteur_id":t.expediteur_id,"from_user_id":t.from_user_id,
            "to_user_id":t.to_user_id,"to_client_id":t.to_client_id,
            "quantite":t.quantite,"date_transfert":str(t.date_transfert),
            "notes":t.notes,"series_ids":t.series_ids,"series":t.series}

def _gen_trf_num(db):
    y=date.today().year; c=db.query(Transfert).filter(Transfert.numero.like(f"TRF-{y}-%")).count()
    return f"TRF-{y}-{str(c+1).zfill(4)}"

# ── Schémas ───────────────────────────────────────────────────────────
class DepotBody(BaseModel):
    nom:str; adresse:Optional[str]=None; responsable:Optional[str]=None

class CatBody(BaseModel):
    nom:str; description:Optional[str]=None

class ProduitBody(BaseModel):
    nom:str; description:Optional[str]=None; reference:Optional[str]=None
    code_barres:Optional[str]=None; categorie_id:Optional[int]=None
    prix_unitaire:Optional[float]=None; prix_achat:Optional[float]=None
    prix_vente:Optional[float]=None; unite:Optional[str]=None
    emplacement:Optional[str]=None; fournisseur:Optional[str]=None
    stock_minimum:Optional[int]=0; notes:Optional[str]=None
    is_serialise:Optional[bool]=False; type_serie:Optional[str]="sn"

class LotBody(BaseModel):
    produit_id:int; depot_id:Optional[int]=None
    kit_debut:str; kit_fin:str
    date_lot:Optional[date]=None; notes:Optional[str]=None

class LotSNBody(BaseModel):
    """Pour les produits sérialisés en mode S/N individuel."""
    produit_id:int; depot_id:Optional[int]=None
    numeros:List[str]  # liste d'IMEI/SN
    date_lot:Optional[date]=None; notes:Optional[str]=None

class TransfertBody(BaseModel):
    direction:str; produit_id:int; lot_id:int
    depot_id:Optional[int]=None
    to_user_id:Optional[int]=None; to_client_id:Optional[int]=None
    series_numeros:List[str]
    date_transfert:date; notes:Optional[str]=None

# ── Dépôts ────────────────────────────────────────────────────────────
@router.get("/depots")
def get_depots(db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    return [{"id":d.id,"nom":d.nom,"adresse":d.adresse,"responsable":d.responsable,"actif":d.actif} for d in db.query(Depot).all()]

@router.post("/depots")
def create_depot(body:DepotBody, db:Session=Depends(get_db), u:User=Depends(require_permission("inventaire"))):
    if not u.is_admin: raise HTTPException(403,"Admin requis")
    d=Depot(nom=body.nom,adresse=body.adresse,responsable=body.responsable,actif=True)
    db.add(d); db.commit(); db.refresh(d)
    return {"id":d.id,"nom":d.nom,"adresse":d.adresse,"responsable":d.responsable,"actif":d.actif}

@router.put("/depots/{did}")
def update_depot(did:int, body:DepotBody, db:Session=Depends(get_db), u:User=Depends(require_permission("inventaire"))):
    d=db.query(Depot).filter(Depot.id==did).first()
    if not d: raise HTTPException(404,"Introuvable")
    d.nom=body.nom; d.adresse=body.adresse; d.responsable=body.responsable
    db.commit(); db.refresh(d)
    return {"id":d.id,"nom":d.nom,"adresse":d.adresse,"responsable":d.responsable,"actif":d.actif}

@router.delete("/depots/{did}")
def delete_depot(did:int, db:Session=Depends(get_db), u:User=Depends(require_permission("inventaire"))):
    d=db.query(Depot).filter(Depot.id==did).first()
    if not d: raise HTTPException(404,"Introuvable")
    d.actif=False; db.commit(); return {"message":"OK"}

# ── Catégories ────────────────────────────────────────────────────────
@router.get("/categories")
def get_categories(db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    return [{"id":c.id,"nom":c.nom,"description":c.description} for c in db.query(Categorie).all()]

@router.post("/categories")
def create_categorie(body:CatBody, db:Session=Depends(get_db), u:User=Depends(require_permission("inventaire"))):
    if db.query(Categorie).filter(Categorie.nom==body.nom).first(): raise HTTPException(400,"Existe déjà")
    c=Categorie(nom=body.nom,description=body.description); db.add(c); db.commit(); db.refresh(c)
    return {"id":c.id,"nom":c.nom,"description":c.description}

@router.delete("/categories/{cid}")
def delete_categorie(cid:int, db:Session=Depends(get_db), u:User=Depends(require_permission("inventaire"))):
    c=db.query(Categorie).filter(Categorie.id==cid).first()
    if not c: raise HTTPException(404,"Introuvable")
    db.delete(c); db.commit(); return {"message":"OK"}

# ── Produits ─────────────────────────────────────────────────────────
@router.get("/produits")
def get_produits(page:int=Query(1,ge=1),page_size:int=Query(200,ge=1,le=500),
                 search:Optional[str]=Query(None),categorie_id:Optional[int]=Query(None),
                 db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    q=db.query(Produit)
    if search: q=q.filter(Produit.nom.ilike(f"%{search}%")|Produit.reference.ilike(f"%{search}%"))
    if categorie_id: q=q.filter(Produit.categorie_id==categorie_id)
    total=q.count()
    return {"total":total,"page":page,"page_size":page_size,
            "results":[_pout(p) for p in q.offset((page-1)*page_size).limit(page_size).all()]}

@router.get("/produits/{pid}")
def get_produit(pid:int, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    p=db.query(Produit).filter(Produit.id==pid).first()
    if not p: raise HTTPException(404,"Introuvable")
    return _pout(p)

@router.post("/produits")
def create_produit(body:ProduitBody, db:Session=Depends(get_db), u:User=Depends(require_permission("inventaire"))):
    data=body.model_dump()
    p=Produit(**data); db.add(p); db.commit(); db.refresh(p); return _pout(p)

@router.put("/produits/{pid}")
def update_produit(pid:int, body:ProduitBody, db:Session=Depends(get_db), u:User=Depends(require_permission("inventaire"))):
    p=db.query(Produit).filter(Produit.id==pid).first()
    if not p: raise HTTPException(404,"Introuvable")
    for k,v in body.model_dump(exclude_unset=True).items(): setattr(p,k,v)
    db.commit(); db.refresh(p); return _pout(p)

@router.delete("/produits/{pid}")
def delete_produit(pid:int, db:Session=Depends(get_db), u:User=Depends(require_permission("inventaire"))):
    p=db.query(Produit).filter(Produit.id==pid).first()
    if not p: raise HTTPException(404,"Introuvable")
    db.delete(p); db.commit(); return {"message":"OK"}

# ── Lots ──────────────────────────────────────────────────────────────
@router.get("/lots")
def get_lots(produit_id:Optional[int]=Query(None),depot_id:Optional[int]=Query(None),
             db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    q=db.query(Lot)
    if produit_id: q=q.filter(Lot.produit_id==produit_id)
    if depot_id:   q=q.filter(Lot.depot_id==depot_id)
    return [_lout(lot) for lot in q.all()]

@router.post("/lots")
def create_lot(body:LotBody, db:Session=Depends(get_db), u:User=Depends(require_permission("inventaire"))):
    p=db.query(Produit).filter(Produit.id==body.produit_id).first()
    if not p: raise HTTPException(404,"Produit introuvable")
    try: debut=int(body.kit_debut); fin=int(body.kit_fin)
    except: raise HTTPException(400,"kit_debut et kit_fin doivent être numériques")
    if fin<debut: raise HTTPException(400,"kit_fin >= kit_debut")
    quantite=fin-debut+1; pad=len(body.kit_fin)
    lot=Lot(produit_id=body.produit_id,depot_id=body.depot_id,
            kit_debut=body.kit_debut,kit_fin=body.kit_fin,
            quantite=quantite,date_lot=body.date_lot,notes=body.notes)
    db.add(lot); db.flush()
    db.bulk_save_objects([
        Serie(lot_id=lot.id,produit_id=body.produit_id,depot_id=body.depot_id,
              numero=str(i).zfill(pad),statut=SerieStatut.disponible)
        for i in range(debut,fin+1)
    ])
    db.commit(); db.refresh(lot)
    d={c.name:getattr(lot,c.name) for c in lot.__table__.columns}
    d.update({"total_disponible":quantite,"total_transfere":0,"total_injecte":0})
    return d

@router.post("/lots/sn")
def create_lot_sn(body:LotSNBody, db:Session=Depends(get_db), u:User=Depends(require_permission("inventaire"))):
    """Crée un lot à partir d'une liste de numéros de série / IMEI."""
    p=db.query(Produit).filter(Produit.id==body.produit_id).first()
    if not p: raise HTTPException(404,"Produit introuvable")
    if not body.numeros: raise HTTPException(400,"Liste de numéros vide")
    lot=Lot(produit_id=body.produit_id,depot_id=body.depot_id,
            kit_debut=body.numeros[0],kit_fin=body.numeros[-1],
            quantite=len(body.numeros),date_lot=body.date_lot,notes=body.notes)
    db.add(lot); db.flush()
    db.bulk_save_objects([
        Serie(lot_id=lot.id,produit_id=body.produit_id,depot_id=body.depot_id,
              numero=n.strip(),statut=SerieStatut.disponible)
        for n in body.numeros if n.strip()
    ])
    db.commit(); db.refresh(lot)
    d={c.name:getattr(lot,c.name) for c in lot.__table__.columns}
    d.update({"total_disponible":len(body.numeros),"total_transfere":0,"total_injecte":0})
    return d

@router.delete("/lots/{lid}")
def delete_lot(lid:int, db:Session=Depends(get_db), u:User=Depends(require_permission("inventaire"))):
    lot=db.query(Lot).filter(Lot.id==lid).first()
    if not lot: raise HTTPException(404,"Introuvable")
    db.delete(lot); db.commit(); return {"message":"OK"}

# ── Séries ────────────────────────────────────────────────────────────
@router.get("/series")
def get_series(page:int=Query(1,ge=1),page_size:int=Query(500,ge=1,le=2000),
               lot_id:Optional[int]=Query(None),statut:Optional[str]=Query(None),
               produit_id:Optional[int]=Query(None),commercial_id:Optional[int]=Query(None),
               depot_id:Optional[int]=Query(None),search:Optional[str]=Query(None),
               db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    q=db.query(Serie)
    if lot_id:        q=q.filter(Serie.lot_id==lot_id)
    if produit_id:    q=q.filter(Serie.produit_id==produit_id)
    if commercial_id: q=q.filter(Serie.commercial_id==commercial_id)
    if depot_id:      q=q.filter(Serie.depot_id==depot_id)
    if search:        q=q.filter(Serie.numero.ilike(f"%{search}%"))
    if statut:
        try: q=q.filter(Serie.statut==SerieStatut(statut))
        except: pass
    total=q.count()
    return {"total":total,"page":page,"page_size":page_size,
            "results":[_sout(s) for s in q.offset((page-1)*page_size).limit(page_size).all()]}

# ── Transferts ────────────────────────────────────────────────────────
def _can_trf(u): return u.is_admin or u.is_commercial or has_perm(u,"inventaire")

@router.post("/transferts")
def create_transfert(body:TransfertBody, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    if not _can_trf(u): raise HTTPException(403,"Permission transfert requise")
    direction=str(body.direction); is_comm="entrepot" in direction
    expected=SerieStatut.disponible if is_comm else SerieStatut.transfere
    series=db.query(Serie).filter(Serie.numero.in_(body.series_numeros)).all()
    found={s.numero for s in series}; missing=[n for n in body.series_numeros if n not in found]
    if missing: raise HTTPException(404,f"Séries introuvables: {missing[:5]}")
    bad=[s.numero for s in series if s.statut!=expected]
    if bad: raise HTTPException(400,f"Statut invalide: {bad[:5]}")
    for s in series:
        s.date_transfert=body.date_transfert
        if is_comm:
            s.statut=SerieStatut.transfere
            if body.to_user_id: s.commercial_id=body.to_user_id
        else:
            s.statut=SerieStatut.injecte; s.date_injection=body.date_transfert
            if body.to_client_id: s.pos_client_id=body.to_client_id
    sens_val=TransfertSens.entrepot_commercial if is_comm else TransfertSens.commercial_pos
    numero=_gen_trf_num(db)
    ids_csv=",".join(str(s.id) for s in series)
    nums_json=json.dumps([s.numero for s in series])
    trf=Transfert(numero=numero,sens=sens_val,direction=direction,statut="confirme",
                  produit_id=body.produit_id,lot_id=body.lot_id,depot_id=body.depot_id,
                  expediteur_id=u.id,from_user_id=u.id,to_user_id=body.to_user_id,
                  to_client_id=body.to_client_id,destinataire_commercial_id=body.to_user_id,
                  destinataire_client_id=body.to_client_id,
                  quantite=len(series),series_ids=ids_csv,series=nums_json,
                  date_transfert=body.date_transfert,notes=body.notes)
    db.add(trf); db.commit(); db.refresh(trf); return _tout(trf)

@router.get("/transferts")
def get_transferts(page:int=Query(1,ge=1),page_size:int=Query(20,ge=1,le=100),
                   direction:Optional[str]=Query(None),produit_id:Optional[int]=Query(None),
                   db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    q=db.query(Transfert)
    if direction:  q=q.filter(Transfert.direction==direction)
    if produit_id: q=q.filter(Transfert.produit_id==produit_id)
    if not u.is_admin: q=q.filter((Transfert.from_user_id==u.id)|(Transfert.to_user_id==u.id)|(Transfert.expediteur_id==u.id))
    total=q.count()
    return {"total":total,"page":page,"page_size":page_size,
            "results":[_tout(t) for t in q.order_by(Transfert.created_at.desc()).offset((page-1)*page_size).limit(page_size).all()]}

@router.get("/transferts/{tid}")
def get_transfert(tid:int, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    t=db.query(Transfert).filter(Transfert.id==tid).first()
    if not t: raise HTTPException(404,"Introuvable")
    return _tout(t)

@router.get("/transferts/{tid}/bl")
def get_bl(tid:int, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    from app.utils.pdf_bl import generate_bl_pdf
    try:
        pdf=generate_bl_pdf(tid,db)
        t=db.query(Transfert).filter(Transfert.id==tid).first()
        fname=f"BL_{t.numero if t else tid}.pdf"
        return StreamingResponse(io.BytesIO(pdf),media_type="application/pdf",
            headers={"Content-Disposition":f\'inline; filename="{fname}"\',
                     "Content-Length":str(len(pdf)),"Access-Control-Expose-Headers":"Content-Disposition"})
    except ValueError as e: raise HTTPException(404,str(e))
    except Exception as e:
        import traceback; traceback.print_exc(); raise HTTPException(500,f"Erreur PDF BL: {e}")

@router.get("/commerciaux")
def get_commerciaux(db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    from app.models.user import User as UserModel
    users=db.query(UserModel).filter(((UserModel.is_commercial==True)|(UserModel.is_admin==True))&(UserModel.is_active==True)).all()
    return [{"id":usr.id,"full_name":usr.full_name,"email":usr.email,"is_admin":bool(usr.is_admin),"is_commercial":bool(usr.is_commercial)} for usr in users]
'''

# ══════════════════════════════════════════════════════════════════════
# BACKEND: routes/finance.py  (complet avec filtres + widgets)
# ══════════════════════════════════════════════════════════════════════
files["backend/app/routes/finance.py"] = '''
from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, extract, or_
from pydantic import BaseModel

from app.database import get_db
from app.models.finance import FinanceOperation, FinanceType, FicheDepaieFile
from app.models.invoice import Invoice, Payment, InvoiceStatut
from app.models.client  import Client
from app.models.employee import Employee, EmployeeSalary
from app.models.user    import User
from app.utils.auth     import get_current_user, require_permission

router = APIRouter(prefix="/finance", tags=["Finance"])
_perm = require_permission("finance")

def _cnom(c):
    if not c: return "—"
    if c.nom_pos: return c.nom_pos
    return f"{c.prenom or ''} {c.nom or ''}".strip() or f"Client #{c.id}"

def _op_out(o):
    return {"id":o.id,
            "type":str(o.type.value if hasattr(o.type,"value") else o.type),
            "categorie":o.categorie,"montant":float(o.montant or 0),
            "description":o.description,"date_op":str(o.date_op),
            "reference":o.reference,"notes":o.notes,
            "source_type":o.source_type,"source_id":o.source_id,
            "invoice_id":o.invoice_id,"payment_id":o.payment_id,
            "salary_id":o.salary_id,"employee_id":o.employee_id,
            "client_id":o.client_id,
            "client_nom":o.client_nom or (_cnom(o.client) if o.client else "—"),
            "user_id":o.user_id,
            "user_nom":o.user.full_name if o.user else None,
            "created_at":str(o.created_at)}

def _inv_out(inv, db):
    cl = db.query(Client).filter(Client.id==inv.client_id).first() if inv.client_id else None
    pays = db.query(Payment).filter(Payment.invoice_id==inv.id).order_by(Payment.date_paiement.desc()).all()
    st = str(inv.statut.value if hasattr(inv.statut,"value") else inv.statut)
    return {"id":inv.id,"numero":inv.numero,
            "type":str(inv.type.value if hasattr(inv.type,"value") else inv.type),
            "statut":st,"client_id":inv.client_id,"client_nom":_cnom(cl),
            "date_emission":str(inv.date_emission),
            "date_echeance":str(inv.date_echeance) if inv.date_echeance else None,
            "total_ttc":float(inv.total_ttc or 0),"total_paye":float(inv.total_paye or 0),
            "solde_restant":float(inv.solde_restant or 0),"nb_paiements":len(pays),
            "paiements":[{"id":p.id,"numero":p.numero,"montant":float(p.montant),
                          "mode":str(p.mode.value if hasattr(p.mode,"value") else p.mode),
                          "date_paiement":str(p.date_paiement),"reference":p.reference} for p in pays]}

def _pay_out(pay, db):
    inv = db.query(Invoice).filter(Invoice.id==pay.invoice_id).first() if pay.invoice_id else None
    cl  = db.query(Client).filter(Client.id==pay.client_id).first()   if pay.client_id else None
    return {"id":pay.id,"numero":pay.numero,"invoice_id":pay.invoice_id,
            "invoice_numero":inv.numero if inv else None,
            "invoice_statut":str(inv.statut.value if hasattr(inv.statut,"value") else inv.statut) if inv else None,
            "client_id":pay.client_id,"client_nom":_cnom(cl),
            "montant":float(pay.montant or 0),
            "mode":str(pay.mode.value if hasattr(pay.mode,"value") else pay.mode),
            "date_paiement":str(pay.date_paiement),
            "reference":pay.reference,"notes":pay.notes,"created_at":str(pay.created_at)}

def _sal_out(sal, db):
    emp = db.query(Employee).filter(Employee.id==sal.employee_id).first()
    net = float(sal.montant_base or 0)+float(sal.bonus or 0)-float(sal.deductions or 0)
    fp  = db.query(FicheDepaieFile).filter(FicheDepaieFile.salary_id==sal.id).first()
    return {"id":sal.id,"employee_id":sal.employee_id,
            "employee_nom":f"{emp.prenom} {emp.nom}" if emp else "—",
            "employee_poste":emp.poste if emp else "—","employee_mat":emp.matricule if emp else "—",
            "montant_base":float(sal.montant_base or 0),"bonus":float(sal.bonus or 0),
            "deductions":float(sal.deductions or 0),"net":net,"mois":str(sal.mois),
            "has_pdf":fp is not None,"pdf_id":fp.id if fp else None,
            "genere_auto":bool(fp.genere_auto) if fp else False,
            "notes":sal.notes,"created_at":str(sal.created_at)}

class OpCreate(BaseModel):
    type:str; categorie:str; montant:float
    description:Optional[str]=None; date_op:date
    reference:Optional[str]=None; notes:Optional[str]=None

class OpUpdate(BaseModel):
    type:Optional[str]=None; categorie:Optional[str]=None; montant:Optional[float]=None
    description:Optional[str]=None; date_op:Optional[date]=None
    reference:Optional[str]=None; notes:Optional[str]=None

# ── Stats / widgets ────────────────────────────────────────────────────
@router.get("/stats")
def get_stats(annee:Optional[int]=Query(None), mois:Optional[int]=Query(None),
              db:Session=Depends(get_db), u:User=Depends(_perm)):
    q = db.query(FinanceOperation)
    if annee: q=q.filter(extract("year",  FinanceOperation.date_op)==annee)
    if mois:  q=q.filter(extract("month", FinanceOperation.date_op)==mois)
    all_ops=q.all()
    total_rec=sum(float(o.montant or 0) for o in all_ops if str(o.type.value if hasattr(o.type,"value") else o.type)=="recette")
    total_dep=sum(float(o.montant or 0) for o in all_ops if str(o.type.value if hasattr(o.type,"value") else o.type)=="depense")

    # Widgets factures détaillés
    inv_q=db.query(Invoice)
    nb_payees        = inv_q.filter(Invoice.statut=="payee").count()
    nb_impayees      = inv_q.filter(Invoice.statut.in_(["envoyee","partiellement_payee"])).count()
    nb_brouillons    = inv_q.filter(Invoice.statut=="brouillon").count()
    nb_annulees      = inv_q.filter(Invoice.statut=="annulee").count()
    total_ttc_payees    = float(db.query(func.sum(Invoice.total_ttc)).filter(Invoice.statut=="payee").scalar() or 0)
    total_ttc_impayees  = float(db.query(func.sum(Invoice.solde_restant)).filter(Invoice.statut.in_(["envoyee","partiellement_payee"])).scalar() or 0)
    total_paye_partiel  = float(db.query(func.sum(Invoice.total_paye)).filter(Invoice.statut=="partiellement_payee").scalar() or 0)
    total_all_ttc       = float(db.query(func.sum(Invoice.total_ttc)).scalar() or 0)
    total_all_paye      = float(db.query(func.sum(Invoice.total_paye)).scalar() or 0)

    # Paiements stats
    nb_paiements    = db.query(Payment).count()
    total_encaisse  = float(db.query(func.sum(Payment.montant)).scalar() or 0)

    # Salaires stats
    nb_salaires     = db.query(EmployeeSalary).count()
    total_masse     = float(db.query(func.sum(EmployeeSalary.montant_base)).scalar() or 0)

    # Catégories
    by_cat={}
    for o in all_ops:
        t=str(o.type.value if hasattr(o.type,"value") else o.type)
        key=f"{t}:{o.categorie}"; by_cat[key]=by_cat.get(key,0)+float(o.montant or 0)
    cats=[{"type":k.split(":")[0],"categorie":k.split(":")[1],"total":v} for k,v in by_cat.items()]
    cats.sort(key=lambda x:-x["total"])

    # Mensuel
    from sqlalchemy import text
    monthly=db.execute(text(
        "SELECT DATE_FORMAT(date_op,'%Y-%m') m, type, SUM(montant) t "
        "FROM finance_operations GROUP BY m,type ORDER BY m DESC LIMIT 24"
    )).fetchall()
    monthly_data=[{"mois":r[0],"type":r[1],"total":float(r[2] or 0)} for r in monthly]

    return {
        "total_recettes":total_rec,"total_depenses":total_dep,"solde":total_rec-total_dep,
        "factures":{
            "nb_payees":nb_payees,"nb_impayees":nb_impayees,
            "nb_brouillons":nb_brouillons,"nb_annulees":nb_annulees,
            "total_ttc_payees":total_ttc_payees,"total_ttc_impayees":total_ttc_impayees,
            "total_paye_partiel":total_paye_partiel,
            "total_all_ttc":total_all_ttc,"total_all_paye":total_all_paye,
            "solde_restant":total_all_ttc-total_all_paye,
        },
        "paiements":{"nb":nb_paiements,"total_encaisse":total_encaisse},
        "salaires":{"nb":nb_salaires,"masse_salariale":total_masse},
        "by_categorie":cats,"monthly":monthly_data,
    }

# ── Factures (vue finance) avec filtres ────────────────────────────────
@router.get("/factures")
def get_factures_finance(
    page:int=Query(1,ge=1),page_size:int=Query(20,ge=1,le=100),
    statut:Optional[str]=Query(None),search:Optional[str]=Query(None),
    db:Session=Depends(get_db),u:User=Depends(_perm)
):
    q=db.query(Invoice)
    if statut: q=q.filter(Invoice.statut==statut)
    if search: q=q.filter(Invoice.numero.ilike(f"%{search}%"))
    total=q.count()
    return {"total":total,"page":page,"page_size":page_size,
            "results":[_inv_out(i,db) for i in q.order_by(Invoice.date_emission.desc()).offset((page-1)*page_size).limit(page_size).all()]}

# ── Paiements (vue finance) ────────────────────────────────────────────
@router.get("/paiements")
def get_paiements_finance(
    page:int=Query(1,ge=1),page_size:int=Query(20,ge=1,le=100),
    search:Optional[str]=Query(None),
    db:Session=Depends(get_db),u:User=Depends(_perm)
):
    q=db.query(Payment)
    if search: q=q.filter(Payment.numero.ilike(f"%{search}%"))
    total=q.count()
    return {"total":total,"page":page,"page_size":page_size,
            "results":[_pay_out(p,db) for p in q.order_by(Payment.date_paiement.desc()).offset((page-1)*page_size).limit(page_size).all()]}

# ── Salaires (vue finance) ─────────────────────────────────────────────
@router.get("/salaires")
def get_salaires_finance(
    page:int=Query(1,ge=1),page_size:int=Query(20,ge=1,le=100),
    search:Optional[str]=Query(None),mois:Optional[str]=Query(None),
    db:Session=Depends(get_db),u:User=Depends(_perm)
):
    q=db.query(EmployeeSalary)
    if mois:
        try:
            from datetime import datetime
            m=datetime.strptime(mois+"-01","%Y-%m-%d").date()
            q=q.filter(EmployeeSalary.mois==m)
        except: pass
    if search:
        emp_ids=[e.id for e in db.query(Employee).filter(Employee.nom.ilike(f"%{search}%")|Employee.prenom.ilike(f"%{search}%")).all()]
        q=q.filter(EmployeeSalary.employee_id.in_(emp_ids))
    total=q.count()
    return {"total":total,"page":page,"page_size":page_size,
            "results":[_sal_out(s,db) for s in q.order_by(EmployeeSalary.mois.desc()).offset((page-1)*page_size).limit(page_size).all()]}

# ── Opérations manuelles ───────────────────────────────────────────────
@router.get("/")
def list_ops(
    page:int=Query(1,ge=1),page_size:int=Query(20,ge=1,le=100),
    type:Optional[str]=Query(None),search:Optional[str]=Query(None),
    source_type:Optional[str]=Query(None),
    date_debut:Optional[date]=Query(None),date_fin:Optional[date]=Query(None),
    db:Session=Depends(get_db),u:User=Depends(_perm)
):
    q=db.query(FinanceOperation)
    if type:        q=q.filter(FinanceOperation.type==type)
    if source_type: q=q.filter(FinanceOperation.source_type==source_type)
    if date_debut:  q=q.filter(FinanceOperation.date_op>=date_debut)
    if date_fin:    q=q.filter(FinanceOperation.date_op<=date_fin)
    if search:
        q=q.filter(or_(FinanceOperation.description.ilike(f"%{search}%"),
                       FinanceOperation.reference.ilike(f"%{search}%"),
                       FinanceOperation.categorie.ilike(f"%{search}%"),
                       FinanceOperation.client_nom.ilike(f"%{search}%")))
    total=q.count()
    rows=q.order_by(FinanceOperation.date_op.desc(),FinanceOperation.id.desc()).offset((page-1)*page_size).limit(page_size).all()
    return {"total":total,"page":page,"page_size":page_size,"results":[_op_out(o) for o in rows]}

@router.post("/")
def create_op(body:OpCreate,db:Session=Depends(get_db),u:User=Depends(_perm)):
    o=FinanceOperation(type=body.type,categorie=body.categorie,montant=body.montant,
                       description=body.description,date_op=body.date_op,
                       reference=body.reference,notes=body.notes,
                       source_type="manual",user_id=u.id)
    db.add(o); db.commit(); db.refresh(o); return _op_out(o)

@router.put("/{oid}")
def update_op(oid:int,body:OpUpdate,db:Session=Depends(get_db),u:User=Depends(_perm)):
    o=db.query(FinanceOperation).filter(FinanceOperation.id==oid).first()
    if not o: raise HTTPException(404,"Introuvable")
    if o.source_type and o.source_type!="manual": raise HTTPException(400,"Opération automatique non modifiable")
    for k,v in body.model_dump(exclude_unset=True).items():
        if hasattr(o,k): setattr(o,k,v)
    db.commit(); db.refresh(o); return _op_out(o)

@router.delete("/{oid}")
def delete_op(oid:int,db:Session=Depends(get_db),u:User=Depends(_perm)):
    o=db.query(FinanceOperation).filter(FinanceOperation.id==oid).first()
    if not o: raise HTTPException(404,"Introuvable")
    if o.source_type and o.source_type!="manual": raise HTTPException(400,"Opération automatique non supprimable")
    db.delete(o); db.commit(); return {"message":"OK"}

@router.post("/sync")
def force_sync(db:Session=Depends(get_db),u:User=Depends(get_current_user)):
    if not u.is_admin: raise HTTPException(403,"Admin requis")
    from app.utils.finance_sync import sync_all_payments, sync_all_salaries
    sync_all_payments(db); sync_all_salaries(db)
    return {"message":"Sync terminé"}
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

Base.metadata.create_all(bind=engine)

@asynccontextmanager
async def lifespan(app: FastAPI):
    db = SessionLocal()
    try:
        from app.utils.finance_sync import sync_all_payments, sync_all_salaries
        sync_all_payments(db); sync_all_salaries(db)
    except Exception as e:
        print(f"[Startup] {e}")
    finally:
        db.close()
    try:
        from apscheduler.schedulers.asyncio import AsyncIOScheduler
        from apscheduler.triggers.cron import CronTrigger
        scheduler = AsyncIOScheduler()
        def _monthly():
            db2=SessionLocal()
            try:
                from app.utils.finance_sync import generate_monthly_fiches
                generate_monthly_fiches(db2)
            except Exception as ex: print(f"[Scheduler] {ex}")
            finally: db2.close()
        scheduler.add_job(_monthly, CronTrigger(day=1,hour=6,minute=0))
        scheduler.start(); app.state.scheduler=scheduler
        print("[Scheduler] OK — fiches de paie auto le 1er/mois à 6h")
    except ImportError: print("[Scheduler] pip install apscheduler")
    except Exception as e: print(f"[Scheduler] {e}")
    yield
    if hasattr(app.state,"scheduler"): app.state.scheduler.shutdown()

app = FastAPI(title="STCRM API", version="7.4.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

for d in [settings.UPLOAD_DIR, os.path.join("uploads","employes"), os.path.join("uploads","logo")]:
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

@app.get("/")
def root(): return {"message":"STCRM API v7.4"}
'''

# ══════════════════════════════════════════════════════════════════════
# FRONTEND: store/authStore.js  — expose permissions
# ══════════════════════════════════════════════════════════════════════
files["frontend/src/store/authStore.js"] = r"""
import { create } from "zustand"
import { persist } from "zustand/middleware"

const ALL_MODULES = ["clients","inventaire","factures","paiements","tickets",
                     "documents","transactions","finance","employes","ressources"]

const useAuthStore = create(
  persist(
    (set, get) => ({
      token: null,
      user:  null,
      setAuth: (token, user) => set({ token, user }),
      logout: () => { set({ token: null, user: null }) },
      // Vérifie si l'utilisateur a accès à un module
      hasPerm: (module) => {
        const { user } = get()
        if (!user) return false
        if (user.is_admin) return true
        return Boolean(user.permissions?.[module])
      },
      // Retourne la liste des modules accessibles
      accessibleModules: () => {
        const { user } = get()
        if (!user) return []
        if (user.is_admin) return ALL_MODULES
        return ALL_MODULES.filter(m => Boolean(user.permissions?.[m]))
      },
    }),
    { name: "stcrm-auth", partialize: (s) => ({ token: s.token, user: s.user }) }
  )
)

export default useAuthStore
export { ALL_MODULES }
"""

# ══════════════════════════════════════════════════════════════════════
# FRONTEND: components/ui/PermGuard.jsx
# ══════════════════════════════════════════════════════════════════════
files["frontend/src/components/ui/PermGuard.jsx"] = r"""
import useAuthStore from "../../store/authStore"

/**
 * Affiche les enfants uniquement si l'utilisateur a la permission.
 * <PermGuard module="finance">...</PermGuard>
 */
export default function PermGuard({ module, children, fallback = null }) {
  const hasPerm = useAuthStore(s => s.hasPerm)
  return hasPerm(module) ? children : fallback
}
"""

# ══════════════════════════════════════════════════════════════════════
# FRONTEND: components/layout/Sidebar.jsx  — scrollable, perms, all items
# ══════════════════════════════════════════════════════════════════════
files["frontend/src/components/layout/Sidebar.jsx"] = r"""
import { useEffect } from "react"
import { NavLink, useNavigate, useLocation } from "react-router-dom"
import useAuthStore from "../../store/authStore"

const _ev = {}
export const sidebarEvents = {
  on:   (e,cb) => { if(!_ev[e])_ev[e]=[]; _ev[e].push(cb) },
  off:  (e,cb) => { if(_ev[e])_ev[e]=_ev[e].filter(f=>f!==cb) },
  emit: (e)    => { if(_ev[e])_ev[e].forEach(cb=>cb()) },
}

// All nav items with required permission (null = always show)
const SECTIONS = [
  { label: null, items: [
    { to:"/", exact:true, icon:"📊", label:"Dashboard", perm:null },
  ]},
  { label:"Clients", perm:"clients", items: [
    { to:"/clients",  icon:"👥", label:"Clients" },
    { action:"new-client", path:"/clients", icon:"➕", label:"Nouveau client", sub:true },
  ]},
  { label:"Inventaire", perm:"inventaire", items: [
    { to:"/inventaire", icon:"📦", label:"Stock & Séries" },
    { action:"new-produit", path:"/inventaire", icon:"➕", label:"Nouveau produit", sub:true },
    { action:"new-lot",     path:"/inventaire", icon:"📋", label:"Nouveau lot",     sub:true },
    { action:"new-lot-sn",  path:"/inventaire", icon:"🔢", label:"Lot S/N (IMEI)", sub:true },
  ]},
  { label:"Commercial", perm:"factures", items: [
    { to:"/factures", icon:"🧾", label:"Factures & Devis" },
    { action:"new-facture", path:"/factures", icon:"➕", label:"Nouvelle facture", sub:true },
    { action:"new-devis",   path:"/factures", icon:"📄", label:"Nouveau devis",    sub:true },
  ]},
  { label:"Finance", perm:"finance", items: [
    { to:"/finance", icon:"💳", label:"Finance" },
    { action:"new-op", path:"/finance", icon:"➕", label:"Nouvelle opération", sub:true },
  ]},
  { label:"Support", perm:"tickets", items: [
    { to:"/tickets", icon:"🎫", label:"Tickets" },
    { action:"new-ticket", path:"/tickets", icon:"➕", label:"Nouveau ticket", sub:true },
  ]},
  { label:"Documents", perm:"documents", items: [
    { to:"/documents", icon:"📁", label:"Documents" },
  ]},
  { label:"Transactions", perm:"transactions", items: [
    { to:"/transactions", icon:"📋", label:"Transactions" },
  ]},
  { label:"RH", perm:"employes", items: [
    { to:"/employes",   icon:"👔", label:"Employés" },
    { action:"new-employe", path:"/employes", icon:"➕", label:"Nouvel employé", sub:true },
  ]},
  { label:"Ressources", perm:"ressources", items: [
    { to:"/ressources", icon:"🚗", label:"Ressources" },
    { action:"new-ressource", path:"/ressources", icon:"➕", label:"Nouvelle ressource", sub:true },
  ]},
]

const ADMIN_ITEMS = [
  { to:"/settings", icon:"⚙️",  label:"Paramètres" },
  { to:"/admin",    icon:"🛡️", label:"Administration" },
]

export default function Sidebar({ collapsed, onToggle, onClose }) {
  const { user, logout, hasPerm } = useAuthStore()
  const navigate  = useNavigate()
  const location  = useLocation()

  useEffect(()=>{
    localStorage.setItem("sidebar_collapsed", collapsed?"1":"0")
  },[collapsed])

  const go = (action, path) => {
    onClose?.(); navigate(path)
    setTimeout(()=>sidebarEvents.emit(action), 220)
  }

  const ic = (active, sub=false) => {
    const base = "flex items-center rounded-lg font-medium transition-colors duration-150 select-none cursor-pointer"
    const size = collapsed ? "justify-center p-2" : sub ? "gap-2 px-2.5 py-1.5 ml-4" : "gap-2.5 px-2.5 py-2"
    const text = "text-xs"
    const color = active
      ? "bg-blue-50 dark:bg-blue-900/20 text-blue-700 dark:text-blue-400 font-semibold"
      : sub
        ? "text-gray-400 hover:text-gray-600 dark:hover:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-800"
        : "text-gray-600 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-800"
    return `${base} ${size} ${text} ${color}`
  }

  const bc = (sub=false) => {
    const base = "w-full flex items-center rounded-lg text-xs font-medium transition-colors duration-150 cursor-pointer text-gray-400 hover:text-gray-600 dark:hover:text-gray-200 hover:bg-gray-100 dark:hover:bg-gray-800"
    return `${base} ${collapsed?"justify-center p-2":sub?"gap-2 px-2.5 py-1.5 ml-4":"gap-2.5 px-2.5 py-2"}`
  }

  // Filtre les sections selon les permissions
  const visibleSections = SECTIONS.filter(sec => {
    if (!sec.perm) return true
    return hasPerm(sec.perm)
  })

  return (
    <div className={[
      "flex flex-col h-full bg-white dark:bg-gray-900",
      "border-r border-gray-200 dark:border-gray-800",
      "transition-all duration-250",
      collapsed ? "w-[52px]" : "w-[220px]",
    ].join(" ")}>

      {/* Logo */}
      <div className="flex-shrink-0 flex items-center justify-between h-12 px-2 border-b border-gray-200 dark:border-gray-800">
        {!collapsed && (
          <div className="flex items-center gap-2 min-w-0">
            <div className="w-7 h-7 flex-shrink-0 bg-gradient-to-br from-blue-600 to-blue-800 rounded-lg flex items-center justify-center text-white font-bold text-[10px] shadow">ST</div>
            <div className="min-w-0">
              <p className="font-bold text-gray-900 dark:text-white text-xs leading-tight truncate">STCRM</p>
              <p className="text-[9px] text-gray-400">v7.4 Pro</p>
            </div>
          </div>
        )}
        {collapsed && (
          <div className="w-7 h-7 mx-auto bg-gradient-to-br from-blue-600 to-blue-800 rounded-lg flex items-center justify-center text-white font-bold text-[10px] shadow">ST</div>
        )}
        <button onClick={onToggle}
          className="flex-shrink-0 ml-auto flex items-center justify-center w-6 h-6 rounded-md text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors"
          title={collapsed?"Agrandir":"Réduire"}>
          <svg className={`w-3.5 h-3.5 transition-transform duration-250 ${collapsed?"rotate-180":""}`} fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M11 19l-7-7 7-7m8 14l-7-7 7-7"/>
          </svg>
        </button>
      </div>

      {/* Nav — scrollable */}
      <nav className="flex-1 overflow-y-auto overflow-x-hidden py-1.5 px-1.5 space-y-px scrollbar-thin scrollbar-thumb-gray-200 dark:scrollbar-thumb-gray-700 scrollbar-track-transparent">
        {visibleSections.map((sec, si)=>(
          <div key={si} className="mb-0.5">
            {sec.label && !collapsed && (
              <p className="px-2 pt-2.5 pb-0.5 text-[9px] font-bold text-gray-400 uppercase tracking-widest select-none">{sec.label}</p>
            )}
            {sec.label && collapsed && si>0 && (
              <div className="border-t border-gray-100 dark:border-gray-800 mx-1 my-1"/>
            )}
            <div className="space-y-px">
              {sec.items.map((item, ii)=>{
                if(item.to){
                  const active = item.exact ? location.pathname===item.to : location.pathname.startsWith(item.to)
                  return (
                    <NavLink key={ii} to={item.to} end={item.exact} onClick={onClose}
                      className={ic(active, item.sub)} title={item.label}>
                      <span className="text-sm flex-shrink-0 leading-none">{item.icon}</span>
                      {!collapsed&&<span className="truncate">{item.label}</span>}
                    </NavLink>
                  )
                }
                if(item.sub && collapsed) return null
                return (
                  <button key={ii} className={bc(item.sub)}
                    onClick={()=>go(item.action,item.path)} title={item.label}>
                    <span className="text-sm flex-shrink-0 leading-none">{item.icon}</span>
                    {!collapsed&&<span className="truncate">{item.label}</span>}
                  </button>
                )
              })}
            </div>
          </div>
        ))}

        {/* Admin */}
        {user?.is_admin && (
          <div className="mb-0.5">
            <div className="border-t border-gray-200 dark:border-gray-700 mx-0 my-1.5"/>
            {!collapsed && <p className="px-2 pb-0.5 text-[9px] font-bold text-gray-400 uppercase tracking-widest">Admin</p>}
            <div className="space-y-px">
              {ADMIN_ITEMS.map((item,i)=>{
                const active=location.pathname.startsWith(item.to)
                return (
                  <NavLink key={i} to={item.to} onClick={onClose}
                    title={item.label} className={ic(active)}>
                    <span className="text-sm flex-shrink-0 leading-none">{item.icon}</span>
                    {!collapsed&&<span className="truncate">{item.label}</span>}
                  </NavLink>
                )
              })}
            </div>
          </div>
        )}
      </nav>

      {/* User footer */}
      <div className="flex-shrink-0 border-t border-gray-200 dark:border-gray-800 px-1.5 py-2">
        {collapsed ? (
          <div className="flex flex-col items-center gap-1.5">
            <div className={`w-7 h-7 rounded-lg flex items-center justify-center text-white text-[10px] font-bold ${user?.is_admin?"bg-purple-600":user?.is_commercial?"bg-blue-600":"bg-gray-500"}`}>
              {user?.full_name?.charAt(0)?.toUpperCase()||"U"}
            </div>
            <button onClick={()=>{logout();onClose?.()}} title="Déconnexion"
              className="p-1 text-gray-400 hover:text-red-500 hover:bg-red-50 dark:hover:bg-red-900/20 rounded-lg transition-colors">
              <svg className="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1"/></svg>
            </button>
          </div>
        ) : (
          <div className="flex items-center gap-2">
            <div className={`w-7 h-7 flex-shrink-0 rounded-lg flex items-center justify-center text-white text-[10px] font-bold ${user?.is_admin?"bg-purple-600":user?.is_commercial?"bg-blue-600":"bg-gray-500"}`}>
              {user?.full_name?.charAt(0)?.toUpperCase()||"U"}
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-[11px] font-semibold text-gray-900 dark:text-white truncate">{user?.full_name}</p>
              <p className="text-[9px] text-gray-400">{user?.is_admin?"Admin":user?.is_commercial?"Commercial":"Utilisateur"}</p>
            </div>
            <button onClick={()=>{logout();onClose?.()}} title="Déconnexion"
              className="flex-shrink-0 p-1 text-gray-400 hover:text-red-500 hover:bg-red-50 dark:hover:bg-red-900/20 rounded-lg transition-colors">
              <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1"/></svg>
            </button>
          </div>
        )}
      </div>
    </div>
  )
}
"""

# ══════════════════════════════════════════════════════════════════════
# FRONTEND: App.jsx  — PermRoute fonctionnel
# ══════════════════════════════════════════════════════════════════════
files["frontend/src/App.jsx"] = r"""
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom"
import useAuthStore from "./store/authStore"
import Layout from "./components/layout/Layout"
import Login from "./pages/Login"
import Dashboard from "./pages/Dashboard"
import ClientsList   from "./pages/clients/ClientsList"
import ClientDetail  from "./pages/clients/ClientDetail"
import InventoryList from "./pages/inventory/InventoryList"
import InvoicesList  from "./pages/invoices/InvoicesList"
import InvoiceDetail from "./pages/invoices/InvoiceDetail"
import TicketsList   from "./pages/tickets/TicketsList"
import TicketDetail  from "./pages/tickets/TicketDetail"
import DocumentsList from "./pages/documents/DocumentsList"
import TransactionsList from "./pages/transactions/TransactionsList"
import AdminUsers    from "./pages/admin/AdminUsers"
import Settings      from "./pages/admin/Settings"
import EmployeesList  from "./pages/employees/EmployeesList"
import EmployeeDetail from "./pages/employees/EmployeeDetail"
import ResourcesList  from "./pages/resources/ResourcesList"
import FinanceList    from "./pages/finance/FinanceList"

function PrivateRoute({ children }) {
  const { token } = useAuthStore()
  return token ? children : <Navigate to="/login" replace />
}

function AdminRoute({ children }) {
  const { user } = useAuthStore()
  return user?.is_admin ? children : <Navigate to="/" replace />
}

// Vérifie la permission CÔTÉ FRONTEND — le backend enforce aussi côté API
function PermRoute({ module, children }) {
  const hasPerm = useAuthStore(s => s.hasPerm)
  if (!hasPerm(module)) {
    return (
      <div className="flex flex-col items-center justify-center h-64 gap-4">
        <span className="text-5xl">🔒</span>
        <p className="text-gray-500 font-medium">Accès non autorisé au module <strong>{module}</strong></p>
        <p className="text-gray-400 text-sm">Contactez votre administrateur pour obtenir l'accès.</p>
      </div>
    )
  }
  return children
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<Login/>}/>
        <Route path="/" element={<PrivateRoute><Layout/></PrivateRoute>}>
          <Route index element={<Dashboard/>}/>

          <Route path="clients"     element={<PermRoute module="clients"><ClientsList/></PermRoute>}/>
          <Route path="clients/:id" element={<PermRoute module="clients"><ClientDetail/></PermRoute>}/>

          <Route path="inventaire"  element={<PermRoute module="inventaire"><InventoryList/></PermRoute>}/>

          <Route path="factures"    element={<PermRoute module="factures"><InvoicesList/></PermRoute>}/>
          <Route path="factures/:id" element={<PermRoute module="factures"><InvoiceDetail/></PermRoute>}/>

          <Route path="tickets"     element={<PermRoute module="tickets"><TicketsList/></PermRoute>}/>
          <Route path="tickets/:id" element={<PermRoute module="tickets"><TicketDetail/></PermRoute>}/>

          <Route path="documents"   element={<PermRoute module="documents"><DocumentsList/></PermRoute>}/>
          <Route path="transactions" element={<PermRoute module="transactions"><TransactionsList/></PermRoute>}/>

          <Route path="finance"     element={<PermRoute module="finance"><FinanceList/></PermRoute>}/>

          <Route path="employes"    element={<PermRoute module="employes"><EmployeesList/></PermRoute>}/>
          <Route path="employes/:id" element={<PermRoute module="employes"><EmployeeDetail/></PermRoute>}/>

          <Route path="ressources"  element={<PermRoute module="ressources"><ResourcesList/></PermRoute>}/>

          <Route path="settings"    element={<AdminRoute><Settings/></AdminRoute>}/>
          <Route path="admin"       element={<AdminRoute><AdminUsers/></AdminRoute>}/>
        </Route>
        <Route path="*" element={<Navigate to="/" replace/>}/>
      </Routes>
    </BrowserRouter>
  )
}
"""

# ══════════════════════════════════════════════════════════════════════
# FRONTEND: pages/admin/AdminUsers.jsx  — permissions complètes
# ══════════════════════════════════════════════════════════════════════
files["frontend/src/pages/admin/AdminUsers.jsx"] = r"""
import { useEffect, useState } from "react"
import API from "../../api"
import Modal from "../../components/ui/Modal"

const ALL_PERMS = [
  {key:"clients",      label:"Clients",      icon:"👥"},
  {key:"inventaire",   label:"Inventaire",   icon:"📦"},
  {key:"factures",     label:"Factures",     icon:"🧾"},
  {key:"paiements",    label:"Paiements",    icon:"💰"},
  {key:"tickets",      label:"Tickets",      icon:"🎫"},
  {key:"documents",    label:"Documents",    icon:"📁"},
  {key:"transactions", label:"Transactions", icon:"📋"},
  {key:"finance",      label:"Finance",      icon:"💳"},
  {key:"employes",     label:"Employés",     icon:"👔"},
  {key:"ressources",   label:"Ressources",   icon:"🚗"},
]

const EMPTY_FORM = {
  full_name:"", email:"", password:"", is_admin:false, is_commercial:false,
  permissions: Object.fromEntries(ALL_PERMS.map(p=>[p.key,false]))
}

export default function AdminUsers() {
  const [users,setUsers] = useState([])
  const [open,setOpen]   = useState(false)
  const [editUser,setEditUser] = useState(null)
  const [form,setForm]   = useState(EMPTY_FORM)
  const [saving,setSaving] = useState(false)

  const load = async()=>{
    try { const {data}=await API.get("/admin/users"); setUsers(data||[]) }
    catch {}
  }
  useEffect(()=>{ load() },[])

  const openCreate = ()=>{
    setForm(EMPTY_FORM); setEditUser(null); setOpen(true)
  }
  const openEdit = (u)=>{
    const perms = Object.fromEntries(ALL_PERMS.map(p=>[p.key,Boolean(u.permissions?.[p.key])]))
    setForm({full_name:u.full_name,email:u.email,password:"",
             is_admin:u.is_admin,is_commercial:Boolean(u.is_commercial),permissions:perms})
    setEditUser(u); setOpen(true)
  }

  const togglePerm = (key) => {
    if(form.is_admin) return // admin a tout
    setForm(f=>({...f,permissions:{...f.permissions,[key]:!f.permissions[key]}}))
  }

  const setAllPerms = (val) => {
    if(form.is_admin) return
    setForm(f=>({...f,permissions:Object.fromEntries(ALL_PERMS.map(p=>[p.key,val]))}))
  }

  const save = async()=>{
    if(!form.full_name||!form.email){alert("Nom et email requis");return}
    if(!editUser&&!form.password){alert("Mot de passe requis");return}
    setSaving(true)
    try {
      const body={
        full_name:form.full_name, email:form.email,
        is_admin:form.is_admin, is_commercial:form.is_commercial,
        permissions: form.is_admin
          ? Object.fromEntries(ALL_PERMS.map(p=>[p.key,true]))
          : form.permissions
      }
      if(form.password) body.password=form.password
      if(!editUser) body.password=form.password
      if(editUser) await API.put(`/admin/users/${editUser.id}`,body)
      else         await API.post("/admin/users",body)
      setOpen(false); load()
    } catch(e){ alert(e.response?.data?.detail||"Erreur") }
    finally{ setSaving(false) }
  }

  const del = async(id)=>{
    if(!confirm("Supprimer cet utilisateur ?")) return
    await API.delete(`/admin/users/${id}`); load()
  }

  const toggle = async(id)=>{
    await API.patch(`/admin/users/${id}/toggle`); load()
  }

  const permsGranted = (u) => {
    if(u.is_admin) return ALL_PERMS.length
    return ALL_PERMS.filter(p=>Boolean(u.permissions?.[p.key])).length
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Utilisateurs</h1>
          <p className="text-gray-500 text-sm">{users.length} utilisateur(s)</p>
        </div>
        <button onClick={openCreate} className="btn-primary">+ Nouvel utilisateur</button>
      </div>

      <div className="card p-0 overflow-hidden">
        <table className="table">
          <thead>
            <tr><th>Utilisateur</th><th>Email</th><th>Rôle</th><th>Permissions</th><th>Statut</th><th></th></tr>
          </thead>
          <tbody>
            {users.map(u=>(
              <tr key={u.id}>
                <td>
                  <div className="flex items-center gap-2.5">
                    <div className={`w-8 h-8 rounded-lg flex items-center justify-center text-white text-xs font-bold ${u.is_admin?"bg-purple-600":u.is_commercial?"bg-blue-600":"bg-gray-500"}`}>
                      {u.full_name?.charAt(0)?.toUpperCase()||"U"}
                    </div>
                    <span className="font-medium text-gray-900 dark:text-white">{u.full_name}</span>
                  </div>
                </td>
                <td className="text-gray-500 text-sm">{u.email}</td>
                <td>
                  <div className="flex gap-1 flex-wrap">
                    {u.is_admin && <span className="text-xs bg-purple-100 text-purple-700 px-2 py-0.5 rounded-lg font-medium">Admin</span>}
                    {u.is_commercial && !u.is_admin && <span className="text-xs bg-blue-100 text-blue-700 px-2 py-0.5 rounded-lg font-medium">Commercial</span>}
                    {!u.is_admin && !u.is_commercial && <span className="text-xs bg-gray-100 text-gray-600 px-2 py-0.5 rounded-lg">Utilisateur</span>}
                  </div>
                </td>
                <td>
                  {u.is_admin ? (
                    <span className="text-xs text-green-600 font-medium">✓ Accès total</span>
                  ) : (
                    <div className="flex flex-wrap gap-1 max-w-[260px]">
                      {ALL_PERMS.map(p=>(
                        <span key={p.key} title={p.label}
                          className={`text-xs px-1.5 py-0.5 rounded font-medium transition-colors ${u.permissions?.[p.key]?"bg-green-100 text-green-700":"bg-gray-100 text-gray-400 line-through"}`}>
                          {p.icon}
                        </span>
                      ))}
                    </div>
                  )}
                </td>
                <td>
                  <button onClick={()=>toggle(u.id)}
                    className={`text-xs px-2.5 py-1 rounded-lg font-medium ${u.is_active?"bg-green-100 text-green-700 hover:bg-green-200":"bg-red-100 text-red-600 hover:bg-red-200"}`}>
                    {u.is_active?"Actif":"Inactif"}
                  </button>
                </td>
                <td>
                  <div className="flex gap-1">
                    <button onClick={()=>openEdit(u)} className="btn-secondary px-2.5 py-1.5 text-xs">✏️</button>
                    <button onClick={()=>del(u.id)} className="text-red-400 hover:text-red-600 p-1.5 rounded-lg hover:bg-red-50 transition-colors">🗑</button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Modal */}
      <Modal isOpen={open} onClose={()=>setOpen(false)}
        title={editUser?"Modifier l'utilisateur":"Nouvel utilisateur"} size="lg">
        <div className="space-y-5">
          {/* Infos de base */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div><label className="label">Nom complet *</label>
              <input className="input" value={form.full_name} onChange={e=>setForm({...form,full_name:e.target.value})}/></div>
            <div><label className="label">Email *</label>
              <input className="input" type="email" value={form.email} onChange={e=>setForm({...form,email:e.target.value})}/></div>
            <div><label className="label">{editUser?"Nouveau mot de passe (laisser vide = inchangé)":"Mot de passe *"}</label>
              <input className="input" type="password" value={form.password} onChange={e=>setForm({...form,password:e.target.value})}/></div>
            <div className="flex gap-4 items-center pt-5">
              <label className="flex items-center gap-2 cursor-pointer">
                <input type="checkbox" className="w-4 h-4 rounded accent-purple-600"
                  checked={form.is_admin} onChange={e=>{
                    const v=e.target.checked
                    setForm(f=>({...f,is_admin:v,permissions:Object.fromEntries(ALL_PERMS.map(p=>[p.key,v]))}))
                  }}/>
                <span className="text-sm font-medium text-purple-700">Admin</span>
              </label>
              <label className="flex items-center gap-2 cursor-pointer">
                <input type="checkbox" className="w-4 h-4 rounded accent-blue-600"
                  checked={form.is_commercial} onChange={e=>setForm({...form,is_commercial:e.target.checked})}/>
                <span className="text-sm font-medium text-blue-700">Commercial</span>
              </label>
            </div>
          </div>

          {/* Permissions */}
          <div>
            <div className="flex items-center justify-between mb-3">
              <label className="label mb-0 font-semibold">
                Permissions modules {form.is_admin&&<span className="text-green-600 text-xs ml-1">(Admin = accès total)</span>}
              </label>
              {!form.is_admin && (
                <div className="flex gap-2">
                  <button onClick={()=>setAllPerms(true)}  className="text-xs text-green-600 hover:underline">Tout activer</button>
                  <span className="text-gray-300">|</span>
                  <button onClick={()=>setAllPerms(false)} className="text-xs text-red-500 hover:underline">Tout désactiver</button>
                </div>
              )}
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
              {ALL_PERMS.map(p=>{
                const active = form.is_admin || form.permissions[p.key]
                return (
                  <button key={p.key} type="button" onClick={()=>togglePerm(p.key)}
                    className={["flex items-center gap-2 p-2.5 rounded-xl border-2 text-left transition-all text-sm",
                      active
                        ? "border-blue-400 bg-blue-50 dark:bg-blue-900/20 text-blue-700 dark:text-blue-300"
                        : "border-gray-200 dark:border-gray-700 text-gray-400 hover:border-gray-300",
                      form.is_admin ? "opacity-60 cursor-not-allowed" : "cursor-pointer"
                    ].join(" ")}>
                    <span className="text-base">{p.icon}</span>
                    <div>
                      <p className="font-medium text-xs">{p.label}</p>
                      <p className="text-[9px] text-gray-400">{active?"Autorisé":"Refusé"}</p>
                    </div>
                    <span className={`ml-auto text-xs ${active?"text-green-500":"text-gray-300"}`}>{active?"✓":"✗"}</span>
                  </button>
                )
              })}
            </div>
          </div>
        </div>
        <div className="flex justify-end gap-3 mt-5 pt-4 border-t border-gray-100 dark:border-gray-800">
          <button onClick={()=>setOpen(false)} className="btn-secondary">Annuler</button>
          <button onClick={save} disabled={saving} className="btn-primary min-w-[140px]">
            {saving?"Enregistrement...":editUser?"Modifier":"Créer l'utilisateur"}
          </button>
        </div>
      </Modal>
    </div>
  )
}
"""

# ══════════════════════════════════════════════════════════════════════
# FRONTEND: pages/invoices/InvoicesList.jsx  — clients depuis /liste
# ══════════════════════════════════════════════════════════════════════
files["frontend/src/pages/invoices/InvoicesList.jsx"] = r"""
import { useEffect, useState, useCallback } from "react"
import { useNavigate } from "react-router-dom"
import API from "../../api"
import SearchBar from "../../components/ui/SearchBar"
import Pagination from "../../components/ui/Pagination"
import Modal from "../../components/ui/Modal"
import { formatDate, formatMoney } from "../../utils/helpers"
import { sidebarEvents } from "../../components/layout/Sidebar"

const TODAY = new Date().toISOString().split("T")[0]
const EMPTY = {client_id:"",type:"facture",date_emission:TODAY,date_echeance:"",tva_taux:19,notes:"",lignes:[{designation:"",quantite:1,prix_unitaire:0,produit_id:null}]}
const ST = {payee:{cls:"bg-green-100 text-green-700",lbl:"Payée"},partiellement_payee:{cls:"bg-yellow-100 text-yellow-700",lbl:"Part. payée"},envoyee:{cls:"bg-blue-100 text-blue-700",lbl:"Envoyée"},brouillon:{cls:"bg-gray-100 text-gray-600",lbl:"Brouillon"},annulee:{cls:"bg-red-100 text-red-700",lbl:"Annulée"}}

export default function InvoicesList() {
  const nav = useNavigate()
  const [invoices,setInvoices]=useState([])
  const [clients,setClients]=useState([])  // depuis /clients/liste — léger
  const [produits,setProduits]=useState([])
  const [total,setTotal]=useState(0); const [page,setPage]=useState(1)
  const [search,setSearch]=useState(""); const [typeF,setTypeF]=useState(""); const [statF,setStatF]=useState("")
  const [loading,setLoading]=useState(true)
  const [open,setOpen]=useState(false); const [saving,setSaving]=useState(false)
  const [form,setForm]=useState(EMPTY); const [cSearch,setCSearch]=useState("")

  const fetchInvoices = useCallback(async()=>{
    setLoading(true)
    try {
      const p={page,page_size:20}; if(search)p.search=search; if(typeF)p.type=typeF; if(statF)p.statut=statF
      const {data}=await API.get("/factures/",{params:p}); setInvoices(data.results||[]); setTotal(data.total||0)
    } finally{ setLoading(false) }
  },[page,search,typeF,statF])

  useEffect(()=>{fetchInvoices()},[fetchInvoices])
  useEffect(()=>{setPage(1)},[search,typeF,statF])

  useEffect(()=>{
    // Endpoint léger — tous les clients sans pagination ni filtre perm
    API.get("/clients/liste").then(({data})=>setClients(Array.isArray(data)?data:[])).catch(()=>setClients([]))
    API.get("/inventaire/produits",{params:{page_size:500}}).then(({data})=>setProduits(data.results||[])).catch(()=>{})
  },[])

  useEffect(()=>{
    const onF=()=>{setForm({...EMPTY,type:"facture"});setCSearch("");setOpen(true)}
    const onD=()=>{setForm({...EMPTY,type:"devis"});setCSearch("");setOpen(true)}
    sidebarEvents.on("new-facture",onF); sidebarEvents.on("new-devis",onD)
    return ()=>{ sidebarEvents.off("new-facture",onF); sidebarEvents.off("new-devis",onD) }
  },[])

  const filtC = clients.filter(c=>{
    if(!cSearch.trim()) return true
    const q=cSearch.toLowerCase()
    return c.display_name.toLowerCase().includes(q)||(c.telephone||"").includes(q)||(c.code_pos||"").toLowerCase().includes(q)
  })

  const addL=()=>setForm(f=>({...f,lignes:[...f.lignes,{designation:"",quantite:1,prix_unitaire:0,produit_id:null}]}))
  const delL=i=>setForm(f=>({...f,lignes:f.lignes.filter((_,idx)=>idx!==i)}))
  const updL=(i,k,v)=>{const l=[...form.lignes];l[i]={...l[i],[k]:v};setForm(f=>({...f,lignes:l}))}
  const selP=(i,pid)=>{
    const p=produits.find(p=>p.id===parseInt(pid))
    const l=[...form.lignes]
    if(!p){l[i]={...l[i],produit_id:null};setForm(f=>({...f,lignes:l}));return}
    const prix=parseFloat(p.prix_vente||p.prix_unitaire||0)
    l[i]={...l[i],produit_id:p.id,designation:p.nom+(p.reference?` (${p.reference})`:""),prix_unitaire:prix}
    setForm(f=>({...f,lignes:l}))
  }

  const st=form.lignes.reduce((s,l)=>s+(parseFloat(l.quantite)||0)*(parseFloat(l.prix_unitaire)||0),0)
  const tva=st*(parseFloat(form.tva_taux)||0)/100; const ttc=st+tva

  const save=async()=>{
    if(!form.client_id){alert("Sélectionnez un client");return}
    if(!form.date_emission){alert("Date requise");return}
    const empty=form.lignes.filter(l=>!l.designation.trim())
    if(empty.length){alert("Toutes les lignes doivent avoir une désignation");return}
    setSaving(true)
    try{
      await API.post("/factures/",{client_id:parseInt(form.client_id),type:form.type,date_emission:form.date_emission,date_echeance:form.date_echeance||null,tva_taux:parseFloat(form.tva_taux)||19,notes:form.notes||"",lignes:form.lignes.map(l=>({designation:l.designation.trim()||"Article",quantite:parseFloat(l.quantite)||1,prix_unitaire:parseFloat(l.prix_unitaire)||0,produit_id:l.produit_id||null}))})
      setOpen(false); setForm(EMPTY); fetchInvoices()
    }catch(e){alert(e.response?.data?.detail||"Erreur")}
    finally{setSaving(false)}
  }

  const openPDF=async(id)=>{
    try{
      const res=await fetch(`http://127.0.0.1:8800/factures/${id}/pdf`,{headers:{Authorization:`Bearer ${localStorage.getItem("token")}`}})
      if(!res.ok)throw new Error(`HTTP ${res.status}`)
      const blob=await res.blob(); if(blob.size<200)throw new Error("PDF vide")
      window.open(URL.createObjectURL(blob),"_blank")
    }catch(e){alert("Erreur PDF: "+e.message)}
  }

  return(
    <div className="space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div><h1 className="text-2xl font-bold text-gray-900 dark:text-white">Factures & Devis</h1><p className="text-gray-500 text-sm mt-0.5">{total} document(s)</p></div>
        <div className="flex gap-2">
          <button onClick={()=>{setForm({...EMPTY,type:"devis"});setCSearch("");setOpen(true)}} className="btn-secondary">+ Devis</button>
          <button onClick={()=>{setForm({...EMPTY,type:"facture"});setCSearch("");setOpen(true)}} className="btn-primary">+ Facture</button>
        </div>
      </div>
      <div className="flex flex-col sm:flex-row gap-3">
        <div className="flex-1"><SearchBar value={search} onChange={setSearch} placeholder="Rechercher..."/></div>
        <select value={typeF} onChange={e=>setTypeF(e.target.value)} className="input w-auto min-w-[140px]">
          <option value="">Tous types</option><option value="facture">Facture</option><option value="devis">Devis</option>
        </select>
        <select value={statF} onChange={e=>setStatF(e.target.value)} className="input w-auto min-w-[160px]">
          <option value="">Tous statuts</option>
          {Object.entries(ST).map(([k,v])=><option key={k} value={k}>{v.lbl}</option>)}
        </select>
      </div>
      <div className="card p-0 overflow-hidden">
        <table className="table"><thead><tr><th>Numéro</th><th>Type</th><th>Client</th><th>Date</th><th>Total TTC</th><th>Statut</th><th></th></tr></thead>
          <tbody>
            {loading?<tr><td colSpan={7} className="py-16 text-center"><div className="flex justify-center"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"/></div></td></tr>
            :invoices.length===0?<tr><td colSpan={7} className="py-16 text-center text-gray-400"><span className="text-4xl block mb-2">🧾</span>Aucune facture</td></tr>
            :invoices.map(inv=>{
              const s=ST[inv.statut]||{cls:"bg-gray-100 text-gray-600",lbl:inv.statut}
              const cl=clients.find(c=>c.id===inv.client_id)
              return(
                <tr key={inv.id} onClick={()=>nav("/factures/"+inv.id)} className="cursor-pointer">
                  <td className="font-mono font-semibold text-blue-600">{inv.numero}</td>
                  <td><span className={`text-xs px-2 py-1 rounded-lg font-medium ${inv.type==="devis"?"bg-purple-100 text-purple-700":"bg-blue-100 text-blue-700"}`}>{inv.type}</span></td>
                  <td className="text-gray-700 dark:text-gray-300">{cl?.display_name||`Client #${inv.client_id}`}</td>
                  <td className="text-gray-500 text-sm">{formatDate(inv.date_emission)}</td>
                  <td className="font-bold">{formatMoney(inv.total_ttc)}</td>
                  <td><span className={`text-xs px-2 py-1 rounded-lg font-medium ${s.cls}`}>{s.lbl}</span></td>
                  <td onClick={e=>e.stopPropagation()}>
                    <button onClick={()=>openPDF(inv.id)} className="btn-secondary px-2.5 py-1.5 text-xs">📄 PDF</button>
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
        <div className="px-6 py-4 border-t border-gray-100 dark:border-gray-800"><Pagination page={page} pageSize={20} total={total} onPageChange={setPage}/></div>
      </div>

      <Modal isOpen={open} onClose={()=>setOpen(false)} title={`Nouveau ${form.type==="devis"?"Devis":"Facture"}`} size="xl">
        <div className="space-y-5">
          <div>
            <label className="label">Client * <span className="text-gray-400 font-normal text-xs">({clients.length} disponibles)</span></label>
            <div className="flex gap-2 mb-2">
              <input className="input flex-1" placeholder="Chercher client..." value={cSearch} onChange={e=>setCSearch(e.target.value)} autoComplete="off"/>
              {cSearch&&<button onClick={()=>setCSearch("")} className="btn-secondary px-3">✕</button>}
            </div>
            <select className="input" value={form.client_id} onChange={e=>setForm({...form,client_id:e.target.value})} size={Math.min(7,filtC.length+1)}>
              <option value="">— Sélectionner —</option>
              {filtC.map(c=><option key={c.id} value={c.id}>{c.type==="pos"?"🏪":"👤"} {c.display_name}{c.telephone?` — ${c.telephone}`:""}</option>)}
            </select>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <div><label className="label">Type</label><select className="input" value={form.type} onChange={e=>setForm({...form,type:e.target.value})}><option value="facture">Facture</option><option value="devis">Devis</option></select></div>
            <div><label className="label">Date *</label><input className="input" type="date" value={form.date_emission} onChange={e=>setForm({...form,date_emission:e.target.value})}/></div>
            <div><label className="label">Échéance</label><input className="input" type="date" value={form.date_echeance} onChange={e=>setForm({...form,date_echeance:e.target.value})}/></div>
            <div><label className="label">TVA (%)</label><input className="input" type="number" min="0" value={form.tva_taux} onChange={e=>setForm({...form,tva_taux:e.target.value})}/></div>
          </div>
          <div>
            <div className="flex items-center justify-between mb-2"><label className="label mb-0 font-semibold">Lignes</label><button onClick={addL} className="btn-secondary text-xs px-3 py-1.5">+ Ajouter</button></div>
            <div className="space-y-2">
              {form.lignes.map((l,i)=>(
                <div key={i} className="grid grid-cols-12 gap-2 items-end p-3 bg-gray-50 dark:bg-gray-800/50 rounded-xl border border-gray-100 dark:border-gray-700">
                  <div className="col-span-3"><label className="text-[10px] text-gray-400 uppercase font-medium">Produit</label>
                    <select className="input text-xs py-1.5" value={l.produit_id||""} onChange={e=>selP(i,e.target.value)}>
                      <option value="">Libre</option>
                      {produits.map(p=><option key={p.id} value={p.id}>{p.nom}{p.reference?` [${p.reference}]`:""}</option>)}
                    </select>
                  </div>
                  <div className="col-span-4"><label className="text-[10px] text-gray-400 uppercase font-medium">Désignation *</label><input className="input text-sm py-1.5" value={l.designation} onChange={e=>updL(i,"designation",e.target.value)}/></div>
                  <div className="col-span-1"><label className="text-[10px] text-gray-400 uppercase font-medium">Qté</label><input className="input text-sm py-1.5 text-center" type="number" min="0.001" step="any" value={l.quantite} onChange={e=>updL(i,"quantite",e.target.value)}/></div>
                  <div className="col-span-2"><label className="text-[10px] text-gray-400 uppercase font-medium">Prix HT</label><input className="input text-sm py-1.5" type="number" min="0" step="any" value={l.prix_unitaire} onChange={e=>updL(i,"prix_unitaire",e.target.value)}/></div>
                  <div className="col-span-2 text-right"><label className="text-[10px] text-gray-400 uppercase font-medium block">Total HT</label>
                    <span className="text-sm font-bold text-blue-600 block mt-1.5">{formatMoney((parseFloat(l.quantite)||0)*(parseFloat(l.prix_unitaire)||0))}</span>
                    {form.lignes.length>1&&<button onClick={()=>delL(i)} className="text-red-400 text-xs mt-0.5">✕</button>}
                  </div>
                </div>
              ))}
            </div>
          </div>
          <div className="flex justify-end">
            <div className="min-w-[220px] p-4 bg-gray-50 dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 space-y-1.5">
              <div className="flex justify-between gap-8 text-sm"><span className="text-gray-500">Sous-total HT</span><span>{formatMoney(st)}</span></div>
              <div className="flex justify-between gap-8 text-sm"><span className="text-gray-500">TVA ({form.tva_taux}%)</span><span>{formatMoney(tva)}</span></div>
              <div className="flex justify-between gap-8 text-base font-bold text-blue-600 border-t border-gray-200 dark:border-gray-700 pt-1.5"><span>Total TTC</span><span>{formatMoney(ttc)}</span></div>
            </div>
          </div>
          <div><label className="label">Notes</label><textarea className="input" rows={2} value={form.notes} onChange={e=>setForm({...form,notes:e.target.value})}/></div>
          <div className="flex justify-end gap-3 pt-2 border-t border-gray-100 dark:border-gray-800">
            <button onClick={()=>setOpen(false)} className="btn-secondary">Annuler</button>
            <button onClick={save} disabled={saving||!form.client_id||!form.date_emission} className="btn-primary min-w-[180px]">
              {saving?"Enregistrement...":form.type==="devis"?"Créer le devis":"Créer la facture"}
            </button>
          </div>
        </div>
      </Modal>
    </div>
  )
}
"""

# ══════════════════════════════════════════════════════════════════════
# FRONTEND: pages/finance/FinanceList.jsx  — widgets + filtres complets
# ══════════════════════════════════════════════════════════════════════
files["frontend/src/pages/finance/FinanceList.jsx"] = r"""
import { useEffect, useState, useCallback } from "react"
import API from "../../api"
import SearchBar from "../../components/ui/SearchBar"
import Pagination from "../../components/ui/Pagination"
import Modal from "../../components/ui/Modal"
import { sidebarEvents } from "../../components/layout/Sidebar"

const TABS = ["Vue globale","Factures","Paiements","Salaires","Opérations"]
const TODAY = new Date().toISOString().split("T")[0]
const EMPTY_OP = {type:"recette",categorie:"",montant:"",description:"",date_op:TODAY,reference:"",notes:""}
const CAT_REC = ["Ventes","Prestations","Paiement client","Remboursement","Subvention","Autre recette"]
const CAT_DEP = ["Salaires","Loyer","Charges sociales","Fournisseur","Carburant","Maintenance","Communication","Autre dépense"]
const INV_STATUTS = {payee:{lbl:"Payées",cls:"bg-green-100 text-green-700"},partiellement_payee:{lbl:"Part. payées",cls:"bg-yellow-100 text-yellow-700"},envoyee:{lbl:"Envoyées",cls:"bg-blue-100 text-blue-700"},brouillon:{lbl:"Brouillons",cls:"bg-gray-100 text-gray-500"},annulee:{lbl:"Annulées",cls:"bg-red-100 text-red-600"}}
const MODE_LBL = {especes:"Espèces",cheque:"Chèque",virement:"Virement",carte:"Carte",autre:"Autre"}

const fmt = v => parseFloat(v||0).toLocaleString("fr-TN",{minimumFractionDigits:3})
const fmtDate = v => v ? new Date(v+"T00:00:00").toLocaleDateString("fr-FR") : "—"

export default function FinanceList() {
  const [tab,setTab] = useState("Vue globale")
  const [stats,setStats] = useState(null); const [loading,setLoading] = useState(true)

  // Factures
  const [invoices,setInvoices]=useState([]); const [invTotal,setInvTotal]=useState(0)
  const [invPage,setInvPage]=useState(1); const [invStatF,setInvStatF]=useState(""); const [invSearch,setInvSearch]=useState(""); const [invLoading,setInvLoading]=useState(false)
  const [expandedInv,setExpandedInv]=useState(null)

  // Paiements
  const [payments,setPayments]=useState([]); const [payTotal,setPayTotal]=useState(0)
  const [payPage,setPayPage]=useState(1); const [paySearch,setPaySearch]=useState(""); const [payLoading,setPayLoading]=useState(false)

  // Salaires
  const [salaires,setSalaires]=useState([]); const [salTotal,setSalTotal]=useState(0)
  const [salPage,setSalPage]=useState(1); const [salSearch,setSalSearch]=useState(""); const [salMois,setSalMois]=useState(""); const [salLoading,setSalLoading]=useState(false)

  // Ops manuelles
  const [ops,setOps]=useState([]); const [opsTotal,setOpsTotal]=useState(0)
  const [opsPage,setOpsPage]=useState(1); const [opsSearch,setOpsSearch]=useState(""); const [opsTypeF,setOpsTypeF]=useState(""); const [opsLoading,setOpsLoading]=useState(false)
  const [opOpen,setOpOpen]=useState(false); const [editOp,setEditOp]=useState(null); const [opForm,setOpForm]=useState(EMPTY_OP); const [catInput,setCatInput]=useState("")
  const [saving,setSaving]=useState(false)

  const loadStats = useCallback(async()=>{
    try { const y=new Date().getFullYear(); const {data}=await API.get("/finance/stats",{params:{annee:y}}); setStats(data) }
    catch {} finally { setLoading(false) }
  },[])

  const loadInv = useCallback(async()=>{
    setInvLoading(true)
    try {
      const p={page:invPage,page_size:20}; if(invStatF)p.statut=invStatF; if(invSearch)p.search=invSearch
      const {data}=await API.get("/finance/factures",{params:p}); setInvoices(data.results||[]); setInvTotal(data.total||0)
    } finally { setInvLoading(false) }
  },[invPage,invStatF,invSearch])

  const loadPay = useCallback(async()=>{
    setPayLoading(true)
    try {
      const p={page:payPage,page_size:20}; if(paySearch)p.search=paySearch
      const {data}=await API.get("/finance/paiements",{params:p}); setPayments(data.results||[]); setPayTotal(data.total||0)
    } finally { setPayLoading(false) }
  },[payPage,paySearch])

  const loadSal = useCallback(async()=>{
    setSalLoading(true)
    try {
      const p={page:salPage,page_size:20}; if(salSearch)p.search=salSearch; if(salMois)p.mois=salMois
      const {data}=await API.get("/finance/salaires",{params:p}); setSalaires(data.results||[]); setSalTotal(data.total||0)
    } finally { setSalLoading(false) }
  },[salPage,salSearch,salMois])

  const loadOps = useCallback(async()=>{
    setOpsLoading(true)
    try {
      const p={page:opsPage,page_size:20,source_type:"manual"}; if(opsSearch)p.search=opsSearch; if(opsTypeF)p.type=opsTypeF
      const {data}=await API.get("/finance/",{params:p}); setOps(data.results||[]); setOpsTotal(data.total||0)
    } finally { setOpsLoading(false) }
  },[opsPage,opsSearch,opsTypeF])

  useEffect(()=>{ loadStats() },[loadStats])
  useEffect(()=>{ if(tab==="Factures")    loadInv() },[tab,loadInv])
  useEffect(()=>{ if(tab==="Paiements")   loadPay() },[tab,loadPay])
  useEffect(()=>{ if(tab==="Salaires")    loadSal() },[tab,loadSal])
  useEffect(()=>{ if(tab==="Opérations") loadOps() },[tab,loadOps])
  useEffect(()=>{ setInvPage(1) },[invStatF,invSearch])
  useEffect(()=>{ setPayPage(1) },[paySearch])
  useEffect(()=>{ setSalPage(1) },[salSearch,salMois])
  useEffect(()=>{ setOpsPage(1) },[opsSearch,opsTypeF])
  useEffect(()=>{
    const h=()=>{ setOpForm(EMPTY_OP); setCatInput(""); setEditOp(null); setOpOpen(true) }
    sidebarEvents.on("new-op",h); return ()=>sidebarEvents.off("new-op",h)
  },[])

  const openPaie = async(eid,sid)=>{
    try {
      const res=await fetch(`http://127.0.0.1:8800/employes/${eid}/salaires/${sid}/paie`,
        {headers:{Authorization:`Bearer ${localStorage.getItem("token")}`}})
      if(!res.ok) throw new Error(`HTTP ${res.status}`)
      window.open(URL.createObjectURL(await res.blob()),"_blank")
    } catch(e){ alert("Erreur PDF: "+e.message) }
  }

  const doSync = async()=>{
    try { await API.post("/finance/sync"); loadStats(); alert("Sync terminé") }
    catch(e){ alert(e.response?.data?.detail||"Erreur sync") }
  }

  const saveOp = async()=>{
    const cat=catInput.trim()
    if(!cat||!opForm.montant||parseFloat(opForm.montant)<=0||!opForm.date_op){alert("Catégorie, montant > 0 et date requis");return}
    setSaving(true)
    try {
      const body={type:opForm.type,categorie:cat,montant:parseFloat(opForm.montant),description:opForm.description||null,date_op:opForm.date_op,reference:opForm.reference||null,notes:opForm.notes||null}
      if(editOp) await API.put(`/finance/${editOp.id}`,body)
      else       await API.post("/finance/",body)
      setOpOpen(false); setOpForm(EMPTY_OP); setCatInput(""); setEditOp(null)
      loadOps(); loadStats()
    } catch(e){ alert(e.response?.data?.detail||"Erreur") }
    finally { setSaving(false) }
  }

  const delOp = async(id)=>{
    if(!confirm("Supprimer ?")) return
    await API.delete(`/finance/${id}`); loadOps(); loadStats()
  }

  const S = stats

  // Widget card
  const Widget = ({title,amount,sub,border,textColor,icon,onClick,active})=>(
    <button onClick={onClick}
      className={["card p-4 text-left border-l-4 transition-all",border,active?"ring-2 ring-offset-2 ring-blue-400 shadow-md":"hover:shadow-md"].join(" ")}>
      <div className="flex items-start justify-between">
        <div>
          <p className="text-[10px] text-gray-400 uppercase font-bold mb-1">{title}</p>
          <p className={`text-xl font-bold ${textColor}`}>{amount}</p>
          {sub && <p className="text-xs text-gray-400 mt-0.5">{sub}</p>}
        </div>
        <span className="text-2xl">{icon}</span>
      </div>
    </button>
  )

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Finance</h1>
          <p className="text-gray-500 text-sm">Factures · Paiements · Salaires · Opérations</p>
        </div>
        <div className="flex gap-2">
          <button onClick={doSync} className="btn-secondary text-xs px-3 py-2">🔄 Sync</button>
          <button onClick={()=>{setOpForm(EMPTY_OP);setCatInput("");setEditOp(null);setOpOpen(true)}} className="btn-primary">+ Opération</button>
        </div>
      </div>

      {/* Widgets cliquables */}
      {S && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          <Widget title="Factures payées" amount={`${fmt(S.factures?.total_ttc_payees)} TND`}
            sub={`${S.factures?.nb_payees} facture(s)`} border="border-green-400" textColor="text-green-600"
            icon="✅" onClick={()=>{setTab("Factures");setInvStatF("payee")}} active={tab==="Factures"&&invStatF==="payee"}/>
          <Widget title="Impayé restant" amount={`${fmt(S.factures?.solde_restant)} TND`}
            sub={`${S.factures?.nb_impayees} facture(s) en attente`} border="border-red-400" textColor="text-red-500"
            icon="⏳" onClick={()=>{setTab("Factures");setInvStatF("envoyee")}} active={tab==="Factures"&&invStatF==="envoyee"}/>
          <Widget title="Paiements reçus" amount={`${fmt(S.paiements?.total_encaisse)} TND`}
            sub={`${S.paiements?.nb} paiement(s)`} border="border-blue-400" textColor="text-blue-600"
            icon="💰" onClick={()=>setTab("Paiements")} active={tab==="Paiements"}/>
          <Widget title="Solde net" amount={`${fmt(S.solde)} TND`}
            sub="Recettes - Dépenses (année)" border={S.solde>=0?"border-purple-400":"border-orange-400"}
            textColor={S.solde>=0?"text-purple-600":"text-orange-500"}
            icon="📊" onClick={()=>setTab("Vue globale")} active={tab==="Vue globale"}/>
        </div>
      )}

      {/* Tabs */}
      <div className="card p-0">
        <div className="flex border-b border-gray-200 dark:border-gray-800 overflow-x-auto">
          {TABS.map(t=>(
            <button key={t} onClick={()=>setTab(t)}
              className={["px-5 py-3 text-sm font-medium whitespace-nowrap border-b-2 -mb-px transition-colors",
                tab===t?"border-blue-600 text-blue-600":"border-transparent text-gray-500 hover:text-gray-700"].join(" ")}>
              {t}
            </button>
          ))}
        </div>

        {/* ── VUE GLOBALE ── */}
        {tab==="Vue globale" && (
          <div className="p-5 space-y-6">
            {loading ? <div className="flex justify-center py-10"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"/></div>
            : !S ? <p className="text-gray-400 text-center py-10">Aucune donnée</p>
            : (
              <>
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                  <div className="bg-blue-50 dark:bg-blue-900/20 rounded-2xl p-5">
                    <p className="text-xs font-bold text-blue-600 mb-2">🧾 FACTURES</p>
                    <p className="text-2xl font-bold text-gray-900 dark:text-white">{fmt(S.factures?.total_all_ttc)} <span className="text-sm font-normal text-gray-400">TND</span></p>
                    <div className="mt-2 space-y-1 text-xs">
                      <div className="flex justify-between"><span className="text-gray-500">Encaissé</span><span className="font-semibold text-green-600">+{fmt(S.factures?.total_all_paye)} TND</span></div>
                      <div className="flex justify-between"><span className="text-gray-500">Impayé</span><span className="font-semibold text-red-500">-{fmt(S.factures?.solde_restant)} TND</span></div>
                      <div className="flex justify-between"><span className="text-gray-500">Part. payées</span><span className="font-semibold text-yellow-600">{fmt(S.factures?.total_paye_partiel)} TND</span></div>
                    </div>
                    <div className="flex gap-1 mt-2 flex-wrap">
                      <span className="text-[10px] bg-green-100 text-green-700 px-1.5 py-0.5 rounded">{S.factures?.nb_payees} payées</span>
                      <span className="text-[10px] bg-yellow-100 text-yellow-700 px-1.5 py-0.5 rounded">{S.factures?.nb_impayees} impayées</span>
                      <span className="text-[10px] bg-gray-100 text-gray-500 px-1.5 py-0.5 rounded">{S.factures?.nb_brouillons} brouillons</span>
                    </div>
                  </div>
                  <div className="bg-green-50 dark:bg-green-900/20 rounded-2xl p-5">
                    <p className="text-xs font-bold text-green-600 mb-2">💰 PAIEMENTS</p>
                    <p className="text-2xl font-bold text-gray-900 dark:text-white">{fmt(S.paiements?.total_encaisse)} <span className="text-sm font-normal text-gray-400">TND</span></p>
                    <p className="text-xs text-gray-500 mt-2">{S.paiements?.nb} paiement(s) enregistré(s)</p>
                  </div>
                  <div className="bg-orange-50 dark:bg-orange-900/20 rounded-2xl p-5">
                    <p className="text-xs font-bold text-orange-600 mb-2">👔 MASSE SALARIALE</p>
                    <p className="text-2xl font-bold text-gray-900 dark:text-white">{fmt(S.salaires?.masse_salariale)} <span className="text-sm font-normal text-gray-400">TND</span></p>
                    <p className="text-xs text-gray-500 mt-2">{S.salaires?.nb} fiche(s) de salaire</p>
                  </div>
                </div>
                {S.by_categorie?.length>0 && (
                  <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                    {["recette","depense"].map(t=>{
                      const items=S.by_categorie.filter(c=>c.type===t).slice(0,8)
                      if(!items.length) return null
                      const mx=Math.max(...items.map(i=>i.total),1)
                      return (
                        <div key={t}>
                          <h3 className={`font-semibold mb-3 text-sm ${t==="recette"?"text-green-600":"text-red-500"}`}>{t==="recette"?"📈 Recettes par catégorie":"📉 Dépenses par catégorie"}</h3>
                          <div className="space-y-2">
                            {items.map(c=>(
                              <div key={c.categorie}>
                                <div className="flex justify-between text-xs mb-1">
                                  <span className="text-gray-600 dark:text-gray-300">{c.categorie}</span>
                                  <span className={`font-bold ${t==="recette"?"text-green-600":"text-red-500"}`}>{fmt(c.total)} TND</span>
                                </div>
                                <div className="h-1.5 bg-gray-100 dark:bg-gray-800 rounded-full">
                                  <div className={`h-1.5 rounded-full ${t==="recette"?"bg-green-400":"bg-red-400"}`} style={{width:`${Math.min(100,c.total/mx*100)}%`}}/>
                                </div>
                              </div>
                            ))}
                          </div>
                        </div>
                      )
                    })}
                  </div>
                )}
                {S.monthly?.length>0 && (
                  <div>
                    <h3 className="font-semibold text-sm text-gray-700 dark:text-gray-300 mb-3">📅 Historique mensuel</h3>
                    <div className="overflow-x-auto">
                      <table className="table text-xs">
                        <thead><tr><th>Mois</th><th className="text-green-600">Recettes</th><th className="text-red-500">Dépenses</th><th>Solde</th></tr></thead>
                        <tbody>
                          {(()=>{
                            const bm={}; S.monthly.forEach(r=>{ if(!bm[r.mois])bm[r.mois]={rec:0,dep:0}; if(r.type==="recette")bm[r.mois].rec+=r.total; else bm[r.mois].dep+=r.total })
                            return Object.entries(bm).slice(0,12).map(([m,v])=>(
                              <tr key={m}>
                                <td className="font-mono">{m}</td>
                                <td className="text-green-600 font-medium">+{fmt(v.rec)}</td>
                                <td className="text-red-500 font-medium">-{fmt(v.dep)}</td>
                                <td className={`font-bold ${v.rec-v.dep>=0?"text-blue-600":"text-orange-500"}`}>{v.rec-v.dep>=0?"+":""}{fmt(v.rec-v.dep)}</td>
                              </tr>
                            ))
                          })()}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}
              </>
            )}
          </div>
        )}

        {/* ── FACTURES ── */}
        {tab==="Factures" && (
          <div>
            <div className="flex gap-3 p-4 border-b border-gray-100 dark:border-gray-800 flex-wrap items-center">
              <div className="flex-1"><SearchBar value={invSearch} onChange={setInvSearch} placeholder="N° facture..."/></div>
              {/* Filtres rapides */}
              <div className="flex gap-1 flex-wrap">
                {[{v:"",l:"Toutes"},{v:"payee",l:"✅ Payées"},{v:"partiellement_payee",l:"⚡ Part."},{v:"envoyee",l:"📤 Envoyées"},{v:"brouillon",l:"📝 Brouillons"},{v:"annulee",l:"❌ Annulées"}].map(f=>(
                  <button key={f.v} onClick={()=>setInvStatF(f.v)}
                    className={["text-xs px-3 py-1.5 rounded-lg border font-medium transition-colors",invStatF===f.v?"bg-blue-600 border-blue-600 text-white":"border-gray-200 dark:border-gray-700 text-gray-500 hover:border-gray-300"].join(" ")}>
                    {f.l}
                  </button>
                ))}
              </div>
            </div>
            <table className="table">
              <thead><tr><th>N°</th><th>Client</th><th>Date</th><th>Total TTC</th><th>Encaissé</th><th>Reste</th><th>Statut</th><th></th></tr></thead>
              <tbody>
                {invLoading && <tr><td colSpan={8} className="py-10 text-center"><div className="flex justify-center"><div className="animate-spin rounded-full h-6 w-6 border-b-2 border-blue-600"/></div></td></tr>}
                {!invLoading && invoices.length===0 && <tr><td colSpan={8} className="py-10 text-center text-gray-400">Aucune facture</td></tr>}
                {invoices.map(inv=>(
                  <>
                    <tr key={inv.id} className="cursor-pointer hover:bg-gray-50 dark:hover:bg-gray-800/30"
                      onClick={()=>setExpandedInv(expandedInv===inv.id?null:inv.id)}>
                      <td className="font-mono font-semibold text-blue-600 text-sm">{inv.numero}</td>
                      <td className="text-sm">{inv.client_nom}</td>
                      <td className="text-sm text-gray-500">{fmtDate(inv.date_emission)}</td>
                      <td className="font-bold">{fmt(inv.total_ttc)}</td>
                      <td className="text-green-600 font-medium">{fmt(inv.total_paye)}</td>
                      <td className={`font-bold ${inv.solde_restant>0?"text-red-500":"text-gray-400"}`}>{fmt(inv.solde_restant)}</td>
                      <td><span className={`text-xs px-2 py-1 rounded-lg font-medium ${INV_STATUTS[inv.statut]?.cls||"bg-gray-100 text-gray-500"}`}>{INV_STATUTS[inv.statut]?.lbl||inv.statut}</span></td>
                      <td className="text-gray-400 text-xs">{expandedInv===inv.id?"▲":"▼"}</td>
                    </tr>
                    {expandedInv===inv.id && (
                      <tr key={`d-${inv.id}`}>
                        <td colSpan={8} className="bg-gray-50 dark:bg-gray-800/40 px-6 py-3">
                          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-3">
                            <div className="text-xs"><span className="text-gray-400">Type</span><p className="font-medium">{inv.type}</p></div>
                            <div className="text-xs"><span className="text-gray-400">Échéance</span><p className="font-medium">{fmtDate(inv.date_echeance)}</p></div>
                            <div className="text-xs"><span className="text-gray-400">Paiements</span><p className="font-medium">{inv.nb_paiements}</p></div>
                            <div className="text-xs"><span className="text-gray-400">Progression</span>
                              <div className="h-2 bg-gray-200 rounded-full mt-1">
                                <div className="h-2 bg-green-400 rounded-full" style={{width:`${Math.min(100,inv.total_ttc>0?inv.total_paye/inv.total_ttc*100:0)}%`}}/>
                              </div>
                            </div>
                          </div>
                          {inv.paiements?.length>0 ? (
                            <div>
                              <p className="text-xs font-bold text-gray-400 mb-1.5">PAIEMENTS</p>
                              <div className="space-y-1">
                                {inv.paiements.map(p=>(
                                  <div key={p.id} className="flex items-center gap-3 text-xs bg-white dark:bg-gray-900 rounded-lg px-3 py-2">
                                    <span className="font-mono text-gray-400">{p.numero}</span>
                                    <span className="font-bold text-green-600">+{fmt(p.montant)} TND</span>
                                    <span className="bg-gray-100 dark:bg-gray-800 px-2 py-0.5 rounded text-gray-500">{MODE_LBL[p.mode]||p.mode}</span>
                                    <span className="text-gray-400">{fmtDate(p.date_paiement)}</span>
                                    {p.reference&&<span className="text-gray-300 font-mono">{p.reference}</span>}
                                  </div>
                                ))}
                              </div>
                            </div>
                          ) : <p className="text-xs text-gray-400">Aucun paiement</p>}
                        </td>
                      </tr>
                    )}
                  </>
                ))}
              </tbody>
            </table>
            <div className="px-4 py-3 border-t border-gray-100 dark:border-gray-800">
              <Pagination page={invPage} pageSize={20} total={invTotal} onPageChange={setInvPage}/>
            </div>
          </div>
        )}

        {/* ── PAIEMENTS ── */}
        {tab==="Paiements" && (
          <div>
            <div className="flex gap-3 p-4 border-b border-gray-100 dark:border-gray-800">
              <div className="flex-1"><SearchBar value={paySearch} onChange={setPaySearch} placeholder="N° paiement, client..."/></div>
            </div>
            {payments.length>0 && (
              <div className="px-4 py-2 bg-green-50 dark:bg-green-900/10 text-sm text-green-700 border-b border-green-100 dark:border-green-900/20 flex gap-4">
                <span className="font-bold">Total page: {fmt(payments.reduce((s,p)=>s+p.montant,0))} TND</span>
                <span>· {payments.length} paiement(s)</span>
              </div>
            )}
            <table className="table">
              <thead><tr><th>N°</th><th>Facture</th><th>Client</th><th>Date</th><th>Mode</th><th>Montant</th><th>Réf.</th></tr></thead>
              <tbody>
                {payLoading && <tr><td colSpan={7} className="py-10 text-center"><div className="flex justify-center"><div className="animate-spin rounded-full h-6 w-6 border-b-2 border-blue-600"/></div></td></tr>}
                {!payLoading && payments.length===0 && <tr><td colSpan={7} className="py-10 text-center text-gray-400">Aucun paiement</td></tr>}
                {payments.map(p=>(
                  <tr key={p.id}>
                    <td className="font-mono text-sm text-blue-600">{p.numero}</td>
                    <td className="font-mono text-xs text-gray-500">{p.invoice_numero||"—"}</td>
                    <td className="text-sm">{p.client_nom}</td>
                    <td className="text-sm text-gray-500">{fmtDate(p.date_paiement)}</td>
                    <td><span className="text-xs bg-gray-100 dark:bg-gray-800 text-gray-600 dark:text-gray-300 px-2 py-1 rounded-lg">{MODE_LBL[p.mode]||p.mode}</span></td>
                    <td className="font-bold text-green-600">+{fmt(p.montant)} TND</td>
                    <td className="text-xs text-gray-400 font-mono">{p.reference||"—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div className="px-4 py-3 border-t border-gray-100 dark:border-gray-800"><Pagination page={payPage} pageSize={20} total={payTotal} onPageChange={setPayPage}/></div>
          </div>
        )}

        {/* ── SALAIRES ── */}
        {tab==="Salaires" && (
          <div>
            <div className="flex gap-3 p-4 border-b border-gray-100 dark:border-gray-800 flex-wrap">
              <div className="flex-1"><SearchBar value={salSearch} onChange={setSalSearch} placeholder="Nom employé..."/></div>
              <input type="month" value={salMois} onChange={e=>setSalMois(e.target.value)} className="input w-auto"/>
              {salMois&&<button onClick={()=>setSalMois("")} className="btn-secondary px-3">✕</button>}
            </div>
            <table className="table">
              <thead><tr><th>Employé</th><th>Poste</th><th>Mois</th><th>Base</th><th>Bonus</th><th>Déductions</th><th>Net</th><th>Fiche</th></tr></thead>
              <tbody>
                {salLoading && <tr><td colSpan={8} className="py-10 text-center"><div className="flex justify-center"><div className="animate-spin rounded-full h-6 w-6 border-b-2 border-blue-600"/></div></td></tr>}
                {!salLoading && salaires.length===0 && <tr><td colSpan={8} className="py-10 text-center text-gray-400">Aucun salaire</td></tr>}
                {salaires.map(s=>(
                  <tr key={s.id}>
                    <td>
                      <p className="font-semibold text-sm text-gray-900 dark:text-white">{s.employee_nom}</p>
                      <p className="text-xs text-gray-400 font-mono">{s.employee_mat}</p>
                    </td>
                    <td className="text-sm text-gray-500">{s.employee_poste||"—"}</td>
                    <td className="font-mono text-sm">{s.mois?.slice(0,7)}</td>
                    <td className="text-sm">{fmt(s.montant_base)}</td>
                    <td className="text-green-600 text-sm">+{fmt(s.bonus)}</td>
                    <td className="text-red-500 text-sm">-{fmt(s.deductions)}</td>
                    <td className="font-bold text-blue-600">{fmt(s.net)} TND</td>
                    <td>
                      <button onClick={()=>openPaie(s.employee_id,s.id)}
                        className={`text-xs px-2.5 py-1.5 rounded-lg font-medium transition-colors ${s.has_pdf?"bg-green-100 text-green-700 hover:bg-green-200":"bg-gray-100 text-gray-500 hover:bg-gray-200"}`}>
                        {s.has_pdf?"📄 Voir":"🖨 Générer"}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div className="px-4 py-3 border-t border-gray-100 dark:border-gray-800"><Pagination page={salPage} pageSize={20} total={salTotal} onPageChange={setSalPage}/></div>
          </div>
        )}

        {/* ── OPÉRATIONS MANUELLES ── */}
        {tab==="Opérations" && (
          <div>
            <div className="flex gap-3 p-4 border-b border-gray-100 dark:border-gray-800 flex-wrap">
              <div className="flex-1"><SearchBar value={opsSearch} onChange={setOpsSearch} placeholder="Description, catégorie, référence..."/></div>
              <select value={opsTypeF} onChange={e=>setOpsTypeF(e.target.value)} className="input w-auto min-w-[160px]">
                <option value="">Tous types</option><option value="recette">Recettes</option><option value="depense">Dépenses</option>
              </select>
              <button onClick={()=>{setOpForm(EMPTY_OP);setCatInput("");setEditOp(null);setOpOpen(true)}} className="btn-primary text-sm">+ Ajouter</button>
            </div>
            <table className="table">
              <thead><tr><th>Date</th><th>Type</th><th>Catégorie</th><th>Description</th><th>Référence</th><th>Montant</th><th></th></tr></thead>
              <tbody>
                {opsLoading && <tr><td colSpan={7} className="py-10 text-center"><div className="flex justify-center"><div className="animate-spin rounded-full h-6 w-6 border-b-2 border-blue-600"/></div></td></tr>}
                {!opsLoading && ops.length===0 && <tr><td colSpan={7} className="py-10 text-center text-gray-400"><span className="text-3xl block mb-2">💳</span>Aucune opération manuelle</td></tr>}
                {ops.map(op=>(
                  <tr key={op.id}>
                    <td className="text-sm text-gray-500 whitespace-nowrap">{fmtDate(op.date_op)}</td>
                    <td><span className={`text-xs px-2 py-1 rounded-lg font-bold ${op.type==="recette"?"bg-green-100 text-green-700":"bg-red-100 text-red-600"}`}>{op.type==="recette"?"↑":"↓"} {op.type}</span></td>
                    <td><span className="text-xs bg-gray-100 dark:bg-gray-800 text-gray-500 px-2 py-0.5 rounded">{op.categorie}</span></td>
                    <td className="text-sm max-w-[180px] truncate text-gray-600 dark:text-gray-300">{op.description||"—"}</td>
                    <td className="font-mono text-xs text-gray-400">{op.reference||"—"}</td>
                    <td className={`font-bold ${op.type==="recette"?"text-green-600":"text-red-500"}`}>{op.type==="recette"?"+":"-"}{fmt(op.montant)} TND</td>
                    <td>
                      <div className="flex gap-1">
                        <button onClick={()=>{setOpForm({type:op.type,categorie:op.categorie,montant:String(op.montant),description:op.description||"",date_op:op.date_op,reference:op.reference||"",notes:op.notes||""});setCatInput(op.categorie);setEditOp(op);setOpOpen(true)}} className="btn-secondary px-2 py-1.5 text-xs">✏️</button>
                        <button onClick={()=>delOp(op.id)} className="text-red-400 hover:text-red-600 p-1.5 rounded hover:bg-red-50 transition-colors text-xs">🗑</button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div className="px-4 py-3 border-t border-gray-100 dark:border-gray-800"><Pagination page={opsPage} pageSize={20} total={opsTotal} onPageChange={setOpsPage}/></div>
          </div>
        )}
      </div>

      {/* Modal Opération */}
      <Modal isOpen={opOpen} onClose={()=>setOpOpen(false)} title={editOp?"Modifier":"Nouvelle opération"}>
        <div className="space-y-4">
          <div className="flex gap-3">
            {["recette","depense"].map(t=>(
              <button key={t} onClick={()=>{setOpForm({...opForm,type:t});setCatInput("")}}
                className={["flex-1 py-2.5 rounded-xl font-bold text-sm border-2 transition-colors",opForm.type===t?(t==="recette"?"border-green-500 bg-green-50 text-green-700":"border-red-400 bg-red-50 text-red-600"):"border-gray-200 dark:border-gray-700 text-gray-500 hover:border-gray-300"].join(" ")}>
                {t==="recette"?"📈 Recette":"📉 Dépense"}
              </button>
            ))}
          </div>
          <div>
            <label className="label">Catégorie *</label>
            <input className="input mb-2" value={catInput} onChange={e=>setCatInput(e.target.value)} placeholder="Saisir ou choisir..."/>
            <div className="flex flex-wrap gap-1.5">
              {(opForm.type==="recette"?CAT_REC:CAT_DEP).map(c=>(
                <button key={c} type="button" onClick={()=>setCatInput(c)}
                  className={["text-xs px-2.5 py-1.5 rounded-lg border transition-colors",catInput===c?(opForm.type==="recette"?"bg-green-100 border-green-400 text-green-700":"bg-red-100 border-red-400 text-red-600"):"border-gray-200 dark:border-gray-700 text-gray-500 hover:border-gray-300"].join(" ")}>{c}</button>
              ))}
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div><label className="label">Montant (TND) *</label><input className="input" type="number" step="0.001" min="0" value={opForm.montant} onChange={e=>setOpForm({...opForm,montant:e.target.value})} placeholder="0.000"/></div>
            <div><label className="label">Date *</label><input className="input" type="date" value={opForm.date_op} onChange={e=>setOpForm({...opForm,date_op:e.target.value})}/></div>
          </div>
          <div><label className="label">Description</label><input className="input" value={opForm.description} onChange={e=>setOpForm({...opForm,description:e.target.value})} placeholder="Détails..."/></div>
          <div><label className="label">Référence</label><input className="input" value={opForm.reference} onChange={e=>setOpForm({...opForm,reference:e.target.value})} placeholder="N° pièce, reçu..."/></div>
          {opForm.montant&&parseFloat(opForm.montant)>0&&(
            <div className={`p-3 rounded-xl text-center ${opForm.type==="recette"?"bg-green-50":"bg-red-50"}`}>
              <p className={`font-bold text-lg ${opForm.type==="recette"?"text-green-600":"text-red-500"}`}>{opForm.type==="recette"?"+":"-"}{fmt(opForm.montant)} TND</p>
            </div>
          )}
        </div>
        <div className="flex justify-end gap-3 mt-5 pt-4 border-t border-gray-100 dark:border-gray-800">
          <button onClick={()=>setOpOpen(false)} className="btn-secondary">Annuler</button>
          <button onClick={saveOp} disabled={saving||!catInput.trim()||!opForm.montant||parseFloat(opForm.montant)<=0} className="btn-primary min-w-[140px]">
            {saving?"Enregistrement...":editOp?"Modifier":"Enregistrer"}
          </button>
        </div>
      </Modal>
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
    print("="*65)
    print(f"  {ok} fichiers écrits,  {fail} erreurs")
    print("="*65)
    print()
    print("ÉTAPES:")
    print("  1. Adminer → stcrm2 → mega_update_migration.sql")
    print("  2. pip install apscheduler")
    print("  3. python -m uvicorn main:app --reload --port 8800")
    print("  4. npm run dev")
    print()
    print("PERMISSIONS:")
    print("  - La migration met permissions=ALL pour les admins existants")
    print("  - Pour les autres users: Admin → Utilisateurs → modifier perms")
    print()
    print("PRODUITS SÉRIALISÉS:")
    print("  - Dans Inventaire, cocher 'Sérialisé' lors de la création")
    print("  - Type 'Kit' = plage numérique (kit_debut → kit_fin)")
    print("  - Type 'S/N' = liste IMEI/numéros individuels")

if __name__ == "__main__":
    write()