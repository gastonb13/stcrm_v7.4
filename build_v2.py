import os

def write(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content.strip())
    print(f"OK: {path}")

# ─────────────────────────────────────────────────────────
# BACKEND
# ─────────────────────────────────────────────────────────

write("backend/app/models/user.py", '''
from sqlalchemy import Column, Integer, String, Boolean, DateTime, JSON
from sqlalchemy.sql import func
from app.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(100), nullable=False)
    email = Column(String(100), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    is_admin = Column(Boolean, default=False)
    is_commercial = Column(Boolean, default=False)
    permissions = Column(JSON, default={
        "clients": False,
        "inventaire": False,
        "factures": False,
        "paiements": False,
        "tickets": False,
        "documents": False,
        "transactions": False,
        "transferts": False,
    })
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
''')

write("backend/app/schemas/user.py", '''
from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime


class Permissions(BaseModel):
    clients: bool = False
    inventaire: bool = False
    factures: bool = False
    paiements: bool = False
    tickets: bool = False
    documents: bool = False
    transactions: bool = False
    transferts: bool = False


class UserCreate(BaseModel):
    full_name: str
    email: EmailStr
    password: str
    is_admin: bool = False
    is_commercial: bool = False
    permissions: Permissions = Permissions()


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    email: Optional[EmailStr] = None
    password: Optional[str] = None
    is_active: Optional[bool] = None
    is_admin: Optional[bool] = None
    is_commercial: Optional[bool] = None
    permissions: Optional[Permissions] = None


class UserResponse(BaseModel):
    id: int
    full_name: str
    email: str
    is_active: bool
    is_admin: bool
    is_commercial: bool
    permissions: dict
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class TokenData(BaseModel):
    email: Optional[str] = None


class Token(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse
''')

write("backend/app/models/inventory.py", '''
from sqlalchemy import Column, Integer, String, Text, Float, DateTime, Enum, ForeignKey, Date
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
import enum


class SerieStatut(str, enum.Enum):
    disponible = "disponible"
    transfere = "transfere"
    injecte = "injecte"


class TransfertStatut(str, enum.Enum):
    en_attente = "en_attente"
    confirme = "confirme"
    annule = "annule"


class TransfertSens(str, enum.Enum):
    entrepot_commercial = "entrepot_commercial"
    commercial_pos = "commercial_pos"


class Categorie(Base):
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True, index=True)
    nom = Column(String(100), nullable=False, unique=True)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    produits = relationship("Produit", back_populates="categorie")


class Produit(Base):
    __tablename__ = "produits"

    id = Column(Integer, primary_key=True, index=True)
    nom = Column(String(150), nullable=False)
    description = Column(Text, nullable=True)
    reference = Column(String(100), nullable=True, unique=True)
    code_barres = Column(String(100), nullable=True)
    fournisseur = Column(String(150), nullable=True)
    unite = Column(String(50), nullable=True, default="piece")
    emplacement = Column(String(100), nullable=True)
    prix_achat = Column(Float, nullable=True)
    prix_unitaire = Column(Float, nullable=True)
    prix_vente = Column(Float, nullable=True)
    stock_minimum = Column(Integer, nullable=True, default=0)
    categorie_id = Column(Integer, ForeignKey("categories.id"), nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    categorie = relationship("Categorie", back_populates="produits")
    lots = relationship("Lot", back_populates="produit", cascade="all, delete-orphan")


class Lot(Base):
    __tablename__ = "lots"

    id = Column(Integer, primary_key=True, index=True)
    produit_id = Column(Integer, ForeignKey("produits.id"), nullable=False)
    kit_debut = Column(String(50), nullable=False)
    kit_fin = Column(String(50), nullable=False)
    quantite = Column(Integer, nullable=False)
    date_lot = Column(Date, nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    produit = relationship("Produit", back_populates="lots")
    series = relationship("Serie", back_populates="lot", cascade="all, delete-orphan")


class Serie(Base):
    __tablename__ = "series"

    id = Column(Integer, primary_key=True, index=True)
    lot_id = Column(Integer, ForeignKey("lots.id"), nullable=False)
    produit_id = Column(Integer, ForeignKey("produits.id"), nullable=False)
    numero = Column(String(50), nullable=False, index=True)
    statut = Column(Enum(SerieStatut), default=SerieStatut.disponible, nullable=False)

    client_id = Column(Integer, ForeignKey("clients.id"), nullable=True)
    commercial_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    destination_injection = Column(String(200), nullable=True)
    date_transfert = Column(Date, nullable=True)
    date_injection = Column(Date, nullable=True)
    notes = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    lot = relationship("Lot", back_populates="series")
    produit = relationship("Produit")
    client = relationship("Client")
    commercial = relationship("User")


class Transfert(Base):
    __tablename__ = "transferts"

    id = Column(Integer, primary_key=True, index=True)
    numero = Column(String(50), unique=True, nullable=False, index=True)
    sens = Column(Enum(TransfertSens), nullable=False)
    statut = Column(Enum(TransfertStatut), default=TransfertStatut.en_attente, nullable=False)

    produit_id = Column(Integer, ForeignKey("produits.id"), nullable=False)
    lot_id = Column(Integer, ForeignKey("lots.id"), nullable=True)

    expediteur_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    destinataire_commercial_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    destinataire_client_id = Column(Integer, ForeignKey("clients.id"), nullable=True)

    quantite = Column(Integer, nullable=False)
    date_transfert = Column(Date, nullable=False)
    notes = Column(Text, nullable=True)

    series = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    produit = relationship("Produit")
    lot = relationship("Lot")
    expediteur = relationship("User", foreign_keys=[expediteur_id])
    destinataire_commercial = relationship("User", foreign_keys=[destinataire_commercial_id])
    destinataire_client = relationship("Client", foreign_keys=[destinataire_client_id])
''')

write("backend/app/schemas/inventory.py", '''
from pydantic import BaseModel, model_validator
from typing import Optional, List
from datetime import date, datetime
from enum import Enum


class SerieStatut(str, Enum):
    disponible = "disponible"
    transfere = "transfere"
    injecte = "injecte"


class TransfertStatut(str, Enum):
    en_attente = "en_attente"
    confirme = "confirme"
    annule = "annule"


class TransfertSens(str, Enum):
    entrepot_commercial = "entrepot_commercial"
    commercial_pos = "commercial_pos"


class CategorieCreate(BaseModel):
    nom: str
    description: Optional[str] = None


class CategorieResponse(BaseModel):
    id: int
    nom: str
    description: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class ProduitCreate(BaseModel):
    nom: str
    description: Optional[str] = None
    reference: Optional[str] = None
    code_barres: Optional[str] = None
    fournisseur: Optional[str] = None
    unite: Optional[str] = "piece"
    emplacement: Optional[str] = None
    prix_achat: Optional[float] = None
    prix_unitaire: Optional[float] = None
    prix_vente: Optional[float] = None
    stock_minimum: Optional[int] = 0
    categorie_id: Optional[int] = None
    notes: Optional[str] = None


class ProduitUpdate(BaseModel):
    nom: Optional[str] = None
    description: Optional[str] = None
    reference: Optional[str] = None
    code_barres: Optional[str] = None
    fournisseur: Optional[str] = None
    unite: Optional[str] = None
    emplacement: Optional[str] = None
    prix_achat: Optional[float] = None
    prix_unitaire: Optional[float] = None
    prix_vente: Optional[float] = None
    stock_minimum: Optional[int] = None
    categorie_id: Optional[int] = None
    notes: Optional[str] = None


class ProduitResponse(BaseModel):
    id: int
    nom: str
    description: Optional[str] = None
    reference: Optional[str] = None
    code_barres: Optional[str] = None
    fournisseur: Optional[str] = None
    unite: Optional[str] = None
    emplacement: Optional[str] = None
    prix_achat: Optional[float] = None
    prix_unitaire: Optional[float] = None
    prix_vente: Optional[float] = None
    stock_minimum: Optional[int] = None
    categorie_id: Optional[int] = None
    notes: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class ProduitListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    results: List[ProduitResponse]


class LotCreate(BaseModel):
    produit_id: int
    kit_debut: str
    kit_fin: str
    date_lot: Optional[date] = None
    notes: Optional[str] = None

    @model_validator(mode="after")
    def validate_kits(self):
        try:
            debut = int(self.kit_debut)
            fin = int(self.kit_fin)
            if fin < debut:
                raise ValueError("kit_fin doit etre superieur ou egal a kit_debut")
            if (fin - debut + 1) > 100000:
                raise ValueError("Lot trop grand, maximum 100 000 series par lot")
        except ValueError as e:
            raise ValueError(str(e))
        return self


class SerieResponse(BaseModel):
    id: int
    numero: str
    statut: SerieStatut
    client_id: Optional[int] = None
    commercial_id: Optional[int] = None
    destination_injection: Optional[str] = None
    date_transfert: Optional[date] = None
    date_injection: Optional[date] = None
    notes: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class LotResponse(BaseModel):
    id: int
    produit_id: int
    kit_debut: str
    kit_fin: str
    quantite: int
    date_lot: Optional[date] = None
    notes: Optional[str] = None
    created_at: datetime
    series: List[SerieResponse] = []

    class Config:
        from_attributes = True


class LotSummaryResponse(BaseModel):
    id: int
    produit_id: int
    kit_debut: str
    kit_fin: str
    quantite: int
    date_lot: Optional[date] = None
    notes: Optional[str] = None
    created_at: datetime
    total_disponible: int
    total_transfere: int
    total_injecte: int

    class Config:
        from_attributes = True


class SerieUpdate(BaseModel):
    statut: Optional[SerieStatut] = None
    client_id: Optional[int] = None
    commercial_id: Optional[int] = None
    destination_injection: Optional[str] = None
    date_transfert: Optional[date] = None
    date_injection: Optional[date] = None
    notes: Optional[str] = None


class SerieListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    results: List[SerieResponse]


class TransfertCreate(BaseModel):
    sens: TransfertSens
    produit_id: int
    lot_id: Optional[int] = None
    destinataire_commercial_id: Optional[int] = None
    destinataire_client_id: Optional[int] = None
    quantite: int
    date_transfert: date
    notes: Optional[str] = None
    numeros_series: Optional[List[str]] = None


class TransfertResponse(BaseModel):
    id: int
    numero: str
    sens: TransfertSens
    statut: TransfertStatut
    produit_id: int
    lot_id: Optional[int] = None
    expediteur_id: int
    destinataire_commercial_id: Optional[int] = None
    destinataire_client_id: Optional[int] = None
    quantite: int
    date_transfert: date
    notes: Optional[str] = None
    series: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class TransfertListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    results: List[TransfertResponse]
''')

write("backend/app/utils/auth.py", '''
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

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Token invalide ou expire",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    user = db.query(User).filter(User.email == email).first()
    if user is None:
        raise credentials_exception
    if not user.is_active:
        raise HTTPException(status_code=400, detail="Utilisateur inactif")
    return user


def get_current_admin(current_user: User = Depends(get_current_user)) -> User:
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Acces admin requis")
    return current_user


def get_current_admin_or_commercial(current_user: User = Depends(get_current_user)) -> User:
    if current_user.is_admin:
        return current_user
    if current_user.is_commercial:
        return current_user
    perms = current_user.permissions or {}
    if perms.get("transferts", False):
        return current_user
    raise HTTPException(status_code=403, detail="Acces non autorise. Role Admin ou Commercial requis.")


def require_permission(module: str):
    def checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.is_admin:
            return current_user
        perms = current_user.permissions or {}
        if not perms.get(module, False):
            raise HTTPException(
                status_code=403,
                detail=f"Acces au module {module} non autorise"
            )
        return current_user
    return checker
''')

