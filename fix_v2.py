import os

base_back = "backend"
base_front = "frontend/src"
files_back = {}
files_front = {}

# ─── SQL ─────────────────────────────────────────────────────
sql = """
ALTER TABLE company_settings ADD COLUMN IF NOT EXISTS transfert_footer TEXT DEFAULT NULL;
ALTER TABLE company_settings ADD COLUMN IF NOT EXISTS show_prices_on_bl TINYINT(1) DEFAULT 0;
ALTER TABLE company_settings ADD COLUMN IF NOT EXISTS require_depot_on_lot TINYINT(1) DEFAULT 1;
ALTER TABLE users ADD COLUMN IF NOT EXISTS is_commercial TINYINT(1) DEFAULT 0;
ALTER TABLE series ADD COLUMN IF NOT EXISTS depot_id INT DEFAULT NULL;
ALTER TABLE series ADD COLUMN IF NOT EXISTS commercial_id INT DEFAULT NULL;
ALTER TABLE series ADD COLUMN IF NOT EXISTS pos_client_id INT DEFAULT NULL;
ALTER TABLE lots ADD COLUMN IF NOT EXISTS depot_id INT DEFAULT NULL;
ALTER TABLE produits ADD COLUMN IF NOT EXISTS code_barres VARCHAR(100) DEFAULT NULL;
ALTER TABLE produits ADD COLUMN IF NOT EXISTS prix_achat DECIMAL(10,2) DEFAULT NULL;
ALTER TABLE produits ADD COLUMN IF NOT EXISTS prix_vente DECIMAL(10,2) DEFAULT NULL;
ALTER TABLE produits ADD COLUMN IF NOT EXISTS unite VARCHAR(50) DEFAULT NULL;
ALTER TABLE produits ADD COLUMN IF NOT EXISTS emplacement VARCHAR(200) DEFAULT NULL;
ALTER TABLE produits ADD COLUMN IF NOT EXISTS fournisseur VARCHAR(200) DEFAULT NULL;
ALTER TABLE produits ADD COLUMN IF NOT EXISTS stock_minimum INT DEFAULT 0;
ALTER TABLE produits ADD COLUMN IF NOT EXISTS actif TINYINT(1) DEFAULT 1;
ALTER TABLE transferts ADD COLUMN IF NOT EXISTS direction VARCHAR(50) DEFAULT NULL;
ALTER TABLE transferts ADD COLUMN IF NOT EXISTS depot_id INT DEFAULT NULL;
ALTER TABLE transferts ADD COLUMN IF NOT EXISTS from_user_id INT DEFAULT NULL;
ALTER TABLE transferts ADD COLUMN IF NOT EXISTS to_user_id INT DEFAULT NULL;
ALTER TABLE transferts ADD COLUMN IF NOT EXISTS to_client_id INT DEFAULT NULL;
ALTER TABLE transferts ADD COLUMN IF NOT EXISTS series_ids TEXT DEFAULT NULL;
INSERT IGNORE INTO depots (id, nom, adresse, responsable, actif) VALUES (1, 'Entrepot Principal', 'Siege social', 'Admin', 1);
UPDATE series SET depot_id = 1 WHERE depot_id IS NULL;
UPDATE lots SET depot_id = 1 WHERE depot_id IS NULL;
INSERT IGNORE INTO company_settings (id, company_name, currency) VALUES (1, 'Mon Entreprise', 'TND');
"""
with open(os.path.join(base_back, "fix_final.sql"), "w", encoding="utf-8") as f:
    f.write(sql)
print("SQL file created: backend/fix_final.sql")

# ─── BACKEND FILES ──────────────────────────────────────────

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

files_back["app/models/inventory.py"] = '''
from sqlalchemy import Column, Integer, String, Text, Float, DateTime, Enum, ForeignKey, Date, Boolean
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
    prix_achat = Column(Float, nullable=True)
    prix_vente = Column(Float, nullable=True)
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
    sens = Column(String(50), nullable=True)
    statut = Column(String(50), nullable=True, default="confirme")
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
    company_name: Optional[str] = "Mon Entreprise"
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
    currency: Optional[str] = "TND"
    show_prices_on_bl: Optional[bool] = False
    require_depot_on_lot: Optional[bool] = True
    class Config:
        from_attributes = True

def get_or_create(db: Session) -> CompanySettings:
    s = db.query(CompanySettings).first()
    if not s:
        s = CompanySettings(company_name="Mon Entreprise", currency="TND")
        db.add(s); db.commit(); db.refresh(s)
    return s

@router.get("/", response_model=SettingsResponse)
def get_settings(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return get_or_create(db)

@router.put("/", response_model=SettingsResponse)
def update_settings(data: SettingsUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_admin)):
    s = get_or_create(db)
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(s, k, v)
    db.commit(); db.refresh(s)
    return s

@router.post("/logo")
async def upload_logo(file: UploadFile = File(...), db: Session = Depends(get_db), current_user: User = Depends(get_current_admin)):
    if file.content_type not in ["image/jpeg","image/png","image/jpg","image/svg+xml"]:
        raise HTTPException(status_code=400, detail="Format non autorise")
    logo_dir = os.path.join("uploads", "logo")
    os.makedirs(logo_dir, exist_ok=True)
    ext = file.filename.split(".")[-1]
    path = os.path.join(logo_dir, f"logo.{ext}")
    with open(path, "wb") as f:
        f.write(await file.read())
    s = get_or_create(db)
    s.company_logo_path = path
    db.commit()
    return {"message": "Logo uploade", "path": path}
'''

# PDF GENERATOR FOR INVOICES - FIXED
files_back["app/utils/pdf_generator.py"] = '''
import io
import os

def generate_invoice_pdf(invoice_id: int, db) -> bytes:
    """Generate invoice PDF using ReportLab - fully self-contained"""
    try:
        from reportlab.pdfgen import canvas
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.units import mm
        from reportlab.lib import colors
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, HRFlowable
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.lib.enums import TA_LEFT, TA_RIGHT, TA_CENTER
    except ImportError as e:
        raise RuntimeError(f"ReportLab not installed: {e}")

    from app.models.invoice import Invoice
    from app.models.client import Client
    from app.models.settings import CompanySettings

    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise ValueError(f"Facture {invoice_id} introuvable")

    client = db.query(Client).filter(Client.id == invoice.client_id).first()
    company = db.query(CompanySettings).first()

    co_name = (company.company_name if company else None) or "Mon Entreprise"
    co_addr = (company.company_address if company else None) or ""
    co_phone = (company.company_phone if company else None) or ""
    co_email = (company.company_email if company else None) or ""
    co_tax = (company.tax_number if company else None) or ""
    co_rne = (company.rne if company else None) or ""
    co_bank = (company.bank_name if company else None) or ""
    co_rib = (company.bank_rib if company else None) or ""
    co_iban = (company.bank_iban if company else None) or ""
    co_footer = (company.invoice_footer if company else None) or f"{co_name} - Merci pour votre confiance"
    currency = (company.currency if company else None) or "TND"

    # Colors
    PRIMARY = colors.HexColor("#0284c7")
    DARK = colors.HexColor("#1e293b")
    GRAY = colors.HexColor("#64748b")
    LIGHT = colors.HexColor("#f8fafc")
    BORDER = colors.HexColor("#e2e8f0")
    GREEN = colors.HexColor("#16a34a")
    YELLOW = colors.HexColor("#d97706")
    RED = colors.HexColor("#dc2626")

    STATUT_COLORS = {
        "payee": GREEN, "partiellement_payee": YELLOW,
        "annulee": RED, "envoyee": PRIMARY, "brouillon": GRAY,
    }
    STATUT_LABELS = {
        "payee": "PAYEE", "partiellement_payee": "PART. PAYEE",
        "annulee": "ANNULEE", "envoyee": "ENVOYEE", "brouillon": "BROUILLON",
    }

    statut_color = STATUT_COLORS.get(str(invoice.statut), GRAY)
    doc_type = "DEVIS" if str(invoice.type) == "devis" else "FACTURE"
    statut_label = "DEVIS" if str(invoice.type) == "devis" else STATUT_LABELS.get(str(invoice.statut), str(invoice.statut).upper())

    def S(text, size=9, bold=False, color=DARK, align=TA_LEFT):
        fn = "Helvetica-Bold" if bold else "Helvetica"
        return Paragraph(str(text or ""), ParagraphStyle("s", fontName=fn, fontSize=size, textColor=color, alignment=align, leading=size*1.4))

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=15*mm, leftMargin=15*mm, topMargin=15*mm, bottomMargin=15*mm)
    story = []

    # Header
    logo_cell = S(co_name, size=18, bold=True, color=PRIMARY)
    co_info_lines = []
    if co_addr: co_info_lines.append(co_addr)
    if co_phone: co_info_lines.append(f"Tel: {co_phone}")
    if co_email: co_info_lines.append(f"Email: {co_email}")
    if co_tax: co_info_lines.append(f"MF: {co_tax}")
    if co_rne: co_info_lines.append(f"RNE: {co_rne}")
    co_info_text = "<br/>".join(co_info_lines) if co_info_lines else ""

    doc_title = f"<b>{doc_type}</b>"
    doc_num = invoice.numero or f"#{invoice.id}"

    header_data = [[
        logo_cell,
        S(co_info_text, size=8, color=GRAY) if co_info_text else S(""),
        S(f"{doc_title}<br/>{doc_num}", size=16, bold=True, color=PRIMARY, align=TA_RIGHT),
    ]]
    ht = Table(header_data, colWidths=[60*mm, 75*mm, 50*mm])
    ht.setStyle(TableStyle([("VALIGN",(0,0),(-1,-1),"TOP"), ("ALIGN",(2,0),(2,0),"RIGHT")]))
    story.append(ht)
    story.append(Spacer(1, 4*mm))
    story.append(HRFlowable(width="100%", thickness=2, color=PRIMARY))
    story.append(Spacer(1, 4*mm))

    # Client + meta
    if client:
        cn = client.nom_pos if str(client.type) == "pos" else f"{client.prenom or ''} {client.nom or ''}".strip()
        cl_lines = [f"<b>{cn}</b>"]
        if client.adresse: cl_lines.append(client.adresse)
        if client.telephone: cl_lines.append(f"Tel: {client.telephone}")
        if client.email: cl_lines.append(f"Email: {client.email}")
        if client.matricule_fiscale: cl_lines.append(f"MF: {client.matricule_fiscale}")
        cl_text = "<br/>".join(cl_lines)
    else:
        cl_text = "Client inconnu"

    meta_lines = [f"<b>Date emission:</b> {invoice.date_emission}"]
    if invoice.date_echeance: meta_lines.append(f"<b>Echeance:</b> {invoice.date_echeance}")
    meta_lines.append(f"<b>TVA:</b> {invoice.tva_taux}%")
    meta_lines.append(f"<b>Devise:</b> {currency}")
    meta_text = "<br/>".join(meta_lines)

    meta_data = [[
        S(f"Facture a:<br/>{cl_text}", size=9),
        S(meta_text, size=9),
        S(f"<b>{statut_label}</b>", size=9, color=colors.white, align=TA_CENTER),
    ]]
    mt = Table(meta_data, colWidths=[75*mm, 65*mm, 45*mm])
    mt.setStyle(TableStyle([
        ("VALIGN",(0,0),(-1,-1),"MIDDLE"),
        ("BACKGROUND",(2,0),(2,0),statut_color),
        ("TOPPADDING",(0,0),(-1,-1),8), ("BOTTOMPADDING",(0,0),(-1,-1),8),
        ("LEFTPADDING",(0,0),(1,-1),8), ("RIGHTPADDING",(0,0),(1,-1),8),
        ("BOX",(0,0),(1,0),0.5,BORDER),
    ]))
    story.append(mt)
    story.append(Spacer(1, 6*mm))

    # Lignes
    rows = [[
        S("Designation", bold=True, color=colors.white),
        S("Qte", bold=True, color=colors.white, align=TA_CENTER),
        S("Prix HT", bold=True, color=colors.white, align=TA_RIGHT),
        S("Total HT", bold=True, color=colors.white, align=TA_RIGHT),
    ]]
    lignes = invoice.lignes if invoice.lignes else []
    for i, lg in enumerate(lignes):
        bg = LIGHT if i % 2 == 0 else colors.white
        rows.append([
            S(lg.designation, size=9),
            S(str(lg.quantite), size=9, align=TA_CENTER),
            S(f"{lg.prix_unitaire:.3f} {currency}", size=9, align=TA_RIGHT),
            S(f"{lg.total:.3f} {currency}", size=9, align=TA_RIGHT),
        ])
    lt = Table(rows, colWidths=[95*mm, 20*mm, 35*mm, 35*mm])
    row_styles = [("BACKGROUND",(0,0),(-1,0),PRIMARY)]
    for r in range(1, len(rows)):
        bg = LIGHT if r % 2 == 0 else colors.white
        row_styles.append(("BACKGROUND",(0,r),(-1,r),bg))
    lt.setStyle(TableStyle(row_styles + [
        ("GRID",(0,0),(-1,-1),0.3,BORDER),
        ("TOPPADDING",(0,0),(-1,-1),5), ("BOTTOMPADDING",(0,0),(-1,-1),5),
        ("LEFTPADDING",(0,0),(-1,-1),6), ("RIGHTPADDING",(0,0),(-1,-1),6),
    ]))
    story.append(lt)
    story.append(Spacer(1, 4*mm))

    # Totaux
    sous_total = invoice.sous_total or 0
    tva_amt = invoice.tva or 0
    total_ttc = invoice.total_ttc or 0
    total_paye = invoice.total_paye or 0
    solde = invoice.solde_restant or 0

    totaux = [
        [S("Sous-total HT", align=TA_RIGHT, size=9, color=GRAY), S(f"{sous_total:.3f} {currency}", align=TA_RIGHT, size=9)],
        [S(f"TVA ({invoice.tva_taux}%)", align=TA_RIGHT, size=9, color=GRAY), S(f"{tva_amt:.3f} {currency}", align=TA_RIGHT, size=9)],
        [S("Total TTC", align=TA_RIGHT, size=11, bold=True, color=PRIMARY), S(f"{total_ttc:.3f} {currency}", align=TA_RIGHT, size=11, bold=True, color=PRIMARY)],
    ]
    if total_paye > 0:
        totaux.append([S("Deja paye", align=TA_RIGHT, size=9, color=GREEN), S(f"{total_paye:.3f} {currency}", align=TA_RIGHT, size=9, color=GREEN)])
        totaux.append([S("Solde restant", align=TA_RIGHT, size=10, bold=True, color=YELLOW), S(f"{solde:.3f} {currency}", align=TA_RIGHT, size=10, bold=True, color=YELLOW)])

    tt = Table(totaux, colWidths=[125*mm, 60*mm])
    totaux_styles = [
        ("ALIGN",(0,0),(-1,-1),"RIGHT"),
        ("TOPPADDING",(0,0),(-1,-1),4), ("BOTTOMPADDING",(0,0),(-1,-1),4),
        ("LINEABOVE",(0,2),(-1,2),1,PRIMARY),
        ("BACKGROUND",(0,2),(-1,2),colors.HexColor("#e0f2fe")),
    ]
    tt.setStyle(TableStyle(totaux_styles))
    story.append(tt)
    story.append(Spacer(1, 8*mm))

    # Bank + QR + footer
    bank_lines = []
    if co_bank: bank_lines.append(f"<b>Banque:</b> {co_bank}")
    if co_rib: bank_lines.append(f"<b>RIB:</b> {co_rib}")
    if co_iban: bank_lines.append(f"<b>IBAN:</b> {co_iban}")

    if bank_lines:
        story.append(S("<br/>".join(bank_lines), size=8, color=GRAY))
        story.append(Spacer(1, 4*mm))

    story.append(HRFlowable(width="100%", thickness=0.5, color=BORDER))
    story.append(Spacer(1, 2*mm))
    story.append(S(co_footer, size=7, color=GRAY, align=TA_CENTER))

    doc.build(story)
    buffer.seek(0)
    return buffer.read()
'''

