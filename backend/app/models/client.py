from sqlalchemy import Column, Integer, String, Date, DateTime, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
import enum


class ClientType(str, enum.Enum):
    particulier = "particulier"
    pos = "pos"


class Client(Base):
    __tablename__ = "clients"

    id = Column(Integer, primary_key=True, index=True)
    type = Column(Enum(ClientType), nullable=False)

    nom = Column(String(100), nullable=True)
    prenom = Column(String(100), nullable=True)

    code_pos = Column(String(50), nullable=True)
    nom_pos = Column(String(100), nullable=True)

    date_creation = Column(Date, nullable=True)
    date_suspension = Column(Date, nullable=True)

    zone = Column(String(100), nullable=True)
    secteur = Column(String(100), nullable=True)
    adresse = Column(String(200), nullable=True)

    responsable = Column(String(100), nullable=True)
    cin_responsable = Column(String(50), nullable=True)

    rne = Column(String(100), nullable=True)
    matricule_fiscale = Column(String(100), nullable=True)

    telephone = Column(String(20), nullable=True)
    email = Column(String(100), nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    invoices = relationship("Invoice", back_populates="client", cascade="all, delete-orphan")
    payments = relationship("Payment", back_populates="client", cascade="all, delete-orphan")
    tickets = relationship("Ticket", back_populates="client", cascade="all, delete-orphan")
    documents = relationship("Document", back_populates="client", cascade="all, delete-orphan")
    transactions = relationship("Transaction", back_populates="client", cascade="all, delete-orphan")