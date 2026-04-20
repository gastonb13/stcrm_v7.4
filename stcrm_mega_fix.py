"""
STCRM v7.4 - MEGA FIX COMPLET
Basé sur le dump SQL réel stcrm2.sql
Exécuter depuis: C:\server\stcrcm_v7.4\
> python stcrm_mega_fix.py
"""
import os, sys

BASE  = os.path.dirname(os.path.abspath(__file__))
BACK  = os.path.join(BASE, "backend")
FRONT = os.path.join(BASE, "frontend", "src")

files = {}

# ════════════════════════════════════════════════════════════════
# SQL MIGRATION
# ════════════════════════════════════════════════════════════════
files["fix_migration.sql"] = r"""
-- ============================================================
-- STCRM v7.4 - Migration SQL basée sur dump réel stcrm2.sql
-- Coller dans Adminer > stcrm2 > Commande SQL
-- ============================================================
USE stcrm2;

-- company_settings: ajouter colonnes manquantes
ALTER TABLE company_settings
  ADD COLUMN IF NOT EXISTS transfert_footer TEXT DEFAULT NULL,
  ADD COLUMN IF NOT EXISTS show_prices_on_bl TINYINT(1) DEFAULT 0,
  ADD COLUMN IF NOT EXISTS require_depot_on_lot TINYINT(1) DEFAULT 1;

-- depot 1 était actif=NULL dans le dump
UPDATE depots SET actif = 1 WHERE actif IS NULL;

-- S'assurer que la ligne settings existe
INSERT IGNORE INTO company_settings (id, company_name, currency)
VALUES (1, 'Mon Entreprise', 'TND');

SELECT 'Migration OK - 3 colonnes ajoutées à company_settings' AS status;
"""

# ════════════════════════════════════════════════════════════════
# BACKEND: models/settings.py
# ════════════════════════════════════════════════════════════════
files["backend/app/models/settings.py"] = '''
from sqlalchemy import Column, Integer, String, Text, Boolean
from app.database import Base

class CompanySettings(Base):
    __tablename__ = "company_settings"
    id                   = Column(Integer, primary_key=True, index=True)
    company_name         = Column(String(200), nullable=True)
    company_address      = Column(Text, nullable=True)
    company_phone        = Column(String(50), nullable=True)
    company_email        = Column(String(100), nullable=True)
    company_website      = Column(String(100), nullable=True)
    company_logo_path    = Column(String(500), nullable=True)
    tax_number           = Column(String(100), nullable=True)
    rne                  = Column(String(100), nullable=True)
    bank_name            = Column(String(100), nullable=True)
    bank_rib             = Column(String(100), nullable=True)
    bank_iban            = Column(String(100), nullable=True)
    invoice_footer       = Column(Text, nullable=True)
    invoice_prefix       = Column(String(20), nullable=True, default="FAC")
    devis_prefix         = Column(String(20), nullable=True, default="DEV")
    currency             = Column(String(10), nullable=True, default="TND")
    transfert_footer     = Column(Text, nullable=True)
    show_prices_on_bl    = Column(Boolean, nullable=True, default=False)
    require_depot_on_lot = Column(Boolean, nullable=True, default=True)
'''

# ════════════════════════════════════════════════════════════════
# BACKEND: models/inventory.py  (schéma exact du dump)
# ════════════════════════════════════════════════════════════════
files["backend/app/models/inventory.py"] = '''
from sqlalchemy import Column, Integer, String, Text, Float, DateTime, Enum, ForeignKey, Date, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
import enum

class SerieStatut(str, enum.Enum):
    disponible = "disponible"
    transfere  = "transfere"
    injecte    = "injecte"

class TransfertSens(str, enum.Enum):
    # Valeurs EXACTES de l\'enum MySQL du dump
    entrepot_commercial = "entrepot_commercial"
    commercial_pos      = "commercial_pos"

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
    categorie_id  = Column(Integer, ForeignKey("categories.id"), nullable=True)
    created_at    = Column(DateTime(timezone=True), server_default=func.now())
    updated_at    = Column(DateTime(timezone=True), onupdate=func.now())
    code_barres   = Column(String(255), nullable=True)
    fournisseur   = Column(String(255), nullable=True)
    unite         = Column(String(50), nullable=True)
    emplacement   = Column(String(255), nullable=True)
    prix_achat    = Column(Float, nullable=True)
    prix_vente    = Column(Float, nullable=True)
    stock_minimum = Column(Integer, nullable=True, default=0)
    notes         = Column(Text, nullable=True)
    actif         = Column(Boolean, nullable=True, default=True)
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
    statut                = Column(Enum(SerieStatut), default=SerieStatut.disponible, nullable=False)
    client_id             = Column(Integer, ForeignKey("clients.id"), nullable=True)
    destination_injection = Column(String(200), nullable=True)
    date_transfert        = Column(Date, nullable=True)
    date_injection        = Column(Date, nullable=True)
    notes                 = Column(Text, nullable=True)
    created_at            = Column(DateTime(timezone=True), server_default=func.now())
    updated_at            = Column(DateTime(timezone=True), onupdate=func.now())
    commercial_id         = Column(Integer, ForeignKey("users.id"), nullable=True)
    depot_id              = Column(Integer, ForeignKey("depots.id"), nullable=True)
    pos_client_id         = Column(Integer, ForeignKey("clients.id"), nullable=True)
    lot        = relationship("Lot", back_populates="series")
    produit    = relationship("Produit")
    client     = relationship("Client", foreign_keys=[client_id])
    commercial = relationship("User",   foreign_keys=[commercial_id])
    pos_client = relationship("Client", foreign_keys=[pos_client_id])

class Transfert(Base):
    __tablename__ = "transferts"
    id                        = Column(Integer, primary_key=True, index=True)
    numero                    = Column(String(50), unique=True, nullable=False, index=True)
    sens                      = Column(Enum(TransfertSens), nullable=True)
    statut                    = Column(String(20), nullable=True, default="confirme")
    produit_id                = Column(Integer, ForeignKey("produits.id"), nullable=False)
    lot_id                    = Column(Integer, ForeignKey("lots.id"), nullable=True)
    expediteur_id             = Column(Integer, ForeignKey("users.id"), nullable=False)
    destinataire_commercial_id= Column(Integer, ForeignKey("users.id"), nullable=True)
    destinataire_client_id    = Column(Integer, ForeignKey("clients.id"), nullable=True)
    quantite                  = Column(Integer, nullable=False)
    date_transfert            = Column(Date, nullable=False)
    notes                     = Column(Text, nullable=True)
    series                    = Column(Text, nullable=True)
    created_at                = Column(DateTime(timezone=True), server_default=func.now())
    updated_at                = Column(DateTime(timezone=True), onupdate=func.now())
    direction                 = Column(String(50), nullable=True)
    depot_id                  = Column(Integer, ForeignKey("depots.id"), nullable=True)
    from_user_id              = Column(Integer, ForeignKey("users.id"), nullable=True)
    to_user_id                = Column(Integer, ForeignKey("users.id"), nullable=True)
    to_client_id              = Column(Integer, ForeignKey("clients.id"), nullable=True)
    series_ids                = Column(Text, nullable=True)
    produit                   = relationship("Produit")
    lot                       = relationship("Lot")
    depot                     = relationship("Depot")
    expediteur                = relationship("User", foreign_keys=[expediteur_id])
    from_user                 = relationship("User", foreign_keys=[from_user_id])
    to_user                   = relationship("User", foreign_keys=[to_user_id])
    to_client                 = relationship("Client", foreign_keys=[to_client_id])
    destinataire_commercial   = relationship("User",   foreign_keys=[destinataire_commercial_id])
    destinataire_client       = relationship("Client", foreign_keys=[destinataire_client_id])
'''

# ════════════════════════════════════════════════════════════════
# BACKEND: routes/settings.py
# ════════════════════════════════════════════════════════════════
files["backend/app/routes/settings.py"] = '''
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
    company_name:         Optional[str]  = None
    company_address:      Optional[str]  = None
    company_phone:        Optional[str]  = None
    company_email:        Optional[str]  = None
    company_website:      Optional[str]  = None
    tax_number:           Optional[str]  = None
    rne:                  Optional[str]  = None
    bank_name:            Optional[str]  = None
    bank_rib:             Optional[str]  = None
    bank_iban:            Optional[str]  = None
    invoice_footer:       Optional[str]  = None
    invoice_prefix:       Optional[str]  = None
    devis_prefix:         Optional[str]  = None
    transfert_footer:     Optional[str]  = None
    currency:             Optional[str]  = None
    show_prices_on_bl:    Optional[bool] = None
    require_depot_on_lot: Optional[bool] = None

class SettingsResponse(BaseModel):
    id:                   int
    company_name:         Optional[str]  = None
    company_address:      Optional[str]  = None
    company_phone:        Optional[str]  = None
    company_email:        Optional[str]  = None
    company_website:      Optional[str]  = None
    company_logo_path:    Optional[str]  = None
    tax_number:           Optional[str]  = None
    rne:                  Optional[str]  = None
    bank_name:            Optional[str]  = None
    bank_rib:             Optional[str]  = None
    bank_iban:            Optional[str]  = None
    invoice_footer:       Optional[str]  = None
    invoice_prefix:       Optional[str]  = "FAC"
    devis_prefix:         Optional[str]  = "DEV"
    transfert_footer:     Optional[str]  = None
    currency:             Optional[str]  = "TND"
    show_prices_on_bl:    Optional[bool] = False
    require_depot_on_lot: Optional[bool] = True
    class Config:
        from_attributes = True

def _get_or_create(db):
    s = db.query(CompanySettings).first()
    if not s:
        s = CompanySettings(company_name="Mon Entreprise", currency="TND")
        db.add(s); db.commit(); db.refresh(s)
    return s

def _safe(obj, attr, default=None):
    try: return getattr(obj, attr, default)
    except: return default

@router.get("/", response_model=SettingsResponse)
def get_settings(db: Session = Depends(get_db), cu: User = Depends(get_current_user)):
    s = _get_or_create(db)
    return SettingsResponse(
        id=s.id,
        company_name        =_safe(s,"company_name"),
        company_address     =_safe(s,"company_address"),
        company_phone       =_safe(s,"company_phone"),
        company_email       =_safe(s,"company_email"),
        company_website     =_safe(s,"company_website"),
        company_logo_path   =_safe(s,"company_logo_path"),
        tax_number          =_safe(s,"tax_number"),
        rne                 =_safe(s,"rne"),
        bank_name           =_safe(s,"bank_name"),
        bank_rib            =_safe(s,"bank_rib"),
        bank_iban           =_safe(s,"bank_iban"),
        invoice_footer      =_safe(s,"invoice_footer"),
        invoice_prefix      =_safe(s,"invoice_prefix","FAC"),
        devis_prefix        =_safe(s,"devis_prefix","DEV"),
        transfert_footer    =_safe(s,"transfert_footer"),
        currency            =_safe(s,"currency","TND"),
        show_prices_on_bl   =bool(_safe(s,"show_prices_on_bl",False)),
        require_depot_on_lot=bool(_safe(s,"require_depot_on_lot",True)),
    )

@router.put("/", response_model=SettingsResponse)
def update_settings(data: SettingsUpdate, db: Session = Depends(get_db), cu: User = Depends(get_current_admin)):
    s = _get_or_create(db)
    for k, v in data.model_dump(exclude_unset=True).items():
        try:
            if hasattr(s, k): setattr(s, k, v)
        except Exception as e:
            print(f"Warning skip {k}: {e}")
    try:
        db.commit(); db.refresh(s)
    except Exception as e:
        db.rollback(); raise HTTPException(500, f"Erreur sauvegarde: {e}")
    return get_settings(db=db, cu=cu)

@router.post("/logo")
async def upload_logo(file: UploadFile = File(...), db: Session = Depends(get_db), cu: User = Depends(get_current_admin)):
    if file.content_type not in ["image/jpeg","image/png","image/jpg","image/svg+xml","image/webp"]:
        raise HTTPException(400, "Format non autorisé (JPG/PNG/SVG)")
    logo_dir = os.path.join("uploads","logo"); os.makedirs(logo_dir, exist_ok=True)
    ext = file.filename.rsplit(".",1)[-1] if "." in file.filename else "png"
    path = os.path.join(logo_dir, f"logo.{ext}")
    with open(path,"wb") as f: f.write(await file.read())
    s = _get_or_create(db); s.company_logo_path = path; db.commit()
    return {"message":"Logo uploadé","path":path}
'''

