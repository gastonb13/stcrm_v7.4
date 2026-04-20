import os

base_back = "backend"
base_front = "frontend/src"

backend_files = {}
frontend_files = {}

# ============================================================
# BACKEND
# ============================================================

backend_files["app/models/user.py"] = '''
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
'''

backend_files["app/models/inventory.py"] = '''
from sqlalchemy import Column, Integer, String, Text, Float, DateTime, Enum, ForeignKey, Date, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
import enum


class SerieStatut(str, enum.Enum):
    disponible = "disponible"
    transfere = "transfere"
    injecte = "injecte"


class TransfertDirection(str, enum.Enum):
    entrepot_to_commercial = "entrepot_to_commercial"
    commercial_to_pos = "commercial_to_pos"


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
    categorie_id = Column(Integer, ForeignKey("categories.id"), nullable=True)

    prix_achat = Column(Float, nullable=True)
    prix_vente = Column(Float, nullable=True)
    prix_unitaire = Column(Float, nullable=True)

    unite = Column(String(50), nullable=True)
    emplacement = Column(String(200), nullable=True)
    fournisseur = Column(String(200), nullable=True)
    stock_minimum = Column(Integer, default=0)

    actif = Column(Boolean, default=True)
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
    destination_injection = Column(String(200), nullable=True)
    date_transfert = Column(Date, nullable=True)
    date_injection = Column(Date, nullable=True)
    notes = Column(Text, nullable=True)

    commercial_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    pos_client_id = Column(Integer, ForeignKey("clients.id"), nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    lot = relationship("Lot", back_populates="series")
    produit = relationship("Produit")
    client = relationship("Client", foreign_keys=[client_id])
    commercial = relationship("User", foreign_keys=[commercial_id])
    pos_client = relationship("Client", foreign_keys=[pos_client_id])


class Transfert(Base):
    __tablename__ = "transferts"

    id = Column(Integer, primary_key=True, index=True)
    numero = Column(String(50), unique=True, nullable=False, index=True)
    direction = Column(Enum(TransfertDirection), nullable=False)

    produit_id = Column(Integer, ForeignKey("produits.id"), nullable=False)
    lot_id = Column(Integer, ForeignKey("lots.id"), nullable=True)

    from_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    to_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    to_client_id = Column(Integer, ForeignKey("clients.id"), nullable=True)

    quantite = Column(Integer, nullable=False)
    series_ids = Column(Text, nullable=True)

    date_transfert = Column(Date, nullable=False)
    notes = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    produit = relationship("Produit")
    lot = relationship("Lot")
    from_user = relationship("User", foreign_keys=[from_user_id])
    to_user = relationship("User", foreign_keys=[to_user_id])
    to_client = relationship("Client", foreign_keys=[to_client_id])
'''

backend_files["app/schemas/inventory.py"] = '''
from pydantic import BaseModel, model_validator
from typing import Optional, List
from datetime import date, datetime
from enum import Enum


class SerieStatut(str, Enum):
    disponible = "disponible"
    transfere = "transfere"
    injecte = "injecte"


class TransfertDirection(str, Enum):
    entrepot_to_commercial = "entrepot_to_commercial"
    commercial_to_pos = "commercial_to_pos"


# ─── Categorie ───────────────────────────────────────────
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


# ─── Produit ─────────────────────────────────────────────
class ProduitCreate(BaseModel):
    nom: str
    description: Optional[str] = None
    reference: Optional[str] = None
    code_barres: Optional[str] = None
    categorie_id: Optional[int] = None
    prix_achat: Optional[float] = None
    prix_vente: Optional[float] = None
    prix_unitaire: Optional[float] = None
    unite: Optional[str] = None
    emplacement: Optional[str] = None
    fournisseur: Optional[str] = None
    stock_minimum: Optional[int] = 0


class ProduitUpdate(BaseModel):
    nom: Optional[str] = None
    description: Optional[str] = None
    reference: Optional[str] = None
    code_barres: Optional[str] = None
    categorie_id: Optional[int] = None
    prix_achat: Optional[float] = None
    prix_vente: Optional[float] = None
    prix_unitaire: Optional[float] = None
    unite: Optional[str] = None
    emplacement: Optional[str] = None
    fournisseur: Optional[str] = None
    stock_minimum: Optional[int] = None
    actif: Optional[bool] = None


class ProduitResponse(BaseModel):
    id: int
    nom: str
    description: Optional[str] = None
    reference: Optional[str] = None
    code_barres: Optional[str] = None
    categorie_id: Optional[int] = None
    prix_achat: Optional[float] = None
    prix_vente: Optional[float] = None
    prix_unitaire: Optional[float] = None
    unite: Optional[str] = None
    emplacement: Optional[str] = None
    fournisseur: Optional[str] = None
    stock_minimum: Optional[int] = None
    actif: bool = True
    created_at: datetime
    updated_at: Optional[datetime] = None
    class Config:
        from_attributes = True


class ProduitListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    results: List[ProduitResponse]


# ─── Lot ─────────────────────────────────────────────────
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
    pos_client_id: Optional[int] = None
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
    destination_injection: Optional[str] = None
    date_transfert: Optional[date] = None
    date_injection: Optional[date] = None
    notes: Optional[str] = None


class SerieListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    results: List[SerieResponse]


# ─── Transfert ───────────────────────────────────────────
class TransfertCreate(BaseModel):
    direction: TransfertDirection
    produit_id: int
    lot_id: Optional[int] = None
    to_user_id: Optional[int] = None
    to_client_id: Optional[int] = None
    series_numeros: List[str]
    date_transfert: date
    notes: Optional[str] = None


class TransfertResponse(BaseModel):
    id: int
    numero: str
    direction: TransfertDirection
    produit_id: int
    lot_id: Optional[int] = None
    from_user_id: Optional[int] = None
    to_user_id: Optional[int] = None
    to_client_id: Optional[int] = None
    quantite: int
    series_ids: Optional[str] = None
    date_transfert: date
    notes: Optional[str] = None
    created_at: datetime
    class Config:
        from_attributes = True


class TransfertListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    results: List[TransfertResponse]
'''

