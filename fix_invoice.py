import os

# ─── app/models/invoice.py ───────────────────────────────
models_content = '''
from sqlalchemy import Column, Integer, String, Text, Float, DateTime, Date, Enum, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
import enum


class InvoiceStatut(str, enum.Enum):
    brouillon = "brouillon"
    envoyee = "envoyee"
    payee = "payee"
    partiellement_payee = "partiellement_payee"
    annulee = "annulee"


class InvoiceType(str, enum.Enum):
    devis = "devis"
    facture = "facture"


class PaymentMode(str, enum.Enum):
    especes = "especes"
    virement = "virement"
    cheque = "cheque"
    autre = "autre"


class Invoice(Base):
    __tablename__ = "invoices"

    id = Column(Integer, primary_key=True, index=True)
    numero = Column(String(50), unique=True, nullable=False, index=True)
    type = Column(Enum(InvoiceType), nullable=False, default=InvoiceType.facture)
    statut = Column(Enum(InvoiceStatut), nullable=False, default=InvoiceStatut.brouillon)

    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False)

    date_emission = Column(Date, nullable=False)
    date_echeance = Column(Date, nullable=True)

    notes = Column(Text, nullable=True)

    sous_total = Column(Float, default=0.0)
    tva = Column(Float, default=0.0)
    tva_taux = Column(Float, default=19.0)
    total_ttc = Column(Float, default=0.0)
    total_paye = Column(Float, default=0.0)
    solde_restant = Column(Float, default=0.0)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    client = relationship("Client", back_populates="invoices")
    lignes = relationship("InvoiceLigne", back_populates="invoice", cascade="all, delete-orphan")
    payments = relationship("Payment", back_populates="invoice", cascade="all, delete-orphan")


class InvoiceLigne(Base):
    __tablename__ = "invoice_lignes"

    id = Column(Integer, primary_key=True, index=True)
    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=False)

    designation = Column(String(200), nullable=False)
    quantite = Column(Float, nullable=False, default=1)
    prix_unitaire = Column(Float, nullable=False, default=0.0)
    total = Column(Float, nullable=False, default=0.0)

    produit_id = Column(Integer, ForeignKey("produits.id"), nullable=True)

    invoice = relationship("Invoice", back_populates="lignes")
    produit = relationship("Produit")


class Payment(Base):
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True, index=True)
    numero = Column(String(50), unique=True, nullable=False, index=True)

    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=False)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False)

    montant = Column(Float, nullable=False)
    mode = Column(Enum(PaymentMode), nullable=False, default=PaymentMode.especes)
    date_paiement = Column(Date, nullable=False)
    reference = Column(String(100), nullable=True)
    notes = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    invoice = relationship("Invoice", back_populates="payments")
    client = relationship("Client", back_populates="payments")
'''.strip()