# ════════════════════════════════════════════════════════════════
# BACKEND: utils/pdf_generator.py  (canvas pur, ZERO Paragraph)
# ════════════════════════════════════════════════════════════════
files["backend/app/utils/pdf_generator.py"] = '''
"""PDF Factures - canvas ReportLab pur, zéro Paragraph"""
import io

def generate_invoice_pdf(invoice_id: int, db) -> bytes:
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.lib import colors

    from app.models.invoice import Invoice, InvoiceLigne
    from app.models.client import Client
    from app.models.settings import CompanySettings

    inv = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not inv: raise ValueError(f"Facture {invoice_id} introuvable")

    client  = db.query(Client).filter(Client.id == inv.client_id).first() if inv.client_id else None
    company = db.query(CompanySettings).first()

    def gs(obj, attr, default=""):
        try: v = getattr(obj, attr, None); return str(v) if v is not None else default
        except: return default

    co_name   = gs(company,"company_name","Mon Entreprise")
    co_addr   = gs(company,"company_address")
    co_phone  = gs(company,"company_phone")
    co_email  = gs(company,"company_email")
    co_tax    = gs(company,"tax_number")
    co_rne    = gs(company,"rne")
    co_bank   = gs(company,"bank_name")
    co_rib    = gs(company,"bank_rib")
    co_iban   = gs(company,"bank_iban")
    co_footer = gs(company,"invoice_footer") or f"Merci pour votre confiance — {co_name}"
    currency  = gs(company,"currency","TND")

    if client:
        cl_name  = client.nom_pos or client.code_pos or f"POS #{client.id}" if str(client.type)=="pos" else (f"{client.prenom or \'\'} {client.nom or \'\'}".strip() or f"Client #{client.id}")
        cl_addr  = gs(client,"adresse"); cl_phone = gs(client,"telephone")
        cl_email = gs(client,"email");   cl_mf    = gs(client,"matricule_fiscale")
    else:
        cl_name = "Client inconnu"; cl_addr = cl_phone = cl_email = cl_mf = ""

    doc_type  = "DEVIS" if str(inv.type)=="devis" else "FACTURE"
    doc_num   = gs(inv,"numero",f"#{inv.id}")
    statut    = str(inv.statut.value if hasattr(inv.statut,"value") else inv.statut)
    tva_taux  = float(inv.tva_taux or 0)
    sous_total= float(inv.sous_total or 0)
    tva_amt   = float(inv.tva or 0)
    total_ttc = float(inv.total_ttc or 0)
    total_pay = float(inv.total_paye or 0)
    solde     = float(inv.solde_restant or 0)

    lignes = db.query(InvoiceLigne).filter(InvoiceLigne.invoice_id == invoice_id).all()

    C_PRIM  = colors.HexColor("#0284c7")
    C_DARK  = colors.HexColor("#1e293b")
    C_GRAY  = colors.HexColor("#64748b")
    C_LIGHT = colors.HexColor("#f8fafc")
    C_BORD  = colors.HexColor("#e2e8f0")
    C_GREEN = colors.HexColor("#16a34a")
    C_YEL   = colors.HexColor("#d97706")
    C_RED   = colors.HexColor("#dc2626")
    C_WHITE = colors.white

    ST_COL = {"payee":C_GREEN,"partiellement_payee":C_YEL,"annulee":C_RED,"envoyee":C_PRIM,"brouillon":C_GRAY}
    ST_LBL = {"payee":"PAYÉE","partiellement_payee":"PART. PAYÉE","annulee":"ANNULÉE","envoyee":"ENVOYÉE","brouillon":"BROUILLON"}

    buf = io.BytesIO()
    W, H = A4
    c = canvas.Canvas(buf, pagesize=A4)
    L = 15*mm; R = W-15*mm; CW = R-L

    # ── HEADER ──────────────────────────────────────────────
    c.setFillColor(C_PRIM)
    c.rect(0, H-26*mm, W, 26*mm, fill=1, stroke=0)
    c.setFillColor(C_WHITE)
    c.setFont("Helvetica-Bold", 16); c.drawString(L, H-14*mm, co_name)
    c.setFont("Helvetica-Bold", 14); c.drawRightString(R, H-11*mm, doc_type)
    c.setFont("Helvetica", 10);      c.drawRightString(R, H-20*mm, doc_num)

    y = H-31*mm
    # ── CO INFO ─────────────────────────────────────────────
    c.setFont("Helvetica-Bold",8); c.setFillColor(C_DARK)
    c.drawString(L, y-4*mm, "Émetteur:")
    c.setFont("Helvetica",7.5); c.setFillColor(C_GRAY)
    y2 = y-9*mm
    for line in [x for x in [co_addr, f"Tél: {co_phone}" if co_phone else "", f"Email: {co_email}" if co_email else "", f"MF: {co_tax}" if co_tax else "", f"RNE: {co_rne}" if co_rne else ""] if x]:
        c.drawString(L, y2, line[:55]); y2 -= 4*mm

    # ── CLIENT INFO ─────────────────────────────────────────
    col2 = L + CW*0.52
    c.setFont("Helvetica-Bold",8); c.setFillColor(C_DARK)
    c.drawString(col2, y-4*mm, "Facturé à:")
    c.setFont("Helvetica-Bold",10); c.setFillColor(C_PRIM)
    c.drawString(col2, y-10*mm, cl_name[:40])
    c.setFont("Helvetica",7.5); c.setFillColor(C_GRAY)
    yr = y-15*mm
    for line in [x for x in [cl_addr, f"Tél: {cl_phone}" if cl_phone else "", f"Email: {cl_email}" if cl_email else "", f"MF: {cl_mf}" if cl_mf else ""] if x]:
        c.drawString(col2, yr, line[:45]); yr -= 4*mm

    y = min(y2, yr) - 5*mm

    # ── META BAR ────────────────────────────────────────────
    mh = 13*mm; sc = ST_COL.get(statut, C_GRAY); sl = ST_LBL.get(statut, statut.upper())
    c.setFillColor(C_LIGHT); c.setStrokeColor(C_BORD)
    c.rect(L, y-mh, CW, mh, fill=1, stroke=1)
    bw = 35*mm
    c.setFillColor(sc); c.rect(R-bw, y-mh, bw, mh, fill=1, stroke=0)
    c.setFillColor(C_WHITE); c.setFont("Helvetica-Bold",8)
    c.drawCentredString(R-bw/2, y-mh/2-1.5*mm, sl)
    c.setFillColor(C_DARK); c.setFont("Helvetica",7.5)
    mx = L+3*mm; my = y-5*mm
    c.drawString(mx, my, f"Date: {inv.date_emission}")
    if inv.date_echeance: c.drawString(mx+55*mm, my, f"Échéance: {inv.date_echeance}")
    my -= 4.5*mm
    c.drawString(mx, my, f"TVA: {tva_taux}%   Devise: {currency}")
    y -= mh+6*mm

    # ── TABLE LIGNES ────────────────────────────────────────
    cw = [CW*0.50, CW*0.12, CW*0.19, CW*0.19]
    cx = [L]; [cx.append(cx[-1]+w) for w in cw[:-1]]
    rh = 7.5*mm
    c.setFillColor(C_PRIM); c.rect(L, y-rh, CW, rh, fill=1, stroke=0)
    c.setFillColor(C_WHITE); c.setFont("Helvetica-Bold",8)
    for i,(hdr,w,x) in enumerate(zip(["Désignation","Qté","Prix HT","Total HT"],cw,cx)):
        if i==0: c.drawString(x+2*mm, y-rh/2-1.5*mm, hdr)
        else:    c.drawRightString(x+w-2*mm, y-rh/2-1.5*mm, hdr)
    y -= rh

    c.setFont("Helvetica",8)
    for idx,lg in enumerate(lignes):
        if y-6.5*mm < 28*mm: c.showPage(); y=H-20*mm
        bg = C_LIGHT if idx%2==0 else C_WHITE
        c.setFillColor(bg); c.rect(L, y-6.5*mm, CW, 6.5*mm, fill=1, stroke=0)
        c.setStrokeColor(C_BORD); c.line(L, y-6.5*mm, R, y-6.5*mm)
        qty = float(lg.quantite or 0); prix = float(lg.prix_unitaire or 0); tot = float(lg.total or qty*prix)
        c.setFillColor(C_DARK)
        c.drawString(cx[0]+2*mm, y-4.5*mm, str(lg.designation or "")[:58])
        c.drawRightString(cx[1]+cw[1]-2*mm, y-4.5*mm, f"{qty:g}")
        c.drawRightString(cx[2]+cw[2]-2*mm, y-4.5*mm, f"{prix:.3f}")
        c.setFont("Helvetica-Bold",8)
        c.drawRightString(cx[3]+cw[3]-2*mm, y-4.5*mm, f"{tot:.3f} {currency}")
        c.setFont("Helvetica",8); y -= 6.5*mm

    c.setStrokeColor(C_BORD); c.line(L, y, R, y); y -= 6*mm

    # ── TOTAUX ──────────────────────────────────────────────
    tr = R; tl = R-78*mm
    def tot_row(label, val, bold=False, color=C_DARK, big=False):
        nonlocal y
        sz = 10 if big else 8
        c.setFont("Helvetica-Bold" if bold else "Helvetica", sz)
        c.setFillColor(C_GRAY);  c.drawRightString(tr-32*mm, y, label)
        c.setFillColor(color);   c.drawRightString(tr, y, val)
        y -= 6*mm if not big else 7*mm

    tot_row("Sous-total HT:", f"{sous_total:.3f} {currency}")
    tot_row(f"TVA ({tva_taux}%):", f"{tva_amt:.3f} {currency}")
    c.setStrokeColor(C_PRIM); c.setLineWidth(1); c.line(tl, y+3.5*mm, tr, y+3.5*mm); c.setLineWidth(0.5)
    c.setFillColor(colors.HexColor("#e0f2fe")); c.rect(tl, y-2*mm, tr-tl, 8.5*mm, fill=1, stroke=0)
    tot_row("TOTAL TTC:", f"{total_ttc:.3f} {currency}", bold=True, color=C_PRIM, big=True)
    if total_pay > 0:
        tot_row("Déjà payé:", f"{total_pay:.3f} {currency}", color=C_GREEN)
        tot_row("Solde restant:", f"{solde:.3f} {currency}", bold=True, color=C_YEL)
    y -= 4*mm

    # ── BANQUE ──────────────────────────────────────────────
    if co_bank or co_rib or co_iban:
        bh = 16*mm
        c.setFillColor(C_LIGHT); c.setStrokeColor(C_BORD)
        c.rect(L, y-bh, CW*0.55, bh, fill=1, stroke=1)
        bx=L+3*mm; by=y-5*mm
        c.setFont("Helvetica-Bold",7.5); c.setFillColor(C_DARK)
        c.drawString(bx, by, "Coordonnées bancaires:"); by -= 4*mm
        c.setFont("Helvetica",7.5); c.setFillColor(C_GRAY)
        if co_bank:  c.drawString(bx, by, f"Banque: {co_bank}"); by -= 4*mm
        if co_rib:   c.drawString(bx, by, f"RIB: {co_rib}");    by -= 4*mm
        if co_iban:  c.drawString(bx, by, f"IBAN: {co_iban}")
        y -= bh+4*mm

    # ── FOOTER ──────────────────────────────────────────────
    c.setStrokeColor(C_BORD); c.line(L, 20*mm, R, 20*mm)
    c.setFont("Helvetica",7); c.setFillColor(C_GRAY)
    c.drawCentredString(W/2, 14*mm, co_footer.replace("\\n"," ").strip()[:120])
    c.drawCentredString(W/2, 10*mm, "Document généré automatiquement — STCRM v7.4")

    c.save(); buf.seek(0); return buf.read()
'''