backend_files["app/routes/inventory.py"] = '''
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional, List
from datetime import date
from app.database import get_db
from app.models.inventory import Categorie, Produit, Lot, Serie, SerieStatut, Transfert, TransfertDirection
from app.models.user import User
from app.schemas.inventory import (
    CategorieCreate, CategorieResponse,
    ProduitCreate, ProduitUpdate, ProduitResponse, ProduitListResponse,
    LotCreate, LotResponse, LotSummaryResponse,
    SerieUpdate, SerieResponse, SerieListResponse,
    TransfertCreate, TransfertResponse, TransfertListResponse,
)
from app.utils.auth import get_current_user

router = APIRouter(prefix="/inventaire", tags=["Inventaire"])


def can_transfer(user: User) -> bool:
    if user.is_admin:
        return True
    if user.is_commercial:
        return True
    perms = user.permissions or {}
    return perms.get("transferts", False)


def generer_numero_transfert(db: Session) -> str:
    from datetime import date
    annee = date.today().year
    count = db.query(Transfert).filter(
        Transfert.numero.like(f"TRF-{annee}-%")
    ).count()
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
            Produit.description.ilike(f"%{search}%")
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

    lot = Lot(
        produit_id=lot_in.produit_id,
        kit_debut=lot_in.kit_debut,
        kit_fin=lot_in.kit_fin,
        quantite=quantite,
        date_lot=lot_in.date_lot,
        notes=lot_in.notes,
    )
    db.add(lot)
    db.flush()

    series = [
        Serie(
            lot_id=lot.id,
            produit_id=lot_in.produit_id,
            numero=str(i).zfill(pad),
            statut=SerieStatut.disponible,
        )
        for i in range(debut, fin + 1)
    ]
    db.bulk_save_objects(series)
    db.commit()
    db.refresh(lot)

    return {
        **lot.__dict__,
        "total_disponible": quantite,
        "total_transfere": 0,
        "total_injecte": 0,
    }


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
    trf_in: TransfertCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not can_transfer(current_user):
        raise HTTPException(status_code=403, detail="Permission de transfert requise. Seuls Admin et Commercial peuvent effectuer des transferts.")

    # Validate direction permissions
    if trf_in.direction == TransfertDirection.commercial_to_pos:
        if not current_user.is_admin and not current_user.is_commercial:
            raise HTTPException(status_code=403, detail="Seul un commercial peut transferer vers un POS.")

    # Fetch series
    series = db.query(Serie).filter(Serie.numero.in_(trf_in.series_numeros)).all()
    if len(series) != len(trf_in.series_numeros):
        found = {s.numero for s in series}
        missing = [n for n in trf_in.series_numeros if n not in found]
        raise HTTPException(status_code=404, detail=f"Series introuvables: {missing}")

    # Validate statuts
    for serie in series:
        if trf_in.direction == TransfertDirection.entrepot_to_commercial:
            if serie.statut != SerieStatut.disponible:
                raise HTTPException(status_code=400, detail=f"Serie {serie.numero} n est pas disponible (statut: {serie.statut})")
        elif trf_in.direction == TransfertDirection.commercial_to_pos:
            if serie.statut != SerieStatut.transfere:
                raise HTTPException(status_code=400, detail=f"Serie {serie.numero} n est pas chez un commercial (statut: {serie.statut})")

    numero = generer_numero_transfert(db)

    # Update series
    for serie in series:
        serie.statut = SerieStatut.transfere if trf_in.direction == TransfertDirection.entrepot_to_commercial else SerieStatut.injecte
        serie.date_transfert = trf_in.date_transfert

        if trf_in.direction == TransfertDirection.entrepot_to_commercial:
            serie.commercial_id = trf_in.to_user_id
            serie.destination_injection = None

        elif trf_in.direction == TransfertDirection.commercial_to_pos:
            serie.pos_client_id = trf_in.to_client_id
            serie.date_injection = trf_in.date_transfert
            if trf_in.to_client_id:
                from app.models.client import Client
                pos = db.query(Client).filter(Client.id == trf_in.to_client_id).first()
                if pos:
                    serie.destination_injection = pos.nom_pos or pos.nom

    series_ids_str = ",".join([str(s.id) for s in series])

    transfert = Transfert(
        numero=numero,
        direction=trf_in.direction,
        produit_id=trf_in.produit_id,
        lot_id=trf_in.lot_id,
        from_user_id=current_user.id,
        to_user_id=trf_in.to_user_id,
        to_client_id=trf_in.to_client_id,
        quantite=len(series),
        series_ids=series_ids_str,
        date_transfert=trf_in.date_transfert,
        notes=trf_in.notes,
    )
    db.add(transfert)
    db.commit()
    db.refresh(transfert)
    return transfert


@router.get("/transferts", response_model=TransfertListResponse)
def get_transferts(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    direction: Optional[TransfertDirection] = Query(None),
    produit_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Transfert)
    if direction:
        query = query.filter(Transfert.direction == direction)
    if produit_id:
        query = query.filter(Transfert.produit_id == produit_id)

    if not current_user.is_admin:
        query = query.filter(
            (Transfert.from_user_id == current_user.id) |
            (Transfert.to_user_id == current_user.id)
        )

    total = query.count()
    transferts = query.order_by(Transfert.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return {"total": total, "page": page, "page_size": page_size, "results": transferts}


@router.get("/transferts/{transfert_id}", response_model=TransfertResponse)
def get_transfert(transfert_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    transfert = db.query(Transfert).filter(Transfert.id == transfert_id).first()
    if not transfert:
        raise HTTPException(status_code=404, detail="Transfert introuvable")
    return transfert


@router.get("/commerciaux")
def get_commerciaux(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    commerciaux = db.query(User).filter(
        (User.is_commercial == True) | (User.is_admin == True)
    ).filter(User.is_active == True).all()
    return [{"id": u.id, "full_name": u.full_name, "email": u.email, "is_admin": u.is_admin} for u in commerciaux]
'''

backend_files["app/schemas/user.py"] = '''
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
    is_commercial: bool = False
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
'''

backend_files["app/routes/admin.py"] = '''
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
'''

# ============================================================
# FRONTEND
# ============================================================

