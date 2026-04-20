from sqlalchemy import Column, Integer, String, Text, Float, DateTime, Enum, ForeignKey, Date, Boolean, SmallInteger
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
import enum

class SerieStatut(str, enum.Enum):
    disponible = "disponible"
    transfere  = "transfere"
    injecte    = "injecte"

class TransfertSens(str, enum.Enum):
    entrepot_commercial = "entrepot_commercial"
    commercial_pos      = "commercial_pos"

class TypeSerie(str, enum.Enum):
    kit = "kit"
    sn  = "sn"

class Depot(Base):
    __tablename__ = "depots"
    id          = Column(Integer, primary_key=True, index=True)
    nom         = Column(String(200), nullable=False)
    adresse     = Column(Text, nullable=True)
    responsable = Column(String(200), nullable=True)
    actif       = Column(Boolean, nullable=True, default=True)
    created_at  = Column(DateTime(timezone=True), server_default=func.now())
    lots        = relationship("Lot", back_populates="depot")

class Categorie(Base):
    __tablename__ = "categories"
    id          = Column(Integer, primary_key=True, index=True)
    nom         = Column(String(100), nullable=False, unique=True)
    description = Column(Text, nullable=True)
    created_at  = Column(DateTime(timezone=True), server_default=func.now())
    produits    = relationship("Produit", back_populates="categorie")

class Produit(Base):
    __tablename__ = "produits"
    id            = Column(Integer, primary_key=True, index=True)
    nom           = Column(String(150), nullable=False)
    description   = Column(Text, nullable=True)
    reference     = Column(String(100), nullable=True)
    prix_unitaire = Column(Float, nullable=True)
    prix_achat    = Column(Float, nullable=True)
    prix_vente    = Column(Float, nullable=True)
    categorie_id  = Column(Integer, ForeignKey("categories.id"), nullable=True)
    code_barres   = Column(String(255), nullable=True)
    fournisseur   = Column(String(255), nullable=True)
    unite         = Column(String(50), nullable=True)
    emplacement   = Column(String(255), nullable=True)
    stock_minimum = Column(Integer, nullable=True, default=0)
    notes         = Column(Text, nullable=True)
    actif         = Column(Boolean, nullable=True, default=True)
    # Serialisation
    is_serialise  = Column(SmallInteger, nullable=True, default=0)
    type_serie    = Column(Enum(TypeSerie), nullable=True, default=TypeSerie.sn)
    created_at    = Column(DateTime(timezone=True), server_default=func.now())
    updated_at    = Column(DateTime(timezone=True), onupdate=func.now())
    categorie     = relationship("Categorie", back_populates="produits")
    lots          = relationship("Lot", back_populates="produit", cascade="all, delete-orphan")

class Lot(Base):
    __tablename__ = "lots"
    id         = Column(Integer, primary_key=True, index=True)
    produit_id = Column(Integer, ForeignKey("produits.id"), nullable=False)
    depot_id   = Column(Integer, ForeignKey("depots.id"), nullable=True)
    kit_debut  = Column(String(50), nullable=False)
    kit_fin    = Column(String(50), nullable=False)
    quantite   = Column(Integer, nullable=False)
    date_lot   = Column(Date, nullable=True)
    notes      = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    produit    = relationship("Produit", back_populates="lots")
    depot      = relationship("Depot", back_populates="lots")
    series     = relationship("Serie", back_populates="lot", cascade="all, delete-orphan")

class Serie(Base):
    __tablename__ = "series"
    id                    = Column(Integer, primary_key=True, index=True)
    lot_id                = Column(Integer, ForeignKey("lots.id"), nullable=False)
    produit_id            = Column(Integer, ForeignKey("produits.id"), nullable=False)
    numero                = Column(String(50), nullable=False, index=True)
    statut                = Column(Enum(SerieStatut), default=SerieStatut.disponible)
    client_id             = Column(Integer, ForeignKey("clients.id"), nullable=True)
    destination_injection = Column(String(200), nullable=True)
    date_transfert        = Column(Date, nullable=True)
    date_injection        = Column(Date, nullable=True)
    notes                 = Column(Text, nullable=True)
    commercial_id         = Column(Integer, ForeignKey("users.id"), nullable=True)
    depot_id              = Column(Integer, ForeignKey("depots.id"), nullable=True)
    pos_client_id         = Column(Integer, ForeignKey("clients.id"), nullable=True)
    created_at            = Column(DateTime(timezone=True), server_default=func.now())
    updated_at            = Column(DateTime(timezone=True), onupdate=func.now())
    lot        = relationship("Lot", back_populates="series")
    produit    = relationship("Produit")
    client     = relationship("Client", foreign_keys=[client_id])
    commercial = relationship("User",   foreign_keys=[commercial_id])
    pos_client = relationship("Client", foreign_keys=[pos_client_id])

class Transfert(Base):
    __tablename__ = "transferts"
    id                         = Column(Integer, primary_key=True, index=True)
    numero                     = Column(String(50), unique=True, nullable=False, index=True)
    sens                       = Column(Enum(TransfertSens), nullable=True)
    statut                     = Column(String(20), nullable=True, default="confirme")
    produit_id                 = Column(Integer, ForeignKey("produits.id"), nullable=False)
    lot_id                     = Column(Integer, ForeignKey("lots.id"), nullable=True)
    expediteur_id              = Column(Integer, ForeignKey("users.id"), nullable=False)
    destinataire_commercial_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    destinataire_client_id     = Column(Integer, ForeignKey("clients.id"), nullable=True)
    quantite                   = Column(Integer, nullable=False)
    date_transfert             = Column(Date, nullable=False)
    notes                      = Column(Text, nullable=True)
    series                     = Column(Text, nullable=True)
    direction                  = Column(String(50), nullable=True)
    depot_id                   = Column(Integer, ForeignKey("depots.id"), nullable=True)
    from_user_id               = Column(Integer, ForeignKey("users.id"), nullable=True)
    to_user_id                 = Column(Integer, ForeignKey("users.id"), nullable=True)
    to_client_id               = Column(Integer, ForeignKey("clients.id"), nullable=True)
    series_ids                 = Column(Text, nullable=True)
    created_at                 = Column(DateTime(timezone=True), server_default=func.now())
    updated_at                 = Column(DateTime(timezone=True), onupdate=func.now())
    produit                  = relationship("Produit")
    lot                      = relationship("Lot")
    depot                    = relationship("Depot")
    expediteur               = relationship("User", foreign_keys=[expediteur_id])
    from_user                = relationship("User", foreign_keys=[from_user_id])
    to_user                  = relationship("User", foreign_keys=[to_user_id])
    to_client                = relationship("Client", foreign_keys=[to_client_id])
    destinataire_commercial  = relationship("User",   foreign_keys=[destinataire_commercial_id])
    destinataire_client      = relationship("Client", foreign_keys=[destinataire_client_id])
