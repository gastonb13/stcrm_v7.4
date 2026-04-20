import os

base_back = "backend"
base_front = "frontend/src"

backend_files = {}
frontend_files = {}

# ============================================================
# SQL FIX
# ============================================================

sql = """
-- Fix series sans depot_id: les lier au depot 1 (entrepot principal)
UPDATE series SET depot_id = 1 WHERE depot_id IS NULL;

-- Fix lots sans depot_id
UPDATE lots SET depot_id = 1 WHERE depot_id IS NULL;

-- Assurer depot 1 existe
INSERT IGNORE INTO depots (id, nom, adresse, responsable, actif) 
VALUES (1, 'Entrepot Principal', 'Siege social', 'Admin', 1);

-- Table settings si pas encore creee
CREATE TABLE IF NOT EXISTS company_settings (
    id INT AUTO_INCREMENT PRIMARY KEY,
    company_name VARCHAR(200) DEFAULT 'Mon Entreprise',
    company_address TEXT DEFAULT NULL,
    company_phone VARCHAR(50) DEFAULT NULL,
    company_email VARCHAR(100) DEFAULT NULL,
    company_website VARCHAR(100) DEFAULT NULL,
    company_logo_path VARCHAR(500) DEFAULT NULL,
    tax_number VARCHAR(100) DEFAULT NULL,
    rne VARCHAR(100) DEFAULT NULL,
    bank_name VARCHAR(100) DEFAULT NULL,
    bank_rib VARCHAR(100) DEFAULT NULL,
    bank_iban VARCHAR(100) DEFAULT NULL,
    invoice_footer TEXT DEFAULT NULL,
    invoice_prefix VARCHAR(20) DEFAULT 'FAC',
    devis_prefix VARCHAR(20) DEFAULT 'DEV',
    currency VARCHAR(10) DEFAULT 'TND',
    transfert_footer TEXT DEFAULT NULL,
    show_prices_on_bl TINYINT(1) DEFAULT 0,
    require_depot_on_lot TINYINT(1) DEFAULT 1,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

INSERT IGNORE INTO company_settings (id, company_name, currency) VALUES (1, 'Mon Entreprise', 'TND');

-- Ajouter colonnes manquantes si besoin
ALTER TABLE company_settings ADD COLUMN IF NOT EXISTS transfert_footer TEXT DEFAULT NULL;
ALTER TABLE company_settings ADD COLUMN IF NOT EXISTS show_prices_on_bl TINYINT(1) DEFAULT 0;
ALTER TABLE company_settings ADD COLUMN IF NOT EXISTS require_depot_on_lot TINYINT(1) DEFAULT 1;
"""

with open(os.path.join(base_back, "fix_migrate.sql"), "w", encoding="utf-8") as f:
    f.write(sql)
print("✅ fix_migrate.sql created — execute it in Adminer first!")

# ============================================================
# BACKEND: pdf_generator for BL
# ============================================================

backend_files["app/utils/pdf_bl.py"] = '''
import io
import os
import qrcode
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.platypus import Image as RLImage
from reportlab.lib.enums import TA_RIGHT, TA_CENTER, TA_LEFT
from sqlalchemy.orm import Session

PRIMARY = colors.HexColor("#0284c7")
DARK = colors.HexColor("#1e293b")
GRAY = colors.HexColor("#64748b")
LIGHT = colors.HexColor("#f8fafc")
BORDER = colors.HexColor("#e2e8f0")
SUCCESS = colors.HexColor("#16a34a")
WARNING = colors.HexColor("#d97706")
PURPLE = colors.HexColor("#7c3aed")
ORANGE = colors.HexColor("#ea580c")


def generate_bl_pdf(transfert_id: int, db: Session) -> bytes:
    from app.models.inventory import Transfert, Serie, Depot, Produit, Lot
    from app.models.user import User
    from app.models.client import Client
    from app.models.settings import CompanySettings

    transfert = db.query(Transfert).filter(Transfert.id == transfert_id).first()
    if not transfert:
        raise ValueError("Transfert introuvable")

    company = db.query(CompanySettings).first()
    if not company:
        from app.models.settings import CompanySettings as CS
        company = CS(company_name="Mon Entreprise", currency="TND")

    show_prices = getattr(company, "show_prices_on_bl", False)

    produit = db.query(Produit).filter(Produit.id == transfert.produit_id).first()
    lot = db.query(Lot).filter(Lot.id == transfert.lot_id).first() if transfert.lot_id else None
    depot = db.query(Depot).filter(Depot.id == transfert.depot_id).first() if transfert.depot_id else None
    from_user = db.query(User).filter(User.id == transfert.from_user_id).first() if transfert.from_user_id else None
    to_user = db.query(User).filter(User.id == transfert.to_user_id).first() if transfert.to_user_id else None
    to_client = db.query(Client).filter(Client.id == transfert.to_client_id).first() if transfert.to_client_id else None

    series_ids = []
    if transfert.series_ids:
        try:
            series_ids = [int(x.strip()) for x in transfert.series_ids.split(",") if x.strip()]
        except:
            pass
    series = db.query(Serie).filter(Serie.id.in_(series_ids)).all() if series_ids else []

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=15*mm, leftMargin=15*mm, topMargin=15*mm, bottomMargin=15*mm)

    story = []

    def P(text, size=9, bold=False, color=DARK, align=TA_LEFT):
        weight = "Helvetica-Bold" if bold else "Helvetica"
        return Paragraph(text or "", ParagraphStyle("p", fontName=weight, fontSize=size, textColor=color, alignment=align, leading=size*1.4))

    # ── HEADER ──────────────────────────────────────────────
    direction_label = "Entrepot → Commercial" if transfert.direction.value == "entrepot_to_commercial" else "Commercial → POS"
    direction_color = PURPLE if transfert.direction.value == "entrepot_to_commercial" else ORANGE

    header_data = [[
        P(company.company_name, size=16, bold=True, color=PRIMARY),
        P(f"BON DE LIVRAISON\n{transfert.numero}", size=14, bold=True, color=direction_color, align=TA_RIGHT),
    ]]
    ht = Table(header_data, colWidths=[95*mm, 90*mm])
    ht.setStyle(TableStyle([("VALIGN", (0,0),(-1,-1),"MIDDLE"), ("ALIGN",(1,0),(1,0),"RIGHT")]))
    story.append(ht)
    story.append(Spacer(1, 3*mm))

    if company.company_address or company.company_phone or company.company_email:
        info = []
        if company.company_address: info.append(company.company_address)
        if company.company_phone: info.append(f"Tel: {company.company_phone}")
        if company.company_email: info.append(f"Email: {company.company_email}")
        if company.tax_number: info.append(f"MF: {company.tax_number}")
        story.append(P(" | ".join(info), size=8, color=GRAY))
        story.append(Spacer(1, 2*mm))

    story.append(HRFlowable(width="100%", thickness=2, color=direction_color))
    story.append(Spacer(1, 4*mm))

    # ── INFO SECTION ────────────────────────────────────────
    def info_box(title, lines, color):
        data = [[P(title, bold=True, size=9, color=color)]]
        for line in lines:
            data.append([P(line, size=8, color=DARK)])
        t = Table(data, colWidths=[85*mm])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0,0), (0,0), color),
            ("TEXTCOLOR", (0,0), (0,0), colors.white),
            ("TOPPADDING", (0,0), (-1,-1), 4),
            ("BOTTOMPADDING", (0,0), (-1,-1), 4),
            ("LEFTPADDING", (0,0), (-1,-1), 8),
            ("BOX", (0,0), (-1,-1), 0.5, BORDER),
            ("LINEBELOW", (0,0), (0,0), 0.5, color),
        ]))
        return t

    from_lines = []
    if depot: from_lines.append(f"Depot: {depot.nom}")
    if from_user: from_lines.append(f"Expediteur: {from_user.full_name}")
    if from_user and from_user.email: from_lines.append(f"Email: {from_user.email}")

    to_lines = []
    if to_user:
        to_lines.append(f"Commercial: {to_user.full_name}")
        if to_user.email: to_lines.append(f"Email: {to_user.email}")
    if to_client:
        to_lines.append(f"POS: {to_client.nom_pos or to_client.nom}")
        if to_client.code_pos: to_lines.append(f"Code: {to_client.code_pos}")
        if to_client.adresse: to_lines.append(f"Adresse: {to_client.adresse}")
        if to_client.telephone: to_lines.append(f"Tel: {to_client.telephone}")

    meta_lines = [
        f"Direction: {direction_label}",
        f"Date: {transfert.date_transfert}",
        f"Produit: {produit.nom if produit else 'N/A'}",
    ]
    if lot: meta_lines.append(f"Lot: {lot.kit_debut} - {lot.kit_fin}")
    meta_lines.append(f"Quantite: {transfert.quantite} serie(s)")

    boxes_data = [[
        info_box("SOURCE", from_lines or ["Entrepot principal"], PURPLE if transfert.direction.value == "entrepot_to_commercial" else GRAY),
        info_box("DESTINATION", to_lines or ["—"], ORANGE if transfert.direction.value == "commercial_to_pos" else PRIMARY),
        info_box("DETAILS BL", meta_lines, direction_color),
    ]]
    boxes_t = Table(boxes_data, colWidths=[60*mm, 60*mm, 65*mm])
    boxes_t.setStyle(TableStyle([("VALIGN", (0,0),(-1,-1),"TOP"), ("LEFTPADDING",(1,0),(2,0),4)]))
    story.append(boxes_t)
    story.append(Spacer(1, 6*mm))

    # ── SERIES TABLE ────────────────────────────────────────
    story.append(P(f"DETAIL DES SERIES ({len(series)} elements)", bold=True, size=10, color=direction_color))
    story.append(Spacer(1, 2*mm))

    if series:
        headers = ["#", "Numero de serie", "Statut"]
        if show_prices and produit and produit.prix_vente:
            headers.append("Prix unitaire")

        table_data = [[P(h, bold=True, size=8, color=colors.white) for h in headers]]
        col_widths = [12*mm, 80*mm, 40*mm]
        if show_prices and produit and produit.prix_vente:
            col_widths = [10*mm, 65*mm, 35*mm, 35*mm]

        for i, s in enumerate(series):
            row = [
                P(str(i+1), size=8, align=TA_CENTER),
                P(s.numero, size=9, bold=True),
                P(s.statut.value.upper(), size=8, color=GRAY),
            ]
            if show_prices and produit and produit.prix_vente:
                row.append(P(f"{produit.prix_vente:.3f} {company.currency}", size=8, align=TA_RIGHT))
            table_data.append(row)

        if show_prices and produit and produit.prix_vente:
            total_val = len(series) * produit.prix_vente
            total_row = [
                P("", size=8),
                P("TOTAL", size=9, bold=True),
                P(f"{len(series)} series", size=8, bold=True, color=GRAY),
                P(f"{total_val:.3f} {company.currency}", size=9, bold=True, color=SUCCESS),
            ]
            table_data.append(total_row)

        series_t = Table(table_data, colWidths=col_widths)
        row_styles = [("BACKGROUND", (0,0),(-1,0), direction_color)]
        for r in range(1, len(table_data)):
            bg = LIGHT if r % 2 == 0 else colors.white
            row_styles.append(("BACKGROUND", (0,r), (-1,r), bg))
        if show_prices and produit and produit.prix_vente:
            last = len(table_data) - 1
            row_styles += [
                ("BACKGROUND", (0,last), (-1,last), colors.HexColor("#dcfce7")),
                ("LINEABOVE", (0,last), (-1,last), 1, SUCCESS),
            ]
        series_t.setStyle(TableStyle(row_styles + [
            ("GRID", (0,0), (-1,-1), 0.3, BORDER),
            ("TOPPADDING", (0,0), (-1,-1), 4),
            ("BOTTOMPADDING", (0,0), (-1,-1), 4),
            ("LEFTPADDING", (0,0), (-1,-1), 6),
            ("RIGHTPADDING", (0,0), (-1,-1), 6),
        ]))
        story.append(series_t)
    else:
        story.append(P(f"Transfert de {transfert.quantite} series (details non disponibles)", size=9, color=GRAY))

    story.append(Spacer(1, 6*mm))

    # ── QR + NOTES + SIGNATURES ─────────────────────────────
    qr_data = f"BL:{transfert.numero}|Qte:{transfert.quantite}|Date:{transfert.date_transfert}"
    qr_img_obj = qrcode.make(qr_data)
    qr_buf = io.BytesIO()
    qr_img_obj.save(qr_buf, format="PNG")
    qr_buf.seek(0)
    qr = RLImage(qr_buf, width=25*mm, height=25*mm)

    notes_text = transfert.notes or ""
    bl_footer = getattr(company, "transfert_footer", "") or "Document genere automatiquement — STCRM"

    sig_data = [[
        P("Notes:\n" + (notes_text or "Aucune"), size=8, color=GRAY),
        qr,
        Table([
            [P("Signature expediteur:", size=8, bold=True, color=GRAY)],
            [P("\n\n" + (from_user.full_name if from_user else "_____________"), size=8)],
            [P("Signature recepteur:", size=8, bold=True, color=GRAY)],
            [P("\n\n" + (to_user.full_name if to_user else (to_client.nom_pos if to_client else "_____________")), size=8)],
        ], colWidths=[55*mm]),
    ]]
    sig_t = Table(sig_data, colWidths=[65*mm, 30*mm, 60*mm])
    sig_t.setStyle(TableStyle([
        ("VALIGN", (0,0),(-1,-1),"TOP"),
        ("ALIGN", (1,0),(1,0),"CENTER"),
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

backend_files["app/routes/inventory.py"] = '''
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
    page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
    search: Optional[str] = Query(None), categorie_id: Optional[int] = Query(None),
    db: Session = Depends(get_db), current_user: User = Depends(get_current_user),
):
    q = db.query(Produit)
    if search:
        q = q.filter(Produit.nom.ilike(f"%{search}%") | Produit.reference.ilike(f"%{search}%") | Produit.code_barres.ilike(f"%{search}%"))
    if categorie_id:
        q = q.filter(Produit.categorie_id == categorie_id)
    total = q.count()
    return {"total": total, "page": page, "page_size": page_size, "results": q.offset((page-1)*page_size).limit(page_size).all()}