# ════════════════════════════════════════════════════════════════
# BACKEND: utils/pdf_bl.py  (canvas pur, lit ancien+nouveau schéma)
# ════════════════════════════════════════════════════════════════
files["backend/app/utils/pdf_bl.py"] = '''
"""PDF Bon de Livraison - canvas ReportLab pur"""
import io, json

def generate_bl_pdf(transfert_id: int, db) -> bytes:
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.lib import colors

    from app.models.inventory import Transfert, Serie, Produit, Lot, Depot
    from app.models.user import User
    from app.models.client import Client
    from app.models.settings import CompanySettings

    t = db.query(Transfert).filter(Transfert.id == transfert_id).first()
    if not t: raise ValueError(f"Transfert {transfert_id} introuvable")

    # Détecter direction compatible ancien ET nouveau schéma
    direction = ""
    if t.direction:
        direction = str(t.direction)
    elif t.sens:
        sens = str(t.sens.value if hasattr(t.sens,"value") else t.sens)
        direction = "entrepot_to_commercial" if "entrepot" in sens else "commercial_to_pos"
    else:
        direction = "entrepot_to_commercial"

    is_comm = "entrepot" in direction
    dir_lbl = "Entrepôt → Commercial" if is_comm else "Commercial → POS"

    company = db.query(CompanySettings).first()
    def gs(o,a,d=""): 
        try: v=getattr(o,a,None); return str(v) if v is not None else d
        except: return d
    co_name   = gs(company,"company_name","Mon Entreprise")
    co_addr   = gs(company,"company_address"); co_phone=gs(company,"company_phone")
    co_email  = gs(company,"company_email");   co_tax  =gs(company,"tax_number")
    currency  = gs(company,"currency","TND")
    bl_footer = gs(company,"transfert_footer") or "Document officiel — STCRM v7.4"
    show_prix = bool(getattr(company,"show_prices_on_bl",False)) if company else False

    produit = db.query(Produit).filter(Produit.id==t.produit_id).first() if t.produit_id else None
    lot     = db.query(Lot).filter(Lot.id==t.lot_id).first() if t.lot_id else None
    dep_id  = t.depot_id or (lot.depot_id if lot else None)
    depot   = db.query(Depot).filter(Depot.id==dep_id).first() if dep_id else None

    from_id   = t.from_user_id or t.expediteur_id
    from_user = db.query(User).filter(User.id==from_id).first() if from_id else None
    to_uid    = t.to_user_id or t.destinataire_commercial_id
    to_cid    = t.to_client_id or t.destinataire_client_id
    to_user   = db.query(User).filter(User.id==to_uid).first() if to_uid else None
    to_client = db.query(Client).filter(Client.id==to_cid).first() if to_cid else None

    # Charger séries (series_ids CSV ou series JSON)
    series = []
    if t.series_ids:
        try:
            ids = [int(x.strip()) for x in str(t.series_ids).split(",") if x.strip().isdigit()]
            if ids: series = db.query(Serie).filter(Serie.id.in_(ids)).all()
        except: pass
    if not series and t.series:
        try:
            nums = json.loads(str(t.series))
            if isinstance(nums,list) and nums:
                series = db.query(Serie).filter(Serie.numero.in_(nums)).all()
        except: pass

    prix_unit = None
    if show_prix and produit:
        v = produit.prix_vente or produit.prix_unitaire
        if v is not None: prix_unit = float(v)

    C_WHITE = colors.white; C_DARK=colors.HexColor("#1e293b"); C_GRAY=colors.HexColor("#64748b")
    C_BORD  = colors.HexColor("#e2e8f0"); C_LIGHT=colors.HexColor("#f8fafc")
    C_PURP  = colors.HexColor("#7c3aed"); C_ORAN=colors.HexColor("#ea580c")
    C_DIR   = C_PURP if is_comm else C_ORAN

    buf=io.BytesIO(); W,H=A4
    c=canvas.Canvas(buf,pagesize=A4)
    L=15*mm; R=W-15*mm; CW=R-L

    # ── HEADER ──────────────────────────────────────────────
    c.setFillColor(C_DIR); c.rect(0,H-28*mm,W,28*mm,fill=1,stroke=0)
    c.setFillColor(C_WHITE)
    c.setFont("Helvetica-Bold",15); c.drawString(L,H-11*mm,co_name)
    info=" | ".join([x for x in [co_addr,f"Tél:{co_phone}" if co_phone else "",f"{co_email}" if co_email else ""] if x])
    c.setFont("Helvetica",7.5); c.drawString(L,H-17*mm,info[:80])
    c.setFont("Helvetica-Bold",13); c.drawRightString(R,H-11*mm,"BON DE LIVRAISON")
    c.setFont("Helvetica-Bold",10); c.drawRightString(R,H-19*mm,str(t.numero))
    bw=50*mm; c.setFillColor(colors.HexColor("#ffffff33"))
    c.roundRect(L,H-27*mm,bw,7*mm,2*mm,fill=1,stroke=0)
    c.setFillColor(C_WHITE); c.setFont("Helvetica-Bold",8)
    c.drawCentredString(L+bw/2,H-24*mm,dir_lbl)
    y=H-34*mm

    # ── BOXES ────────────────────────────────────────────────
    BH=30*mm; BW=CW/3-2*mm
    def draw_box(bx,by,bw_,bh_,title,lines,tc):
        c.setFillColor(C_LIGHT); c.setStrokeColor(C_BORD)
        c.roundRect(bx,by-bh_,bw_,bh_,2*mm,fill=1,stroke=1)
        c.setFillColor(tc); c.roundRect(bx,by-8*mm,bw_,8*mm,2*mm,fill=1,stroke=0)
        c.rect(bx,by-8*mm,bw_,4*mm,fill=1,stroke=0)
        c.setFillColor(C_WHITE); c.setFont("Helvetica-Bold",8)
        c.drawCentredString(bx+bw_/2,by-5.5*mm,title)
        ly=by-11*mm; c.setFont("Helvetica",7.5); c.setFillColor(C_DARK)
        for line in [l for l in lines if l]:
            if ly>by-bh_+2*mm: c.drawString(bx+3*mm,ly,str(line)[:36]); ly-=4*mm

    src = [f"Dépôt: {depot.nom}" if depot else "Entrepôt principal"]
    if from_user: src.append(f"Expéditeur: {from_user.full_name}")
    dst = []
    if to_user:   dst+=[f"Commercial: {to_user.full_name}", to_user.email or ""]
    if to_client:
        n=to_client.nom_pos or to_client.nom or f"POS #{to_client.id}"
        dst+=[f"POS: {n}", to_client.adresse or "", f"Tél: {to_client.telephone}" if to_client.telephone else ""]
    if not dst: dst=["---"]
    det=[f"Date: {t.date_transfert}", f"Produit: {produit.nom if produit else \'N/A\'}"]
    if produit and produit.reference: det.append(f"Réf: {produit.reference}")
    if lot: det.append(f"Lot: {lot.kit_debut}→{lot.kit_fin}")
    det.append(f"Quantité: {t.quantite} série(s)")

    draw_box(L,           y,BW,BH,"SOURCE",      src, C_PURP)
    draw_box(L+CW/3+1*mm, y,BW,BH,"DESTINATION", dst, C_ORAN)
    draw_box(L+2*CW/3+2*mm,y,BW,BH,"DÉTAILS",   det, C_DIR)
    y-=BH+8*mm

    # ── TABLE SÉRIES ─────────────────────────────────────────
    c.setFont("Helvetica-Bold",9); c.setFillColor(C_DARK)
    c.drawString(L,y,f"Détail des séries ({len(series)} élément(s))")
    y-=6*mm

    if series:
        hp = prix_unit is not None
        cols=[(L,10*mm,"#"),(L+10*mm,90*mm if hp else 115*mm,"Numéro de série"),
              (L+(100*mm if hp else 125*mm),40*mm,"Statut")]
        if hp: cols.append((L+140*mm,CW-140*mm,"Prix"))
        rh=6.5*mm
        c.setFillColor(C_DIR); c.rect(L,y-rh,CW,rh,fill=1,stroke=0)
        c.setFillColor(C_WHITE); c.setFont("Helvetica-Bold",8)
        for x_,w_,h_ in cols: c.drawString(x_+2*mm,y-rh/2-1.5*mm,h_)
        y-=rh; c.setFont("Helvetica",8)
        for idx,sr in enumerate(series):
            if y-6*mm<25*mm: c.showPage(); y=H-20*mm
            bg=C_LIGHT if idx%2==0 else C_WHITE
            c.setFillColor(bg); c.rect(L,y-6*mm,CW,6*mm,fill=1,stroke=0)
            c.setStrokeColor(C_BORD); c.line(L,y-6*mm,R,y-6*mm)
            statut_s=str(sr.statut.value if hasattr(sr.statut,"value") else sr.statut)
            c.setFillColor(C_DARK)
            c.drawString(L+2*mm,y-4.2*mm,str(idx+1))
            c.setFont("Helvetica-Bold",8); c.drawString(L+10*mm+2*mm,y-4.2*mm,sr.numero)
            c.setFont("Helvetica",8); c.setFillColor(C_GRAY)
            c.drawString(L+(100*mm if hp else 125*mm)+2*mm,y-4.2*mm,statut_s.upper())
            if hp:
                c.setFillColor(C_DARK)
                c.drawRightString(R-2*mm,y-4.2*mm,f"{prix_unit:.3f} {currency}")
            y-=6*mm
        c.setStrokeColor(C_BORD); c.line(L,y,R,y); y-=4*mm
        if hp:
            c.setFont("Helvetica-Bold",9); c.setFillColor(C_DIR)
            c.drawRightString(R,y-3*mm,f"Total: {prix_unit*len(series):.3f} {currency}")
            y-=8*mm
    else:
        c.setFont("Helvetica",8); c.setFillColor(C_GRAY)
        c.drawString(L,y,f"Transfert de {t.quantite} série(s) — détail non disponible"); y-=8*mm
    y-=5*mm

    # ── SIGNATURES ───────────────────────────────────────────
    sh=24*mm; sw=CW/2-3*mm
    c.setFillColor(C_LIGHT); c.setStrokeColor(C_BORD)
    c.rect(L,y-sh,sw,sh,fill=1,stroke=1); c.rect(L+sw+6*mm,y-sh,sw,sh,fill=1,stroke=1)
    fn=from_user.full_name if from_user else "_______________"
    tn=(to_user.full_name if to_user else (to_client.nom_pos or to_client.nom if to_client else "_______________"))
    c.setFont("Helvetica-Bold",8); c.setFillColor(C_GRAY)
    c.drawString(L+3*mm,y-5*mm,"Signature expéditeur:"); c.drawString(L+sw+9*mm,y-5*mm,"Signature récepteur:")
    c.setFont("Helvetica",8); c.setFillColor(C_DARK)
    c.drawString(L+3*mm,y-10*mm,fn); c.drawString(L+sw+9*mm,y-10*mm,tn)
    c.setStrokeColor(C_BORD)
    c.line(L+3*mm,y-19*mm,L+sw-3*mm,y-19*mm); c.line(L+sw+9*mm,y-19*mm,L+2*sw+3*mm,y-19*mm)
    y-=sh+4*mm

    # ── FOOTER ───────────────────────────────────────────────
    c.setStrokeColor(C_BORD); c.line(L,20*mm,R,20*mm)
    c.setFont("Helvetica",7); c.setFillColor(C_GRAY)
    c.drawCentredString(W/2,14*mm,bl_footer.replace("\\n"," ").strip()[:120])
    c.drawCentredString(W/2,10*mm,f"STCRM v7.4 — {t.numero} — {t.date_transfert}")
    c.save(); buf.seek(0); return buf.read()
'''