write("backend/app/routes/inventory.py", '''
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional, List
from datetime import date
import json
from app.database import get_db
from app.models.inventory import Categorie, Produit, Lot, Serie, SerieStatut, Transfert, TransfertStatut, TransfertSens
from app.models.user import User
from app.schemas.inventory import (
    CategorieCreate, CategorieResponse,
    ProduitCreate, ProduitUpdate, ProduitResponse, ProduitListResponse,
    LotCreate, LotResponse, LotSummaryResponse,
    SerieUpdate, SerieResponse, SerieListResponse,
    TransfertCreate, TransfertResponse, TransfertListResponse,
)
from app.utils.auth import get_current_user, get_current_admin_or_commercial

router = APIRouter(prefix="/inventaire", tags=["Inventaire"])


def gen_numero_transfert(db: Session) -> str:
    from datetime import date
    annee = date.today().year
    count = db.query(Transfert).filter(Transfert.numero.like(f"TRF-{annee}-%")).count()
    return f"TRF-{annee}-{str(count + 1).zfill(4)}"


# ─── CATEGORIES ──────────────────────────────────────────

@router.post("/categories", response_model=CategorieResponse)
def create_categorie(cat_in: CategorieCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    existing = db.query(Categorie).filter(Categorie.nom == cat_in.nom).first()
    if existing:
        raise HTTPException(status_code=400, detail="Categorie deja existante")
    cat = Categorie(**cat_in.model_dump())
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return cat


@router.get("/categories", response_model=list[CategorieResponse])
def get_categories(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(Categorie).all()


@router.delete("/categories/{cat_id}")
def delete_categorie(cat_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    cat = db.query(Categorie).filter(Categorie.id == cat_id).first()
    if not cat:
        raise HTTPException(status_code=404, detail="Categorie introuvable")
    db.delete(cat)
    db.commit()
    return {"message": "Categorie supprimee"}


# ─── PRODUITS ────────────────────────────────────────────

@router.post("/produits", response_model=ProduitResponse)
def create_produit(produit_in: ProduitCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if produit_in.reference:
        existing = db.query(Produit).filter(Produit.reference == produit_in.reference).first()
        if existing:
            raise HTTPException(status_code=400, detail="Reference deja utilisee")
    produit = Produit(**produit_in.model_dump())
    db.add(produit)
    db.commit()
    db.refresh(produit)
    return produit


@router.get("/produits", response_model=ProduitListResponse)
def get_produits(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: Optional[str] = Query(None),
    categorie_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Produit)
    if search:
        query = query.filter(
            Produit.nom.ilike(f"%{search}%") |
            Produit.reference.ilike(f"%{search}%") |
            Produit.code_barres.ilike(f"%{search}%") |
            Produit.fournisseur.ilike(f"%{search}%")
        )
    if categorie_id:
        query = query.filter(Produit.categorie_id == categorie_id)
    total = query.count()
    produits = query.offset((page - 1) * page_size).limit(page_size).all()
    return {"total": total, "page": page, "page_size": page_size, "results": produits}


@router.get("/produits/{produit_id}", response_model=ProduitResponse)
def get_produit(produit_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    produit = db.query(Produit).filter(Produit.id == produit_id).first()
    if not produit:
        raise HTTPException(status_code=404, detail="Produit introuvable")
    return produit


@router.put("/produits/{produit_id}", response_model=ProduitResponse)
def update_produit(produit_id: int, produit_in: ProduitUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    produit = db.query(Produit).filter(Produit.id == produit_id).first()
    if not produit:
        raise HTTPException(status_code=404, detail="Produit introuvable")
    for key, value in produit_in.model_dump(exclude_unset=True).items():
        setattr(produit, key, value)
    db.commit()
    db.refresh(produit)
    return produit


@router.delete("/produits/{produit_id}")
def delete_produit(produit_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    produit = db.query(Produit).filter(Produit.id == produit_id).first()
    if not produit:
        raise HTTPException(status_code=404, detail="Produit introuvable")
    db.delete(produit)
    db.commit()
    return {"message": "Produit supprime"}


# ─── LOTS ────────────────────────────────────────────────

@router.post("/lots", response_model=LotSummaryResponse)
def create_lot(lot_in: LotCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    produit = db.query(Produit).filter(Produit.id == lot_in.produit_id).first()
    if not produit:
        raise HTTPException(status_code=404, detail="Produit introuvable")

    debut = int(lot_in.kit_debut)
    fin = int(lot_in.kit_fin)
    quantite = (fin - debut) + 1
    pad = len(lot_in.kit_fin)

    lot = Lot(produit_id=lot_in.produit_id, kit_debut=lot_in.kit_debut, kit_fin=lot_in.kit_fin, quantite=quantite, date_lot=lot_in.date_lot, notes=lot_in.notes)
    db.add(lot)
    db.flush()

    series = [Serie(lot_id=lot.id, produit_id=lot_in.produit_id, numero=str(i).zfill(pad), statut=SerieStatut.disponible) for i in range(debut, fin + 1)]
    db.bulk_save_objects(series)
    db.commit()
    db.refresh(lot)

    return {**lot.__dict__, "total_disponible": quantite, "total_transfere": 0, "total_injecte": 0}


@router.get("/lots", response_model=list[LotSummaryResponse])
def get_lots(produit_id: Optional[int] = Query(None), db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    query = db.query(Lot)
    if produit_id:
        query = query.filter(Lot.produit_id == produit_id)
    lots = query.all()
    result = []
    for lot in lots:
        series = lot.series
        result.append({
            **lot.__dict__,
            "total_disponible": sum(1 for s in series if s.statut == SerieStatut.disponible),
            "total_transfere": sum(1 for s in series if s.statut == SerieStatut.transfere),
            "total_injecte": sum(1 for s in series if s.statut == SerieStatut.injecte),
        })
    return result


@router.get("/lots/{lot_id}", response_model=LotResponse)
def get_lot_detail(lot_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    lot = db.query(Lot).filter(Lot.id == lot_id).first()
    if not lot:
        raise HTTPException(status_code=404, detail="Lot introuvable")
    return lot


@router.delete("/lots/{lot_id}")
def delete_lot(lot_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    lot = db.query(Lot).filter(Lot.id == lot_id).first()
    if not lot:
        raise HTTPException(status_code=404, detail="Lot introuvable")
    db.delete(lot)
    db.commit()
    return {"message": "Lot et toutes ses series supprimes"}


# ─── SERIES ──────────────────────────────────────────────

@router.get("/series", response_model=SerieListResponse)
def get_series(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    search: Optional[str] = Query(None),
    lot_id: Optional[int] = Query(None),
    produit_id: Optional[int] = Query(None),
    statut: Optional[SerieStatut] = Query(None),
    commercial_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Serie)
    if search:
        query = query.filter(Serie.numero.ilike(f"%{search}%"))
    if lot_id:
        query = query.filter(Serie.lot_id == lot_id)
    if produit_id:
        query = query.filter(Serie.produit_id == produit_id)
    if statut:
        query = query.filter(Serie.statut == statut)
    if commercial_id:
        query = query.filter(Serie.commercial_id == commercial_id)
    total = query.count()
    series = query.offset((page - 1) * page_size).limit(page_size).all()
    return {"total": total, "page": page, "page_size": page_size, "results": series}


@router.get("/series/{serie_id}", response_model=SerieResponse)
def get_serie(serie_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    serie = db.query(Serie).filter(Serie.id == serie_id).first()
    if not serie:
        raise HTTPException(status_code=404, detail="Serie introuvable")
    return serie


@router.put("/series/{serie_id}", response_model=SerieResponse)
def update_serie(serie_id: int, serie_in: SerieUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    serie = db.query(Serie).filter(Serie.id == serie_id).first()
    if not serie:
        raise HTTPException(status_code=404, detail="Serie introuvable")
    for key, value in serie_in.model_dump(exclude_unset=True).items():
        setattr(serie, key, value)
    db.commit()
    db.refresh(serie)
    return serie


@router.get("/series/search/{numero}", response_model=SerieResponse)
def search_serie_by_numero(numero: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    serie = db.query(Serie).filter(Serie.numero == numero).first()
    if not serie:
        raise HTTPException(status_code=404, detail="Serie introuvable")
    return serie


# ─── TRANSFERTS ──────────────────────────────────────────

@router.post("/transferts", response_model=TransfertResponse)
def create_transfert(
    t_in: TransfertCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_or_commercial),
):
    if t_in.sens == TransfertSens.entrepot_commercial:
        if not current_user.is_admin:
            raise HTTPException(status_code=403, detail="Seul un Admin peut transferer depuis l entrepot principal")
        if not t_in.destinataire_commercial_id:
            raise HTTPException(status_code=400, detail="Destinataire commercial requis")
    elif t_in.sens == TransfertSens.commercial_pos:
        if not t_in.destinataire_client_id:
            raise HTTPException(status_code=400, detail="Destinataire POS (client) requis")

    produit = db.query(Produit).filter(Produit.id == t_in.produit_id).first()
    if not produit:
        raise HTTPException(status_code=404, detail="Produit introuvable")

    numero = gen_numero_transfert(db)

    series_list = []
    if t_in.numeros_series:
        for num in t_in.numeros_series:
            serie = db.query(Serie).filter(Serie.numero == num, Serie.produit_id == t_in.produit_id).first()
            if not serie:
                raise HTTPException(status_code=404, detail=f"Serie {num} introuvable")
            if t_in.sens == TransfertSens.entrepot_commercial and serie.statut != SerieStatut.disponible:
                raise HTTPException(status_code=400, detail=f"Serie {num} n est pas disponible")
            if t_in.sens == TransfertSens.commercial_pos and serie.statut != SerieStatut.transfere:
                raise HTTPException(status_code=400, detail=f"Serie {num} n est pas chez le commercial")
            series_list.append(serie)

        for serie in series_list:
            if t_in.sens == TransfertSens.entrepot_commercial:
                serie.statut = SerieStatut.transfere
                serie.commercial_id = t_in.destinataire_commercial_id
                serie.date_transfert = t_in.date_transfert
            elif t_in.sens == TransfertSens.commercial_pos:
                serie.statut = SerieStatut.injecte
                serie.client_id = t_in.destinataire_client_id
                serie.destination_injection = f"POS Client #{t_in.destinataire_client_id}"
                serie.date_injection = t_in.date_transfert

    transfert = Transfert(
        numero=numero,
        sens=t_in.sens,
        statut=TransfertStatut.confirme,
        produit_id=t_in.produit_id,
        lot_id=t_in.lot_id,
        expediteur_id=current_user.id,
        destinataire_commercial_id=t_in.destinataire_commercial_id,
        destinataire_client_id=t_in.destinataire_client_id,
        quantite=t_in.quantite,
        date_transfert=t_in.date_transfert,
        notes=t_in.notes,
        series=json.dumps(t_in.numeros_series) if t_in.numeros_series else None,
    )
    db.add(transfert)
    db.commit()
    db.refresh(transfert)
    return transfert


@router.get("/transferts", response_model=TransfertListResponse)
def get_transferts(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    sens: Optional[TransfertSens] = Query(None),
    statut: Optional[TransfertStatut] = Query(None),
    produit_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Transfert)
    if not current_user.is_admin:
        if current_user.is_commercial:
            query = query.filter(
                (Transfert.expediteur_id == current_user.id) |
                (Transfert.destinataire_commercial_id == current_user.id)
            )
    if sens:
        query = query.filter(Transfert.sens == sens)
    if statut:
        query = query.filter(Transfert.statut == statut)
    if produit_id:
        query = query.filter(Transfert.produit_id == produit_id)
    total = query.count()
    transferts = query.order_by(Transfert.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return {"total": total, "page": page, "page_size": page_size, "results": transferts}


@router.get("/transferts/{transfert_id}", response_model=TransfertResponse)
def get_transfert(transfert_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    t = db.query(Transfert).filter(Transfert.id == transfert_id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Transfert introuvable")
    return t


@router.get("/commerciaux")
def get_commerciaux(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    users = db.query(User).filter(
        (User.is_commercial == True) | (User.is_admin == True),
        User.is_active == True
    ).all()
    return [{"id": u.id, "full_name": u.full_name, "email": u.email, "is_admin": u.is_admin} for u in users]
''')

write("backend/app/routes/admin.py", '''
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
''')

