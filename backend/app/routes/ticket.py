from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional
from datetime import date
from app.database import get_db
from app.models.ticket import Ticket, TicketCommentaire, TicketStatut, TicketPriorite
from app.models.transaction import TransactionType
from app.schemas.ticket import (
    TicketCreate, TicketUpdate, TicketResponse, TicketListResponse,
    CommentaireCreate, CommentaireResponse,
)
from app.utils.auth import get_current_user
from app.utils.transaction_logger import log_transaction
from app.models.user import User

router = APIRouter(prefix="/tickets", tags=["Tickets"])


def generer_numero_ticket(db: Session) -> str:
    from datetime import date
    annee = date.today().year
    count = db.query(Ticket).filter(
        Ticket.numero.like(f"TKT-{annee}-%")
    ).count()
    return f"TKT-{annee}-{str(count + 1).zfill(4)}"


@router.post("/", response_model=TicketResponse)
def create_ticket(
    ticket_in: TicketCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    numero = generer_numero_ticket(db)
    ticket = Ticket(
        numero=numero,
        client_id=ticket_in.client_id,
        titre=ticket_in.titre,
        description=ticket_in.description,
        priorite=ticket_in.priorite,
        date_ouverture=ticket_in.date_ouverture,
        assigne_a=ticket_in.assigne_a,
    )
    db.add(ticket)
    db.flush()

    log_transaction(
        db=db,
        client_id=ticket_in.client_id,
        type=TransactionType.ticket_ouvert,
        description=f"Ticket ouvert : {ticket_in.titre} ({numero})",
        user_id=current_user.id,
        reference_id=ticket.id,
        reference_type="ticket",
    )

    db.commit()
    db.refresh(ticket)
    return ticket


@router.get("/", response_model=TicketListResponse)
def get_tickets(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    client_id: Optional[int] = Query(None),
    statut: Optional[TicketStatut] = Query(None),
    priorite: Optional[TicketPriorite] = Query(None),
    search: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Ticket)
    if client_id:
        query = query.filter(Ticket.client_id == client_id)
    if statut:
        query = query.filter(Ticket.statut == statut)
    if priorite:
        query = query.filter(Ticket.priorite == priorite)
    if search:
        query = query.filter(
            Ticket.titre.ilike(f"%{search}%") |
            Ticket.numero.ilike(f"%{search}%")
        )

    total = query.count()
    tickets = query.order_by(Ticket.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return {"total": total, "page": page, "page_size": page_size, "results": tickets}


@router.get("/{ticket_id}", response_model=TicketResponse)
def get_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket introuvable")
    return ticket


@router.put("/{ticket_id}", response_model=TicketResponse)
def update_ticket(
    ticket_id: int,
    ticket_in: TicketUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket introuvable")

    ancien_statut = ticket.statut

    for key, value in ticket_in.model_dump(exclude_unset=True).items():
        setattr(ticket, key, value)

    if ticket_in.statut and ticket_in.statut != ancien_statut:
        if ticket_in.statut == TicketStatut.resolu:
            if not ticket.date_resolution:
                ticket.date_resolution = date.today()
            log_transaction(
                db=db,
                client_id=ticket.client_id,
                type=TransactionType.ticket_resolu,
                description=f"Ticket résolu : {ticket.titre} ({ticket.numero})",
                user_id=current_user.id,
                reference_id=ticket.id,
                reference_type="ticket",
            )
        elif ticket_in.statut == TicketStatut.ferme:
            log_transaction(
                db=db,
                client_id=ticket.client_id,
                type=TransactionType.ticket_ferme,
                description=f"Ticket fermé : {ticket.titre} ({ticket.numero})",
                user_id=current_user.id,
                reference_id=ticket.id,
                reference_type="ticket",
            )

    db.commit()
    db.refresh(ticket)
    return ticket


@router.delete("/{ticket_id}")
def delete_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket introuvable")
    db.delete(ticket)
    db.commit()
    return {"message": "Ticket supprimé"}


@router.post("/{ticket_id}/commentaires", response_model=CommentaireResponse)
def add_commentaire(
    ticket_id: int,
    com_in: CommentaireCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket introuvable")

    commentaire = TicketCommentaire(
        ticket_id=ticket_id,
        user_id=current_user.id,
        contenu=com_in.contenu,
    )
    db.add(commentaire)
    db.commit()
    db.refresh(commentaire)
    return commentaire


@router.delete("/{ticket_id}/commentaires/{com_id}")
def delete_commentaire(
    ticket_id: int,
    com_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    com = db.query(TicketCommentaire).filter(
        TicketCommentaire.id == com_id,
        TicketCommentaire.ticket_id == ticket_id,
    ).first()
    if not com:
        raise HTTPException(status_code=404, detail="Commentaire introuvable")
    db.delete(com)
    db.commit()
    return {"message": "Commentaire supprimé"}