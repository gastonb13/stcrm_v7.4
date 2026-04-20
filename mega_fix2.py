import os

base_back = "backend"
base_front = "frontend/src"
files_back = {}
files_front = {}

# ============================================================
# SQL FIX - adapte au schema reel
# ============================================================
sql = """
-- Fix transferts table: ajouter colonnes manquantes
ALTER TABLE transferts ADD COLUMN IF NOT EXISTS direction VARCHAR(50) DEFAULT NULL;
ALTER TABLE transferts ADD COLUMN IF NOT EXISTS depot_id INT DEFAULT NULL;
ALTER TABLE transferts ADD COLUMN IF NOT EXISTS from_user_id INT DEFAULT NULL;
ALTER TABLE transferts ADD COLUMN IF NOT EXISTS to_user_id INT DEFAULT NULL;
ALTER TABLE transferts ADD COLUMN IF NOT EXISTS to_client_id INT DEFAULT NULL;
ALTER TABLE transferts ADD COLUMN IF NOT EXISTS series_ids TEXT DEFAULT NULL;

-- Fix company_settings: colonnes manquantes
ALTER TABLE company_settings ADD COLUMN IF NOT EXISTS transfert_footer TEXT DEFAULT NULL;
ALTER TABLE company_settings ADD COLUMN IF NOT EXISTS show_prices_on_bl TINYINT(1) DEFAULT 0;
ALTER TABLE company_settings ADD COLUMN IF NOT EXISTS require_depot_on_lot TINYINT(1) DEFAULT 1;

-- Fix users: is_commercial
ALTER TABLE users ADD COLUMN IF NOT EXISTS is_commercial TINYINT(1) DEFAULT 0;

-- Fix series: depot_id
ALTER TABLE series ADD COLUMN IF NOT EXISTS depot_id INT DEFAULT NULL;
ALTER TABLE series ADD COLUMN IF NOT EXISTS commercial_id INT DEFAULT NULL;
ALTER TABLE series ADD COLUMN IF NOT EXISTS pos_client_id INT DEFAULT NULL;

-- Fix lots: depot_id
ALTER TABLE lots ADD COLUMN IF NOT EXISTS depot_id INT DEFAULT NULL;

-- Fix produits: colonnes manquantes
ALTER TABLE produits ADD COLUMN IF NOT EXISTS code_barres VARCHAR(100) DEFAULT NULL;
ALTER TABLE produits ADD COLUMN IF NOT EXISTS prix_achat DECIMAL(10,2) DEFAULT NULL;
ALTER TABLE produits ADD COLUMN IF NOT EXISTS prix_vente DECIMAL(10,2) DEFAULT NULL;
ALTER TABLE produits ADD COLUMN IF NOT EXISTS unite VARCHAR(50) DEFAULT NULL;
ALTER TABLE produits ADD COLUMN IF NOT EXISTS emplacement VARCHAR(200) DEFAULT NULL;
ALTER TABLE produits ADD COLUMN IF NOT EXISTS fournisseur VARCHAR(200) DEFAULT NULL;
ALTER TABLE produits ADD COLUMN IF NOT EXISTS stock_minimum INT DEFAULT 0;
ALTER TABLE produits ADD COLUMN IF NOT EXISTS actif TINYINT(1) DEFAULT 1;

-- Assurer depot 1 existe
INSERT IGNORE INTO depots (id, nom, adresse, responsable, actif)
VALUES (1, 'Entrepot Principal', 'Siege social', 'Admin', 1);

-- Rattacher series/lots existants au depot 1 si NULL
UPDATE series SET depot_id = 1 WHERE depot_id IS NULL;
UPDATE lots SET depot_id = 1 WHERE depot_id IS NULL;

-- Mettre a jour is_commercial pour users existants selon permissions
UPDATE users SET is_commercial = 1 WHERE is_commercial = 0 AND JSON_EXTRACT(permissions, '$.inventaire') = true AND is_admin = 0;

-- Inserer settings par defaut si pas existant
INSERT IGNORE INTO company_settings (id, company_name, currency) VALUES (1, 'Mon Entreprise', 'TND');
"""

with open(os.path.join(base_back, "fix2.sql"), "w", encoding="utf-8") as f:
    f.write(sql)
print("✅ fix2.sql created")

# ============================================================
# BACKEND: models/inventory.py - compatible avec schema reel
# ============================================================
files_back["app/models/inventory.py"] = '''
from sqlalchemy import Column, Integer, String, Text, Float, DateTime, Enum, ForeignKey, Date, Boolean, DECIMAL
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
import enum


class SerieStatut(str, enum.Enum):
    disponible = "disponible"
    transfere = "transfere"
    injecte = "injecte"


class TransfertDirection(str, enum.Enum):
    entrepot_to_commercial = "entrepot_to_commercial"
    commercial_to_pos = "commercial_to_pos"


class Depot(Base):
    __tablename__ = "depots"
    id = Column(Integer, primary_key=True, index=True)
    nom = Column(String(200), nullable=False)
    adresse = Column(Text, nullable=True)
    responsable = Column(String(200), nullable=True)
    actif = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    lots = relationship("Lot", back_populates="depot")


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
    reference = Column(String(100), nullable=True)
    code_barres = Column(String(100), nullable=True)
    categorie_id = Column(Integer, ForeignKey("categories.id"), nullable=True)
    prix_unitaire = Column(Float, nullable=True)
    prix_achat = Column(DECIMAL(10, 2), nullable=True)
    prix_vente = Column(DECIMAL(10, 2), nullable=True)
    unite = Column(String(50), nullable=True)
    emplacement = Column(String(200), nullable=True)
    fournisseur = Column(String(200), nullable=True)
    stock_minimum = Column(Integer, default=0)
    actif = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    categorie = relationship("Categorie", back_populates="produits")
    lots = relationship("Lot", back_populates="produit", cascade="all, delete-orphan")


class Lot(Base):
    __tablename__ = "lots"
    id = Column(Integer, primary_key=True, index=True)
    produit_id = Column(Integer, ForeignKey("produits.id"), nullable=False)
    depot_id = Column(Integer, ForeignKey("depots.id"), nullable=True)
    kit_debut = Column(String(50), nullable=False)
    kit_fin = Column(String(50), nullable=False)
    quantite = Column(Integer, nullable=False)
    date_lot = Column(Date, nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    produit = relationship("Produit", back_populates="lots")
    depot = relationship("Depot", back_populates="lots")
    series = relationship("Serie", back_populates="lot", cascade="all, delete-orphan")


class Serie(Base):
    __tablename__ = "series"
    id = Column(Integer, primary_key=True, index=True)
    lot_id = Column(Integer, ForeignKey("lots.id"), nullable=False)
    produit_id = Column(Integer, ForeignKey("produits.id"), nullable=False)
    depot_id = Column(Integer, ForeignKey("depots.id"), nullable=True)
    numero = Column(String(50), nullable=False, index=True)
    statut = Column(Enum(SerieStatut), default=SerieStatut.disponible, nullable=False)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=True)
    commercial_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    pos_client_id = Column(Integer, ForeignKey("clients.id"), nullable=True)
    destination_injection = Column(String(200), nullable=True)
    date_transfert = Column(Date, nullable=True)
    date_injection = Column(Date, nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    lot = relationship("Lot", back_populates="series")
    produit = relationship("Produit")
    client = relationship("Client", foreign_keys=[client_id])
    commercial = relationship("User", foreign_keys=[commercial_id])
    pos_client = relationship("Client", foreign_keys=[pos_client_id])


class Transfert(Base):
    __tablename__ = "transferts"
    id = Column(Integer, primary_key=True, index=True)
    numero = Column(String(50), unique=True, nullable=False, index=True)
    # Colonnes existantes dans le schema reel
    sens = Column(String(50), nullable=True)
    statut = Column(String(50), nullable=True, default="confirme")
    # Nouvelles colonnes qu on a ajoutees
    direction = Column(String(50), nullable=True)
    depot_id = Column(Integer, ForeignKey("depots.id"), nullable=True)
    produit_id = Column(Integer, ForeignKey("produits.id"), nullable=False)
    lot_id = Column(Integer, ForeignKey("lots.id"), nullable=True)
    expediteur_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    from_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    to_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    to_client_id = Column(Integer, ForeignKey("clients.id"), nullable=True)
    destinataire_commercial_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    destinataire_client_id = Column(Integer, ForeignKey("clients.id"), nullable=True)
    quantite = Column(Integer, nullable=False)
    series_ids = Column(Text, nullable=True)
    series = Column(Text, nullable=True)
    date_transfert = Column(Date, nullable=False)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    produit = relationship("Produit")
    lot = relationship("Lot")
    depot = relationship("Depot")
    expediteur = relationship("User", foreign_keys=[expediteur_id])
    from_user = relationship("User", foreign_keys=[from_user_id])
    to_user = relationship("User", foreign_keys=[to_user_id])
    to_client = relationship("Client", foreign_keys=[to_client_id])
'''

