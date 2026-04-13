from pydantic import BaseModel
from typing import Optional, List
from datetime import date, datetime
from enum import Enum


class TicketPriorite(str, Enum):
    faible = "faible"
    normale = "normale"
    haute = "haute"
    urgente = "urgente"


class TicketStatut(str, Enum):
    ouvert = "ouvert"
    en_cours = "en_cours"
    resolu = "resolu"
    ferme = "ferme"


class CommentaireCreate(BaseModel):
    contenu: str


class CommentaireResponse(BaseModel):
    id: int
    ticket_id: int
    user_id: int
    contenu: str
    created_at: datetime

    class Config:
        from_attributes = True


class TicketCreate(BaseModel):
    client_id: int
    titre: str
    description: Optional[str] = None
    priorite: TicketPriorite = TicketPriorite.normale
    date_ouverture: date
    assigne_a: Optional[int] = None


class TicketUpdate(BaseModel):
    titre: Optional[str] = None
    description: Optional[str] = None
    priorite: Optional[TicketPriorite] = None
    statut: Optional[TicketStatut] = None
    assigne_a: Optional[int] = None
    date_resolution: Optional[date] = None


class TicketResponse(BaseModel):
    id: int
    numero: str
    client_id: int
    assigne_a: Optional[int] = None
    titre: str
    description: Optional[str] = None
    priorite: TicketPriorite
    statut: TicketStatut
    date_ouverture: date
    date_resolution: Optional[date] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    commentaires: List[CommentaireResponse] = []

    class Config:
        from_attributes = True


class TicketListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    results: List[TicketResponse]