# ════════════════════════════════════════════════════════════════
# BACKEND: routes/inventory.py
# ════════════════════════════════════════════════════════════════
files["backend/app/routes/inventory.py"] = '''
import io, json
from datetime import date
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import Optional, List
from pydantic import BaseModel

from app.database import get_db
from app.models.inventory import Categorie, Produit, Lot, Serie, SerieStatut, Transfert, TransfertSens, Depot
from app.models.user import User
from app.utils.auth import get_current_user

router = APIRouter(prefix="/inventaire", tags=["Inventaire"])

# ── Schemas ────────────────────────────────────────────────────
class DepotBody(BaseModel):
    nom: str; adresse: Optional[str]=None; responsable: Optional[str]=None

class CategorieBody(BaseModel):
    nom: str; description: Optional[str]=None

class ProduitBody(BaseModel):
    nom: str; description: Optional[str]=None; reference: Optional[str]=None
    code_barres: Optional[str]=None; categorie_id: Optional[int]=None
    prix_unitaire: Optional[float]=None; prix_achat: Optional[float]=None
    prix_vente: Optional[float]=None; unite: Optional[str]=None
    emplacement: Optional[str]=None; fournisseur: Optional[str]=None
    stock_minimum: Optional[int]=0; notes: Optional[str]=None

class LotBody(BaseModel):
    produit_id: int; depot_id: Optional[int]=None
    kit_debut: str; kit_fin: str
    date_lot: Optional[date]=None; notes: Optional[str]=None

class TransfertBody(BaseModel):
    direction: str
    produit_id: int; lot_id: int
    depot_id: Optional[int]=None
    to_user_id: Optional[int]=None; to_client_id: Optional[int]=None
    series_numeros: List[str]
    date_transfert: date; notes: Optional[str]=None

def _can_trf(u): return u.is_admin or u.is_commercial or bool((u.permissions or {}).get("transferts") or (u.permissions or {}).get("inventaire"))

def _gen_num(db):
    y=date.today().year; c=db.query(Transfert).filter(Transfert.numero.like(f"TRF-{y}-%")).count()
    return f"TRF-{y}-{str(c+1).zfill(4)}"

def _lot_d(lot):
    s=lot.series
    return {"total_disponible":sum(1 for x in s if x.statut==SerieStatut.disponible),
            "total_transfere": sum(1 for x in s if x.statut==SerieStatut.transfere),
            "total_injecte":   sum(1 for x in s if x.statut==SerieStatut.injecte)}

# ── DEPOTS ────────────────────────────────────────────────────
@router.get("/depots")
def get_depots(db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    return [{"id":d.id,"nom":d.nom,"adresse":d.adresse,"responsable":d.responsable,"actif":d.actif} for d in db.query(Depot).all()]

@router.post("/depots")
def create_depot(body:DepotBody, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    if not u.is_admin: raise HTTPException(403,"Admin requis")
    d=Depot(nom=body.nom,adresse=body.adresse,responsable=body.responsable,actif=True)
    db.add(d); db.commit(); db.refresh(d)
    return {"id":d.id,"nom":d.nom,"adresse":d.adresse,"responsable":d.responsable,"actif":d.actif}

@router.put("/depots/{did}")
def update_depot(did:int, body:DepotBody, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    if not u.is_admin: raise HTTPException(403,"Admin requis")
    d=db.query(Depot).filter(Depot.id==did).first()
    if not d: raise HTTPException(404,"Dépôt introuvable")
    d.nom=body.nom; d.adresse=body.adresse; d.responsable=body.responsable
    db.commit(); db.refresh(d)
    return {"id":d.id,"nom":d.nom,"adresse":d.adresse,"responsable":d.responsable,"actif":d.actif}

@router.delete("/depots/{did}")
def delete_depot(did:int, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    if not u.is_admin: raise HTTPException(403,"Admin requis")
    d=db.query(Depot).filter(Depot.id==did).first()
    if not d: raise HTTPException(404,"Introuvable")
    d.actif=False; db.commit(); return {"message":"OK"}

# ── CATEGORIES ────────────────────────────────────────────────
@router.get("/categories")
def get_categories(db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    return [{"id":c.id,"nom":c.nom,"description":c.description} for c in db.query(Categorie).all()]

@router.post("/categories")
def create_categorie(body:CategorieBody, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    if db.query(Categorie).filter(Categorie.nom==body.nom).first(): raise HTTPException(400,"Existe déjà")
    c=Categorie(nom=body.nom,description=body.description); db.add(c); db.commit(); db.refresh(c)
    return {"id":c.id,"nom":c.nom,"description":c.description}

@router.delete("/categories/{cid}")
def delete_categorie(cid:int, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    c=db.query(Categorie).filter(Categorie.id==cid).first()
    if not c: raise HTTPException(404,"Introuvable")
    db.delete(c); db.commit(); return {"message":"OK"}

# ── PRODUITS ──────────────────────────────────────────────────
def _pout(p): return {"id":p.id,"nom":p.nom,"description":p.description,"reference":p.reference,"code_barres":p.code_barres,"categorie_id":p.categorie_id,"prix_unitaire":p.prix_unitaire,"prix_achat":float(p.prix_achat) if p.prix_achat is not None else None,"prix_vente":float(p.prix_vente) if p.prix_vente is not None else None,"unite":p.unite,"emplacement":p.emplacement,"fournisseur":p.fournisseur,"stock_minimum":p.stock_minimum,"actif":p.actif,"notes":p.notes}

@router.get("/produits")
def get_produits(page:int=Query(1,ge=1), page_size:int=Query(200,ge=1,le=500), search:Optional[str]=Query(None), categorie_id:Optional[int]=Query(None), db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    q=db.query(Produit)
    if search: q=q.filter(Produit.nom.ilike(f"%{search}%")|Produit.reference.ilike(f"%{search}%"))
    if categorie_id: q=q.filter(Produit.categorie_id==categorie_id)
    total=q.count()
    return {"total":total,"page":page,"page_size":page_size,"results":[_pout(p) for p in q.offset((page-1)*page_size).limit(page_size).all()]}

@router.get("/produits/{pid}")
def get_produit(pid:int, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    p=db.query(Produit).filter(Produit.id==pid).first()
    if not p: raise HTTPException(404,"Introuvable")
    return _pout(p)

@router.post("/produits")
def create_produit(body:ProduitBody, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    p=Produit(**body.model_dump()); db.add(p); db.commit(); db.refresh(p); return _pout(p)

@router.put("/produits/{pid}")
def update_produit(pid:int, body:ProduitBody, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    p=db.query(Produit).filter(Produit.id==pid).first()
    if not p: raise HTTPException(404,"Introuvable")
    for k,v in body.model_dump(exclude_unset=True).items(): setattr(p,k,v)
    db.commit(); db.refresh(p); return _pout(p)

@router.delete("/produits/{pid}")
def delete_produit(pid:int, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    p=db.query(Produit).filter(Produit.id==pid).first()
    if not p: raise HTTPException(404,"Introuvable")
    db.delete(p); db.commit(); return {"message":"OK"}

# ── LOTS ──────────────────────────────────────────────────────
def _lout(lot,stats=None):
    d={c.name:getattr(lot,c.name) for c in lot.__table__.columns}
    d.update(stats or _lot_d(lot)); return d

@router.get("/lots")
def get_lots(produit_id:Optional[int]=Query(None), depot_id:Optional[int]=Query(None), db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    q=db.query(Lot)
    if produit_id: q=q.filter(Lot.produit_id==produit_id)
    if depot_id:   q=q.filter(Lot.depot_id==depot_id)
    return [_lout(lot) for lot in q.all()]

@router.get("/lots/{lid}")
def get_lot(lid:int, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    lot=db.query(Lot).filter(Lot.id==lid).first()
    if not lot: raise HTTPException(404,"Introuvable")
    return _lout(lot)

@router.post("/lots")
def create_lot(body:LotBody, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    if not db.query(Produit).filter(Produit.id==body.produit_id).first(): raise HTTPException(404,"Produit introuvable")
    try: debut=int(body.kit_debut); fin=int(body.kit_fin)
    except: raise HTTPException(400,"kit_debut et kit_fin doivent être numériques")
    if fin<debut: raise HTTPException(400,"kit_fin doit être >= kit_debut")
    quantite=fin-debut+1; pad=len(body.kit_fin)
    lot=Lot(produit_id=body.produit_id,depot_id=body.depot_id,kit_debut=body.kit_debut,kit_fin=body.kit_fin,quantite=quantite,date_lot=body.date_lot,notes=body.notes)
    db.add(lot); db.flush()
    db.bulk_save_objects([Serie(lot_id=lot.id,produit_id=body.produit_id,depot_id=body.depot_id,numero=str(i).zfill(pad),statut=SerieStatut.disponible) for i in range(debut,fin+1)])
    db.commit(); db.refresh(lot)
    d={c.name:getattr(lot,c.name) for c in lot.__table__.columns}
    d.update({"total_disponible":quantite,"total_transfere":0,"total_injecte":0})
    return d

@router.delete("/lots/{lid}")
def delete_lot(lid:int, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    lot=db.query(Lot).filter(Lot.id==lid).first()
    if not lot: raise HTTPException(404,"Introuvable")
    db.delete(lot); db.commit(); return {"message":"OK"}

# ── SERIES ────────────────────────────────────────────────────
def _sout(s): return {"id":s.id,"lot_id":s.lot_id,"produit_id":s.produit_id,"numero":s.numero,"statut":s.statut.value if hasattr(s.statut,"value") else str(s.statut),"depot_id":s.depot_id,"commercial_id":s.commercial_id,"pos_client_id":s.pos_client_id,"destination_injection":s.destination_injection,"date_transfert":str(s.date_transfert) if s.date_transfert else None,"date_injection":str(s.date_injection) if s.date_injection else None}

@router.get("/series")
def get_series(page:int=Query(1,ge=1),page_size:int=Query(500,ge=1,le=1000),lot_id:Optional[int]=Query(None),statut:Optional[str]=Query(None),produit_id:Optional[int]=Query(None),commercial_id:Optional[int]=Query(None),depot_id:Optional[int]=Query(None),search:Optional[str]=Query(None),db:Session=Depends(get_db),u:User=Depends(get_current_user)):
    q=db.query(Serie)
    if lot_id:        q=q.filter(Serie.lot_id==lot_id)
    if produit_id:    q=q.filter(Serie.produit_id==produit_id)
    if commercial_id: q=q.filter(Serie.commercial_id==commercial_id)
    if depot_id:      q=q.filter(Serie.depot_id==depot_id)
    if search:        q=q.filter(Serie.numero.ilike(f"%{search}%"))
    if statut:
        try: q=q.filter(Serie.statut==SerieStatut(statut))
        except: pass
    total=q.count()
    return {"total":total,"page":page,"page_size":page_size,"results":[_sout(s) for s in q.offset((page-1)*page_size).limit(page_size).all()]}

@router.get("/series/{sid}")
def get_serie(sid:int, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    s=db.query(Serie).filter(Serie.id==sid).first()
    if not s: raise HTTPException(404,"Introuvable")
    return _sout(s)

# ── TRANSFERTS ────────────────────────────────────────────────
def _tout(t): return {"id":t.id,"numero":t.numero,"sens":str(t.sens.value if hasattr(t.sens,"value") else t.sens) if t.sens else None,"direction":t.direction,"statut":t.statut,"produit_id":t.produit_id,"lot_id":t.lot_id,"depot_id":t.depot_id,"expediteur_id":t.expediteur_id,"from_user_id":t.from_user_id,"to_user_id":t.to_user_id,"to_client_id":t.to_client_id,"destinataire_commercial_id":t.destinataire_commercial_id,"destinataire_client_id":t.destinataire_client_id,"quantite":t.quantite,"date_transfert":str(t.date_transfert),"notes":t.notes,"series_ids":t.series_ids,"series":t.series}

@router.post("/transferts")
def create_transfert(body:TransfertBody, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    if not _can_trf(u): raise HTTPException(403,"Permission transfert requise")
    direction=str(body.direction); is_comm="entrepot" in direction
    expected=SerieStatut.disponible if is_comm else SerieStatut.transfere
    series=db.query(Serie).filter(Serie.numero.in_(body.series_numeros)).all()
    found={s.numero for s in series}; missing=[n for n in body.series_numeros if n not in found]
    if missing: raise HTTPException(404,f"Séries introuvables: {missing[:5]}")
    bad=[s.numero for s in series if s.statut!=expected]
    if bad: raise HTTPException(400,f"Statut invalide (attendu {expected.value}): {bad[:5]}")
    for s in series:
        s.date_transfert=body.date_transfert
        if is_comm:
            s.statut=SerieStatut.transfere
            if body.to_user_id: s.commercial_id=body.to_user_id
        else:
            s.statut=SerieStatut.injecte; s.date_injection=body.date_transfert
            if body.to_client_id:
                s.pos_client_id=body.to_client_id
                from app.models.client import Client
                pos=db.query(Client).filter(Client.id==body.to_client_id).first()
                if pos: s.destination_injection=pos.nom_pos or pos.nom or f"POS #{pos.id}"
    sens_val=TransfertSens.entrepot_commercial if is_comm else TransfertSens.commercial_pos
    numero=_gen_num(db)
    ids_csv=",".join(str(s.id) for s in series)
    nums_json=json.dumps([s.numero for s in series])
    trf=Transfert(numero=numero,sens=sens_val,direction=direction,statut="confirme",produit_id=body.produit_id,lot_id=body.lot_id,depot_id=body.depot_id,expediteur_id=u.id,from_user_id=u.id,to_user_id=body.to_user_id,to_client_id=body.to_client_id,destinataire_commercial_id=body.to_user_id,destinataire_client_id=body.to_client_id,quantite=len(series),series_ids=ids_csv,series=nums_json,date_transfert=body.date_transfert,notes=body.notes)
    db.add(trf); db.commit(); db.refresh(trf); return _tout(trf)

@router.get("/transferts")
def get_transferts(page:int=Query(1,ge=1),page_size:int=Query(20,ge=1,le=100),direction:Optional[str]=Query(None),produit_id:Optional[int]=Query(None),db:Session=Depends(get_db),u:User=Depends(get_current_user)):
    q=db.query(Transfert)
    if direction: q=q.filter(Transfert.direction==direction)
    if produit_id: q=q.filter(Transfert.produit_id==produit_id)
    if not u.is_admin: q=q.filter((Transfert.from_user_id==u.id)|(Transfert.to_user_id==u.id)|(Transfert.expediteur_id==u.id)|(Transfert.destinataire_commercial_id==u.id))
    total=q.count()
    return {"total":total,"page":page,"page_size":page_size,"results":[_tout(t) for t in q.order_by(Transfert.created_at.desc()).offset((page-1)*page_size).limit(page_size).all()]}

@router.get("/transferts/{tid}")
def get_transfert(tid:int, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    t=db.query(Transfert).filter(Transfert.id==tid).first()
    if not t: raise HTTPException(404,"Introuvable")
    return _tout(t)

@router.get("/transferts/{tid}/bl")
def get_bl(tid:int, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    from app.utils.pdf_bl import generate_bl_pdf
    try:
        pdf=generate_bl_pdf(tid,db)
        t=db.query(Transfert).filter(Transfert.id==tid).first()
        fname=f"BL_{t.numero if t else tid}.pdf"
        return StreamingResponse(io.BytesIO(pdf),media_type="application/pdf",headers={"Content-Disposition":f\'inline; filename="{fname}"\', "Content-Length":str(len(pdf)),"Access-Control-Expose-Headers":"Content-Disposition"})
    except ValueError as e: raise HTTPException(404,str(e))
    except Exception as e:
        import traceback; traceback.print_exc(); raise HTTPException(500,f"Erreur PDF BL: {e}")

@router.get("/commerciaux")
def get_commerciaux(db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    users=db.query(User).filter(((User.is_commercial==True)|(User.is_admin==True))&(User.is_active==True)).all()
    return [{"id":usr.id,"full_name":usr.full_name,"email":usr.email,"is_admin":bool(usr.is_admin),"is_commercial":bool(usr.is_commercial)} for usr in users]
'''

