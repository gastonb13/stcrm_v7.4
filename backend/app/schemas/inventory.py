from pydantic import BaseModel, model_validator
from typing import Optional, List
from datetime import date, datetime
from enum import Enum


class SerieStatut(str, Enum):
    disponible = "disponible"
    transfere = "transfere"
    injecte = "injecte"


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
    prix_unitaire: Optional[float] = None
    categorie_id: Optional[int] = None


class ProduitUpdate(BaseModel):
    nom: Optional[str] = None
    description: Optional[str] = None
    reference: Optional[str] = None
    prix_unitaire: Optional[float] = None
    categorie_id: Optional[int] = None


class ProduitResponse(BaseModel):
    id: int
    nom: str
    description: Optional[str] = None
    reference: Optional[str] = None
    prix_unitaire: Optional[float] = None
    categorie_id: Optional[int] = None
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
                raise ValueError("kit_fin doit être supérieur ou égal à kit_debut")
            if (fin - debut + 1) > 100000:
                raise ValueError("Lot trop grand, maximum 100 000 séries par lot")
        except ValueError as e:
            raise ValueError(str(e))
        return self


class SerieResponse(BaseModel):
    id: int
    numero: str
    statut: SerieStatut
    client_id: Optional[int] = None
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


# ─── Serie Update ─────────────────────────────────────────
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