# ─── app/routes/invoice.py ───────────────────────────────
routes_content = '''
import io
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import Optional
from app.database import get_db
from app.models.invoice import Invoice, InvoiceLigne, Payment, InvoiceStatut, InvoiceType, PaymentMode
from app.models.transaction import TransactionType
from app.schemas.invoice import (
    InvoiceCreate, InvoiceUpdate, InvoiceResponse, InvoiceListResponse,
    PaymentCreate, PaymentResponse, PaymentListResponse,
)
from app.utils.auth import get_current_user
from app.utils.numerotation import generer_numero_facture, generer_numero_paiement
from app.utils.transaction_logger import log_transaction
from app.utils.pdf_generator import generate_invoice_pdf
from app.models.user import User

router = APIRouter(prefix="/factures", tags=["Factures & Paiements"])


def calculer_totaux(lignes_data, tva_taux):
    sous_total = sum(l.quantite * l.prix_unitaire for l in lignes_data)
    tva = round(sous_total * tva_taux / 100, 3)
    total_ttc = round(sous_total + tva, 3)
    return sous_total, tva, total_ttc


def update_statut_invoice(invoice: Invoice):
    if invoice.total_paye <= 0:
        if invoice.statut not in [InvoiceStatut.brouillon, InvoiceStatut.annulee]:
            invoice.statut = InvoiceStatut.envoyee
    elif invoice.total_paye >= invoice.total_ttc:
        invoice.statut = InvoiceStatut.payee
    else:
        invoice.statut = InvoiceStatut.partiellement_payee
    invoice.solde_restant = round(invoice.total_ttc - invoice.total_paye, 3)


@router.post("/", response_model=InvoiceResponse)
def create_invoice(
    inv_in: InvoiceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    numero = generer_numero_facture(db, inv_in.type)
    sous_total, tva, total_ttc = calculer_totaux(inv_in.lignes, inv_in.tva_taux)

    invoice = Invoice(
        numero=numero,
        type=inv_in.type,
        client_id=inv_in.client_id,
        date_emission=inv_in.date_emission,
        date_echeance=inv_in.date_echeance,
        tva_taux=inv_in.tva_taux,
        notes=inv_in.notes,
        sous_total=sous_total,
        tva=tva,
        total_ttc=total_ttc,
        total_paye=0.0,
        solde_restant=total_ttc,
    )
    db.add(invoice)
    db.flush()

    for l in inv_in.lignes:
        ligne = InvoiceLigne(
            invoice_id=invoice.id,
            designation=l.designation,
            quantite=l.quantite,
            prix_unitaire=l.prix_unitaire,
            total=round(l.quantite * l.prix_unitaire, 3),
            produit_id=l.produit_id,
        )
        db.add(ligne)

    log_transaction(
        db=db,
        client_id=inv_in.client_id,
        type=TransactionType.facture_creee,
        description=f"Facture creee : {numero} — {total_ttc} TND",
        user_id=current_user.id,
        reference_id=invoice.id,
        reference_type="invoice",
        montant=total_ttc,
    )

    db.commit()
    db.refresh(invoice)
    return invoice


@router.get("/", response_model=InvoiceListResponse)
def get_invoices(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    client_id: Optional[int] = Query(None),
    statut: Optional[InvoiceStatut] = Query(None),
    type: Optional[InvoiceType] = Query(None),
    search: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Invoice)
    if client_id:
        query = query.filter(Invoice.client_id == client_id)
    if statut:
        query = query.filter(Invoice.statut == statut)
    if type:
        query = query.filter(Invoice.type == type)
    if search:
        query = query.filter(Invoice.numero.ilike(f"%{search}%"))

    total = query.count()
    invoices = query.order_by(Invoice.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return {"total": total, "page": page, "page_size": page_size, "results": invoices}


@router.get("/paiements/", response_model=PaymentListResponse)
def get_payments(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    client_id: Optional[int] = Query(None),
    invoice_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Payment)
    if client_id:
        query = query.filter(Payment.client_id == client_id)
    if invoice_id:
        query = query.filter(Payment.invoice_id == invoice_id)

    total = query.count()
    payments = query.order_by(Payment.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return {"total": total, "page": page, "page_size": page_size, "results": payments}


@router.get("/paiements/{payment_id}", response_model=PaymentResponse)
def get_payment(
    payment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    payment = db.query(Payment).filter(Payment.id == payment_id).first()
    if not payment:
        raise HTTPException(status_code=404, detail="Paiement introuvable")
    return payment


@router.get("/{invoice_id}/pdf")
def get_invoice_pdf(
    invoice_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        pdf_bytes = generate_invoice_pdf(invoice_id, db)
        return StreamingResponse(
            io.BytesIO(pdf_bytes),
            media_type="application/pdf",
            headers={"Content-Disposition": f"inline; filename=facture_{invoice_id}.pdf"}
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur generation PDF: {str(e)}")


@router.get("/{invoice_id}", response_model=InvoiceResponse)
def get_invoice(
    invoice_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Facture introuvable")
    return invoice


@router.put("/{invoice_id}", response_model=InvoiceResponse)
def update_invoice(
    invoice_id: int,
    inv_in: InvoiceUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Facture introuvable")
    if invoice.statut == InvoiceStatut.annulee:
        raise HTTPException(status_code=400, detail="Impossible de modifier une facture annulee")

    if inv_in.statut:
        if inv_in.statut == InvoiceStatut.annulee:
            log_transaction(
                db=db,
                client_id=invoice.client_id,
                type=TransactionType.facture_annulee,
                description=f"Facture annulee : {invoice.numero}",
                user_id=current_user.id,
                reference_id=invoice.id,
                reference_type="invoice",
            )
        invoice.statut = inv_in.statut

    if inv_in.date_echeance:
        invoice.date_echeance = inv_in.date_echeance
    if inv_in.notes is not None:
        invoice.notes = inv_in.notes

    if inv_in.lignes is not None:
        db.query(InvoiceLigne).filter(InvoiceLigne.invoice_id == invoice_id).delete()
        tva_taux = inv_in.tva_taux or invoice.tva_taux
        sous_total, tva, total_ttc = calculer_totaux(inv_in.lignes, tva_taux)
        invoice.sous_total = sous_total
        invoice.tva = tva
        invoice.tva_taux = tva_taux
        invoice.total_ttc = total_ttc
        invoice.solde_restant = round(total_ttc - invoice.total_paye, 3)
        for l in inv_in.lignes:
            ligne = InvoiceLigne(
                invoice_id=invoice.id,
                designation=l.designation,
                quantite=l.quantite,
                prix_unitaire=l.prix_unitaire,
                total=round(l.quantite * l.prix_unitaire, 3),
                produit_id=l.produit_id,
            )
            db.add(ligne)

        log_transaction(
            db=db,
            client_id=invoice.client_id,
            type=TransactionType.facture_modifiee,
            description=f"Facture modifiee : {invoice.numero} — nouveau total {total_ttc} TND",
            user_id=current_user.id,
            reference_id=invoice.id,
            reference_type="invoice",
            montant=total_ttc,
        )

    db.commit()
    db.refresh(invoice)
    return invoice


@router.delete("/{invoice_id}")
def delete_invoice(
    invoice_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Facture introuvable")
    db.delete(invoice)
    db.commit()
    return {"message": "Facture supprimee"}


@router.post("/paiements/", response_model=PaymentResponse)
def create_payment(
    pay_in: PaymentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    invoice = db.query(Invoice).filter(Invoice.id == pay_in.invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Facture introuvable")
    if invoice.statut == InvoiceStatut.annulee:
        raise HTTPException(status_code=400, detail="Impossible de payer une facture annulee")
    if invoice.statut == InvoiceStatut.payee:
        raise HTTPException(status_code=400, detail="Facture deja entierement payee")

    numero = generer_numero_paiement(db)
    payment = Payment(
        numero=numero,
        invoice_id=pay_in.invoice_id,
        client_id=pay_in.client_id,
        montant=pay_in.montant,
        mode=pay_in.mode,
        date_paiement=pay_in.date_paiement,
        reference=pay_in.reference,
        notes=pay_in.notes,
    )
    db.add(payment)

    invoice.total_paye = round(invoice.total_paye + pay_in.montant, 3)
    update_statut_invoice(invoice)

    log_transaction(
        db=db,
        client_id=pay_in.client_id,
        type=TransactionType.paiement_recu,
        description=f"Paiement recu : {numero} — {pay_in.montant} TND ({pay_in.mode})",
        user_id=current_user.id,
        reference_id=invoice.id,
        reference_type="invoice",
        montant=pay_in.montant,
    )

    db.commit()
    db.refresh(payment)
    return payment


@router.delete("/paiements/{payment_id}")
def delete_payment(
    payment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    payment = db.query(Payment).filter(Payment.id == payment_id).first()
    if not payment:
        raise HTTPException(status_code=404, detail="Paiement introuvable")

    invoice = db.query(Invoice).filter(Invoice.id == payment.invoice_id).first()
    if invoice:
        invoice.total_paye = round(invoice.total_paye - payment.montant, 3)
        update_statut_invoice(invoice)
        log_transaction(
            db=db,
            client_id=payment.client_id,
            type=TransactionType.paiement_supprime,
            description=f"Paiement supprime : {payment.numero} — {payment.montant} TND",
            user_id=current_user.id,
            reference_id=invoice.id,
            reference_type="invoice",
            montant=payment.montant,
        )

    db.delete(payment)
    db.commit()
    return {"message": "Paiement supprime"}
'''.strip()

base = "backend"

files = {
    "app/models/invoice.py": models_content,
    "app/routes/invoice.py": routes_content,
}

for path, content in files.items():
    full_path = os.path.join(base, path)
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    with open(full_path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"Fixed: {full_path}")

print("\nDone!")