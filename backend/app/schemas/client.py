from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import date, datetime
from enum import Enum


class ClientType(str, Enum):
    particulier = "particulier"
    pos = "pos"


class ClientBase(BaseModel):
    type: ClientType
    nom: Optional[str] = None
    prenom: Optional[str] = None
    code_pos: Optional[str] = None
    nom_pos: Optional[str] = None
    date_creation: Optional[date] = None
    date_suspension: Optional[date] = None
    zone: Optional[str] = None
    secteur: Optional[str] = None
    adresse: Optional[str] = None
    responsable: Optional[str] = None
    cin_responsable: Optional[str] = None
    rne: Optional[str] = None
    matricule_fiscale: Optional[str] = None
    telephone: Optional[str] = None
    email: Optional[str] = None


class ClientCreate(ClientBase):
    pass


class ClientUpdate(BaseModel):
    type: Optional[ClientType] = None
    nom: Optional[str] = None
    prenom: Optional[str] = None
    code_pos: Optional[str] = None
    nom_pos: Optional[str] = None
    date_creation: Optional[date] = None
    date_suspension: Optional[date] = None
    zone: Optional[str] = None
    secteur: Optional[str] = None
    adresse: Optional[str] = None
    responsable: Optional[str] = None
    cin_responsable: Optional[str] = None
    rne: Optional[str] = None
    matricule_fiscale: Optional[str] = None
    telephone: Optional[str] = None
    email: Optional[str] = None


class ClientResponse(ClientBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class ClientListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    results: list[ClientResponse]