# PDF BL GENERATOR - FIXED
files_back["app/utils/pdf_bl.py"] = '''
import io

def generate_bl_pdf(transfert_id: int, db) -> bytes:
    """Generate BL PDF - fully self-contained"""
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib import colors
        from reportlab.lib.units import mm
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, HRFlowable
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.lib.enums import TA_LEFT, TA_RIGHT, TA_CENTER
    except ImportError as e:
        raise RuntimeError(f"ReportLab not installed: {e}")

    from app.models.inventory import Transfert, Serie, Produit, Lot, Depot
    from app.models.user import User
    from app.models.client import Client
    from app.models.settings import CompanySettings

    transfert = db.query(Transfert).filter(Transfert.id == transfert_id).first()
    if not transfert:
        raise ValueError(f"Transfert {transfert_id} introuvable")

    company = db.query(CompanySettings).first()
    co_name = (company.company_name if company else None) or "Mon Entreprise"
    co_addr = (company.company_address if company else None) or ""
    co_phone = (company.company_phone if company else None) or ""
    co_email = (company.company_email if company else None) or ""
    co_tax = (company.tax_number if company else None) or ""
    currency = (company.currency if company else None) or "TND"
    bl_footer = (company.transfert_footer if company else None) or "Document genere automatiquement - STCRM"
    show_prices = bool(company.show_prices_on_bl if company else False)

    direction_val = str(transfert.direction or transfert.sens or "entrepot_to_commercial")
    is_to_commercial = "entrepot" in direction_val
    direction_label = "Entrepot -> Commercial" if is_to_commercial else "Commercial -> POS"

    PRIMARY = colors.HexColor("#0284c7")
    PURPLE = colors.HexColor("#7c3aed")
    ORANGE = colors.HexColor("#ea580c")
    GRAY = colors.HexColor("#64748b")
    LIGHT = colors.HexColor("#f8fafc")
    BORDER = colors.HexColor("#e2e8f0")
    dir_color = PURPLE if is_to_commercial else ORANGE

    produit = db.query(Produit).filter(Produit.id == transfert.produit_id).first()
    lot = db.query(Lot).filter(Lot.id == transfert.lot_id).first() if transfert.lot_id else None
    depot_id = transfert.depot_id or (lot.depot_id if lot else None)
    depot = db.query(Depot).filter(Depot.id == depot_id).first() if depot_id else None

    from_id = transfert.from_user_id or transfert.expediteur_id
    from_user = db.query(User).filter(User.id == from_id).first() if from_id else None

    to_user_id = transfert.to_user_id or transfert.destinataire_commercial_id
    to_client_id = transfert.to_client_id or transfert.destinataire_client_id
    to_user = db.query(User).filter(User.id == to_user_id).first() if to_user_id else None
    to_client = db.query(Client).filter(Client.id == to_client_id).first() if to_client_id else None

    # Get series
    series_list = []
    if transfert.series_ids:
        try:
            ids = [int(x.strip()) for x in str(transfert.series_ids).split(",") if x.strip().isdigit()]
            if ids:
                series_list = db.query(Serie).filter(Serie.id.in_(ids)).all()
        except:
            pass
    if not series_list and transfert.series:
        try:
            import json
            nums = json.loads(str(transfert.series))
            if nums:
                series_list = db.query(Serie).filter(Serie.numero.in_(nums)).all()
        except:
            pass

    def S(text, size=9, bold=False, color=None, align=TA_LEFT):
        if color is None: color = colors.HexColor("#1e293b")
        fn = "Helvetica-Bold" if bold else "Helvetica"
        return Paragraph(str(text or ""), ParagraphStyle("s", fontName=fn, fontSize=size, textColor=color, alignment=align, leading=size*1.4))

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=15*mm, leftMargin=15*mm, topMargin=15*mm, bottomMargin=15*mm)
    story = []

    # Header
    hd = [[
        S(co_name, size=16, bold=True, color=PRIMARY),
        S(f"BON DE LIVRAISON<br/>{transfert.numero}", size=14, bold=True, color=dir_color, align=TA_RIGHT),
    ]]
    ht = Table(hd, colWidths=[95*mm, 90*mm])
    ht.setStyle(TableStyle([("VALIGN",(0,0),(-1,-1),"MIDDLE")]))
    story.append(ht)

    co_info = " | ".join(filter(None, [co_addr, f"Tel: {co_phone}" if co_phone else "", f"Email: {co_email}" if co_email else "", f"MF: {co_tax}" if co_tax else ""]))
    if co_info:
        story.append(Spacer(1, 2*mm))
        story.append(S(co_info, size=8, color=GRAY))
    story.append(Spacer(1, 3*mm))
    story.append(HRFlowable(width="100%", thickness=2, color=dir_color))
    story.append(Spacer(1, 4*mm))

    # Info boxes
    def box(title, lines, bc):
        rows = [[S(title, bold=True, size=9, color=colors.white)]]
        for l in lines: rows.append([S(l, size=8)])
        t = Table(rows, colWidths=[57*mm])
        t.setStyle(TableStyle([
            ("BACKGROUND",(0,0),(0,0),bc),
            ("TOPPADDING",(0,0),(-1,-1),4), ("BOTTOMPADDING",(0,0),(-1,-1),4),
            ("LEFTPADDING",(0,0),(-1,-1),8),
            ("BOX",(0,0),(-1,-1),0.5,BORDER),
        ]))
        return t

    src_lines = []
    if depot: src_lines.append(f"Depot: {depot.nom}")
    if from_user: src_lines.append(f"Expediteur: {from_user.full_name}")
    src_lines = src_lines or ["Entrepot principal"]

    dst_lines = []
    if to_user:
        dst_lines.append(f"Commercial: {to_user.full_name}")
        if to_user.email: dst_lines.append(f"Email: {to_user.email}")
    if to_client:
        name = to_client.nom_pos or to_client.nom or f"Client #{to_client.id}"
        dst_lines.append(f"POS: {name}")
        if to_client.adresse: dst_lines.append(f"Adresse: {to_client.adresse}")
        if to_client.telephone: dst_lines.append(f"Tel: {to_client.telephone}")
    dst_lines = dst_lines or ["---"]

    detail_lines = [
        f"Direction: {direction_label}",
        f"Date: {transfert.date_transfert}",
        f"Produit: {produit.nom if produit else 'N/A'}",
    ]
    if lot: detail_lines.append(f"Lot: {lot.kit_debut} - {lot.kit_fin}")
    detail_lines.append(f"Quantite: {transfert.quantite} serie(s)")

    boxes_row = [[box("SOURCE", src_lines, PURPLE), box("DESTINATION", dst_lines, ORANGE), box("DETAILS BL", detail_lines, dir_color)]]
    bt = Table(boxes_row, colWidths=[60*mm, 62*mm, 63*mm])
    bt.setStyle(TableStyle([("VALIGN",(0,0),(-1,-1),"TOP"), ("LEFTPADDING",(1,0),(2,0),3)]))
    story.append(bt)
    story.append(Spacer(1, 6*mm))

    # Series table
    story.append(S(f"DETAIL DES SERIES ({len(series_list)} elements)", bold=True, size=10, color=dir_color))
    story.append(Spacer(1, 2*mm))

    if series_list:
        prix = None
        if show_prices and produit:
            prix = float(produit.prix_vente or produit.prix_unitaire or 0)

        headers = ["#", "Numero de serie", "Statut"]
        col_w = [12*mm, 100*mm, 45*mm]
        if prix:
            headers.append("Prix")
            col_w = [10*mm, 80*mm, 45*mm, 30*mm]

        rows = [[S(h, bold=True, size=8, color=colors.white) for h in headers]]
        for i, sr in enumerate(series_list):
            statut_str = sr.statut.value if hasattr(sr.statut, "value") else str(sr.statut)
            row = [
                S(str(i+1), size=8, align=TA_CENTER),
                S(sr.numero, size=9, bold=True),
                S(statut_str.upper(), size=8, color=GRAY),
            ]
            if prix: row.append(S(f"{prix:.3f} {currency}", size=8, align=TA_RIGHT))
            rows.append(row)

        st = Table(rows, colWidths=col_w)
        rs = [("BACKGROUND",(0,0),(-1,0),dir_color)]
        for r in range(1, len(rows)):
            rs.append(("BACKGROUND",(0,r),(-1,r), LIGHT if r%2==0 else colors.white))
        st.setStyle(TableStyle(rs + [
            ("GRID",(0,0),(-1,-1),0.3,BORDER),
            ("TOPPADDING",(0,0),(-1,-1),4), ("BOTTOMPADDING",(0,0),(-1,-1),4),
            ("LEFTPADDING",(0,0),(-1,-1),6),
        ]))
        story.append(st)
    else:
        story.append(S(f"Transfert de {transfert.quantite} serie(s)", size=9, color=GRAY))

    story.append(Spacer(1, 6*mm))

    # Signatures
    from_name = from_user.full_name if from_user else "_______________"
    to_name = (to_user.full_name if to_user else (to_client.nom_pos or to_client.nom if to_client else "_______________"))
    notes_text = transfert.notes or "Aucune"

    sig_data = [[
        S(f"Notes: {notes_text}", size=8, color=GRAY),
        Table([
            [S("Signature expediteur:", size=8, bold=True, color=GRAY)],
            [S(f"\n\n{from_name}", size=8)],
            [S("Signature recepteur:", size=8, bold=True, color=GRAY)],
            [S(f"\n\n{to_name}", size=8)],
        ], colWidths=[80*mm]),
    ]]
    sig_t = Table(sig_data, colWidths=[100*mm, 85*mm])
    sig_t.setStyle(TableStyle([
        ("VALIGN",(0,0),(-1,-1),"TOP"),
        ("BOX",(0,0),(0,0),0.5,BORDER),
        ("BOX",(1,0),(1,0),0.5,BORDER),
        ("TOPPADDING",(0,0),(-1,-1),6),
        ("LEFTPADDING",(0,0),(-1,-1),6),
    ]))
    story.append(sig_t)
    story.append(Spacer(1, 4*mm))
    story.append(HRFlowable(width="100%", thickness=0.5, color=BORDER))
    story.append(Spacer(1, 2*mm))
    story.append(S(bl_footer, size=7, color=GRAY, align=TA_CENTER))

    doc.build(story)
    buffer.seek(0)
    return buffer.read()
'''

