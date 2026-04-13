from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from enum import Enum


class TransactionType(str, Enum):
    facture_creee = "facture_creee"
    facture_modifiee = "facture_modifiee"
    facture_annulee = "facture_annulee"
    paiement_recu = "paiement_recu"
    paiement_supprime = "paiement_supprime"
    ticket_ouvert = "ticket_ouvert"
    ticket_resolu = "ticket_resolu"
    ticket_ferme = "ticket_ferme"
    document_ajoute = "document_ajoute"
    document_supprime = "document_supprime"
    serie_transferee = "serie_transferee"
    serie_injectee = "serie_injectee"


class TransactionResponse(BaseModel):
    id: int
    client_id: int
    user_id: Optional[int] = None
    type: TransactionType
    description: str
    reference_id: Optional[int] = None
    reference_type: Optional[str] = None
    montant: Optional[float] = None
    created_at: datetime

    class Config:
        from_attributes = True


class TransactionListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    results: List[TransactionResponse]