# ════════════════════════════════════════════════════════════════
# BACKEND: routes/invoice.py
# ════════════════════════════════════════════════════════════════
files["backend/app/routes/invoice.py"] = '''
import io
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import Optional
from pydantic import BaseModel, field_validator
from datetime import date

from app.database import get_db
from app.models.invoice import Invoice, InvoiceLigne, Payment, InvoiceStatut, InvoiceType, PaymentMode
from app.models.transaction import TransactionType
from app.utils.auth import get_current_user
from app.utils.numerotation import generer_numero_facture, generer_numero_paiement
from app.utils.transaction_logger import log_transaction
from app.models.user import User

router = APIRouter(prefix="/factures", tags=["Factures"])

class LigneIn(BaseModel):
    designation: str; quantite: float; prix_unitaire: float; produit_id: Optional[int]=None

class InvoiceCreate(BaseModel):
    client_id: int; type: str="facture"
    date_emission: date; date_echeance: Optional[date]=None
    tva_taux: float=19; notes: Optional[str]=""
    lignes: list[LigneIn]

class InvoiceUpdate(BaseModel):
    statut: Optional[str]=None; date_echeance: Optional[date]=None
    notes: Optional[str]=None; tva_taux: Optional[float]=None
    lignes: Optional[list[LigneIn]]=None

class PaymentCreate(BaseModel):
    invoice_id: int; client_id: int; montant: float
    mode: str="especes"; date_paiement: date
    reference: Optional[str]=None; notes: Optional[str]=None

def _calc(lignes, tva_taux):
    st=sum(l.quantite*l.prix_unitaire for l in lignes)
    tva=round(st*tva_taux/100,3); return st,tva,round(st+tva,3)

def _update_statut(inv):
    if inv.total_paye<=0:
        if inv.statut not in [InvoiceStatut.brouillon,InvoiceStatut.annulee]: inv.statut=InvoiceStatut.envoyee
    elif inv.total_paye>=inv.total_ttc: inv.statut=InvoiceStatut.payee
    else: inv.statut=InvoiceStatut.partiellement_payee
    inv.solde_restant=round(inv.total_ttc-inv.total_paye,3)

def _iout(inv,db):
    lignes=db.query(InvoiceLigne).filter(InvoiceLigne.invoice_id==inv.id).all()
    return {"id":inv.id,"numero":inv.numero,"type":str(inv.type.value if hasattr(inv.type,"value") else inv.type),"statut":str(inv.statut.value if hasattr(inv.statut,"value") else inv.statut),"client_id":inv.client_id,"date_emission":str(inv.date_emission),"date_echeance":str(inv.date_echeance) if inv.date_echeance else None,"notes":inv.notes,"sous_total":inv.sous_total,"tva":inv.tva,"tva_taux":inv.tva_taux,"total_ttc":inv.total_ttc,"total_paye":inv.total_paye,"solde_restant":inv.solde_restant,"created_at":str(inv.created_at),"lignes":[{"id":l.id,"designation":l.designation,"quantite":l.quantite,"prix_unitaire":l.prix_unitaire,"total":l.total,"produit_id":l.produit_id} for l in lignes]}

@router.post("/")
def create_invoice(body:InvoiceCreate, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    numero=generer_numero_facture(db,body.type)
    st,tva,ttc=_calc(body.lignes,body.tva_taux)
    inv=Invoice(numero=numero,type=body.type,client_id=body.client_id,date_emission=body.date_emission,date_echeance=body.date_echeance,tva_taux=body.tva_taux,notes=body.notes or "",sous_total=st,tva=tva,total_ttc=ttc,total_paye=0.0,solde_restant=ttc)
    db.add(inv); db.flush()
    for l in body.lignes:
        db.add(InvoiceLigne(invoice_id=inv.id,designation=l.designation,quantite=l.quantite,prix_unitaire=l.prix_unitaire,total=round(l.quantite*l.prix_unitaire,3),produit_id=l.produit_id))
    try: log_transaction(db=db,client_id=body.client_id,type=TransactionType.facture_creee,description=f"Facture créée : {numero} - {ttc} TND",user_id=u.id,reference_id=inv.id,reference_type="invoice",montant=ttc)
    except: pass
    db.commit(); db.refresh(inv); return _iout(inv,db)

@router.get("/")
def get_invoices(page:int=Query(1,ge=1),page_size:int=Query(20,ge=1,le=100),client_id:Optional[int]=Query(None),statut:Optional[str]=Query(None),type:Optional[str]=Query(None),search:Optional[str]=Query(None),db:Session=Depends(get_db),u:User=Depends(get_current_user)):
    q=db.query(Invoice)
    if client_id: q=q.filter(Invoice.client_id==client_id)
    if statut: q=q.filter(Invoice.statut==statut)
    if type: q=q.filter(Invoice.type==type)
    if search: q=q.filter(Invoice.numero.ilike(f"%{search}%"))
    total=q.count()
    return {"total":total,"page":page,"page_size":page_size,"results":[_iout(inv,db) for inv in q.order_by(Invoice.created_at.desc()).offset((page-1)*page_size).limit(page_size).all()]}

@router.get("/paiements/")
def get_payments(page:int=Query(1,ge=1),page_size:int=Query(20,ge=1,le=100),client_id:Optional[int]=Query(None),invoice_id:Optional[int]=Query(None),db:Session=Depends(get_db),u:User=Depends(get_current_user)):
    q=db.query(Payment)
    if client_id:  q=q.filter(Payment.client_id==client_id)
    if invoice_id: q=q.filter(Payment.invoice_id==invoice_id)
    total=q.count()
    def pout(p): return {"id":p.id,"numero":p.numero,"invoice_id":p.invoice_id,"client_id":p.client_id,"montant":p.montant,"mode":str(p.mode.value if hasattr(p.mode,"value") else p.mode),"date_paiement":str(p.date_paiement),"reference":p.reference,"notes":p.notes,"created_at":str(p.created_at)}
    return {"total":total,"page":page,"page_size":page_size,"results":[pout(p) for p in q.order_by(Payment.created_at.desc()).offset((page-1)*page_size).limit(page_size).all()]}

@router.get("/{invoice_id}/pdf")
def get_pdf(invoice_id:int, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    from app.utils.pdf_generator import generate_invoice_pdf
    try:
        pdf=generate_invoice_pdf(invoice_id,db)
        inv=db.query(Invoice).filter(Invoice.id==invoice_id).first()
        fname=f"{inv.numero if inv else invoice_id}.pdf"
        return StreamingResponse(io.BytesIO(pdf),media_type="application/pdf",headers={"Content-Disposition":f\'inline; filename="{fname}"\', "Content-Length":str(len(pdf)),"Access-Control-Expose-Headers":"Content-Disposition"})
    except ValueError as e: raise HTTPException(404,str(e))
    except Exception as e:
        import traceback; traceback.print_exc(); raise HTTPException(500,f"Erreur PDF: {e}")

@router.get("/{invoice_id}")
def get_invoice(invoice_id:int, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    inv=db.query(Invoice).filter(Invoice.id==invoice_id).first()
    if not inv: raise HTTPException(404,"Facture introuvable")
    return _iout(inv,db)

@router.put("/{invoice_id}")
def update_invoice(invoice_id:int, body:InvoiceUpdate, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    inv=db.query(Invoice).filter(Invoice.id==invoice_id).first()
    if not inv: raise HTTPException(404,"Introuvable")
    if inv.statut==InvoiceStatut.annulee: raise HTTPException(400,"Facture annulée")
    if body.statut:
        if body.statut=="annulee":
            try: log_transaction(db=db,client_id=inv.client_id,type=TransactionType.facture_annulee,description=f"Facture annulée : {inv.numero}",user_id=u.id,reference_id=inv.id,reference_type="invoice")
            except: pass
        inv.statut=body.statut
    if body.date_echeance: inv.date_echeance=body.date_echeance
    if body.notes is not None: inv.notes=body.notes
    if body.lignes is not None:
        db.query(InvoiceLigne).filter(InvoiceLigne.invoice_id==invoice_id).delete()
        tva_taux=body.tva_taux or inv.tva_taux; st,tva,ttc=_calc(body.lignes,tva_taux)
        inv.sous_total=st; inv.tva=tva; inv.tva_taux=tva_taux; inv.total_ttc=ttc
        inv.solde_restant=round(ttc-inv.total_paye,3)
        for l in body.lignes:
            db.add(InvoiceLigne(invoice_id=inv.id,designation=l.designation,quantite=l.quantite,prix_unitaire=l.prix_unitaire,total=round(l.quantite*l.prix_unitaire,3),produit_id=l.produit_id))
    db.commit(); db.refresh(inv); return _iout(inv,db)

@router.delete("/{invoice_id}")
def delete_invoice(invoice_id:int, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    inv=db.query(Invoice).filter(Invoice.id==invoice_id).first()
    if not inv: raise HTTPException(404,"Introuvable")
    db.delete(inv); db.commit(); return {"message":"Supprimée"}

@router.post("/paiements/")
def create_payment(body:PaymentCreate, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    inv=db.query(Invoice).filter(Invoice.id==body.invoice_id).first()
    if not inv: raise HTTPException(404,"Facture introuvable")
    if inv.statut==InvoiceStatut.annulee: raise HTTPException(400,"Facture annulée")
    if inv.statut==InvoiceStatut.payee: raise HTTPException(400,"Déjà payée")
    numero=generer_numero_paiement(db)
    pay=Payment(numero=numero,invoice_id=body.invoice_id,client_id=body.client_id,montant=body.montant,mode=body.mode,date_paiement=body.date_paiement,reference=body.reference,notes=body.notes)
    db.add(pay); inv.total_paye=round(inv.total_paye+body.montant,3); _update_statut(inv)
    try: log_transaction(db=db,client_id=body.client_id,type=TransactionType.paiement_recu,description=f"Paiement reçu : {numero} - {body.montant} TND",user_id=u.id,reference_id=inv.id,reference_type="invoice",montant=body.montant)
    except: pass
    db.commit(); db.refresh(pay)
    return {"id":pay.id,"numero":pay.numero,"invoice_id":pay.invoice_id,"client_id":pay.client_id,"montant":pay.montant,"mode":str(pay.mode.value if hasattr(pay.mode,"value") else pay.mode),"date_paiement":str(pay.date_paiement),"reference":pay.reference,"notes":pay.notes}

@router.delete("/paiements/{pid}")
def delete_payment(pid:int, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    pay=db.query(Payment).filter(Payment.id==pid).first()
    if not pay: raise HTTPException(404,"Introuvable")
    inv=db.query(Invoice).filter(Invoice.id==pay.invoice_id).first()
    if inv:
        inv.total_paye=round(inv.total_paye-pay.montant,3); _update_statut(inv)
        try: log_transaction(db=db,client_id=pay.client_id,type=TransactionType.paiement_supprime,description=f"Paiement supprimé : {pay.numero}",user_id=u.id,reference_id=inv.id,reference_type="invoice",montant=pay.montant)
        except: pass
    db.delete(pay); db.commit(); return {"message":"Supprimé"}
'''