files_back["app/routes/inventory.py"] = '''
import io
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import Optional, List
from app.database import get_db
from app.models.inventory import Categorie, Produit, Lot, Serie, SerieStatut, Transfert, TransfertDirection, Depot
from app.models.user import User
from app.schemas.inventory import (
    CategorieCreate, CategorieResponse, DepotCreate, DepotResponse,
    ProduitCreate, ProduitUpdate, ProduitResponse, ProduitListResponse,
    LotCreate, LotResponse, LotSummaryResponse,
    SerieUpdate, SerieResponse, SerieListResponse,
    TransfertCreate, TransfertResponse, TransfertListResponse,
)
from app.utils.auth import get_current_user

router = APIRouter(prefix="/inventaire", tags=["Inventaire"])


def can_transfer(user: User) -> bool:
    if user.is_admin or user.is_commercial: return True
    return (user.permissions or {}).get("transferts", False)

def gen_numero(db: Session) -> str:
    from datetime import date
    y = date.today().year
    c = db.query(Transfert).filter(Transfert.numero.like(f"TRF-{y}-%")).count()
    return f"TRF-{y}-{str(c+1).zfill(4)}"


# DEPOTS
@router.get("/depots", response_model=List[DepotResponse])
def get_depots(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(Depot).filter(Depot.actif == True).all()

@router.post("/depots", response_model=DepotResponse)
def create_depot(d_in: DepotCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if not current_user.is_admin: raise HTTPException(403, "Admin requis")
    d = Depot(**d_in.model_dump()); db.add(d); db.commit(); db.refresh(d); return d

@router.put("/depots/{did}", response_model=DepotResponse)
def update_depot(did: int, d_in: DepotCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if not current_user.is_admin: raise HTTPException(403, "Admin requis")
    d = db.query(Depot).filter(Depot.id == did).first()
    if not d: raise HTTPException(404, "Depot introuvable")
    for k,v in d_in.model_dump(exclude_unset=True).items(): setattr(d,k,v)
    db.commit(); db.refresh(d); return d

@router.delete("/depots/{did}")
def delete_depot(did: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if not current_user.is_admin: raise HTTPException(403, "Admin requis")
    d = db.query(Depot).filter(Depot.id == did).first()
    if not d: raise HTTPException(404, "Depot introuvable")
    d.actif = False; db.commit(); return {"message": "OK"}


# CATEGORIES
@router.get("/categories", response_model=List[CategorieResponse])
def get_categories(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(Categorie).all()

@router.post("/categories", response_model=CategorieResponse)
def create_categorie(c_in: CategorieCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if db.query(Categorie).filter(Categorie.nom == c_in.nom).first():
        raise HTTPException(400, "Categorie existe deja")
    c = Categorie(**c_in.model_dump()); db.add(c); db.commit(); db.refresh(c); return c

@router.delete("/categories/{cid}")
def delete_categorie(cid: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    c = db.query(Categorie).filter(Categorie.id == cid).first()
    if not c: raise HTTPException(404, "Categorie introuvable")
    db.delete(c); db.commit(); return {"message": "OK"}


# PRODUITS
@router.get("/produits", response_model=ProduitListResponse)
def get_produits(
    page: int = Query(1, ge=1), page_size: int = Query(200, ge=1, le=500),
    search: Optional[str] = Query(None), categorie_id: Optional[int] = Query(None),
    db: Session = Depends(get_db), current_user: User = Depends(get_current_user),
):
    q = db.query(Produit)
    if search: q = q.filter(Produit.nom.ilike(f"%{search}%") | Produit.reference.ilike(f"%{search}%"))
    if categorie_id: q = q.filter(Produit.categorie_id == categorie_id)
    total = q.count()
    return {"total": total, "page": page, "page_size": page_size, "results": q.offset((page-1)*page_size).limit(page_size).all()}

@router.get("/produits/{pid}", response_model=ProduitResponse)
def get_produit(pid: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    p = db.query(Produit).filter(Produit.id == pid).first()
    if not p: raise HTTPException(404, "Produit introuvable")
    return p

@router.post("/produits", response_model=ProduitResponse)
def create_produit(p_in: ProduitCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    p = Produit(**p_in.model_dump()); db.add(p); db.commit(); db.refresh(p); return p

@router.put("/produits/{pid}", response_model=ProduitResponse)
def update_produit(pid: int, p_in: ProduitUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    p = db.query(Produit).filter(Produit.id == pid).first()
    if not p: raise HTTPException(404, "Produit introuvable")
    for k,v in p_in.model_dump(exclude_unset=True).items(): setattr(p,k,v)
    db.commit(); db.refresh(p); return p

@router.delete("/produits/{pid}")
def delete_produit(pid: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    p = db.query(Produit).filter(Produit.id == pid).first()
    if not p: raise HTTPException(404, "Produit introuvable")
    db.delete(p); db.commit(); return {"message": "OK"}


# LOTS
@router.get("/lots", response_model=List[LotSummaryResponse])
def get_lots(
    produit_id: Optional[int] = Query(None), depot_id: Optional[int] = Query(None),
    db: Session = Depends(get_db), current_user: User = Depends(get_current_user),
):
    q = db.query(Lot)
    if produit_id: q = q.filter(Lot.produit_id == produit_id)
    if depot_id: q = q.filter(Lot.depot_id == depot_id)
    result = []
    for lot in q.all():
        s = lot.series
        result.append({**lot.__dict__,
            "total_disponible": sum(1 for x in s if x.statut == SerieStatut.disponible),
            "total_transfere": sum(1 for x in s if x.statut == SerieStatut.transfere),
            "total_injecte": sum(1 for x in s if x.statut == SerieStatut.injecte),
        })
    return result

@router.get("/lots/{lid}", response_model=LotResponse)
def get_lot(lid: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    lot = db.query(Lot).filter(Lot.id == lid).first()
    if not lot: raise HTTPException(404, "Lot introuvable")
    return lot

@router.post("/lots", response_model=LotSummaryResponse)
def create_lot(lot_in: LotCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if not db.query(Produit).filter(Produit.id == lot_in.produit_id).first():
        raise HTTPException(404, "Produit introuvable")
    debut = int(lot_in.kit_debut); fin = int(lot_in.kit_fin)
    quantite = fin - debut + 1; pad = len(lot_in.kit_fin)
    lot = Lot(produit_id=lot_in.produit_id, depot_id=lot_in.depot_id,
              kit_debut=lot_in.kit_debut, kit_fin=lot_in.kit_fin,
              quantite=quantite, date_lot=lot_in.date_lot, notes=lot_in.notes)
    db.add(lot); db.flush()
    db.bulk_save_objects([
        Serie(lot_id=lot.id, produit_id=lot_in.produit_id, depot_id=lot_in.depot_id,
              numero=str(i).zfill(pad), statut=SerieStatut.disponible)
        for i in range(debut, fin+1)
    ])
    db.commit(); db.refresh(lot)
    return {**lot.__dict__, "total_disponible": quantite, "total_transfere": 0, "total_injecte": 0}

@router.delete("/lots/{lid}")
def delete_lot(lid: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    lot = db.query(Lot).filter(Lot.id == lid).first()
    if not lot: raise HTTPException(404, "Lot introuvable")
    db.delete(lot); db.commit(); return {"message": "OK"}


# SERIES
@router.get("/series", response_model=SerieListResponse)
def get_series(
    page: int = Query(1, ge=1), page_size: int = Query(500, ge=1, le=1000),
    lot_id: Optional[int] = Query(None), statut: Optional[SerieStatut] = Query(None),
    produit_id: Optional[int] = Query(None), commercial_id: Optional[int] = Query(None),
    depot_id: Optional[int] = Query(None), search: Optional[str] = Query(None),
    db: Session = Depends(get_db), current_user: User = Depends(get_current_user),
):
    q = db.query(Serie)
    if lot_id: q = q.filter(Serie.lot_id == lot_id)
    if statut: q = q.filter(Serie.statut == statut)
    if produit_id: q = q.filter(Serie.produit_id == produit_id)
    if commercial_id: q = q.filter(Serie.commercial_id == commercial_id)
    if depot_id: q = q.filter(Serie.depot_id == depot_id)
    if search: q = q.filter(Serie.numero.ilike(f"%{search}%"))
    total = q.count()
    return {"total": total, "page": page, "page_size": page_size, "results": q.offset((page-1)*page_size).limit(page_size).all()}

@router.get("/series/search/{numero}", response_model=SerieResponse)
def search_serie(numero: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    s = db.query(Serie).filter(Serie.numero == numero).first()
    if not s: raise HTTPException(404, "Serie introuvable")
    return s

@router.get("/series/{sid}", response_model=SerieResponse)
def get_serie(sid: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    s = db.query(Serie).filter(Serie.id == sid).first()
    if not s: raise HTTPException(404, "Serie introuvable")
    return s

@router.put("/series/{sid}", response_model=SerieResponse)
def update_serie(sid: int, s_in: SerieUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    s = db.query(Serie).filter(Serie.id == sid).first()
    if not s: raise HTTPException(404, "Serie introuvable")
    for k,v in s_in.model_dump(exclude_unset=True).items(): setattr(s,k,v)
    db.commit(); db.refresh(s); return s


# TRANSFERTS
@router.post("/transferts", response_model=TransfertResponse)
def create_transfert(trf_in: TransfertCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if not can_transfer(current_user):
        raise HTTPException(403, "Permission de transfert requise")

    series = db.query(Serie).filter(Serie.numero.in_(trf_in.series_numeros)).all()
    if len(series) != len(trf_in.series_numeros):
        found = {s.numero for s in series}
        missing = [n for n in trf_in.series_numeros if n not in found]
        raise HTTPException(404, f"Series introuvables: {missing}")

    dir_val = trf_in.direction.value if hasattr(trf_in.direction, "value") else str(trf_in.direction)
    expected = SerieStatut.disponible if dir_val == "entrepot_to_commercial" else SerieStatut.transfere
    for s in series:
        if s.statut != expected:
            raise HTTPException(400, f"Serie {s.numero} statut invalide: attendu {expected.value}, actuel {s.statut.value}")

    numero = gen_numero(db)
    for s in series:
        s.date_transfert = trf_in.date_transfert
        if dir_val == "entrepot_to_commercial":
            s.statut = SerieStatut.transfere
            s.commercial_id = trf_in.to_user_id
        else:
            s.statut = SerieStatut.injecte
            s.pos_client_id = trf_in.to_client_id
            s.date_injection = trf_in.date_transfert
            if trf_in.to_client_id:
                from app.models.client import Client
                pos = db.query(Client).filter(Client.id == trf_in.to_client_id).first()
                if pos: s.destination_injection = pos.nom_pos or pos.nom

    sens_val = "entrepot_commercial" if "entrepot" in dir_val else "commercial_pos"
    ids_str = ",".join([str(s.id) for s in series])

    trf = Transfert(
        numero=numero, direction=dir_val, sens=sens_val, statut="confirme",
        produit_id=trf_in.produit_id, lot_id=trf_in.lot_id, depot_id=trf_in.depot_id,
        expediteur_id=current_user.id, from_user_id=current_user.id,
        to_user_id=trf_in.to_user_id, to_client_id=trf_in.to_client_id,
        destinataire_commercial_id=trf_in.to_user_id,
        destinataire_client_id=trf_in.to_client_id,
        quantite=len(series), series_ids=ids_str,
        date_transfert=trf_in.date_transfert, notes=trf_in.notes,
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
        q = q.filter((Transfert.from_user_id == current_user.id) | (Transfert.to_user_id == current_user.id) | (Transfert.expediteur_id == current_user.id))
    total = q.count()
    return {"total": total, "page": page, "page_size": page_size, "results": q.order_by(Transfert.created_at.desc()).offset((page-1)*page_size).limit(page_size).all()}

@router.get("/transferts/{tid}", response_model=TransfertResponse)
def get_transfert(tid: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    t = db.query(Transfert).filter(Transfert.id == tid).first()
    if not t: raise HTTPException(404, "Transfert introuvable")
    return t

@router.get("/transferts/{tid}/bl")
def get_bl(tid: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    from app.utils.pdf_bl import generate_bl_pdf
    try:
        pdf = generate_bl_pdf(tid, db)
        t = db.query(Transfert).filter(Transfert.id == tid).first()
        fname = f"BL_{t.numero if t else tid}.pdf"
        return StreamingResponse(io.BytesIO(pdf), media_type="application/pdf",
            headers={"Content-Disposition": f"inline; filename={fname}",
                     "Access-Control-Expose-Headers": "Content-Disposition"})
    except ValueError as e:
        raise HTTPException(404, str(e))
    except Exception as e:
        import traceback; traceback.print_exc()
        raise HTTPException(500, f"Erreur PDF: {str(e)}")

@router.get("/commerciaux")
def get_commerciaux(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    users = db.query(User).filter(((User.is_commercial == True) | (User.is_admin == True)) & (User.is_active == True)).all()
    return [{"id": u.id, "full_name": u.full_name, "email": u.email, "is_admin": u.is_admin, "is_commercial": u.is_commercial} for u in users]
'''

files_back["app/routes/invoice.py"] = '''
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
from app.models.user import User

router = APIRouter(prefix="/factures", tags=["Factures"])


def calc_totaux(lignes, tva_taux):
    sous_total = sum(l.quantite * l.prix_unitaire for l in lignes)
    tva = round(sous_total * tva_taux / 100, 3)
    return sous_total, tva, round(sous_total + tva, 3)


def update_statut(invoice: Invoice):
    if invoice.total_paye <= 0:
        if invoice.statut not in [InvoiceStatut.brouillon, InvoiceStatut.annulee]:
            invoice.statut = InvoiceStatut.envoyee
    elif invoice.total_paye >= invoice.total_ttc:
        invoice.statut = InvoiceStatut.payee
    else:
        invoice.statut = InvoiceStatut.partiellement_payee
    invoice.solde_restant = round(invoice.total_ttc - invoice.total_paye, 3)


@router.post("/", response_model=InvoiceResponse)
def create_invoice(inv_in: InvoiceCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    numero = generer_numero_facture(db, inv_in.type)
    sous_total, tva, total_ttc = calc_totaux(inv_in.lignes, inv_in.tva_taux)
    invoice = Invoice(
        numero=numero, type=inv_in.type, client_id=inv_in.client_id,
        date_emission=inv_in.date_emission, date_echeance=inv_in.date_echeance,
        tva_taux=inv_in.tva_taux, notes=inv_in.notes,
        sous_total=sous_total, tva=tva, total_ttc=total_ttc,
        total_paye=0.0, solde_restant=total_ttc,
    )
    db.add(invoice); db.flush()
    for l in inv_in.lignes:
        db.add(InvoiceLigne(
            invoice_id=invoice.id, designation=l.designation,
            quantite=l.quantite, prix_unitaire=l.prix_unitaire,
            total=round(l.quantite * l.prix_unitaire, 3),
            produit_id=l.produit_id,
        ))
    log_transaction(db=db, client_id=inv_in.client_id, type=TransactionType.facture_creee,
        description=f"Facture creee : {numero} - {total_ttc} TND",
        user_id=current_user.id, reference_id=invoice.id, reference_type="invoice", montant=total_ttc)
    db.commit(); db.refresh(invoice)
    return invoice


@router.get("/", response_model=InvoiceListResponse)
def get_invoices(
    page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
    client_id: Optional[int] = Query(None), statut: Optional[str] = Query(None),
    type: Optional[str] = Query(None), search: Optional[str] = Query(None),
    db: Session = Depends(get_db), current_user: User = Depends(get_current_user),
):
    q = db.query(Invoice)
    if client_id: q = q.filter(Invoice.client_id == client_id)
    if statut: q = q.filter(Invoice.statut == statut)
    if type: q = q.filter(Invoice.type == type)
    if search: q = q.filter(Invoice.numero.ilike(f"%{search}%"))
    total = q.count()
    return {"total": total, "page": page, "page_size": page_size, "results": q.order_by(Invoice.created_at.desc()).offset((page-1)*page_size).limit(page_size).all()}


@router.get("/paiements/", response_model=PaymentListResponse)
def get_payments(
    page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
    client_id: Optional[int] = Query(None), invoice_id: Optional[int] = Query(None),
    db: Session = Depends(get_db), current_user: User = Depends(get_current_user),
):
    q = db.query(Payment)
    if client_id: q = q.filter(Payment.client_id == client_id)
    if invoice_id: q = q.filter(Payment.invoice_id == invoice_id)
    total = q.count()
    return {"total": total, "page": page, "page_size": page_size, "results": q.order_by(Payment.created_at.desc()).offset((page-1)*page_size).limit(page_size).all()}


@router.get("/{invoice_id}/pdf")
def get_invoice_pdf(invoice_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    from app.utils.pdf_generator import generate_invoice_pdf
    try:
        pdf = generate_invoice_pdf(invoice_id, db)
        inv = db.query(Invoice).filter(Invoice.id == invoice_id).first()
        fname = f"{inv.numero if inv else invoice_id}.pdf"
        return StreamingResponse(io.BytesIO(pdf), media_type="application/pdf",
            headers={"Content-Disposition": f"inline; filename={fname}",
                     "Access-Control-Expose-Headers": "Content-Disposition"})
    except ValueError as e:
        raise HTTPException(404, str(e))
    except Exception as e:
        import traceback; traceback.print_exc()
        raise HTTPException(500, f"Erreur PDF facture: {str(e)}")


@router.get("/paiements/{pid}", response_model=PaymentResponse)
def get_payment(pid: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    p = db.query(Payment).filter(Payment.id == pid).first()
    if not p: raise HTTPException(404, "Paiement introuvable")
    return p


@router.get("/{invoice_id}", response_model=InvoiceResponse)
def get_invoice(invoice_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    inv = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not inv: raise HTTPException(404, "Facture introuvable")
    return inv


@router.put("/{invoice_id}", response_model=InvoiceResponse)
def update_invoice(invoice_id: int, inv_in: InvoiceUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice: raise HTTPException(404, "Facture introuvable")
    if invoice.statut == InvoiceStatut.annulee: raise HTTPException(400, "Facture annulee")
    if inv_in.statut:
        if inv_in.statut == InvoiceStatut.annulee:
            log_transaction(db=db, client_id=invoice.client_id, type=TransactionType.facture_annulee,
                description=f"Facture annulee : {invoice.numero}", user_id=current_user.id,
                reference_id=invoice.id, reference_type="invoice")
        invoice.statut = inv_in.statut
    if inv_in.date_echeance: invoice.date_echeance = inv_in.date_echeance
    if inv_in.notes is not None: invoice.notes = inv_in.notes
    if inv_in.lignes is not None:
        db.query(InvoiceLigne).filter(InvoiceLigne.invoice_id == invoice_id).delete()
        tva_taux = inv_in.tva_taux or invoice.tva_taux
        sous_total, tva, total_ttc = calc_totaux(inv_in.lignes, tva_taux)
        invoice.sous_total = sous_total; invoice.tva = tva; invoice.tva_taux = tva_taux
        invoice.total_ttc = total_ttc; invoice.solde_restant = round(total_ttc - invoice.total_paye, 3)
        for l in inv_in.lignes:
            db.add(InvoiceLigne(invoice_id=invoice.id, designation=l.designation,
                quantite=l.quantite, prix_unitaire=l.prix_unitaire,
                total=round(l.quantite * l.prix_unitaire, 3), produit_id=l.produit_id))
    db.commit(); db.refresh(invoice); return invoice


@router.delete("/{invoice_id}")
def delete_invoice(invoice_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    inv = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not inv: raise HTTPException(404, "Facture introuvable")
    db.delete(inv); db.commit(); return {"message": "Supprimee"}


@router.post("/paiements/", response_model=PaymentResponse)
def create_payment(pay_in: PaymentCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    invoice = db.query(Invoice).filter(Invoice.id == pay_in.invoice_id).first()
    if not invoice: raise HTTPException(404, "Facture introuvable")
    if invoice.statut == InvoiceStatut.annulee: raise HTTPException(400, "Facture annulee")
    if invoice.statut == InvoiceStatut.payee: raise HTTPException(400, "Facture deja payee")
    numero = generer_numero_paiement(db)
    payment = Payment(numero=numero, invoice_id=pay_in.invoice_id, client_id=pay_in.client_id,
        montant=pay_in.montant, mode=pay_in.mode, date_paiement=pay_in.date_paiement,
        reference=pay_in.reference, notes=pay_in.notes)
    db.add(payment)
    invoice.total_paye = round(invoice.total_paye + pay_in.montant, 3)
    update_statut(invoice)
    log_transaction(db=db, client_id=pay_in.client_id, type=TransactionType.paiement_recu,
        description=f"Paiement recu : {numero} - {pay_in.montant} TND",
        user_id=current_user.id, reference_id=invoice.id, reference_type="invoice", montant=pay_in.montant)
    db.commit(); db.refresh(payment); return payment


@router.delete("/paiements/{pid}")
def delete_payment(pid: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    payment = db.query(Payment).filter(Payment.id == pid).first()
    if not payment: raise HTTPException(404, "Paiement introuvable")
    invoice = db.query(Invoice).filter(Invoice.id == payment.invoice_id).first()
    if invoice:
        invoice.total_paye = round(invoice.total_paye - payment.montant, 3)
        update_statut(invoice)
        log_transaction(db=db, client_id=payment.client_id, type=TransactionType.paiement_supprime,
            description=f"Paiement supprime : {payment.numero}", user_id=current_user.id,
            reference_id=invoice.id, reference_type="invoice", montant=payment.montant)
    db.delete(payment); db.commit(); return {"message": "Supprime"}
'''

