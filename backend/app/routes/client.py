from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional
from app.database import get_db
from app.models.client import Client, ClientType
from app.schemas.client import ClientCreate, ClientUpdate, ClientResponse, ClientListResponse
from app.utils.auth import get_current_user
from app.models.user import User

router = APIRouter(prefix="/clients", tags=["Clients"])


@router.post("/", response_model=ClientResponse)
def create_client(
    client_in: ClientCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    client = Client(**client_in.model_dump())
    db.add(client)
    db.commit()
    db.refresh(client)
    return client


@router.get("/", response_model=ClientListResponse)
def get_clients(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: Optional[str] = Query(None),
    type: Optional[ClientType] = Query(None),
    zone: Optional[str] = Query(None),
    secteur: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Client)

    if search:
        query = query.filter(
            Client.nom.ilike(f"%{search}%") |
            Client.prenom.ilike(f"%{search}%") |
            Client.nom_pos.ilike(f"%{search}%") |
            Client.code_pos.ilike(f"%{search}%") |
            Client.telephone.ilike(f"%{search}%")
        )
    if type:
        query = query.filter(Client.type == type)
    if zone:
        query = query.filter(Client.zone.ilike(f"%{zone}%"))
    if secteur:
        query = query.filter(Client.secteur.ilike(f"%{secteur}%"))

    total = query.count()
    clients = query.offset((page - 1) * page_size).limit(page_size).all()

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "results": clients,
    }


@router.get("/{client_id}", response_model=ClientResponse)
def get_client(
    client_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client introuvable")
    return client


@router.put("/{client_id}", response_model=ClientResponse)
def update_client(
    client_id: int,
    client_in: ClientUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client introuvable")

    for key, value in client_in.model_dump(exclude_unset=True).items():
        setattr(client, key, value)

    db.commit()
    db.refresh(client)
    return client


@router.delete("/{client_id}")
def delete_client(
    client_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client introuvable")

    db.delete(client)
    db.commit()
    return {"message": "Client supprimé"}