import os

# ============================================================
# STEP 1 — SQL migrations
# ============================================================

sql_migrations = """
-- produits: nouvelles colonnes
ALTER TABLE produits ADD COLUMN IF NOT EXISTS code_barres VARCHAR(100) DEFAULT NULL;
ALTER TABLE produits ADD COLUMN IF NOT EXISTS prix_achat FLOAT DEFAULT NULL;
ALTER TABLE produits ADD COLUMN IF NOT EXISTS prix_vente FLOAT DEFAULT NULL;
ALTER TABLE produits ADD COLUMN IF NOT EXISTS unite VARCHAR(50) DEFAULT NULL;
ALTER TABLE produits ADD COLUMN IF NOT EXISTS emplacement VARCHAR(200) DEFAULT NULL;
ALTER TABLE produits ADD COLUMN IF NOT EXISTS fournisseur VARCHAR(200) DEFAULT NULL;
ALTER TABLE produits ADD COLUMN IF NOT EXISTS stock_minimum INT DEFAULT 0;
ALTER TABLE produits ADD COLUMN IF NOT EXISTS actif TINYINT(1) DEFAULT 1;
ALTER TABLE produits ADD COLUMN IF NOT EXISTS updated_at DATETIME DEFAULT NULL;

-- series: nouvelles colonnes
ALTER TABLE series ADD COLUMN IF NOT EXISTS commercial_id INT DEFAULT NULL;
ALTER TABLE series ADD COLUMN IF NOT EXISTS pos_client_id INT DEFAULT NULL;

-- users: nouvelle colonne
ALTER TABLE users ADD COLUMN IF NOT EXISTS is_commercial TINYINT(1) DEFAULT 0;

-- Créer table transferts si elle n'existe pas
CREATE TABLE IF NOT EXISTS transferts (
    id INT AUTO_INCREMENT PRIMARY KEY,
    numero VARCHAR(50) UNIQUE NOT NULL,
    direction ENUM('entrepot_to_commercial','commercial_to_pos') NOT NULL,
    produit_id INT NOT NULL,
    lot_id INT DEFAULT NULL,
    depot_id INT DEFAULT NULL,
    from_user_id INT DEFAULT NULL,
    to_user_id INT DEFAULT NULL,
    to_client_id INT DEFAULT NULL,
    quantite INT NOT NULL,
    series_ids TEXT DEFAULT NULL,
    date_transfert DATE NOT NULL,
    notes TEXT DEFAULT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (produit_id) REFERENCES produits(id),
    FOREIGN KEY (from_user_id) REFERENCES users(id),
    FOREIGN KEY (to_user_id) REFERENCES users(id),
    FOREIGN KEY (to_client_id) REFERENCES clients(id)
);

-- Créer table depots si elle n'existe pas
CREATE TABLE IF NOT EXISTS depots (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nom VARCHAR(200) NOT NULL,
    adresse TEXT DEFAULT NULL,
    responsable VARCHAR(200) DEFAULT NULL,
    actif TINYINT(1) DEFAULT 1,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Lier lots aux depots
ALTER TABLE lots ADD COLUMN IF NOT EXISTS depot_id INT DEFAULT NULL;
ALTER TABLE series ADD COLUMN IF NOT EXISTS depot_id INT DEFAULT NULL;
ALTER TABLE transferts ADD COLUMN IF NOT EXISTS depot_id INT DEFAULT NULL;

-- Insérer dépôt principal si vide
INSERT IGNORE INTO depots (id, nom, adresse, responsable) VALUES (1, 'Entrepot Principal', 'Siege social', 'Admin');
"""

# Écrire le SQL dans un fichier
with open("backend/migrate.sql", "w", encoding="utf-8") as f:
    f.write(sql_migrations)
print("✅ migrate.sql created")

# ============================================================
# STEP 2 — Backend files
# ============================================================

backend_files = {}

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