# ─── FRONTEND FILES ──────────────────────────────────────────

files_front["pages/invoices/InvoicesList.jsx"] = '''
import { useEffect, useState, useCallback } from "react"
import { useNavigate } from "react-router-dom"
import API from "../../api"
import SearchBar from "../../components/ui/SearchBar"
import Pagination from "../../components/ui/Pagination"
import Modal from "../../components/ui/Modal"
import { formatDate, formatMoney } from "../../utils/helpers"
import { sidebarEvents } from "../../components/layout/Sidebar"

const emptyForm = {
  client_id: "", type: "facture",
  date_emission: new Date().toISOString().split("T")[0],
  date_echeance: "", tva_taux: 19, notes: "",
  lignes: [{ designation: "", quantite: 1, prix_unitaire: 0, produit_id: null }]
}

const STATUT_STYLE = {
  payee: "bg-green-100 text-green-700", partiellement_payee: "bg-yellow-100 text-yellow-700",
  envoyee: "bg-blue-100 text-blue-700", brouillon: "bg-gray-100 text-gray-600",
  annulee: "bg-red-100 text-red-700",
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
  const [clientSearch, setClientSearch] = useState("")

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
    // Fetch all clients (no filter)
    API.get("/clients/", { params: { page_size: 500 } })
      .then(({ data }) => { console.log("Clients loaded:", data.results?.length); setClients(data.results || []) })
      .catch(err => console.error("Clients error:", err))
    API.get("/inventaire/produits", { params: { page_size: 500 } })
      .then(({ data }) => setProduits(data.results || []))
      .catch(err => console.error("Produits error:", err))
  }, [])

  useEffect(() => {
    sidebarEvents.on("new-facture", () => { setForm({...emptyForm, type:"facture"}); setClientSearch(""); setModalOpen(true) })
    sidebarEvents.on("new-devis", () => { setForm({...emptyForm, type:"devis"}); setClientSearch(""); setModalOpen(true) })
  }, [])

  const clientName = (id) => {
    const c = clients.find(c => c.id === id)
    if (!c) return "#" + id
    return c.type === "pos" ? (c.nom_pos || c.code_pos || `POS #${c.id}`) : `${c.prenom||""} ${c.nom||""}`.trim() || `Client #${c.id}`
  }

  const filteredClients = clients.filter(c => {
    if (!clientSearch) return true
    const name = c.type === "pos" ? (c.nom_pos || c.code_pos || "") : `${c.prenom||""} ${c.nom||""}`.trim()
    return name.toLowerCase().includes(clientSearch.toLowerCase()) || (c.telephone||"").includes(clientSearch)
  })

  const addLigne = () => setForm(f => ({ ...f, lignes: [...f.lignes, { designation: "", quantite: 1, prix_unitaire: 0, produit_id: null }] }))
  const removeLigne = (i) => setForm(f => ({ ...f, lignes: f.lignes.filter((_, idx) => idx !== i) }))

  const updateLigne = (i, key, val) => {
    const lignes = [...form.lignes]
    lignes[i] = { ...lignes[i], [key]: val }
    setForm(f => ({ ...f, lignes }))
  }

  const selectProduit = (i, pid) => {
    const p = produits.find(p => p.id === parseInt(pid))
    const lignes = [...form.lignes]
    if (!p) { lignes[i] = { ...lignes[i], produit_id: null }; setForm(f=>({...f,lignes})); return }
    const prix = parseFloat(p.prix_vente || p.prix_unitaire || 0)
    lignes[i] = {
      ...lignes[i],
      produit_id: p.id,
      designation: p.nom + (p.reference ? ` (${p.reference})` : ""),
      prix_unitaire: prix,
    }
    setForm(f => ({ ...f, lignes }))
  }

  const sousTotal = form.lignes.reduce((s, l) => s + (parseFloat(l.quantite)||0)*(parseFloat(l.prix_unitaire)||0), 0)
  const tva = sousTotal * (parseFloat(form.tva_taux)||0) / 100
  const totalTTC = sousTotal + tva

  const handleSave = async () => {
    if (!form.client_id) { alert("Selectionnez un client"); return }
    if (!form.lignes.length) { alert("Ajoutez au moins une ligne"); return }
    setSaving(true)
    try {
      await API.post("/factures/", {
        ...form,
        client_id: parseInt(form.client_id),
        tva_taux: parseFloat(form.tva_taux),
        lignes: form.lignes.map(l => ({
          designation: l.designation || "Sans designation",
          quantite: parseFloat(l.quantite) || 1,
          prix_unitaire: parseFloat(l.prix_unitaire) || 0,
          produit_id: l.produit_id || null,
        }))
      })
      setModalOpen(false); setForm(emptyForm); fetchInvoices()
    } catch(err) { alert(err.response?.data?.detail || "Erreur creation") }
    finally { setSaving(false) }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Factures & Devis</h1>
          <p className="text-gray-500 dark:text-gray-400 mt-1">{total} document(s)</p>
        </div>
        <div className="flex gap-2">
          <button onClick={()=>{setForm({...emptyForm,type:"devis"});setClientSearch("");setModalOpen(true)}} className="btn-secondary">+ Devis</button>
          <button onClick={()=>{setForm({...emptyForm,type:"facture"});setClientSearch("");setModalOpen(true)}} className="btn-primary">+ Facture</button>
        </div>
      </div>

      <div className="flex flex-col sm:flex-row gap-3">
        <div className="flex-1"><SearchBar value={search} onChange={setSearch} placeholder="Rechercher..." /></div>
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
          <thead><tr><th>Numero</th><th>Type</th><th>Client</th><th>Date</th><th>Total TTC</th><th>Statut</th></tr></thead>
          <tbody>
            {loading ? <tr><td colSpan={6} className="py-12 text-center"><div className="flex justify-center"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"/></div></td></tr>
              : invoices.length===0 ? <tr><td colSpan={6} className="py-12 text-center text-gray-400"><div className="flex flex-col items-center gap-2"><span className="text-3xl">🧾</span><p>Aucune facture</p></div></td></tr>
              : invoices.map(inv => (
                <tr key={inv.id} onClick={()=>navigate("/factures/"+inv.id)} className="cursor-pointer">
                  <td className="font-medium text-blue-600">{inv.numero}</td>
                  <td><span className={"text-xs px-2 py-1 rounded-lg font-medium " + (inv.type==="devis"?"bg-purple-100 text-purple-700":"bg-blue-100 text-blue-700")}>{inv.type}</span></td>
                  <td className="text-gray-600">{clientName(inv.client_id)}</td>
                  <td className="text-gray-500 text-sm">{formatDate(inv.date_emission)}</td>
                  <td className="font-bold">{formatMoney(inv.total_ttc)}</td>
                  <td><span className={"text-xs px-2 py-1 rounded-lg font-medium " + (STATUT_STYLE[inv.statut]||"bg-gray-100 text-gray-600")}>{inv.statut}</span></td>
                </tr>
              ))}
          </tbody>
        </table>
        <div className="px-6 py-4 border-t border-gray-100 dark:border-gray-800">
          <Pagination page={page} pageSize={20} total={total} onPageChange={setPage} />
        </div>
      </div>

      {/* MODAL */}
      <Modal isOpen={modalOpen} onClose={()=>setModalOpen(false)} title={`Nouvelle ${form.type==="devis"?"Devis":"Facture"}`} size="xl">
        <div className="space-y-4">
          {/* Client select avec recherche */}
          <div>
            <label className="label">Client * ({clients.length} clients disponibles)</label>
            <input className="input mb-2" placeholder="Rechercher client par nom ou telephone..."
              value={clientSearch} onChange={e=>setClientSearch(e.target.value)} />
            <select className="input" value={form.client_id} onChange={e=>setForm({...form,client_id:e.target.value})} size={Math.min(6, filteredClients.length+1)}>
              <option value="">-- Selectionner un client --</option>
              {filteredClients.map(c => {
                const name = c.type==="pos" ? (c.nom_pos||c.code_pos||`POS #${c.id}`) : `${c.prenom||""} ${c.nom||""}`.trim()||`Client #${c.id}`
                const sub = c.type==="pos" ? (c.code_pos||"POS") : (c.telephone||c.email||"Particulier")
                return <option key={c.id} value={c.id}>{name} — {sub}</option>
              })}
            </select>
            {form.client_id && (
              <p className="text-xs text-green-600 mt-1 font-medium">
                Client selectionne: {clientName(parseInt(form.client_id))}
              </p>
            )}
          </div>

          <div className="grid grid-cols-3 gap-4">
            <div><label className="label">Type</label>
              <select className="input" value={form.type} onChange={e=>setForm({...form,type:e.target.value})}>
                <option value="facture">Facture</option>
                <option value="devis">Devis</option>
              </select>
            </div>
            <div><label className="label">Date emission *</label>
              <input className="input" type="date" value={form.date_emission} onChange={e=>setForm({...form,date_emission:e.target.value})} />
            </div>
            <div><label className="label">TVA (%)</label>
              <input className="input" type="number" value={form.tva_taux} onChange={e=>setForm({...form,tva_taux:e.target.value})} />
            </div>
          </div>

          <div>
            <div className="flex items-center justify-between mb-2">
              <label className="label mb-0 font-semibold">Lignes</label>
              <button onClick={addLigne} className="btn-secondary text-xs px-3 py-1.5">+ Ajouter ligne</button>
            </div>
            <div className="space-y-2">
              {form.lignes.map((l, i) => (
                <div key={i} className="p-3 bg-gray-50 dark:bg-gray-800 rounded-xl space-y-2">
                  <div className="grid grid-cols-12 gap-2 items-center">
                    <div className="col-span-4">
                      <select className="input text-xs py-1.5" value={l.produit_id||""} onChange={e=>selectProduit(i,e.target.value)}>
                        <option value="">Produit (optionnel)</option>
                        {produits.map(p=>(
                          <option key={p.id} value={p.id}>
                            {p.nom}{p.reference?` [${p.reference}]`:""} {(p.prix_vente||p.prix_unitaire)?`— ${formatMoney(parseFloat(p.prix_vente||p.prix_unitaire||0))}`:""}</option>
                        ))}
                      </select>
                    </div>
                    <div className="col-span-4">
                      <input className="input text-sm py-1.5" placeholder="Designation *"
                        value={l.designation} onChange={e=>updateLigne(i,"designation",e.target.value)} />
                    </div>
                    <div className="col-span-1">
                      <input className="input text-sm py-1.5 text-center" type="number" placeholder="Qte" min="0.001" step="any"
                        value={l.quantite} onChange={e=>updateLigne(i,"quantite",e.target.value)} />
                    </div>
                    <div className="col-span-2">
                      <input className="input text-sm py-1.5" type="number" placeholder="Prix HT" min="0" step="any"
                        value={l.prix_unitaire} onChange={e=>updateLigne(i,"prix_unitaire",e.target.value)} />
                    </div>
                    <div className="col-span-1 text-right">
                      <div className="text-xs font-bold text-blue-600">{formatMoney((parseFloat(l.quantite)||0)*(parseFloat(l.prix_unitaire)||0))}</div>
                      {form.lignes.length > 1 && (
                        <button onClick={()=>removeLigne(i)} className="text-red-500 text-xs mt-1">✕</button>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="flex justify-end">
            <div className="space-y-1 text-sm min-w-[220px] p-3 bg-gray-50 dark:bg-gray-800 rounded-xl">
              <div className="flex justify-between gap-8"><span className="text-gray-500">Sous-total HT:</span><span>{formatMoney(sousTotal)}</span></div>
              <div className="flex justify-between gap-8"><span className="text-gray-500">TVA ({form.tva_taux}%):</span><span>{formatMoney(tva)}</span></div>
              <div className="flex justify-between gap-8 font-bold text-blue-600 text-base border-t pt-1"><span>Total TTC:</span><span>{formatMoney(totalTTC)}</span></div>
            </div>
          </div>

          <div><label className="label">Notes</label>
            <textarea className="input" rows={2} value={form.notes} onChange={e=>setForm({...form,notes:e.target.value})} />
          </div>

          <div className="flex justify-end gap-3 pt-2 border-t border-gray-100 dark:border-gray-800">
            <button onClick={()=>setModalOpen(false)} className="btn-secondary">Annuler</button>
            <button onClick={handleSave} disabled={saving||!form.client_id} className="btn-primary min-w-[160px]">
              {saving?"Enregistrement...":form.type==="devis"?"Creer Devis":"Creer Facture"}
            </button>
          </div>
        </div>
      </Modal>
    </div>
  )
}
'''