# ============================================================
# BACKEND: models/settings.py
# ============================================================
files_back["app/models/settings.py"] = '''
from sqlalchemy import Column, Integer, String, Text, Boolean
from app.database import Base


class CompanySettings(Base):
    __tablename__ = "company_settings"
    id = Column(Integer, primary_key=True, index=True)
    company_name = Column(String(200), default="Mon Entreprise")
    company_address = Column(Text, nullable=True)
    company_phone = Column(String(50), nullable=True)
    company_email = Column(String(100), nullable=True)
    company_website = Column(String(100), nullable=True)
    company_logo_path = Column(String(500), nullable=True)
    tax_number = Column(String(100), nullable=True)
    rne = Column(String(100), nullable=True)
    bank_name = Column(String(100), nullable=True)
    bank_rib = Column(String(100), nullable=True)
    bank_iban = Column(String(100), nullable=True)
    invoice_footer = Column(Text, nullable=True)
    transfert_footer = Column(Text, nullable=True)
    invoice_prefix = Column(String(20), default="FAC")
    devis_prefix = Column(String(20), default="DEV")
    currency = Column(String(10), default="TND")
    show_prices_on_bl = Column(Boolean, default=False)
    require_depot_on_lot = Column(Boolean, default=True)
'''

# ============================================================
# BACKEND: routes/settings.py
# ============================================================
files_back["app/routes/settings.py"] = '''
import os
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from app.database import get_db
from app.models.settings import CompanySettings
from app.utils.auth import get_current_user, get_current_admin
from app.models.user import User

router = APIRouter(prefix="/settings", tags=["Parametres"])


class SettingsUpdate(BaseModel):
    company_name: Optional[str] = None
    company_address: Optional[str] = None
    company_phone: Optional[str] = None
    company_email: Optional[str] = None
    company_website: Optional[str] = None
    tax_number: Optional[str] = None
    rne: Optional[str] = None
    bank_name: Optional[str] = None
    bank_rib: Optional[str] = None
    bank_iban: Optional[str] = None
    invoice_footer: Optional[str] = None
    transfert_footer: Optional[str] = None
    currency: Optional[str] = None
    show_prices_on_bl: Optional[bool] = None
    require_depot_on_lot: Optional[bool] = None


class SettingsResponse(BaseModel):
    id: int
    company_name: str = "Mon Entreprise"
    company_address: Optional[str] = None
    company_phone: Optional[str] = None
    company_email: Optional[str] = None
    company_website: Optional[str] = None
    company_logo_path: Optional[str] = None
    tax_number: Optional[str] = None
    rne: Optional[str] = None
    bank_name: Optional[str] = None
    bank_rib: Optional[str] = None
    bank_iban: Optional[str] = None
    invoice_footer: Optional[str] = None
    transfert_footer: Optional[str] = None
    currency: str = "TND"
    show_prices_on_bl: bool = False
    require_depot_on_lot: bool = True
    class Config:
        from_attributes = True


def get_or_create(db: Session) -> CompanySettings:
    s = db.query(CompanySettings).first()
    if not s:
        s = CompanySettings(company_name="Mon Entreprise", currency="TND")
        db.add(s)
        db.commit()
        db.refresh(s)
    return s


@router.get("/", response_model=SettingsResponse)
def get_settings(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return get_or_create(db)


@router.put("/", response_model=SettingsResponse)
def update_settings(data: SettingsUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_admin)):
    s = get_or_create(db)
    for k, v in data.model_dump(exclude_unset=True).items():
        if v is not None or k in ("show_prices_on_bl", "require_depot_on_lot"):
            setattr(s, k, v)
    db.commit()
    db.refresh(s)
    return s


@router.post("/logo")
async def upload_logo(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    if file.content_type not in ["image/jpeg", "image/png", "image/jpg", "image/svg+xml"]:
        raise HTTPException(status_code=400, detail="Format non autorise")
    logo_dir = os.path.join("uploads", "logo")
    os.makedirs(logo_dir, exist_ok=True)
    ext = file.filename.split(".")[-1]
    path = os.path.join(logo_dir, f"logo.{ext}")
    content = await file.read()
    with open(path, "wb") as f:
        f.write(content)
    s = get_or_create(db)
    s.company_logo_path = path
    db.commit()
    return {"message": "Logo uploade", "path": path}
'''

