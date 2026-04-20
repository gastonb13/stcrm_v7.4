from sqlalchemy import Column, Integer, String, Text, Numeric, DateTime, Enum, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
import enum

class VenteStatut(str, enum.Enum):
    ouverte  = "ouverte"
    validee  = "validee"
    annulee  = "annulee"

class VenteMode(str, enum.Enum):
    especes  = "especes"
    cheque   = "cheque"
    virement = "virement"
    carte    = "carte"
    mixte    = "mixte"

class Vente(Base):
    __tablename__ = "ventes"
    id               = Column(Integer, primary_key=True, index=True)
    numero           = Column(String(50), nullable=False, unique=True)
    client_id        = Column(Integer, ForeignKey("clients.id",  ondelete="SET NULL"), nullable=True)
    user_id          = Column(Integer, ForeignKey("users.id"),   nullable=False)
    mode_paiement    = Column(Enum(VenteMode), default=VenteMode.especes)
    montant_especes  = Column(Numeric(12,3), default=0)
    montant_carte    = Column(Numeric(12,3), default=0)
    montant_cheque   = Column(Numeric(12,3), default=0)
    sous_total       = Column(Numeric(12,3), default=0)
    remise           = Column(Numeric(12,3), default=0)
    tva_taux         = Column(Numeric(5,2),  default=19)
    tva              = Column(Numeric(12,3), default=0)
    total_ttc        = Column(Numeric(12,3), default=0)
    notes            = Column(Text, nullable=True)
    statut           = Column(Enum(VenteStatut), default=VenteStatut.ouverte)
    invoice_id       = Column(Integer, ForeignKey("invoices.id", ondelete="SET NULL"), nullable=True)
    created_at       = Column(DateTime(timezone=True), server_default=func.now())
    client   = relationship("Client")
    user     = relationship("User")
    invoice  = relationship("Invoice")
    lignes   = relationship("VenteLigne", back_populates="vente", cascade="all, delete-orphan")

class VenteLigne(Base):
    __tablename__ = "vente_lignes"
    id            = Column(Integer, primary_key=True, index=True)
    vente_id      = Column(Integer, ForeignKey("ventes.id", ondelete="CASCADE"), nullable=False)
    produit_id    = Column(Integer, ForeignKey("produits.id", ondelete="SET NULL"), nullable=True)
    designation   = Column(String(200), nullable=False)
    quantite      = Column(Numeric(10,3), default=1)
    prix_unitaire = Column(Numeric(12,3), nullable=False)
    remise_ligne  = Column(Numeric(12,3), default=0)
    total         = Column(Numeric(12,3), nullable=False)
    vente   = relationship("Vente", back_populates="lignes")
    produit = relationship("Produit")
