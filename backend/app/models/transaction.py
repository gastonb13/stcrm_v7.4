from sqlalchemy import Column, Integer, String, Text, DateTime, Enum, ForeignKey, Float
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
import enum


class TransactionType(str, enum.Enum):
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


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    type = Column(Enum(TransactionType), nullable=False)
    description = Column(Text, nullable=False)

    reference_id = Column(Integer, nullable=True)
    reference_type = Column(String(50), nullable=True)
    montant = Column(Float, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    client = relationship("Client", back_populates="transactions")
    user = relationship("User")