# ============================================================
# BACKEND: utils/pdf_bl.py - version corrigee
# ============================================================
files_back["app/utils/pdf_bl.py"] = '''
import io
import os
import qrcode
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer,
    Table, TableStyle, HRFlowable)
from reportlab.platypus import Image as RLImage
from reportlab.lib.enums import TA_RIGHT, TA_CENTER, TA_LEFT
from sqlalchemy.orm import Session

PRIMARY = colors.HexColor("#0284c7")
DARK = colors.HexColor("#1e293b")
GRAY = colors.HexColor("#64748b")
LIGHT = colors.HexColor("#f8fafc")
BORDER = colors.HexColor("#e2e8f0")
SUCCESS = colors.HexColor("#16a34a")
PURPLE = colors.HexColor("#7c3aed")
ORANGE = colors.HexColor("#ea580c")


def P(text, size=9, bold=False, color=None, align=TA_LEFT):
    if color is None:
        color = DARK
    weight = "Helvetica-Bold" if bold else "Helvetica"
    return Paragraph(str(text or ""), ParagraphStyle(
        "p", fontName=weight, fontSize=size,
        textColor=color, alignment=align, leading=size * 1.4
    ))


def generate_bl_pdf(transfert_id: int, db: Session) -> bytes:
    from app.models.inventory import Transfert, Serie, Produit, Lot, Depot
    from app.models.user import User
    from app.models.client import Client
    from app.models.settings import CompanySettings

    transfert = db.query(Transfert).filter(Transfert.id == transfert_id).first()
    if not transfert:
        raise ValueError(f"Transfert {transfert_id} introuvable")

    company = db.query(CompanySettings).first()
    if not company:
        company = CompanySettings(company_name="Mon Entreprise", currency="TND")

    show_prices = bool(getattr(company, "show_prices_on_bl", False))
    currency = getattr(company, "currency", "TND") or "TND"

    # Direction
    direction_val = transfert.direction or transfert.sens or "entrepot_to_commercial"
    is_to_commercial = "entrepot" in str(direction_val) or direction_val == "entrepot_to_commercial"
    direction_label = "Entrepot → Commercial" if is_to_commercial else "Commercial → POS"
    direction_color = PURPLE if is_to_commercial else ORANGE

    produit = db.query(Produit).filter(Produit.id == transfert.produit_id).first()
    lot = db.query(Lot).filter(Lot.id == transfert.lot_id).first() if transfert.lot_id else None
    depot_id = transfert.depot_id or (lot.depot_id if lot else None)
    depot = db.query(Depot).filter(Depot.id == depot_id).first() if depot_id else None

    # Expediteur
    from_id = transfert.from_user_id or transfert.expediteur_id
    from_user = db.query(User).filter(User.id == from_id).first() if from_id else None

    # Destinataire
    to_user_id = transfert.to_user_id or transfert.destinataire_commercial_id
    to_client_id = transfert.to_client_id or transfert.destinataire_client_id
    to_user = db.query(User).filter(User.id == to_user_id).first() if to_user_id else None
    to_client = db.query(Client).filter(Client.id == to_client_id).first() if to_client_id else None

    # Series
    series_ids = []
    if transfert.series_ids:
        try:
            series_ids = [int(x.strip()) for x in str(transfert.series_ids).split(",") if x.strip().isdigit()]
        except:
            pass

    series_list = []
    if series_ids:
        series_list = db.query(Serie).filter(Serie.id.in_(series_ids)).all()

    # Si pas de series_ids, essayer via series text (ancien format)
    if not series_list and transfert.series:
        import json
        try:
            numeros = json.loads(transfert.series)
            if numeros:
                series_list = db.query(Serie).filter(Serie.numero.in_(numeros)).all()
        except:
            pass

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        rightMargin=15*mm, leftMargin=15*mm,
        topMargin=15*mm, bottomMargin=15*mm
    )
    story = []

    # HEADER
    header_data = [[
        P(getattr(company, "company_name", "Mon Entreprise"), size=16, bold=True, color=PRIMARY),
        P(f"BON DE LIVRAISON<br/>{transfert.numero}", size=14, bold=True, color=direction_color, align=TA_RIGHT),
    ]]
    ht = Table(header_data, colWidths=[95*mm, 90*mm])
    ht.setStyle(TableStyle([("VALIGN", (0,0),(-1,-1),"MIDDLE")]))
    story.append(ht)
    story.append(Spacer(1, 3*mm))

    # Company info
    info_parts = []
    if getattr(company, "company_address", None): info_parts.append(str(company.company_address))
    if getattr(company, "company_phone", None): info_parts.append(f"Tel: {company.company_phone}")
    if getattr(company, "company_email", None): info_parts.append(f"Email: {company.company_email}")
    if getattr(company, "tax_number", None): info_parts.append(f"MF: {company.tax_number}")
    if info_parts:
        story.append(P(" | ".join(info_parts), size=8, color=GRAY))
        story.append(Spacer(1, 2*mm))

    story.append(HRFlowable(width="100%", thickness=2, color=direction_color))
    story.append(Spacer(1, 4*mm))

    # Boxes SOURCE / DESTINATION / DETAILS
    def info_box(title, lines, box_color):
        data = [[P(title, bold=True, size=9, color=colors.white)]]
        for line in lines:
            data.append([P(line, size=8)])
        t = Table(data, colWidths=[57*mm])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0,0),(0,0), box_color),
            ("TOPPADDING", (0,0),(-1,-1), 4),
            ("BOTTOMPADDING", (0,0),(-1,-1), 4),
            ("LEFTPADDING", (0,0),(-1,-1), 8),
            ("BOX", (0,0),(-1,-1), 0.5, BORDER),
        ]))
        return t

    from_lines = []
    if depot: from_lines.append(f"Depot: {depot.nom}")
    if from_user: from_lines.append(f"Expediteur: {from_user.full_name}")

    to_lines = []
    if to_user:
        to_lines.append(f"Commercial: {to_user.full_name}")
        if to_user.email: to_lines.append(f"Email: {to_user.email}")
    if to_client:
        name = to_client.nom_pos or to_client.nom or f"Client #{to_client.id}"
        to_lines.append(f"POS: {name}")
        if to_client.adresse: to_lines.append(f"Adresse: {to_client.adresse}")
        if to_client.telephone: to_lines.append(f"Tel: {to_client.telephone}")

    meta_lines = [
        f"Direction: {direction_label}",
        f"Date: {transfert.date_transfert}",
        f"Produit: {produit.nom if produit else 'N/A'}",
    ]
    if lot: meta_lines.append(f"Lot: {lot.kit_debut} - {lot.kit_fin}")
    meta_lines.append(f"Quantite: {transfert.quantite} serie(s)")

    boxes = [[
        info_box("SOURCE", from_lines or ["Entrepot principal"], PURPLE),
        info_box("DESTINATION", to_lines or ["—"], ORANGE),
        info_box("DETAILS", meta_lines, direction_color),
    ]]
    bt = Table(boxes, colWidths=[60*mm, 60*mm, 65*mm])
    bt.setStyle(TableStyle([
        ("VALIGN", (0,0),(-1,-1), "TOP"),
        ("LEFTPADDING", (1,0),(2,0), 4),
    ]))
    story.append(bt)
    story.append(Spacer(1, 6*mm))

    # SERIES TABLE
    story.append(P(f"DETAIL DES SERIES ({len(series_list)} elements)", bold=True, size=10, color=direction_color))
    story.append(Spacer(1, 2*mm))

    if series_list:
        headers = ["#", "Numero de serie", "Statut"]
        col_widths = [12*mm, 95*mm, 40*mm]
        if show_prices and produit and (produit.prix_vente or produit.prix_unitaire):
            headers.append("Prix")
            col_widths = [10*mm, 70*mm, 40*mm, 35*mm]

        table_data = [[P(h, bold=True, size=8, color=colors.white) for h in headers]]
        for i, s in enumerate(series_list):
            row = [
                P(str(i+1), size=8, align=TA_CENTER),
                P(s.numero, size=9, bold=True),
                P(str(s.statut.value).upper() if hasattr(s.statut, "value") else str(s.statut).upper(), size=8, color=GRAY),
            ]
            if show_prices and produit and (produit.prix_vente or produit.prix_unitaire):
                prix = float(produit.prix_vente or produit.prix_unitaire or 0)
                row.append(P(f"{prix:.3f} {currency}", size=8, align=TA_RIGHT))
            table_data.append(row)

        st = Table(table_data, colWidths=col_widths)
        row_styles = [("BACKGROUND", (0,0),(-1,0), direction_color)]
        for r in range(1, len(table_data)):
            bg = LIGHT if r % 2 == 0 else colors.white
            row_styles.append(("BACKGROUND", (0,r),(-1,r), bg))
        st.setStyle(TableStyle(row_styles + [
            ("GRID", (0,0),(-1,-1), 0.3, BORDER),
            ("TOPPADDING", (0,0),(-1,-1), 4),
            ("BOTTOMPADDING", (0,0),(-1,-1), 4),
            ("LEFTPADDING", (0,0),(-1,-1), 6),
        ]))
        story.append(st)
    else:
        story.append(P(f"Transfert de {transfert.quantite} series (details non disponibles)", size=9, color=GRAY))

    story.append(Spacer(1, 6*mm))

    # QR + SIGNATURES
    qr_data = f"BL:{transfert.numero}|Qte:{transfert.quantite}|Date:{transfert.date_transfert}"
    try:
        qr_img_obj = qrcode.make(qr_data)
        qr_buf = io.BytesIO()
        qr_img_obj.save(qr_buf, format="PNG")
        qr_buf.seek(0)
        qr = RLImage(qr_buf, width=25*mm, height=25*mm)
    except Exception:
        qr = P("QR", size=8)

    notes_text = transfert.notes or "Aucune"
    bl_footer = getattr(company, "transfert_footer", "") or "Document genere automatiquement - STCRM"

    from_name = from_user.full_name if from_user else "_____________"
    to_name = (to_user.full_name if to_user else (to_client.nom_pos or to_client.nom if to_client else "_____________"))

    sig_data = [[
        P(f"Notes: {notes_text}", size=8, color=GRAY),
        qr,
        Table([
            [P("Signature expediteur:", size=8, bold=True, color=GRAY)],
            [P(f"\n\n{from_name}", size=8)],
            [P("Signature recepteur:", size=8, bold=True, color=GRAY)],
            [P(f"\n\n{to_name}", size=8)],
        ], colWidths=[55*mm]),
    ]]
    sig_t = Table(sig_data, colWidths=[65*mm, 30*mm, 60*mm])
    sig_t.setStyle(TableStyle([
        ("VALIGN", (0,0),(-1,-1), "TOP"),
        ("ALIGN", (1,0),(1,0), "CENTER"),
        ("BOX", (0,0),(0,0), 0.5, BORDER),
        ("BOX", (2,0),(2,0), 0.5, BORDER),
        ("TOPPADDING", (0,0),(-1,-1), 6),
        ("LEFTPADDING", (0,0),(-1,-1), 6),
    ]))
    story.append(sig_t)
    story.append(Spacer(1, 4*mm))
    story.append(HRFlowable(width="100%", thickness=0.5, color=BORDER))
    story.append(Spacer(1, 2*mm))
    story.append(P(bl_footer, size=7, color=GRAY, align=TA_CENTER))

    doc.build(story)
    buffer.seek(0)
    return buffer.read()
'''

