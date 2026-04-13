from sqlalchemy import Column, Integer, String, Text, DateTime, Enum, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
import enum


class DocumentType(str, enum.Enum):
    contrat = "contrat"
    cin = "cin"
    rne = "rne"
    facture = "facture"
    autre = "autre"


class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False)

    nom = Column(String(200), nullable=False)
    type = Column(Enum(DocumentType), default=DocumentType.autre, nullable=False)
    fichier_path = Column(String(500), nullable=False)
    fichier_nom_original = Column(String(200), nullable=False)
    fichier_taille = Column(Integer, nullable=True)
    fichier_type = Column(String(100), nullable=True)

    notes = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    client = relationship("Client", back_populates="documents")