# ════════════════════════════════════════════════════════════════
# FRONTEND: components/layout/Sidebar.jsx  (collapsible)
# ════════════════════════════════════════════════════════════════
files["frontend/src/components/layout/Sidebar.jsx"] = r"""
import { useState, useEffect } from "react"
import { NavLink, useNavigate, useLocation } from "react-router-dom"
import useAuthStore from "../../store/authStore"

const _ev = {}
export const sidebarEvents = {
  on:   (e,cb) => { if(!_ev[e])_ev[e]=[]; _ev[e].push(cb) },
  off:  (e,cb) => { if(_ev[e])_ev[e]=_ev[e].filter(f=>f!==cb) },
  emit: (e)    => { if(_ev[e])_ev[e].forEach(cb=>cb()) },
}

const NAV = [
  { section:null, items:[{ to:"/", exact:true, icon:"📊", label:"Dashboard" }] },
  { section:"Clients", items:[
    { to:"/clients", icon:"👥", label:"Clients" },
    { action:"new-client", path:"/clients", icon:"➕", label:"Nouveau client", sub:true },
  ]},
  { section:"Inventaire", items:[
    { to:"/inventaire", icon:"📦", label:"Stock & Séries" },
    { action:"new-produit", path:"/inventaire", icon:"➕", label:"Nouveau produit", sub:true },
    { action:"new-lot",     path:"/inventaire", icon:"📋", label:"Nouveau lot",     sub:true },
  ]},
  { section:"Commercial", items:[
    { to:"/factures", icon:"🧾", label:"Factures & Devis" },
    { action:"new-facture", path:"/factures", icon:"➕", label:"Nouvelle facture", sub:true },
    { action:"new-devis",   path:"/factures", icon:"📄", label:"Nouveau devis",    sub:true },
  ]},
  { section:"Support", items:[
    { to:"/tickets", icon:"🎫", label:"Tickets" },
    { action:"new-ticket", path:"/tickets", icon:"➕", label:"Nouveau ticket", sub:true },
  ]},
  { section:"Archives", items:[
    { to:"/documents",    icon:"📁", label:"Documents" },
    { to:"/transactions", icon:"📋", label:"Transactions" },
  ]},
]
const ADMIN_NAV = [
  { to:"/settings", icon:"⚙️",  label:"Paramètres",    ac:"text-orange-600 bg-orange-50 dark:bg-orange-900/20" },
  { to:"/admin",    icon:"🛡️", label:"Administration", ac:"text-purple-600 bg-purple-50 dark:bg-purple-900/20" },
]

export default function Sidebar({ collapsed, onToggle, onClose }) {
  const { user, logout } = useAuthStore()
  const navigate  = useNavigate()
  const location  = useLocation()
  const isAdmin   = user?.is_admin

  useEffect(()=>{ localStorage.setItem("sidebar_collapsed", collapsed?"1":"0") },[collapsed])

  const go = (action, path) => { onClose?.(); navigate(path); setTimeout(()=>sidebarEvents.emit(action),220) }

  const lc = (active, sub=false) => [
    "flex items-center gap-3 rounded-xl text-sm font-medium transition-all",
    collapsed ? "justify-center px-2 py-2.5" : sub ? "px-3 py-2 ml-3" : "px-3 py-2.5",
    active
      ? "bg-blue-50 dark:bg-blue-900/20 text-blue-700 dark:text-blue-400 font-semibold shadow-sm"
      : sub
        ? "text-gray-400 dark:text-gray-500 hover:bg-gray-100 dark:hover:bg-gray-800 hover:text-gray-600"
        : "text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800 hover:text-gray-800 dark:hover:text-gray-200",
  ].join(" ")

  const bc = (sub=false) => [
    "w-full flex items-center gap-3 rounded-xl text-sm font-medium transition-all text-gray-400 dark:text-gray-500 hover:bg-gray-100 dark:hover:bg-gray-800 hover:text-gray-600 dark:hover:text-gray-300",
    collapsed?"justify-center px-2 py-2.5":sub?"px-3 py-2 ml-3":"px-3 py-2.5",
  ].join(" ")

  return (
    <div className={["flex flex-col h-full bg-white dark:bg-gray-900 border-r border-gray-200 dark:border-gray-800 transition-all duration-300 overflow-hidden", collapsed?"w-[64px]":"w-[240px]"].join(" ")}>

      {/* Logo + toggle */}
      <div className="flex items-center justify-between px-3 py-3 border-b border-gray-200 dark:border-gray-800 min-h-[56px]">
        {!collapsed && (
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 bg-gradient-to-br from-blue-600 to-blue-800 rounded-xl flex items-center justify-center text-white font-bold text-xs shadow">ST</div>
            <div><p className="font-bold text-gray-900 dark:text-white text-sm">STCRM</p><p className="text-[10px] text-gray-400">v7.4 Pro</p></div>
          </div>
        )}
        {collapsed && <div className="w-8 h-8 bg-gradient-to-br from-blue-600 to-blue-800 rounded-xl flex items-center justify-center text-white font-bold text-xs shadow mx-auto">ST</div>}
        <button onClick={onToggle} className={["flex items-center justify-center w-7 h-7 rounded-lg text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800 hover:text-gray-600 transition-colors flex-shrink-0", collapsed?"mx-auto mt-1":""].join(" ")} title={collapsed?"Agrandir":"Réduire"}>
          <svg className={`w-4 h-4 transition-transform duration-300 ${collapsed?"rotate-180":""}`} fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M11 19l-7-7 7-7m8 14l-7-7 7-7" />
          </svg>
        </button>
      </div>

      {/* Nav */}
      <nav className="flex-1 overflow-y-auto overflow-x-hidden px-2 py-2 space-y-0.5">
        {NAV.map((group,gi)=>(
          <div key={gi}>
            {group.section && !collapsed && <p className="px-3 pt-3 pb-1 text-[10px] font-bold text-gray-400 uppercase tracking-widest">{group.section}</p>}
            {group.section && collapsed  && <div className="pt-2 pb-1 border-t border-gray-100 dark:border-gray-800 mx-2 mt-1"/>}
            {group.items.map((item,ii)=>{
              if(item.to){
                const active = item.exact ? location.pathname===item.to : location.pathname.startsWith(item.to)
                return <NavLink key={ii} to={item.to} end={item.exact} onClick={onClose} className={lc(active,item.sub)} title={collapsed?item.label:undefined}><span className="text-base flex-shrink-0">{item.icon}</span>{!collapsed&&<span className="truncate">{item.label}</span>}</NavLink>
              }
              return <button key={ii} className={bc(item.sub)} onClick={()=>go(item.action,item.path)} title={collapsed?item.label:undefined}><span className="text-base flex-shrink-0">{item.icon}</span>{!collapsed&&<span className="truncate">{item.label}</span>}</button>
            })}
          </div>
        ))}
        {isAdmin&&(
          <div>
            {!collapsed&&<p className="px-3 pt-3 pb-1 text-[10px] font-bold text-gray-400 uppercase tracking-widest border-t border-gray-100 dark:border-gray-800 mt-2">Administration</p>}
            {collapsed&&<div className="pt-2 pb-1 border-t border-gray-100 dark:border-gray-800 mx-2 mt-1"/>}
            {ADMIN_NAV.map((item,i)=>{
              const active=location.pathname.startsWith(item.to)
              return <NavLink key={i} to={item.to} onClick={onClose} title={collapsed?item.label:undefined} className={["flex items-center gap-3 rounded-xl text-sm font-medium transition-all",collapsed?"justify-center px-2 py-2.5":"px-3 py-2.5",active?item.ac:"text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800"].join(" ")}><span className="text-base flex-shrink-0">{item.icon}</span>{!collapsed&&<span className="truncate">{item.label}</span>}</NavLink>
            })}
          </div>
        )}
      </nav>

      {/* User */}
      <div className="px-2 py-2.5 border-t border-gray-200 dark:border-gray-800">
        {collapsed?(
          <div className="flex flex-col items-center gap-1.5">
            <div className={`w-8 h-8 rounded-lg flex items-center justify-center text-white text-xs font-bold ${user?.is_admin?"bg-purple-600":user?.is_commercial?"bg-blue-600":"bg-gray-500"}`}>{user?.full_name?.charAt(0)?.toUpperCase()||"U"}</div>
            <button onClick={()=>{logout();onClose?.()}} title="Déconnexion" className="p-1 text-gray-400 hover:text-red-500 hover:bg-red-50 dark:hover:bg-red-900/20 rounded-lg transition-colors">
              <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1"/></svg>
            </button>
          </div>
        ):(
          <div className="flex items-center gap-2.5 px-1">
            <div className={`w-8 h-8 rounded-lg flex items-center justify-center text-white text-xs font-bold flex-shrink-0 ${user?.is_admin?"bg-purple-600":user?.is_commercial?"bg-blue-600":"bg-gray-500"}`}>{user?.full_name?.charAt(0)?.toUpperCase()||"U"}</div>
            <div className="flex-1 min-w-0">
              <p className="text-xs font-semibold text-gray-900 dark:text-white truncate">{user?.full_name}</p>
              <p className="text-[10px] text-gray-400">{user?.is_admin?"Admin":user?.is_commercial?"Commercial":"Utilisateur"}</p>
            </div>
            <button onClick={()=>{logout();onClose?.()}} title="Déconnexion" className="p-1.5 text-gray-400 hover:text-red-500 hover:bg-red-50 dark:hover:bg-red-900/20 rounded-lg transition-colors flex-shrink-0">
              <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1"/></svg>
            </button>
          </div>
        )}
      </div>
    </div>
  )
}
"""