frontend_files["pages/inventory/InventoryList.jsx"] = '''
import { useEffect, useState, useCallback } from "react"
import API from "../../api"
import SearchBar from "../../components/ui/SearchBar"
import Pagination from "../../components/ui/Pagination"
import Badge from "../../components/ui/Badge"
import Modal from "../../components/ui/Modal"
import { formatDate, formatMoney, getStatutBadge } from "../../utils/helpers"
import { sidebarEvents } from "../../components/layout/Sidebar"
import useAuthStore from "../../store/authStore"

const emptyProduit = {
  nom: "", description: "", reference: "", code_barres: "",
  categorie_id: "", prix_achat: "", prix_vente: "", prix_unitaire: "",
  unite: "", emplacement: "", fournisseur: "", stock_minimum: 0,
}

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
  const [posClients, setPosClients] = useState([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState("")
  const [loading, setLoading] = useState(true)
  const [modalOpen, setModalOpen] = useState(false)
  const [modalType, setModalType] = useState("")
  const [saving, setSaving] = useState(false)
  const [selectedProduit, setSelectedProduit] = useState(null)
  const [detailModal, setDetailModal] = useState(null)

  const [produitForm, setProduitForm] = useState(emptyProduit)
  const [editProduit, setEditProduit] = useState(null)
  const [lotForm, setLotForm] = useState({ produit_id: "", kit_debut: "", kit_fin: "", date_lot: "", notes: "" })
  const [categorieForm, setCategorieForm] = useState({ nom: "", description: "" })
  const [transfertForm, setTransfertForm] = useState({
    direction: "entrepot_to_commercial",
    produit_id: "", lot_id: "", to_user_id: "", to_client_id: "",
    series_numeros: [], date_transfert: new Date().toISOString().split("T")[0], notes: ""
  })
  const [serieSearch, setSerieSearch] = useState("")
  const [seriesDisponibles, setSeriesDisponibles] = useState([])
  const [seriesSelected, setSeriesSelected] = useState([])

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
    API.get("/clients/", { params: { page_size: 100, type: "pos" } }).then(({ data }) => setPosClients(data.results)).catch(() => {})
  }, [])

  useEffect(() => {
    sidebarEvents.on("new-produit", () => { setEditProduit(null); setProduitForm(emptyProduit); setModalType("produit"); setModalOpen(true) })
    sidebarEvents.on("new-lot", () => { setModalType("lot"); setModalOpen(true) })
  }, [])

  const quantite = lotForm.kit_debut && lotForm.kit_fin
    ? Math.max(0, parseInt(lotForm.kit_fin) - parseInt(lotForm.kit_debut) + 1) : 0

  const openEditProduit = (p) => {
    setEditProduit(p)
    setProduitForm({
      nom: p.nom || "", description: p.description || "", reference: p.reference || "",
      code_barres: p.code_barres || "", categorie_id: p.categorie_id || "",
      prix_achat: p.prix_achat || "", prix_vente: p.prix_vente || "",
      prix_unitaire: p.prix_unitaire || "", unite: p.unite || "",
      emplacement: p.emplacement || "", fournisseur: p.fournisseur || "",
      stock_minimum: p.stock_minimum || 0,
    })
    setModalType("produit")
    setModalOpen(true)
  }

  const handleSaveProduit = async () => {
    setSaving(true)
    try {
      const payload = { ...produitForm }
      if (!payload.prix_achat) delete payload.prix_achat
      if (!payload.prix_vente) delete payload.prix_vente
      if (!payload.prix_unitaire) delete payload.prix_unitaire
      if (!payload.categorie_id) delete payload.categorie_id
      if (editProduit) {
        await API.put("/inventaire/produits/" + editProduit.id, payload)
      } else {
        await API.post("/inventaire/produits", payload)
      }
      setModalOpen(false); setProduitForm(emptyProduit); setEditProduit(null); fetchData()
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

  const openTransfert = async () => {
    setSeriesSelected([])
    setSeriesDisponibles([])
    setTransfertForm({
      direction: "entrepot_to_commercial",
      produit_id: "", lot_id: "", to_user_id: "", to_client_id: "",
      series_numeros: [], date_transfert: new Date().toISOString().split("T")[0], notes: ""
    })
    setModalType("transfert")
    setModalOpen(true)
  }

  const loadSeriesForTransfert = async (lotId, direction) => {
    if (!lotId) return
    const statut = direction === "entrepot_to_commercial" ? "disponible" : "transfere"
    const { data } = await API.get("/inventaire/series", { params: { lot_id: lotId, statut, page_size: 200 } })
    setSeriesDisponibles(data.results)
  }

  const toggleSerie = (numero) => {
    setSeriesSelected((prev) =>
      prev.includes(numero) ? prev.filter((n) => n !== numero) : [...prev, numero]
    )
  }

  const selectAllSeries = () => {
    const filtered = seriesDisponibles.filter((s) =>
      !serieSearch || s.numero.includes(serieSearch)
    )
    setSeriesSelected(filtered.map((s) => s.numero))
  }

  const handleSaveTransfert = async () => {
    if (seriesSelected.length === 0) { alert("Selectionnez au moins une serie"); return }
    setSaving(true)
    try {
      const payload = {
        ...transfertForm,
        produit_id: parseInt(transfertForm.produit_id),
        lot_id: transfertForm.lot_id ? parseInt(transfertForm.lot_id) : null,
        to_user_id: transfertForm.to_user_id ? parseInt(transfertForm.to_user_id) : null,
        to_client_id: transfertForm.to_client_id ? parseInt(transfertForm.to_client_id) : null,
        series_numeros: seriesSelected,
      }
      await API.post("/inventaire/transferts", payload)
      setModalOpen(false); fetchData()
      alert("Transfert effectue avec succes — " + seriesSelected.length + " series")
    } catch (err) { alert(err.response?.data?.detail || "Erreur transfert") }
    finally { setSaving(false) }
  }

  const handleDeleteProduit = async (id) => {
    if (!window.confirm("Supprimer ce produit ?")) return
    await API.delete("/inventaire/produits/" + id); fetchData()
  }

  const handleDeleteLot = async (id) => {
    if (!window.confirm("Supprimer ce lot ?")) return
    await API.delete("/inventaire/lots/" + id); fetchData()
  }

  const filteredSeries = seriesDisponibles.filter((s) =>
    !serieSearch || s.numero.includes(serieSearch)
  )

  const tabs = [
    { key: "produits", label: "Produits", icon: "📦" },
    { key: "lots", label: "Lots", icon: "📋" },
    { key: "series", label: "Series", icon: "🔢" },
    { key: "transferts", label: "Transferts", icon: "🔄", restricted: !canTransfer },
  ]

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Inventaire</h1>
          <p className="text-gray-500 dark:text-gray-400 mt-1">{total} element(s)</p>
        </div>
        <div className="flex gap-2 flex-wrap">
          <button onClick={() => { setCategorieForm({ nom: "", description: "" }); setModalType("categorie"); setModalOpen(true) }} className="btn-secondary text-sm">+ Categorie</button>
          <button onClick={() => { setEditProduit(null); setProduitForm(emptyProduit); setModalType("produit"); setModalOpen(true) }} className="btn-secondary text-sm">+ Produit</button>
          <button onClick={() => { setModalType("lot"); setModalOpen(true) }} className="btn-secondary text-sm">+ Lot</button>
          {canTransfer && (
            <button onClick={openTransfert} className="btn-primary text-sm flex items-center gap-2">
              🔄 Nouveau Transfert
            </button>
          )}
        </div>
      </div>

      <div className="flex gap-1 border-b border-gray-200 dark:border-gray-800 overflow-x-auto">
        {tabs.filter((t) => !t.restricted).map((t) => (
          <button key={t.key} onClick={() => setTab(t.key)}
            className={"px-4 py-2.5 text-sm font-medium border-b-2 transition-colors flex items-center gap-2 whitespace-nowrap " +
              (tab === t.key ? "border-blue-600 text-blue-600 dark:text-blue-400" : "border-transparent text-gray-500 hover:text-gray-700 dark:hover:text-gray-300")}>
            {t.icon} {t.label}
          </button>
        ))}
      </div>

      {(tab === "produits" || tab === "series") && (
        <SearchBar value={search} onChange={setSearch} placeholder={tab === "produits" ? "Rechercher produit, reference, code-barres..." : "Rechercher numero de serie..."} />
      )}

      {/* PRODUITS */}
      {tab === "produits" && (
        <div className="card p-0 overflow-hidden">
          <table className="table">
            <thead>
              <tr>
                <th>Produit</th>
                <th>Reference</th>
                <th>Categorie</th>
                <th>Prix achat</th>
                <th>Prix vente</th>
                <th>Emplacement</th>
                <th>Stock min</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr><td colSpan={8} className="text-center py-12"><div className="flex justify-center"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600" /></div></td></tr>
              ) : produits.length === 0 ? (
                <tr><td colSpan={8} className="text-center py-12 text-gray-400">
                  <div className="flex flex-col items-center gap-2">
                    <span className="text-3xl">📦</span>
                    <p>Aucun produit</p>
                    <button onClick={() => { setEditProduit(null); setProduitForm(emptyProduit); setModalType("produit"); setModalOpen(true) }} className="btn-primary text-sm mt-2">Creer le premier produit</button>
                  </div>
                </td></tr>
              ) : produits.map((p) => (
                <tr key={p.id} onClick={() => setDetailModal({ type: "produit", data: p })} className="cursor-pointer">
                  <td>
                    <div className="font-medium text-gray-900 dark:text-white">{p.nom}</div>
                    {p.code_barres && <div className="text-xs text-gray-400">CB: {p.code_barres}</div>}
                    {p.fournisseur && <div className="text-xs text-gray-400">{p.fournisseur}</div>}
                  </td>
                  <td><code className="text-xs bg-gray-100 dark:bg-gray-800 px-2 py-1 rounded">{p.reference || "—"}</code></td>
                  <td>{categories.find((c) => c.id === p.categorie_id)?.nom || <span className="text-gray-400">—</span>}</td>
                  <td className="text-gray-600 dark:text-gray-400">{p.prix_achat ? formatMoney(p.prix_achat) : "—"}</td>
                  <td className="font-medium text-green-600">{p.prix_vente ? formatMoney(p.prix_vente) : "—"}</td>
                  <td className="text-gray-500 text-sm">{p.emplacement || "—"}</td>
                  <td>{p.stock_minimum > 0 ? <span className="text-xs bg-yellow-100 dark:bg-yellow-900/30 text-yellow-700 px-2 py-1 rounded">{p.stock_minimum}</span> : "—"}</td>
                  <td>
                    <div className="flex gap-2" onClick={(e) => e.stopPropagation()}>
                      <button onClick={() => openEditProduit(p)} className="btn-secondary px-3 py-1.5 text-xs">Modifier</button>
                      <button onClick={() => handleDeleteProduit(p.id)} className="btn-danger px-3 py-1.5 text-xs">Supprimer</button>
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

      {/* LOTS */}
      {tab === "lots" && (
        <div className="card p-0 overflow-hidden">
          <table className="table">
            <thead>
              <tr><th>Produit</th><th>Kit debut</th><th>Kit fin</th><th>Quantite</th><th>Disponible</th><th>Transfere</th><th>Injecte</th><th>Date lot</th><th>Actions</th></tr>
            </thead>
            <tbody>
              {loading ? (
                <tr><td colSpan={9} className="text-center py-12"><div className="flex justify-center"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600" /></div></td></tr>
              ) : lots.length === 0 ? (
                <tr><td colSpan={9} className="text-center py-12 text-gray-400">
                  <div className="flex flex-col items-center gap-2"><span className="text-3xl">📋</span><p>Aucun lot</p></div>
                </td></tr>
              ) : lots.map((l) => (
                <tr key={l.id} onClick={() => setDetailModal({ type: "lot", data: l })} className="cursor-pointer">
                  <td className="font-medium">{produits.find((p) => p.id === l.produit_id)?.nom || "Produit #" + l.produit_id}</td>
                  <td><code className="text-xs bg-gray-100 dark:bg-gray-800 px-2 py-1 rounded">{l.kit_debut}</code></td>
                  <td><code className="text-xs bg-gray-100 dark:bg-gray-800 px-2 py-1 rounded">{l.kit_fin}</code></td>
                  <td className="font-bold">{l.quantite}</td>
                  <td><span className="inline-flex items-center px-2 py-1 rounded-lg text-xs font-medium bg-green-100 dark:bg-green-900/30 text-green-700">{l.total_disponible}</span></td>
                  <td><span className="inline-flex items-center px-2 py-1 rounded-lg text-xs font-medium bg-yellow-100 dark:bg-yellow-900/30 text-yellow-700">{l.total_transfere}</span></td>
                  <td><span className="inline-flex items-center px-2 py-1 rounded-lg text-xs font-medium bg-blue-100 dark:bg-blue-900/30 text-blue-700">{l.total_injecte}</span></td>
                  <td className="text-gray-500">{formatDate(l.date_lot)}</td>
                  <td onClick={(e) => e.stopPropagation()}>
                    <button onClick={() => handleDeleteLot(l.id)} className="btn-danger px-3 py-1.5 text-xs">Supprimer</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* SERIES */}
      {tab === "series" && (
        <div className="card p-0 overflow-hidden">
          <table className="table">
            <thead>
              <tr><th>Numero</th><th>Statut</th><th>Commercial</th><th>POS destination</th><th>Date transfert</th><th>Date injection</th><th>Notes</th></tr>
            </thead>
            <tbody>
              {loading ? (
                <tr><td colSpan={7} className="text-center py-12"><div className="flex justify-center"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600" /></div></td></tr>
              ) : series.length === 0 ? (
                <tr><td colSpan={7} className="text-center py-12 text-gray-400"><div className="flex flex-col items-center gap-2"><span className="text-3xl">🔢</span><p>Aucune serie</p></div></td></tr>
              ) : series.map((s) => (
                <tr key={s.id} onClick={() => setDetailModal({ type: "serie", data: s })} className="cursor-pointer">
                  <td><code className="text-sm font-mono font-bold">{s.numero}</code></td>
                  <td><Badge statut={s.statut} variant={getStatutBadge(s.statut)} /></td>
                  <td className="text-gray-500">{commerciaux.find((c) => c.id === s.commercial_id)?.full_name || "—"}</td>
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

      {/* TRANSFERTS */}
      {tab === "transferts" && (
        <div className="card p-0 overflow-hidden">
          <table className="table">
            <thead>
              <tr><th>Numero</th><th>Direction</th><th>Produit</th><th>Quantite</th><th>De</th><th>Vers</th><th>Date</th><th>Notes</th></tr>
            </thead>
            <tbody>
              {loading ? (
                <tr><td colSpan={8} className="text-center py-12"><div className="flex justify-center"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600" /></div></td></tr>
              ) : transferts.length === 0 ? (
                <tr><td colSpan={8} className="text-center py-12 text-gray-400"><div className="flex flex-col items-center gap-2"><span className="text-3xl">🔄</span><p>Aucun transfert</p></div></td></tr>
              ) : transferts.map((t) => (
                <tr key={t.id} onClick={() => setDetailModal({ type: "transfert", data: t })} className="cursor-pointer">
                  <td className="font-medium text-blue-600">{t.numero}</td>
                  <td>
                    <span className={"inline-flex items-center px-2 py-1 rounded-lg text-xs font-medium " + (t.direction === "entrepot_to_commercial" ? "bg-purple-100 text-purple-700" : "bg-orange-100 text-orange-700")}>
                      {t.direction === "entrepot_to_commercial" ? "Entrepot → Commercial" : "Commercial → POS"}
                    </span>
                  </td>
                  <td>{produits.find((p) => p.id === t.produit_id)?.nom || "#" + t.produit_id}</td>
                  <td className="font-bold">{t.quantite}</td>
                  <td className="text-gray-500">{commerciaux.find((c) => c.id === t.from_user_id)?.full_name || "Systeme"}</td>
                  <td className="text-gray-500">{
                    t.to_user_id ? (commerciaux.find((c) => c.id === t.to_user_id)?.full_name || "#" + t.to_user_id) :
                    t.to_client_id ? (posClients.find((c) => c.id === t.to_client_id)?.nom_pos || "#" + t.to_client_id) : "—"
                  }</td>
                  <td>{formatDate(t.date_transfert)}</td>
                  <td className="text-gray-400 text-xs">{t.notes || "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <div className="px-6 py-4 border-t border-gray-100 dark:border-gray-800">
            <Pagination page={page} pageSize={20} total={total} onPageChange={setPage} />
          </div>
        </div>
      )}

      {/* MODAL PRODUIT */}
      <Modal isOpen={modalOpen && modalType === "produit"} onClose={() => setModalOpen(false)} title={editProduit ? "Modifier — " + editProduit.nom : "Nouveau produit"} size="lg">
        <div className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <div className="col-span-2"><label className="label">Nom *</label><input className="input" value={produitForm.nom} onChange={(e) => setProduitForm({ ...produitForm, nom: e.target.value })} placeholder="Nom du produit" /></div>
            <div><label className="label">Reference</label><input className="input" value={produitForm.reference} onChange={(e) => setProduitForm({ ...produitForm, reference: e.target.value })} placeholder="REF-001" /></div>
            <div><label className="label">Code-barres</label><input className="input" value={produitForm.code_barres} onChange={(e) => setProduitForm({ ...produitForm, code_barres: e.target.value })} placeholder="EAN13..." /></div>
          </div>
          <div className="col-span-2"><label className="label">Description</label><textarea className="input" rows={2} value={produitForm.description} onChange={(e) => setProduitForm({ ...produitForm, description: e.target.value })} /></div>
          <div className="grid grid-cols-3 gap-4">
            <div><label className="label">Prix achat (TND)</label><input className="input" type="number" step="0.001" value={produitForm.prix_achat} onChange={(e) => setProduitForm({ ...produitForm, prix_achat: e.target.value })} /></div>
            <div><label className="label">Prix vente (TND)</label><input className="input" type="number" step="0.001" value={produitForm.prix_vente} onChange={(e) => setProduitForm({ ...produitForm, prix_vente: e.target.value })} /></div>
            <div><label className="label">Prix unitaire (TND)</label><input className="input" type="number" step="0.001" value={produitForm.prix_unitaire} onChange={(e) => setProduitForm({ ...produitForm, prix_unitaire: e.target.value })} /></div>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div><label className="label">Unite</label><input className="input" value={produitForm.unite} onChange={(e) => setProduitForm({ ...produitForm, unite: e.target.value })} placeholder="piece, kg, litre..." /></div>
            <div><label className="label">Stock minimum</label><input className="input" type="number" value={produitForm.stock_minimum} onChange={(e) => setProduitForm({ ...produitForm, stock_minimum: parseInt(e.target.value) || 0 })} /></div>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div><label className="label">Emplacement</label><input className="input" value={produitForm.emplacement} onChange={(e) => setProduitForm({ ...produitForm, emplacement: e.target.value })} placeholder="Rayon A, Etagere 3..." /></div>
            <div><label className="label">Fournisseur</label><input className="input" value={produitForm.fournisseur} onChange={(e) => setProduitForm({ ...produitForm, fournisseur: e.target.value })} /></div>
          </div>
          <div>
            <label className="label">Categorie</label>
            <select className="input" value={produitForm.categorie_id} onChange={(e) => setProduitForm({ ...produitForm, categorie_id: e.target.value })}>
              <option value="">Sans categorie</option>
              {categories.map((c) => <option key={c.id} value={c.id}>{c.nom}</option>)}
            </select>
          </div>
          <div className="flex justify-end gap-3 pt-2 border-t border-gray-100 dark:border-gray-800">
            <button onClick={() => setModalOpen(false)} className="btn-secondary">Annuler</button>
            <button onClick={handleSaveProduit} disabled={saving || !produitForm.nom} className="btn-primary">{saving ? "Enregistrement..." : editProduit ? "Modifier" : "Creer"}</button>
          </div>
        </div>
      </Modal>

      {/* MODAL LOT */}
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
              <p className="text-sm text-blue-700 dark:text-blue-300 font-medium">{quantite} series seront generees ({lotForm.kit_debut} → {lotForm.kit_fin})</p>
            </div>
          )}
          <div><label className="label">Date du lot</label><input className="input" type="date" value={lotForm.date_lot} onChange={(e) => setLotForm({ ...lotForm, date_lot: e.target.value })} /></div>
          <div><label className="label">Notes</label><textarea className="input" rows={2} value={lotForm.notes} onChange={(e) => setLotForm({ ...lotForm, notes: e.target.value })} /></div>
          <div className="flex justify-end gap-3 pt-2 border-t border-gray-100 dark:border-gray-800">
            <button onClick={() => setModalOpen(false)} className="btn-secondary">Annuler</button>
            <button onClick={handleSaveLot} disabled={saving || !lotForm.produit_id || !lotForm.kit_debut || !lotForm.kit_fin} className="btn-primary">{saving ? "Generation..." : "Creer (" + quantite + " series)"}</button>
          </div>
        </div>
      </Modal>

      {/* MODAL CATEGORIE */}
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

      {/* MODAL TRANSFERT */}
      <Modal isOpen={modalOpen && modalType === "transfert"} onClose={() => setModalOpen(false)} title="Nouveau Transfert" size="xl">
        <div className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="label">Direction *</label>
              <select className="input" value={transfertForm.direction}
                onChange={(e) => {
                  setTransfertForm({ ...transfertForm, direction: e.target.value, to_user_id: "", to_client_id: "" })
                  setSeriesSelected([])
                  setSeriesDisponibles([])
                }}>
                <option value="entrepot_to_commercial">Entrepot → Commercial</option>
                <option value="commercial_to_pos">Commercial → POS</option>
              </select>
            </div>
            <div>
              <label className="label">Produit *</label>
              <select className="input" value={transfertForm.produit_id}
                onChange={(e) => {
                  setTransfertForm({ ...transfertForm, produit_id: e.target.value, lot_id: "" })
                  setSeriesSelected([])
                  setSeriesDisponibles([])
                }}>
                <option value="">Selectionner un produit</option>
                {produits.map((p) => <option key={p.id} value={p.id}>{p.nom}</option>)}
              </select>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="label">Lot *</label>
              <select className="input" value={transfertForm.lot_id}
                onChange={(e) => {
                  setTransfertForm({ ...transfertForm, lot_id: e.target.value })
                  setSeriesSelected([])
                  if (e.target.value) loadSeriesForTransfert(e.target.value, transfertForm.direction)
                }}>
                <option value="">Selectionner un lot</option>
                {lots.filter((l) => !transfertForm.produit_id || l.produit_id === parseInt(transfertForm.produit_id)).map((l) => (
                  <option key={l.id} value={l.id}>{l.kit_debut} - {l.kit_fin} ({l.total_disponible} dispos)</option>
                ))}
              </select>
            </div>
            <div>
              <label className="label">Date transfert *</label>
              <input className="input" type="date" value={transfertForm.date_transfert} onChange={(e) => setTransfertForm({ ...transfertForm, date_transfert: e.target.value })} />
            </div>
          </div>

          {transfertForm.direction === "entrepot_to_commercial" ? (
            <div>
              <label className="label">Commercial destinataire *</label>
              <select className="input" value={transfertForm.to_user_id} onChange={(e) => setTransfertForm({ ...transfertForm, to_user_id: e.target.value })}>
                <option value="">Selectionner un commercial</option>
                {commerciaux.filter((c) => c.id !== user?.id || user?.is_admin).map((c) => (
                  <option key={c.id} value={c.id}>{c.full_name} {c.is_admin ? "(Admin)" : ""}</option>
                ))}
              </select>
            </div>
          ) : (
            <div>
              <label className="label">POS destinataire *</label>
              <select className="input" value={transfertForm.to_client_id} onChange={(e) => setTransfertForm({ ...transfertForm, to_client_id: e.target.value })}>
                <option value="">Selectionner un POS</option>
                {posClients.map((c) => <option key={c.id} value={c.id}>{c.nom_pos} {c.code_pos ? "(" + c.code_pos + ")" : ""}</option>)}
              </select>
            </div>
          )}

          {seriesDisponibles.length > 0 && (
            <div>
              <div className="flex items-center justify-between mb-2">
                <label className="label mb-0">
                  Series disponibles ({filteredSeries.length}) — {seriesSelected.length} selectionnees
                </label>
                <div className="flex gap-2">
                  <button onClick={selectAllSeries} className="text-xs text-blue-600 hover:underline">Tout selectionner</button>
                  <span className="text-gray-300">|</span>
                  <button onClick={() => setSeriesSelected([])} className="text-xs text-red-500 hover:underline">Tout deselectionner</button>
                </div>
              </div>
              <input className="input mb-2 text-sm" placeholder="Filtrer series..." value={serieSearch} onChange={(e) => setSerieSearch(e.target.value)} />
              <div className="grid grid-cols-6 gap-1.5 max-h-48 overflow-y-auto p-3 bg-gray-50 dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700">
                {filteredSeries.map((s) => (
                  <button key={s.id} onClick={() => toggleSerie(s.numero)}
                    className={"px-2 py-1.5 rounded-lg text-xs font-mono border transition-all " +
                      (seriesSelected.includes(s.numero)
                        ? "bg-blue-600 text-white border-blue-600"
                        : "bg-white dark:bg-gray-700 text-gray-700 dark:text-gray-300 border-gray-200 dark:border-gray-600 hover:border-blue-400")}>
                    {s.numero}
                  </button>
                ))}
              </div>
              {seriesSelected.length > 0 && (
                <p className="text-xs text-blue-600 mt-1 font-medium">{seriesSelected.length} serie(s) selectionnee(s)</p>
              )}
            </div>
          )}

          {transfertForm.lot_id && seriesDisponibles.length === 0 && (
            <div className="p-3 bg-yellow-50 dark:bg-yellow-900/20 rounded-xl border border-yellow-200">
              <p className="text-sm text-yellow-700 dark:text-yellow-300">Aucune serie disponible pour ce lot dans cette direction.</p>
            </div>
          )}

          <div><label className="label">Notes</label><textarea className="input" rows={2} value={transfertForm.notes} onChange={(e) => setTransfertForm({ ...transfertForm, notes: e.target.value })} /></div>

          <div className="flex justify-end gap-3 pt-2 border-t border-gray-100 dark:border-gray-800">
            <button onClick={() => setModalOpen(false)} className="btn-secondary">Annuler</button>
            <button onClick={handleSaveTransfert}
              disabled={saving || !transfertForm.produit_id || !transfertForm.lot_id || seriesSelected.length === 0 ||
                (transfertForm.direction === "entrepot_to_commercial" && !transfertForm.to_user_id) ||
                (transfertForm.direction === "commercial_to_pos" && !transfertForm.to_client_id)}
              className="btn-primary min-w-[160px]">
              {saving ? "Transfert en cours..." : "Confirmer (" + seriesSelected.length + " series)"}
            </button>
          </div>
        </div>
      </Modal>

      {/* MODAL DETAIL PRODUIT */}
      {detailModal?.type === "produit" && (
        <Modal isOpen={true} onClose={() => setDetailModal(null)} title={"Produit — " + detailModal.data.nom} size="md">
          <div className="space-y-3">
            {[
              { label: "Reference", value: detailModal.data.reference },
              { label: "Code-barres", value: detailModal.data.code_barres },
              { label: "Description", value: detailModal.data.description },
              { label: "Categorie", value: categories.find((c) => c.id === detailModal.data.categorie_id)?.nom },
              { label: "Prix achat", value: detailModal.data.prix_achat ? formatMoney(detailModal.data.prix_achat) : null },
              { label: "Prix vente", value: detailModal.data.prix_vente ? formatMoney(detailModal.data.prix_vente) : null },
              { label: "Prix unitaire", value: detailModal.data.prix_unitaire ? formatMoney(detailModal.data.prix_unitaire) : null },
              { label: "Unite", value: detailModal.data.unite },
              { label: "Emplacement", value: detailModal.data.emplacement },
              { label: "Fournisseur", value: detailModal.data.fournisseur },
              { label: "Stock minimum", value: detailModal.data.stock_minimum },
            ].filter((i) => i.value).map(({ label, value }) => (
              <div key={label} className="flex justify-between py-2 border-b border-gray-100 dark:border-gray-800 last:border-0">
                <span className="text-sm text-gray-500">{label}</span>
                <span className="text-sm font-medium text-gray-900 dark:text-white">{value}</span>
              </div>
            ))}
            <div className="flex justify-end gap-3 pt-2">
              <button onClick={() => { openEditProduit(detailModal.data); setDetailModal(null) }} className="btn-primary text-sm">Modifier</button>
            </div>
          </div>
        </Modal>
      )}

      {/* MODAL DETAIL LOT */}
      {detailModal?.type === "lot" && (
        <Modal isOpen={true} onClose={() => setDetailModal(null)} title={"Lot — " + detailModal.data.kit_debut + " a " + detailModal.data.kit_fin} size="md">
          <div className="space-y-3">
            {[
              { label: "Produit", value: produits.find((p) => p.id === detailModal.data.produit_id)?.nom },
              { label: "Kit debut", value: detailModal.data.kit_debut },
              { label: "Kit fin", value: detailModal.data.kit_fin },
              { label: "Quantite totale", value: detailModal.data.quantite },
              { label: "Disponible", value: detailModal.data.total_disponible },
              { label: "Transfere", value: detailModal.data.total_transfere },
              { label: "Injecte", value: detailModal.data.total_injecte },
              { label: "Date lot", value: formatDate(detailModal.data.date_lot) },
              { label: "Notes", value: detailModal.data.notes },
            ].filter((i) => i.value !== null && i.value !== undefined).map(({ label, value }) => (
              <div key={label} className="flex justify-between py-2 border-b border-gray-100 dark:border-gray-800 last:border-0">
                <span className="text-sm text-gray-500">{label}</span>
                <span className="text-sm font-medium text-gray-900 dark:text-white">{value}</span>
              </div>
            ))}
          </div>
        </Modal>
      )}

      {/* MODAL DETAIL SERIE */}
      {detailModal?.type === "serie" && (
        <Modal isOpen={true} onClose={() => setDetailModal(null)} title={"Serie — " + detailModal.data.numero} size="md">
          <div className="space-y-3">
            <div className="flex justify-center mb-4">
              <Badge statut={detailModal.data.statut} variant={getStatutBadge(detailModal.data.statut)} />
            </div>
            {[
              { label: "Numero", value: detailModal.data.numero },
              { label: "Statut", value: detailModal.data.statut },
              { label: "Commercial", value: commerciaux.find((c) => c.id === detailModal.data.commercial_id)?.full_name },
              { label: "Destination POS", value: detailModal.data.destination_injection },
              { label: "Date transfert", value: formatDate(detailModal.data.date_transfert) },
              { label: "Date injection", value: formatDate(detailModal.data.date_injection) },
              { label: "Notes", value: detailModal.data.notes },
            ].filter((i) => i.value).map(({ label, value }) => (
              <div key={label} className="flex justify-between py-2 border-b border-gray-100 dark:border-gray-800 last:border-0">
                <span className="text-sm text-gray-500">{label}</span>
                <span className="text-sm font-medium text-gray-900 dark:text-white">{value}</span>
              </div>
            ))}
          </div>
        </Modal>
      )}

      {/* MODAL DETAIL TRANSFERT */}
      {detailModal?.type === "transfert" && (
        <Modal isOpen={true} onClose={() => setDetailModal(null)} title={"Transfert — " + detailModal.data.numero} size="md">
          <div className="space-y-3">
            <div className="flex justify-center mb-4">
              <span className={"inline-flex items-center px-3 py-1.5 rounded-full text-sm font-medium " + (detailModal.data.direction === "entrepot_to_commercial" ? "bg-purple-100 text-purple-700" : "bg-orange-100 text-orange-700")}>
                {detailModal.data.direction === "entrepot_to_commercial" ? "Entrepot → Commercial" : "Commercial → POS"}
              </span>
            </div>
            {[
              { label: "Numero", value: detailModal.data.numero },
              { label: "Produit", value: produits.find((p) => p.id === detailModal.data.produit_id)?.nom },
              { label: "Quantite", value: detailModal.data.quantite + " serie(s)" },
              { label: "De", value: commerciaux.find((c) => c.id === detailModal.data.from_user_id)?.full_name },
              { label: "Vers commercial", value: detailModal.data.to_user_id ? (commerciaux.find((c) => c.id === detailModal.data.to_user_id)?.full_name) : null },
              { label: "Vers POS", value: detailModal.data.to_client_id ? (posClients.find((c) => c.id === detailModal.data.to_client_id)?.nom_pos) : null },
              { label: "Date", value: formatDate(detailModal.data.date_transfert) },
              { label: "Notes", value: detailModal.data.notes },
              { label: "Series IDs", value: detailModal.data.series_ids },
            ].filter((i) => i.value).map(({ label, value }) => (
              <div key={label} className="flex justify-between py-2 border-b border-gray-100 dark:border-gray-800 last:border-0">
                <span className="text-sm text-gray-500">{label}</span>
                <span className="text-sm font-medium text-gray-900 dark:text-white">{value}</span>
              </div>
            ))}
          </div>
        </Modal>
      )}
    </div>
  )
}
'''

