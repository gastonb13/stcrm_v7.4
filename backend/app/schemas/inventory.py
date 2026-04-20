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
    actif: Optional[bool] = True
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
                raise ValueError("kit_fin doit etre >= kit_debut")
            if (fin - debut + 1) > 100000:
                raise ValueError("Lot trop grand (max 100000)")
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
    direction: Optional[str] = None
    sens: Optional[str] = None
    produit_id: int
    lot_id: Optional[int] = None
    depot_id: Optional[int] = None
    from_user_id: Optional[int] = None
    expediteur_id: Optional[int] = None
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