# ============================================================
# BACKEND: routes/inventory.py - fix transfert
# ============================================================
files_back["app/routes/inventory.py"] = '''
import io
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import Optional, List
from app.database import get_db
from app.models.inventory import (
    Categorie, Produit, Lot, Serie, SerieStatut,
    Transfert, TransfertDirection, Depot
)
from app.models.user import User
from app.schemas.inventory import (
    CategorieCreate, CategorieResponse,
    DepotCreate, DepotResponse,
    ProduitCreate, ProduitUpdate, ProduitResponse, ProduitListResponse,
    LotCreate, LotResponse, LotSummaryResponse,
    SerieUpdate, SerieResponse, SerieListResponse,
    TransfertCreate, TransfertResponse, TransfertListResponse,
)
from app.utils.auth import get_current_user

router = APIRouter(prefix="/inventaire", tags=["Inventaire"])


def can_transfer(user: User) -> bool:
    if user.is_admin or user.is_commercial:
        return True
    return (user.permissions or {}).get("transferts", False)


def gen_trf_numero(db: Session) -> str:
    from datetime import date
    y = date.today().year
    count = db.query(Transfert).filter(Transfert.numero.like(f"TRF-{y}-%")).count()
    return f"TRF-{y}-{str(count+1).zfill(4)}"


# ─── DEPOTS ──────────────────────────────────────────────

@router.get("/depots", response_model=List[DepotResponse])
def get_depots(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(Depot).filter(Depot.actif == True).all()


@router.post("/depots", response_model=DepotResponse)
def create_depot(depot_in: DepotCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Admin requis")
    depot = Depot(**depot_in.model_dump())
    db.add(depot); db.commit(); db.refresh(depot)
    return depot


@router.put("/depots/{depot_id}", response_model=DepotResponse)
def update_depot(depot_id: int, depot_in: DepotCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Admin requis")
    depot = db.query(Depot).filter(Depot.id == depot_id).first()
    if not depot:
        raise HTTPException(status_code=404, detail="Depot introuvable")
    for k, v in depot_in.model_dump(exclude_unset=True).items():
        setattr(depot, k, v)
    db.commit(); db.refresh(depot)
    return depot


@router.delete("/depots/{depot_id}")
def delete_depot(depot_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Admin requis")
    depot = db.query(Depot).filter(Depot.id == depot_id).first()
    if not depot:
        raise HTTPException(status_code=404, detail="Depot introuvable")
    depot.actif = False; db.commit()
    return {"message": "Depot desactive"}


# ─── CATEGORIES ──────────────────────────────────────────

@router.get("/categories", response_model=List[CategorieResponse])
def get_categories(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(Categorie).all()


@router.post("/categories", response_model=CategorieResponse)
def create_categorie(cat_in: CategorieCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if db.query(Categorie).filter(Categorie.nom == cat_in.nom).first():
        raise HTTPException(status_code=400, detail="Categorie deja existante")
    cat = Categorie(**cat_in.model_dump())
    db.add(cat); db.commit(); db.refresh(cat)
    return cat


@router.delete("/categories/{cat_id}")
def delete_categorie(cat_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    cat = db.query(Categorie).filter(Categorie.id == cat_id).first()
    if not cat:
        raise HTTPException(status_code=404, detail="Categorie introuvable")
    db.delete(cat); db.commit()
    return {"message": "Supprimee"}


# ─── PRODUITS ────────────────────────────────────────────

@router.get("/produits", response_model=ProduitListResponse)
def get_produits(
    page: int = Query(1, ge=1), page_size: int = Query(100, ge=1, le=500),
    search: Optional[str] = Query(None), categorie_id: Optional[int] = Query(None),
    db: Session = Depends(get_db), current_user: User = Depends(get_current_user),
):
    q = db.query(Produit)
    if search:
        q = q.filter(
            Produit.nom.ilike(f"%{search}%") |
            Produit.reference.ilike(f"%{search}%") |
            Produit.code_barres.ilike(f"%{search}%")
        )
    if categorie_id:
        q = q.filter(Produit.categorie_id == categorie_id)
    total = q.count()
    return {"total": total, "page": page, "page_size": page_size,
            "results": q.offset((page-1)*page_size).limit(page_size).all()}


@router.get("/produits/{produit_id}", response_model=ProduitResponse)
def get_produit(produit_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    p = db.query(Produit).filter(Produit.id == produit_id).first()
    if not p: raise HTTPException(status_code=404, detail="Produit introuvable")
    return p


@router.post("/produits", response_model=ProduitResponse)
def create_produit(produit_in: ProduitCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    p = Produit(**produit_in.model_dump())
    db.add(p); db.commit(); db.refresh(p)
    return p


@router.put("/produits/{produit_id}", response_model=ProduitResponse)
def update_produit(produit_id: int, produit_in: ProduitUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    p = db.query(Produit).filter(Produit.id == produit_id).first()
    if not p: raise HTTPException(status_code=404, detail="Produit introuvable")
    for k, v in produit_in.model_dump(exclude_unset=True).items():
        setattr(p, k, v)
    db.commit(); db.refresh(p)
    return p


@router.delete("/produits/{produit_id}")
def delete_produit(produit_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    p = db.query(Produit).filter(Produit.id == produit_id).first()
    if not p: raise HTTPException(status_code=404, detail="Produit introuvable")
    db.delete(p); db.commit()
    return {"message": "Supprime"}


# ─── LOTS ────────────────────────────────────────────────

@router.get("/lots", response_model=List[LotSummaryResponse])
def get_lots(
    produit_id: Optional[int] = Query(None), depot_id: Optional[int] = Query(None),
    db: Session = Depends(get_db), current_user: User = Depends(get_current_user),
):
    q = db.query(Lot)
    if produit_id: q = q.filter(Lot.produit_id == produit_id)
    if depot_id: q = q.filter(Lot.depot_id == depot_id)
    lots = q.all()
    result = []
    for lot in lots:
        s = lot.series
        result.append({**lot.__dict__,
            "total_disponible": sum(1 for x in s if x.statut == SerieStatut.disponible),
            "total_transfere": sum(1 for x in s if x.statut == SerieStatut.transfere),
            "total_injecte": sum(1 for x in s if x.statut == SerieStatut.injecte),
        })
    return result


@router.get("/lots/{lot_id}", response_model=LotResponse)
def get_lot_detail(lot_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    lot = db.query(Lot).filter(Lot.id == lot_id).first()
    if not lot: raise HTTPException(status_code=404, detail="Lot introuvable")
    return lot


@router.post("/lots", response_model=LotSummaryResponse)
def create_lot(lot_in: LotCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if not db.query(Produit).filter(Produit.id == lot_in.produit_id).first():
        raise HTTPException(status_code=404, detail="Produit introuvable")
    debut = int(lot_in.kit_debut)
    fin = int(lot_in.kit_fin)
    quantite = fin - debut + 1
    pad = len(lot_in.kit_fin)
    lot = Lot(produit_id=lot_in.produit_id, depot_id=lot_in.depot_id,
              kit_debut=lot_in.kit_debut, kit_fin=lot_in.kit_fin,
              quantite=quantite, date_lot=lot_in.date_lot, notes=lot_in.notes)
    db.add(lot); db.flush()
    db.bulk_save_objects([
        Serie(lot_id=lot.id, produit_id=lot_in.produit_id,
              depot_id=lot_in.depot_id, numero=str(i).zfill(pad),
              statut=SerieStatut.disponible)
        for i in range(debut, fin+1)
    ])
    db.commit(); db.refresh(lot)
    return {**lot.__dict__, "total_disponible": quantite, "total_transfere": 0, "total_injecte": 0}


@router.delete("/lots/{lot_id}")
def delete_lot(lot_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    lot = db.query(Lot).filter(Lot.id == lot_id).first()
    if not lot: raise HTTPException(status_code=404, detail="Lot introuvable")
    db.delete(lot); db.commit()
    return {"message": "Lot et series supprimes"}


# ─── SERIES ──────────────────────────────────────────────

@router.get("/series", response_model=SerieListResponse)
def get_series(
    page: int = Query(1, ge=1), page_size: int = Query(100, ge=1, le=500),
    search: Optional[str] = Query(None), lot_id: Optional[int] = Query(None),
    produit_id: Optional[int] = Query(None), statut: Optional[SerieStatut] = Query(None),
    commercial_id: Optional[int] = Query(None), depot_id: Optional[int] = Query(None),
    db: Session = Depends(get_db), current_user: User = Depends(get_current_user),
):
    q = db.query(Serie)
    if search: q = q.filter(Serie.numero.ilike(f"%{search}%"))
    if lot_id: q = q.filter(Serie.lot_id == lot_id)
    if produit_id: q = q.filter(Serie.produit_id == produit_id)
    if statut: q = q.filter(Serie.statut == statut)
    if commercial_id: q = q.filter(Serie.commercial_id == commercial_id)
    if depot_id: q = q.filter(Serie.depot_id == depot_id)
    total = q.count()
    return {"total": total, "page": page, "page_size": page_size,
            "results": q.offset((page-1)*page_size).limit(page_size).all()}


@router.get("/series/search/{numero}", response_model=SerieResponse)
def search_serie(numero: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    s = db.query(Serie).filter(Serie.numero == numero).first()
    if not s: raise HTTPException(status_code=404, detail="Serie introuvable")
    return s


@router.get("/series/{serie_id}", response_model=SerieResponse)
def get_serie(serie_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    s = db.query(Serie).filter(Serie.id == serie_id).first()
    if not s: raise HTTPException(status_code=404, detail="Serie introuvable")
    return s


@router.put("/series/{serie_id}", response_model=SerieResponse)
def update_serie(serie_id: int, serie_in: SerieUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    s = db.query(Serie).filter(Serie.id == serie_id).first()
    if not s: raise HTTPException(status_code=404, detail="Serie introuvable")
    for k, v in serie_in.model_dump(exclude_unset=True).items():
        setattr(s, k, v)
    db.commit(); db.refresh(s)
    return s


# ─── TRANSFERTS ──────────────────────────────────────────

@router.post("/transferts", response_model=TransfertResponse)
def create_transfert(trf_in: TransfertCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if not can_transfer(current_user):
        raise HTTPException(status_code=403, detail="Permission de transfert requise.")

    series = db.query(Serie).filter(Serie.numero.in_(trf_in.series_numeros)).all()
    if len(series) != len(trf_in.series_numeros):
        found = {s.numero for s in series}
        missing = [n for n in trf_in.series_numeros if n not in found]
        raise HTTPException(status_code=404, detail=f"Series introuvables: {missing}")

    expected_statut = SerieStatut.disponible if trf_in.direction == TransfertDirection.entrepot_to_commercial else SerieStatut.transfere
    for s in series:
        if s.statut != expected_statut:
            raise HTTPException(status_code=400, detail=f"Serie {s.numero} statut invalide: {s.statut.value} (attendu: {expected_statut.value})")

    numero = gen_trf_numero(db)
    for s in series:
        s.date_transfert = trf_in.date_transfert
        if trf_in.direction == TransfertDirection.entrepot_to_commercial:
            s.statut = SerieStatut.transfere
            s.commercial_id = trf_in.to_user_id
        else:
            s.statut = SerieStatut.injecte
            s.pos_client_id = trf_in.to_client_id
            s.date_injection = trf_in.date_transfert
            if trf_in.to_client_id:
                from app.models.client import Client
                pos = db.query(Client).filter(Client.id == trf_in.to_client_id).first()
                if pos:
                    s.destination_injection = pos.nom_pos or pos.nom

    series_ids_str = ",".join([str(s.id) for s in series])
    direction_val = trf_in.direction.value if hasattr(trf_in.direction, "value") else str(trf_in.direction)
    sens_val = "entrepot_commercial" if "entrepot" in direction_val else "commercial_pos"

    trf = Transfert(
        numero=numero,
        direction=direction_val,
        sens=sens_val,
        statut="confirme",
        produit_id=trf_in.produit_id,
        lot_id=trf_in.lot_id,
        depot_id=trf_in.depot_id,
        expediteur_id=current_user.id,
        from_user_id=current_user.id,
        to_user_id=trf_in.to_user_id,
        to_client_id=trf_in.to_client_id,
        destinataire_commercial_id=trf_in.to_user_id,
        destinataire_client_id=trf_in.to_client_id,
        quantite=len(series),
        series_ids=series_ids_str,
        date_transfert=trf_in.date_transfert,
        notes=trf_in.notes,
    )
    db.add(trf); db.commit(); db.refresh(trf)
    return trf


@router.get("/transferts", response_model=TransfertListResponse)
def get_transferts(
    page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
    direction: Optional[str] = Query(None), produit_id: Optional[int] = Query(None),
    db: Session = Depends(get_db), current_user: User = Depends(get_current_user),
):
    q = db.query(Transfert)
    if direction: q = q.filter(Transfert.direction == direction)
    if produit_id: q = q.filter(Transfert.produit_id == produit_id)
    if not current_user.is_admin:
        q = q.filter(
            (Transfert.from_user_id == current_user.id) |
            (Transfert.to_user_id == current_user.id) |
            (Transfert.expediteur_id == current_user.id)
        )
    total = q.count()
    return {"total": total, "page": page, "page_size": page_size,
            "results": q.order_by(Transfert.created_at.desc()).offset((page-1)*page_size).limit(page_size).all()}


@router.get("/transferts/{transfert_id}", response_model=TransfertResponse)
def get_transfert(transfert_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    t = db.query(Transfert).filter(Transfert.id == transfert_id).first()
    if not t: raise HTTPException(status_code=404, detail="Transfert introuvable")
    return t


@router.get("/transferts/{transfert_id}/bl")
def get_transfert_bl(transfert_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    try:
        from app.utils.pdf_bl import generate_bl_pdf
        pdf = generate_bl_pdf(transfert_id, db)
        t = db.query(Transfert).filter(Transfert.id == transfert_id).first()
        filename = f"BL_{t.numero if t else transfert_id}.pdf"
        return StreamingResponse(
            io.BytesIO(pdf),
            media_type="application/pdf",
            headers={"Content-Disposition": f"inline; filename={filename}"}
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Erreur PDF BL: {str(e)}")


@router.get("/commerciaux")
def get_commerciaux(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    users = db.query(User).filter(
        ((User.is_commercial == True) | (User.is_admin == True)) & (User.is_active == True)
    ).all()
    return [{"id": u.id, "full_name": u.full_name, "email": u.email,
             "is_admin": u.is_admin, "is_commercial": u.is_commercial} for u in users]
'''