frontend_files["pages/transactions/TransactionsList.jsx"] = '''
import { useEffect, useState, useCallback } from "react"
import API from "../../api"
import Pagination from "../../components/ui/Pagination"
import Badge from "../../components/ui/Badge"
import Modal from "../../components/ui/Modal"
import { formatDateTime, formatMoney, getStatutLabel } from "../../utils/helpers"

export default function TransactionsList() {
  const [transactions, setTransactions] = useState([])
  const [clients, setClients] = useState([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [loading, setLoading] = useState(true)
  const [clientFilter, setClientFilter] = useState("")
  const [typeFilter, setTypeFilter] = useState("")
  const [selected, setSelected] = useState(null)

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
  useEffect(() => { setPage(1) }, [clientFilter, typeFilter])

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
          <thead>
            <tr><th>Type</th><th>Client</th><th>Description</th><th>Montant</th><th>Date</th></tr>
          </thead>
          <tbody>
            {loading ? (
              <tr><td colSpan={5} className="text-center py-12"><div className="flex justify-center"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600" /></div></td></tr>
            ) : transactions.length === 0 ? (
              <tr><td colSpan={5} className="text-center py-12 text-gray-400">
                <div className="flex flex-col items-center gap-2"><span className="text-3xl">📋</span><p>Aucune transaction</p></div>
              </td></tr>
            ) : transactions.map((t) => (
              <tr key={t.id} onClick={() => setSelected(t)} className="cursor-pointer">
                <td><Badge statut={t.type} variant={typeBadge(t.type)} label={getStatutLabel(t.type)} /></td>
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

      {/* DETAIL MODAL */}
      <Modal isOpen={!!selected} onClose={() => setSelected(null)} title={"Transaction #" + selected?.id} size="sm">
        {selected && (
          <div className="space-y-3">
            <div className="flex justify-center mb-4">
              <Badge statut={selected.type} variant={typeBadge(selected.type)} label={getStatutLabel(selected.type)} />
            </div>
            {[
              { label: "ID", value: "#" + selected.id },
              { label: "Type", value: getStatutLabel(selected.type) },
              { label: "Client", value: clientName(selected.client_id) },
              { label: "Description", value: selected.description },
              { label: "Montant", value: selected.montant ? formatMoney(selected.montant) : null },
              { label: "Reference", value: selected.reference_type ? selected.reference_type + " #" + selected.reference_id : null },
              { label: "Date", value: formatDateTime(selected.created_at) },
            ].filter((i) => i.value).map(({ label, value }) => (
              <div key={label} className="flex justify-between py-2 border-b border-gray-100 dark:border-gray-800 last:border-0">
                <span className="text-sm text-gray-500">{label}</span>
                <span className="text-sm font-medium text-gray-900 dark:text-white text-right max-w-xs">{value}</span>
              </div>
            ))}
          </div>
        )}
      </Modal>
    </div>
  )
}
'''

