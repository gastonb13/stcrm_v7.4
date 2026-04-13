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