# ============================================================
# BACKEND: schemas/inventory.py - TransfertResponse corrige
# ============================================================
files_back["app/schemas/inventory.py"] = '''
from pydantic import BaseModel, model_validator
from typing import Optional, List
from datetime import date, datetime
from enum import Enum


class SerieStatut(str, Enum):
    disponible = "disponible"
    transfere = "transfere"
    injecte = "injecte"


class TransfertDirection(str, Enum):
    entrepot_to_commercial = "entrepot_to_commercial"
    commercial_to_pos = "commercial_to_pos"


class DepotCreate(BaseModel):
    nom: str
    adresse: Optional[str] = None
    responsable: Optional[str] = None


class DepotResponse(BaseModel):
    id: int
    nom: str
    adresse: Optional[str] = None
    responsable: Optional[str] = None
    actif: Optional[bool] = True
    created_at: datetime
    class Config:
        from_attributes = True


class CategorieCreate(BaseModel):
    nom: str
    description: Optional[str] = None


class CategorieResponse(BaseModel):
    id: int
    nom: str
    description: Optional[str] = None
    created_at: datetime
    class Config:
        from_attributes = True


class ProduitCreate(BaseModel):
    nom: str
    description: Optional[str] = None
    reference: Optional[str] = None
    code_barres: Optional[str] = None
    categorie_id: Optional[int] = None
    prix_achat: Optional[float] = None
    prix_vente: Optional[float] = None
    prix_unitaire: Optional[float] = None
    unite: Optional[str] = None
    emplacement: Optional[str] = None
    fournisseur: Optional[str] = None
    stock_minimum: Optional[int] = 0


class ProduitUpdate(BaseModel):
    nom: Optional[str] = None
    description: Optional[str] = None
    reference: Optional[str] = None
    code_barres: Optional[str] = None
    categorie_id: Optional[int] = None
    prix_achat: Optional[float] = None
    prix_vente: Optional[float] = None
    prix_unitaire: Optional[float] = None
    unite: Optional[str] = None
    emplacement: Optional[str] = None
    fournisseur: Optional[str] = None
    stock_minimum: Optional[int] = None
    actif: Optional[bool] = None


class ProduitResponse(BaseModel):
    id: int
    nom: str
    description: Optional[str] = None
    reference: Optional[str] = None
    code_barres: Optional[str] = None
    categorie_id: Optional[int] = None
    prix_achat: Optional[float] = None
    prix_vente: Optional[float] = None
    prix_unitaire: Optional[float] = None
    unite: Optional[str] = None
    emplacement: Optional[str] = None
    fournisseur: Optional[str] = None
    stock_minimum: Optional[int] = None
    actif: bool = True
    created_at: datetime
    updated_at: Optional[datetime] = None
    class Config:
        from_attributes = True


class ProduitListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    results: List[ProduitResponse]


class LotCreate(BaseModel):
    produit_id: int
    depot_id: Optional[int] = None
    kit_debut: str
    kit_fin: str
    date_lot: Optional[date] = None
    notes: Optional[str] = None

    @model_validator(mode="after")
    def validate_kits(self):
        try:
            debut = int(self.kit_debut)
            fin = int(self.kit_fin)
            if fin < debut:
                raise ValueError("kit_fin doit etre >= kit_debut")
            if (fin - debut + 1) > 100000:
                raise ValueError("Lot trop grand (max 100000)")
        except ValueError as e:
            raise ValueError(str(e))
        return self


class SerieResponse(BaseModel):
    id: int
    numero: str
    statut: SerieStatut
    lot_id: Optional[int] = None
    produit_id: Optional[int] = None
    depot_id: Optional[int] = None
    client_id: Optional[int] = None
    commercial_id: Optional[int] = None
    pos_client_id: Optional[int] = None
    destination_injection: Optional[str] = None
    date_transfert: Optional[date] = None
    date_injection: Optional[date] = None
    notes: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    class Config:
        from_attributes = True


class LotResponse(BaseModel):
    id: int
    produit_id: int
    depot_id: Optional[int] = None
    kit_debut: str
    kit_fin: str
    quantite: int
    date_lot: Optional[date] = None
    notes: Optional[str] = None
    created_at: datetime
    series: List[SerieResponse] = []
    class Config:
        from_attributes = True


class LotSummaryResponse(BaseModel):
    id: int
    produit_id: int
    depot_id: Optional[int] = None
    kit_debut: str
    kit_fin: str
    quantite: int
    date_lot: Optional[date] = None
    notes: Optional[str] = None
    created_at: datetime
    total_disponible: int
    total_transfere: int
    total_injecte: int
    class Config:
        from_attributes = True


class SerieUpdate(BaseModel):
    statut: Optional[SerieStatut] = None
    client_id: Optional[int] = None
    commercial_id: Optional[int] = None
    pos_client_id: Optional[int] = None
    destination_injection: Optional[str] = None
    date_transfert: Optional[date] = None
    date_injection: Optional[date] = None
    notes: Optional[str] = None


class SerieListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    results: List[SerieResponse]


class TransfertCreate(BaseModel):
    direction: TransfertDirection
    produit_id: int
    lot_id: Optional[int] = None
    depot_id: Optional[int] = None
    to_user_id: Optional[int] = None
    to_client_id: Optional[int] = None
    series_numeros: List[str]
    date_transfert: date
    notes: Optional[str] = None


class TransfertResponse(BaseModel):
    id: int
    numero: str
    direction: Optional[str] = None
    sens: Optional[str] = None
    produit_id: int
    lot_id: Optional[int] = None
    depot_id: Optional[int] = None
    from_user_id: Optional[int] = None
    expediteur_id: Optional[int] = None
    to_user_id: Optional[int] = None
    to_client_id: Optional[int] = None
    quantite: int
    series_ids: Optional[str] = None
    date_transfert: date
    notes: Optional[str] = None
    created_at: datetime
    class Config:
        from_attributes = True


class TransfertListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    results: List[TransfertResponse]
'''