write("backend/app/routes/auth.py", '''
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.schemas.user import UserCreate, UserResponse, Token
from app.utils.auth import hash_password, verify_password, create_access_token, get_current_user

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/register", response_model=UserResponse)
def register(user_in: UserCreate, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == user_in.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email deja utilise")
    user = User(
        full_name=user_in.full_name,
        email=user_in.email,
        hashed_password=hash_password(user_in.password),
        is_admin=user_in.is_admin,
        is_commercial=user_in.is_commercial,
        permissions=user_in.permissions.model_dump() if user_in.permissions else {},
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Email ou mot de passe incorrect")
    token = create_access_token(data={"sub": user.email})
    return {"access_token": token, "token_type": "bearer", "user": user}


@router.get("/me", response_model=UserResponse)
def me(current_user: User = Depends(get_current_user)):
    return current_user
''')

write("backend/main.py", '''
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.config import settings
from app.database import Base, engine
from app.routes.auth import router as auth_router
from app.routes.client import router as client_router
from app.routes.inventory import router as inventory_router
from app.routes.invoice import router as invoice_router
from app.routes.ticket import router as ticket_router
from app.routes.document import router as document_router
from app.routes.transaction import router as transaction_router
from app.routes.overview import router as overview_router
from app.routes.admin import router as admin_router
from app.routes.settings import router as settings_router

Base.metadata.create_all(bind=engine)

app = FastAPI(title="STCRM API", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")

app.include_router(auth_router)
app.include_router(admin_router)
app.include_router(settings_router)
app.include_router(client_router)
app.include_router(overview_router)
app.include_router(inventory_router)
app.include_router(invoice_router)
app.include_router(ticket_router)
app.include_router(document_router)
app.include_router(transaction_router)


@app.get("/")
def root():
    return {"message": "STCRM API v2.0 running"}
''')

# ─────────────────────────────────────────────────────────
# FRONTEND
# ─────────────────────────────────────────────────────────

write("frontend/src/components/ui/DetailModal.jsx", '''
import Modal from "./Modal"
import Badge from "./Badge"
import { formatDate, formatDateTime, formatMoney, getStatutBadge, getStatutLabel } from "../../utils/helpers"

export default function DetailModal({ isOpen, onClose, type, data, onAction }) {
  if (!data) return null

  const Row = ({ label, value, className = "" }) => (
    <div className="flex justify-between items-start py-2 border-b border-gray-100 dark:border-gray-800 last:border-0">
      <span className="text-sm text-gray-500 dark:text-gray-400 flex-shrink-0 mr-4">{label}</span>
      <span className={"text-sm font-medium text-gray-900 dark:text-white text-right " + className}>{value || "—"}</span>
    </div>
  )

  const titles = {
    facture: "Facture / Devis",
    transaction: "Detail transaction",
    ticket: "Detail ticket",
    paiement: "Detail paiement",
    transfert: "Detail transfert",
    serie: "Detail serie",
  }

  return (
    <Modal isOpen={isOpen} onClose={onClose} title={titles[type] || "Detail"} size="lg">
      <div className="space-y-4">

        {type === "facture" && (
          <>
            <div className="flex items-center gap-3 p-4 bg-gray-50 dark:bg-gray-800 rounded-xl">
              <div className="flex-1">
                <p className="text-xl font-bold text-gray-900 dark:text-white">{data.numero}</p>
                <div className="flex gap-2 mt-1">
                  <Badge statut={data.statut} variant={getStatutBadge(data.statut)} />
                  <Badge statut={data.type} variant="gray" />
                </div>
              </div>
              <div className="text-right">
                <p className="text-2xl font-bold text-blue-600">{formatMoney(data.total_ttc)}</p>
                {data.solde_restant > 0 && <p className="text-sm text-yellow-600">Reste: {formatMoney(data.solde_restant)}</p>}
              </div>
            </div>
            <div className="grid grid-cols-2 gap-1">
              <Row label="Date emission" value={formatDate(data.date_emission)} />
              <Row label="Date echeance" value={formatDate(data.date_echeance)} />
              <Row label="Sous-total HT" value={formatMoney(data.sous_total)} />
              <Row label={"TVA " + data.tva_taux + "%"} value={formatMoney(data.tva)} />
              <Row label="Total TTC" value={formatMoney(data.total_ttc)} className="text-blue-600 font-bold" />
              <Row label="Total paye" value={formatMoney(data.total_paye)} className="text-green-600" />
            </div>
            {data.lignes && data.lignes.length > 0 && (
              <div>
                <p className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">Lignes ({data.lignes.length})</p>
                <div className="space-y-1">
                  {data.lignes.map((l, i) => (
                    <div key={i} className="flex justify-between items-center p-2 bg-gray-50 dark:bg-gray-800 rounded-lg text-sm">
                      <span className="text-gray-700 dark:text-gray-300 flex-1">{l.designation}</span>
                      <span className="text-gray-500 mx-3">x{l.quantite}</span>
                      <span className="font-medium">{formatMoney(l.total)}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}
            {data.notes && <div className="p-3 bg-yellow-50 dark:bg-yellow-900/20 rounded-lg"><p className="text-sm text-yellow-700 dark:text-yellow-300 italic">{data.notes}</p></div>}
            <div className="flex gap-2 pt-2">
              {onAction && (
                <>
                  <button onClick={() => onAction("view_pdf", data)} className="btn-secondary flex-1 text-sm">Apercu PDF</button>
                  <button onClick={() => onAction("print", data)} className="btn-secondary flex-1 text-sm">Imprimer</button>
                  <button onClick={() => onAction("download", data)} className="btn-primary flex-1 text-sm">Telecharger</button>
                </>
              )}
            </div>
          </>
        )}

        {type === "transaction" && (
          <>
            <div className="flex items-center gap-3 p-4 bg-gray-50 dark:bg-gray-800 rounded-xl">
              <div className="w-12 h-12 rounded-xl bg-blue-100 dark:bg-blue-900/30 flex items-center justify-center text-xl">
                {data.type?.includes("paiement") ? "💰" : data.type?.includes("facture") ? "🧾" : data.type?.includes("ticket") ? "🎫" : "📋"}
              </div>
              <div className="flex-1">
                <Badge statut={data.type} variant="info" label={getStatutLabel(data.type)} />
                <p className="text-sm text-gray-600 dark:text-gray-400 mt-1">{data.description}</p>
              </div>
              {data.montant && <p className="text-xl font-bold text-green-600">{formatMoney(data.montant)}</p>}
            </div>
            <div>
              <Row label="Date" value={formatDateTime(data.created_at)} />
              <Row label="Reference" value={data.reference_type ? data.reference_type + " #" + data.reference_id : null} />
              <Row label="Utilisateur" value={data.user_id ? "Utilisateur #" + data.user_id : "Systeme"} />
            </div>
          </>
        )}

        {type === "ticket" && (
          <>
            <div className="p-4 bg-gray-50 dark:bg-gray-800 rounded-xl">
              <p className="text-xs text-gray-400 mb-1">{data.numero}</p>
              <p className="text-lg font-bold text-gray-900 dark:text-white">{data.titre}</p>
              <div className="flex gap-2 mt-2">
                <Badge statut={data.statut} variant={getStatutBadge(data.statut)} />
                <Badge statut={data.priorite} variant={data.priorite === "urgente" ? "danger" : data.priorite === "haute" ? "warning" : "gray"} />
              </div>
            </div>
            <div>
              <Row label="Date ouverture" value={formatDate(data.date_ouverture)} />
              <Row label="Date resolution" value={formatDate(data.date_resolution)} />
            </div>
            {data.description && (
              <div className="p-3 bg-gray-50 dark:bg-gray-800 rounded-xl">
                <p className="text-xs text-gray-400 mb-1">Description</p>
                <p className="text-sm text-gray-700 dark:text-gray-300 whitespace-pre-wrap">{data.description}</p>
              </div>
            )}
            {data.commentaires && data.commentaires.length > 0 && (
              <div>
                <p className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">Commentaires ({data.commentaires.length})</p>
                <div className="space-y-2 max-h-40 overflow-y-auto">
                  {data.commentaires.map((c) => (
                    <div key={c.id} className="p-2 bg-gray-50 dark:bg-gray-800 rounded-lg">
                      <p className="text-xs text-gray-400">{formatDateTime(c.created_at)}</p>
                      <p className="text-sm text-gray-700 dark:text-gray-300">{c.contenu}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </>
        )}

        {type === "paiement" && (
          <>
            <div className="flex items-center gap-3 p-4 bg-green-50 dark:bg-green-900/20 rounded-xl">
              <div className="text-3xl">💰</div>
              <div className="flex-1">
                <p className="text-xl font-bold text-green-700 dark:text-green-300">{formatMoney(data.montant)}</p>
                <p className="text-sm text-green-600 dark:text-green-400">{data.numero}</p>
              </div>
              <Badge statut={data.mode} variant="info" />
            </div>
            <div>
              <Row label="Date paiement" value={formatDate(data.date_paiement)} />
              <Row label="Reference" value={data.reference} />
              <Row label="Facture" value={data.invoice_id ? "Facture #" + data.invoice_id : null} />
              <Row label="Notes" value={data.notes} />
            </div>
          </>
        )}

        {type === "transfert" && (
          <>
            <div className="flex items-center gap-3 p-4 bg-blue-50 dark:bg-blue-900/20 rounded-xl">
              <div className="text-3xl">🔄</div>
              <div className="flex-1">
                <p className="font-bold text-gray-900 dark:text-white">{data.numero}</p>
                <Badge statut={data.sens} variant="info" label={data.sens === "entrepot_commercial" ? "Entrepot → Commercial" : "Commercial → POS"} />
              </div>
              <div className="text-right">
                <p className="text-2xl font-bold text-blue-600">{data.quantite}</p>
                <p className="text-xs text-gray-400">series</p>
              </div>
            </div>
            <div>
              <Row label="Date transfert" value={formatDate(data.date_transfert)} />
              <Row label="Expediteur" value={"Utilisateur #" + data.expediteur_id} />
              {data.destinataire_commercial_id && <Row label="Commercial" value={"Commercial #" + data.destinataire_commercial_id} />}
              {data.destinataire_client_id && <Row label="POS Client" value={"Client #" + data.destinataire_client_id} />}
              <Row label="Statut" value={getStatutLabel(data.statut)} />
              <Row label="Notes" value={data.notes} />
            </div>
            {data.series && (
              <div>
                <p className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">Series transferees</p>
                <div className="flex flex-wrap gap-1 max-h-32 overflow-y-auto">
                  {JSON.parse(data.series).map((s, i) => (
                    <code key={i} className="text-xs bg-gray-100 dark:bg-gray-800 px-2 py-1 rounded">{s}</code>
                  ))}
                </div>
              </div>
            )}
          </>
        )}

        {type === "serie" && (
          <>
            <div className="flex items-center gap-3 p-4 bg-gray-50 dark:bg-gray-800 rounded-xl">
              <code className="text-2xl font-bold text-gray-900 dark:text-white">{data.numero}</code>
              <Badge statut={data.statut} variant={getStatutBadge(data.statut)} />
            </div>
            <div>
              <Row label="Statut" value={getStatutLabel(data.statut)} />
              <Row label="Date transfert" value={formatDate(data.date_transfert)} />
              <Row label="Date injection" value={formatDate(data.date_injection)} />
              <Row label="Destination" value={data.destination_injection} />
              <Row label="Notes" value={data.notes} />
            </div>
          </>
        )}

      </div>
    </Modal>
  )
}
''')

