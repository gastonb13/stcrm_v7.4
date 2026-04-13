from sqlalchemy import Column, Integer, String, Text, DateTime, Date, Enum, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
import enum


class TicketPriorite(str, enum.Enum):
    faible = "faible"
    normale = "normale"
    haute = "haute"
    urgente = "urgente"


class TicketStatut(str, enum.Enum):
    ouvert = "ouvert"
    en_cours = "en_cours"
    resolu = "resolu"
    ferme = "ferme"


class Ticket(Base):
    __tablename__ = "tickets"

    id = Column(Integer, primary_key=True, index=True)
    numero = Column(String(50), unique=True, nullable=False, index=True)

    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False)
    assigne_a = Column(Integer, ForeignKey("users.id"), nullable=True)

    titre = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)

    priorite = Column(Enum(TicketPriorite), default=TicketPriorite.normale, nullable=False)
    statut = Column(Enum(TicketStatut), default=TicketStatut.ouvert, nullable=False)

    date_ouverture = Column(Date, nullable=False)
    date_resolution = Column(Date, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    client = relationship("Client", back_populates="tickets")
    assigne_user = relationship("User")
    commentaires = relationship("TicketCommentaire", back_populates="ticket", cascade="all, delete-orphan")


class TicketCommentaire(Base):
    __tablename__ = "ticket_commentaires"

    id = Column(Integer, primary_key=True, index=True)
    ticket_id = Column(Integer, ForeignKey("tickets.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    contenu = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    ticket = relationship("Ticket", back_populates="commentaires")
    user = relationship("User")