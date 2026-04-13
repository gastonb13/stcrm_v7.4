from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.database import get_db
from app.models.client import Client
from app.models.invoice import Invoice, Payment, InvoiceStatut
from app.models.ticket import Ticket, TicketStatut
from app.models.document import Document
from app.models.transaction import Transaction
from app.models.inventory import Serie, SerieStatut
from app.utils.auth import get_current_user
from app.models.user import User
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime, date

router = APIRouter(prefix="/clients", tags=["Vue 360"])

class StatFinancier(BaseModel):
    total_factures: int
    total_ttc: float
    total_paye: float
    solde_restant: float
    factures_en_attente: int
    factures_payees: int
    factures_annulees: int

class StatTicket(BaseModel):
    total_tickets: int
    ouverts: int
    en_cours: int
    resolus: int
    fermes: int

class StatInventaire(BaseModel):
    total_series: int
    disponibles: int
    transferees: int
    injectees: int

class DerniereFacture(BaseModel):
    id: int
    numero: str
    statut: str
    total_ttc: float
    solde_restant: float
    date_emission: date
    class Config:
        from_attributes = True

class DernierPaiement(BaseModel):
    id: int
    numero: str
    montant: float
    mode: str
    date_paiement: date
    class Config:
        from_attributes = True

class DernierTicket(BaseModel):
    id: int
    numero: str
    titre: str
    statut: str
    priorite: str
    date_ouverture: date
    class Config:
        from_attributes = True

class DernierDocument(BaseModel):
    id: int
    nom: str
    type: str
    fichier_nom_original: str
    created_at: datetime
    class Config:
        from_attributes = True

class DerniereTransaction(BaseModel):
    id: int
    type: str
    description: str
    montant: Optional[float] = None
    created_at: datetime
    class Config:
        from_attributes = True

class ClientInfo(BaseModel):
    id: int
    type: str
    nom: Optional[str] = None
    prenom: Optional[str] = None
    nom_pos: Optional[str] = None
    code_pos: Optional[str] = None
    telephone: Optional[str] = None
    email: Optional[str] = None
    zone: Optional[str] = None
    secteur: Optional[str] = None
    adresse: Optional[str] = None
    responsable: Optional[str] = None
    cin_responsable: Optional[str] = None
    rne: Optional[str] = None
    matricule_fiscale: Optional[str] = None
    date_creation: Optional[date] = None
    date_suspension: Optional[date] = None
    created_at: datetime
    class Config:
        from_attributes = True

class Vue360Response(BaseModel):
    client: ClientInfo
    stats_financier: StatFinancier
    stats_tickets: StatTicket
    stats_inventaire: StatInventaire
    dernieres_factures: List[DerniereFacture]
    derniers_paiements: List[DernierPaiement]
    derniers_tickets: List[DernierTicket]
    derniers_documents: List[DernierDocument]
    dernieres_transactions: List[DerniereTransaction]

@router.get("/stats/global")
def get_global_stats(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    total_clients = db.query(Client).count()
    total_factures = db.query(Invoice).count()
    total_paye = db.query(func.sum(Invoice.total_paye)).scalar() or 0
    total_ttc = db.query(func.sum(Invoice.total_ttc)).scalar() or 0
    solde_restant = db.query(func.sum(Invoice.solde_restant)).scalar() or 0
    tickets_ouverts = db.query(Ticket).filter(Ticket.statut.in_([TicketStatut.ouvert, TicketStatut.en_cours])).count()
    series_disponibles = db.query(Serie).filter(Serie.statut == SerieStatut.disponible).count()
    total_documents = db.query(Document).count()
    return {"total_clients": total_clients, "total_factures": total_factures, "total_ttc": round(total_ttc, 3), "total_paye": round(total_paye, 3), "solde_restant": round(solde_restant, 3), "tickets_ouverts": tickets_ouverts, "series_disponibles": series_disponibles, "total_documents": total_documents}

@router.get("/{client_id}/overview", response_model=Vue360Response)
def get_client_overview(client_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client introuvable")
    invoices = db.query(Invoice).filter(Invoice.client_id == client_id).all()
    total_ttc = sum(i.total_ttc for i in invoices)
    total_paye = sum(i.total_paye for i in invoices)
    solde_restant = sum(i.solde_restant for i in invoices)
    stats_financier = StatFinancier(total_factures=len(invoices), total_ttc=round(total_ttc, 3), total_paye=round(total_paye, 3), solde_restant=round(solde_restant, 3), factures_en_attente=sum(1 for i in invoices if i.statut in [InvoiceStatut.envoyee, InvoiceStatut.partiellement_payee]), factures_payees=sum(1 for i in invoices if i.statut == InvoiceStatut.payee), factures_annulees=sum(1 for i in invoices if i.statut == InvoiceStatut.annulee))
    tickets = db.query(Ticket).filter(Ticket.client_id == client_id).all()
    stats_tickets = StatTicket(total_tickets=len(tickets), ouverts=sum(1 for t in tickets if t.statut == TicketStatut.ouvert), en_cours=sum(1 for t in tickets if t.statut == TicketStatut.en_cours), resolus=sum(1 for t in tickets if t.statut == TicketStatut.resolu), fermes=sum(1 for t in tickets if t.statut == TicketStatut.ferme))
    series = db.query(Serie).filter(Serie.client_id == client_id).all()
    stats_inventaire = StatInventaire(total_series=len(series), disponibles=sum(1 for s in series if s.statut == SerieStatut.disponible), transferees=sum(1 for s in series if s.statut == SerieStatut.transfere), injectees=sum(1 for s in series if s.statut == SerieStatut.injecte))
    dernieres_factures = db.query(Invoice).filter(Invoice.client_id == client_id).order_by(Invoice.created_at.desc()).limit(5).all()
    derniers_paiements = db.query(Payment).filter(Payment.client_id == client_id).order_by(Payment.created_at.desc()).limit(5).all()
    derniers_tickets = db.query(Ticket).filter(Ticket.client_id == client_id).order_by(Ticket.created_at.desc()).limit(5).all()
    derniers_documents = db.query(Document).filter(Document.client_id == client_id).order_by(Document.created_at.desc()).limit(5).all()
    dernieres_transactions = db.query(Transaction).filter(Transaction.client_id == client_id).order_by(Transaction.created_at.desc()).limit(10).all()
    return Vue360Response(client=client, stats_financier=stats_financier, stats_tickets=stats_tickets, stats_inventaire=stats_inventaire, dernieres_factures=dernieres_factures, derniers_paiements=derniers_paiements, derniers_tickets=derniers_tickets, derniers_documents=derniers_documents, dernieres_transactions=dernieres_transactions)