# ════════════════════════════════════════════════════════════════
# FRONTEND: components/layout/Layout.jsx
# ════════════════════════════════════════════════════════════════
files["frontend/src/components/layout/Layout.jsx"] = r"""
import { useState, useEffect } from "react"
import { Outlet } from "react-router-dom"
import Sidebar from "./Sidebar"
import Header from "./Header"

export default function Layout() {
  const [mobileOpen, setMobileOpen] = useState(false)
  const [collapsed,  setCollapsed]  = useState(() => localStorage.getItem("sidebar_collapsed")==="1")

  useEffect(()=>{
    const h = () => { if(window.innerWidth>=1024) setMobileOpen(false) }
    window.addEventListener("resize",h); return ()=>window.removeEventListener("resize",h)
  },[])

  return (
    <div className="flex h-screen bg-gray-50 dark:bg-gray-950 overflow-hidden">
      {/* Mobile overlay */}
      {mobileOpen && <div className="fixed inset-0 z-30 bg-black/40 lg:hidden" onClick={()=>setMobileOpen(false)}/>}

      {/* Desktop sidebar */}
      <div className="hidden lg:flex flex-shrink-0 z-20">
        <Sidebar collapsed={collapsed} onToggle={()=>setCollapsed(c=>!c)} onClose={()=>{}}/>
      </div>

      {/* Mobile sidebar drawer */}
      <div className={["fixed inset-y-0 left-0 z-40 lg:hidden transition-transform duration-300",mobileOpen?"translate-x-0":"-translate-x-full"].join(" ")}>
        <div className="w-60 h-full">
          <Sidebar collapsed={false} onToggle={()=>{}} onClose={()=>setMobileOpen(false)}/>
        </div>
      </div>

      {/* Main */}
      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        <Header onMenuClick={()=>setMobileOpen(o=>!o)} sidebarCollapsed={collapsed}/>
        <main className="flex-1 overflow-auto p-4 lg:p-6"><Outlet/></main>
      </div>
    </div>
  )
}
"""

