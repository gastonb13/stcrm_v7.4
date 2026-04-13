from sqlalchemy import Column, Integer, String, Text, Float, DateTime, Enum, ForeignKey, Date
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
import enum


class SerieStatut(str, enum.Enum):
    disponible = "disponible"
    transfere = "transfere"
    injecte = "injecte"


class Categorie(Base):
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True, index=True)
    nom = Column(String(100), nullable=False, unique=True)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    produits = relationship("Produit", back_populates="categorie")


class Produit(Base):
    __tablename__ = "produits"

    id = Column(Integer, primary_key=True, index=True)
    nom = Column(String(150), nullable=False)
    description = Column(Text, nullable=True)
    reference = Column(String(100), nullable=True, unique=True)
    prix_unitaire = Column(Float, nullable=True)
    categorie_id = Column(Integer, ForeignKey("categories.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    categorie = relationship("Categorie", back_populates="produits")
    lots = relationship("Lot", back_populates="produit", cascade="all, delete-orphan")


class Lot(Base):
    __tablename__ = "lots"

    id = Column(Integer, primary_key=True, index=True)
    produit_id = Column(Integer, ForeignKey("produits.id"), nullable=False)
    kit_debut = Column(String(50), nullable=False)
    kit_fin = Column(String(50), nullable=False)
    quantite = Column(Integer, nullable=False)
    date_lot = Column(Date, nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    produit = relationship("Produit", back_populates="lots")
    series = relationship("Serie", back_populates="lot", cascade="all, delete-orphan")


class Serie(Base):
    __tablename__ = "series"

    id = Column(Integer, primary_key=True, index=True)
    lot_id = Column(Integer, ForeignKey("lots.id"), nullable=False)
    produit_id = Column(Integer, ForeignKey("produits.id"), nullable=False)
    numero = Column(String(50), nullable=False, index=True)
    statut = Column(Enum(SerieStatut), default=SerieStatut.disponible, nullable=False)

    # Tracking
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=True)
    destination_injection = Column(String(200), nullable=True)
    date_transfert = Column(Date, nullable=True)
    date_injection = Column(Date, nullable=True)
    notes = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    lot = relationship("Lot", back_populates="series")
    produit = relationship("Produit")
    client = relationship("Client")