files_front["pages/inventory/InventoryList.jsx"] = '''
import { useEffect, useState, useCallback } from "react"
import API from "../../api"
import SearchBar from "../../components/ui/SearchBar"
import Pagination from "../../components/ui/Pagination"
import Badge from "../../components/ui/Badge"
import Modal from "../../components/ui/Modal"
import { formatDate, formatMoney, getStatutBadge } from "../../utils/helpers"
import { sidebarEvents } from "../../components/layout/Sidebar"
import useAuthStore from "../../store/authStore"

const emptyProduit = { nom:"", description:"", reference:"", code_barres:"", categorie_id:"", prix_achat:"", prix_vente:"", prix_unitaire:"", unite:"", emplacement:"", fournisseur:"", stock_minimum:0 }

export default function InventoryList() {
  const { user } = useAuthStore()
  const canTransfer = user?.is_admin || user?.is_commercial || user?.permissions?.transferts
  const isAdmin = user?.is_admin

  const [tab, setTab] = useState("produits")
  const [produits, setProduits] = useState([])
  const [lots, setLots] = useState([])
  const [series, setSeries] = useState([])
  const [transferts, setTransferts] = useState([])
  const [depots, setDepots] = useState([])
  const [categories, setCategories] = useState([])
  const [commerciaux, setCommerciaux] = useState([])
  const [posClients, setPosClients] = useState([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState("")
  const [loading, setLoading] = useState(false)
  const [saving, setSaving] = useState(false)
  const [detailModal, setDetailModal] = useState(null)
  const [depotFilter, setDepotFilter] = useState("")
  const [produitFilter, setProduitFilter] = useState("")
  const [pdfLoading, setPdfLoading] = useState(false)
  const [pdfModal, setPdfModal] = useState({ open:false, url:null, title:"" })

  // Forms
  const [modalType, setModalType] = useState("")
  const [modalOpen, setModalOpen] = useState(false)
  const [produitForm, setProduitForm] = useState(emptyProduit)
  const [editProduit, setEditProduit] = useState(null)
  const [lotForm, setLotForm] = useState({ produit_id:"", depot_id:"", kit_debut:"", kit_fin:"", date_lot:"", notes:"" })
  const [catForm, setCatForm] = useState({ nom:"", description:"" })
  const [depotForm, setDepotForm] = useState({ nom:"", adresse:"", responsable:"" })
  const [trfForm, setTrfForm] = useState({
    direction:"entrepot_to_commercial", produit_id:"", lot_id:"", depot_id:"",
    to_user_id:"", to_client_id:"", series_numeros:[],
    date_transfert: new Date().toISOString().split("T")[0], notes:""
  })
  const [serieSearch, setSerieSearch] = useState("")
  const [seriesDispos, setSeriesDispos] = useState([])
  const [seriesSel, setSeriesSel] = useState([])

  // Load base data
  useEffect(() => {
    Promise.all([
      API.get("/inventaire/categories"),
      API.get("/inventaire/depots"),
      API.get("/inventaire/commerciaux"),
      API.get("/clients/", { params: { page_size: 500 } }),
    ]).then(([cats, deps, comms, cls]) => {
      setCategories(cats.data)
      setDepots(deps.data)
      setCommerciaux(comms.data)
      setPosClients((cls.data.results || []).filter(c => c.type === "pos"))
    }).catch(console.error)
  }, [])

  const fetchTab = useCallback(async () => {
    setLoading(true)
    try {
      if (tab === "produits") {
        const p = { page, page_size: 20 }; if (search) p.search = search
        const { data } = await API.get("/inventaire/produits", { params: p })
        setProduits(data.results); setTotal(data.total)
      } else if (tab === "lots") {
        const p = {}
        if (depotFilter) p.depot_id = depotFilter
        if (produitFilter) p.produit_id = produitFilter
        const { data } = await API.get("/inventaire/lots", { params: p })
        setLots(data); setTotal(data.length)
      } else if (tab === "series") {
        const p = { page, page_size: 50 }; if (search) p.search = search; if (depotFilter) p.depot_id = depotFilter
        const { data } = await API.get("/inventaire/series", { params: p })
        setSeries(data.results); setTotal(data.total)
      } else if (tab === "transferts") {
        const { data } = await API.get("/inventaire/transferts", { params: { page, page_size: 20 } })
        setTransferts(data.results); setTotal(data.total)
      } else if (tab === "depots") {
        const { data } = await API.get("/inventaire/depots")
        setDepots(data); setTotal(data.length)
      }
    } finally { setLoading(false) }
  }, [tab, page, search, depotFilter, produitFilter])

  useEffect(() => { fetchTab() }, [fetchTab])
  useEffect(() => { setPage(1) }, [tab, search, depotFilter, produitFilter])

  useEffect(() => {
    sidebarEvents.on("new-produit", () => { setEditProduit(null); setProduitForm(emptyProduit); setModalType("produit"); setModalOpen(true) })
    sidebarEvents.on("new-lot", () => { setLotForm({produit_id:"",depot_id:"",kit_debut:"",kit_fin:"",date_lot:"",notes:""}); setModalType("lot"); setModalOpen(true) })
  }, [])

  const quantite = lotForm.kit_debut && lotForm.kit_fin
    ? Math.max(0, parseInt(lotForm.kit_fin) - parseInt(lotForm.kit_debut) + 1) : 0

  const depotName = (id) => depots.find(d=>d.id===parseInt(id))?.nom || "—"
  const produitName = (id) => produits.find(p=>p.id===parseInt(id))?.nom || "Produit #"+id
  const commName = (id) => commerciaux.find(c=>c.id===parseInt(id))?.full_name || "—"
  const posName = (id) => posClients.find(c=>c.id===parseInt(id))?.nom_pos || "—"
  const catName = (id) => categories.find(c=>c.id===parseInt(id))?.nom || "—"

  const openEditProduit = (p) => {
    setEditProduit(p)
    setProduitForm({ nom:p.nom||"", description:p.description||"", reference:p.reference||"",
      code_barres:p.code_barres||"", categorie_id:p.categorie_id||"",
      prix_achat:p.prix_achat!=null?p.prix_achat:"", prix_vente:p.prix_vente!=null?p.prix_vente:"",
      prix_unitaire:p.prix_unitaire!=null?p.prix_unitaire:"",
      unite:p.unite||"", emplacement:p.emplacement||"", fournisseur:p.fournisseur||"",
      stock_minimum:p.stock_minimum||0 })
    setModalType("produit"); setModalOpen(true)
  }

  const handleSaveProduit = async () => {
    setSaving(true)
    try {
      const payload = { ...produitForm }
      if (payload.prix_achat === "" || payload.prix_achat === null) delete payload.prix_achat
      if (payload.prix_vente === "" || payload.prix_vente === null) delete payload.prix_vente
      if (payload.prix_unitaire === "" || payload.prix_unitaire === null) delete payload.prix_unitaire
      if (!payload.categorie_id) delete payload.categorie_id
      if (payload.prix_achat) payload.prix_achat = parseFloat(payload.prix_achat)
      if (payload.prix_vente) payload.prix_vente = parseFloat(payload.prix_vente)
      if (payload.prix_unitaire) payload.prix_unitaire = parseFloat(payload.prix_unitaire)
      if (editProduit) await API.put("/inventaire/produits/"+editProduit.id, payload)
      else await API.post("/inventaire/produits", payload)
      setModalOpen(false); setEditProduit(null); fetchTab()
    } catch(err) { alert(err.response?.data?.detail||"Erreur") }
    finally { setSaving(false) }
  }

  const handleSaveLot = async () => {
    if (!lotForm.produit_id) { alert("Selectionnez un produit"); return }
    if (!lotForm.kit_debut || !lotForm.kit_fin) { alert("Kit debut et fin requis"); return }
    setSaving(true)
    try {
      const payload = { ...lotForm, produit_id: parseInt(lotForm.produit_id), depot_id: lotForm.depot_id?parseInt(lotForm.depot_id):null }
      if (!payload.date_lot) delete payload.date_lot
      await API.post("/inventaire/lots", payload)
      setModalOpen(false); setLotForm({produit_id:"",depot_id:"",kit_debut:"",kit_fin:"",date_lot:"",notes:""}); fetchTab()
    } catch(err) { alert(err.response?.data?.detail||"Erreur") }
    finally { setSaving(false) }
  }

  const loadSeriesForTrf = async (lotId, direction) => {
    if (!lotId) { setSeriesDispos([]); setSeriesSel([]); return }
    const statut = direction === "entrepot_to_commercial" ? "disponible" : "transfere"
    try {
      const { data } = await API.get("/inventaire/series", { params: { lot_id: lotId, statut, page_size: 1000 } })
      setSeriesDispos(data.results || [])
      setSeriesSel([])
    } catch(err) { console.error("Error loading series:", err); setSeriesDispos([]) }
  }

  const handleLotChange = async (lotId) => {
    const lot = lots.find(l => l.id === parseInt(lotId))
    setTrfForm(p => ({
      ...p, lot_id: lotId,
      depot_id: lot?.depot_id ? String(lot.depot_id) : "",
      produit_id: lot?.produit_id ? String(lot.produit_id) : p.produit_id,
    }))
    await loadSeriesForTrf(lotId, trfForm.direction)
  }

  const handleTrfDirectionChange = async (dir) => {
    setTrfForm(p => ({ ...p, direction: dir, lot_id: "", depot_id: "", to_user_id: "", to_client_id: "" }))
    setSeriesDispos([]); setSeriesSel([])
  }

  const handleSaveTrf = async () => {
    if (!trfForm.produit_id) { alert("Selectionnez un produit"); return }
    if (!trfForm.lot_id) { alert("Selectionnez un lot"); return }
    if (seriesSel.length === 0) { alert("Selectionnez au moins une serie"); return }
    if (trfForm.direction === "entrepot_to_commercial" && !trfForm.to_user_id) { alert("Selectionnez un commercial"); return }
    if (trfForm.direction === "commercial_to_pos" && !trfForm.to_client_id) { alert("Selectionnez un POS"); return }
    setSaving(true)
    try {
      const payload = {
        ...trfForm,
        produit_id: parseInt(trfForm.produit_id),
        lot_id: parseInt(trfForm.lot_id),
        depot_id: trfForm.depot_id ? parseInt(trfForm.depot_id) : null,
        to_user_id: trfForm.to_user_id ? parseInt(trfForm.to_user_id) : null,
        to_client_id: trfForm.to_client_id ? parseInt(trfForm.to_client_id) : null,
        series_numeros: seriesSel,
      }
      await API.post("/inventaire/transferts", payload)
      setModalOpen(false); setSeriesSel([]); setSeriesDispos([]); fetchTab()
      alert(`Transfert cree — ${seriesSel.length} series`)
    } catch(err) { alert(err.response?.data?.detail||"Erreur transfert") }
    finally { setSaving(false) }
  }

  const handleViewBL = async (tid, num) => {
    setPdfLoading(true)
    try {
      const token = localStorage.getItem("token")
      const res = await fetch(`http://127.0.0.1:8800/inventaire/transferts/${tid}/bl`, {
        headers: { Authorization: `Bearer ${token}` }
      })
      if (!res.ok) { const err = await res.text(); throw new Error(err) }
      const blob = await res.blob()
      if (blob.size < 100) throw new Error("PDF vide")
      const url = URL.createObjectURL(blob)
      setPdfModal({ open:true, url, title:`BL — ${num}` })
    } catch(err) { alert("Erreur BL: " + err.message) }
    finally { setPdfLoading(false) }
  }

  const handlePrintBL = async (tid) => {
    setPdfLoading(true)
    try {
      const token = localStorage.getItem("token")
      const res = await fetch(`http://127.0.0.1:8800/inventaire/transferts/${tid}/bl`, { headers: { Authorization: `Bearer ${token}` } })
      if (!res.ok) throw new Error("Erreur PDF")
      const blob = await res.blob()
      const url = URL.createObjectURL(blob)
      const win = window.open(url); if (win) win.onload = () => win.print()
    } catch(err) { alert("Erreur: " + err.message) }
    finally { setPdfLoading(false) }
  }

  const handleDownloadBL = async (tid, num) => {
    setPdfLoading(true)
    try {
      const token = localStorage.getItem("token")
      const res = await fetch(`http://127.0.0.1:8800/inventaire/transferts/${tid}/bl`, { headers: { Authorization: `Bearer ${token}` } })
      if (!res.ok) throw new Error("Erreur PDF")
      const blob = await res.blob()
      const url = URL.createObjectURL(blob)
      const a = document.createElement("a"); a.href=url; a.download=`BL_${num}.pdf`; a.click()
    } catch(err) { alert("Erreur: " + err.message) }
    finally { setPdfLoading(false) }
  }

  const filteredSeries = seriesDispos.filter(s => !serieSearch || s.numero.includes(serieSearch))
  const lotsFiltered = lots.filter(l =>
    (!produitFilter || l.produit_id === parseInt(produitFilter)) &&
    (!depotFilter || l.depot_id === parseInt(depotFilter))
  )
  const lotsForTrf = lots.filter(l => !trfForm.produit_id || l.produit_id === parseInt(trfForm.produit_id))

  const tabs = [
    { key:"produits", label:"Produits", icon:"📦" },
    { key:"lots", label:"Lots", icon:"📋" },
    { key:"series", label:"Series", icon:"🔢" },
    ...(canTransfer ? [{ key:"transferts", label:"Transferts / BL", icon:"🔄" }] : []),
    { key:"depots", label:"Depots", icon:"🏭" },
  ]

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Inventaire</h1>
          <p className="text-gray-500 dark:text-gray-400 mt-1">{total} element(s)</p>
        </div>
        <div className="flex gap-2 flex-wrap">
          {isAdmin && <button onClick={()=>{setDepotForm({nom:"",adresse:"",responsable:""});setModalType("depot");setModalOpen(true)}} className="btn-secondary text-sm">🏭 Depot</button>}
          <button onClick={()=>{setCatForm({nom:"",description:""});setModalType("categorie");setModalOpen(true)}} className="btn-secondary text-sm">+ Cat.</button>
          <button onClick={()=>{setEditProduit(null);setProduitForm(emptyProduit);setModalType("produit");setModalOpen(true)}} className="btn-secondary text-sm">+ Produit</button>
          <button onClick={()=>{setLotForm({produit_id:"",depot_id:"",kit_debut:"",kit_fin:"",date_lot:"",notes:""});setModalType("lot");setModalOpen(true)}} className="btn-secondary text-sm">+ Lot</button>
          {canTransfer && <button onClick={()=>{setTrfForm({direction:"entrepot_to_commercial",produit_id:"",lot_id:"",depot_id:"",to_user_id:"",to_client_id:"",series_numeros:[],date_transfert:new Date().toISOString().split("T")[0],notes:""});setSeriesDispos([]);setSeriesSel([]);setModalType("transfert");setModalOpen(true)}} className="btn-primary text-sm">🔄 Transfert</button>}
        </div>
      </div>

      {/* Tabs */}
      <div className="flex gap-1 border-b border-gray-200 dark:border-gray-800 overflow-x-auto">
        {tabs.map(t => (
          <button key={t.key} onClick={()=>setTab(t.key)}
            className={"px-4 py-2.5 text-sm font-medium border-b-2 transition-colors flex items-center gap-2 whitespace-nowrap " + (tab===t.key?"border-blue-600 text-blue-600":"border-transparent text-gray-500 hover:text-gray-700")}>
            {t.icon} {t.label}
          </button>
        ))}
      </div>

      {/* Filters */}
      <div className="flex flex-wrap gap-3">
        {(tab==="produits"||tab==="series") && (
          <div className="flex-1 min-w-48"><SearchBar value={search} onChange={setSearch} placeholder="Rechercher..." /></div>
        )}
        {(tab==="lots"||tab==="series") && (
          <select value={depotFilter} onChange={e=>setDepotFilter(e.target.value)} className="input w-auto min-w-[160px]">
            <option value="">Tous les depots</option>
            {depots.map(d=><option key={d.id} value={d.id}>{d.nom}</option>)}
          </select>
        )}
        {tab==="lots" && (
          <select value={produitFilter} onChange={e=>setProduitFilter(e.target.value)} className="input w-auto min-w-[160px]">
            <option value="">Tous les produits</option>
            {produits.map(p=><option key={p.id} value={p.id}>{p.nom}</option>)}
          </select>
        )}
      </div>

      {/* PRODUITS */}
      {tab==="produits" && (
        <div className="card p-0 overflow-hidden">
          <table className="table">
            <thead><tr><th>Produit</th><th>Ref/CB</th><th>Cat.</th><th>Prix achat</th><th>Prix vente</th><th>Empl.</th><th>Actions</th></tr></thead>
            <tbody>
              {loading ? <tr><td colSpan={7} className="py-12 text-center"><div className="flex justify-center"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"/></div></td></tr>
                : produits.length===0 ? <tr><td colSpan={7} className="py-12 text-center text-gray-400"><div className="flex flex-col items-center gap-2"><span className="text-3xl">📦</span><p>Aucun produit</p></div></td></tr>
                : produits.map(p => (
                  <tr key={p.id} onClick={()=>setDetailModal({type:"produit",data:p})} className="cursor-pointer">
                    <td>
                      <div className="font-medium">{p.nom}</div>
                      {p.fournisseur && <div className="text-xs text-blue-500">{p.fournisseur}</div>}
                    </td>
                    <td>
                      {p.reference && <code className="text-xs bg-gray-100 dark:bg-gray-800 px-1.5 py-0.5 rounded block w-fit">{p.reference}</code>}
                      {p.code_barres && <code className="text-xs bg-yellow-50 text-yellow-700 px-1.5 py-0.5 rounded block w-fit mt-0.5">{p.code_barres}</code>}
                      {!p.reference && !p.code_barres && <span className="text-gray-400">—</span>}
                    </td>
                    <td className="text-sm text-gray-500">{catName(p.categorie_id)}</td>
                    <td className="text-sm">{p.prix_achat!=null?formatMoney(parseFloat(p.prix_achat)):"—"}</td>
                    <td className="font-medium text-green-600">{p.prix_vente!=null?formatMoney(parseFloat(p.prix_vente)):"—"}</td>
                    <td className="text-sm text-gray-500">{p.emplacement||"—"}</td>
                    <td onClick={e=>e.stopPropagation()}>
                      <div className="flex gap-2">
                        <button onClick={()=>openEditProduit(p)} className="btn-secondary px-3 py-1.5 text-xs">Mod.</button>
                        <button onClick={async()=>{if(!window.confirm("Supprimer?"))return;await API.delete("/inventaire/produits/"+p.id);fetchTab()}} className="btn-danger px-3 py-1.5 text-xs">Sup.</button>
                      </div>
                    </td>
                  </tr>
                ))}
            </tbody>
          </table>
          <div className="px-6 py-4 border-t border-gray-100 dark:border-gray-800">
            <Pagination page={page} pageSize={20} total={total} onPageChange={setPage} />
          </div>
        </div>
      )}

      {/* LOTS */}
      {tab==="lots" && (
        <div className="card p-0 overflow-hidden">
          <table className="table">
            <thead><tr><th>Produit</th><th>Depot</th><th>Kit debut</th><th>Kit fin</th><th>Total</th><th className="text-green-600">Dispo</th><th className="text-yellow-600">Trf</th><th className="text-blue-600">Inj</th><th>Date</th><th></th></tr></thead>
            <tbody>
              {loading ? <tr><td colSpan={10} className="py-12 text-center"><div className="flex justify-center"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"/></div></td></tr>
                : lotsFiltered.length===0 ? <tr><td colSpan={10} className="py-12 text-center text-gray-400"><div className="flex flex-col items-center gap-2"><span className="text-3xl">📋</span><p>Aucun lot</p></div></td></tr>
                : lotsFiltered.map(l => (
                  <tr key={l.id} onClick={()=>setDetailModal({type:"lot",data:l})} className="cursor-pointer">
                    <td className="font-medium">{produitName(l.produit_id)}</td>
                    <td>{l.depot_id ? <span className="text-xs bg-blue-50 text-blue-700 px-2 py-1 rounded-lg">{depotName(l.depot_id)}</span> : <span className="text-gray-400 text-xs">—</span>}</td>
                    <td><code className="text-xs bg-gray-100 dark:bg-gray-800 px-2 py-1 rounded">{l.kit_debut}</code></td>
                    <td><code className="text-xs bg-gray-100 dark:bg-gray-800 px-2 py-1 rounded">{l.kit_fin}</code></td>
                    <td className="font-bold">{l.quantite}</td>
                    <td><span className="text-xs bg-green-100 text-green-700 px-2 py-1 rounded-lg font-bold">{l.total_disponible}</span></td>
                    <td><span className="text-xs bg-yellow-100 text-yellow-700 px-2 py-1 rounded-lg font-bold">{l.total_transfere}</span></td>
                    <td><span className="text-xs bg-blue-100 text-blue-700 px-2 py-1 rounded-lg font-bold">{l.total_injecte}</span></td>
                    <td className="text-sm text-gray-500">{formatDate(l.date_lot)}</td>
                    <td onClick={e=>e.stopPropagation()}>
                      <button onClick={async()=>{if(!window.confirm("Supprimer ce lot?"))return;await API.delete("/inventaire/lots/"+l.id);fetchTab()}} className="btn-danger px-3 py-1.5 text-xs">Sup.</button>
                    </td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      )}

      {/* SERIES */}
      {tab==="series" && (
        <div className="card p-0 overflow-hidden">
          <table className="table">
            <thead><tr><th>Numero</th><th>Statut</th><th>Depot</th><th>Commercial</th><th>POS</th><th>Date trf</th><th>Date inj</th></tr></thead>
            <tbody>
              {loading ? <tr><td colSpan={7} className="py-12 text-center"><div className="flex justify-center"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"/></div></td></tr>
                : series.length===0 ? <tr><td colSpan={7} className="py-12 text-center text-gray-400"><div className="flex flex-col items-center gap-2"><span className="text-3xl">🔢</span><p>Aucune serie</p></div></td></tr>
                : series.map(s => (
                  <tr key={s.id} onClick={()=>setDetailModal({type:"serie",data:s})} className="cursor-pointer">
                    <td><code className="text-sm font-mono font-bold">{s.numero}</code></td>
                    <td><Badge statut={s.statut} variant={getStatutBadge(s.statut)} /></td>
                    <td className="text-sm text-gray-500">{depotName(s.depot_id)}</td>
                    <td className="text-sm text-gray-500">{commName(s.commercial_id)}</td>
                    <td className="text-sm text-gray-500">{s.destination_injection || posName(s.pos_client_id)}</td>
                    <td className="text-sm">{formatDate(s.date_transfert)}</td>
                    <td className="text-sm">{formatDate(s.date_injection)}</td>
                  </tr>
                ))}
            </tbody>
          </table>
          <div className="px-6 py-4 border-t border-gray-100 dark:border-gray-800">
            <Pagination page={page} pageSize={50} total={total} onPageChange={setPage} />
          </div>
        </div>
      )}

      {/* TRANSFERTS */}
      {tab==="transferts" && canTransfer && (
        <div className="card p-0 overflow-hidden">
          <table className="table">
            <thead><tr><th>BL N°</th><th>Direction</th><th>Produit</th><th>Depot</th><th>Qte</th><th>De</th><th>Vers</th><th>Date</th><th>Actions</th></tr></thead>
            <tbody>
              {loading ? <tr><td colSpan={9} className="py-12 text-center"><div className="flex justify-center"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"/></div></td></tr>
                : transferts.length===0 ? <tr><td colSpan={9} className="py-12 text-center text-gray-400"><div className="flex flex-col items-center gap-2"><span className="text-3xl">🔄</span><p>Aucun transfert</p></div></td></tr>
                : transferts.map(t => {
                  const dir = t.direction || t.sens || ""
                  const isComm = dir.includes("entrepot") || dir.includes("commercial") && !dir.includes("pos")
                  return (
                    <tr key={t.id} className="cursor-pointer">
                      <td className="font-medium text-blue-600 cursor-pointer" onClick={()=>setDetailModal({type:"transfert",data:t})}>{t.numero}</td>
                      <td><span className={"text-xs px-2 py-1 rounded-lg font-medium " + (isComm?"bg-purple-100 text-purple-700":"bg-orange-100 text-orange-700")}>{isComm?"Entrepot→Commercial":"Commercial→POS"}</span></td>
                      <td className="text-sm">{produitName(t.produit_id)}</td>
                      <td className="text-sm text-gray-500">{depotName(t.depot_id)}</td>
                      <td className="font-bold">{t.quantite}</td>
                      <td className="text-sm text-gray-500">{commName(t.from_user_id||t.expediteur_id)}</td>
                      <td className="text-sm text-gray-500">{t.to_user_id?commName(t.to_user_id):posName(t.to_client_id)}</td>
                      <td className="text-sm">{formatDate(t.date_transfert)}</td>
                      <td>
                        <div className="flex gap-1">
                          <button onClick={()=>handleViewBL(t.id,t.numero)} disabled={pdfLoading} className="btn-secondary px-2 py-1 text-xs" title="Voir">👁</button>
                          <button onClick={()=>handlePrintBL(t.id)} disabled={pdfLoading} className="btn-secondary px-2 py-1 text-xs" title="Imprimer">🖨</button>
                          <button onClick={()=>handleDownloadBL(t.id,t.numero)} disabled={pdfLoading} className="btn-secondary px-2 py-1 text-xs" title="Telecharger">⬇</button>
                        </div>
                      </td>
                    </tr>
                  )
                })}
            </tbody>
          </table>
          <div className="px-6 py-4 border-t border-gray-100 dark:border-gray-800">
            <Pagination page={page} pageSize={20} total={total} onPageChange={setPage} />
          </div>
        </div>
      )}

      {/* DEPOTS */}
      {tab==="depots" && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {loading ? <div className="col-span-3 flex justify-center py-12"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"/></div>
            : depots.length===0 ? <div className="col-span-3 py-12 text-center text-gray-400"><span className="text-3xl">🏭</span><p>Aucun depot</p></div>
            : depots.map(d => {
              const dLots = lots.filter(l=>l.depot_id===d.id)
              return (
                <div key={d.id} className="card">
                  <div className="flex items-start justify-between">
                    <div>
                      <h3 className="font-semibold text-gray-900 dark:text-white flex items-center gap-2"><span>🏭</span>{d.nom}</h3>
                      {d.adresse && <p className="text-sm text-gray-500 mt-1">{d.adresse}</p>}
                      {d.responsable && <p className="text-sm text-blue-500 mt-1">👤 {d.responsable}</p>}
                    </div>
                    <span className={"text-xs px-2 py-0.5 rounded-full font-medium " + (d.actif!==false?"bg-green-100 text-green-700":"bg-gray-100 text-gray-500")}>{d.actif!==false?"Actif":"Inactif"}</span>
                  </div>
                  <div className="mt-4 pt-3 border-t border-gray-100 dark:border-gray-800 space-y-1">
                    <div className="flex justify-between text-sm"><span className="text-gray-500">Lots:</span><span className="font-bold">{dLots.length}</span></div>
                    <div className="flex justify-between text-sm"><span className="text-gray-500">Dispo:</span><span className="font-bold text-green-600">{dLots.reduce((a,l)=>a+l.total_disponible,0)}</span></div>
                  </div>
                </div>
              )
            })}
        </div>
      )}

      {/* ──── MODALS ──────────────────────────────────────────── */}

      {/* PRODUIT */}
      <Modal isOpen={modalOpen&&modalType==="produit"} onClose={()=>setModalOpen(false)} title={editProduit?"Modifier produit":"Nouveau produit"} size="lg">
        <div className="space-y-4">
          <div><label className="label">Nom *</label><input className="input" value={produitForm.nom} onChange={e=>setProduitForm({...produitForm,nom:e.target.value})} /></div>
          <div><label className="label">Description</label><textarea className="input" rows={2} value={produitForm.description} onChange={e=>setProduitForm({...produitForm,description:e.target.value})} /></div>
          <div className="grid grid-cols-2 gap-4">
            <div><label className="label">Reference</label><input className="input" value={produitForm.reference} onChange={e=>setProduitForm({...produitForm,reference:e.target.value})} placeholder="REF-001" /></div>
            <div><label className="label">Code-barres</label><input className="input" value={produitForm.code_barres} onChange={e=>setProduitForm({...produitForm,code_barres:e.target.value})} /></div>
          </div>
          <div className="grid grid-cols-3 gap-4">
            <div><label className="label">Prix achat</label><input className="input" type="number" step="any" value={produitForm.prix_achat} onChange={e=>setProduitForm({...produitForm,prix_achat:e.target.value})} /></div>
            <div><label className="label">Prix vente</label><input className="input" type="number" step="any" value={produitForm.prix_vente} onChange={e=>setProduitForm({...produitForm,prix_vente:e.target.value})} /></div>
            <div><label className="label">Prix unitaire</label><input className="input" type="number" step="any" value={produitForm.prix_unitaire} onChange={e=>setProduitForm({...produitForm,prix_unitaire:e.target.value})} /></div>
          </div>
          <div className="grid grid-cols-3 gap-4">
            <div><label className="label">Unite</label><input className="input" value={produitForm.unite} onChange={e=>setProduitForm({...produitForm,unite:e.target.value})} placeholder="piece, kg..." /></div>
            <div><label className="label">Stock min.</label><input className="input" type="number" value={produitForm.stock_minimum} onChange={e=>setProduitForm({...produitForm,stock_minimum:parseInt(e.target.value)||0})} /></div>
            <div><label className="label">Categorie</label>
              <select className="input" value={produitForm.categorie_id} onChange={e=>setProduitForm({...produitForm,categorie_id:e.target.value})}>
                <option value="">Sans categorie</option>
                {categories.map(c=><option key={c.id} value={c.id}>{c.nom}</option>)}
              </select>
            </div>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div><label className="label">Emplacement</label><input className="input" value={produitForm.emplacement} onChange={e=>setProduitForm({...produitForm,emplacement:e.target.value})} /></div>
            <div><label className="label">Fournisseur</label><input className="input" value={produitForm.fournisseur} onChange={e=>setProduitForm({...produitForm,fournisseur:e.target.value})} /></div>
          </div>
          <div className="flex justify-end gap-3 pt-2 border-t border-gray-100 dark:border-gray-800">
            <button onClick={()=>setModalOpen(false)} className="btn-secondary">Annuler</button>
            <button onClick={handleSaveProduit} disabled={saving||!produitForm.nom} className="btn-primary">{saving?"...":editProduit?"Modifier":"Creer"}</button>
          </div>
        </div>
      </Modal>

      {/* LOT */}
      <Modal isOpen={modalOpen&&modalType==="lot"} onClose={()=>setModalOpen(false)} title="Nouveau lot">
        <div className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <div><label className="label">Produit *</label>
              <select className="input" value={lotForm.produit_id} onChange={e=>setLotForm({...lotForm,produit_id:e.target.value})}>
                <option value="">Selectionner un produit</option>
                {produits.map(p=><option key={p.id} value={p.id}>{p.nom}{p.reference?` [${p.reference}]`:""}</option>)}
              </select>
            </div>
            <div><label className="label">Depot de stockage</label>
              <select className="input" value={lotForm.depot_id} onChange={e=>setLotForm({...lotForm,depot_id:e.target.value})}>
                <option value="">Aucun depot specifique</option>
                {depots.map(d=><option key={d.id} value={d.id}>{d.nom}{d.responsable?` (${d.responsable})`:""}</option>)}
              </select>
            </div>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div><label className="label">Kit debut *</label><input className="input" type="number" value={lotForm.kit_debut} onChange={e=>setLotForm({...lotForm,kit_debut:e.target.value})} placeholder="1001" /></div>
            <div><label className="label">Kit fin *</label><input className="input" type="number" value={lotForm.kit_fin} onChange={e=>setLotForm({...lotForm,kit_fin:e.target.value})} placeholder="2000" /></div>
          </div>
          {quantite>0 && (
            <div className="p-3 bg-blue-50 dark:bg-blue-900/20 rounded-xl border border-blue-200">
              <p className="text-sm text-blue-700 font-medium">
                {quantite.toLocaleString()} series seront generees ({lotForm.kit_debut} → {lotForm.kit_fin})
                {lotForm.depot_id && <span className="ml-2">• {depotName(parseInt(lotForm.depot_id))}</span>}
              </p>
            </div>
          )}
          <div><label className="label">Date du lot</label><input className="input" type="date" value={lotForm.date_lot} onChange={e=>setLotForm({...lotForm,date_lot:e.target.value})} /></div>
          <div><label className="label">Notes</label><textarea className="input" rows={2} value={lotForm.notes} onChange={e=>setLotForm({...lotForm,notes:e.target.value})} /></div>
          <div className="flex justify-end gap-3 pt-2 border-t border-gray-100 dark:border-gray-800">
            <button onClick={()=>setModalOpen(false)} className="btn-secondary">Annuler</button>
            <button onClick={handleSaveLot} disabled={saving||!lotForm.produit_id||!lotForm.kit_debut||!lotForm.kit_fin||quantite<=0} className="btn-primary">
              {saving?"Generation en cours...":"Creer ("+quantite.toLocaleString()+" series)"}
            </button>
          </div>
        </div>
      </Modal>

      {/* CATEGORIE */}
      <Modal isOpen={modalOpen&&modalType==="categorie"} onClose={()=>setModalOpen(false)} title="Nouvelle categorie">
        <div className="space-y-4">
          <div><label className="label">Nom *</label><input className="input" value={catForm.nom} onChange={e=>setCatForm({...catForm,nom:e.target.value})} /></div>
          <div><label className="label">Description</label><textarea className="input" rows={2} value={catForm.description} onChange={e=>setCatForm({...catForm,description:e.target.value})} /></div>
          <div className="flex justify-end gap-3 pt-2 border-t border-gray-100 dark:border-gray-800">
            <button onClick={()=>setModalOpen(false)} className="btn-secondary">Annuler</button>
            <button onClick={async()=>{setSaving(true);try{await API.post("/inventaire/categories",catForm);setModalOpen(false);fetchTab()}catch(err){alert(err.response?.data?.detail||"Erreur")}finally{setSaving(false)}}} disabled={saving||!catForm.nom} className="btn-primary">{saving?"...":"Creer"}</button>
          </div>
        </div>
      </Modal>

      {/* DEPOT */}
      <Modal isOpen={modalOpen&&modalType==="depot"} onClose={()=>setModalOpen(false)} title="Nouveau depot">
        <div className="space-y-4">
          <div><label className="label">Nom *</label><input className="input" value={depotForm.nom} onChange={e=>setDepotForm({...depotForm,nom:e.target.value})} placeholder="Entrepot Principal" /></div>
          <div><label className="label">Adresse</label><textarea className="input" rows={2} value={depotForm.adresse} onChange={e=>setDepotForm({...depotForm,adresse:e.target.value})} /></div>
          <div><label className="label">Responsable</label><input className="input" value={depotForm.responsable} onChange={e=>setDepotForm({...depotForm,responsable:e.target.value})} /></div>
          <div className="flex justify-end gap-3 pt-2 border-t border-gray-100 dark:border-gray-800">
            <button onClick={()=>setModalOpen(false)} className="btn-secondary">Annuler</button>
            <button onClick={async()=>{setSaving(true);try{await API.post("/inventaire/depots",depotForm);setModalOpen(false);setDepotForm({nom:"",adresse:"",responsable:""});fetchTab()}catch(err){alert(err.response?.data?.detail||"Erreur")}finally{setSaving(false)}}} disabled={saving||!depotForm.nom} className="btn-primary">{saving?"...":"Creer"}</button>
          </div>
        </div>
      </Modal>

      {/* TRANSFERT */}
      <Modal isOpen={modalOpen&&modalType==="transfert"} onClose={()=>setModalOpen(false)} title="Nouveau Transfert — Bon de Livraison" size="xl">
        <div className="space-y-4">
          {/* Direction */}
          <div className="grid grid-cols-2 gap-3">
            <label className={"flex items-center gap-3 p-3 rounded-xl border cursor-pointer " + (trfForm.direction==="entrepot_to_commercial"?"border-purple-300 bg-purple-50 dark:bg-purple-900/20":"border-gray-200")}>
              <input type="radio" checked={trfForm.direction==="entrepot_to_commercial"} onChange={()=>handleTrfDirectionChange("entrepot_to_commercial")} className="w-4 h-4 accent-purple-600" />
              <div><p className="text-sm font-medium">🏭 Entrepot → Commercial</p><p className="text-xs text-gray-400">Depuis stock principal</p></div>
            </label>
            <label className={"flex items-center gap-3 p-3 rounded-xl border cursor-pointer " + (trfForm.direction==="commercial_to_pos"?"border-orange-300 bg-orange-50 dark:bg-orange-900/20":"border-gray-200")}>
              <input type="radio" checked={trfForm.direction==="commercial_to_pos"} onChange={()=>handleTrfDirectionChange("commercial_to_pos")} className="w-4 h-4 accent-orange-600" />
              <div><p className="text-sm font-medium">👤 Commercial → POS</p><p className="text-xs text-gray-400">Vers point de vente</p></div>
            </label>
          </div>

          {/* Produit + Lot */}
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="label">Filtrer par produit</label>
              <select className="input" value={trfForm.produit_id} onChange={e=>setTrfForm(p=>({...p,produit_id:e.target.value,lot_id:"",depot_id:""}))}>
                <option value="">Tous les produits</option>
                {produits.map(p=><option key={p.id} value={p.id}>{p.nom}{p.reference?` [${p.reference}]`:""}</option>)}
              </select>
            </div>
            <div>
              <label className="label">
                Lot * <span className="text-xs text-gray-400">({trfForm.direction==="entrepot_to_commercial"?"series disponibles":"series chez commercial"})</span>
              </label>
              {lotsForTrf.length === 0 ? (
                <div className="input text-gray-400 text-sm">Aucun lot disponible{trfForm.produit_id?" pour ce produit":""}</div>
              ) : (
                <select className="input" value={trfForm.lot_id} onChange={e=>handleLotChange(e.target.value)}>
                  <option value="">Selectionner un lot</option>
                  {lotsForTrf.map(l => {
                    const count = trfForm.direction==="entrepot_to_commercial" ? l.total_disponible : l.total_transfere
                    const dep = depots.find(d=>d.id===l.depot_id)
                    return (
                      <option key={l.id} value={l.id}>
                        {l.kit_debut}→{l.kit_fin} | {count} {trfForm.direction==="entrepot_to_commercial"?"dispos":"chez comm."} {dep?`| ${dep.nom}`:""}
                      </option>
                    )
                  })}
                </select>
              )}
            </div>
          </div>

          {/* Depot auto-detecte */}
          {trfForm.depot_id && (
            <div className="flex items-center gap-2 p-3 bg-blue-50 dark:bg-blue-900/20 rounded-xl border border-blue-200">
              <span>🏭</span>
              <p className="text-sm text-blue-700 font-medium">Depot source: <strong>{depotName(parseInt(trfForm.depot_id))}</strong></p>
            </div>
          )}

          {/* Destinataire */}
          <div className="grid grid-cols-2 gap-4">
            {trfForm.direction==="entrepot_to_commercial" ? (
              <div>
                <label className="label">Commercial destinataire * ({commerciaux.length} disponibles)</label>
                {commerciaux.length === 0 ? (
                  <div className="input text-gray-400 text-sm">Aucun commercial dans le systeme</div>
                ) : (
                  <select className="input" value={trfForm.to_user_id} onChange={e=>setTrfForm(p=>({...p,to_user_id:e.target.value}))}>
                    <option value="">Selectionner un commercial</option>
                    {commerciaux.map(c=><option key={c.id} value={c.id}>{c.full_name} {c.is_admin?"(Admin)":c.is_commercial?"(Commercial)":""}</option>)}
                  </select>
                )}
              </div>
            ) : (
              <div>
                <label className="label">POS destinataire * ({posClients.length} disponibles)</label>
                {posClients.length === 0 ? (
                  <div className="input text-gray-400 text-sm">Aucun client POS dans le systeme</div>
                ) : (
                  <select className="input" value={trfForm.to_client_id} onChange={e=>setTrfForm(p=>({...p,to_client_id:e.target.value}))}>
                    <option value="">Selectionner un POS</option>
                    {posClients.map(c=><option key={c.id} value={c.id}>{c.nom_pos||c.code_pos||`POS #${c.id}`} {c.code_pos?`(${c.code_pos})`:""}</option>)}
                  </select>
                )}
              </div>
            )}
            <div>
              <label className="label">Date transfert *</label>
              <input className="input" type="date" value={trfForm.date_transfert} onChange={e=>setTrfForm(p=>({...p,date_transfert:e.target.value}))} />
            </div>
          </div>

          {/* Series */}
          {seriesDispos.length > 0 && (
            <div>
              <div className="flex items-center justify-between mb-2">
                <label className="label mb-0">
                  {filteredSeries.length} series disponibles —
                  <span className="text-blue-600 font-medium ml-1">{seriesSel.length} selectionnees</span>
                </label>
                <div className="flex gap-2">
                  <button onClick={()=>setSeriesSel(filteredSeries.map(s=>s.numero))} className="text-xs text-blue-600 hover:underline font-medium">Tout selectionner</button>
                  <span className="text-gray-300">|</span>
                  <button onClick={()=>setSeriesSel([])} className="text-xs text-red-500 hover:underline">Effacer</button>
                </div>
              </div>
              <input className="input mb-2 text-sm" placeholder="Filtrer series..." value={serieSearch} onChange={e=>setSerieSearch(e.target.value)} />
              <div className="grid grid-cols-6 sm:grid-cols-10 gap-1 max-h-48 overflow-y-auto p-3 bg-gray-50 dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700">
                {filteredSeries.map(s => (
                  <button key={s.id} onClick={()=>setSeriesSel(prev=>prev.includes(s.numero)?prev.filter(n=>n!==s.numero):[...prev,s.numero])}
                    className={"px-1.5 py-1 rounded text-xs font-mono border transition-all " + (seriesSel.includes(s.numero)?"bg-blue-600 text-white border-blue-600":"bg-white dark:bg-gray-700 text-gray-700 dark:text-gray-300 border-gray-200 hover:border-blue-400")}>
                    {s.numero}
                  </button>
                ))}
              </div>
              {seriesSel.length > 0 && <p className="text-xs text-green-600 mt-1 font-medium">{seriesSel.length} serie(s) prete(s)</p>}
            </div>
          )}

          {trfForm.lot_id && seriesDispos.length === 0 && (
            <div className="p-3 bg-yellow-50 rounded-xl border border-yellow-200">
              <p className="text-sm text-yellow-700 font-medium">
                ⚠️ Aucune serie {trfForm.direction==="entrepot_to_commercial"?"disponible":"chez commercial"} pour ce lot.
              </p>
              <p className="text-xs text-yellow-600 mt-1">
                {trfForm.direction==="entrepot_to_commercial"
                  ? "Les series doivent avoir le statut 'disponible'."
                  : "Effectuez d'abord un transfert Entrepot→Commercial."}
              </p>
            </div>
          )}

          <div><label className="label">Notes BL</label><textarea className="input" rows={2} value={trfForm.notes} onChange={e=>setTrfForm(p=>({...p,notes:e.target.value}))} /></div>

          <div className="flex justify-end gap-3 pt-2 border-t border-gray-100 dark:border-gray-800">
            <button onClick={()=>setModalOpen(false)} className="btn-secondary">Annuler</button>
            <button onClick={handleSaveTrf}
              disabled={saving||!trfForm.lot_id||seriesSel.length===0||
                (trfForm.direction==="entrepot_to_commercial"&&!trfForm.to_user_id)||
                (trfForm.direction==="commercial_to_pos"&&!trfForm.to_client_id)}
              className="btn-primary min-w-[220px]">
              {saving?"Transfert en cours...":"Confirmer + Generer BL ("+seriesSel.length+" series)"}
            </button>
          </div>
        </div>
      </Modal>

      {/* DETAIL MODALS */}
      {detailModal?.type==="produit" && (
        <Modal isOpen={true} onClose={()=>setDetailModal(null)} title={detailModal.data.nom} size="md">
          <div className="space-y-1">
            {[
              {label:"Nom",value:detailModal.data.nom},
              {label:"Description",value:detailModal.data.description},
              {label:"Reference",value:detailModal.data.reference},
              {label:"Code-barres",value:detailModal.data.code_barres},
              {label:"Categorie",value:catName(detailModal.data.categorie_id)},
              {label:"Prix achat",value:detailModal.data.prix_achat!=null?formatMoney(parseFloat(detailModal.data.prix_achat)):null},
              {label:"Prix vente",value:detailModal.data.prix_vente!=null?formatMoney(parseFloat(detailModal.data.prix_vente)):null},
              {label:"Prix unitaire",value:detailModal.data.prix_unitaire!=null?formatMoney(parseFloat(detailModal.data.prix_unitaire)):null},
              {label:"Unite",value:detailModal.data.unite},
              {label:"Emplacement",value:detailModal.data.emplacement},
              {label:"Fournisseur",value:detailModal.data.fournisseur},
              {label:"Stock min.",value:detailModal.data.stock_minimum!=null?String(detailModal.data.stock_minimum):null},
            ].filter(i=>i.value!=null&&i.value!=="").map(({label,value})=>(
              <div key={label} className="flex justify-between py-2 border-b border-gray-100 dark:border-gray-800 last:border-0">
                <span className="text-sm text-gray-500">{label}</span>
                <span className="text-sm font-medium text-right">{value}</span>
              </div>
            ))}
            <div className="flex justify-end gap-3 pt-3">
              <button onClick={()=>{openEditProduit(detailModal.data);setDetailModal(null)}} className="btn-primary text-sm">Modifier</button>
            </div>
          </div>
        </Modal>
      )}

      {detailModal?.type==="lot" && (
        <Modal isOpen={true} onClose={()=>setDetailModal(null)} title={`Lot ${detailModal.data.kit_debut}→${detailModal.data.kit_fin}`} size="sm">
          <div className="space-y-1">
            {[
              {label:"Produit",value:produitName(detailModal.data.produit_id)},
              {label:"Depot",value:depotName(detailModal.data.depot_id)},
              {label:"Quantite totale",value:String(detailModal.data.quantite)},
              {label:"Disponible",value:String(detailModal.data.total_disponible)},
              {label:"Transfere",value:String(detailModal.data.total_transfere)},
              {label:"Injecte",value:String(detailModal.data.total_injecte)},
              {label:"Date",value:formatDate(detailModal.data.date_lot)},
              {label:"Notes",value:detailModal.data.notes},
            ].filter(i=>i.value&&i.value!=="—").map(({label,value})=>(
              <div key={label} className="flex justify-between py-2 border-b border-gray-100 dark:border-gray-800 last:border-0">
                <span className="text-sm text-gray-500">{label}</span>
                <span className="text-sm font-medium">{value}</span>
              </div>
            ))}
          </div>
        </Modal>
      )}

      {detailModal?.type==="serie" && (
        <Modal isOpen={true} onClose={()=>setDetailModal(null)} title={`Serie ${detailModal.data.numero}`} size="sm">
          <div className="space-y-1">
            <div className="flex justify-center mb-4"><Badge statut={detailModal.data.statut} variant={getStatutBadge(detailModal.data.statut)} /></div>
            {[
              {label:"Numero",value:detailModal.data.numero},
              {label:"Depot",value:depotName(detailModal.data.depot_id)},
              {label:"Commercial",value:commName(detailModal.data.commercial_id)},
              {label:"Destination",value:detailModal.data.destination_injection||posName(detailModal.data.pos_client_id)},
              {label:"Date trf.",value:formatDate(detailModal.data.date_transfert)},
              {label:"Date inj.",value:formatDate(detailModal.data.date_injection)},
            ].filter(i=>i.value&&i.value!=="—").map(({label,value})=>(
              <div key={label} className="flex justify-between py-2 border-b border-gray-100 dark:border-gray-800 last:border-0">
                <span className="text-sm text-gray-500">{label}</span>
                <span className="text-sm font-medium">{value}</span>
              </div>
            ))}
          </div>
        </Modal>
      )}

      {detailModal?.type==="transfert" && (
        <Modal isOpen={true} onClose={()=>setDetailModal(null)} title={`BL — ${detailModal.data.numero}`} size="md">
          <div className="space-y-1">
            {[
              {label:"Produit",value:produitName(detailModal.data.produit_id)},
              {label:"Depot",value:depotName(detailModal.data.depot_id)},
              {label:"Quantite",value:`${detailModal.data.quantite} serie(s)`},
              {label:"Expediteur",value:commName(detailModal.data.from_user_id||detailModal.data.expediteur_id)},
              {label:"Vers commercial",value:detailModal.data.to_user_id?commName(detailModal.data.to_user_id):null},
              {label:"Vers POS",value:detailModal.data.to_client_id?posName(detailModal.data.to_client_id):null},
              {label:"Date",value:formatDate(detailModal.data.date_transfert)},
              {label:"Notes",value:detailModal.data.notes},
            ].filter(i=>i.value!=null&&i.value!=="—").map(({label,value})=>(
              <div key={label} className="flex justify-between py-2 border-b border-gray-100 dark:border-gray-800 last:border-0">
                <span className="text-sm text-gray-500">{label}</span>
                <span className="text-sm font-medium">{value}</span>
              </div>
            ))}
            <div className="flex justify-end gap-2 pt-3">
              <button onClick={()=>{handleViewBL(detailModal.data.id,detailModal.data.numero);setDetailModal(null)}} disabled={pdfLoading} className="btn-secondary text-sm">👁 Voir BL</button>
              <button onClick={()=>{handlePrintBL(detailModal.data.id);setDetailModal(null)}} disabled={pdfLoading} className="btn-secondary text-sm">🖨 Imprimer</button>
              <button onClick={()=>{handleDownloadBL(detailModal.data.id,detailModal.data.numero);setDetailModal(null)}} disabled={pdfLoading} className="btn-primary text-sm">⬇ BL PDF</button>
            </div>
          </div>
        </Modal>
      )}

      {/* PDF VIEWER */}
      {pdfModal.open && pdfModal.url && (
        <div className="fixed inset-0 z-50 flex flex-col bg-black/90">
          <div className="flex items-center justify-between px-6 py-3 bg-gray-900 border-b border-gray-700">
            <span className="text-white font-medium">{pdfModal.title}</span>
            <div className="flex gap-3">
              <button onClick={()=>{const w=window.open(pdfModal.url);if(w)w.onload=()=>w.print()}} className="btn-secondary text-sm">🖨 Imprimer</button>
              <button onClick={()=>{const a=document.createElement("a");a.href=pdfModal.url;a.download=pdfModal.title+".pdf";a.click()}} className="btn-primary text-sm">⬇ Telecharger</button>
              <button onClick={()=>{setPdfModal({open:false,url:null,title:""});URL.revokeObjectURL(pdfModal.url)}} className="text-white hover:text-gray-300 text-xl px-2">✕</button>
            </div>
          </div>
          <iframe src={pdfModal.url} className="flex-1 w-full border-0 bg-white" title="PDF" />
        </div>
      )}
    </div>
  )
}
'''