# ============================================================
# FRONTEND: Invoices avec selection produit
# ============================================================
files_front["pages/invoices/InvoicesList.jsx"] = '''
import { useEffect, useState, useCallback } from "react"
import { useNavigate } from "react-router-dom"
import API from "../../api"
import SearchBar from "../../components/ui/SearchBar"
import Pagination from "../../components/ui/Pagination"
import Badge from "../../components/ui/Badge"
import Modal from "../../components/ui/Modal"
import { formatDate, formatMoney, getStatutBadge, formatDateTime } from "../../utils/helpers"
import { sidebarEvents } from "../../components/layout/Sidebar"

const emptyForm = {
  client_id: "", type: "facture", date_emission: new Date().toISOString().split("T")[0],
  date_echeance: "", tva_taux: 19, notes: "",
  lignes: [{ designation: "", quantite: 1, prix_unitaire: 0, produit_id: null }]
}

export default function InvoicesList() {
  const navigate = useNavigate()
  const [invoices, setInvoices] = useState([])
  const [clients, setClients] = useState([])
  const [produits, setProduits] = useState([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState("")
  const [typeFilter, setTypeFilter] = useState("")
  const [statutFilter, setStatutFilter] = useState("")
  const [loading, setLoading] = useState(true)
  const [modalOpen, setModalOpen] = useState(false)
  const [saving, setSaving] = useState(false)
  const [form, setForm] = useState(emptyForm)

  const fetchInvoices = useCallback(async () => {
    setLoading(true)
    try {
      const params = { page, page_size: 20 }
      if (search) params.search = search
      if (typeFilter) params.type = typeFilter
      if (statutFilter) params.statut = statutFilter
      const { data } = await API.get("/factures/", { params })
      setInvoices(data.results); setTotal(data.total)
    } finally { setLoading(false) }
  }, [page, search, typeFilter, statutFilter])

  useEffect(() => { fetchInvoices() }, [fetchInvoices])
  useEffect(() => { setPage(1) }, [search, typeFilter, statutFilter])

  useEffect(() => {
    API.get("/clients/", { params: { page_size: 200 } }).then(({ data }) => setClients(data.results))
    API.get("/inventaire/produits", { params: { page_size: 200 } }).then(({ data }) => setProduits(data.results))
  }, [])

  useEffect(() => {
    sidebarEvents.on("new-facture", () => { setForm({ ...emptyForm, type: "facture" }); setModalOpen(true) })
    sidebarEvents.on("new-devis", () => { setForm({ ...emptyForm, type: "devis" }); setModalOpen(true) })
  }, [])

  const clientName = (id) => {
    const c = clients.find(c => c.id === id)
    return c ? (c.type === "pos" ? c.nom_pos : `${c.prenom||""} ${c.nom||""}`.trim()) : "#" + id
  }

  const addLigne = () => setForm(f => ({ ...f, lignes: [...f.lignes, { designation: "", quantite: 1, prix_unitaire: 0, produit_id: null }] }))
  const removeLigne = (i) => setForm(f => ({ ...f, lignes: f.lignes.filter((_, idx) => idx !== i) }))

  const updateLigne = (i, key, val) => setForm(f => {
    const lignes = [...f.lignes]
    lignes[i] = { ...lignes[i], [key]: val }
    return { ...f, lignes }
  })

  const selectProduit = (lineIdx, produitId) => {
    const p = produits.find(p => p.id === parseInt(produitId))
    if (!p) { updateLigne(lineIdx, "produit_id", null); return }
    const lignes = [...form.lignes]
    lignes[lineIdx] = {
      ...lignes[lineIdx],
      produit_id: p.id,
      designation: p.nom + (p.reference ? ` (${p.reference})` : ""),
      prix_unitaire: parseFloat(p.prix_vente || p.prix_unitaire || 0),
    }
    setForm(f => ({ ...f, lignes }))
  }

  const sousTotal = form.lignes.reduce((acc, l) => acc + (parseFloat(l.quantite)||0) * (parseFloat(l.prix_unitaire)||0), 0)
  const tva = sousTotal * (parseFloat(form.tva_taux)||0) / 100
  const totalTTC = sousTotal + tva

  const handleSave = async () => {
    if (!form.client_id) { alert("Selectionnez un client"); return }
    if (form.lignes.length === 0) { alert("Ajoutez au moins une ligne"); return }
    setSaving(true)
    try {
      await API.post("/factures/", {
        ...form,
        client_id: parseInt(form.client_id),
        tva_taux: parseFloat(form.tva_taux),
        lignes: form.lignes.map(l => ({
          designation: l.designation,
          quantite: parseFloat(l.quantite)||1,
          prix_unitaire: parseFloat(l.prix_unitaire)||0,
          produit_id: l.produit_id || null,
        }))
      })
      setModalOpen(false); setForm(emptyForm); fetchInvoices()
    } catch (err) { alert(err.response?.data?.detail || "Erreur") }
    finally { setSaving(false) }
  }

  const statut_colors = {
    payee: "bg-green-100 text-green-700", partiellement_payee: "bg-yellow-100 text-yellow-700",
    envoyee: "bg-blue-100 text-blue-700", brouillon: "bg-gray-100 text-gray-600",
    annulee: "bg-red-100 text-red-700",
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Factures & Devis</h1>
          <p className="text-gray-500 dark:text-gray-400 mt-1">{total} document(s)</p>
        </div>
        <div className="flex gap-2">
          <button onClick={() => { setForm({...emptyForm,type:"devis"}); setModalOpen(true) }} className="btn-secondary">+ Devis</button>
          <button onClick={() => { setForm({...emptyForm,type:"facture"}); setModalOpen(true) }} className="btn-primary">+ Facture</button>
        </div>
      </div>

      <div className="flex flex-col sm:flex-row gap-3">
        <div className="flex-1"><SearchBar value={search} onChange={setSearch} placeholder="Rechercher numero..." /></div>
        <select value={typeFilter} onChange={e=>setTypeFilter(e.target.value)} className="input w-auto min-w-[140px]">
          <option value="">Tous types</option>
          <option value="facture">Facture</option>
          <option value="devis">Devis</option>
        </select>
        <select value={statutFilter} onChange={e=>setStatutFilter(e.target.value)} className="input w-auto min-w-[160px]">
          <option value="">Tous statuts</option>
          <option value="brouillon">Brouillon</option>
          <option value="envoyee">Envoyee</option>
          <option value="partiellement_payee">Part. payee</option>
          <option value="payee">Payee</option>
          <option value="annulee">Annulee</option>
        </select>
      </div>

      <div className="card p-0 overflow-hidden">
        <table className="table">
          <thead><tr><th>Numero</th><th>Type</th><th>Client</th><th>Date</th><th>Total TTC</th><th>Statut</th><th>Actions</th></tr></thead>
          <tbody>
            {loading ? <tr><td colSpan={7} className="py-12 text-center"><div className="flex justify-center"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"/></div></td></tr>
              : invoices.length===0 ? <tr><td colSpan={7} className="py-12 text-center text-gray-400"><div className="flex flex-col items-center gap-2"><span className="text-3xl">🧾</span><p>Aucune facture</p></div></td></tr>
              : invoices.map(inv => (
                <tr key={inv.id} onClick={()=>navigate("/factures/"+inv.id)} className="cursor-pointer">
                  <td className="font-medium text-blue-600">{inv.numero}</td>
                  <td><span className={"text-xs px-2 py-1 rounded-lg font-medium " + (inv.type==="devis" ? "bg-purple-100 text-purple-700" : "bg-blue-100 text-blue-700")}>{inv.type}</span></td>
                  <td className="text-gray-600">{clientName(inv.client_id)}</td>
                  <td className="text-gray-500 text-sm">{formatDate(inv.date_emission)}</td>
                  <td className="font-bold">{formatMoney(inv.total_ttc)}</td>
                  <td><span className={"text-xs px-2 py-1 rounded-lg font-medium " + (statut_colors[inv.statut]||"bg-gray-100 text-gray-600")}>{inv.statut}</span></td>
                  <td onClick={e=>e.stopPropagation()}>
                    <button onClick={()=>navigate("/factures/"+inv.id)} className="btn-secondary px-3 py-1.5 text-xs">Ouvrir</button>
                  </td>
                </tr>
              ))}
          </tbody>
        </table>
        <div className="px-6 py-4 border-t border-gray-100 dark:border-gray-800">
          <Pagination page={page} pageSize={20} total={total} onPageChange={setPage} />
        </div>
      </div>

      {/* MODAL CREATION */}
      <Modal isOpen={modalOpen} onClose={()=>setModalOpen(false)} title={`Nouvelle ${form.type==="devis"?"Devis":"Facture"}`} size="xl">
        <div className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="label">Client *</label>
              <select className="input" value={form.client_id} onChange={e=>setForm({...form,client_id:e.target.value})}>
                <option value="">Selectionner</option>
                {clients.map(c=><option key={c.id} value={c.id}>{c.type==="pos"?c.nom_pos:`${c.prenom||""} ${c.nom||""}`.trim()}</option>)}
              </select>
            </div>
            <div>
              <label className="label">Type</label>
              <select className="input" value={form.type} onChange={e=>setForm({...form,type:e.target.value})}>
                <option value="facture">Facture</option>
                <option value="devis">Devis</option>
              </select>
            </div>
          </div>
          <div className="grid grid-cols-3 gap-4">
            <div><label className="label">Date emission *</label><input className="input" type="date" value={form.date_emission} onChange={e=>setForm({...form,date_emission:e.target.value})} /></div>
            <div><label className="label">Date echeance</label><input className="input" type="date" value={form.date_echeance} onChange={e=>setForm({...form,date_echeance:e.target.value})} /></div>
            <div><label className="label">TVA (%)</label><input className="input" type="number" value={form.tva_taux} onChange={e=>setForm({...form,tva_taux:e.target.value})} /></div>
          </div>

          <div>
            <div className="flex items-center justify-between mb-3">
              <label className="label mb-0 font-semibold">Lignes de facturation</label>
              <button onClick={addLigne} className="btn-secondary text-xs px-3 py-1.5">+ Ligne</button>
            </div>
            <div className="space-y-2">
              {form.lignes.map((l, i) => (
                <div key={i} className="grid grid-cols-12 gap-2 items-center p-3 bg-gray-50 dark:bg-gray-800 rounded-xl">
                  <div className="col-span-3">
                    <select className="input text-xs py-1.5"
                      value={l.produit_id||""}
                      onChange={e=>selectProduit(i, e.target.value)}>
                      <option value="">Produit (optionnel)</option>
                      {produits.map(p=><option key={p.id} value={p.id}>{p.nom} {p.reference?`(${p.reference})`:""} — {p.prix_vente?formatMoney(parseFloat(p.prix_vente)):""}</option>)}
                    </select>
                  </div>
                  <div className="col-span-4">
                    <input className="input text-sm py-1.5" placeholder="Designation *"
                      value={l.designation} onChange={e=>updateLigne(i,"designation",e.target.value)} />
                  </div>
                  <div className="col-span-2">
                    <input className="input text-sm py-1.5" type="number" placeholder="Qte" min="0.001" step="0.001"
                      value={l.quantite} onChange={e=>updateLigne(i,"quantite",e.target.value)} />
                  </div>
                  <div className="col-span-2">
                    <input className="input text-sm py-1.5" type="number" placeholder="Prix HT" min="0" step="0.001"
                      value={l.prix_unitaire} onChange={e=>updateLigne(i,"prix_unitaire",e.target.value)} />
                  </div>
                  <div className="col-span-1 text-right">
                    <div className="text-xs font-medium text-gray-700 dark:text-gray-300">
                      {formatMoney((parseFloat(l.quantite)||0)*(parseFloat(l.prix_unitaire)||0))}
                    </div>
                    {form.lignes.length > 1 && (
                      <button onClick={()=>removeLigne(i)} className="text-red-500 text-xs hover:text-red-700 mt-1">✕</button>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="flex justify-end">
            <div className="space-y-1 text-right text-sm min-w-[200px]">
              <div className="flex justify-between gap-8"><span className="text-gray-500">Sous-total HT:</span><span>{formatMoney(sousTotal)}</span></div>
              <div className="flex justify-between gap-8"><span className="text-gray-500">TVA ({form.tva_taux}%):</span><span>{formatMoney(tva)}</span></div>
              <div className="flex justify-between gap-8 font-bold text-blue-600 text-base border-t pt-1"><span>Total TTC:</span><span>{formatMoney(totalTTC)}</span></div>
            </div>
          </div>

          <div><label className="label">Notes</label><textarea className="input" rows={2} value={form.notes} onChange={e=>setForm({...form,notes:e.target.value})} /></div>

          <div className="flex justify-end gap-3 pt-2 border-t border-gray-100 dark:border-gray-800">
            <button onClick={()=>setModalOpen(false)} className="btn-secondary">Annuler</button>
            <button onClick={handleSave} disabled={saving||!form.client_id} className="btn-primary min-w-[160px]">
              {saving?"Enregistrement...":form.type==="devis"?"Creer le Devis":"Creer la Facture"}
            </button>
          </div>
        </div>
      </Modal>
    </div>
  )
}
'''