write("frontend/src/pages/inventory/InventoryList.jsx", '''
import { useEffect, useState, useCallback } from "react"
import API from "../../api"
import SearchBar from "../../components/ui/SearchBar"
import Pagination from "../../components/ui/Pagination"
import Badge from "../../components/ui/Badge"
import Modal from "../../components/ui/Modal"
import DetailModal from "../../components/ui/DetailModal"
import { formatDate, getStatutBadge } from "../../utils/helpers"
import { sidebarEvents } from "../../components/layout/Sidebar"
import useAuthStore from "../../store/authStore"

export default function InventoryList() {
  const { user } = useAuthStore()
  const canTransfer = user?.is_admin || user?.is_commercial || user?.permissions?.transferts
  const [tab, setTab] = useState("produits")
  const [produits, setProduits] = useState([])
  const [lots, setLots] = useState([])
  const [series, setSeries] = useState([])
  const [transferts, setTransferts] = useState([])
  const [categories, setCategories] = useState([])
  const [commerciaux, setCommerciaux] = useState([])
  const [clients, setClients] = useState([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState("")
  const [loading, setLoading] = useState(true)
  const [modalOpen, setModalOpen] = useState(false)
  const [modalType, setModalType] = useState("")
  const [saving, setSaving] = useState(false)
  const [detailModal, setDetailModal] = useState(false)
  const [detailData, setDetailData] = useState(null)
  const [detailType, setDetailType] = useState("")
  const [editProduit, setEditProduit] = useState(null)

  const [produitForm, setProduitForm] = useState({
    nom: "", description: "", reference: "", code_barres: "", fournisseur: "",
    unite: "piece", emplacement: "", prix_achat: "", prix_unitaire: "",
    prix_vente: "", stock_minimum: 0, categorie_id: "", notes: ""
  })
  const [lotForm, setLotForm] = useState({ produit_id: "", kit_debut: "", kit_fin: "", date_lot: "", notes: "" })
  const [categorieForm, setCategorieForm] = useState({ nom: "", description: "" })
  const [transfertForm, setTransfertForm] = useState({
    sens: "entrepot_commercial", produit_id: "", lot_id: "",
    destinataire_commercial_id: "", destinataire_client_id: "",
    quantite: 1, date_transfert: new Date().toISOString().split("T")[0],
    notes: "", numeros_series: ""
  })

  const fetchData = useCallback(async () => {
    setLoading(true)
    try {
      const { data: cats } = await API.get("/inventaire/categories")
      setCategories(cats)
      if (tab === "produits") {
        const params = { page, page_size: 20 }
        if (search) params.search = search
        const { data } = await API.get("/inventaire/produits", { params })
        setProduits(data.results); setTotal(data.total)
      } else if (tab === "lots") {
        const { data } = await API.get("/inventaire/lots")
        setLots(data); setTotal(data.length)
      } else if (tab === "series") {
        const params = { page, page_size: 50 }
        if (search) params.search = search
        const { data } = await API.get("/inventaire/series", { params })
        setSeries(data.results); setTotal(data.total)
      } else if (tab === "transferts") {
        const { data } = await API.get("/inventaire/transferts", { params: { page, page_size: 20 } })
        setTransferts(data.results); setTotal(data.total)
      }
    } finally { setLoading(false) }
  }, [tab, page, search])

  useEffect(() => { fetchData() }, [fetchData])
  useEffect(() => { setPage(1) }, [tab, search])
  useEffect(() => {
    API.get("/inventaire/commerciaux").then(({ data }) => setCommerciaux(data)).catch(() => {})
    API.get("/clients/", { params: { page_size: 100 } }).then(({ data }) => setClients(data.results)).catch(() => {})
  }, [])
  useEffect(() => {
    sidebarEvents.on("new-produit", () => { setEditProduit(null); setProduitForm({ nom: "", description: "", reference: "", code_barres: "", fournisseur: "", unite: "piece", emplacement: "", prix_achat: "", prix_unitaire: "", prix_vente: "", stock_minimum: 0, categorie_id: "", notes: "" }); setModalType("produit"); setModalOpen(true) })
    sidebarEvents.on("new-lot", () => { setModalType("lot"); setModalOpen(true) })
  }, [])

  const quantite = lotForm.kit_debut && lotForm.kit_fin ? Math.max(0, parseInt(lotForm.kit_fin) - parseInt(lotForm.kit_debut) + 1) : 0

  const openEditProduit = (p) => {
    setEditProduit(p)
    setProduitForm({
      nom: p.nom || "", description: p.description || "", reference: p.reference || "",
      code_barres: p.code_barres || "", fournisseur: p.fournisseur || "",
      unite: p.unite || "piece", emplacement: p.emplacement || "",
      prix_achat: p.prix_achat || "", prix_unitaire: p.prix_unitaire || "",
      prix_vente: p.prix_vente || "", stock_minimum: p.stock_minimum || 0,
      categorie_id: p.categorie_id || "", notes: p.notes || ""
    })
    setModalType("produit")
    setModalOpen(true)
  }

  const handleSaveProduit = async () => {
    setSaving(true)
    try {
      const payload = { ...produitForm }
      if (!payload.prix_achat) delete payload.prix_achat
      if (!payload.prix_unitaire) delete payload.prix_unitaire
      if (!payload.prix_vente) delete payload.prix_vente
      if (!payload.categorie_id) delete payload.categorie_id
      if (editProduit) {
        await API.put("/inventaire/produits/" + editProduit.id, payload)
      } else {
        await API.post("/inventaire/produits", payload)
      }
      setModalOpen(false); setEditProduit(null); fetchData()
    } catch (err) { alert(err.response?.data?.detail || "Erreur") }
    finally { setSaving(false) }
  }

  const handleSaveLot = async () => {
    setSaving(true)
    try {
      await API.post("/inventaire/lots", { ...lotForm, produit_id: parseInt(lotForm.produit_id) })
      setModalOpen(false); setLotForm({ produit_id: "", kit_debut: "", kit_fin: "", date_lot: "", notes: "" }); fetchData()
    } catch (err) { alert(err.response?.data?.detail || "Erreur") }
    finally { setSaving(false) }
  }

  const handleSaveCategorie = async () => {
    setSaving(true)
    try {
      await API.post("/inventaire/categories", categorieForm)
      setModalOpen(false); setCategorieForm({ nom: "", description: "" }); fetchData()
    } catch (err) { alert(err.response?.data?.detail || "Erreur") }
    finally { setSaving(false) }
  }

  const handleSaveTransfert = async () => {
    setSaving(true)
    try {
      const payload = {
        sens: transfertForm.sens,
        produit_id: parseInt(transfertForm.produit_id),
        quantite: parseInt(transfertForm.quantite),
        date_transfert: transfertForm.date_transfert,
        notes: transfertForm.notes || undefined,
        numeros_series: transfertForm.numeros_series ? transfertForm.numeros_series.split(",").map(s => s.trim()).filter(Boolean) : undefined,
      }
      if (transfertForm.lot_id) payload.lot_id = parseInt(transfertForm.lot_id)
      if (transfertForm.sens === "entrepot_commercial" && transfertForm.destinataire_commercial_id)
        payload.destinataire_commercial_id = parseInt(transfertForm.destinataire_commercial_id)
      if (transfertForm.sens === "commercial_pos" && transfertForm.destinataire_client_id)
        payload.destinataire_client_id = parseInt(transfertForm.destinataire_client_id)
      await API.post("/inventaire/transferts", payload)
      setModalOpen(false); fetchData()
    } catch (err) { alert(err.response?.data?.detail || "Erreur") }
    finally { setSaving(false) }
  }

  const handleDeleteProduit = async (id) => {
    if (!window.confirm("Supprimer ce produit ?")) return
    await API.delete("/inventaire/produits/" + id); fetchData()
  }
  const handleDeleteLot = async (id) => {
    if (!window.confirm("Supprimer ce lot et toutes ses series ?")) return
    await API.delete("/inventaire/lots/" + id); fetchData()
  }

  const openDetail = (type, data) => {
    setDetailType(type); setDetailData(data); setDetailModal(true)
  }

  const pf = (key) => ({ value: produitForm[key], onChange: (e) => setProduitForm({ ...produitForm, [key]: e.target.value }) })

  const tabs = [
    { key: "produits", label: "Produits", icon: "📦" },
    { key: "lots", label: "Lots", icon: "📋" },
    { key: "series", label: "Series", icon: "🔢" },
    ...(canTransfer ? [{ key: "transferts", label: "Transferts", icon: "🔄" }] : []),
  ]

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Inventaire</h1>
          <p className="text-gray-500 dark:text-gray-400 mt-1">{total} element(s)</p>
        </div>
        <div className="flex gap-2 flex-wrap">
          <button onClick={() => { setModalType("categorie"); setModalOpen(true) }} className="btn-secondary text-sm">+ Categorie</button>
          <button onClick={() => { setEditProduit(null); setProduitForm({ nom: "", description: "", reference: "", code_barres: "", fournisseur: "", unite: "piece", emplacement: "", prix_achat: "", prix_unitaire: "", prix_vente: "", stock_minimum: 0, categorie_id: "", notes: "" }); setModalType("produit"); setModalOpen(true) }} className="btn-secondary text-sm">+ Produit</button>
          <button onClick={() => { setModalType("lot"); setModalOpen(true) }} className="btn-secondary text-sm">+ Lot</button>
          {canTransfer && <button onClick={() => { setModalType("transfert"); setModalOpen(true) }} className="btn-primary text-sm">+ Transfert</button>}
        </div>
      </div>

      <div className="flex gap-1 border-b border-gray-200 dark:border-gray-800 overflow-x-auto">
        {tabs.map((t) => (
          <button key={t.key} onClick={() => setTab(t.key)}
            className={"px-4 py-2.5 text-sm font-medium border-b-2 transition-colors flex items-center gap-2 whitespace-nowrap " + (tab === t.key ? "border-blue-600 text-blue-600 dark:text-blue-400" : "border-transparent text-gray-500 hover:text-gray-700 dark:hover:text-gray-300")}>
            {t.icon} {t.label}
          </button>
        ))}
      </div>

      {(tab === "produits" || tab === "series") && (
        <SearchBar value={search} onChange={setSearch} placeholder={tab === "produits" ? "Nom, reference, code-barres, fournisseur..." : "Numero de serie..."} />
      )}

      {tab === "produits" && (
        <div className="card p-0 overflow-hidden">
          <table className="table">
            <thead><tr><th>Produit</th><th>Reference</th><th>Fournisseur</th><th>Prix achat</th><th>Prix vente</th><th>Stock min</th><th>Emplacement</th><th>Actions</th></tr></thead>
            <tbody>
              {loading ? <tr><td colSpan={8} className="text-center py-12"><div className="flex justify-center"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600" /></div></td></tr>
                : produits.length === 0 ? <tr><td colSpan={8} className="text-center py-12 text-gray-400"><div className="flex flex-col items-center gap-2"><span className="text-3xl">📦</span><p>Aucun produit</p></div></td></tr>
                : produits.map((p) => (
                  <tr key={p.id} onClick={() => openDetail("produit_detail", p)} className="cursor-pointer">
                    <td>
                      <div className="font-medium text-gray-900 dark:text-white">{p.nom}</div>
                      {p.description && <div className="text-xs text-gray-400 truncate max-w-xs">{p.description}</div>}
                      {p.code_barres && <div className="text-xs text-gray-400">CB: {p.code_barres}</div>}
                    </td>
                    <td><code className="text-xs bg-gray-100 dark:bg-gray-800 px-2 py-1 rounded">{p.reference || "—"}</code></td>
                    <td className="text-gray-500 text-sm">{p.fournisseur || "—"}</td>
                    <td className="text-gray-600">{p.prix_achat ? p.prix_achat + " TND" : "—"}</td>
                    <td className="font-medium text-green-600">{p.prix_vente ? p.prix_vente + " TND" : p.prix_unitaire ? p.prix_unitaire + " TND" : "—"}</td>
                    <td>{p.stock_minimum !== null ? <span className="text-xs bg-orange-100 dark:bg-orange-900/30 text-orange-700 px-2 py-1 rounded">{p.stock_minimum}</span> : "—"}</td>
                    <td className="text-gray-500 text-sm">{p.emplacement || "—"}</td>
                    <td>
                      <div className="flex gap-2" onClick={(e) => e.stopPropagation()}>
                        <button onClick={() => openEditProduit(p)} className="btn-secondary px-3 py-1.5 text-xs">Modifier</button>
                        <button onClick={() => handleDeleteProduit(p.id)} className="btn-danger px-3 py-1.5 text-xs">Suppr.</button>
                      </div>
                    </td>
                  </tr>
                ))}
            </tbody>
          </table>
          <div className="px-6 py-4 border-t border-gray-100 dark:border-gray-800">
            <Pagination page={page} pageSize={20} total={total} onPageChange={setPage} />
          </div>
        </div>
      )}

      {tab === "lots" && (
        <div className="card p-0 overflow-hidden">
          <table className="table">
            <thead><tr><th>Produit</th><th>Kit debut</th><th>Kit fin</th><th>Qte</th><th>Dispo</th><th>Transfere</th><th>Injecte</th><th>Date</th><th>Actions</th></tr></thead>
            <tbody>
              {loading ? <tr><td colSpan={9} className="text-center py-12"><div className="flex justify-center"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600" /></div></td></tr>
                : lots.length === 0 ? <tr><td colSpan={9} className="text-center py-12 text-gray-400"><div className="flex flex-col items-center gap-2"><span className="text-3xl">📋</span><p>Aucun lot</p></div></td></tr>
                : lots.map((l) => (
                  <tr key={l.id} className="cursor-pointer" onClick={() => openDetail("lot_detail", l)}>
                    <td className="font-medium">{produits.find((p) => p.id === l.produit_id)?.nom || "Produit #" + l.produit_id}</td>
                    <td><code className="text-xs bg-gray-100 dark:bg-gray-800 px-2 py-1 rounded">{l.kit_debut}</code></td>
                    <td><code className="text-xs bg-gray-100 dark:bg-gray-800 px-2 py-1 rounded">{l.kit_fin}</code></td>
                    <td className="font-bold text-gray-900 dark:text-white">{l.quantite}</td>
                    <td><span className="inline-flex items-center px-2 py-1 rounded-lg text-xs font-medium bg-green-100 dark:bg-green-900/30 text-green-700">{l.total_disponible}</span></td>
                    <td><span className="inline-flex items-center px-2 py-1 rounded-lg text-xs font-medium bg-yellow-100 dark:bg-yellow-900/30 text-yellow-700">{l.total_transfere}</span></td>
                    <td><span className="inline-flex items-center px-2 py-1 rounded-lg text-xs font-medium bg-blue-100 dark:bg-blue-900/30 text-blue-700">{l.total_injecte}</span></td>
                    <td className="text-gray-500">{formatDate(l.date_lot)}</td>
                    <td onClick={(e) => e.stopPropagation()}>
                      <button onClick={() => handleDeleteLot(l.id)} className="btn-danger px-3 py-1.5 text-xs">Suppr.</button>
                    </td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === "series" && (
        <div className="card p-0 overflow-hidden">
          <table className="table">
            <thead><tr><th>Numero</th><th>Statut</th><th>Destination</th><th>Date transfert</th><th>Date injection</th><th>Notes</th></tr></thead>
            <tbody>
              {loading ? <tr><td colSpan={6} className="text-center py-12"><div className="flex justify-center"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600" /></div></td></tr>
                : series.length === 0 ? <tr><td colSpan={6} className="text-center py-12 text-gray-400"><span className="text-3xl">🔢</span><p>Aucune serie</p></td></tr>
                : series.map((s) => (
                  <tr key={s.id} className="cursor-pointer" onClick={() => openDetail("serie", s)}>
                    <td><code className="text-sm font-mono font-bold">{s.numero}</code></td>
                    <td><Badge statut={s.statut} variant={getStatutBadge(s.statut)} /></td>
                    <td className="text-gray-500">{s.destination_injection || "—"}</td>
                    <td>{formatDate(s.date_transfert)}</td>
                    <td>{formatDate(s.date_injection)}</td>
                    <td className="text-gray-400 text-xs">{s.notes || "—"}</td>
                  </tr>
                ))}
            </tbody>
          </table>
          <div className="px-6 py-4 border-t border-gray-100 dark:border-gray-800">
            <Pagination page={page} pageSize={50} total={total} onPageChange={setPage} />
          </div>
        </div>
      )}

      {tab === "transferts" && (
        <div className="card p-0 overflow-hidden">
          <table className="table">
            <thead><tr><th>Numero</th><th>Sens</th><th>Produit</th><th>Quantite</th><th>Statut</th><th>Date</th></tr></thead>
            <tbody>
              {loading ? <tr><td colSpan={6} className="text-center py-12"><div className="flex justify-center"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600" /></div></td></tr>
                : transferts.length === 0 ? <tr><td colSpan={6} className="text-center py-12 text-gray-400"><div className="flex flex-col items-center gap-2"><span className="text-3xl">🔄</span><p>Aucun transfert</p></div></td></tr>
                : transferts.map((t) => (
                  <tr key={t.id} className="cursor-pointer" onClick={() => openDetail("transfert", t)}>
                    <td className="font-medium text-blue-600">{t.numero}</td>
                    <td><Badge statut={t.sens} variant="info" label={t.sens === "entrepot_commercial" ? "Entrepot → Commercial" : "Commercial → POS"} /></td>
                    <td>{produits.find((p) => p.id === t.produit_id)?.nom || "Produit #" + t.produit_id}</td>
                    <td className="font-bold">{t.quantite}</td>
                    <td><Badge statut={t.statut} variant={getStatutBadge(t.statut)} /></td>
                    <td>{formatDate(t.date_transfert)}</td>
                  </tr>
                ))}
            </tbody>
          </table>
          <div className="px-6 py-4 border-t border-gray-100 dark:border-gray-800">
            <Pagination page={page} pageSize={20} total={total} onPageChange={setPage} />
          </div>
        </div>
      )}

      {/* Modal Produit */}
      <Modal isOpen={modalOpen && modalType === "produit"} onClose={() => setModalOpen(false)} title={editProduit ? "Modifier le produit" : "Nouveau produit"} size="xl">
        <div className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="md:col-span-2"><label className="label">Nom *</label><input className="input" {...pf("nom")} placeholder="Nom du produit" /></div>
            <div className="md:col-span-2"><label className="label">Description</label><textarea className="input" rows={2} {...pf("description")} /></div>
            <div><label className="label">Reference</label><input className="input" {...pf("reference")} placeholder="REF-001" /></div>
            <div><label className="label">Code-barres</label><input className="input" {...pf("code_barres")} placeholder="EAN13..." /></div>
            <div><label className="label">Fournisseur</label><input className="input" {...pf("fournisseur")} placeholder="Nom du fournisseur" /></div>
            <div>
              <label className="label">Categorie</label>
              <select className="input" {...pf("categorie_id")}>
                <option value="">Sans categorie</option>
                {categories.map((c) => <option key={c.id} value={c.id}>{c.nom}</option>)}
              </select>
            </div>
            <div><label className="label">Unite</label>
              <select className="input" {...pf("unite")}>
                <option value="piece">Piece</option>
                <option value="kg">Kilogramme</option>
                <option value="litre">Litre</option>
                <option value="metre">Metre</option>
                <option value="boite">Boite</option>
                <option value="carton">Carton</option>
              </select>
            </div>
            <div><label className="label">Emplacement</label><input className="input" {...pf("emplacement")} placeholder="Ex: Etagere A3, Zone B..." /></div>
          </div>

          <div className="border-t border-gray-100 dark:border-gray-800 pt-4">
            <p className="text-sm font-semibold text-gray-700 dark:text-gray-300 mb-3">Tarification</p>
            <div className="grid grid-cols-3 gap-4">
              <div>
                <label className="label">Prix achat (TND)</label>
                <input className="input" type="number" step="0.001" {...pf("prix_achat")} placeholder="0.000" />
              </div>
              <div>
                <label className="label">Prix unitaire (TND)</label>
                <input className="input" type="number" step="0.001" {...pf("prix_unitaire")} placeholder="0.000" />
              </div>
              <div>
                <label className="label">Prix vente (TND)</label>
                <input className="input" type="number" step="0.001" {...pf("prix_vente")} placeholder="0.000" />
              </div>
            </div>
            {produitForm.prix_achat && produitForm.prix_vente && (
              <div className="mt-2 p-2 bg-green-50 dark:bg-green-900/20 rounded-lg">
                <p className="text-xs text-green-700 dark:text-green-300">
                  Marge : {(parseFloat(produitForm.prix_vente) - parseFloat(produitForm.prix_achat)).toFixed(3)} TND
                  ({produitForm.prix_achat > 0 ? Math.round(((parseFloat(produitForm.prix_vente) - parseFloat(produitForm.prix_achat)) / parseFloat(produitForm.prix_achat)) * 100) : 0}%)
                </p>
              </div>
            )}
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div><label className="label">Stock minimum</label><input className="input" type="number" {...pf("stock_minimum")} /></div>
            <div><label className="label">Notes</label><input className="input" {...pf("notes")} /></div>
          </div>

          <div className="flex justify-end gap-3 pt-2 border-t border-gray-100 dark:border-gray-800">
            <button onClick={() => setModalOpen(false)} className="btn-secondary">Annuler</button>
            <button onClick={handleSaveProduit} disabled={saving || !produitForm.nom} className="btn-primary min-w-[120px]">
              {saving ? "Enregistrement..." : editProduit ? "Sauvegarder" : "Creer"}
            </button>
          </div>
        </div>
      </Modal>

      {/* Modal Lot */}
      <Modal isOpen={modalOpen && modalType === "lot"} onClose={() => setModalOpen(false)} title="Nouveau lot">
        <div className="space-y-4">
          <div>
            <label className="label">Produit *</label>
            <select className="input" value={lotForm.produit_id} onChange={(e) => setLotForm({ ...lotForm, produit_id: e.target.value })}>
              <option value="">Selectionner un produit</option>
              {produits.map((p) => <option key={p.id} value={p.id}>{p.nom}</option>)}
            </select>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div><label className="label">Kit debut *</label><input className="input" type="number" value={lotForm.kit_debut} onChange={(e) => setLotForm({ ...lotForm, kit_debut: e.target.value })} placeholder="001" /></div>
            <div><label className="label">Kit fin *</label><input className="input" type="number" value={lotForm.kit_fin} onChange={(e) => setLotForm({ ...lotForm, kit_fin: e.target.value })} placeholder="100" /></div>
          </div>
          {quantite > 0 && (
            <div className="p-3 bg-blue-50 dark:bg-blue-900/20 rounded-xl border border-blue-200 dark:border-blue-800">
              <p className="text-sm text-blue-700 dark:text-blue-300 font-medium">{quantite} series generees : {lotForm.kit_debut} → {lotForm.kit_fin}</p>
            </div>
          )}
          <div><label className="label">Date du lot</label><input className="input" type="date" value={lotForm.date_lot} onChange={(e) => setLotForm({ ...lotForm, date_lot: e.target.value })} /></div>
          <div><label className="label">Notes</label><textarea className="input" rows={2} value={lotForm.notes} onChange={(e) => setLotForm({ ...lotForm, notes: e.target.value })} /></div>
          <div className="flex justify-end gap-3 pt-2 border-t border-gray-100 dark:border-gray-800">
            <button onClick={() => setModalOpen(false)} className="btn-secondary">Annuler</button>
            <button onClick={handleSaveLot} disabled={saving || !lotForm.produit_id || !lotForm.kit_debut || !lotForm.kit_fin} className="btn-primary">
              {saving ? "Generation..." : "Creer (" + quantite + " series)"}
            </button>
          </div>
        </div>
      </Modal>

      {/* Modal Categorie */}
      <Modal isOpen={modalOpen && modalType === "categorie"} onClose={() => setModalOpen(false)} title="Nouvelle categorie">
        <div className="space-y-4">
          <div><label className="label">Nom *</label><input className="input" value={categorieForm.nom} onChange={(e) => setCategorieForm({ ...categorieForm, nom: e.target.value })} /></div>
          <div><label className="label">Description</label><textarea className="input" rows={2} value={categorieForm.description} onChange={(e) => setCategorieForm({ ...categorieForm, description: e.target.value })} /></div>
          <div className="flex justify-end gap-3 pt-2 border-t border-gray-100 dark:border-gray-800">
            <button onClick={() => setModalOpen(false)} className="btn-secondary">Annuler</button>
            <button onClick={handleSaveCategorie} disabled={saving || !categorieForm.nom} className="btn-primary">{saving ? "Enregistrement..." : "Creer"}</button>
          </div>
        </div>
      </Modal>

      {/* Modal Transfert */}
      {canTransfer && (
        <Modal isOpen={modalOpen && modalType === "transfert"} onClose={() => setModalOpen(false)} title="Nouveau transfert de stock" size="lg">
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-3">
              <label className={"flex items-center gap-3 p-4 rounded-xl border cursor-pointer transition-all " + (transfertForm.sens === "entrepot_commercial" ? "border-blue-400 bg-blue-50 dark:bg-blue-900/20" : "border-gray-200 dark:border-gray-700")}>
                <input type="radio" checked={transfertForm.sens === "entrepot_commercial"} onChange={() => setTransfertForm({ ...transfertForm, sens: "entrepot_commercial" })} className="accent-blue-600" />
                <div>
                  <p className="text-sm font-bold text-gray-800 dark:text-gray-200">Entrepot → Commercial</p>
                  <p className="text-xs text-gray-400">Admin uniquement</p>
                </div>
              </label>
              <label className={"flex items-center gap-3 p-4 rounded-xl border cursor-pointer transition-all " + (transfertForm.sens === "commercial_pos" ? "border-green-400 bg-green-50 dark:bg-green-900/20" : "border-gray-200 dark:border-gray-700")}>
                <input type="radio" checked={transfertForm.sens === "commercial_pos"} onChange={() => setTransfertForm({ ...transfertForm, sens: "commercial_pos" })} className="accent-green-600" />
                <div>
                  <p className="text-sm font-bold text-gray-800 dark:text-gray-200">Commercial → POS</p>
                  <p className="text-xs text-gray-400">Admin + Commercial</p>
                </div>
              </label>
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="label">Produit *</label>
                <select className="input" value={transfertForm.produit_id} onChange={(e) => setTransfertForm({ ...transfertForm, produit_id: e.target.value })}>
                  <option value="">Selectionner</option>
                  {produits.map((p) => <option key={p.id} value={p.id}>{p.nom}</option>)}
                </select>
              </div>
              <div>
                <label className="label">Lot (optionnel)</label>
                <select className="input" value={transfertForm.lot_id} onChange={(e) => setTransfertForm({ ...transfertForm, lot_id: e.target.value })}>
                  <option value="">Tous les lots</option>
                  {lots.filter(l => !transfertForm.produit_id || l.produit_id === parseInt(transfertForm.produit_id)).map((l) => (
                    <option key={l.id} value={l.id}>Lot {l.kit_debut}-{l.kit_fin} ({l.total_disponible} dispo)</option>
                  ))}
                </select>
              </div>
            </div>

            {transfertForm.sens === "entrepot_commercial" && (
              <div>
                <label className="label">Commercial destinataire *</label>
                <select className="input" value={transfertForm.destinataire_commercial_id} onChange={(e) => setTransfertForm({ ...transfertForm, destinataire_commercial_id: e.target.value })}>
                  <option value="">Selectionner un commercial</option>
                  {commerciaux.map((c) => <option key={c.id} value={c.id}>{c.full_name} {c.is_admin ? "(Admin)" : ""}</option>)}
                </select>
              </div>
            )}

            {transfertForm.sens === "commercial_pos" && (
              <div>
                <label className="label">POS destinataire (Client) *</label>
                <select className="input" value={transfertForm.destinataire_client_id} onChange={(e) => setTransfertForm({ ...transfertForm, destinataire_client_id: e.target.value })}>
                  <option value="">Selectionner un POS</option>
                  {clients.filter(c => c.type === "pos").map((c) => <option key={c.id} value={c.id}>{c.nom_pos} ({c.code_pos})</option>)}
                </select>
              </div>
            )}

            <div className="grid grid-cols-2 gap-4">
              <div><label className="label">Quantite *</label><input className="input" type="number" min="1" value={transfertForm.quantite} onChange={(e) => setTransfertForm({ ...transfertForm, quantite: e.target.value })} /></div>
              <div><label className="label">Date transfert *</label><input className="input" type="date" value={transfertForm.date_transfert} onChange={(e) => setTransfertForm({ ...transfertForm, date_transfert: e.target.value })} /></div>
            </div>

            <div>
              <label className="label">Numeros de series (separes par virgule)</label>
              <textarea className="input font-mono text-sm" rows={3} value={transfertForm.numeros_series} onChange={(e) => setTransfertForm({ ...transfertForm, numeros_series: e.target.value })} placeholder="001, 002, 003, 004..." />
              <p className="text-xs text-gray-400 mt-1">Laissez vide pour transferer sans serialisation individuelle</p>
            </div>

            <div><label className="label">Notes</label><textarea className="input" rows={2} value={transfertForm.notes} onChange={(e) => setTransfertForm({ ...transfertForm, notes: e.target.value })} /></div>

            <div className="flex justify-end gap-3 pt-2 border-t border-gray-100 dark:border-gray-800">
              <button onClick={() => setModalOpen(false)} className="btn-secondary">Annuler</button>
              <button onClick={handleSaveTransfert} disabled={saving || !transfertForm.produit_id} className="btn-primary min-w-[140px]">
                {saving ? "Transfert en cours..." : "Confirmer le transfert"}
              </button>
            </div>
          </div>
        </Modal>
      )}

      <DetailModal
        isOpen={detailModal}
        onClose={() => setDetailModal(false)}
        type={detailType}
        data={detailData}
      />
    </div>
  )
}
''')