files_front["components/layout/Sidebar.jsx"] = '''
import { NavLink, useNavigate } from "react-router-dom"
import useAuthStore from "../../store/authStore"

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

export default function Sidebar({ onClose }) {
  const { user, logout } = useAuthStore()
  const navigate = useNavigate()

  const handleAction = (action, path) => {
    onClose?.()
    navigate(path)
    setTimeout(() => sidebarEvents.emit(action), 200)
  }

  const lc = ({ isActive }) =>
    "flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-colors " +
    (isActive ? "bg-blue-50 dark:bg-blue-900/20 text-blue-700 dark:text-blue-400 font-semibold" : "text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800")

  const btnCls = "w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium text-gray-500 dark:text-gray-500 hover:bg-gray-100 dark:hover:bg-gray-800 hover:text-gray-700 transition-colors"

  return (
    <div className="flex flex-col h-full bg-white dark:bg-gray-900 border-r border-gray-200 dark:border-gray-800">
      {/* Logo */}
      <div className="px-5 py-4 border-b border-gray-200 dark:border-gray-800">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 bg-gradient-to-br from-blue-600 to-blue-800 rounded-xl flex items-center justify-center text-white font-bold text-sm shadow">ST</div>
          <div><p className="font-bold text-gray-900 dark:text-white">STCRM</p><p className="text-xs text-gray-400">v7.4 Pro</p></div>
        </div>
      </div>

      {/* Nav */}
      <nav className="flex-1 overflow-y-auto px-3 py-3 space-y-0.5">
        <NavLink to="/" end onClick={onClose} className={lc}><span>📊</span> Dashboard</NavLink>

        <div className="pt-3 pb-1"><p className="px-3 text-[10px] font-bold text-gray-400 uppercase tracking-widest">Clients</p></div>
        <NavLink to="/clients" onClick={onClose} className={lc}><span>👥</span> Liste clients</NavLink>
        <button className={btnCls} onClick={()=>handleAction("new-client","/clients")}><span>➕</span> Nouveau client</button>

        <div className="pt-3 pb-1"><p className="px-3 text-[10px] font-bold text-gray-400 uppercase tracking-widest">Inventaire</p></div>
        <NavLink to="/inventaire" onClick={onClose} className={lc}><span>📦</span> Produits & Stock</NavLink>
        <button className={btnCls} onClick={()=>handleAction("new-produit","/inventaire")}><span>➕</span> Nouveau produit</button>
        <button className={btnCls} onClick={()=>handleAction("new-lot","/inventaire")}><span>📋</span> Nouveau lot</button>

        <div className="pt-3 pb-1"><p className="px-3 text-[10px] font-bold text-gray-400 uppercase tracking-widest">Commercial</p></div>
        <NavLink to="/factures" onClick={onClose} className={lc}><span>🧾</span> Factures & Devis</NavLink>
        <button className={btnCls} onClick={()=>handleAction("new-facture","/factures")}><span>➕</span> Nouvelle facture</button>
        <button className={btnCls} onClick={()=>handleAction("new-devis","/factures")}><span>📄</span> Nouveau devis</button>

        <div className="pt-3 pb-1"><p className="px-3 text-[10px] font-bold text-gray-400 uppercase tracking-widest">Support</p></div>
        <NavLink to="/tickets" onClick={onClose} className={lc}><span>🎫</span> Tickets</NavLink>
        <button className={btnCls} onClick={()=>handleAction("new-ticket","/tickets")}><span>➕</span> Nouveau ticket</button>

        <div className="pt-3 pb-1"><p className="px-3 text-[10px] font-bold text-gray-400 uppercase tracking-widest">Autres</p></div>
        <NavLink to="/documents" onClick={onClose} className={lc}><span>📁</span> Documents</NavLink>
        <NavLink to="/transactions" onClick={onClose} className={lc}><span>📋</span> Transactions</NavLink>

        {user?.is_admin && <>
          <div className="pt-3 pb-1 mt-2 border-t border-gray-100 dark:border-gray-800"><p className="px-3 text-[10px] font-bold text-gray-400 uppercase tracking-widest">Administration</p></div>
          <NavLink to="/settings" onClick={onClose} className={({ isActive }) => "flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-colors " + (isActive?"bg-orange-50 dark:bg-orange-900/20 text-orange-700":"text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800")}>
            <span>⚙️</span> Parametres
          </NavLink>
          <NavLink to="/admin" onClick={onClose} className={({ isActive }) => "flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-colors " + (isActive?"bg-purple-50 dark:bg-purple-900/20 text-purple-700":"text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800")}>
            <span>🛡️</span> Administration
          </NavLink>
        </>}
      </nav>

      {/* User */}
      <div className="px-4 py-3 border-t border-gray-200 dark:border-gray-800">
        <div className="flex items-center gap-3">
          <div className={"w-8 h-8 rounded-lg flex items-center justify-center text-white text-xs font-bold " + (user?.is_admin?"bg-purple-600":user?.is_commercial?"bg-blue-600":"bg-gray-500")}>
            {user?.full_name?.charAt(0)?.toUpperCase()||"U"}
          </div>
          <div className="flex-1 min-w-0">
            <p className="text-sm font-medium text-gray-900 dark:text-white truncate">{user?.full_name}</p>
            <p className="text-xs text-gray-400">{user?.is_admin?"Admin":user?.is_commercial?"Commercial":"Utilisateur"}</p>
          </div>
          <button onClick={()=>{logout();onClose?.()}} title="Deconnexion"
            className="p-1.5 text-gray-400 hover:text-red-500 hover:bg-red-50 dark:hover:bg-red-900/20 rounded-lg transition-colors">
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

# Write all files
print("\n=== Backend ===")
for path, content in files_back.items():
    full = os.path.join(base_back, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(content.strip())
    print(f"OK {full}")

print("\n=== Frontend ===")
for path, content in files_front.items():
    full = os.path.join(base_front, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(content.strip())
    print(f"OK {full}")

print("""
DONE!

ETAPES:
1. Ouvrir Adminer -> copier/coller le contenu de backend/fix_final.sql -> executer
2. cd C:\\\\server\\\\stcrcm_v7.4\\\\backend
3. pip install reportlab qrcode[pil] pillow --break-system-packages
4. python -m uvicorn main:app --reload --port 8800
""")