# ============================================================
# FRONTEND: Sidebar with all working links
# ============================================================
files_front["components/layout/Sidebar.jsx"] = '''
import { NavLink, useNavigate } from "react-router-dom"
import { useEffect } from "react"
import useAuthStore from "../../store/authStore"

// Simple event bus
const listeners = {}
export const sidebarEvents = {
  on: (event, cb) => {
    if (!listeners[event]) listeners[event] = []
    listeners[event].push(cb)
  },
  emit: (event) => {
    if (listeners[event]) listeners[event].forEach(cb => cb())
  }
}

const NAV = [
  { to: "/", label: "Dashboard", icon: "📊", exact: true },
  {
    label: "Clients", icon: "👥", section: true,
    items: [
      { to: "/clients", label: "Liste clients", icon: "👥" },
      { action: "new-client", label: "Nouveau client", icon: "➕" },
    ]
  },
  {
    label: "Inventaire", icon: "📦", section: true,
    items: [
      { to: "/inventaire", label: "Produits & Lots", icon: "📦" },
      { action: "new-produit", label: "Nouveau produit", icon: "➕" },
      { action: "new-lot", label: "Nouveau lot", icon: "📋" },
    ]
  },
  {
    label: "Commercial", icon: "🧾", section: true,
    items: [
      { to: "/factures", label: "Factures & Devis", icon: "🧾" },
      { action: "new-facture", label: "Nouvelle facture", icon: "➕" },
      { action: "new-devis", label: "Nouveau devis", icon: "📄" },
    ]
  },
  {
    label: "Support", icon: "🎫", section: true,
    items: [
      { to: "/tickets", label: "Tickets", icon: "🎫" },
      { action: "new-ticket", label: "Nouveau ticket", icon: "➕" },
    ]
  },
  { to: "/documents", label: "Documents", icon: "📁" },
  { to: "/transactions", label: "Transactions", icon: "📋" },
]

export default function Sidebar({ onClose }) {
  const { user, logout } = useAuthStore()
  const navigate = useNavigate()

  const canAccess = (perm) => {
    if (!user) return false
    if (user.is_admin) return true
    return user.permissions?.[perm] === true
  }

  const handleAction = (action) => {
    onClose?.()
    // Navigate to the right page first, then emit event
    if (action === "new-client") { navigate("/clients"); setTimeout(() => sidebarEvents.emit(action), 100) }
    else if (action === "new-produit" || action === "new-lot") { navigate("/inventaire"); setTimeout(() => sidebarEvents.emit(action), 100) }
    else if (action === "new-facture" || action === "new-devis") { navigate("/factures"); setTimeout(() => sidebarEvents.emit(action), 100) }
    else if (action === "new-ticket") { navigate("/tickets"); setTimeout(() => sidebarEvents.emit(action), 100) }
    else if (action === "new-document") { navigate("/documents"); setTimeout(() => sidebarEvents.emit(action), 100) }
    else sidebarEvents.emit(action)
  }

  const linkClass = ({ isActive }) =>
    "flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-colors " +
    (isActive
      ? "bg-blue-50 dark:bg-blue-900/20 text-blue-700 dark:text-blue-400"
      : "text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800 hover:text-gray-900 dark:hover:text-white")

  return (
    <div className="flex flex-col h-full bg-white dark:bg-gray-900 border-r border-gray-200 dark:border-gray-800">
      {/* Logo */}
      <div className="px-6 py-5 border-b border-gray-200 dark:border-gray-800">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 bg-blue-600 rounded-xl flex items-center justify-center text-white font-bold text-sm">ST</div>
          <div>
            <p className="font-bold text-gray-900 dark:text-white text-sm">STCRM</p>
            <p className="text-xs text-gray-400">v7.4</p>
          </div>
        </div>
      </div>

      {/* Nav */}
      <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
        {/* Dashboard */}
        <NavLink to="/" end onClick={onClose} className={linkClass}>
          <span className="w-5 h-5 flex items-center justify-center">📊</span>
          Dashboard
        </NavLink>

        <div className="pt-2">
          <p className="px-3 text-xs font-semibold text-gray-400 uppercase tracking-wider mb-1">Clients</p>
          <NavLink to="/clients" onClick={onClose} className={linkClass}>
            <span className="w-5 h-5 flex items-center justify-center">👥</span>
            Liste clients
          </NavLink>
          <button onClick={() => handleAction("new-client")}
            className="w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800 hover:text-gray-900 transition-colors">
            <span className="w-5 h-5 flex items-center justify-center">➕</span>
            Nouveau client
          </button>
        </div>

        <div className="pt-2">
          <p className="px-3 text-xs font-semibold text-gray-400 uppercase tracking-wider mb-1">Inventaire</p>
          <NavLink to="/inventaire" onClick={onClose} className={linkClass}>
            <span className="w-5 h-5 flex items-center justify-center">📦</span>
            Produits & Stock
          </NavLink>
          <button onClick={() => handleAction("new-produit")}
            className="w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors">
            <span className="w-5 h-5 flex items-center justify-center">➕</span>
            Nouveau produit
          </button>
          <button onClick={() => handleAction("new-lot")}
            className="w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors">
            <span className="w-5 h-5 flex items-center justify-center">📋</span>
            Nouveau lot
          </button>
        </div>

        <div className="pt-2">
          <p className="px-3 text-xs font-semibold text-gray-400 uppercase tracking-wider mb-1">Commercial</p>
          <NavLink to="/factures" onClick={onClose} className={linkClass}>
            <span className="w-5 h-5 flex items-center justify-center">🧾</span>
            Factures & Devis
          </NavLink>
          <button onClick={() => handleAction("new-facture")}
            className="w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors">
            <span className="w-5 h-5 flex items-center justify-center">➕</span>
            Nouvelle facture
          </button>
          <button onClick={() => handleAction("new-devis")}
            className="w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors">
            <span className="w-5 h-5 flex items-center justify-center">📄</span>
            Nouveau devis
          </button>
        </div>

        <div className="pt-2">
          <p className="px-3 text-xs font-semibold text-gray-400 uppercase tracking-wider mb-1">Support</p>
          <NavLink to="/tickets" onClick={onClose} className={linkClass}>
            <span className="w-5 h-5 flex items-center justify-center">🎫</span>
            Tickets
          </NavLink>
          <button onClick={() => handleAction("new-ticket")}
            className="w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors">
            <span className="w-5 h-5 flex items-center justify-center">➕</span>
            Nouveau ticket
          </button>
        </div>

        <div className="pt-2">
          <p className="px-3 text-xs font-semibold text-gray-400 uppercase tracking-wider mb-1">Autres</p>
          <NavLink to="/documents" onClick={onClose} className={linkClass}>
            <span className="w-5 h-5 flex items-center justify-center">📁</span>
            Documents
          </NavLink>
          <NavLink to="/transactions" onClick={onClose} className={linkClass}>
            <span className="w-5 h-5 flex items-center justify-center">📋</span>
            Transactions
          </NavLink>
        </div>

        {user?.is_admin && (
          <div className="pt-2 border-t border-gray-100 dark:border-gray-800 mt-2">
            <p className="px-3 text-xs font-semibold text-gray-400 uppercase tracking-wider mb-1">Admin</p>
            <NavLink to="/settings" onClick={onClose} className={({ isActive }) =>
              "flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-colors " +
              (isActive ? "bg-orange-50 dark:bg-orange-900/20 text-orange-700" : "text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800")}>
              <span className="w-5 h-5 flex items-center justify-center">⚙️</span>
              Parametres
            </NavLink>
            <NavLink to="/admin" onClick={onClose} className={({ isActive }) =>
              "flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-colors " +
              (isActive ? "bg-purple-50 dark:bg-purple-900/20 text-purple-700" : "text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800")}>
              <span className="w-5 h-5 flex items-center justify-center">🛡️</span>
              Administration
            </NavLink>
          </div>
        )}
      </nav>

      {/* User footer */}
      <div className="px-4 py-4 border-t border-gray-200 dark:border-gray-800">
        <div className="flex items-center gap-3">
          <div className={"w-9 h-9 rounded-xl flex items-center justify-center text-white text-sm font-bold flex-shrink-0 " + (user?.is_admin ? "bg-purple-600" : user?.is_commercial ? "bg-blue-600" : "bg-gray-500")}>
            {user?.full_name?.charAt(0).toUpperCase() || "U"}
          </div>
          <div className="min-w-0 flex-1">
            <p className="text-sm font-medium text-gray-900 dark:text-white truncate">{user?.full_name}</p>
            <p className="text-xs text-gray-400 truncate">{user?.is_admin ? "Admin" : user?.is_commercial ? "Commercial" : "Utilisateur"}</p>
          </div>
          <button onClick={() => { logout(); onClose?.() }}
            className="text-gray-400 hover:text-red-500 transition-colors p-1.5 rounded-lg hover:bg-red-50 dark:hover:bg-red-900/20"
            title="Deconnexion">
            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1" />
            </svg>
          </button>
        </div>
      </div>
    </div>
  )
}
'''

# ============================================================
# Write files
# ============================================================
print("=== Backend files ===")
for path, content in files_back.items():
    full = os.path.join(base_back, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(content.strip())
    print(f"✅ {full}")

print("\n=== Frontend files ===")
for path, content in files_front.items():
    full = os.path.join(base_front, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(content.strip())
    print(f"✅ {full}")

print("""
✅ Done!

ETAPES:
1. Ouvrir Adminer -> executer backend/fix2.sql
2. cd backend
3. python -m uvicorn main:app --reload --port 8800
4. cd frontend && npm run dev
""")