write("frontend/src/pages/transactions/TransactionsList.jsx", '''
import { useEffect, useState, useCallback } from "react"
import API from "../../api"
import Pagination from "../../components/ui/Pagination"
import Badge from "../../components/ui/Badge"
import DetailModal from "../../components/ui/DetailModal"
import { formatDateTime, formatMoney, getStatutLabel } from "../../utils/helpers"

export default function TransactionsList() {
  const [transactions, setTransactions] = useState([])
  const [clients, setClients] = useState([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [loading, setLoading] = useState(true)
  const [clientFilter, setClientFilter] = useState("")
  const [typeFilter, setTypeFilter] = useState("")
  const [detailModal, setDetailModal] = useState(false)
  const [detailData, setDetailData] = useState(null)

  const fetchTransactions = useCallback(async () => {
    setLoading(true)
    try {
      const params = { page, page_size: 20 }
      if (clientFilter) params.client_id = clientFilter
      if (typeFilter) params.type = typeFilter
      const { data } = await API.get("/transactions/", { params })
      setTransactions(data.results)
      setTotal(data.total)
    } finally { setLoading(false) }
  }, [page, clientFilter, typeFilter])

  useEffect(() => { fetchTransactions() }, [fetchTransactions])
  useEffect(() => {
    API.get("/clients/", { params: { page_size: 100 } }).then(({ data }) => setClients(data.results))
  }, [])

  const clientName = (id) => {
    const c = clients.find((c) => c.id === id)
    return c ? (c.type === "pos" ? c.nom_pos : ((c.prenom || "") + " " + (c.nom || "")).trim()) : "#" + id
  }

  const typeBadge = (type) => {
    if (type?.includes("paiement")) return "success"
    if (type?.includes("facture")) return "info"
    if (type?.includes("ticket")) return "warning"
    if (type?.includes("document")) return "gray"
    return "gray"
  }

  const typeIcon = (type) => {
    if (type?.includes("paiement")) return "💰"
    if (type?.includes("facture")) return "🧾"
    if (type?.includes("ticket")) return "🎫"
    if (type?.includes("document")) return "📁"
    return "📋"
  }

  const TYPES = [
    "facture_creee", "facture_modifiee", "facture_annulee",
    "paiement_recu", "paiement_supprime",
    "ticket_ouvert", "ticket_resolu", "ticket_ferme",
    "document_ajoute", "document_supprime",
    "serie_transferee", "serie_injectee",
  ]

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Transactions</h1>
          <p className="text-gray-500 dark:text-gray-400 mt-1">{total} transaction(s)</p>
        </div>
      </div>

      <div className="flex flex-col sm:flex-row gap-3">
        <select value={clientFilter} onChange={(e) => setClientFilter(e.target.value)} className="input w-auto min-w-[200px]">
          <option value="">Tous les clients</option>
          {clients.map((c) => <option key={c.id} value={c.id}>{c.type === "pos" ? c.nom_pos : ((c.prenom || "") + " " + (c.nom || "")).trim()}</option>)}
        </select>
        <select value={typeFilter} onChange={(e) => setTypeFilter(e.target.value)} className="input w-auto min-w-[200px]">
          <option value="">Tous les types</option>
          {TYPES.map((t) => <option key={t} value={t}>{getStatutLabel(t)}</option>)}
        </select>
      </div>

      <div className="card p-0 overflow-hidden">
        <table className="table">
          <thead><tr><th>Type</th><th>Client</th><th>Description</th><th>Montant</th><th>Date</th></tr></thead>
          <tbody>
            {loading ? (
              <tr><td colSpan={5} className="text-center py-12"><div className="flex justify-center"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600" /></div></td></tr>
            ) : transactions.length === 0 ? (
              <tr><td colSpan={5} className="text-center py-12 text-gray-400"><div className="flex flex-col items-center gap-2"><span className="text-3xl">📋</span><p>Aucune transaction</p></div></td></tr>
            ) : transactions.map((t) => (
              <tr key={t.id} className="cursor-pointer" onClick={() => { setDetailData(t); setDetailModal(true) }}>
                <td>
                  <div className="flex items-center gap-2">
                    <span className="text-lg">{typeIcon(t.type)}</span>
                    <Badge statut={t.type} variant={typeBadge(t.type)} label={getStatutLabel(t.type)} />
                  </div>
                </td>
                <td className="text-gray-600 dark:text-gray-400">{clientName(t.client_id)}</td>
                <td className="text-gray-600 dark:text-gray-400 text-sm max-w-xs truncate">{t.description}</td>
                <td className={t.montant ? "font-medium text-green-600" : "text-gray-400"}>{t.montant ? formatMoney(t.montant) : "—"}</td>
                <td className="text-gray-500 text-sm">{formatDateTime(t.created_at)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="px-6 py-4 border-t border-gray-100 dark:border-gray-800">
          <Pagination page={page} pageSize={20} total={total} onPageChange={setPage} />
        </div>
      </div>

      <DetailModal
        isOpen={detailModal}
        onClose={() => setDetailModal(false)}
        type="transaction"
        data={detailData}
      />
    </div>
  )
}
''')

