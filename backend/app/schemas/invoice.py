from pydantic import BaseModel
from typing import Optional, List
from datetime import date, datetime
from enum import Enum
from fastapi.responses import StreamingResponse
import io
from app.utils.pdf_generator import generate_invoice_pdf


class InvoiceStatut(str, Enum):
    brouillon = "brouillon"
    envoyee = "envoyee"
    payee = "payee"
    partiellement_payee = "partiellement_payee"
    annulee = "annulee"


class InvoiceType(str, Enum):
    devis = "devis"
    facture = "facture"


class PaymentMode(str, Enum):
    especes = "especes"
    virement = "virement"
    cheque = "cheque"
    autre = "autre"


# ─── Lignes ──────────────────────────────────────────────
class LigneCreate(BaseModel):
    designation: str
    quantite: float = 1
    prix_unitaire: float = 0.0
    produit_id: Optional[int] = None


class LigneResponse(BaseModel):
    id: int
    designation: str
    quantite: float
    prix_unitaire: float
    total: float
    produit_id: Optional[int] = None

    class Config:
        from_attributes = True


# ─── Invoice ─────────────────────────────────────────────
class InvoiceCreate(BaseModel):
    type: InvoiceType = InvoiceType.facture
    client_id: int
    date_emission: date
    date_echeance: Optional[date] = None
    tva_taux: float = 19.0
    notes: Optional[str] = None
    lignes: List[LigneCreate]


class InvoiceUpdate(BaseModel):
    statut: Optional[InvoiceStatut] = None
    date_echeance: Optional[date] = None
    notes: Optional[str] = None
    tva_taux: Optional[float] = None
    lignes: Optional[List[LigneCreate]] = None


class InvoiceResponse(BaseModel):
    id: int
    numero: str
    type: InvoiceType
    statut: InvoiceStatut
    client_id: int
    date_emission: date
    date_echeance: Optional[date] = None
    notes: Optional[str] = None
    sous_total: float
    tva: float
    tva_taux: float
    total_ttc: float
    total_paye: float
    solde_restant: float
    created_at: datetime
    updated_at: Optional[datetime] = None
    lignes: List[LigneResponse] = []

    class Config:
        from_attributes = True


class InvoiceListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    results: List[InvoiceResponse]


# ─── Payment ─────────────────────────────────────────────
class PaymentCreate(BaseModel):
    invoice_id: int
    client_id: int
    montant: float
    mode: PaymentMode = PaymentMode.especes
    date_paiement: date
    reference: Optional[str] = None
    notes: Optional[str] = None


class PaymentResponse(BaseModel):
    id: int
    numero: str
    invoice_id: int
    client_id: int
    montant: float
    mode: PaymentMode
    date_paiement: date
    reference: Optional[str] = None
    notes: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class PaymentListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    results: List[PaymentResponse]
    
 