@router.get("/produits/{produit_id}", response_model=ProduitResponse)
def get_produit(produit_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    p = db.query(Produit).filter(Produit.id == produit_id).first()
    if not p: raise HTTPException(status_code=404, detail="Produit introuvable")
    return p


@router.post("/produits", response_model=ProduitResponse)
def create_produit(produit_in: ProduitCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if produit_in.reference and db.query(Produit).filter(Produit.reference == produit_in.reference).first():
        raise HTTPException(status_code=400, detail="Reference deja utilisee")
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
        result.append({
            **lot.__dict__,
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
    lot = Lot(produit_id=lot_in.produit_id, depot_id=lot_in.depot_id, kit_debut=lot_in.kit_debut, kit_fin=lot_in.kit_fin, quantite=quantite, date_lot=lot_in.date_lot, notes=lot_in.notes)
    db.add(lot); db.flush()
    db.bulk_save_objects([Serie(lot_id=lot.id, produit_id=lot_in.produit_id, depot_id=lot_in.depot_id, numero=str(i).zfill(pad), statut=SerieStatut.disponible) for i in range(debut, fin+1)])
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
    page: int = Query(1, ge=1), page_size: int = Query(50, ge=1, le=500),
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
    return {"total": total, "page": page, "page_size": page_size, "results": q.offset((page-1)*page_size).limit(page_size).all()}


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

    for s in series:
        if trf_in.direction == TransfertDirection.entrepot_to_commercial:
            if s.statut != SerieStatut.disponible:
                raise HTTPException(status_code=400, detail=f"Serie {s.numero} non disponible (statut: {s.statut.value})")
        else:
            if s.statut != SerieStatut.transfere:
                raise HTTPException(status_code=400, detail=f"Serie {s.numero} n est pas chez commercial (statut: {s.statut.value})")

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
                if pos: s.destination_injection = pos.nom_pos or pos.nom

    trf = Transfert(
        numero=numero, direction=trf_in.direction,
        produit_id=trf_in.produit_id, lot_id=trf_in.lot_id, depot_id=trf_in.depot_id,
        from_user_id=current_user.id, to_user_id=trf_in.to_user_id, to_client_id=trf_in.to_client_id,
        quantite=len(series), series_ids=",".join([str(s.id) for s in series]),
        date_transfert=trf_in.date_transfert, notes=trf_in.notes,
    )
    db.add(trf); db.commit(); db.refresh(trf)
    return trf


@router.get("/transferts", response_model=TransfertListResponse)
def get_transferts(
    page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
    direction: Optional[TransfertDirection] = Query(None), produit_id: Optional[int] = Query(None),
    db: Session = Depends(get_db), current_user: User = Depends(get_current_user),
):
    q = db.query(Transfert)
    if direction: q = q.filter(Transfert.direction == direction)
    if produit_id: q = q.filter(Transfert.produit_id == produit_id)
    if not current_user.is_admin:
        q = q.filter((Transfert.from_user_id == current_user.id) | (Transfert.to_user_id == current_user.id))
    total = q.count()
    return {"total": total, "page": page, "page_size": page_size, "results": q.order_by(Transfert.created_at.desc()).offset((page-1)*page_size).limit(page_size).all()}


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
        return StreamingResponse(io.BytesIO(pdf), media_type="application/pdf",
            headers={"Content-Disposition": f"inline; filename=BL_{t.numero if t else transfert_id}.pdf"})
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur PDF: {str(e)}")


@router.get("/commerciaux")
def get_commerciaux(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    users = db.query(User).filter(((User.is_commercial == True) | (User.is_admin == True)) & (User.is_active == True)).all()
    return [{"id": u.id, "full_name": u.full_name, "email": u.email, "is_admin": u.is_admin, "is_commercial": u.is_commercial} for u in users]
'''

backend_files["app/models/settings.py"] = '''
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

backend_files["app/routes/settings.py"] = '''
import os
import uuid
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from app.database import get_db
from app.models.settings import CompanySettings
from app.utils.auth import get_current_user, get_current_admin
from app.models.user import User
from app.config import settings as cfg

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
    company_name: str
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


def get_or_create(db):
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
    logo_dir = os.path.join(cfg.UPLOAD_DIR, "logo")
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
# FRONTEND
# ============================================================

frontend_files["pages/inventory/InventoryList.jsx"] = '''
import { useEffect, useState, useCallback } from "react"
import API from "../../api"
import SearchBar from "../../components/ui/SearchBar"
import Pagination from "../../components/ui/Pagination"
import Badge from "../../components/ui/Badge"
import Modal from "../../components/ui/Modal"
import { formatDate, formatMoney, getStatutBadge } from "../../utils/helpers"
import { sidebarEvents } from "../../components/layout/Sidebar"
import useAuthStore from "../../store/authStore"

const emptyProduit = { nom:"",description:"",reference:"",code_barres:"",categorie_id:"",prix_achat:"",prix_vente:"",prix_unitaire:"",unite:"",emplacement:"",fournisseur:"",stock_minimum:0 }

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
  const [loading, setLoading] = useState(true)
  const [modalOpen, setModalOpen] = useState(false)
  const [modalType, setModalType] = useState("")
  const [saving, setSaving] = useState(false)
  const [detailModal, setDetailModal] = useState(null)
  const [depotFilter, setDepotFilter] = useState("")
  const [produitFilter, setProduitFilter] = useState("")
  const [pdfLoading, setPdfLoading] = useState(false)
  const [pdfModal, setPdfModal] = useState({ open:false, url:null, title:"" })

  const [produitForm, setProduitForm] = useState(emptyProduit)
  const [editProduit, setEditProduit] = useState(null)
  const [lotForm, setLotForm] = useState({ produit_id:"", depot_id:"", kit_debut:"", kit_fin:"", date_lot:"", notes:"" })
  const [catForm, setCatForm] = useState({ nom:"", description:"" })
  const [depotForm, setDepotForm] = useState({ nom:"", adresse:"", responsable:"" })
  const [trfForm, setTrfForm] = useState({
    direction:"entrepot_to_commercial",
    produit_id:"", lot_id:"", depot_id:"",
    to_user_id:"", to_client_id:"",
    series_numeros:[],
    date_transfert: new Date().toISOString().split("T")[0],
    notes:""
  })
  const [serieSearch, setSerieSearch] = useState("")
  const [seriesDispos, setSeriesDispos] = useState([])
  const [seriesSel, setSeriesSel] = useState([])

  const fetchData = useCallback(async () => {
    setLoading(true)
    try {
      const [catsR, depotsR] = await Promise.all([
        API.get("/inventaire/categories"),
        API.get("/inventaire/depots"),
      ])
      setCategories(catsR.data)
      setDepots(depotsR.data)

      if (tab === "produits") {
        const params = { page, page_size: 20 }
        if (search) params.search = search
        const { data } = await API.get("/inventaire/produits", { params })
        setProduits(data.results); setTotal(data.total)
      } else if (tab === "lots") {
        const params = {}
        if (depotFilter) params.depot_id = depotFilter
        if (produitFilter) params.produit_id = produitFilter
        const { data } = await API.get("/inventaire/lots", { params })
        setLots(data); setTotal(data.length)
      } else if (tab === "series") {
        const params = { page, page_size: 50 }
        if (search) params.search = search
        if (depotFilter) params.depot_id = depotFilter
        const { data } = await API.get("/inventaire/series", { params })
        setSeries(data.results); setTotal(data.total)
      } else if (tab === "transferts") {
        const { data } = await API.get("/inventaire/transferts", { params: { page, page_size: 20 } })
        setTransferts(data.results); setTotal(data.total)
      } else if (tab === "depots") {
        setTotal(depotsR.data.length)
      }
    } finally { setLoading(false) }
  }, [tab, page, search, depotFilter, produitFilter])

  useEffect(() => { fetchData() }, [fetchData])
  useEffect(() => { setPage(1) }, [tab, search, depotFilter, produitFilter])

  useEffect(() => {
    API.get("/inventaire/commerciaux").then(({data}) => setCommerciaux(data)).catch(()=>{})
    API.get("/clients/", { params: { page_size: 200 } }).then(({data}) => setPosClients(data.results.filter(c=>c.type==="pos"))).catch(()=>{})
  }, [])

  useEffect(() => {
    sidebarEvents.on("new-produit", () => { setEditProduit(null); setProduitForm(emptyProduit); setModalType("produit"); setModalOpen(true) })
    sidebarEvents.on("new-lot", () => { setModalType("lot"); setModalOpen(true) })
  }, [])

  const quantite = lotForm.kit_debut && lotForm.kit_fin
    ? Math.max(0, parseInt(lotForm.kit_fin)-parseInt(lotForm.kit_debut)+1) : 0

  const depotName = (id) => depots.find(d=>d.id===id)?.nom || "—"
  const produitName = (id) => produits.find(p=>p.id===id)?.nom || "Produit #"+id
  const commercialName = (id) => commerciaux.find(c=>c.id===id)?.full_name || "—"
  const posName = (id) => posClients.find(c=>c.id===id)?.nom_pos || "—"
  const catName = (id) => categories.find(c=>c.id===id)?.nom || "—"

  const openEditProduit = (p) => {
    setEditProduit(p)
    setProduitForm({ nom:p.nom||"",description:p.description||"",reference:p.reference||"",code_barres:p.code_barres||"",categorie_id:p.categorie_id||"",prix_achat:p.prix_achat||"",prix_vente:p.prix_vente||"",prix_unitaire:p.prix_unitaire||"",unite:p.unite||"",emplacement:p.emplacement||"",fournisseur:p.fournisseur||"",stock_minimum:p.stock_minimum||0 })
    setModalType("produit"); setModalOpen(true)
  }

  const handleSaveProduit = async () => {
    setSaving(true)
    try {
      const payload = { ...produitForm }
      if (!payload.prix_achat) delete payload.prix_achat
      if (!payload.prix_vente) delete payload.prix_vente
      if (!payload.prix_unitaire) delete payload.prix_unitaire
      if (!payload.categorie_id) delete payload.categorie_id
      if (editProduit) await API.put("/inventaire/produits/"+editProduit.id, payload)
      else await API.post("/inventaire/produits", payload)
      setModalOpen(false); setEditProduit(null); fetchData()
    } catch(err) { alert(err.response?.data?.detail||"Erreur") }
    finally { setSaving(false) }
  }

  const handleSaveLot = async () => {
    setSaving(true)
    try {
      const payload = { ...lotForm, produit_id: parseInt(lotForm.produit_id), depot_id: lotForm.depot_id ? parseInt(lotForm.depot_id) : null }
      if (!payload.date_lot) delete payload.date_lot
      await API.post("/inventaire/lots", payload)
      setModalOpen(false)
      setLotForm({ produit_id:"", depot_id:"", kit_debut:"", kit_fin:"", date_lot:"", notes:"" })
      fetchData()
    } catch(err) { alert(err.response?.data?.detail||"Erreur") }
    finally { setSaving(false) }
  }

  const handleSaveCat = async () => {
    setSaving(true)
    try { await API.post("/inventaire/categories", catForm); setModalOpen(false); setCatForm({nom:"",description:""}); fetchData() }
    catch(err) { alert(err.response?.data?.detail||"Erreur") }
    finally { setSaving(false) }
  }

  const handleSaveDepot = async () => {
    setSaving(true)
    try { await API.post("/inventaire/depots", depotForm); setModalOpen(false); setDepotForm({nom:"",adresse:"",responsable:""}); fetchData() }
    catch(err) { alert(err.response?.data?.detail||"Erreur") }
    finally { setSaving(false) }
  }

  const loadSeriesForTrf = async (lotId, direction) => {
    if (!lotId) return
    const statut = direction === "entrepot_to_commercial" ? "disponible" : "transfere"
    const { data } = await API.get("/inventaire/series", { params: { lot_id: lotId, statut, page_size: 500 } })
    setSeriesDispos(data.results)
    setSeriesSel([])
  }

  const handleLotChange = async (lotId) => {
    const lot = lots.find(l => l.id === parseInt(lotId))
    setTrfForm(p => ({ ...p, lot_id: lotId, depot_id: lot?.depot_id ? String(lot.depot_id) : "", produit_id: lot?.produit_id ? String(lot.produit_id) : p.produit_id }))
    if (lotId) await loadSeriesForTrf(lotId, trfForm.direction)
    else { setSeriesDispos([]); setSeriesSel([]) }
  }

  const handleSaveTrf = async () => {
    if (seriesSel.length === 0) { alert("Selectionnez au moins une serie"); return }
    setSaving(true)
    try {
      const payload = { ...trfForm, produit_id: parseInt(trfForm.produit_id), lot_id: trfForm.lot_id ? parseInt(trfForm.lot_id) : null, depot_id: trfForm.depot_id ? parseInt(trfForm.depot_id) : null, to_user_id: trfForm.to_user_id ? parseInt(trfForm.to_user_id) : null, to_client_id: trfForm.to_client_id ? parseInt(trfForm.to_client_id) : null, series_numeros: seriesSel }
      await API.post("/inventaire/transferts", payload)
      setModalOpen(false); fetchData()
      alert("Transfert OK — " + seriesSel.length + " series")
    } catch(err) { alert(err.response?.data?.detail||"Erreur transfert") }
    finally { setSaving(false) }
  }

  const handleViewBL = async (transfertId, numero) => {
    setPdfLoading(true)
    try {
      const token = localStorage.getItem("token")
      const res = await fetch("http://127.0.0.1:8800/inventaire/transferts/"+transfertId+"/bl", { headers: { Authorization: "Bearer "+token } })
      if (!res.ok) throw new Error("Erreur PDF")
      const blob = await res.blob()
      const url = URL.createObjectURL(blob)
      setPdfModal({ open:true, url, title: "BL — " + numero })
    } catch(err) { alert("Erreur generation BL") }
    finally { setPdfLoading(false) }
  }

  const handlePrintBL = async (transfertId) => {
    setPdfLoading(true)
    try {
      const token = localStorage.getItem("token")
      const res = await fetch("http://127.0.0.1:8800/inventaire/transferts/"+transfertId+"/bl", { headers: { Authorization: "Bearer "+token } })
      const blob = await res.blob()
      const url = URL.createObjectURL(blob)
      const win = window.open(url)
      win.onload = () => win.print()
    } catch(err) { alert("Erreur impression") }
    finally { setPdfLoading(false) }
  }

  const handleDownloadBL = async (transfertId, numero) => {
    setPdfLoading(true)
    try {
      const token = localStorage.getItem("token")
      const res = await fetch("http://127.0.0.1:8800/inventaire/transferts/"+transfertId+"/bl", { headers: { Authorization: "Bearer "+token } })
      const blob = await res.blob()
      const url = URL.createObjectURL(blob)
      const a = document.createElement("a"); a.href=url; a.download="BL_"+numero+".pdf"; a.click()
    } catch(err) { alert("Erreur telechargement") }
    finally { setPdfLoading(false) }
  }

  const filteredSeries = seriesDispos.filter(s => !serieSearch || s.numero.includes(serieSearch))

  const tabs = [
    { key:"produits", label:"Produits", icon:"📦" },
    { key:"lots", label:"Lots", icon:"📋" },
    { key:"series", label:"Series", icon:"🔢" },
    ...(canTransfer ? [{ key:"transferts", label:"Transferts BL", icon:"🔄" }] : []),
    { key:"depots", label:"Depots", icon:"🏭" },
  ]

  const lotsFiltered = lots.filter(l =>
    (!produitFilter || l.produit_id === parseInt(produitFilter)) &&
    (!depotFilter || l.depot_id === parseInt(depotFilter))
  )

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Inventaire</h1>
          <p className="text-gray-500 dark:text-gray-400 mt-1">{total} element(s)</p>
        </div>
        <div className="flex gap-2 flex-wrap">
          {isAdmin && <button onClick={() => { setDepotForm({nom:"",adresse:"",responsable:""}); setModalType("depot"); setModalOpen(true) }} className="btn-secondary text-sm">🏭 Depot</button>}
          <button onClick={() => { setCatForm({nom:"",description:""}); setModalType("categorie"); setModalOpen(true) }} className="btn-secondary text-sm">+ Cat.</button>
          <button onClick={() => { setEditProduit(null); setProduitForm(emptyProduit); setModalType("produit"); setModalOpen(true) }} className="btn-secondary text-sm">+ Produit</button>
          <button onClick={() => { setLotForm({produit_id:"",depot_id:"",kit_debut:"",kit_fin:"",date_lot:"",notes:""}); setModalType("lot"); setModalOpen(true) }} className="btn-secondary text-sm">+ Lot</button>
          {canTransfer && <button onClick={() => { setTrfForm({direction:"entrepot_to_commercial",produit_id:"",lot_id:"",depot_id:"",to_user_id:"",to_client_id:"",series_numeros:[],date_transfert:new Date().toISOString().split("T")[0],notes:""}); setSeriesDispos([]); setSeriesSel([]); setModalType("transfert"); setModalOpen(true) }} className="btn-primary text-sm">🔄 Transfert</button>}
        </div>
      </div>

      {/* Tabs */}
      <div className="flex gap-1 border-b border-gray-200 dark:border-gray-800 overflow-x-auto">
        {tabs.map(t => (
          <button key={t.key} onClick={() => setTab(t.key)}
            className={"px-4 py-2.5 text-sm font-medium border-b-2 transition-colors flex items-center gap-2 whitespace-nowrap " + (tab===t.key ? "border-blue-600 text-blue-600" : "border-transparent text-gray-500 hover:text-gray-700")}>
            {t.icon} {t.label}
          </button>
        ))}
      </div>

      {/* Filtres */}
      <div className="flex flex-col sm:flex-row gap-3 flex-wrap">
        {(tab==="produits"||tab==="series") && (
          <div className="flex-1 min-w-48">
            <SearchBar value={search} onChange={setSearch} placeholder="Rechercher..." />
          </div>
        )}
        {(tab==="lots"||tab==="series"||tab==="transferts") && (
          <select value={depotFilter} onChange={e=>setDepotFilter(e.target.value)} className="input w-auto min-w-[160px]">
            <option value="">Tous les depots</option>
            {depots.map(d => <option key={d.id} value={d.id}>{d.nom}</option>)}
          </select>
        )}
        {tab==="lots" && (
          <select value={produitFilter} onChange={e=>setProduitFilter(e.target.value)} className="input w-auto min-w-[160px]">
            <option value="">Tous les produits</option>
            {produits.map(p => <option key={p.id} value={p.id}>{p.nom}</option>)}
          </select>
        )}
      </div>

      {/* PRODUITS */}
      {tab==="produits" && (
        <div className="card p-0 overflow-hidden">
          <table className="table">
            <thead><tr><th>Produit</th><th>Ref / CB</th><th>Cat.</th><th>Prix achat</th><th>Prix vente</th><th>Emplacement</th><th>Stock min</th><th>Actions</th></tr></thead>
            <tbody>
              {loading ? <tr><td colSpan={8} className="py-12 text-center"><div className="flex justify-center"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"/></div></td></tr>
                : produits.length===0 ? <tr><td colSpan={8} className="py-12 text-center text-gray-400"><div className="flex flex-col items-center gap-2"><span className="text-3xl">📦</span><p>Aucun produit</p><button onClick={()=>{setEditProduit(null);setProduitForm(emptyProduit);setModalType("produit");setModalOpen(true)}} className="btn-primary text-sm mt-2">Creer</button></div></td></tr>
                : produits.map(p => (
                  <tr key={p.id} onClick={()=>setDetailModal({type:"produit",data:p})} className="cursor-pointer">
                    <td>
                      <div className="font-medium text-gray-900 dark:text-white">{p.nom}</div>
                      {p.description && <div className="text-xs text-gray-400 max-w-xs truncate">{p.description}</div>}
                      {p.fournisseur && <div className="text-xs text-blue-500">{p.fournisseur}</div>}
                    </td>
                    <td>
                      {p.reference && <code className="text-xs bg-gray-100 dark:bg-gray-800 px-1.5 py-0.5 rounded block w-fit mb-0.5">{p.reference}</code>}
                      {p.code_barres && <code className="text-xs bg-yellow-50 dark:bg-yellow-900/20 text-yellow-700 px-1.5 py-0.5 rounded block w-fit">{p.code_barres}</code>}
                      {!p.reference && !p.code_barres && <span className="text-gray-400">—</span>}
                    </td>
                    <td className="text-sm text-gray-500">{catName(p.categorie_id)}</td>
                    <td className="text-sm text-gray-600">{p.prix_achat ? formatMoney(p.prix_achat) : "—"}</td>
                    <td className="font-medium text-green-600">{p.prix_vente ? formatMoney(p.prix_vente) : "—"}</td>
                    <td className="text-sm text-gray-500">{p.emplacement||"—"}</td>
                    <td>{p.stock_minimum>0 ? <span className="text-xs bg-yellow-100 dark:bg-yellow-900/30 text-yellow-700 px-2 py-1 rounded">{p.stock_minimum} {p.unite||""}</span> : "—"}</td>
                    <td onClick={e=>e.stopPropagation()}>
                      <div className="flex gap-2">
                        <button onClick={()=>openEditProduit(p)} className="btn-secondary px-3 py-1.5 text-xs">Mod.</button>
                        <button onClick={async()=>{ if(!window.confirm("Supprimer ?")) return; await API.delete("/inventaire/produits/"+p.id); fetchData() }} className="btn-danger px-3 py-1.5 text-xs">Sup.</button>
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
            <thead><tr><th>Produit</th><th>Depot</th><th>Kit debut</th><th>Kit fin</th><th>Qte</th><th>Dispo</th><th>Trf</th><th>Inj</th><th>Date</th><th>Actions</th></tr></thead>
            <tbody>
              {loading ? <tr><td colSpan={10} className="py-12 text-center"><div className="flex justify-center"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"/></div></td></tr>
                : lotsFiltered.length===0 ? <tr><td colSpan={10} className="py-12 text-center text-gray-400"><div className="flex flex-col items-center gap-2"><span className="text-3xl">📋</span><p>Aucun lot</p></div></td></tr>
                : lotsFiltered.map(l => (
                  <tr key={l.id} onClick={()=>setDetailModal({type:"lot",data:l})} className="cursor-pointer">
                    <td className="font-medium">{produitName(l.produit_id)}</td>
                    <td>{l.depot_id ? <span className="text-xs bg-blue-50 dark:bg-blue-900/20 text-blue-700 px-2 py-1 rounded-lg">{depotName(l.depot_id)}</span> : <span className="text-gray-400 text-xs">—</span>}</td>
                    <td><code className="text-xs bg-gray-100 dark:bg-gray-800 px-2 py-1 rounded">{l.kit_debut}</code></td>
                    <td><code className="text-xs bg-gray-100 dark:bg-gray-800 px-2 py-1 rounded">{l.kit_fin}</code></td>
                    <td className="font-bold">{l.quantite}</td>
                    <td><span className="text-xs bg-green-100 dark:bg-green-900/30 text-green-700 px-2 py-1 rounded-lg font-medium">{l.total_disponible}</span></td>
                    <td><span className="text-xs bg-yellow-100 dark:bg-yellow-900/30 text-yellow-700 px-2 py-1 rounded-lg font-medium">{l.total_transfere}</span></td>
                    <td><span className="text-xs bg-blue-100 dark:bg-blue-900/30 text-blue-700 px-2 py-1 rounded-lg font-medium">{l.total_injecte}</span></td>
                    <td className="text-gray-500 text-sm">{formatDate(l.date_lot)}</td>
                    <td onClick={e=>e.stopPropagation()}>
                      <button onClick={async()=>{ if(!window.confirm("Supprimer ce lot ?")) return; await API.delete("/inventaire/lots/"+l.id); fetchData() }} className="btn-danger px-3 py-1.5 text-xs">Sup.</button>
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
            <thead><tr><th>Numero</th><th>Statut</th><th>Depot</th><th>Commercial</th><th>POS / Destination</th><th>Date trf</th><th>Date inj</th></tr></thead>
            <tbody>
              {loading ? <tr><td colSpan={7} className="py-12 text-center"><div className="flex justify-center"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"/></div></td></tr>
                : series.length===0 ? <tr><td colSpan={7} className="py-12 text-center text-gray-400"><div className="flex flex-col items-center gap-2"><span className="text-3xl">🔢</span><p>Aucune serie</p></div></td></tr>
                : series.map(s => (
                  <tr key={s.id} onClick={()=>setDetailModal({type:"serie",data:s})} className="cursor-pointer">
                    <td><code className="text-sm font-mono font-bold">{s.numero}</code></td>
                    <td><Badge statut={s.statut} variant={getStatutBadge(s.statut)} /></td>
                    <td className="text-sm text-gray-500">{depotName(s.depot_id)}</td>
                    <td className="text-sm text-gray-500">{commercialName(s.commercial_id)}</td>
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
            <thead><tr><th>BL</th><th>Direction</th><th>Produit</th><th>Depot</th><th>Qte</th><th>De</th><th>Vers</th><th>Date</th><th>Actions</th></tr></thead>
            <tbody>
              {loading ? <tr><td colSpan={9} className="py-12 text-center"><div className="flex justify-center"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"/></div></td></tr>
                : transferts.length===0 ? <tr><td colSpan={9} className="py-12 text-center text-gray-400"><div className="flex flex-col items-center gap-2"><span className="text-3xl">🔄</span><p>Aucun transfert</p></div></td></tr>
                : transferts.map(t => (
                  <tr key={t.id}>
                    <td className="font-medium text-blue-600 cursor-pointer" onClick={()=>setDetailModal({type:"transfert",data:t})}>{t.numero}</td>
                    <td>
                      <span className={"text-xs px-2 py-1 rounded-lg font-medium " + (t.direction==="entrepot_to_commercial" ? "bg-purple-100 text-purple-700" : "bg-orange-100 text-orange-700")}>
                        {t.direction==="entrepot_to_commercial" ? "Entrepot→Commercial" : "Commercial→POS"}
                      </span>
                    </td>
                    <td className="text-sm">{produitName(t.produit_id)}</td>
                    <td className="text-sm text-gray-500">{depotName(t.depot_id)}</td>
                    <td className="font-bold">{t.quantite}</td>
                    <td className="text-sm text-gray-500">{commercialName(t.from_user_id)}</td>
                    <td className="text-sm text-gray-500">{t.to_user_id ? commercialName(t.to_user_id) : posName(t.to_client_id)}</td>
                    <td className="text-sm">{formatDate(t.date_transfert)}</td>
                    <td>
                      <div className="flex gap-1">
                        <button onClick={()=>handleViewBL(t.id,t.numero)} disabled={pdfLoading} className="btn-secondary px-2 py-1 text-xs" title="Voir BL">👁</button>
                        <button onClick={()=>handlePrintBL(t.id)} disabled={pdfLoading} className="btn-secondary px-2 py-1 text-xs" title="Imprimer">🖨</button>
                        <button onClick={()=>handleDownloadBL(t.id,t.numero)} disabled={pdfLoading} className="btn-secondary px-2 py-1 text-xs" title="Telecharger">⬇</button>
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

      {/* DEPOTS */}
      {tab==="depots" && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {loading ? <div className="col-span-3 flex justify-center py-12"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"/></div>
            : depots.length===0 ? <div className="col-span-3 py-12 text-center text-gray-400"><div className="flex flex-col items-center gap-2"><span className="text-3xl">🏭</span><p>Aucun depot</p>{isAdmin&&<button onClick={()=>{setDepotForm({nom:"",adresse:"",responsable:""});setModalType("depot");setModalOpen(true)}} className="btn-primary text-sm mt-2">Creer le premier depot</button>}</div></div>
            : depots.map(d => {
              const depotLots = lots.filter(l => l.depot_id===d.id)
              const totalDispo = depotLots.reduce((acc,l)=>acc+l.total_disponible,0)
              const totalTrf = depotLots.reduce((acc,l)=>acc+l.total_transfere,0)
              return (
                <div key={d.id} className="card hover:shadow-md transition-shadow">
                  <div className="flex items-start justify-between">
                    <div>
                      <h3 className="font-semibold text-gray-900 dark:text-white flex items-center gap-2 text-lg">
                        <span>🏭</span>{d.nom}
                      </h3>
                      {d.adresse && <p className="text-sm text-gray-500 mt-1">{d.adresse}</p>}
                      {d.responsable && <p className="text-sm text-blue-500 mt-1">👤 {d.responsable}</p>}
                    </div>
                    <span className={"text-xs px-2 py-0.5 rounded-full font-medium " + (d.actif ? "bg-green-100 text-green-700" : "bg-gray-100 text-gray-500")}>
                      {d.actif ? "Actif" : "Inactif"}
                    </span>
                  </div>
                  <div className="mt-4 pt-3 border-t border-gray-100 dark:border-gray-800 space-y-1.5">
                    <div className="flex justify-between text-sm">
                      <span className="text-gray-500">Lots:</span>
                      <span className="font-bold text-gray-900 dark:text-white">{depotLots.length}</span>
                    </div>
                    <div className="flex justify-between text-sm">
                      <span className="text-gray-500">Series disponibles:</span>
                      <span className="font-bold text-green-600">{totalDispo}</span>
                    </div>
                    <div className="flex justify-between text-sm">
                      <span className="text-gray-500">Series transferees:</span>
                      <span className="font-bold text-yellow-600">{totalTrf}</span>
                    </div>
                  </div>
                </div>
              )
            })}
        </div>
      )}

      {/* ─── MODALS ─────────────────────────────────────────── */}

      {/* Produit */}
      <Modal isOpen={modalOpen&&modalType==="produit"} onClose={()=>setModalOpen(false)} title={editProduit?"Modifier — "+editProduit.nom:"Nouveau produit"} size="lg">
        <div className="space-y-4">
          <div><label className="label">Nom *</label><input className="input" value={produitForm.nom} onChange={e=>setProduitForm({...produitForm,nom:e.target.value})} /></div>
          <div><label className="label">Description</label><textarea className="input" rows={2} value={produitForm.description} onChange={e=>setProduitForm({...produitForm,description:e.target.value})} /></div>
          <div className="grid grid-cols-2 gap-4">
            <div><label className="label">Reference</label><input className="input" value={produitForm.reference} onChange={e=>setProduitForm({...produitForm,reference:e.target.value})} placeholder="REF-001" /></div>
            <div><label className="label">Code-barres</label><input className="input" value={produitForm.code_barres} onChange={e=>setProduitForm({...produitForm,code_barres:e.target.value})} /></div>
          </div>
          <div className="grid grid-cols-3 gap-4">
            <div><label className="label">Prix achat</label><input className="input" type="number" step="0.001" value={produitForm.prix_achat} onChange={e=>setProduitForm({...produitForm,prix_achat:e.target.value})} /></div>
            <div><label className="label">Prix vente</label><input className="input" type="number" step="0.001" value={produitForm.prix_vente} onChange={e=>setProduitForm({...produitForm,prix_vente:e.target.value})} /></div>
            <div><label className="label">Prix unitaire</label><input className="input" type="number" step="0.001" value={produitForm.prix_unitaire} onChange={e=>setProduitForm({...produitForm,prix_unitaire:e.target.value})} /></div>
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

      {/* Lot */}
      <Modal isOpen={modalOpen&&modalType==="lot"} onClose={()=>setModalOpen(false)} title="Nouveau lot">
        <div className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <div><label className="label">Produit *</label>
              <select className="input" value={lotForm.produit_id} onChange={e=>setLotForm({...lotForm,produit_id:e.target.value})}>
                <option value="">Selectionner</option>
                {produits.map(p=><option key={p.id} value={p.id}>{p.nom}</option>)}
              </select>
            </div>
            <div><label className="label">Depot de stockage</label>
              <select className="input" value={lotForm.depot_id} onChange={e=>setLotForm({...lotForm,depot_id:e.target.value})}>
                <option value="">Sans depot</option>
                {depots.map(d=><option key={d.id} value={d.id}>{d.nom}</option>)}
              </select>
            </div>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div><label className="label">Kit debut *</label><input className="input" type="number" value={lotForm.kit_debut} onChange={e=>setLotForm({...lotForm,kit_debut:e.target.value})} placeholder="001" /></div>
            <div><label className="label">Kit fin *</label><input className="input" type="number" value={lotForm.kit_fin} onChange={e=>setLotForm({...lotForm,kit_fin:e.target.value})} placeholder="100" /></div>
          </div>
          {quantite>0 && (
            <div className="p-3 bg-blue-50 dark:bg-blue-900/20 rounded-xl border border-blue-200 dark:border-blue-800">
              <p className="text-sm text-blue-700 font-medium">
                {quantite} series seront generees ({lotForm.kit_debut} → {lotForm.kit_fin})
                {lotForm.depot_id && <span className="ml-2">• Depot: {depotName(parseInt(lotForm.depot_id))}</span>}
              </p>
            </div>
          )}
          <div><label className="label">Date du lot</label><input className="input" type="date" value={lotForm.date_lot} onChange={e=>setLotForm({...lotForm,date_lot:e.target.value})} /></div>
          <div><label className="label">Notes</label><textarea className="input" rows={2} value={lotForm.notes} onChange={e=>setLotForm({...lotForm,notes:e.target.value})} /></div>
          <div className="flex justify-end gap-3 pt-2 border-t border-gray-100 dark:border-gray-800">
            <button onClick={()=>setModalOpen(false)} className="btn-secondary">Annuler</button>
            <button onClick={handleSaveLot} disabled={saving||!lotForm.produit_id||!lotForm.kit_debut||!lotForm.kit_fin} className="btn-primary">{saving?"...":"Creer ("+quantite+" series)"}</button>
          </div>
        </div>
      </Modal>

      {/* Categorie */}
      <Modal isOpen={modalOpen&&modalType==="categorie"} onClose={()=>setModalOpen(false)} title="Nouvelle categorie">
        <div className="space-y-4">
          <div><label className="label">Nom *</label><input className="input" value={catForm.nom} onChange={e=>setCatForm({...catForm,nom:e.target.value})} /></div>
          <div><label className="label">Description</label><textarea className="input" rows={2} value={catForm.description} onChange={e=>setCatForm({...catForm,description:e.target.value})} /></div>
          <div className="flex justify-end gap-3 pt-2 border-t border-gray-100 dark:border-gray-800">
            <button onClick={()=>setModalOpen(false)} className="btn-secondary">Annuler</button>
            <button onClick={handleSaveCat} disabled={saving||!catForm.nom} className="btn-primary">{saving?"...":"Creer"}</button>
          </div>
        </div>
      </Modal>

      {/* Depot */}
      <Modal isOpen={modalOpen&&modalType==="depot"} onClose={()=>setModalOpen(false)} title="Nouveau depot">
        <div className="space-y-4">
          <div><label className="label">Nom *</label><input className="input" value={depotForm.nom} onChange={e=>setDepotForm({...depotForm,nom:e.target.value})} placeholder="Entrepot Principal" /></div>
          <div><label className="label">Adresse</label><textarea className="input" rows={2} value={depotForm.adresse} onChange={e=>setDepotForm({...depotForm,adresse:e.target.value})} /></div>
          <div><label className="label">Responsable</label><input className="input" value={depotForm.responsable} onChange={e=>setDepotForm({...depotForm,responsable:e.target.value})} /></div>
          <div className="flex justify-end gap-3 pt-2 border-t border-gray-100 dark:border-gray-800">
            <button onClick={()=>setModalOpen(false)} className="btn-secondary">Annuler</button>
            <button onClick={handleSaveDepot} disabled={saving||!depotForm.nom} className="btn-primary">{saving?"...":"Creer"}</button>
          </div>
        </div>
      </Modal>

      {/* Transfert */}
      <Modal isOpen={modalOpen&&modalType==="transfert"} onClose={()=>setModalOpen(false)} title="Nouveau Transfert — Bon de Livraison" size="xl">
        <div className="space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <label className={"flex items-center gap-3 p-3 rounded-xl border cursor-pointer " + (trfForm.direction==="entrepot_to_commercial" ? "border-purple-300 bg-purple-50 dark:bg-purple-900/20" : "border-gray-200")}>
              <input type="radio" checked={trfForm.direction==="entrepot_to_commercial"} onChange={()=>{ setTrfForm(p=>({...p,direction:"entrepot_to_commercial",lot_id:"",depot_id:""})); setSeriesDispos([]); setSeriesSel([]) }} className="w-4 h-4 accent-purple-600" />
              <div><p className="text-sm font-medium">🏭 Entrepot → Commercial</p><p className="text-xs text-gray-400">Depuis stock principal</p></div>
            </label>
            <label className={"flex items-center gap-3 p-3 rounded-xl border cursor-pointer " + (trfForm.direction==="commercial_to_pos" ? "border-orange-300 bg-orange-50 dark:bg-orange-900/20" : "border-gray-200")}>
              <input type="radio" checked={trfForm.direction==="commercial_to_pos"} onChange={()=>{ setTrfForm(p=>({...p,direction:"commercial_to_pos",lot_id:"",depot_id:""})); setSeriesDispos([]); setSeriesSel([]) }} className="w-4 h-4 accent-orange-600" />
              <div><p className="text-sm font-medium">👤 Commercial → POS</p><p className="text-xs text-gray-400">Vers point de vente</p></div>
            </label>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="label">Filtrer par produit</label>
              <select className="input" value={trfForm.produit_id} onChange={e=>setTrfForm(p=>({...p,produit_id:e.target.value,lot_id:"",depot_id:""}))}>
                <option value="">Tous les produits</option>
                {produits.map(p=><option key={p.id} value={p.id}>{p.nom}</option>)}
              </select>
            </div>
            <div>
              <label className="label">Lot * <span className="text-xs text-gray-400">(depot auto-detecte)</span></label>
              <select className="input" value={trfForm.lot_id} onChange={e=>handleLotChange(e.target.value)}>
                <option value="">Selectionner un lot</option>
                {lots
                  .filter(l => !trfForm.produit_id || l.produit_id===parseInt(trfForm.produit_id))
                  .map(l => {
                    const dispo = trfForm.direction==="entrepot_to_commercial" ? l.total_disponible : l.total_transfere
                    const dep = depots.find(d=>d.id===l.depot_id)
                    return <option key={l.id} value={l.id}>{l.kit_debut}→{l.kit_fin} ({dispo} {trfForm.direction==="entrepot_to_commercial"?"dispos":"chez comm."}) {dep?"— "+dep.nom:""}</option>
                  })}
              </select>
            </div>
          </div>

          {trfForm.depot_id && (
            <div className="flex items-center gap-2 p-3 bg-blue-50 dark:bg-blue-900/20 rounded-xl border border-blue-200 dark:border-blue-800">
              <span className="text-xl">🏭</span>
              <p className="text-sm text-blue-700 dark:text-blue-300">Depot source detecte : <strong>{depotName(parseInt(trfForm.depot_id))}</strong></p>
            </div>
          )}

          <div className="grid grid-cols-2 gap-4">
            {trfForm.direction==="entrepot_to_commercial" ? (
              <div><label className="label">Commercial destinataire *</label>
                <select className="input" value={trfForm.to_user_id} onChange={e=>setTrfForm(p=>({...p,to_user_id:e.target.value}))}>
                  <option value="">Selectionner</option>
                  {commerciaux.map(c=><option key={c.id} value={c.id}>{c.full_name} {c.is_admin?"(Admin)":c.is_commercial?"(Commercial)":""}</option>)}
                </select>
              </div>
            ) : (
              <div><label className="label">POS destinataire *</label>
                <select className="input" value={trfForm.to_client_id} onChange={e=>setTrfForm(p=>({...p,to_client_id:e.target.value}))}>
                  <option value="">Selectionner</option>
                  {posClients.map(c=><option key={c.id} value={c.id}>{c.nom_pos} {c.code_pos?"("+c.code_pos+")":""}</option>)}
                </select>
              </div>
            )}
            <div><label className="label">Date transfert *</label>
              <input className="input" type="date" value={trfForm.date_transfert} onChange={e=>setTrfForm(p=>({...p,date_transfert:e.target.value}))} />
            </div>
          </div>

          {/* Series */}
          {seriesDispos.length>0 && (
            <div>
              <div className="flex items-center justify-between mb-2">
                <label className="label mb-0">{filteredSeries.length} series — <span className="text-blue-600 font-medium">{seriesSel.length} selectionnees</span></label>
                <div className="flex gap-2">
                  <button onClick={()=>setSeriesSel(filteredSeries.map(s=>s.numero))} className="text-xs text-blue-600 hover:underline font-medium">Tout selectionner</button>
                  <span className="text-gray-300">|</span>
                  <button onClick={()=>setSeriesSel([])} className="text-xs text-red-500 hover:underline font-medium">Effacer</button>
                </div>
              </div>
              <input className="input mb-2 text-sm" placeholder="Filtrer..." value={serieSearch} onChange={e=>setSerieSearch(e.target.value)} />
              <div className="grid grid-cols-6 sm:grid-cols-10 gap-1.5 max-h-48 overflow-y-auto p-3 bg-gray-50 dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700">
                {filteredSeries.map(s => (
                  <button key={s.id} onClick={()=>setSeriesSel(prev=>prev.includes(s.numero)?prev.filter(n=>n!==s.numero):[...prev,s.numero])}
                    className={"px-2 py-1.5 rounded-lg text-xs font-mono border transition-all " + (seriesSel.includes(s.numero) ? "bg-blue-600 text-white border-blue-600 shadow-sm" : "bg-white dark:bg-gray-700 text-gray-700 dark:text-gray-300 border-gray-200 dark:border-gray-600 hover:border-blue-400")}>
                    {s.numero}
                  </button>
                ))}
              </div>
              {seriesSel.length>0 && <p className="text-xs text-green-700 mt-2 font-medium">{seriesSel.length} serie(s) prete(s) pour transfert</p>}
            </div>
          )}

          {trfForm.lot_id && seriesDispos.length===0 && (
            <div className="p-3 bg-yellow-50 dark:bg-yellow-900/20 rounded-xl border border-yellow-200">
              <p className="text-sm text-yellow-700 font-medium">
                ⚠️ Aucune serie {trfForm.direction==="entrepot_to_commercial"?"disponible":"chez commercial"} pour ce lot.
              </p>
              <p className="text-xs text-yellow-600 mt-1">
                {trfForm.direction==="entrepot_to_commercial"
                  ? "Verifiez que les series ont le statut Disponible."
                  : "Verifiez que les series ont ete transferees a un commercial."}
              </p>
            </div>
          )}

          <div><label className="label">Notes BL</label><textarea className="input" rows={2} value={trfForm.notes} onChange={e=>setTrfForm(p=>({...p,notes:e.target.value}))} placeholder="Observations, references..." /></div>

          <div className="flex justify-end gap-3 pt-2 border-t border-gray-100 dark:border-gray-800">
            <button onClick={()=>setModalOpen(false)} className="btn-secondary">Annuler</button>
            <button onClick={handleSaveTrf}
              disabled={saving||!trfForm.lot_id||seriesSel.length===0||(trfForm.direction==="entrepot_to_commercial"&&!trfForm.to_user_id)||(trfForm.direction==="commercial_to_pos"&&!trfForm.to_client_id)}
              className="btn-primary min-w-[200px]">
              {saving ? "Transfert en cours..." : "Confirmer + Generer BL ("+seriesSel.length+" series)"}
            </button>
          </div>
        </div>
      </Modal>

      {/* DETAIL MODALS */}
      {detailModal?.type==="produit" && (
        <Modal isOpen={true} onClose={()=>setDetailModal(null)} title={"Produit — "+detailModal.data.nom} size="md">
          <div className="space-y-1">
            {[
              {label:"Nom",value:detailModal.data.nom},
              {label:"Description",value:detailModal.data.description},
              {label:"Reference",value:detailModal.data.reference},
              {label:"Code-barres",value:detailModal.data.code_barres},
              {label:"Categorie",value:catName(detailModal.data.categorie_id)},
              {label:"Prix achat",value:detailModal.data.prix_achat!=null?formatMoney(detailModal.data.prix_achat):null},
              {label:"Prix vente",value:detailModal.data.prix_vente!=null?formatMoney(detailModal.data.prix_vente):null},
              {label:"Prix unitaire",value:detailModal.data.prix_unitaire!=null?formatMoney(detailModal.data.prix_unitaire):null},
              {label:"Unite",value:detailModal.data.unite},
              {label:"Emplacement",value:detailModal.data.emplacement},
              {label:"Fournisseur",value:detailModal.data.fournisseur},
              {label:"Stock minimum",value:detailModal.data.stock_minimum!=null?String(detailModal.data.stock_minimum):null},
              {label:"Statut",value:detailModal.data.actif?"Actif":"Inactif"},
            ].filter(i=>i.value!=null&&i.value!=="").map(({label,value})=>(
              <div key={label} className="flex justify-between py-2 border-b border-gray-100 dark:border-gray-800 last:border-0">
                <span className="text-sm text-gray-500">{label}</span>
                <span className="text-sm font-medium text-gray-900 dark:text-white">{value}</span>
              </div>
            ))}
            <div className="flex justify-end gap-3 pt-3">
              <button onClick={()=>{openEditProduit(detailModal.data);setDetailModal(null)}} className="btn-primary text-sm">Modifier</button>
            </div>
          </div>
        </Modal>
      )}

      {detailModal?.type==="lot" && (
        <Modal isOpen={true} onClose={()=>setDetailModal(null)} title={"Lot — "+detailModal.data.kit_debut+" a "+detailModal.data.kit_fin} size="sm">
          <div className="space-y-1">
            {[
              {label:"Produit",value:produitName(detailModal.data.produit_id)},
              {label:"Depot",value:depotName(detailModal.data.depot_id)},
              {label:"Kit debut",value:detailModal.data.kit_debut},
              {label:"Kit fin",value:detailModal.data.kit_fin},
              {label:"Quantite totale",value:String(detailModal.data.quantite)},
              {label:"Disponible",value:String(detailModal.data.total_disponible)},
              {label:"Transfere",value:String(detailModal.data.total_transfere)},
              {label:"Injecte",value:String(detailModal.data.total_injecte)},
              {label:"Date lot",value:formatDate(detailModal.data.date_lot)},
              {label:"Notes",value:detailModal.data.notes},
            ].filter(i=>i.value&&i.value!=="—").map(({label,value})=>(
              <div key={label} className="flex justify-between py-2 border-b border-gray-100 dark:border-gray-800 last:border-0">
                <span className="text-sm text-gray-500">{label}</span>
                <span className="text-sm font-medium text-gray-900 dark:text-white">{value}</span>
              </div>
            ))}
          </div>
        </Modal>
      )}

      {detailModal?.type==="serie" && (
        <Modal isOpen={true} onClose={()=>setDetailModal(null)} title={"Serie — "+detailModal.data.numero} size="sm">
          <div className="space-y-1">
            <div className="flex justify-center mb-4"><Badge statut={detailModal.data.statut} variant={getStatutBadge(detailModal.data.statut)} /></div>
            {[
              {label:"Numero",value:detailModal.data.numero},
              {label:"Depot",value:depotName(detailModal.data.depot_id)},
              {label:"Commercial",value:commercialName(detailModal.data.commercial_id)},
              {label:"POS / Destination",value:detailModal.data.destination_injection||posName(detailModal.data.pos_client_id)},
              {label:"Date transfert",value:formatDate(detailModal.data.date_transfert)},
              {label:"Date injection",value:formatDate(detailModal.data.date_injection)},
              {label:"Notes",value:detailModal.data.notes},
            ].filter(i=>i.value&&i.value!=="—").map(({label,value})=>(
              <div key={label} className="flex justify-between py-2 border-b border-gray-100 dark:border-gray-800 last:border-0">
                <span className="text-sm text-gray-500">{label}</span>
                <span className="text-sm font-medium text-gray-900 dark:text-white">{value}</span>
              </div>
            ))}
          </div>
        </Modal>
      )}

      {detailModal?.type==="transfert" && (
        <Modal isOpen={true} onClose={()=>setDetailModal(null)} title={"BL — "+detailModal.data.numero} size="md">
          <div className="space-y-1">
            <div className="flex justify-center mb-4">
              <span className={"px-3 py-1.5 rounded-full text-sm font-medium " + (detailModal.data.direction==="entrepot_to_commercial"?"bg-purple-100 text-purple-700":"bg-orange-100 text-orange-700")}>
                {detailModal.data.direction==="entrepot_to_commercial"?"Entrepot → Commercial":"Commercial → POS"}
              </span>
            </div>
            {[
              {label:"Numero BL",value:detailModal.data.numero},
              {label:"Produit",value:produitName(detailModal.data.produit_id)},
              {label:"Depot",value:depotName(detailModal.data.depot_id)},
              {label:"Quantite",value:detailModal.data.quantite+" serie(s)"},
              {label:"Expediteur",value:commercialName(detailModal.data.from_user_id)},
              {label:"Vers commercial",value:detailModal.data.to_user_id?commercialName(detailModal.data.to_user_id):null},
              {label:"Vers POS",value:detailModal.data.to_client_id?posName(detailModal.data.to_client_id):null},
              {label:"Date",value:formatDate(detailModal.data.date_transfert)},
              {label:"Notes",value:detailModal.data.notes},
            ].filter(i=>i.value!=null&&i.value!=="—").map(({label,value})=>(
              <div key={label} className="flex justify-between py-2 border-b border-gray-100 dark:border-gray-800 last:border-0">
                <span className="text-sm text-gray-500">{label}</span>
                <span className="text-sm font-medium text-gray-900 dark:text-white">{value}</span>
              </div>
            ))}
            <div className="flex justify-end gap-3 pt-3">
              <button onClick={()=>{handleViewBL(detailModal.data.id,detailModal.data.numero);setDetailModal(null)}} disabled={pdfLoading} className="btn-secondary text-sm">👁 Voir BL</button>
              <button onClick={()=>{handlePrintBL(detailModal.data.id);setDetailModal(null)}} disabled={pdfLoading} className="btn-secondary text-sm">🖨 Imprimer</button>
              <button onClick={()=>{handleDownloadBL(detailModal.data.id,detailModal.data.numero);setDetailModal(null)}} disabled={pdfLoading} className="btn-primary text-sm">⬇ Telecharger BL</button>
            </div>
          </div>
        </Modal>
      )}

      {/* PDF VIEWER */}
      {pdfModal.open && pdfModal.url && (
        <div className="fixed inset-0 z-50 flex flex-col bg-black/80">
          <div className="flex items-center justify-between px-6 py-3 bg-gray-900">
            <span className="text-white font-medium">{pdfModal.title}</span>
            <div className="flex gap-3">
              <button onClick={()=>{ const w=window.open(pdfModal.url); w.onload=()=>w.print() }} className="btn-secondary text-sm">🖨 Imprimer</button>
              <button onClick={()=>{ const a=document.createElement("a"); a.href=pdfModal.url; a.download=pdfModal.title+".pdf"; a.click() }} className="btn-primary text-sm">⬇ Telecharger</button>
              <button onClick={()=>{ setPdfModal({open:false,url:null,title:""}); URL.revokeObjectURL(pdfModal.url) }} className="text-white hover:text-gray-300 text-xl px-2">✕</button>
            </div>
          </div>
          <iframe src={pdfModal.url} className="flex-1 w-full border-0" title="BL PDF" />
        </div>
      )}
    </div>
  )
}
'''

frontend_files["pages/settings/Settings.jsx"] = '''
import { useEffect, useState } from "react"
import API from "../../api"

export default function Settings() {
  const [settings, setSettings] = useState(null)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [saved, setSaved] = useState(false)
  const [logoFile, setLogoFile] = useState(null)
  const [uploadingLogo, setUploadingLogo] = useState(false)
  const [activeTab, setActiveTab] = useState("entreprise")

  const [form, setForm] = useState({
    company_name:"", company_address:"", company_phone:"",
    company_email:"", company_website:"",
    tax_number:"", rne:"",
    bank_name:"", bank_rib:"", bank_iban:"",
    invoice_footer:"", transfert_footer:"",
    currency:"TND",
    show_prices_on_bl: false,
    require_depot_on_lot: true,
  })

  useEffect(() => {
    API.get("/settings/").then(({data}) => {
      setSettings(data)
      setForm({
        company_name: data.company_name||"",
        company_address: data.company_address||"",
        company_phone: data.company_phone||"",
        company_email: data.company_email||"",
        company_website: data.company_website||"",
        tax_number: data.tax_number||"",
        rne: data.rne||"",
        bank_name: data.bank_name||"",
        bank_rib: data.bank_rib||"",
        bank_iban: data.bank_iban||"",
        invoice_footer: data.invoice_footer||"",
        transfert_footer: data.transfert_footer||"",
        currency: data.currency||"TND",
        show_prices_on_bl: data.show_prices_on_bl||false,
        require_depot_on_lot: data.require_depot_on_lot!==undefined ? data.require_depot_on_lot : true,
      })
    }).finally(()=>setLoading(false))
  }, [])

  const handleSave = async () => {
    setSaving(true)
    try {
      await API.put("/settings/", form)
      setSaved(true); setTimeout(()=>setSaved(false), 3000)
    } catch(err) { alert(err.response?.data?.detail||"Erreur") }
    finally { setSaving(false) }
  }

  const handleLogoUpload = async () => {
    if (!logoFile) return
    setUploadingLogo(true)
    try {
      const fd = new FormData(); fd.append("file", logoFile)
      await API.post("/settings/logo", fd, { headers: {"Content-Type":"multipart/form-data"} })
      alert("Logo uploade avec succes"); setLogoFile(null)
    } catch(err) { alert(err.response?.data?.detail||"Erreur logo") }
    finally { setUploadingLogo(false) }
  }

  const f = (key) => ({ value: form[key]||"", onChange: (e)=>setForm({...form,[key]:e.target.value}) })
  const fb = (key) => ({ checked: form[key]||false, onChange: (e)=>setForm({...form,[key]:e.target.checked}) })

  const tabs = [
    { key:"entreprise", label:"Entreprise", icon:"🏢" },
    { key:"fiscal", label:"Fiscal & Banque", icon:"🏦" },
    { key:"documents", label:"Documents", icon:"📄" },
    { key:"inventaire", label:"Inventaire", icon:"📦" },
    { key:"logo", label:"Logo", icon:"🖼️" },
  ]

  if (loading) return <div className="flex items-center justify-center h-64"><div className="animate-spin rounded-full h-10 w-10 border-b-2 border-blue-600"/></div>

  return (
    <div className="space-y-6 max-w-4xl">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Parametres</h1>
          <p className="text-gray-500 dark:text-gray-400 mt-1">Configuration du systeme STCRM</p>
        </div>
        <button onClick={handleSave} disabled={saving} className={"btn-primary min-w-[140px] " + (saved ? "bg-green-600 hover:bg-green-700" : "")}>
          {saving ? "Sauvegarde..." : saved ? "✅ Sauvegarde !" : "Sauvegarder"}
        </button>
      </div>

      <div className="flex gap-1 border-b border-gray-200 dark:border-gray-800 overflow-x-auto">
        {tabs.map(t => (
          <button key={t.key} onClick={()=>setActiveTab(t.key)}
            className={"px-4 py-2.5 text-sm font-medium border-b-2 transition-colors flex items-center gap-2 whitespace-nowrap " + (activeTab===t.key ? "border-blue-600 text-blue-600" : "border-transparent text-gray-500 hover:text-gray-700")}>
            {t.icon} {t.label}
          </button>
        ))}
      </div>

      {activeTab==="entreprise" && (
        <div className="card space-y-4">
          <h2 className="text-base font-semibold text-gray-900 dark:text-white">Informations entreprise</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="md:col-span-2"><label className="label">Nom de l entreprise *</label><input className="input text-base font-medium" {...f("company_name")} placeholder="Nom de votre entreprise" /></div>
            <div className="md:col-span-2"><label className="label">Adresse complete</label><textarea className="input" rows={2} {...f("company_address")} placeholder="Rue, Ville, Code postal, Pays" /></div>
            <div><label className="label">Telephone</label><input className="input" {...f("company_phone")} placeholder="+216 XX XXX XXX" /></div>
            <div><label className="label">Email professionnel</label><input className="input" type="email" {...f("company_email")} placeholder="contact@entreprise.tn" /></div>
            <div><label className="label">Site web</label><input className="input" {...f("company_website")} placeholder="www.entreprise.tn" /></div>
            <div><label className="label">Devise</label>
              <select className="input" value={form.currency} onChange={e=>setForm({...form,currency:e.target.value})}>
                <option value="TND">TND — Dinar Tunisien</option>
                <option value="EUR">EUR — Euro</option>
                <option value="USD">USD — Dollar</option>
                <option value="MAD">MAD — Dirham Marocain</option>
                <option value="DZD">DZD — Dinar Algerien</option>
              </select>
            </div>
          </div>
        </div>
      )}

      {activeTab==="fiscal" && (
        <div className="space-y-4">
          <div className="card space-y-4">
            <h2 className="text-base font-semibold text-gray-900 dark:text-white">Informations fiscales</h2>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div><label className="label">Matricule fiscale</label><input className="input" {...f("tax_number")} placeholder="XXXXXXX/X/XXX/XXX" /></div>
              <div><label className="label">RNE</label><input className="input" {...f("rne")} placeholder="Registre national des entreprises" /></div>
            </div>
          </div>
          <div className="card space-y-4">
            <h2 className="text-base font-semibold text-gray-900 dark:text-white">Informations bancaires</h2>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div><label className="label">Banque</label><input className="input" {...f("bank_name")} placeholder="Nom de la banque" /></div>
              <div><label className="label">RIB</label><input className="input" {...f("bank_rib")} placeholder="XX XXX XXXXXXXXXXXXXXXX XX" /></div>
              <div className="md:col-span-2"><label className="label">IBAN</label><input className="input" {...f("bank_iban")} placeholder="TN59 XXXX XXXX XXXX XXXX XXXX" /></div>
            </div>
          </div>
        </div>
      )}

      {activeTab==="documents" && (
        <div className="space-y-4">
          <div className="card space-y-4">
            <h2 className="text-base font-semibold text-gray-900 dark:text-white">Pied de page — Factures & Devis</h2>
            <div>
              <label className="label">Texte de pied de page</label>
              <textarea className="input" rows={3} {...f("invoice_footer")} placeholder="Ex: Merci pour votre confiance. Paiement a 30 jours. Penalites de retard..." />
              <p className="text-xs text-gray-400 mt-1">Apparait en bas de chaque facture / devis genere en PDF</p>
            </div>
          </div>
          <div className="card space-y-4">
            <h2 className="text-base font-semibold text-gray-900 dark:text-white">Pied de page — Bons de Livraison</h2>
            <div>
              <label className="label">Texte de pied de page BL</label>
              <textarea className="input" rows={3} {...f("transfert_footer")} placeholder="Ex: Document non contractuel. Merci de verifier la marchandise a reception..." />
              <p className="text-xs text-gray-400 mt-1">Apparait en bas de chaque Bon de Livraison genere lors des transferts</p>
            </div>
          </div>
        </div>
      )}

      {activeTab==="inventaire" && (
        <div className="card space-y-5">
          <h2 className="text-base font-semibold text-gray-900 dark:text-white">Parametres inventaire & transferts</h2>

          <div className="flex items-center justify-between p-4 bg-gray-50 dark:bg-gray-800 rounded-xl">
            <div>
              <p className="font-medium text-gray-900 dark:text-white">Afficher les prix sur le BL</p>
              <p className="text-sm text-gray-500 mt-0.5">Si actif, les prix unitaires et le total apparaissent sur les Bons de Livraison</p>
            </div>
            <label className="relative inline-flex items-center cursor-pointer">
              <input type="checkbox" className="sr-only peer" {...fb("show_prices_on_bl")} />
              <div className="w-11 h-6 bg-gray-200 peer-focus:outline-none rounded-full peer dark:bg-gray-700 peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[' '] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-blue-600"></div>
            </label>
          </div>

          <div className="flex items-center justify-between p-4 bg-gray-50 dark:bg-gray-800 rounded-xl">
            <div>
              <p className="font-medium text-gray-900 dark:text-white">Depot obligatoire pour les lots</p>
              <p className="text-sm text-gray-500 mt-0.5">Exiger qu un depot soit selectionne lors de la creation d un lot</p>
            </div>
            <label className="relative inline-flex items-center cursor-pointer">
              <input type="checkbox" className="sr-only peer" {...fb("require_depot_on_lot")} />
              <div className="w-11 h-6 bg-gray-200 peer-focus:outline-none rounded-full peer dark:bg-gray-700 peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[' '] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-blue-600"></div>
            </label>
          </div>

          <div className="p-4 bg-blue-50 dark:bg-blue-900/20 rounded-xl border border-blue-200 dark:border-blue-800">
            <p className="text-sm text-blue-700 dark:text-blue-300 font-medium">Flux de transfert</p>
            <div className="flex items-center gap-3 mt-3 text-sm">
              <span className="px-3 py-1.5 bg-blue-600 text-white rounded-lg font-medium">🏭 Entrepot</span>
              <span className="text-gray-400">→</span>
              <span className="px-3 py-1.5 bg-purple-600 text-white rounded-lg font-medium">👤 Commercial</span>
              <span className="text-gray-400">→</span>
              <span className="px-3 py-1.5 bg-orange-600 text-white rounded-lg font-medium">🏪 POS</span>
            </div>
            <p className="text-xs text-blue-600 mt-2">Seuls Admin et Commercial peuvent effectuer des transferts</p>
          </div>
        </div>
      )}

      {activeTab==="logo" && (
        <div className="card space-y-4">
          <h2 className="text-base font-semibold text-gray-900 dark:text-white">Logo de l entreprise</h2>
          <p className="text-sm text-gray-500">Le logo apparait sur les factures, devis et bons de livraison generes en PDF.</p>
          {settings?.company_logo_path && (
            <div className="flex items-center gap-4 p-4 bg-gray-50 dark:bg-gray-800 rounded-xl">
              <div className="w-32 h-20 border border-gray-200 dark:border-gray-700 rounded-xl overflow-hidden flex items-center justify-center bg-white">
                <img src={"http://127.0.0.1:8800/uploads/logo/"+settings.company_logo_path.split("/").pop()+"?t="+Date.now()} alt="Logo actuel" className="max-w-full max-h-full object-contain" onError={e=>{e.target.style.display="none"}} />
              </div>
              <div>
                <p className="text-sm font-medium text-gray-700 dark:text-gray-300">Logo actuel</p>
                <p className="text-xs text-gray-400 mt-1">{settings.company_logo_path.split("/").pop()}</p>
              </div>
            </div>
          )}
          <div className="space-y-3">
            <div>
              <label className="label">Nouveau logo (JPG, PNG, SVG)</label>
              <input type="file" accept=".jpg,.jpeg,.png,.svg" onChange={e=>setLogoFile(e.target.files[0])} className="input py-1.5" />
              <p className="text-xs text-gray-400 mt-1">Recommande: 400x200px, fond transparent (PNG)</p>
            </div>
            {logoFile && (
              <button onClick={handleLogoUpload} disabled={uploadingLogo} className="btn-primary">
                {uploadingLogo ? "Upload en cours..." : "Uploader le logo"}
              </button>
            )}
          </div>
        </div>
      )}

      <div className="flex justify-end">
        <button onClick={handleSave} disabled={saving} className={"btn-primary min-w-[200px] py-3 " + (saved ? "bg-green-600 hover:bg-green-700" : "")}>
          {saving ? "Sauvegarde en cours..." : saved ? "✅ Parametres sauvegardes !" : "Sauvegarder les parametres"}
        </button>
      </div>
    </div>
  )
}
'''

# Write files
print("\n=== Backend files ===")
for path, content in backend_files.items():
    full_path = os.path.join(base_back, path)
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    with open(full_path, "w", encoding="utf-8") as f:
        f.write(content.strip())
    print(f"✅ {full_path}")

print("\n=== Frontend files ===")
for path, content in frontend_files.items():
    full_path = os.path.join(base_front, path)
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    with open(full_path, "w", encoding="utf-8") as f:
        f.write(content.strip())
    print(f"✅ {full_path}")

print("""
✅ Done!

STEPS:
1. Open Adminer and run the SQL in: backend/fix_migrate.sql
2. cd backend
3. python -c "
from app.database import Base, engine
from app.models.inventory import Depot, Transfert
from app.models.settings import CompanySettings
Base.metadata.create_all(bind=engine)
print('Tables OK')
"
4. python -m uvicorn main:app --reload --port 8800
""")