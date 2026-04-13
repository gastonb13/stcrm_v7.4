from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from enum import Enum


class DocumentType(str, Enum):
    contrat = "contrat"
    cin = "cin"
    rne = "rne"
    facture = "facture"
    autre = "autre"


class DocumentResponse(BaseModel):
    id: int
    client_id: int
    nom: str
    type: DocumentType
    fichier_path: str
    fichier_nom_original: str
    fichier_taille: Optional[int] = None
    fichier_type: Optional[str] = None
    notes: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class DocumentListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    results: List[DocumentResponse]