write("frontend/src/pages/admin/AdminUsers.jsx", '''
import { useEffect, useState, useCallback } from "react"
import API from "../../api"
import Modal from "../../components/ui/Modal"
import { formatDateTime } from "../../utils/helpers"

const MODULES = [
  { key: "clients", label: "Clients", icon: "👥" },
  { key: "inventaire", label: "Inventaire", icon: "📦" },
  { key: "factures", label: "Factures", icon: "🧾" },
  { key: "paiements", label: "Paiements", icon: "💰" },
  { key: "tickets", label: "Tickets", icon: "🎫" },
  { key: "documents", label: "Documents", icon: "📁" },
  { key: "transactions", label: "Transactions", icon: "📋" },
  { key: "transferts", label: "Transferts", icon: "🔄" },
]

const emptyForm = {
  full_name: "", email: "", password: "",
  is_admin: false, is_commercial: false,
  permissions: { clients: false, inventaire: false, factures: false, paiements: false, tickets: false, documents: false, transactions: false, transferts: false },
}

export default function AdminUsers() {
  const [users, setUsers] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [modalOpen, setModalOpen] = useState(false)
  const [editUser, setEditUser] = useState(null)
  const [form, setForm] = useState(emptyForm)
  const [saving, setSaving] = useState(false)

  const fetchUsers = useCallback(async () => {
    setLoading(true); setError(null)
    try {
      const { data } = await API.get("/admin/users")
      setUsers(Array.isArray(data) ? data : [])
    } catch (err) { setError(err.response?.data?.detail || "Erreur de chargement") }
    finally { setLoading(false) }
  }, [])

  useEffect(() => { fetchUsers() }, [fetchUsers])

  const openCreate = () => { setEditUser(null); setForm(emptyForm); setModalOpen(true) }
  const openEdit = (user) => {
    setEditUser(user)
    setForm({
      full_name: user.full_name || "", email: user.email || "", password: "",
      is_admin: user.is_admin || false, is_commercial: user.is_commercial || false,
      permissions: {
        clients: user.permissions?.clients || false,
        inventaire: user.permissions?.inventaire || false,
        factures: user.permissions?.factures || false,
        paiements: user.permissions?.paiements || false,
        tickets: user.permissions?.tickets || false,
        documents: user.permissions?.documents || false,
        transactions: user.permissions?.transactions || false,
        transferts: user.permissions?.transferts || false,
      },
    })
    setModalOpen(true)
  }

  const handleSave = async () => {
    if (!form.full_name || !form.email) { alert("Nom et email requis"); return }
    if (!editUser && !form.password) { alert("Mot de passe requis"); return }
    setSaving(true)
    try {
      const payload = { full_name: form.full_name, email: form.email, is_admin: form.is_admin, is_commercial: form.is_commercial, permissions: form.permissions }
      if (form.password) payload.password = form.password
      if (editUser) await API.put("/admin/users/" + editUser.id, payload)
      else await API.post("/admin/users", payload)
      setModalOpen(false); fetchUsers()
    } catch (err) { alert(err.response?.data?.detail || "Erreur") }
    finally { setSaving(false) }
  }

  const handleToggle = async (user) => {
    try { await API.patch("/admin/users/" + user.id + "/toggle"); fetchUsers() }
    catch (err) { alert(err.response?.data?.detail || "Erreur") }
  }

  const handleDelete = async (user) => {
    if (!window.confirm("Supprimer " + user.full_name + " ?")) return
    try { await API.delete("/admin/users/" + user.id); fetchUsers() }
    catch (err) { alert(err.response?.data?.detail || "Erreur") }
  }

  const togglePerm = (key) => setForm({ ...form, permissions: { ...form.permissions, [key]: !form.permissions[key] } })
  const toggleAll = (val) => { const p = {}; MODULES.forEach((m) => { p[m.key] = val }); setForm({ ...form, permissions: p }) }

  const permCount = (user) => {
    if (user.is_admin) return MODULES.length
    return MODULES.filter((m) => user.permissions?.[m.key]).length
  }

  const roleLabel = (u) => {
    if (u.is_admin) return { label: "Admin", color: "bg-purple-100 dark:bg-purple-900/30 text-purple-700 dark:text-purple-300" }
    if (u.is_commercial) return { label: "Commercial", color: "bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-300" }
    return { label: "Utilisateur", color: "bg-gray-100 dark:bg-gray-800 text-gray-700 dark:text-gray-300" }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Administration</h1>
          <p className="text-gray-500 dark:text-gray-400 mt-1">{users.length} utilisateur(s)</p>
        </div>
        <button onClick={openCreate} className="btn-primary">+ Nouvel Utilisateur</button>
      </div>

      {error && (
        <div className="p-4 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-xl">
          <p className="text-red-600 dark:text-red-400 text-sm">{error}</p>
          <button onClick={fetchUsers} className="text-red-500 text-sm underline mt-1">Reessayer</button>
        </div>
      )}

      {loading ? (
        <div className="flex items-center justify-center h-48"><div className="animate-spin rounded-full h-10 w-10 border-b-2 border-blue-600" /></div>
      ) : (
        <div className="grid gap-4">
          {users.length === 0 ? (
            <div className="card text-center py-12"><p className="text-gray-400">Aucun utilisateur</p><button onClick={openCreate} className="btn-primary mt-4">Creer le premier utilisateur</button></div>
          ) : users.map((u) => {
            const role = roleLabel(u)
            return (
              <div key={u.id} className={"card border-l-4 " + (u.is_admin ? "border-l-purple-500" : u.is_commercial ? "border-l-blue-500" : u.is_active ? "border-l-green-400" : "border-l-gray-300")}>
                <div className="flex items-start justify-between gap-4 flex-wrap">
                  <div className="flex items-center gap-4">
                    <div className={"w-12 h-12 rounded-xl flex items-center justify-center text-lg font-bold flex-shrink-0 " + (u.is_admin ? "bg-purple-100 dark:bg-purple-900/30 text-purple-700" : u.is_commercial ? "bg-blue-100 dark:bg-blue-900/30 text-blue-700" : "bg-gray-100 dark:bg-gray-800 text-gray-700")}>
                      {u.full_name?.charAt(0).toUpperCase() || "U"}
                    </div>
                    <div>
                      <div className="flex items-center gap-2 flex-wrap">
                        <h3 className="font-semibold text-gray-900 dark:text-white">{u.full_name}</h3>
                        <span className={"inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium " + role.color}>{role.label}</span>
                        <span className={"inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium " + (u.is_active ? "bg-green-100 dark:bg-green-900/30 text-green-700" : "bg-red-100 dark:bg-red-900/30 text-red-700")}>
                          {u.is_active ? "Actif" : "Inactif"}
                        </span>
                      </div>
                      <p className="text-sm text-gray-500 dark:text-gray-400">{u.email}</p>
                      <p className="text-xs text-gray-400 mt-0.5">{formatDateTime(u.created_at)}</p>
                    </div>
                  </div>
                  <div className="flex items-center gap-2 flex-wrap">
                    <button onClick={() => openEdit(u)} className="btn-secondary px-3 py-1.5 text-xs">Modifier</button>
                    <button onClick={() => handleToggle(u)} className={"px-3 py-1.5 text-xs rounded-lg font-medium transition-colors " + (u.is_active ? "bg-yellow-100 dark:bg-yellow-900/20 text-yellow-700 hover:bg-yellow-200" : "bg-green-100 dark:bg-green-900/20 text-green-700 hover:bg-green-200")}>
                      {u.is_active ? "Desactiver" : "Activer"}
                    </button>
                    <button onClick={() => handleDelete(u)} className="btn-danger px-3 py-1.5 text-xs">Supprimer</button>
                  </div>
                </div>
                <div className="mt-4 pt-4 border-t border-gray-100 dark:border-gray-800">
                  <p className="text-xs font-medium text-gray-500 dark:text-gray-400 mb-2">Modules ({permCount(u)}/{MODULES.length})</p>
                  <div className="flex flex-wrap gap-1.5">
                    {u.is_admin ? (
                      MODULES.map((m) => (
                        <span key={m.key} className="inline-flex items-center gap-1 px-2 py-1 rounded-lg text-xs font-medium bg-purple-50 dark:bg-purple-900/20 text-purple-700 dark:text-purple-300 border border-purple-200 dark:border-purple-800">
                          {m.icon} {m.label}
                        </span>
                      ))
                    ) : (
                      MODULES.map((m) => (
                        <span key={m.key} className={"inline-flex items-center gap-1 px-2 py-1 rounded-lg text-xs font-medium border " + (u.permissions?.[m.key] ? "bg-blue-50 dark:bg-blue-900/20 text-blue-700 dark:text-blue-300 border-blue-200 dark:border-blue-800" : "bg-gray-50 dark:bg-gray-800 text-gray-400 border-gray-200 dark:border-gray-700 opacity-50")}>
                          {m.icon} {m.label}
                        </span>
                      ))
                    )}
                  </div>
                </div>
              </div>
            )
          })}
        </div>
      )}

      <Modal isOpen={modalOpen} onClose={() => setModalOpen(false)} title={editUser ? "Modifier — " + editUser?.full_name : "Nouvel utilisateur"} size="lg">
        <div className="space-y-5">
          <div className="grid grid-cols-2 gap-4">
            <div><label className="label">Nom complet *</label><input className="input" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} placeholder="Nom Prenom" /></div>
            <div><label className="label">Email *</label><input className="input" type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} /></div>
          </div>
          <div><label className="label">{editUser ? "Nouveau mot de passe (vide = inchange)" : "Mot de passe *"}</label><input className="input" type="password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} placeholder={editUser ? "Laisser vide pour ne pas changer" : "Minimum 6 caracteres"} /></div>

          <div className="p-4 bg-gray-50 dark:bg-gray-800 rounded-xl space-y-3">
            <label className="label mb-0">Role</label>
            <div className="grid grid-cols-3 gap-3">
              {[
                { key: "user", label: "Utilisateur", desc: "Acces limite", color: "border-gray-300 dark:border-gray-600" },
                { key: "commercial", label: "Commercial", desc: "Transferts stocks", color: "border-blue-300 dark:border-blue-700 bg-blue-50 dark:bg-blue-900/20" },
                { key: "admin", label: "Administrateur", desc: "Acces total", color: "border-purple-300 dark:border-purple-700 bg-purple-50 dark:bg-purple-900/20" },
              ].map((r) => {
                const isSelected = r.key === "admin" ? form.is_admin : r.key === "commercial" ? (!form.is_admin && form.is_commercial) : (!form.is_admin && !form.is_commercial)
                return (
                  <label key={r.key} className={"flex flex-col gap-1 p-3 rounded-xl border cursor-pointer transition-all " + (isSelected ? r.color : "border-gray-200 dark:border-gray-700")} onClick={() => setForm({ ...form, is_admin: r.key === "admin", is_commercial: r.key === "commercial" })}>
                    <span className="text-sm font-medium text-gray-800 dark:text-gray-200">{r.label}</span>
                    <span className="text-xs text-gray-400">{r.desc}</span>
                  </label>
                )
              })}
            </div>
          </div>

          {!form.is_admin && (
            <div>
              <div className="flex items-center justify-between mb-3">
                <label className="label mb-0">Permissions par module</label>
                <div className="flex gap-3">
                  <button onClick={() => toggleAll(true)} className="text-xs text-blue-600 hover:underline">Tout autoriser</button>
                  <span className="text-gray-300 dark:text-gray-600">|</span>
                  <button onClick={() => toggleAll(false)} className="text-xs text-red-500 hover:underline">Tout refuser</button>
                </div>
              </div>
              <div className="grid grid-cols-2 gap-2">
                {MODULES.map((m) => (
                  <label key={m.key} onClick={() => togglePerm(m.key)} className={"flex items-center gap-3 p-3 rounded-xl border cursor-pointer transition-all " + (form.permissions[m.key] ? "border-blue-300 dark:border-blue-700 bg-blue-50 dark:bg-blue-900/20" : "border-gray-200 dark:border-gray-700 hover:bg-gray-50 dark:hover:bg-gray-800")}>
                    <div className={"w-5 h-5 rounded-md flex items-center justify-center flex-shrink-0 transition-colors " + (form.permissions[m.key] ? "bg-blue-600" : "bg-gray-200 dark:bg-gray-600")}>
                      {form.permissions[m.key] && <svg className="w-3 h-3 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={3} d="M5 13l4 4L19 7" /></svg>}
                    </div>
                    <span className="text-sm">{m.icon}</span>
                    <span className="text-sm font-medium text-gray-700 dark:text-gray-300">{m.label}</span>
                  </label>
                ))}
              </div>
            </div>
          )}

          {form.is_admin && (
            <div className="p-3 bg-purple-50 dark:bg-purple-900/20 rounded-xl border border-purple-200 dark:border-purple-800">
              <p className="text-sm text-purple-700 dark:text-purple-300 font-medium">Acces total a tous les modules sans restriction.</p>
            </div>
          )}

          <div className="flex justify-end gap-3 pt-2 border-t border-gray-100 dark:border-gray-800">
            <button onClick={() => setModalOpen(false)} className="btn-secondary">Annuler</button>
            <button onClick={handleSave} disabled={saving} className="btn-primary min-w-[120px]">
              {saving ? "Enregistrement..." : editUser ? "Sauvegarder" : "Creer"}
            </button>
          </div>
        </div>
      </Modal>
    </div>
  )
}
''')