frontend_files["pages/admin/AdminUsers.jsx"] = '''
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
  permissions: {
    clients: false, inventaire: false, factures: false, paiements: false,
    tickets: false, documents: false, transactions: false, transferts: false,
  },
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
    setLoading(true)
    setError(null)
    try {
      const { data } = await API.get("/admin/users")
      setUsers(Array.isArray(data) ? data : [])
    } catch (err) {
      setError(err.response?.data?.detail || "Erreur de chargement")
    } finally { setLoading(false) }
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
      const payload = {
        full_name: form.full_name, email: form.email,
        is_admin: form.is_admin, is_commercial: form.is_commercial,
        permissions: form.permissions,
      }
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
  const toggleAll = (val) => {
    const perms = {}
    MODULES.forEach((m) => { perms[m.key] = val })
    setForm({ ...form, permissions: perms })
  }

  const getRoleLabel = (u) => {
    if (u.is_admin) return { label: "Admin", color: "bg-purple-100 dark:bg-purple-900/30 text-purple-700 dark:text-purple-300" }
    if (u.is_commercial) return { label: "Commercial", color: "bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-300" }
    return { label: "Utilisateur", color: "bg-gray-100 dark:bg-gray-800 text-gray-700 dark:text-gray-300" }
  }

  const permCount = (u) => {
    if (u.is_admin) return MODULES.length
    return MODULES.filter((m) => u.permissions?.[m.key]).length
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
          <p className="text-red-600 dark:text-red-400 text-sm font-medium">Erreur : {error}</p>
          <button onClick={fetchUsers} className="text-red-500 text-sm underline mt-1">Reessayer</button>
        </div>
      )}

      {loading ? (
        <div className="flex items-center justify-center h-48">
          <div className="animate-spin rounded-full h-10 w-10 border-b-2 border-blue-600" />
        </div>
      ) : (
        <div className="grid gap-4">
          {users.length === 0 ? (
            <div className="card text-center py-12">
              <p className="text-gray-400">Aucun utilisateur</p>
              <button onClick={openCreate} className="btn-primary mt-4">Creer le premier utilisateur</button>
            </div>
          ) : users.map((u) => {
            const role = getRoleLabel(u)
            return (
              <div key={u.id} className={"card border-l-4 " + (u.is_admin ? "border-l-purple-500" : u.is_commercial ? "border-l-blue-500" : u.is_active ? "border-l-green-400" : "border-l-gray-300")}>
                <div className="flex items-start justify-between gap-4">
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
                      <p className="text-xs text-gray-400 mt-0.5">Cree le {formatDateTime(u.created_at)}</p>
                    </div>
                  </div>
                  <div className="flex items-center gap-2 flex-shrink-0 flex-wrap justify-end">
                    <button onClick={() => openEdit(u)} className="btn-secondary px-3 py-1.5 text-xs">Modifier</button>
                    <button onClick={() => handleToggle(u)} className={"px-3 py-1.5 text-xs rounded-lg font-medium transition-colors " + (u.is_active ? "bg-yellow-100 text-yellow-700 hover:bg-yellow-200" : "bg-green-100 text-green-700 hover:bg-green-200")}>
                      {u.is_active ? "Desactiver" : "Activer"}
                    </button>
                    <button onClick={() => handleDelete(u)} className="btn-danger px-3 py-1.5 text-xs">Supprimer</button>
                  </div>
                </div>

                <div className="mt-4 pt-4 border-t border-gray-100 dark:border-gray-800">
                  <p className="text-xs font-medium text-gray-500 dark:text-gray-400 mb-2">
                    Modules autorises ({permCount(u)}/{MODULES.length})
                  </p>
                  <div className="flex flex-wrap gap-1.5">
                    {u.is_admin ? (
                      MODULES.map((m) => (
                        <span key={m.key} className="inline-flex items-center gap-1 px-2 py-1 rounded-lg text-xs font-medium bg-purple-50 dark:bg-purple-900/20 text-purple-700 dark:text-purple-300 border border-purple-200 dark:border-purple-800">
                          {m.icon} {m.label}
                        </span>
                      ))
                    ) : (
                      MODULES.map((m) => (
                        <span key={m.key} className={"inline-flex items-center gap-1 px-2 py-1 rounded-lg text-xs font-medium border " + (u.permissions?.[m.key] ? "bg-blue-50 dark:bg-blue-900/20 text-blue-700 dark:text-blue-300 border-blue-200 dark:border-blue-800" : "bg-gray-50 dark:bg-gray-800 text-gray-400 border-gray-200 dark:border-gray-700 opacity-50 line-through")}>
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

      <Modal isOpen={modalOpen} onClose={() => setModalOpen(false)} title={editUser ? "Modifier — " + editUser.full_name : "Nouvel utilisateur"} size="lg">
        <div className="space-y-5">
          <div className="grid grid-cols-2 gap-4">
            <div><label className="label">Nom complet *</label><input className="input" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} /></div>
            <div><label className="label">Email *</label><input className="input" type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} /></div>
          </div>
          <div>
            <label className="label">{editUser ? "Nouveau mot de passe (vide = inchange)" : "Mot de passe *"}</label>
            <input className="input" type="password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
          </div>

          <div className="p-4 bg-gray-50 dark:bg-gray-800 rounded-xl">
            <label className="label mb-3">Role</label>
            <div className="grid grid-cols-3 gap-3">
              <label className={"flex items-center gap-3 p-3 rounded-xl border cursor-pointer transition-colors " + (!form.is_admin && !form.is_commercial ? "border-gray-400 bg-gray-100 dark:bg-gray-700" : "border-gray-200 dark:border-gray-700")}>
                <input type="radio" checked={!form.is_admin && !form.is_commercial} onChange={() => setForm({ ...form, is_admin: false, is_commercial: false })} className="w-4 h-4" />
                <div><p className="text-sm font-medium">Utilisateur</p><p className="text-xs text-gray-400">Acces limite</p></div>
              </label>
              <label className={"flex items-center gap-3 p-3 rounded-xl border cursor-pointer transition-colors " + (form.is_commercial && !form.is_admin ? "border-blue-300 bg-blue-50 dark:bg-blue-900/20" : "border-gray-200 dark:border-gray-700")}>
                <input type="radio" checked={form.is_commercial && !form.is_admin} onChange={() => setForm({ ...form, is_admin: false, is_commercial: true })} className="w-4 h-4 accent-blue-600" />
                <div><p className="text-sm font-medium">Commercial</p><p className="text-xs text-gray-400">Peut transferer</p></div>
              </label>
              <label className={"flex items-center gap-3 p-3 rounded-xl border cursor-pointer transition-colors " + (form.is_admin ? "border-purple-300 bg-purple-50 dark:bg-purple-900/20" : "border-gray-200 dark:border-gray-700")}>
                <input type="radio" checked={form.is_admin} onChange={() => setForm({ ...form, is_admin: true, is_commercial: false })} className="w-4 h-4 accent-purple-600" />
                <div><p className="text-sm font-medium">Admin</p><p className="text-xs text-gray-400">Acces total</p></div>
              </label>
            </div>
          </div>

          {!form.is_admin && (
            <div>
              <div className="flex items-center justify-between mb-3">
                <label className="label mb-0">Permissions modules</label>
                <div className="flex gap-3">
                  <button onClick={() => toggleAll(true)} className="text-xs text-blue-600 hover:underline font-medium">Tout autoriser</button>
                  <span className="text-gray-300">|</span>
                  <button onClick={() => toggleAll(false)} className="text-xs text-red-500 hover:underline font-medium">Tout refuser</button>
                </div>
              </div>
              <div className="grid grid-cols-2 gap-2">
                {MODULES.map((m) => (
                  <label key={m.key} onClick={() => togglePerm(m.key)}
                    className={"flex items-center gap-3 p-3 rounded-xl border cursor-pointer transition-all " + (form.permissions[m.key] ? "border-blue-300 dark:border-blue-700 bg-blue-50 dark:bg-blue-900/20" : "border-gray-200 dark:border-gray-700 hover:bg-gray-50 dark:hover:bg-gray-800")}>
                    <div className={"w-5 h-5 rounded-md flex items-center justify-center flex-shrink-0 transition-colors " + (form.permissions[m.key] ? "bg-blue-600" : "bg-gray-200 dark:bg-gray-600")}>
                      {form.permissions[m.key] && (
                        <svg className="w-3 h-3 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={3} d="M5 13l4 4L19 7" />
                        </svg>
                      )}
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

          {form.is_commercial && !form.is_admin && (
            <div className="p-3 bg-blue-50 dark:bg-blue-900/20 rounded-xl border border-blue-200 dark:border-blue-800">
              <p className="text-sm text-blue-700 dark:text-blue-300 font-medium">Role commercial : peut effectuer des transferts Entrepot → Commercial → POS.</p>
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
'''

# Write all files
print("=== Creating backend files ===")
for path, content in backend_files.items():
    full_path = os.path.join(base_back, path)
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    with open(full_path, "w", encoding="utf-8") as f:
        f.write(content.strip())
    print(f"✅ {full_path}")

print("\n=== Creating frontend files ===")
for path, content in frontend_files.items():
    full_path = os.path.join(base_front, path)
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    with open(full_path, "w", encoding="utf-8") as f:
        f.write(content.strip())
    print(f"✅ {full_path}")

print("\n✅ All done! Now run:")
print("  cd backend && python -m uvicorn main:app --reload --port 8800")
print("  cd frontend && npm run dev")