class Depot(Base):
    __tablename__ = "depots"

    id = Column(Integer, primary_key=True, index=True)
    nom = Column(String(200), nullable=False)
    adresse = Column(Text, nullable=True)
    responsable = Column(String(200), nullable=True)
    actif = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    lots = relationship("Lot", back_populates="depot")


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
    depot_id = Column(Integer, ForeignKey("depots.id"), nullable=True)
    kit_debut = Column(String(50), nullable=False)
    kit_fin = Column(String(50), nullable=False)
    quantite = Column(Integer, nullable=False)
    date_lot = Column(Date, nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    produit = relationship("Produit", back_populates="lots")
    depot = relationship("Depot", back_populates="lots")
    series = relationship("Serie", back_populates="lot", cascade="all, delete-orphan")


class Serie(Base):
    __tablename__ = "series"

    id = Column(Integer, primary_key=True, index=True)
    lot_id = Column(Integer, ForeignKey("lots.id"), nullable=False)
    produit_id = Column(Integer, ForeignKey("produits.id"), nullable=False)
    depot_id = Column(Integer, ForeignKey("depots.id"), nullable=True)
    numero = Column(String(50), nullable=False, index=True)
    statut = Column(Enum(SerieStatut), default=SerieStatut.disponible, nullable=False)

    client_id = Column(Integer, ForeignKey("clients.id"), nullable=True)
    commercial_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    pos_client_id = Column(Integer, ForeignKey("clients.id"), nullable=True)
    destination_injection = Column(String(200), nullable=True)
    date_transfert = Column(Date, nullable=True)
    date_injection = Column(Date, nullable=True)
    notes = Column(Text, nullable=True)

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
    depot_id = Column(Integer, ForeignKey("depots.id"), nullable=True)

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
    depot = relationship("Depot")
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


class DepotCreate(BaseModel):
    nom: str
    adresse: Optional[str] = None
    responsable: Optional[str] = None


class DepotResponse(BaseModel):
    id: int
    nom: str
    adresse: Optional[str] = None
    responsable: Optional[str] = None
    actif: bool = True
    created_at: datetime
    class Config:
        from_attributes = True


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


class LotCreate(BaseModel):
    produit_id: int
    depot_id: Optional[int] = None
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
    lot_id: Optional[int] = None
    produit_id: Optional[int] = None
    depot_id: Optional[int] = None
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
    depot_id: Optional[int] = None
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
    depot_id: Optional[int] = None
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
    pos_client_id: Optional[int] = None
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
    direction: TransfertDirection
    produit_id: int
    lot_id: Optional[int] = None
    depot_id: Optional[int] = None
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
    depot_id: Optional[int] = None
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
from app.models.inventory import (
    Categorie, Produit, Lot, Serie, SerieStatut,
    Transfert, TransfertDirection, Depot
)
from app.models.user import User
from app.schemas.inventory import (
    CategorieCreate, CategorieResponse,
    DepotCreate, DepotResponse,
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
    from datetime import date as d
    annee = d.today().year
    count = db.query(Transfert).filter(Transfert.numero.like(f"TRF-{annee}-%")).count()
    return f"TRF-{annee}-{str(count + 1).zfill(4)}"


# ─── DEPOTS ──────────────────────────────────────────────

@router.get("/depots", response_model=List[DepotResponse])
def get_depots(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(Depot).filter(Depot.actif == True).all()


@router.post("/depots", response_model=DepotResponse)
def create_depot(depot_in: DepotCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Admin requis")
    depot = Depot(**depot_in.model_dump())
    db.add(depot)
    db.commit()
    db.refresh(depot)
    return depot


@router.put("/depots/{depot_id}", response_model=DepotResponse)
def update_depot(depot_id: int, depot_in: DepotCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Admin requis")
    depot = db.query(Depot).filter(Depot.id == depot_id).first()
    if not depot:
        raise HTTPException(status_code=404, detail="Depot introuvable")
    for k, v in depot_in.model_dump(exclude_unset=True).items():
        setattr(depot, k, v)
    db.commit()
    db.refresh(depot)
    return depot


@router.delete("/depots/{depot_id}")
def delete_depot(depot_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Admin requis")
    depot = db.query(Depot).filter(Depot.id == depot_id).first()
    if not depot:
        raise HTTPException(status_code=404, detail="Depot introuvable")
    depot.actif = False
    db.commit()
    return {"message": "Depot desactive"}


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


@router.get("/categories", response_model=List[CategorieResponse])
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
        depot_id=lot_in.depot_id,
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
            depot_id=lot_in.depot_id,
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


@router.get("/lots", response_model=List[LotSummaryResponse])
def get_lots(
    produit_id: Optional[int] = Query(None),
    depot_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Lot)
    if produit_id:
        query = query.filter(Lot.produit_id == produit_id)
    if depot_id:
        query = query.filter(Lot.depot_id == depot_id)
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
    depot_id: Optional[int] = Query(None),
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
    if depot_id:
        query = query.filter(Serie.depot_id == depot_id)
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
        raise HTTPException(status_code=403, detail="Permission de transfert requise.")

    series = db.query(Serie).filter(Serie.numero.in_(trf_in.series_numeros)).all()
    if len(series) != len(trf_in.series_numeros):
        found = {s.numero for s in series}
        missing = [n for n in trf_in.series_numeros if n not in found]
        raise HTTPException(status_code=404, detail=f"Series introuvables: {missing}")

    for serie in series:
        if trf_in.direction == TransfertDirection.entrepot_to_commercial:
            if serie.statut != SerieStatut.disponible:
                raise HTTPException(status_code=400, detail=f"Serie {serie.numero} non disponible (statut: {serie.statut})")
        elif trf_in.direction == TransfertDirection.commercial_to_pos:
            if serie.statut != SerieStatut.transfere:
                raise HTTPException(status_code=400, detail=f"Serie {serie.numero} non chez commercial (statut: {serie.statut})")

    numero = generer_numero_transfert(db)

    for serie in series:
        serie.date_transfert = trf_in.date_transfert
        if trf_in.direction == TransfertDirection.entrepot_to_commercial:
            serie.statut = SerieStatut.transfere
            serie.commercial_id = trf_in.to_user_id
            serie.destination_injection = None
        elif trf_in.direction == TransfertDirection.commercial_to_pos:
            serie.statut = SerieStatut.injecte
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
        depot_id=trf_in.depot_id,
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
        ((User.is_commercial == True) | (User.is_admin == True)) &
        (User.is_active == True)
    ).all()
    return [{"id": u.id, "full_name": u.full_name, "email": u.email, "is_admin": u.is_admin, "is_commercial": u.is_commercial} for u in commerciaux]
'''

# ============================================================
# STEP 3 — Frontend InventoryList with depot support
# ============================================================

frontend_files = {}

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
  const isAdmin = user?.is_admin

  const [tab, setTab] = useState("produits")
  const [produits, setProduits] = useState([])
  const [lots, setLots] = useState([])
  const [series, setSeries] = useState([])
  const [transferts, setTransferts] = useState([])
  const [depots, setDepots] = useState([])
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
  const [detailModal, setDetailModal] = useState(null)
  const [depotFilter, setDepotFilter] = useState("")

  const [produitForm, setProduitForm] = useState(emptyProduit)
  const [editProduit, setEditProduit] = useState(null)
  const [lotForm, setLotForm] = useState({ produit_id: "", depot_id: "", kit_debut: "", kit_fin: "", date_lot: "", notes: "" })
  const [categorieForm, setCategorieForm] = useState({ nom: "", description: "" })
  const [depotForm, setDepotForm] = useState({ nom: "", adresse: "", responsable: "" })
  const [transfertForm, setTransfertForm] = useState({
    direction: "entrepot_to_commercial",
    produit_id: "", lot_id: "", depot_id: "",
    to_user_id: "", to_client_id: "",
    series_numeros: [],
    date_transfert: new Date().toISOString().split("T")[0],
    notes: ""
  })
  const [serieSearch, setSerieSearch] = useState("")
  const [seriesDisponibles, setSeriesDisponibles] = useState([])
  const [seriesSelected, setSeriesSelected] = useState([])

  const fetchData = useCallback(async () => {
    setLoading(true)
    try {
      const [catsRes, depotsRes] = await Promise.all([
        API.get("/inventaire/categories"),
        API.get("/inventaire/depots"),
      ])
      setCategories(catsRes.data)
      setDepots(depotsRes.data)

      if (tab === "produits") {
        const params = { page, page_size: 20 }
        if (search) params.search = search
        const { data } = await API.get("/inventaire/produits", { params })
        setProduits(data.results); setTotal(data.total)
      } else if (tab === "lots") {
        const params = {}
        if (depotFilter) params.depot_id = depotFilter
        const { data } = await API.get("/inventaire/lots", { params })
        setLots(data); setTotal(data.length)
      } else if (tab === "series") {
        const params = { page, page_size: 50 }
        if (search) params.search = search
        if (depotFilter) params.depot_id = depotFilter
        const { data } = await API.get("/inventaire/series", { params })
        setSeries(data.results); setTotal(data.total)
      } else if (tab === "transferts") {
        const { data } = await API.get("/inventaire/transferts", { params: { page, page_size: 20 } })
        setTransferts(data.results); setTotal(data.total)
      } else if (tab === "depots") {
        setTotal(depotsRes.data.length)
      }
    } finally { setLoading(false) }
  }, [tab, page, search, depotFilter])

  useEffect(() => { fetchData() }, [fetchData])
  useEffect(() => { setPage(1) }, [tab, search, depotFilter])

  useEffect(() => {
    API.get("/inventaire/commerciaux").then(({ data }) => setCommerciaux(data)).catch(() => {})
    API.get("/clients/", { params: { page_size: 200 } }).then(({ data }) => {
      setPosClients(data.results.filter(c => c.type === "pos"))
    }).catch(() => {})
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
      nom: p.nom || "", description: p.description || "",
      reference: p.reference || "", code_barres: p.code_barres || "",
      categorie_id: p.categorie_id || "", prix_achat: p.prix_achat || "",
      prix_vente: p.prix_vente || "", prix_unitaire: p.prix_unitaire || "",
      unite: p.unite || "", emplacement: p.emplacement || "",
      fournisseur: p.fournisseur || "", stock_minimum: p.stock_minimum || 0,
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
      if (editProduit) await API.put("/inventaire/produits/" + editProduit.id, payload)
      else await API.post("/inventaire/produits", payload)
      setModalOpen(false); setProduitForm(emptyProduit); setEditProduit(null); fetchData()
    } catch (err) { alert(err.response?.data?.detail || "Erreur") }
    finally { setSaving(false) }
  }

  const handleSaveLot = async () => {
    setSaving(true)
    try {
      const payload = {
        ...lotForm,
        produit_id: parseInt(lotForm.produit_id),
        depot_id: lotForm.depot_id ? parseInt(lotForm.depot_id) : null,
      }
      if (!payload.date_lot) delete payload.date_lot
      await API.post("/inventaire/lots", payload)
      setModalOpen(false)
      setLotForm({ produit_id: "", depot_id: "", kit_debut: "", kit_fin: "", date_lot: "", notes: "" })
      fetchData()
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

  const handleSaveDepot = async () => {
    setSaving(true)
    try {
      await API.post("/inventaire/depots", depotForm)
      setModalOpen(false); setDepotForm({ nom: "", adresse: "", responsable: "" }); fetchData()
    } catch (err) { alert(err.response?.data?.detail || "Erreur") }
    finally { setSaving(false) }
  }

  const openTransfert = () => {
    setSeriesSelected([])
    setSeriesDisponibles([])
    setTransfertForm({
      direction: "entrepot_to_commercial",
      produit_id: "", lot_id: "", depot_id: "",
      to_user_id: "", to_client_id: "",
      series_numeros: [],
      date_transfert: new Date().toISOString().split("T")[0],
      notes: ""
    })
    setModalType("transfert")
    setModalOpen(true)
  }

  const loadSeriesForTransfert = async (lotId, direction) => {
    if (!lotId) return
    const statut = direction === "entrepot_to_commercial" ? "disponible" : "transfere"
    const { data } = await API.get("/inventaire/series", { params: { lot_id: lotId, statut, page_size: 500 } })
    setSeriesDisponibles(data.results)
    setSeriesSelected([])
  }

  const handleLotChangeInTransfert = async (lotId) => {
    const lot = lots.find(l => l.id === parseInt(lotId))
    setTransfertForm(prev => ({
      ...prev,
      lot_id: lotId,
      depot_id: lot?.depot_id || "",
      produit_id: lot?.produit_id ? String(lot.produit_id) : prev.produit_id,
    }))
    if (lotId) loadSeriesForTransfert(lotId, transfertForm.direction)
    else { setSeriesDisponibles([]); setSeriesSelected([]) }
  }

  const toggleSerie = (numero) => {
    setSeriesSelected(prev => prev.includes(numero) ? prev.filter(n => n !== numero) : [...prev, numero])
  }

  const selectAllSeries = () => {
    const filtered = filteredSeries
    setSeriesSelected(filtered.map(s => s.numero))
  }

  const handleSaveTransfert = async () => {
    if (seriesSelected.length === 0) { alert("Selectionnez au moins une serie"); return }
    setSaving(true)
    try {
      const payload = {
        ...transfertForm,
        produit_id: parseInt(transfertForm.produit_id),
        lot_id: transfertForm.lot_id ? parseInt(transfertForm.lot_id) : null,
        depot_id: transfertForm.depot_id ? parseInt(transfertForm.depot_id) : null,
        to_user_id: transfertForm.to_user_id ? parseInt(transfertForm.to_user_id) : null,
        to_client_id: transfertForm.to_client_id ? parseInt(transfertForm.to_client_id) : null,
        series_numeros: seriesSelected,
      }
      await API.post("/inventaire/transferts", payload)
      setModalOpen(false); fetchData()
      alert("Transfert OK — " + seriesSelected.length + " series")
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

  const filteredSeries = seriesDisponibles.filter(s => !serieSearch || s.numero.includes(serieSearch))

  const depotName = (id) => depots.find(d => d.id === id)?.nom || "—"
  const produitName = (id) => produits.find(p => p.id === id)?.nom || "Produit #" + id
  const commercialName = (id) => commerciaux.find(c => c.id === id)?.full_name || "—"
  const posName = (id) => posClients.find(c => c.id === id)?.nom_pos || "—"

  const tabs = [
    { key: "produits", label: "Produits", icon: "📦" },
    { key: "lots", label: "Lots", icon: "📋" },
    { key: "series", label: "Series", icon: "🔢" },
    ...(canTransfer ? [{ key: "transferts", label: "Transferts", icon: "🔄" }] : []),
    { key: "depots", label: "Depots", icon: "🏭" },
  ]

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Inventaire</h1>
          <p className="text-gray-500 dark:text-gray-400 mt-1">{total} element(s)</p>
        </div>
        <div className="flex gap-2 flex-wrap">
          {isAdmin && <button onClick={() => { setDepotForm({ nom: "", adresse: "", responsable: "" }); setModalType("depot"); setModalOpen(true) }} className="btn-secondary text-sm">🏭 Nouveau Depot</button>}
          <button onClick={() => { setCategorieForm({ nom: "", description: "" }); setModalType("categorie"); setModalOpen(true) }} className="btn-secondary text-sm">+ Categorie</button>
          <button onClick={() => { setEditProduit(null); setProduitForm(emptyProduit); setModalType("produit"); setModalOpen(true) }} className="btn-secondary text-sm">+ Produit</button>
          <button onClick={() => { setLotForm({ produit_id: "", depot_id: "", kit_debut: "", kit_fin: "", date_lot: "", notes: "" }); setModalType("lot"); setModalOpen(true) }} className="btn-secondary text-sm">+ Lot</button>
          {canTransfer && <button onClick={openTransfert} className="btn-primary text-sm">🔄 Transfert</button>}
        </div>
      </div>

      <div className="flex gap-1 border-b border-gray-200 dark:border-gray-800 overflow-x-auto">
        {tabs.map(t => (
          <button key={t.key} onClick={() => setTab(t.key)}
            className={"px-4 py-2.5 text-sm font-medium border-b-2 transition-colors flex items-center gap-2 whitespace-nowrap " +
              (tab === t.key ? "border-blue-600 text-blue-600" : "border-transparent text-gray-500 hover:text-gray-700")}>
            {t.icon} {t.label}
          </button>
        ))}
      </div>

      {/* Filtres */}
      <div className="flex flex-col sm:flex-row gap-3">
        {(tab === "produits" || tab === "series") && (
          <div className="flex-1">
            <SearchBar value={search} onChange={setSearch} placeholder="Rechercher..." />
          </div>
        )}
        {(tab === "lots" || tab === "series") && (
          <select value={depotFilter} onChange={e => setDepotFilter(e.target.value)} className="input w-auto min-w-[180px]">
            <option value="">Tous les depots</option>
            {depots.map(d => <option key={d.id} value={d.id}>{d.nom}</option>)}
          </select>
        )}
      </div>

      {/* PRODUITS */}
      {tab === "produits" && (
        <div className="card p-0 overflow-hidden">
          <table className="table">
            <thead>
              <tr>
                <th>Produit</th><th>Reference / CB</th><th>Categorie</th>
                <th>Prix achat</th><th>Prix vente</th>
                <th>Emplacement</th><th>Stock min</th><th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr><td colSpan={8} className="text-center py-12"><div className="flex justify-center"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600" /></div></td></tr>
              ) : produits.length === 0 ? (
                <tr><td colSpan={8} className="text-center py-12 text-gray-400">
                  <div className="flex flex-col items-center gap-2"><span className="text-3xl">📦</span><p>Aucun produit</p>
                    <button onClick={() => { setEditProduit(null); setProduitForm(emptyProduit); setModalType("produit"); setModalOpen(true) }} className="btn-primary text-sm mt-2">Creer le premier produit</button>
                  </div>
                </td></tr>
              ) : produits.map(p => (
                <tr key={p.id} onClick={() => setDetailModal({ type: "produit", data: p })} className="cursor-pointer">
                  <td>
                    <div className="font-medium text-gray-900 dark:text-white">{p.nom}</div>
                    {p.description && <div className="text-xs text-gray-400 truncate max-w-xs">{p.description}</div>}
                    {p.fournisseur && <div className="text-xs text-blue-500">{p.fournisseur}</div>}
                  </td>
                  <td>
                    {p.reference && <code className="text-xs bg-gray-100 dark:bg-gray-800 px-1.5 py-0.5 rounded block w-fit mb-1">{p.reference}</code>}
                    {p.code_barres && <code className="text-xs bg-yellow-50 dark:bg-yellow-900/20 text-yellow-700 px-1.5 py-0.5 rounded block w-fit">{p.code_barres}</code>}
                    {!p.reference && !p.code_barres && <span className="text-gray-400">—</span>}
                  </td>
                  <td>{categories.find(c => c.id === p.categorie_id)?.nom || <span className="text-gray-400">—</span>}</td>
                  <td className="text-gray-600 dark:text-gray-400 text-sm">{p.prix_achat ? formatMoney(p.prix_achat) : "—"}</td>
                  <td className="font-medium text-green-600">{p.prix_vente ? formatMoney(p.prix_vente) : "—"}</td>
                  <td className="text-gray-500 text-sm">{p.emplacement || "—"}</td>
                  <td>{p.stock_minimum > 0 ? <span className="text-xs bg-yellow-100 dark:bg-yellow-900/30 text-yellow-700 px-2 py-1 rounded">{p.stock_minimum} {p.unite || ""}</span> : "—"}</td>
                  <td>
                    <div className="flex gap-2" onClick={e => e.stopPropagation()}>
                      <button onClick={() => openEditProduit(p)} className="btn-secondary px-3 py-1.5 text-xs">Modifier</button>
                      <button onClick={() => handleDeleteProduit(p.id)} className="btn-danger px-3 py-1.5 text-xs">Sup</button>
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
            <thead><tr><th>Produit</th><th>Depot</th><th>Kit debut</th><th>Kit fin</th><th>Qte</th><th>Dispo</th><th>Transfere</th><th>Injecte</th><th>Date</th><th>Actions</th></tr></thead>
            <tbody>
              {loading ? (
                <tr><td colSpan={10} className="text-center py-12"><div className="flex justify-center"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600" /></div></td></tr>
              ) : lots.length === 0 ? (
                <tr><td colSpan={10} className="text-center py-12 text-gray-400"><div className="flex flex-col items-center gap-2"><span className="text-3xl">📋</span><p>Aucun lot</p></div></td></tr>
              ) : lots.map(l => (
                <tr key={l.id} onClick={() => setDetailModal({ type: "lot", data: l })} className="cursor-pointer">
                  <td className="font-medium">{produitName(l.produit_id)}</td>
                  <td>
                    {l.depot_id ? (
                      <span className="inline-flex items-center px-2 py-1 rounded-lg text-xs font-medium bg-blue-50 dark:bg-blue-900/20 text-blue-700">{depotName(l.depot_id)}</span>
                    ) : <span className="text-gray-400 text-xs">Non assigne</span>}
                  </td>
                  <td><code className="text-xs bg-gray-100 dark:bg-gray-800 px-2 py-1 rounded">{l.kit_debut}</code></td>
                  <td><code className="text-xs bg-gray-100 dark:bg-gray-800 px-2 py-1 rounded">{l.kit_fin}</code></td>
                  <td className="font-bold">{l.quantite}</td>
                  <td><span className="inline-flex items-center px-2 py-1 rounded-lg text-xs font-medium bg-green-100 dark:bg-green-900/30 text-green-700">{l.total_disponible}</span></td>
                  <td><span className="inline-flex items-center px-2 py-1 rounded-lg text-xs font-medium bg-yellow-100 dark:bg-yellow-900/30 text-yellow-700">{l.total_transfere}</span></td>
                  <td><span className="inline-flex items-center px-2 py-1 rounded-lg text-xs font-medium bg-blue-100 dark:bg-blue-900/30 text-blue-700">{l.total_injecte}</span></td>
                  <td className="text-gray-500">{formatDate(l.date_lot)}</td>
                  <td onClick={e => e.stopPropagation()}>
                    <button onClick={() => handleDeleteLot(l.id)} className="btn-danger px-3 py-1.5 text-xs">Sup</button>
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
            <thead><tr><th>Numero</th><th>Statut</th><th>Depot</th><th>Commercial</th><th>POS</th><th>Date transfert</th><th>Date injection</th></tr></thead>
            <tbody>
              {loading ? (
                <tr><td colSpan={7} className="text-center py-12"><div className="flex justify-center"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600" /></div></td></tr>
              ) : series.length === 0 ? (
                <tr><td colSpan={7} className="text-center py-12 text-gray-400"><div className="flex flex-col items-center gap-2"><span className="text-3xl">🔢</span><p>Aucune serie</p></div></td></tr>
              ) : series.map(s => (
                <tr key={s.id} onClick={() => setDetailModal({ type: "serie", data: s })} className="cursor-pointer">
                  <td><code className="text-sm font-mono font-bold">{s.numero}</code></td>
                  <td><Badge statut={s.statut} variant={getStatutBadge(s.statut)} /></td>
                  <td className="text-gray-500 text-sm">{depotName(s.depot_id)}</td>
                  <td className="text-gray-500 text-sm">{commercialName(s.commercial_id)}</td>
                  <td className="text-gray-500 text-sm">{s.destination_injection || posName(s.pos_client_id)}</td>
                  <td>{formatDate(s.date_transfert)}</td>
                  <td>{formatDate(s.date_injection)}</td>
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
      {tab === "transferts" && canTransfer && (
        <div className="card p-0 overflow-hidden">
          <table className="table">
            <thead><tr><th>Numero</th><th>Direction</th><th>Produit</th><th>Depot</th><th>Qte</th><th>De</th><th>Vers</th><th>Date</th></tr></thead>
            <tbody>
              {loading ? (
                <tr><td colSpan={8} className="text-center py-12"><div className="flex justify-center"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600" /></div></td></tr>
              ) : transferts.length === 0 ? (
                <tr><td colSpan={8} className="text-center py-12 text-gray-400"><div className="flex flex-col items-center gap-2"><span className="text-3xl">🔄</span><p>Aucun transfert</p></div></td></tr>
              ) : transferts.map(t => (
                <tr key={t.id} onClick={() => setDetailModal({ type: "transfert", data: t })} className="cursor-pointer">
                  <td className="font-medium text-blue-600">{t.numero}</td>
                  <td>
                    <span className={"inline-flex items-center px-2 py-1 rounded-lg text-xs font-medium " + (t.direction === "entrepot_to_commercial" ? "bg-purple-100 text-purple-700" : "bg-orange-100 text-orange-700")}>
                      {t.direction === "entrepot_to_commercial" ? "Entrepot→Commercial" : "Commercial→POS"}
                    </span>
                  </td>
                  <td>{produitName(t.produit_id)}</td>
                  <td className="text-sm text-gray-500">{depotName(t.depot_id)}</td>
                  <td className="font-bold">{t.quantite}</td>
                  <td className="text-gray-500 text-sm">{commercialName(t.from_user_id)}</td>
                  <td className="text-gray-500 text-sm">{t.to_user_id ? commercialName(t.to_user_id) : posName(t.to_client_id)}</td>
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

      {/* DEPOTS */}
      {tab === "depots" && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {loading ? (
            <div className="col-span-3 flex justify-center py-12"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600" /></div>
          ) : depots.length === 0 ? (
            <div className="col-span-3 text-center py-12 text-gray-400">
              <div className="flex flex-col items-center gap-2"><span className="text-3xl">🏭</span><p>Aucun depot</p>
                {isAdmin && <button onClick={() => { setDepotForm({ nom: "", adresse: "", responsable: "" }); setModalType("depot"); setModalOpen(true) }} className="btn-primary text-sm mt-2">Creer le premier depot</button>}
              </div>
            </div>
          ) : depots.map(d => (
            <div key={d.id} className="card">
              <div className="flex items-start justify-between">
                <div>
                  <h3 className="font-semibold text-gray-900 dark:text-white flex items-center gap-2">
                    <span className="text-xl">🏭</span> {d.nom}
                  </h3>
                  {d.adresse && <p className="text-sm text-gray-500 mt-1">{d.adresse}</p>}
                  {d.responsable && <p className="text-sm text-blue-500 mt-1">Responsable: {d.responsable}</p>}
                </div>
                <span className={"inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium " + (d.actif ? "bg-green-100 text-green-700" : "bg-gray-100 text-gray-500")}>
                  {d.actif ? "Actif" : "Inactif"}
                </span>
              </div>
              <div className="mt-4 pt-3 border-t border-gray-100 dark:border-gray-800">
                <div className="flex justify-between text-sm text-gray-500">
                  <span>Lots dans ce depot:</span>
                  <span className="font-bold text-gray-900 dark:text-white">{lots.filter(l => l.depot_id === d.id).length}</span>
                </div>
                <div className="flex justify-between text-sm text-gray-500 mt-1">
                  <span>Series disponibles:</span>
                  <span className="font-bold text-green-600">{lots.filter(l => l.depot_id === d.id).reduce((acc, l) => acc + l.total_disponible, 0)}</span>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* MODAL PRODUIT */}
      <Modal isOpen={modalOpen && modalType === "produit"} onClose={() => setModalOpen(false)} title={editProduit ? "Modifier — " + editProduit.nom : "Nouveau produit"} size="lg">
        <div className="space-y-4">
          <div><label className="label">Nom *</label><input className="input" value={produitForm.nom} onChange={e => setProduitForm({ ...produitForm, nom: e.target.value })} placeholder="Nom du produit" /></div>
          <div><label className="label">Description</label><textarea className="input" rows={2} value={produitForm.description} onChange={e => setProduitForm({ ...produitForm, description: e.target.value })} /></div>
          <div className="grid grid-cols-2 gap-4">
            <div><label className="label">Reference</label><input className="input" value={produitForm.reference} onChange={e => setProduitForm({ ...produitForm, reference: e.target.value })} placeholder="REF-001" /></div>
            <div><label className="label">Code-barres</label><input className="input" value={produitForm.code_barres} onChange={e => setProduitForm({ ...produitForm, code_barres: e.target.value })} placeholder="EAN13..." /></div>
          </div>
          <div className="grid grid-cols-3 gap-4">
            <div><label className="label">Prix achat (TND)</label><input className="input" type="number" step="0.001" value={produitForm.prix_achat} onChange={e => setProduitForm({ ...produitForm, prix_achat: e.target.value })} /></div>
            <div><label className="label">Prix vente (TND)</label><input className="input" type="number" step="0.001" value={produitForm.prix_vente} onChange={e => setProduitForm({ ...produitForm, prix_vente: e.target.value })} /></div>
            <div><label className="label">Prix unitaire (TND)</label><input className="input" type="number" step="0.001" value={produitForm.prix_unitaire} onChange={e => setProduitForm({ ...produitForm, prix_unitaire: e.target.value })} /></div>
          </div>
          <div className="grid grid-cols-3 gap-4">
            <div><label className="label">Unite</label><input className="input" value={produitForm.unite} onChange={e => setProduitForm({ ...produitForm, unite: e.target.value })} placeholder="piece, kg..." /></div>
            <div><label className="label">Stock minimum</label><input className="input" type="number" value={produitForm.stock_minimum} onChange={e => setProduitForm({ ...produitForm, stock_minimum: parseInt(e.target.value) || 0 })} /></div>
            <div><label className="label">Categorie</label>
              <select className="input" value={produitForm.categorie_id} onChange={e => setProduitForm({ ...produitForm, categorie_id: e.target.value })}>
                <option value="">Sans categorie</option>
                {categories.map(c => <option key={c.id} value={c.id}>{c.nom}</option>)}
              </select>
            </div>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div><label className="label">Emplacement</label><input className="input" value={produitForm.emplacement} onChange={e => setProduitForm({ ...produitForm, emplacement: e.target.value })} placeholder="Rayon A, Etagere 3..." /></div>
            <div><label className="label">Fournisseur</label><input className="input" value={produitForm.fournisseur} onChange={e => setProduitForm({ ...produitForm, fournisseur: e.target.value })} /></div>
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
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="label">Produit *</label>
              <select className="input" value={lotForm.produit_id} onChange={e => setLotForm({ ...lotForm, produit_id: e.target.value })}>
                <option value="">Selectionner un produit</option>
                {produits.map(p => <option key={p.id} value={p.id}>{p.nom}</option>)}
              </select>
            </div>
            <div>
              <label className="label">Depot de stockage</label>
              <select className="input" value={lotForm.depot_id} onChange={e => setLotForm({ ...lotForm, depot_id: e.target.value })}>
                <option value="">Sans depot specifique</option>
                {depots.map(d => <option key={d.id} value={d.id}>{d.nom}</option>)}
              </select>
            </div>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div><label className="label">Kit debut *</label><input className="input" type="number" value={lotForm.kit_debut} onChange={e => setLotForm({ ...lotForm, kit_debut: e.target.value })} placeholder="001" /></div>
            <div><label className="label">Kit fin *</label><input className="input" type="number" value={lotForm.kit_fin} onChange={e => setLotForm({ ...lotForm, kit_fin: e.target.value })} placeholder="100" /></div>
          </div>
          {quantite > 0 && (
            <div className="p-3 bg-blue-50 dark:bg-blue-900/20 rounded-xl border border-blue-200 dark:border-blue-800">
              <p className="text-sm text-blue-700 dark:text-blue-300 font-medium">
                {quantite} series seront generees ({lotForm.kit_debut} → {lotForm.kit_fin})
                {lotForm.depot_id && <span className="ml-2">• Depot: {depotName(parseInt(lotForm.depot_id))}</span>}
              </p>
            </div>
          )}
          <div><label className="label">Date du lot</label><input className="input" type="date" value={lotForm.date_lot} onChange={e => setLotForm({ ...lotForm, date_lot: e.target.value })} /></div>
          <div><label className="label">Notes</label><textarea className="input" rows={2} value={lotForm.notes} onChange={e => setLotForm({ ...lotForm, notes: e.target.value })} /></div>
          <div className="flex justify-end gap-3 pt-2 border-t border-gray-100 dark:border-gray-800">
            <button onClick={() => setModalOpen(false)} className="btn-secondary">Annuler</button>
            <button onClick={handleSaveLot} disabled={saving || !lotForm.produit_id || !lotForm.kit_debut || !lotForm.kit_fin} className="btn-primary">
              {saving ? "Generation..." : "Creer (" + quantite + " series)"}
            </button>
          </div>
        </div>
      </Modal>

      {/* MODAL CATEGORIE */}
      <Modal isOpen={modalOpen && modalType === "categorie"} onClose={() => setModalOpen(false)} title="Nouvelle categorie">
        <div className="space-y-4">
          <div><label className="label">Nom *</label><input className="input" value={categorieForm.nom} onChange={e => setCategorieForm({ ...categorieForm, nom: e.target.value })} /></div>
          <div><label className="label">Description</label><textarea className="input" rows={2} value={categorieForm.description} onChange={e => setCategorieForm({ ...categorieForm, description: e.target.value })} /></div>
          <div className="flex justify-end gap-3 pt-2 border-t border-gray-100 dark:border-gray-800">
            <button onClick={() => setModalOpen(false)} className="btn-secondary">Annuler</button>
            <button onClick={handleSaveCategorie} disabled={saving || !categorieForm.nom} className="btn-primary">{saving ? "..." : "Creer"}</button>
          </div>
        </div>
      </Modal>

      {/* MODAL DEPOT */}
      <Modal isOpen={modalOpen && modalType === "depot"} onClose={() => setModalOpen(false)} title="Nouveau depot">
        <div className="space-y-4">
          <div><label className="label">Nom *</label><input className="input" value={depotForm.nom} onChange={e => setDepotForm({ ...depotForm, nom: e.target.value })} placeholder="Ex: Entrepot Principal" /></div>
          <div><label className="label">Adresse</label><textarea className="input" rows={2} value={depotForm.adresse} onChange={e => setDepotForm({ ...depotForm, adresse: e.target.value })} /></div>
          <div><label className="label">Responsable</label><input className="input" value={depotForm.responsable} onChange={e => setDepotForm({ ...depotForm, responsable: e.target.value })} /></div>
          <div className="flex justify-end gap-3 pt-2 border-t border-gray-100 dark:border-gray-800">
            <button onClick={() => setModalOpen(false)} className="btn-secondary">Annuler</button>
            <button onClick={handleSaveDepot} disabled={saving || !depotForm.nom} className="btn-primary">{saving ? "..." : "Creer"}</button>
          </div>
        </div>
      </Modal>

      {/* MODAL TRANSFERT */}
      <Modal isOpen={modalOpen && modalType === "transfert"} onClose={() => setModalOpen(false)} title="Nouveau Transfert" size="xl">
        <div className="space-y-4">
          <div>
            <label className="label">Direction *</label>
            <div className="grid grid-cols-2 gap-3">
              <label className={"flex items-center gap-3 p-3 rounded-xl border cursor-pointer " + (transfertForm.direction === "entrepot_to_commercial" ? "border-purple-300 bg-purple-50 dark:bg-purple-900/20" : "border-gray-200")}>
                <input type="radio" checked={transfertForm.direction === "entrepot_to_commercial"}
                  onChange={() => { setTransfertForm(p => ({ ...p, direction: "entrepot_to_commercial", lot_id: "", depot_id: "" })); setSeriesDisponibles([]); setSeriesSelected([]) }}
                  className="w-4 h-4 accent-purple-600" />
                <div><p className="text-sm font-medium">Entrepot → Commercial</p><p className="text-xs text-gray-400">Depuis le stock principal</p></div>
              </label>
              <label className={"flex items-center gap-3 p-3 rounded-xl border cursor-pointer " + (transfertForm.direction === "commercial_to_pos" ? "border-orange-300 bg-orange-50 dark:bg-orange-900/20" : "border-gray-200")}>
                <input type="radio" checked={transfertForm.direction === "commercial_to_pos"}
                  onChange={() => { setTransfertForm(p => ({ ...p, direction: "commercial_to_pos", lot_id: "", depot_id: "" })); setSeriesDisponibles([]); setSeriesSelected([]) }}
                  className="w-4 h-4 accent-orange-600" />
                <div><p className="text-sm font-medium">Commercial → POS</p><p className="text-xs text-gray-400">Vers un point de vente</p></div>
              </label>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="label">Produit</label>
              <select className="input" value={transfertForm.produit_id}
                onChange={e => setTransfertForm(p => ({ ...p, produit_id: e.target.value, lot_id: "", depot_id: "" }))}>
                <option value="">Tous les produits</option>
                {produits.map(p => <option key={p.id} value={p.id}>{p.nom}</option>)}
              </select>
            </div>
            <div>
              <label className="label">Lot * (le depot se remplit automatiquement)</label>
              <select className="input" value={transfertForm.lot_id} onChange={e => handleLotChangeInTransfert(e.target.value)}>
                <option value="">Selectionner un lot</option>
                {lots
                  .filter(l => !transfertForm.produit_id || l.produit_id === parseInt(transfertForm.produit_id))
                  .map(l => {
                    const dispo = transfertForm.direction === "entrepot_to_commercial" ? l.total_disponible : l.total_transfere
                    const depot = depots.find(d => d.id === l.depot_id)
                    return (
                      <option key={l.id} value={l.id}>
                        {l.kit_debut}-{l.kit_fin} ({dispo} {transfertForm.direction === "entrepot_to_commercial" ? "dispos" : "chez commercial"}) {depot ? "— " + depot.nom : ""}
                      </option>
                    )
                  })}
              </select>
            </div>
          </div>

          {/* Depot auto-rempli */}
          {transfertForm.depot_id && (
            <div className="p-3 bg-blue-50 dark:bg-blue-900/20 rounded-xl border border-blue-200 dark:border-blue-800 flex items-center gap-2">
              <span className="text-lg">🏭</span>
              <p className="text-sm text-blue-700 dark:text-blue-300">
                Depot source : <strong>{depotName(parseInt(transfertForm.depot_id))}</strong>
              </p>
            </div>
          )}

          <div className="grid grid-cols-2 gap-4">
            {transfertForm.direction === "entrepot_to_commercial" ? (
              <div>
                <label className="label">Commercial destinataire *</label>
                <select className="input" value={transfertForm.to_user_id} onChange={e => setTransfertForm(p => ({ ...p, to_user_id: e.target.value }))}>
                  <option value="">Selectionner un commercial</option>
                  {commerciaux.map(c => <option key={c.id} value={c.id}>{c.full_name} {c.is_admin ? "(Admin)" : c.is_commercial ? "(Commercial)" : ""}</option>)}
                </select>
              </div>
            ) : (
              <div>
                <label className="label">POS destinataire *</label>
                <select className="input" value={transfertForm.to_client_id} onChange={e => setTransfertForm(p => ({ ...p, to_client_id: e.target.value }))}>
                  <option value="">Selectionner un POS</option>
                  {posClients.map(c => <option key={c.id} value={c.id}>{c.nom_pos} {c.code_pos ? "(" + c.code_pos + ")" : ""}</option>)}
                </select>
              </div>
            )}
            <div>
              <label className="label">Date transfert *</label>
              <input className="input" type="date" value={transfertForm.date_transfert} onChange={e => setTransfertForm(p => ({ ...p, date_transfert: e.target.value }))} />
            </div>
          </div>

          {/* Selection series */}
          {seriesDisponibles.length > 0 && (
            <div>
              <div className="flex items-center justify-between mb-2">
                <label className="label mb-0">
                  Series ({filteredSeries.length} disponibles) — <span className="text-blue-600">{seriesSelected.length} selectionnees</span>
                </label>
                <div className="flex gap-2">
                  <button onClick={selectAllSeries} className="text-xs text-blue-600 hover:underline font-medium">Tout selectionner</button>
                  <span className="text-gray-300">|</span>
                  <button onClick={() => setSeriesSelected([])} className="text-xs text-red-500 hover:underline font-medium">Tout effacer</button>
                </div>
              </div>
              <input className="input mb-2 text-sm" placeholder="Filtrer par numero..." value={serieSearch} onChange={e => setSerieSearch(e.target.value)} />
              <div className="grid grid-cols-6 sm:grid-cols-8 gap-1.5 max-h-48 overflow-y-auto p-3 bg-gray-50 dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700">
                {filteredSeries.map(s => (
                  <button key={s.id} onClick={() => toggleSerie(s.numero)}
                    className={"px-2 py-1.5 rounded-lg text-xs font-mono border transition-all " +
                      (seriesSelected.includes(s.numero)
                        ? "bg-blue-600 text-white border-blue-600 shadow-sm"
                        : "bg-white dark:bg-gray-700 text-gray-700 dark:text-gray-300 border-gray-200 dark:border-gray-600 hover:border-blue-400")}>
                    {s.numero}
                  </button>
                ))}
              </div>
              {seriesSelected.length > 0 && (
                <div className="mt-2 p-2 bg-green-50 dark:bg-green-900/20 rounded-lg">
                  <p className="text-xs text-green-700 dark:text-green-300 font-medium">{seriesSelected.length} serie(s) selectionnee(s) pour transfert</p>
                </div>
              )}
            </div>
          )}

          {transfertForm.lot_id && seriesDisponibles.length === 0 && (
            <div className="p-3 bg-yellow-50 dark:bg-yellow-900/20 rounded-xl border border-yellow-200">
              <p className="text-sm text-yellow-700">Aucune serie disponible pour ce lot dans cette direction.</p>
            </div>
          )}

          <div><label className="label">Notes</label><textarea className="input" rows={2} value={transfertForm.notes} onChange={e => setTransfertForm(p => ({ ...p, notes: e.target.value }))} /></div>

          <div className="flex justify-end gap-3 pt-2 border-t border-gray-100 dark:border-gray-800">
            <button onClick={() => setModalOpen(false)} className="btn-secondary">Annuler</button>
            <button onClick={handleSaveTransfert}
              disabled={saving || !transfertForm.lot_id || seriesSelected.length === 0 ||
                (transfertForm.direction === "entrepot_to_commercial" && !transfertForm.to_user_id) ||
                (transfertForm.direction === "commercial_to_pos" && !transfertForm.to_client_id)}
              className="btn-primary min-w-[180px]">
              {saving ? "Transfert en cours..." : "Confirmer (" + seriesSelected.length + " series)"}
            </button>
          </div>
        </div>
      </Modal>

      {/* DETAIL MODALS */}
      {detailModal?.type === "produit" && (
        <Modal isOpen={true} onClose={() => setDetailModal(null)} title={"Produit — " + detailModal.data.nom} size="md">
          <div className="space-y-2">
            {[
              { label: "Nom", value: detailModal.data.nom },
              { label: "Description", value: detailModal.data.description },
              { label: "Reference", value: detailModal.data.reference },
              { label: "Code-barres", value: detailModal.data.code_barres },
              { label: "Categorie", value: categories.find(c => c.id === detailModal.data.categorie_id)?.nom },
              { label: "Prix achat", value: detailModal.data.prix_achat != null ? formatMoney(detailModal.data.prix_achat) : null },
              { label: "Prix vente", value: detailModal.data.prix_vente != null ? formatMoney(detailModal.data.prix_vente) : null },
              { label: "Prix unitaire", value: detailModal.data.prix_unitaire != null ? formatMoney(detailModal.data.prix_unitaire) : null },
              { label: "Unite", value: detailModal.data.unite },
              { label: "Emplacement", value: detailModal.data.emplacement },
              { label: "Fournisseur", value: detailModal.data.fournisseur },
              { label: "Stock minimum", value: detailModal.data.stock_minimum != null ? String(detailModal.data.stock_minimum) : null },
              { label: "Statut", value: detailModal.data.actif ? "Actif" : "Inactif" },
            ].filter(i => i.value != null && i.value !== "" && i.value !== "0").map(({ label, value }) => (
              <div key={label} className="flex justify-between py-2 border-b border-gray-100 dark:border-gray-800 last:border-0">
                <span className="text-sm text-gray-500">{label}</span>
                <span className="text-sm font-medium text-gray-900 dark:text-white text-right">{value}</span>
              </div>
            ))}
            <div className="flex justify-end gap-3 pt-3">
              <button onClick={() => { openEditProduit(detailModal.data); setDetailModal(null) }} className="btn-primary text-sm">Modifier</button>
            </div>
          </div>
        </Modal>
      )}

      {detailModal?.type === "lot" && (
        <Modal isOpen={true} onClose={() => setDetailModal(null)} title={"Lot — " + detailModal.data.kit_debut + " a " + detailModal.data.kit_fin} size="md">
          <div className="space-y-2">
            {[
              { label: "Produit", value: produitName(detailModal.data.produit_id) },
              { label: "Depot", value: depotName(detailModal.data.depot_id) },
              { label: "Kit debut", value: detailModal.data.kit_debut },
              { label: "Kit fin", value: detailModal.data.kit_fin },
              { label: "Quantite totale", value: String(detailModal.data.quantite) },
              { label: "Disponible", value: String(detailModal.data.total_disponible) },
              { label: "Transfere", value: String(detailModal.data.total_transfere) },
              { label: "Injecte", value: String(detailModal.data.total_injecte) },
              { label: "Date lot", value: formatDate(detailModal.data.date_lot) },
              { label: "Notes", value: detailModal.data.notes },
            ].filter(i => i.value && i.value !== "—").map(({ label, value }) => (
              <div key={label} className="flex justify-between py-2 border-b border-gray-100 dark:border-gray-800 last:border-0">
                <span className="text-sm text-gray-500">{label}</span>
                <span className="text-sm font-medium text-gray-900 dark:text-white">{value}</span>
              </div>
            ))}
          </div>
        </Modal>
      )}

      {detailModal?.type === "serie" && (
        <Modal isOpen={true} onClose={() => setDetailModal(null)} title={"Serie — " + detailModal.data.numero} size="sm">
          <div className="space-y-2">
            <div className="flex justify-center mb-4">
              <Badge statut={detailModal.data.statut} variant={getStatutBadge(detailModal.data.statut)} />
            </div>
            {[
              { label: "Numero", value: detailModal.data.numero },
              { label: "Depot", value: depotName(detailModal.data.depot_id) },
              { label: "Commercial", value: commercialName(detailModal.data.commercial_id) },
              { label: "POS", value: detailModal.data.destination_injection || posName(detailModal.data.pos_client_id) },
              { label: "Date transfert", value: formatDate(detailModal.data.date_transfert) },
              { label: "Date injection", value: formatDate(detailModal.data.date_injection) },
              { label: "Notes", value: detailModal.data.notes },
            ].filter(i => i.value && i.value !== "—").map(({ label, value }) => (
              <div key={label} className="flex justify-between py-2 border-b border-gray-100 dark:border-gray-800 last:border-0">
                <span className="text-sm text-gray-500">{label}</span>
                <span className="text-sm font-medium text-gray-900 dark:text-white">{value}</span>
              </div>
            ))}
          </div>
        </Modal>
      )}

      {detailModal?.type === "transfert" && (
        <Modal isOpen={true} onClose={() => setDetailModal(null)} title={"Transfert — " + detailModal.data.numero} size="md">
          <div className="space-y-2">
            <div className="flex justify-center mb-4">
              <span className={"inline-flex items-center px-3 py-1.5 rounded-full text-sm font-medium " + (detailModal.data.direction === "entrepot_to_commercial" ? "bg-purple-100 text-purple-700" : "bg-orange-100 text-orange-700")}>
                {detailModal.data.direction === "entrepot_to_commercial" ? "Entrepot → Commercial" : "Commercial → POS"}
              </span>
            </div>
            {[
              { label: "Numero", value: detailModal.data.numero },
              { label: "Produit", value: produitName(detailModal.data.produit_id) },
              { label: "Depot", value: depotName(detailModal.data.depot_id) },
              { label: "Quantite", value: detailModal.data.quantite + " serie(s)" },
              { label: "De", value: commercialName(detailModal.data.from_user_id) },
              { label: "Vers commercial", value: detailModal.data.to_user_id ? commercialName(detailModal.data.to_user_id) : null },
              { label: "Vers POS", value: detailModal.data.to_client_id ? posName(detailModal.data.to_client_id) : null },
              { label: "Date", value: formatDate(detailModal.data.date_transfert) },
              { label: "Notes", value: detailModal.data.notes },
              { label: "Series IDs", value: detailModal.data.series_ids },
            ].filter(i => i.value && i.value !== "—").map(({ label, value }) => (
              <div key={label} className="flex justify-between py-2 border-b border-gray-100 dark:border-gray-800 last:border-0">
                <span className="text-sm text-gray-500">{label}</span>
                <span className="text-sm font-medium text-gray-900 dark:text-white text-right max-w-xs truncate">{value}</span>
              </div>
            ))}
          </div>
        </Modal>
      )}
    </div>
  )
}
'''

# Write backend files
print("=== Creating backend files ===")
for path, content in backend_files.items():
    full_path = os.path.join("backend", path)
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    with open(full_path, "w", encoding="utf-8") as f:
        f.write(content.strip())
    print(f"✅ {full_path}")

# Write frontend files
print("\n=== Creating frontend files ===")
for path, content in frontend_files.items():
    full_path = os.path.join("frontend/src", path)
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    with open(full_path, "w", encoding="utf-8") as f:
        f.write(content.strip())
    print(f"✅ {full_path}")

print("\n✅ Done! Now execute in Adminer:")
print("   Run the SQL in: backend/migrate.sql")
print("\nThen run:")
print("   cd backend && python -c \"from app.database import Base, engine; from app.models.inventory import Depot, Transfert; Base.metadata.create_all(bind=engine); print('OK')\"")
print("   python -m uvicorn main:app --reload --port 8800")