write("frontend/src/pages/clients/ClientDetail.jsx", '''
import { useEffect, useState } from "react"
import { useParams, useNavigate } from "react-router-dom"
import API from "../../api"
import Badge from "../../components/ui/Badge"
import StatCard from "../../components/ui/StatCard"
import DetailModal from "../../components/ui/DetailModal"
import { formatDate, formatDateTime, formatMoney, getStatutBadge, getStatutLabel } from "../../utils/helpers"

export default function ClientDetail() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [tab, setTab] = useState("overview")
  const [detailModal, setDetailModal] = useState(false)
  const [detailData, setDetailData] = useState(null)
  const [detailType, setDetailType] = useState("")

  useEffect(() => {
    API.get("/clients/" + id + "/overview").then(({ data }) => setData(data)).finally(() => setLoading(false))
  }, [id])

  const openDetail = async (type, item) => {
    if (type === "facture") {
      try {
        const { data: full } = await API.get("/factures/" + item.id)
        setDetailData(full)
      } catch { setDetailData(item) }
    } else if (type === "ticket") {
      try {
        const { data: full } = await API.get("/tickets/" + item.id)
        setDetailData(full)
      } catch { setDetailData(item) }
    } else {
      setDetailData(item)
    }
    setDetailType(type)
    setDetailModal(true)
  }

  const handlePdfAction = async (action, invoice) => {
    const token = localStorage.getItem("token")
    const url = "http://127.0.0.1:8800/factures/" + invoice.id + "/pdf"
    try {
      const response = await fetch(url, { headers: { Authorization: "Bearer " + token } })
      const blob = await response.blob()
      const blobUrl = URL.createObjectURL(blob)
      if (action === "view_pdf") {
        setDetailModal(false)
        const win = window.open(blobUrl, "_blank")
        if (!win) alert("Activez les popups pour voir le PDF")
      } else if (action === "print") {
        const win = window.open(blobUrl)
        win.onload = () => win.print()
      } else if (action === "download") {
        const a = document.createElement("a")
        a.href = blobUrl; a.download = invoice.numero + ".pdf"; a.click()
      }
    } catch { alert("Erreur PDF") }
  }

  if (loading) return <div className="flex items-center justify-center h-64"><div className="animate-spin rounded-full h-10 w-10 border-b-2 border-blue-600" /></div>
  if (!data) return <div className="text-center py-12 text-gray-400">Client introuvable</div>

  const { client, stats_financier, stats_tickets, stats_inventaire, dernieres_factures, derniers_paiements, derniers_tickets, derniers_documents, dernieres_transactions } = data
  const clientName = client.type === "pos" ? (client.nom_pos || "POS") : ((client.prenom || "") + " " + (client.nom || "")).trim() || "Client"

  const tabs = [
    { key: "overview", label: "Vue globale" },
    { key: "factures", label: "Factures (" + stats_financier.total_factures + ")" },
    { key: "paiements", label: "Paiements" },
    { key: "tickets", label: "Tickets (" + stats_tickets.total_tickets + ")" },
    { key: "documents", label: "Documents" },
    { key: "transactions", label: "Historique" },
  ]

  return (
    <div className="space-y-6">
      <div className="flex items-start justify-between flex-wrap gap-3">
        <div className="flex items-center gap-4">
          <button onClick={() => navigate("/clients")} className="btn-secondary px-3 py-2">Retour</button>
          <div>
            <h1 className="text-2xl font-bold text-gray-900 dark:text-white">{clientName}</h1>
            <div className="flex items-center gap-2 mt-1">
              <Badge statut={client.type} variant={client.type === "pos" ? "info" : "gray"} />
              {client.code_pos && <span className="text-sm text-gray-500">Code: {client.code_pos}</span>}
              {client.telephone && <span className="text-sm text-gray-500">{client.telephone}</span>}
            </div>
          </div>
        </div>
      </div>

      <div className="card">
        <h2 className="font-semibold text-gray-900 dark:text-white mb-4">Informations</h2>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
          {[
            { label: "Email", value: client.email },
            { label: "Zone", value: client.zone },
            { label: "Secteur", value: client.secteur },
            { label: "Adresse", value: client.adresse },
            { label: "Responsable", value: client.responsable },
            { label: "CIN", value: client.cin_responsable },
            { label: "RNE", value: client.rne },
            { label: "Matricule Fiscale", value: client.matricule_fiscale },
            { label: "Date creation", value: formatDate(client.date_creation) },
            { label: "Date suspension", value: formatDate(client.date_suspension) },
          ].map(({ label, value }) => (
            <div key={label}>
              <p className="text-gray-400 text-xs">{label}</p>
              <p className="font-medium text-gray-800 dark:text-gray-200 mt-0.5">{value || "—"}</p>
            </div>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <StatCard title="Total Facture" value={formatMoney(stats_financier.total_ttc)} icon="F" color="purple" subtitle={stats_financier.total_factures + " factures"} />
        <StatCard title="Total Paye" value={formatMoney(stats_financier.total_paye)} icon="P" color="green" />
        <StatCard title="Solde Restant" value={formatMoney(stats_financier.solde_restant)} icon="S" color="yellow" />
        <StatCard title="Tickets Ouverts" value={stats_tickets.ouverts + stats_tickets.en_cours} icon="T" color="red" subtitle={stats_tickets.total_tickets + " total"} />
      </div>

      <div className="border-b border-gray-200 dark:border-gray-800">
        <div className="flex gap-1 overflow-x-auto">
          {tabs.map((t) => (
            <button key={t.key} onClick={() => setTab(t.key)}
              className={"px-4 py-2.5 text-sm font-medium whitespace-nowrap border-b-2 transition-colors " + (tab === t.key ? "border-blue-600 text-blue-600 dark:text-blue-400" : "border-transparent text-gray-500 hover:text-gray-700 dark:hover:text-gray-300")}>
              {t.label}
            </button>
          ))}
        </div>
      </div>

      {tab === "overview" && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="card">
            <h3 className="font-semibold text-gray-900 dark:text-white mb-3">Dernieres factures</h3>
            <div className="space-y-2">
              {dernieres_factures.length === 0 ? <p className="text-gray-400 text-sm">Aucune facture</p>
                : dernieres_factures.map((f) => (
                  <div key={f.id} onClick={() => openDetail("facture", f)} className="flex items-center justify-between py-2 border-b border-gray-100 dark:border-gray-800 last:border-0 cursor-pointer hover:bg-gray-50 dark:hover:bg-gray-800 rounded-lg px-2 transition-colors">
                    <div><p className="text-sm font-medium text-blue-600">{f.numero}</p><p className="text-xs text-gray-400">{formatDate(f.date_emission)}</p></div>
                    <div className="text-right"><Badge statut={f.statut} variant={getStatutBadge(f.statut)} /><p className="text-xs text-gray-500 mt-1">{formatMoney(f.total_ttc)}</p></div>
                  </div>
                ))}
            </div>
          </div>
          <div className="card">
            <h3 className="font-semibold text-gray-900 dark:text-white mb-3">Derniers tickets</h3>
            <div className="space-y-2">
              {derniers_tickets.length === 0 ? <p className="text-gray-400 text-sm">Aucun ticket</p>
                : derniers_tickets.map((t) => (
                  <div key={t.id} onClick={() => openDetail("ticket", t)} className="flex items-center justify-between py-2 border-b border-gray-100 dark:border-gray-800 last:border-0 cursor-pointer hover:bg-gray-50 dark:hover:bg-gray-800 rounded-lg px-2 transition-colors">
                    <div><p className="text-sm font-medium">{t.titre}</p><p className="text-xs text-gray-400">{t.numero}</p></div>
                    <Badge statut={t.statut} variant={getStatutBadge(t.statut)} />
                  </div>
                ))}
            </div>
          </div>
        </div>
      )}

      {tab === "factures" && (
        <div className="card p-0 overflow-hidden">
          <table className="table">
            <thead><tr><th>Numero</th><th>Type</th><th>Statut</th><th>Total TTC</th><th>Paye</th><th>Solde</th><th>Date</th></tr></thead>
            <tbody>
              {dernieres_factures.length === 0 ? <tr><td colSpan={7} className="text-center py-8 text-gray-400">Aucune facture</td></tr>
                : dernieres_factures.map((f) => (
                  <tr key={f.id} onClick={() => openDetail("facture", f)} className="cursor-pointer">
                    <td className="font-medium text-blue-600">{f.numero}</td>
                    <td><Badge statut={f.type} variant="gray" /></td>
                    <td><Badge statut={f.statut} variant={getStatutBadge(f.statut)} /></td>
                    <td className="font-medium">{formatMoney(f.total_ttc)}</td>
                    <td className="text-green-600">{formatMoney(f.total_paye ?? 0)}</td>
                    <td className="text-yellow-600">{formatMoney(f.solde_restant)}</td>
                    <td>{formatDate(f.date_emission)}</td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === "paiements" && (
        <div className="card p-0 overflow-hidden">
          <table className="table">
            <thead><tr><th>Numero</th><th>Montant</th><th>Mode</th><th>Date</th></tr></thead>
            <tbody>
              {derniers_paiements.length === 0 ? <tr><td colSpan={4} className="text-center py-8 text-gray-400">Aucun paiement</td></tr>
                : derniers_paiements.map((p) => (
                  <tr key={p.id} onClick={() => openDetail("paiement", p)} className="cursor-pointer">
                    <td className="font-medium text-blue-600">{p.numero}</td>
                    <td className="text-green-600 font-medium">{formatMoney(p.montant)}</td>
                    <td><Badge statut={p.mode} variant="info" /></td>
                    <td>{formatDate(p.date_paiement)}</td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === "tickets" && (
        <div className="card p-0 overflow-hidden">
          <table className="table">
            <thead><tr><th>Numero</th><th>Titre</th><th>Priorite</th><th>Statut</th><th>Date</th></tr></thead>
            <tbody>
              {derniers_tickets.length === 0 ? <tr><td colSpan={5} className="text-center py-8 text-gray-400">Aucun ticket</td></tr>
                : derniers_tickets.map((t) => (
                  <tr key={t.id} onClick={() => openDetail("ticket", t)} className="cursor-pointer">
                    <td className="font-medium text-blue-600">{t.numero}</td>
                    <td className="font-medium">{t.titre}</td>
                    <td><Badge statut={t.priorite} variant={t.priorite === "urgente" ? "danger" : t.priorite === "haute" ? "warning" : "gray"} /></td>
                    <td><Badge statut={t.statut} variant={getStatutBadge(t.statut)} /></td>
                    <td>{formatDate(t.date_ouverture)}</td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === "documents" && (
        <div className="card p-0 overflow-hidden">
          <table className="table">
            <thead><tr><th>Nom</th><th>Type</th><th>Fichier</th><th>Date</th><th>Action</th></tr></thead>
            <tbody>
              {derniers_documents.length === 0 ? <tr><td colSpan={5} className="text-center py-8 text-gray-400">Aucun document</td></tr>
                : derniers_documents.map((d) => (
                  <tr key={d.id}>
                    <td className="font-medium">{d.nom}</td>
                    <td><Badge statut={d.type} variant="info" /></td>
                    <td className="text-gray-400 text-xs">{d.fichier_nom_original}</td>
                    <td>{formatDateTime(d.created_at)}</td>
                    <td>
                      <a href={"http://127.0.0.1:8800/documents/" + d.id + "/telecharger"} target="_blank" rel="noreferrer" className="btn-secondary px-3 py-1 text-xs">Telecharger</a>
                    </td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === "transactions" && (
        <div className="card p-0 overflow-hidden">
          <table className="table">
            <thead><tr><th>Type</th><th>Description</th><th>Montant</th><th>Date</th></tr></thead>
            <tbody>
              {dernieres_transactions.length === 0 ? <tr><td colSpan={4} className="text-center py-8 text-gray-400">Aucune transaction</td></tr>
                : dernieres_transactions.map((t) => (
                  <tr key={t.id} onClick={() => openDetail("transaction", t)} className="cursor-pointer">
                    <td><Badge statut={t.type} variant="info" label={getStatutLabel(t.type)} /></td>
                    <td className="text-gray-600 dark:text-gray-400 text-sm">{t.description}</td>
                    <td className={t.montant ? "font-medium text-green-600" : "text-gray-400"}>{t.montant ? formatMoney(t.montant) : "—"}</td>
                    <td>{formatDateTime(t.created_at)}</td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      )}

      <DetailModal
        isOpen={detailModal}
        onClose={() => setDetailModal(false)}
        type={detailType}
        data={detailData}
        onAction={handlePdfAction}
      />
    </div>
  )
}
''')

print("\n✅ All files created successfully!")
print("\nNext steps:")
print("1. cd backend && python -m uvicorn main:app --reload --port 8800")
print("2. In Adminer: ALTER TABLE users ADD COLUMN is_commercial BOOLEAN DEFAULT FALSE;")
print("3. ALTER TABLE series ADD COLUMN commercial_id INT NULL;")
print("4. cd frontend && npm run dev")