# ════════════════════════════════════════════════════════════════
# FRONTEND: pages/invoices/InvoicesList.jsx
# ════════════════════════════════════════════════════════════════
files["frontend/src/pages/invoices/InvoicesList.jsx"] = r"""
import { useEffect, useState, useCallback } from "react"
import { useNavigate } from "react-router-dom"
import API from "../../api"
import SearchBar from "../../components/ui/SearchBar"
import Pagination from "../../components/ui/Pagination"
import Modal from "../../components/ui/Modal"
import { formatDate, formatMoney } from "../../utils/helpers"
import { sidebarEvents } from "../../components/layout/Sidebar"

const TODAY = new Date().toISOString().split("T")[0]
const EMPTY = { client_id:"", type:"facture", date_emission:TODAY, date_echeance:"", tva_taux:19, notes:"", lignes:[{designation:"",quantite:1,prix_unitaire:0,produit_id:null}] }
const ST = { payee:{cls:"bg-green-100 text-green-700",lbl:"Payée"}, partiellement_payee:{cls:"bg-yellow-100 text-yellow-700",lbl:"Part. payée"}, envoyee:{cls:"bg-blue-100 text-blue-700",lbl:"Envoyée"}, brouillon:{cls:"bg-gray-100 text-gray-600",lbl:"Brouillon"}, annulee:{cls:"bg-red-100 text-red-700",lbl:"Annulée"} }

export default function InvoicesList() {
  const nav = useNavigate()
  const [invoices,setInvoices]=useState([]); const [clients,setClients]=useState([]); const [produits,setProduits]=useState([])
  const [total,setTotal]=useState(0); const [page,setPage]=useState(1); const [search,setSearch]=useState("")
  const [typeF,setTypeF]=useState(""); const [statF,setStatF]=useState(""); const [loading,setLoading]=useState(true)
  const [open,setOpen]=useState(false); const [saving,setSaving]=useState(false); const [form,setForm]=useState(EMPTY); const [cSearch,setCSearch]=useState("")

  const fetchInvoices = useCallback(async()=>{
    setLoading(true)
    try {
      const p={page,page_size:20}; if(search)p.search=search; if(typeF)p.type=typeF; if(statF)p.statut=statF
      const {data}=await API.get("/factures/",{params:p}); setInvoices(data.results||[]); setTotal(data.total||0)
    } finally{ setLoading(false) }
  },[page,search,typeF,statF])

  useEffect(()=>{fetchInvoices()},[fetchInvoices])
  useEffect(()=>{setPage(1)},[search,typeF,statF])

  useEffect(()=>{
    // Charger TOUS clients sans filtre de type
    API.get("/clients/",{params:{page_size:500}}).then(({data})=>{ console.log("Clients:",data.results?.length); setClients(data.results||[]) }).catch(console.error)
    API.get("/inventaire/produits",{params:{page_size:500}}).then(({data})=>setProduits(data.results||[])).catch(console.error)
  },[])

  useEffect(()=>{
    const onF=()=>{setForm({...EMPTY,type:"facture"});setCSearch("");setOpen(true)}
    const onD=()=>{setForm({...EMPTY,type:"devis"});setCSearch("");setOpen(true)}
    sidebarEvents.on("new-facture",onF); sidebarEvents.on("new-devis",onD)
    return ()=>{ sidebarEvents.off("new-facture",onF); sidebarEvents.off("new-devis",onD) }
  },[])

  const cName = id => {
    const c=clients.find(c=>c.id===parseInt(id)); if(!c) return `#${id}`
    return c.type==="pos"?(c.nom_pos||c.code_pos||`POS #${c.id}`):`${c.prenom||""} ${c.nom||""}`.trim()||`Client #${c.id}`
  }
  const filtC = clients.filter(c=>{
    if(!cSearch.trim()) return true
    const n=c.type==="pos"?(c.nom_pos||c.code_pos||""):`${c.prenom||""} ${c.nom||""}`.trim()
    const q=cSearch.toLowerCase()
    return n.toLowerCase().includes(q)||(c.telephone||"").includes(q)||(c.code_pos||"").toLowerCase().includes(q)
  })

  const addL=()=>setForm(f=>({...f,lignes:[...f.lignes,{designation:"",quantite:1,prix_unitaire:0,produit_id:null}]}))
  const delL=i=>setForm(f=>({...f,lignes:f.lignes.filter((_,idx)=>idx!==i)}))
  const updL=(i,k,v)=>{const l=[...form.lignes];l[i]={...l[i],[k]:v};setForm(f=>({...f,lignes:l}))}
  const selP=(i,pid)=>{
    const p=produits.find(p=>p.id===parseInt(pid)); const l=[...form.lignes]
    if(!p){l[i]={...l[i],produit_id:null};setForm(f=>({...f,lignes:l}));return}
    const prix=parseFloat(p.prix_vente||p.prix_unitaire||0)
    l[i]={...l[i],produit_id:p.id,designation:p.nom+(p.reference?` (${p.reference})`:""),prix_unitaire:prix}
    setForm(f=>({...f,lignes:l}))
  }

  const st=form.lignes.reduce((s,l)=>s+(parseFloat(l.quantite)||0)*(parseFloat(l.prix_unitaire)||0),0)
  const tva=st*(parseFloat(form.tva_taux)||0)/100; const ttc=st+tva

  const save=async()=>{
    if(!form.client_id){alert("Sélectionnez un client");return}
    if(!form.date_emission){alert("Date requise");return}
    if(!form.lignes.length){alert("Ajoutez au moins une ligne");return}
    const empty=form.lignes.filter(l=>!l.designation.trim())
    if(empty.length){alert("Toutes les lignes doivent avoir une désignation");return}
    setSaving(true)
    try{
      await API.post("/factures/",{client_id:parseInt(form.client_id),type:form.type,date_emission:form.date_emission,date_echeance:form.date_echeance||null,tva_taux:parseFloat(form.tva_taux)||19,notes:form.notes||"",lignes:form.lignes.map(l=>({designation:l.designation.trim()||"Article",quantite:parseFloat(l.quantite)||1,prix_unitaire:parseFloat(l.prix_unitaire)||0,produit_id:l.produit_id||null}))})
      setOpen(false); setForm(EMPTY); fetchInvoices()
    }catch(e){alert(e.response?.data?.detail||"Erreur")}
    finally{setSaving(false)}
  }

  const openPDF=async(id,num)=>{
    try{
      const res=await fetch(`http://127.0.0.1:8800/factures/${id}/pdf`,{headers:{Authorization:`Bearer ${localStorage.getItem("token")}`}})
      if(!res.ok)throw new Error(`HTTP ${res.status}`)
      const blob=await res.blob(); if(blob.size<200)throw new Error("PDF vide")
      window.open(URL.createObjectURL(blob),"_blank")
    }catch(e){alert("Erreur PDF: "+e.message)}
  }

  return(
    <div className="space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div><h1 className="text-2xl font-bold text-gray-900 dark:text-white">Factures & Devis</h1><p className="text-gray-500 text-sm mt-0.5">{total} document(s)</p></div>
        <div className="flex gap-2">
          <button onClick={()=>{setForm({...EMPTY,type:"devis"});setCSearch("");setOpen(true)}} className="btn-secondary">+ Devis</button>
          <button onClick={()=>{setForm({...EMPTY,type:"facture"});setCSearch("");setOpen(true)}} className="btn-primary">+ Facture</button>
        </div>
      </div>

      <div className="flex flex-col sm:flex-row gap-3">
        <div className="flex-1"><SearchBar value={search} onChange={setSearch} placeholder="Rechercher..."/></div>
        <select value={typeF} onChange={e=>setTypeF(e.target.value)} className="input w-auto min-w-[140px]">
          <option value="">Tous types</option><option value="facture">Facture</option><option value="devis">Devis</option>
        </select>
        <select value={statF} onChange={e=>setStatF(e.target.value)} className="input w-auto min-w-[160px]">
          <option value="">Tous statuts</option>
          {Object.entries(ST).map(([k,v])=><option key={k} value={k}>{v.lbl}</option>)}
        </select>
      </div>

      <div className="card p-0 overflow-hidden">
        <table className="table"><thead><tr><th>Numéro</th><th>Type</th><th>Client</th><th>Date</th><th>Total TTC</th><th>Statut</th><th></th></tr></thead>
          <tbody>
            {loading?<tr><td colSpan={7} className="py-16 text-center"><div className="flex justify-center"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"/></div></td></tr>
            :invoices.length===0?<tr><td colSpan={7} className="py-16 text-center text-gray-400"><span className="text-4xl block mb-2">🧾</span>Aucune facture</td></tr>
            :invoices.map(inv=>{
              const s=ST[inv.statut]||{cls:"bg-gray-100 text-gray-600",lbl:inv.statut}
              return(
                <tr key={inv.id} onClick={()=>nav("/factures/"+inv.id)} className="cursor-pointer">
                  <td className="font-mono font-semibold text-blue-600">{inv.numero}</td>
                  <td><span className={`text-xs px-2 py-1 rounded-lg font-medium ${inv.type==="devis"?"bg-purple-100 text-purple-700":"bg-blue-100 text-blue-700"}`}>{inv.type}</span></td>
                  <td className="text-gray-700 dark:text-gray-300">{cName(inv.client_id)}</td>
                  <td className="text-gray-500 text-sm">{formatDate(inv.date_emission)}</td>
                  <td className="font-bold">{formatMoney(inv.total_ttc)}</td>
                  <td><span className={`text-xs px-2 py-1 rounded-lg font-medium ${s.cls}`}>{s.lbl}</span></td>
                  <td onClick={e=>e.stopPropagation()}>
                    <button onClick={()=>openPDF(inv.id,inv.numero)} className="btn-secondary px-2.5 py-1.5 text-xs">📄 PDF</button>
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
        <div className="px-6 py-4 border-t border-gray-100 dark:border-gray-800"><Pagination page={page} pageSize={20} total={total} onPageChange={setPage}/></div>
      </div>

      <Modal isOpen={open} onClose={()=>setOpen(false)} title={`Nouveau ${form.type==="devis"?"Devis":"Facture"}`} size="xl">
        <div className="space-y-5">
          {/* Client */}
          <div>
            <label className="label">Client * <span className="text-gray-400 font-normal text-xs">({clients.length} disponibles)</span></label>
            <div className="flex gap-2 mb-2">
              <input className="input flex-1" placeholder="Chercher par nom, tél, code POS..." value={cSearch} onChange={e=>setCSearch(e.target.value)} autoComplete="off"/>
              {cSearch&&<button onClick={()=>setCSearch("")} className="btn-secondary px-3">✕</button>}
            </div>
            <select className="input" value={form.client_id} onChange={e=>setForm({...form,client_id:e.target.value})} size={Math.min(7,filtC.length+1)}>
              <option value="">— Sélectionner un client —</option>
              {filtC.map(c=>{
                const n=c.type==="pos"?(c.nom_pos||c.code_pos||`POS #${c.id}`):`${c.prenom||""} ${c.nom||""}`.trim()||`Client #${c.id}`
                const s=c.type==="pos"?(c.code_pos||"POS"):(c.telephone||c.email||"Particulier")
                return<option key={c.id} value={c.id}>{c.type==="pos"?"🏪":"👤"} {n} — {s}</option>
              })}
            </select>
            {form.client_id&&<p className="mt-1 text-xs text-green-600 font-medium">✓ {cName(parseInt(form.client_id))}</p>}
          </div>

          {/* Méta */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <div><label className="label">Type</label><select className="input" value={form.type} onChange={e=>setForm({...form,type:e.target.value})}><option value="facture">Facture</option><option value="devis">Devis</option></select></div>
            <div><label className="label">Date *</label><input className="input" type="date" value={form.date_emission} onChange={e=>setForm({...form,date_emission:e.target.value})}/></div>
            <div><label className="label">Échéance</label><input className="input" type="date" value={form.date_echeance} onChange={e=>setForm({...form,date_echeance:e.target.value})}/></div>
            <div><label className="label">TVA (%)</label><input className="input" type="number" min="0" value={form.tva_taux} onChange={e=>setForm({...form,tva_taux:e.target.value})}/></div>
          </div>

          {/* Lignes */}
          <div>
            <div className="flex items-center justify-between mb-2">
              <label className="label mb-0 font-semibold">Lignes</label>
              <button onClick={addL} className="btn-secondary text-xs px-3 py-1.5">+ Ajouter</button>
            </div>
            <div className="space-y-2">
              {form.lignes.map((l,i)=>(
                <div key={i} className="grid grid-cols-12 gap-2 items-end p-3 bg-gray-50 dark:bg-gray-800/50 rounded-xl border border-gray-100 dark:border-gray-700">
                  <div className="col-span-3"><label className="text-[10px] text-gray-400 uppercase font-medium">Produit</label>
                    <select className="input text-xs py-1.5" value={l.produit_id||""} onChange={e=>selP(i,e.target.value)}>
                      <option value="">Aucun (libre)</option>
                      {produits.map(p=><option key={p.id} value={p.id}>{p.nom}{p.reference?` [${p.reference}]`:""}{(p.prix_vente||p.prix_unitaire)?` — ${formatMoney(parseFloat(p.prix_vente||p.prix_unitaire||0))}`:""}</option>)}
                    </select>
                  </div>
                  <div className="col-span-4"><label className="text-[10px] text-gray-400 uppercase font-medium">Désignation *</label>
                    <input className="input text-sm py-1.5" placeholder="Description..." value={l.designation} onChange={e=>updL(i,"designation",e.target.value)}/>
                  </div>
                  <div className="col-span-1"><label className="text-[10px] text-gray-400 uppercase font-medium">Qté</label>
                    <input className="input text-sm py-1.5 text-center" type="number" min="0.001" step="any" value={l.quantite} onChange={e=>updL(i,"quantite",e.target.value)}/>
                  </div>
                  <div className="col-span-2"><label className="text-[10px] text-gray-400 uppercase font-medium">Prix HT</label>
                    <input className="input text-sm py-1.5" type="number" min="0" step="any" value={l.prix_unitaire} onChange={e=>updL(i,"prix_unitaire",e.target.value)}/>
                  </div>
                  <div className="col-span-2 text-right">
                    <label className="text-[10px] text-gray-400 uppercase font-medium block">Total HT</label>
                    <span className="text-sm font-bold text-blue-600 block mt-1.5">{formatMoney((parseFloat(l.quantite)||0)*(parseFloat(l.prix_unitaire)||0))}</span>
                    {form.lignes.length>1&&<button onClick={()=>delL(i)} className="text-red-400 text-xs mt-0.5">✕ Retirer</button>}
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Totaux */}
          <div className="flex justify-end">
            <div className="min-w-[220px] p-4 bg-gray-50 dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 space-y-1.5">
              <div className="flex justify-between gap-8 text-sm"><span className="text-gray-500">Sous-total HT</span><span>{formatMoney(st)}</span></div>
              <div className="flex justify-between gap-8 text-sm"><span className="text-gray-500">TVA ({form.tva_taux}%)</span><span>{formatMoney(tva)}</span></div>
              <div className="flex justify-between gap-8 text-base font-bold text-blue-600 border-t border-gray-200 dark:border-gray-700 pt-1.5"><span>Total TTC</span><span>{formatMoney(ttc)}</span></div>
            </div>
          </div>

          <div><label className="label">Notes</label><textarea className="input" rows={2} value={form.notes} onChange={e=>setForm({...form,notes:e.target.value})} placeholder="Notes, conditions..."/></div>

          <div className="flex justify-end gap-3 pt-2 border-t border-gray-100 dark:border-gray-800">
            <button onClick={()=>setOpen(false)} className="btn-secondary">Annuler</button>
            <button onClick={save} disabled={saving||!form.client_id||!form.date_emission} className="btn-primary min-w-[180px]">
              {saving?"Enregistrement...":form.type==="devis"?"Créer le devis":"Créer la facture"}
            </button>
          </div>
        </div>
      </Modal>
    </div>
  )
}
"""

# ════════════════════════════════════════════════════════════════
# WRITER
# ════════════════════════════════════════════════════════════════
def write():
    ok = fail = 0
    for rel_path, content in files.items():
        full = os.path.join(BASE, rel_path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        try:
            with open(full, "w", encoding="utf-8") as f:
                f.write(content.lstrip("\n"))
            print(f"  ✓  {rel_path}")
            ok += 1
        except Exception as e:
            print(f"  ✗  {rel_path}  →  {e}")
            fail += 1
    print()
    print(f"{'='*60}")
    print(f"  {ok} fichiers écrits,  {fail} erreurs")
    print(f"{'='*60}")
    print()
    print("ÉTAPES SUIVANTES:")
    print("  1. Exécuter fix_migration.sql dans Adminer (stcrm2)")
    print("  2. cd backend && pip install reportlab pillow")
    print("  3. python -m uvicorn main:app --reload --port 8800")
    print("  4. npm run dev")

if __name__ == "__main__":
    write()
