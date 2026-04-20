"""
STCRM v7.4 — FINANCE MODULE + FICHE DE PAIE + SIDEBAR FIX
Un seul fichier, tout inclus.

Contenu:
  - SQL migration: table finance_operations
  - backend/app/models/finance.py
  - backend/app/routes/finance.py
  - backend/app/utils/pdf_paie.py  (fiche de paie PDF canvas pur)
  - backend/app/routes/employee.py  (fix: endpoint /employes/liste + fiche de paie)
  - backend/main.py  (finance router inclus)
  - frontend/src/components/layout/Sidebar.jsx  (sans scrollbar, compact)
  - frontend/src/pages/resources/ResourcesList.jsx  (fix: charge les employés correctement)
  - frontend/src/pages/finance/FinanceList.jsx  (module finance complet)
  - frontend/src/App.jsx  (route finance ajoutée)

Exécuter depuis: C:\\server\\stcrcm_v7.4\\
> python stcrm_finance_fix.py
"""
import os

BASE  = os.path.dirname(os.path.abspath(__file__))
BACK  = os.path.join(BASE, "backend")
FRONT = os.path.join(BASE, "frontend", "src")

files = {}

# ════════════════════════════════════════════════════════════════════════
# SQL
# ════════════════════════════════════════════════════════════════════════
files["finance_migration.sql"] = r"""
USE stcrm2;

CREATE TABLE IF NOT EXISTS finance_operations (
  id          INT AUTO_INCREMENT PRIMARY KEY,
  type        ENUM('recette','depense') NOT NULL,
  categorie   VARCHAR(100) NOT NULL,
  montant     DECIMAL(12,3) NOT NULL,
  description TEXT NULL,
  date_op     DATE NOT NULL,
  reference   VARCHAR(100) NULL,
  user_id     INT NULL,
  notes       TEXT NULL,
  created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
);

SELECT 'Finance migration OK' AS status;
"""

# ════════════════════════════════════════════════════════════════════════
# BACKEND: models/finance.py
# ════════════════════════════════════════════════════════════════════════
files["backend/app/models/finance.py"] = '''
from sqlalchemy import Column, Integer, String, Text, Date, DateTime, Enum, ForeignKey, Numeric
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
import enum

class FinanceType(str, enum.Enum):
    recette = "recette"
    depense = "depense"

class FinanceOperation(Base):
    __tablename__ = "finance_operations"
    id          = Column(Integer, primary_key=True, index=True)
    type        = Column(Enum(FinanceType), nullable=False)
    categorie   = Column(String(100), nullable=False)
    montant     = Column(Numeric(12,3), nullable=False)
    description = Column(Text, nullable=True)
    date_op     = Column(Date, nullable=False)
    reference   = Column(String(100), nullable=True)
    user_id     = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    notes       = Column(Text, nullable=True)
    created_at  = Column(DateTime(timezone=True), server_default=func.now())
    user        = relationship("User")
'''

# ════════════════════════════════════════════════════════════════════════
# BACKEND: routes/finance.py
# ════════════════════════════════════════════════════════════════════════
files["backend/app/routes/finance.py"] = '''
from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, extract
from pydantic import BaseModel

from app.database import get_db
from app.models.finance import FinanceOperation, FinanceType
from app.models.user import User
from app.utils.auth import get_current_user

router = APIRouter(prefix="/finance", tags=["Finance"])

def _out(o):
    return {
        "id": o.id,
        "type": str(o.type.value if hasattr(o.type,"value") else o.type),
        "categorie": o.categorie,
        "montant": float(o.montant or 0),
        "description": o.description,
        "date_op": str(o.date_op),
        "reference": o.reference,
        "notes": o.notes,
        "user_id": o.user_id,
        "user_nom": o.user.full_name if o.user else None,
        "created_at": str(o.created_at),
    }

class OpCreate(BaseModel):
    type: str
    categorie: str
    montant: float
    description: Optional[str] = None
    date_op: date
    reference: Optional[str] = None
    notes: Optional[str] = None

class OpUpdate(BaseModel):
    type: Optional[str] = None
    categorie: Optional[str] = None
    montant: Optional[float] = None
    description: Optional[str] = None
    date_op: Optional[date] = None
    reference: Optional[str] = None
    notes: Optional[str] = None

@router.get("/")
def list_ops(
    page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
    type: Optional[str] = Query(None),
    categorie: Optional[str] = Query(None),
    date_debut: Optional[date] = Query(None),
    date_fin: Optional[date] = Query(None),
    search: Optional[str] = Query(None),
    db: Session = Depends(get_db), u: User = Depends(get_current_user)
):
    q = db.query(FinanceOperation)
    if type:        q = q.filter(FinanceOperation.type == type)
    if categorie:   q = q.filter(FinanceOperation.categorie.ilike(f"%{categorie}%"))
    if date_debut:  q = q.filter(FinanceOperation.date_op >= date_debut)
    if date_fin:    q = q.filter(FinanceOperation.date_op <= date_fin)
    if search:      q = q.filter(
        FinanceOperation.description.ilike(f"%{search}%") |
        FinanceOperation.reference.ilike(f"%{search}%") |
        FinanceOperation.categorie.ilike(f"%{search}%")
    )
    total = q.count()
    rows  = q.order_by(FinanceOperation.date_op.desc()).offset((page-1)*page_size).limit(page_size).all()
    return {"total": total, "page": page, "page_size": page_size, "results": [_out(o) for o in rows]}

@router.get("/stats")
def get_stats(
    annee: Optional[int] = Query(None),
    mois:  Optional[int] = Query(None),
    db: Session = Depends(get_db), u: User = Depends(get_current_user)
):
    q = db.query(FinanceOperation)
    if annee: q = q.filter(extract("year", FinanceOperation.date_op) == annee)
    if mois:  q = q.filter(extract("month", FinanceOperation.date_op) == mois)

    total_recettes = float(q.filter(FinanceOperation.type=="recette").with_entities(func.sum(FinanceOperation.montant)).scalar() or 0)
    total_depenses = float(q.filter(FinanceOperation.type=="depense").with_entities(func.sum(FinanceOperation.montant)).scalar() or 0)
    solde = total_recettes - total_depenses

    # Par catégorie
    by_cat = {}
    for o in q.all():
        t = str(o.type.value if hasattr(o.type,"value") else o.type)
        c = o.categorie
        key = f"{t}:{c}"
        by_cat[key] = by_cat.get(key,0) + float(o.montant or 0)
    cats = [{"type": k.split(":")[0], "categorie": k.split(":")[1], "total": v} for k,v in by_cat.items()]
    cats.sort(key=lambda x: -x["total"])

    # Par mois (12 derniers)
    from sqlalchemy import text
    monthly = db.execute(text("""
        SELECT DATE_FORMAT(date_op,'%Y-%m') as mois,
               type,
               SUM(montant) as total
        FROM finance_operations
        GROUP BY mois, type
        ORDER BY mois DESC
        LIMIT 24
    """)).fetchall()
    monthly_data = [{"mois": r[0], "type": r[1], "total": float(r[2] or 0)} for r in monthly]

    return {
        "total_recettes": total_recettes,
        "total_depenses": total_depenses,
        "solde": solde,
        "by_categorie": cats,
        "monthly": monthly_data,
    }

@router.get("/categories")
def get_categories(db: Session = Depends(get_db), u: User = Depends(get_current_user)):
    rows = db.query(FinanceOperation.categorie, FinanceOperation.type).distinct().all()
    recettes = sorted(set(r[0] for r in rows if str(r[1].value if hasattr(r[1],"value") else r[1])=="recette"))
    depenses = sorted(set(r[0] for r in rows if str(r[1].value if hasattr(r[1],"value") else r[1])=="depense"))
    return {"recettes": recettes, "depenses": depenses}

@router.post("/")
def create_op(body: OpCreate, db: Session = Depends(get_db), u: User = Depends(get_current_user)):
    o = FinanceOperation(
        type=body.type, categorie=body.categorie, montant=body.montant,
        description=body.description, date_op=body.date_op,
        reference=body.reference, notes=body.notes, user_id=u.id
    )
    db.add(o); db.commit(); db.refresh(o); return _out(o)

@router.put("/{oid}")
def update_op(oid: int, body: OpUpdate, db: Session = Depends(get_db), u: User = Depends(get_current_user)):
    o = db.query(FinanceOperation).filter(FinanceOperation.id==oid).first()
    if not o: raise HTTPException(404, "Introuvable")
    for k,v in body.model_dump(exclude_unset=True).items():
        if hasattr(o,k): setattr(o,k,v)
    db.commit(); db.refresh(o); return _out(o)

@router.delete("/{oid}")
def delete_op(oid: int, db: Session = Depends(get_db), u: User = Depends(get_current_user)):
    o = db.query(FinanceOperation).filter(FinanceOperation.id==oid).first()
    if not o: raise HTTPException(404, "Introuvable")
    db.delete(o); db.commit(); return {"message": "OK"}
'''

# ════════════════════════════════════════════════════════════════════════
# BACKEND: utils/pdf_paie.py  — canvas pur, zéro Paragraph
# ════════════════════════════════════════════════════════════════════════
files["backend/app/utils/pdf_paie.py"] = r'''
"""Fiche de paie PDF - canvas ReportLab pur"""
import io
from datetime import date as dt_date

def generate_fiche_paie(salary_id: int, db) -> bytes:
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.lib import colors

    from app.models.employee import Employee, EmployeeSalary
    from app.models.settings import CompanySettings

    sal = db.query(EmployeeSalary).filter(EmployeeSalary.id == salary_id).first()
    if not sal: raise ValueError(f"Salaire {salary_id} introuvable")
    emp = db.query(Employee).filter(Employee.id == sal.employee_id).first()
    if not emp: raise ValueError(f"Employé introuvable")
    company = db.query(CompanySettings).first()

    def gs(o, a, d=""): 
        try: v=getattr(o,a,None); return str(v) if v is not None else d
        except: return d

    co_name  = gs(company,"company_name","Mon Entreprise")
    co_addr  = gs(company,"company_address","")
    co_phone = gs(company,"company_phone","")
    co_email = gs(company,"company_email","")
    co_tax   = gs(company,"tax_number","")
    co_rne   = gs(company,"rne","")
    co_rib   = gs(company,"bank_rib","")
    co_bank  = gs(company,"bank_name","")
    currency = gs(company,"currency","TND")

    emp_name   = f"{emp.prenom} {emp.nom}"
    emp_mat    = emp.matricule or f"EMP-{emp.id:04d}"
    emp_poste  = emp.poste or "—"
    emp_dept   = emp.departement or "—"
    emp_cin    = emp.cin or "—"
    emp_addr   = emp.adresse or "—"
    emp_hire   = str(emp.date_embauche) if emp.date_embauche else "—"
    emp_contrat= str(emp.type_contrat.value if hasattr(emp.type_contrat,"value") else emp.type_contrat) if emp.type_contrat else "CDI"

    base       = float(sal.montant_base or 0)
    bonus      = float(sal.bonus or 0)
    deductions = float(sal.deductions or 0)
    net        = base + bonus - deductions
    mois_str   = str(sal.mois)[:7] if sal.mois else str(dt_date.today())[:7]

    C_DARK  = colors.HexColor("#0f172a")
    C_PRIM  = colors.HexColor("#2563eb")
    C_GREEN = colors.HexColor("#16a34a")
    C_RED   = colors.HexColor("#dc2626")
    C_GRAY  = colors.HexColor("#64748b")
    C_LIGHT = colors.HexColor("#f8fafc")
    C_BORD  = colors.HexColor("#e2e8f0")
    C_WHITE = colors.white
    C_NET   = colors.HexColor("#1d4ed8")

    buf = io.BytesIO()
    W, H = A4
    c = canvas.Canvas(buf, pagesize=A4)
    L = 15*mm; R = W-15*mm; CW = R-L

    # ── HEADER ─────────────────────────────────────────────────────
    c.setFillColor(C_PRIM)
    c.rect(0, H-30*mm, W, 30*mm, fill=1, stroke=0)
    c.setFillColor(C_WHITE)
    c.setFont("Helvetica-Bold", 17)
    c.drawString(L, H-12*mm, co_name)
    c.setFont("Helvetica", 8)
    info = "  |  ".join([x for x in [co_addr, f"Tél: {co_phone}" if co_phone else "", co_email] if x])
    c.drawString(L, H-19*mm, info[:85])
    if co_tax or co_rne:
        c.drawString(L, H-25*mm, "  |  ".join([x for x in [f"MF: {co_tax}" if co_tax else "", f"RNE: {co_rne}" if co_rne else ""] if x]))
    c.setFont("Helvetica-Bold", 14)
    c.drawRightString(R, H-12*mm, "BULLETIN DE PAIE")
    c.setFont("Helvetica", 10)
    c.drawRightString(R, H-20*mm, f"Période : {mois_str}")
    c.setFont("Helvetica", 8)
    c.drawRightString(R, H-26*mm, f"Édité le : {dt_date.today().strftime('%d/%m/%Y')}")

    y = H-36*mm

    # ── EMPLOYEE INFO BOX ────────────────────────────────────────────
    bh = 32*mm
    c.setFillColor(C_LIGHT); c.setStrokeColor(C_BORD)
    c.rect(L, y-bh, CW, bh, fill=1, stroke=1)

    # Left col
    c.setFont("Helvetica-Bold", 9); c.setFillColor(C_PRIM)
    c.drawString(L+3*mm, y-5*mm, "INFORMATIONS EMPLOYÉ")
    rows_l = [
        ("Nom complet",  emp_name),
        ("Matricule",    emp_mat),
        ("Poste",        emp_poste),
        ("Département",  emp_dept),
    ]
    c.setFont("Helvetica", 8); yl = y-11*mm
    for lbl, val in rows_l:
        c.setFillColor(C_GRAY); c.drawString(L+3*mm, yl, lbl+":")
        c.setFillColor(C_DARK); c.drawString(L+32*mm, yl, val[:30]); yl -= 5*mm

    # Right col
    mid = L + CW*0.52
    c.setFont("Helvetica-Bold", 9); c.setFillColor(C_PRIM)
    c.drawString(mid, y-5*mm, "CONTRAT")
    rows_r = [
        ("CIN",          emp_cin),
        ("Type contrat", emp_contrat.upper()),
        ("Date embauche",emp_hire),
        ("Adresse",      emp_addr[:28] if emp_addr!="—" else "—"),
    ]
    c.setFont("Helvetica", 8); yr = y-11*mm
    for lbl, val in rows_r:
        c.setFillColor(C_GRAY); c.drawString(mid, yr, lbl+":")
        c.setFillColor(C_DARK); c.drawString(mid+28*mm, yr, val[:28]); yr -= 5*mm

    y -= bh + 7*mm

    # ── TABLEAU RÉMUNÉRATION ────────────────────────────────────────
    c.setFont("Helvetica-Bold", 9); c.setFillColor(C_DARK)
    c.drawString(L, y, "DÉTAIL DE LA RÉMUNÉRATION")
    y -= 6*mm

    # En-tête tableau
    cols = [CW*0.55, CW*0.22, CW*0.23]
    cx   = [L, L+cols[0], L+cols[0]+cols[1]]
    rh   = 8*mm
    c.setFillColor(C_DARK); c.rect(L, y-rh, CW, rh, fill=1, stroke=0)
    c.setFillColor(C_WHITE); c.setFont("Helvetica-Bold", 8.5)
    for i,(hdr,w,x) in enumerate(zip(["Libellé","Base","Montant"],cols,cx)):
        if i==0: c.drawString(x+3*mm, y-rh/2-1.5*mm, hdr)
        else:    c.drawRightString(x+w-3*mm, y-rh/2-1.5*mm, hdr)
    y -= rh

    def row(label, val_base, val_mont, color=C_DARK, bold=False, bg=None):
        nonlocal y
        rh2 = 7*mm
        if bg:
            c.setFillColor(bg); c.rect(L, y-rh2, CW, rh2, fill=1, stroke=0)
        c.setStrokeColor(C_BORD); c.line(L, y-rh2, R, y-rh2)
        fnt = "Helvetica-Bold" if bold else "Helvetica"
        c.setFont(fnt, 8); c.setFillColor(color)
        c.drawString(cx[0]+3*mm, y-rh2/2-1.5*mm, label)
        c.drawRightString(cx[1]+cols[1]-3*mm, y-rh2/2-1.5*mm, val_base)
        c.drawRightString(cx[2]+cols[2]-3*mm, y-rh2/2-1.5*mm, val_mont)
        y -= rh2

    fmt = lambda v: f"{v:,.3f} {currency}"

    # Salaire de base
    c.setFillColor(C_LIGHT); c.rect(L, y-7*mm, CW, 5.5*mm, fill=0, stroke=0)
    c.setFont("Helvetica-Bold", 7.5); c.setFillColor(C_GRAY)
    c.drawString(L+3*mm, y-5.5*mm, "─── GAINS ─────────────────────────────────────────────────────")
    y -= 7*mm

    row("Salaire de base",                   "1 mois",  fmt(base),  bg=colors.HexColor("#eff6ff"))
    if bonus > 0:
        row(f"Bonus / Prime",                "",        fmt(bonus), color=C_GREEN, bg=colors.HexColor("#f0fdf4"))

    # Ligne total brut
    c.setStrokeColor(C_PRIM); c.setLineWidth(0.8)
    c.line(L, y, R, y); c.setLineWidth(0.5)
    row("TOTAL BRUT", "", fmt(base+bonus), color=C_PRIM, bold=True, bg=colors.HexColor("#dbeafe"))

    y -= 4*mm
    c.setFont("Helvetica-Bold", 7.5); c.setFillColor(C_GRAY)
    c.drawString(L+3*mm, y-5.5*mm, "─── DÉDUCTIONS ──────────────────────────────────────────────")
    y -= 7*mm

    if deductions > 0:
        row("Déductions / Retenues",          "",        fmt(deductions), color=C_RED, bg=colors.HexColor("#fef2f2"))
    else:
        row("Déductions",                    "",        fmt(0),          color=C_GRAY)

    # ── NET À PAYER ──────────────────────────────────────────────────
    y -= 5*mm
    net_h = 14*mm
    c.setFillColor(C_NET); c.roundRect(L, y-net_h, CW, net_h, 3*mm, fill=1, stroke=0)
    c.setFillColor(C_WHITE)
    c.setFont("Helvetica-Bold", 12)
    c.drawString(L+5*mm, y-9*mm, "NET À PAYER")
    c.setFont("Helvetica-Bold", 15)
    c.drawRightString(R-5*mm, y-9.5*mm, fmt(net))
    y -= net_h + 8*mm

    # ── RÉCAP ────────────────────────────────────────────────────────
    recap_h = 16*mm
    c.setFillColor(C_LIGHT); c.setStrokeColor(C_BORD)
    c.rect(L, y-recap_h, CW, recap_h, fill=1, stroke=1)
    c.setFont("Helvetica-Bold", 8); c.setFillColor(C_GRAY)
    c.drawString(L+3*mm, y-5*mm, "Récapitulatif")
    c.setFont("Helvetica", 8)
    recap = [
        (f"Salaire brut: {fmt(base+bonus)}", f"Déductions: {fmt(deductions)}", f"Net: {fmt(net)}"),
    ]
    c.setFillColor(C_DARK)
    rx = L+3*mm
    for r_ in recap:
        for i,t in enumerate(r_):
            c.drawString(rx + i*CW/3, y-11*mm, t)
    if co_bank or co_rib:
        c.setFillColor(C_GRAY); c.setFont("Helvetica",7.5)
        c.drawString(L+3*mm, y-recap_h+3*mm, f"Virement: {co_bank or ''} {'— RIB: '+co_rib if co_rib else ''}")
    y -= recap_h + 8*mm

    # ── SIGNATURES ───────────────────────────────────────────────────
    sw = CW/2 - 5*mm
    for i,(title,name) in enumerate([("Employeur",co_name),("Employé(e)",emp_name)]):
        bx = L + i*(sw+10*mm)
        c.setFillColor(C_LIGHT); c.setStrokeColor(C_BORD)
        c.rect(bx, y-22*mm, sw, 22*mm, fill=1, stroke=1)
        c.setFont("Helvetica-Bold", 8); c.setFillColor(C_GRAY)
        c.drawString(bx+3*mm, y-5*mm, title)
        c.setFont("Helvetica", 8); c.setFillColor(C_DARK)
        c.drawString(bx+3*mm, y-10*mm, name[:30])
        c.setStrokeColor(C_BORD)
        c.line(bx+3*mm, y-17*mm, bx+sw-3*mm, y-17*mm)
        c.setFont("Helvetica", 7); c.setFillColor(C_GRAY)
        c.drawString(bx+3*mm, y-20*mm, "Signature & cachet")
    y -= 27*mm

    # ── FOOTER ───────────────────────────────────────────────────────
    c.setStrokeColor(C_BORD); c.line(L, 20*mm, R, 20*mm)
    c.setFont("Helvetica", 7); c.setFillColor(C_GRAY)
    c.drawCentredString(W/2, 14*mm, f"Bulletin de paie officiel — {co_name} — {mois_str}")
    c.drawCentredString(W/2, 10*mm, "Document confidentiel — STCRM v7.4")

    c.save(); buf.seek(0); return buf.read()
'''

# ════════════════════════════════════════════════════════════════════════
# BACKEND: routes/employee.py  (FIX + /liste + /salaires/{sid}/paie)
# ════════════════════════════════════════════════════════════════════════
files["backend/app/routes/employee.py"] = r'''
import os, uuid, io
from datetime import date
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, Form
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.database import get_db
from app.models.employee import (
    Employee, EmployeeSalary, EmployeeDocument, Resource, ResourceAssignment,
    ContratType, EmployeeStatut, DocType, ResourceType, ResourceStatut
)
from app.models.user import User
from app.models.transaction import Transaction
from app.utils.auth import get_current_user, get_current_admin

router     = APIRouter(prefix="/employes",  tags=["Employés"])
res_router = APIRouter(prefix="/ressources", tags=["Ressources"])

UPLOAD_EMP = os.path.join("uploads", "employes")
ALLOWED    = ["application/pdf","image/jpeg","image/png","image/jpg","image/webp",
               "application/msword",
               "application/vnd.openxmlformats-officedocument.wordprocessingml.document"]

# ── helpers ──────────────────────────────────────────────────────────────
def _s(v): return str(v) if v is not None else None
def _f(v): return float(v) if v is not None else 0.0

def _emp_out(e: Employee, db: Session):
    sal = e.salaires[0] if e.salaires else None
    active_res = [a for a in e.assignments if a.date_fin is None or a.date_fin >= date.today()]
    linked_user = None
    if e.user:
        linked_user = {"id": e.user.id, "full_name": e.user.full_name,
                       "email": e.user.email, "is_admin": bool(e.user.is_admin),
                       "is_commercial": bool(getattr(e.user,"is_commercial",False))}
    return {
        "id": e.id, "matricule": e.matricule,
        "nom": e.nom, "prenom": e.prenom,
        "date_naissance": _s(e.date_naissance), "cin": e.cin, "cin_expiry": _s(e.cin_expiry),
        "photo_path": e.photo_path, "poste": e.poste, "departement": e.departement,
        "date_embauche": _s(e.date_embauche),
        "type_contrat": _s(e.type_contrat.value if hasattr(e.type_contrat,"value") else e.type_contrat),
        "statut": _s(e.statut.value if hasattr(e.statut,"value") else e.statut),
        "telephone": e.telephone, "email": e.email, "adresse": e.adresse,
        "contact_urgence": e.contact_urgence, "tel_urgence": e.tel_urgence,
        "notes": e.notes, "user_id": e.user_id, "linked_user": linked_user,
        "created_at": _s(e.created_at),
        "salaire_actuel": {
            "id": sal.id, "montant_base": _f(sal.montant_base),
            "bonus": _f(sal.bonus), "deductions": _f(sal.deductions),
            "net": _f(sal.montant_base)+_f(sal.bonus)-_f(sal.deductions),
            "mois": _s(sal.mois)
        } if sal else None,
        "nb_documents": len(e.documents),
        "nb_ressources_actives": len(active_res),
    }

def _sal_out(s):
    return {
        "id": s.id, "employee_id": s.employee_id,
        "montant_base": _f(s.montant_base), "bonus": _f(s.bonus),
        "deductions": _f(s.deductions),
        "net": _f(s.montant_base)+_f(s.bonus)-_f(s.deductions),
        "mois": _s(s.mois), "notes": s.notes, "created_at": _s(s.created_at)
    }

def _doc_out(d):
    return {
        "id": d.id, "employee_id": d.employee_id,
        "type": _s(d.type.value if hasattr(d.type,"value") else d.type),
        "nom": d.nom, "fichier_path": d.fichier_path, "fichier_nom": d.fichier_nom,
        "date_expiry": _s(d.date_expiry), "notes": d.notes, "created_at": _s(d.created_at)
    }

def _res_out(r, db: Session):
    active = db.query(ResourceAssignment).filter(
        ResourceAssignment.resource_id==r.id, ResourceAssignment.date_fin==None
    ).first()
    emp_info = None
    if active:
        e = db.query(Employee).filter(Employee.id==active.employee_id).first()
        if e: emp_info = {
            "assignment_id": active.id,
            "employee_id": e.id,
            "prenom": e.prenom, "nom": e.nom, "poste": e.poste,
            "date_debut": _s(active.date_debut)
        }
    return {
        "id": r.id,
        "type": _s(r.type.value if hasattr(r.type,"value") else r.type),
        "nom": r.nom, "description": r.description, "numero_serie": r.numero_serie,
        "immatriculation": r.immatriculation, "marque": r.marque, "modele": r.modele,
        "annee": r.annee,
        "statut": _s(r.statut.value if hasattr(r.statut,"value") else r.statut),
        "notes": r.notes, "created_at": _s(r.created_at),
        "assigned_to": emp_info
    }

def _asgn_out(a):
    return {"id":a.id,"resource_id":a.resource_id,"employee_id":a.employee_id,
            "date_debut":_s(a.date_debut),"date_fin":_s(a.date_fin),
            "notes":a.notes,"created_at":_s(a.created_at)}

def _gen_mat(db):
    y = date.today().year
    c = db.query(Employee).filter(Employee.matricule.like(f"EMP-{y}-%")).count()
    return f"EMP-{y}-{str(c+1).zfill(4)}"

# ════════════════════════════════════════════════════════════════════════
# SCHEMAS
# ════════════════════════════════════════════════════════════════════════
class EmployeeCreate(BaseModel):
    nom:str; prenom:str
    user_id:Optional[int]=None; matricule:Optional[str]=None
    date_naissance:Optional[date]=None; cin:Optional[str]=None; cin_expiry:Optional[date]=None
    poste:Optional[str]=None; departement:Optional[str]=None; date_embauche:Optional[date]=None
    type_contrat:Optional[str]="cdi"; telephone:Optional[str]=None; email:Optional[str]=None
    adresse:Optional[str]=None; contact_urgence:Optional[str]=None
    tel_urgence:Optional[str]=None; notes:Optional[str]=None

class EmployeeUpdate(BaseModel):
    nom:Optional[str]=None; prenom:Optional[str]=None
    user_id:Optional[int]=None; matricule:Optional[str]=None
    date_naissance:Optional[date]=None; cin:Optional[str]=None; cin_expiry:Optional[date]=None
    poste:Optional[str]=None; departement:Optional[str]=None; date_embauche:Optional[date]=None
    type_contrat:Optional[str]=None; statut:Optional[str]=None
    telephone:Optional[str]=None; email:Optional[str]=None; adresse:Optional[str]=None
    contact_urgence:Optional[str]=None; tel_urgence:Optional[str]=None; notes:Optional[str]=None

class SalaryCreate(BaseModel):
    montant_base:float; bonus:Optional[float]=0; deductions:Optional[float]=0
    mois:date; notes:Optional[str]=None

class ResourceCreate(BaseModel):
    type:str="equipement"; nom:str; description:Optional[str]=None
    numero_serie:Optional[str]=None; immatriculation:Optional[str]=None
    marque:Optional[str]=None; modele:Optional[str]=None
    annee:Optional[int]=None; notes:Optional[str]=None

class ResourceUpdate(BaseModel):
    type:Optional[str]=None; nom:Optional[str]=None; description:Optional[str]=None
    numero_serie:Optional[str]=None; immatriculation:Optional[str]=None
    marque:Optional[str]=None; modele:Optional[str]=None
    annee:Optional[int]=None; statut:Optional[str]=None; notes:Optional[str]=None

class AssignBody(BaseModel):
    employee_id:int; date_debut:date
    date_fin:Optional[date]=None; notes:Optional[str]=None

# ════════════════════════════════════════════════════════════════════════
# EMPLOYEES ROUTES
# ════════════════════════════════════════════════════════════════════════

# ENDPOINT CRITIQUE: liste simplifiée pour les selects d'autres modules
@router.get("/liste")
def liste_employes_simple(
    db: Session = Depends(get_db), u: User = Depends(get_current_user)
):
    """Endpoint léger pour peupler les <select> dans d'autres modules"""
    rows = db.query(Employee).filter(Employee.statut == EmployeeStatut.actif).order_by(Employee.nom).all()
    return [{"id": e.id, "nom": e.nom, "prenom": e.prenom,
             "poste": e.poste, "departement": e.departement,
             "matricule": e.matricule} for e in rows]

@router.get("/")
def list_employees(
    page:int=Query(1,ge=1), page_size:int=Query(20,ge=1,le=100),
    search:Optional[str]=Query(None), statut:Optional[str]=Query(None),
    departement:Optional[str]=Query(None),
    db:Session=Depends(get_db), u:User=Depends(get_current_user)
):
    q = db.query(Employee)
    if search: q=q.filter(Employee.nom.ilike(f"%{search}%")|Employee.prenom.ilike(f"%{search}%")|Employee.matricule.ilike(f"%{search}%")|Employee.poste.ilike(f"%{search}%")|Employee.cin.ilike(f"%{search}%"))
    if statut:      q=q.filter(Employee.statut==statut)
    if departement: q=q.filter(Employee.departement.ilike(f"%{departement}%"))
    total=q.count()
    return {"total":total,"page":page,"page_size":page_size,
            "results":[_emp_out(e,db) for e in q.order_by(Employee.nom).offset((page-1)*page_size).limit(page_size).all()]}

@router.get("/{eid}")
def get_employee(eid:int, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    e=db.query(Employee).filter(Employee.id==eid).first()
    if not e: raise HTTPException(404,"Employé introuvable")
    return _emp_out(e,db)

@router.post("/")
def create_employee(body:EmployeeCreate, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    if not u.is_admin: raise HTTPException(403,"Admin requis")
    mat=body.matricule or _gen_mat(db)
    e=Employee(matricule=mat,nom=body.nom,prenom=body.prenom,user_id=body.user_id,
               date_naissance=body.date_naissance,cin=body.cin,cin_expiry=body.cin_expiry,
               poste=body.poste,departement=body.departement,date_embauche=body.date_embauche,
               type_contrat=body.type_contrat,telephone=body.telephone,email=body.email,
               adresse=body.adresse,contact_urgence=body.contact_urgence,
               tel_urgence=body.tel_urgence,notes=body.notes,statut=EmployeeStatut.actif)
    db.add(e); db.commit(); db.refresh(e); return _emp_out(e,db)

@router.put("/{eid}")
def update_employee(eid:int, body:EmployeeUpdate, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    if not u.is_admin: raise HTTPException(403,"Admin requis")
    e=db.query(Employee).filter(Employee.id==eid).first()
    if not e: raise HTTPException(404,"Introuvable")
    for k,v in body.model_dump(exclude_unset=True).items():
        if hasattr(e,k): setattr(e,k,v)
    db.commit(); db.refresh(e); return _emp_out(e,db)

@router.delete("/{eid}")
def delete_employee(eid:int, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    if not u.is_admin: raise HTTPException(403,"Admin requis")
    e=db.query(Employee).filter(Employee.id==eid).first()
    if not e: raise HTTPException(404,"Introuvable")
    db.delete(e); db.commit(); return {"message":"Employé supprimé"}

@router.post("/{eid}/photo")
async def upload_photo(eid:int, file:UploadFile=File(...), db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    if not u.is_admin: raise HTTPException(403,"Admin requis")
    e=db.query(Employee).filter(Employee.id==eid).first()
    if not e: raise HTTPException(404,"Introuvable")
    if file.content_type not in ["image/jpeg","image/png","image/jpg","image/webp"]: raise HTTPException(400,"Image requise")
    d=os.path.join(UPLOAD_EMP,str(eid)); os.makedirs(d,exist_ok=True)
    ext=file.filename.rsplit(".",1)[-1] if "." in file.filename else "jpg"
    path=os.path.join(d,f"photo.{ext}")
    with open(path,"wb") as f: f.write(await file.read())
    e.photo_path=path; db.commit()
    return {"path":path}

# ── Salaires ─────────────────────────────────────────────────────────
@router.get("/{eid}/salaires")
def get_salaires(eid:int, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    e=db.query(Employee).filter(Employee.id==eid).first()
    if not e: raise HTTPException(404,"Introuvable")
    return [_sal_out(s) for s in e.salaires]

@router.post("/{eid}/salaires")
def add_salaire(eid:int, body:SalaryCreate, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    if not u.is_admin: raise HTTPException(403,"Admin requis")
    e=db.query(Employee).filter(Employee.id==eid).first()
    if not e: raise HTTPException(404,"Introuvable")
    s=EmployeeSalary(employee_id=eid,montant_base=body.montant_base,
                     bonus=body.bonus or 0,deductions=body.deductions or 0,
                     mois=body.mois,notes=body.notes)
    db.add(s); db.commit(); db.refresh(s); return _sal_out(s)

@router.delete("/{eid}/salaires/{sid}")
def del_salaire(eid:int, sid:int, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    if not u.is_admin: raise HTTPException(403,"Admin requis")
    s=db.query(EmployeeSalary).filter(EmployeeSalary.id==sid,EmployeeSalary.employee_id==eid).first()
    if not s: raise HTTPException(404,"Introuvable")
    db.delete(s); db.commit(); return {"message":"OK"}

# ── FICHE DE PAIE PDF ─────────────────────────────────────────────────
@router.get("/{eid}/salaires/{sid}/paie")
def get_fiche_paie(eid:int, sid:int, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    from app.utils.pdf_paie import generate_fiche_paie
    try:
        pdf  = generate_fiche_paie(sid, db)
        e    = db.query(Employee).filter(Employee.id==eid).first()
        s    = db.query(EmployeeSalary).filter(EmployeeSalary.id==sid).first()
        mois = str(s.mois)[:7] if s and s.mois else "paie"
        name = f"paie_{e.matricule or eid}_{mois}.pdf" if e else f"paie_{sid}.pdf"
        return StreamingResponse(io.BytesIO(pdf), media_type="application/pdf",
            headers={"Content-Disposition": f'inline; filename="{name}"',
                     "Content-Length": str(len(pdf)),
                     "Access-Control-Expose-Headers": "Content-Disposition"})
    except ValueError as err:
        raise HTTPException(404, str(err))
    except Exception as err:
        import traceback; traceback.print_exc()
        raise HTTPException(500, f"Erreur PDF fiche de paie: {err}")

# ── Documents ─────────────────────────────────────────────────────────
@router.get("/{eid}/documents")
def get_docs(eid:int, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    e=db.query(Employee).filter(Employee.id==eid).first()
    if not e: raise HTTPException(404,"Introuvable")
    return [_doc_out(d) for d in e.documents]

@router.post("/{eid}/documents")
async def upload_doc(
    eid:int,
    nom:str=Form(...), type:str=Form("autre"),
    date_expiry:Optional[str]=Form(None), notes:Optional[str]=Form(None),
    fichier:UploadFile=File(...),
    db:Session=Depends(get_db), u:User=Depends(get_current_user)
):
    if not u.is_admin: raise HTTPException(403,"Admin requis")
    e=db.query(Employee).filter(Employee.id==eid).first()
    if not e: raise HTTPException(404,"Introuvable")
    if fichier.content_type not in ALLOWED: raise HTTPException(400,"Type non autorisé")
    d=os.path.join(UPLOAD_EMP,str(eid),"docs"); os.makedirs(d,exist_ok=True)
    ext=fichier.filename.rsplit(".",1)[-1] if "." in fichier.filename else "pdf"
    fname=f"{uuid.uuid4()}.{ext}"; path=os.path.join(d,fname)
    with open(path,"wb") as f: f.write(await fichier.read())
    exp=None
    if date_expiry and date_expiry.strip():
        try: exp=date.fromisoformat(date_expiry)
        except: pass
    doc=EmployeeDocument(employee_id=eid,type=type,nom=nom,fichier_path=path,
                         fichier_nom=fichier.filename,date_expiry=exp,notes=notes)
    db.add(doc); db.commit(); db.refresh(doc); return _doc_out(doc)

@router.get("/{eid}/documents/{did}/telecharger")
def dl_doc(eid:int, did:int, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    d=db.query(EmployeeDocument).filter(EmployeeDocument.id==did,EmployeeDocument.employee_id==eid).first()
    if not d: raise HTTPException(404,"Introuvable")
    if not os.path.exists(d.fichier_path): raise HTTPException(404,"Fichier manquant")
    return FileResponse(d.fichier_path,filename=d.fichier_nom)

@router.delete("/{eid}/documents/{did}")
def del_doc(eid:int, did:int, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    if not u.is_admin: raise HTTPException(403,"Admin requis")
    d=db.query(EmployeeDocument).filter(EmployeeDocument.id==did,EmployeeDocument.employee_id==eid).first()
    if not d: raise HTTPException(404,"Introuvable")
    if os.path.exists(d.fichier_path): os.remove(d.fichier_path)
    db.delete(d); db.commit(); return {"message":"OK"}

# ── Activité ──────────────────────────────────────────────────────────
@router.get("/{eid}/activite")
def get_activite(eid:int, page:int=Query(1,ge=1), page_size:int=Query(20,ge=1,le=100),
                 db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    e=db.query(Employee).filter(Employee.id==eid).first()
    if not e: raise HTTPException(404,"Introuvable")
    if not e.user_id:
        return {"total":0,"page":page,"page_size":page_size,"results":[],"message":"Aucun compte lié"}
    q=db.query(Transaction).filter(Transaction.user_id==e.user_id)
    total=q.count()
    rows=q.order_by(Transaction.created_at.desc()).offset((page-1)*page_size).limit(page_size).all()
    def tout(t): return {"id":t.id,"type":str(t.type.value if hasattr(t.type,"value") else t.type),"description":t.description,"montant":t.montant,"reference_type":t.reference_type,"reference_id":t.reference_id,"client_id":t.client_id,"created_at":str(t.created_at)}
    return {"total":total,"page":page,"page_size":page_size,"results":[tout(t) for t in rows]}

# ── Ressources d'un employé ───────────────────────────────────────────
@router.get("/{eid}/ressources")
def emp_resources(eid:int, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    rows=db.query(ResourceAssignment).filter(ResourceAssignment.employee_id==eid).order_by(ResourceAssignment.date_debut.desc()).all()
    result=[]
    for a in rows:
        r=db.query(Resource).filter(Resource.id==a.resource_id).first()
        if r:
            result.append({"assignment_id":a.id,"resource_id":r.id,
                "type":_s(r.type.value if hasattr(r.type,"value") else r.type),
                "nom":r.nom,"marque":r.marque,"modele":r.modele,
                "immatriculation":r.immatriculation,"numero_serie":r.numero_serie,
                "date_debut":_s(a.date_debut),"date_fin":_s(a.date_fin),
                "actif":a.date_fin is None,"notes":a.notes})
    return result

# ════════════════════════════════════════════════════════════════════════
# RESOURCES ROUTES
# ════════════════════════════════════════════════════════════════════════
@res_router.get("/")
def list_resources(
    page:int=Query(1,ge=1), page_size:int=Query(20,ge=1,le=100),
    search:Optional[str]=Query(None), type:Optional[str]=Query(None), statut:Optional[str]=Query(None),
    db:Session=Depends(get_db), u:User=Depends(get_current_user)
):
    q=db.query(Resource)
    if search: q=q.filter(Resource.nom.ilike(f"%{search}%")|Resource.immatriculation.ilike(f"%{search}%")|Resource.numero_serie.ilike(f"%{search}%"))
    if type:   q=q.filter(Resource.type==type)
    if statut: q=q.filter(Resource.statut==statut)
    total=q.count()
    return {"total":total,"page":page,"page_size":page_size,
            "results":[_res_out(r,db) for r in q.order_by(Resource.nom).offset((page-1)*page_size).limit(page_size).all()]}

@res_router.get("/{rid}")
def get_resource(rid:int, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    r=db.query(Resource).filter(Resource.id==rid).first()
    if not r: raise HTTPException(404,"Introuvable")
    hist=db.query(ResourceAssignment).filter(ResourceAssignment.resource_id==rid).order_by(ResourceAssignment.date_debut.desc()).all()
    out=_res_out(r,db)
    out["historique"]=[]
    for a in hist:
        e=db.query(Employee).filter(Employee.id==a.employee_id).first()
        out["historique"].append({"id":a.id,"employee_id":a.employee_id,
            "employee_nom":f"{e.prenom} {e.nom}" if e else "?",
            "employee_poste":e.poste if e else None,
            "date_debut":_s(a.date_debut),"date_fin":_s(a.date_fin),"notes":a.notes})
    return out

@res_router.post("/")
def create_resource(body:ResourceCreate, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    if not u.is_admin: raise HTTPException(403,"Admin requis")
    r=Resource(**body.model_dump()); db.add(r); db.commit(); db.refresh(r)
    return _res_out(r,db)

@res_router.put("/{rid}")
def update_resource(rid:int, body:ResourceUpdate, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    if not u.is_admin: raise HTTPException(403,"Admin requis")
    r=db.query(Resource).filter(Resource.id==rid).first()
    if not r: raise HTTPException(404,"Introuvable")
    for k,v in body.model_dump(exclude_unset=True).items():
        if hasattr(r,k): setattr(r,k,v)
    db.commit(); db.refresh(r); return _res_out(r,db)

@res_router.delete("/{rid}")
def delete_resource(rid:int, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    if not u.is_admin: raise HTTPException(403,"Admin requis")
    r=db.query(Resource).filter(Resource.id==rid).first()
    if not r: raise HTTPException(404,"Introuvable")
    db.delete(r); db.commit(); return {"message":"OK"}

@res_router.post("/{rid}/affecter")
def assign_resource(rid:int, body:AssignBody, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    if not u.is_admin: raise HTTPException(403,"Admin requis")
    r=db.query(Resource).filter(Resource.id==rid).first()
    if not r: raise HTTPException(404,"Ressource introuvable")
    if not db.query(Employee).filter(Employee.id==body.employee_id).first():
        raise HTTPException(404,"Employé introuvable")
    active=db.query(ResourceAssignment).filter(ResourceAssignment.resource_id==rid,ResourceAssignment.date_fin==None).first()
    if active: active.date_fin=body.date_debut
    a=ResourceAssignment(resource_id=rid,employee_id=body.employee_id,
                         date_debut=body.date_debut,date_fin=body.date_fin,notes=body.notes)
    db.add(a); r.statut=ResourceStatut.assigne; db.commit(); db.refresh(a)
    return _asgn_out(a)

@res_router.post("/assignments/{aid}/retourner")
def return_resource(aid:int, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    if not u.is_admin: raise HTTPException(403,"Admin requis")
    a=db.query(ResourceAssignment).filter(ResourceAssignment.id==aid).first()
    if not a: raise HTTPException(404,"Introuvable")
    a.date_fin=date.today()
    r=db.query(Resource).filter(Resource.id==a.resource_id).first()
    if r: r.statut=ResourceStatut.disponible
    db.commit()
    return {"message":"Ressource retournée","date_fin":str(date.today())}
'''

# ════════════════════════════════════════════════════════════════════════
# BACKEND: main.py
# ════════════════════════════════════════════════════════════════════════
files["backend/main.py"] = '''
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.config import settings
from app.database import Base, engine
from app.routes.auth        import router as auth_router
from app.routes.admin       import router as admin_router
from app.routes.client      import router as client_router
from app.routes.overview    import router as overview_router
from app.routes.inventory   import router as inventory_router
from app.routes.invoice     import router as invoice_router
from app.routes.ticket      import router as ticket_router
from app.routes.document    import router as document_router
from app.routes.transaction import router as transaction_router
from app.routes.settings    import router as settings_router
from app.routes.employee    import router as employee_router
from app.routes.employee    import res_router
from app.routes.finance     import router as finance_router

Base.metadata.create_all(bind=engine)

app = FastAPI(title="STCRM API", version="7.4.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for d in [settings.UPLOAD_DIR,
          os.path.join("uploads","employes"),
          os.path.join("uploads","logo")]:
    os.makedirs(d, exist_ok=True)

app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")

app.include_router(auth_router)
app.include_router(admin_router)
app.include_router(client_router)
app.include_router(overview_router)
app.include_router(inventory_router)
app.include_router(invoice_router)
app.include_router(ticket_router)
app.include_router(document_router)
app.include_router(transaction_router)
app.include_router(settings_router)
app.include_router(employee_router)
app.include_router(res_router)
app.include_router(finance_router)

@app.get("/")
def root():
    return {"message": "STCRM API v7.4"}
'''

# ════════════════════════════════════════════════════════════════════════
# FRONTEND: Sidebar.jsx  (no scrollbar, compact, auto-fit)
# ════════════════════════════════════════════════════════════════════════
files["frontend/src/components/layout/Sidebar.jsx"] = r"""
import { useEffect } from "react"
import { NavLink, useNavigate, useLocation } from "react-router-dom"
import useAuthStore from "../../store/authStore"

const _ev = {}
export const sidebarEvents = {
  on:   (e,cb) => { if(!_ev[e])_ev[e]=[]; _ev[e].push(cb) },
  off:  (e,cb) => { if(_ev[e])_ev[e]=_ev[e].filter(f=>f!==cb) },
  emit: (e)    => { if(_ev[e])_ev[e].forEach(cb=>cb()) },
}

// Navigation items grouped — icons only when collapsed
const SECTIONS = [
  { items: [{ to:"/", exact:true, icon:"📊", label:"Dashboard" }] },
  { label:"Clients", items: [
    { to:"/clients",  icon:"👥", label:"Clients" },
    { action:"new-client", path:"/clients", icon:"➕", label:"Nouveau client", sub:true },
  ]},
  { label:"Inventaire", items: [
    { to:"/inventaire", icon:"📦", label:"Stock & Séries" },
    { action:"new-produit", path:"/inventaire", icon:"➕", label:"Nouveau produit", sub:true },
    { action:"new-lot",     path:"/inventaire", icon:"📋", label:"Nouveau lot",     sub:true },
  ]},
  { label:"Commercial", items: [
    { to:"/factures", icon:"🧾", label:"Factures & Devis" },
    { action:"new-facture", path:"/factures", icon:"➕", label:"Nouvelle facture", sub:true },
    { action:"new-devis",   path:"/factures", icon:"📄", label:"Nouveau devis",    sub:true },
  ]},
  { label:"Finance", items: [
    { to:"/finance", icon:"💳", label:"Finance" },
    { action:"new-op", path:"/finance", icon:"➕", label:"Nouvelle opération", sub:true },
  ]},
  { label:"Support", items: [
    { to:"/tickets", icon:"🎫", label:"Tickets" },
    { action:"new-ticket", path:"/tickets", icon:"➕", label:"Nouveau ticket", sub:true },
  ]},
  { label:"RH", items: [
    { to:"/employes",   icon:"👔", label:"Employés" },
    { to:"/ressources", icon:"🚗", label:"Ressources" },
    { action:"new-employe",   path:"/employes",   icon:"➕", label:"Nouvel employé",    sub:true },
    { action:"new-ressource", path:"/ressources", icon:"➕", label:"Nouvelle ressource", sub:true },
  ]},
  { label:"Archives", items: [
    { to:"/documents",    icon:"📁", label:"Documents" },
    { to:"/transactions", icon:"📋", label:"Transactions" },
  ]},
]
const ADMIN_ITEMS = [
  { to:"/settings", icon:"⚙️",  label:"Paramètres",    cls:"text-orange-500" },
  { to:"/admin",    icon:"🛡️", label:"Administration", cls:"text-purple-500" },
]

export default function Sidebar({ collapsed, onToggle, onClose }) {
  const { user, logout } = useAuthStore()
  const navigate  = useNavigate()
  const location  = useLocation()

  useEffect(()=>{
    localStorage.setItem("sidebar_collapsed", collapsed?"1":"0")
  },[collapsed])

  const go = (action, path) => {
    onClose?.()
    navigate(path)
    setTimeout(()=>sidebarEvents.emit(action), 220)
  }

  // item class
  const ic = (active, sub=false) => {
    const base = "flex items-center rounded-lg text-xs font-medium transition-colors duration-150 select-none"
    const pad  = collapsed ? "justify-center p-2 w-9 h-9 mx-auto" : sub ? "gap-2 px-2 py-1.5 ml-4" : "gap-2.5 px-2.5 py-2"
    const clr  = active
      ? "bg-blue-50 dark:bg-blue-900/25 text-blue-700 dark:text-blue-400 font-semibold"
      : sub
        ? "text-gray-400 hover:text-gray-600 dark:hover:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-800"
        : "text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800 hover:text-gray-900 dark:hover:text-gray-100"
    return `${base} ${pad} ${clr}`
  }
  const bc = (sub=false) => {
    const base = "w-full flex items-center rounded-lg text-xs font-medium transition-colors duration-150 text-gray-400 hover:text-gray-600 dark:hover:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-800"
    return `${base} ${collapsed?"justify-center p-2 w-9 h-9 mx-auto":sub?"gap-2 px-2 py-1.5 ml-4":"gap-2.5 px-2.5 py-2"}`
  }

  return (
    <div className={[
      "flex flex-col h-full bg-white dark:bg-gray-900",
      "border-r border-gray-200 dark:border-gray-800",
      "transition-all duration-250 overflow-hidden",
      collapsed ? "w-[52px]" : "w-[220px]"
    ].join(" ")}>

      {/* ── Logo & toggle ── */}
      <div className="flex-shrink-0 flex items-center justify-between h-12 px-2 border-b border-gray-200 dark:border-gray-800">
        {!collapsed && (
          <div className="flex items-center gap-2 min-w-0">
            <div className="w-7 h-7 flex-shrink-0 bg-gradient-to-br from-blue-600 to-blue-800 rounded-lg flex items-center justify-center text-white font-bold text-[10px] shadow">ST</div>
            <div className="min-w-0">
              <p className="font-bold text-gray-900 dark:text-white text-xs leading-tight">STCRM</p>
              <p className="text-[9px] text-gray-400 leading-tight">v7.4 Pro</p>
            </div>
          </div>
        )}
        {collapsed && (
          <div className="w-7 h-7 mx-auto bg-gradient-to-br from-blue-600 to-blue-800 rounded-lg flex items-center justify-center text-white font-bold text-[10px] shadow">ST</div>
        )}
        <button
          onClick={onToggle}
          className="flex-shrink-0 ml-auto flex items-center justify-center w-6 h-6 rounded-md text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors"
          title={collapsed?"Agrandir":"Réduire"}
        >
          <svg className={`w-3.5 h-3.5 transition-transform duration-250 ${collapsed?"rotate-180":""}`} fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M11 19l-7-7 7-7m8 14l-7-7 7-7"/>
          </svg>
        </button>
      </div>

      {/* ── Nav (no scrollbar, fits screen) ── */}
      <div className="flex-1 flex flex-col justify-between min-h-0 py-1.5 px-1.5">
        <div className="space-y-0">
          {SECTIONS.map((sec, si)=>(
            <div key={si} className="mb-0.5">
              {sec.label && !collapsed && (
                <p className="px-2 pt-2 pb-0.5 text-[9px] font-bold text-gray-400 uppercase tracking-widest">{sec.label}</p>
              )}
              {sec.label && collapsed && si > 0 && (
                <div className="border-t border-gray-100 dark:border-gray-800 mx-1 my-1"/>
              )}
              <div className="space-y-px">
                {sec.items.map((item, ii)=>{
                  if(item.to){
                    const active = item.exact ? location.pathname===item.to : location.pathname.startsWith(item.to)
                    return (
                      <NavLink key={ii} to={item.to} end={item.exact} onClick={onClose}
                        className={ic(active,item.sub)} title={item.label}>
                        <span className="text-sm flex-shrink-0">{item.icon}</span>
                        {!collapsed&&<span className="truncate">{item.label}</span>}
                      </NavLink>
                    )
                  }
                  if(item.sub && collapsed) return null  // hide sub-actions when collapsed
                  return (
                    <button key={ii} className={bc(item.sub)}
                      onClick={()=>go(item.action,item.path)} title={item.label}>
                      <span className="text-sm flex-shrink-0">{item.icon}</span>
                      {!collapsed&&<span className="truncate">{item.label}</span>}
                    </button>
                  )
                })}
              </div>
            </div>
          ))}
          {user?.is_admin && (
            <div className="mb-0.5">
              {!collapsed && <div className="border-t border-gray-100 dark:border-gray-800 mx-0 my-1"/>}
              {collapsed    && <div className="border-t border-gray-100 dark:border-gray-800 mx-1 my-1"/>}
              <div className="space-y-px">
                {ADMIN_ITEMS.map((item,i)=>{
                  const active=location.pathname.startsWith(item.to)
                  return (
                    <NavLink key={i} to={item.to} onClick={onClose} title={item.label}
                      className={ic(active)+" "+(active?"":item.cls)}>
                      <span className="text-sm flex-shrink-0">{item.icon}</span>
                      {!collapsed&&<span className="truncate">{item.label}</span>}
                    </NavLink>
                  )
                })}
              </div>
            </div>
          )}
        </div>

        {/* ── User footer ── */}
        <div className="flex-shrink-0 pt-1 border-t border-gray-200 dark:border-gray-800 mt-1">
          {collapsed ? (
            <div className="flex flex-col items-center gap-1.5 py-1">
              <div className={`w-7 h-7 rounded-lg flex items-center justify-center text-white text-[10px] font-bold ${user?.is_admin?"bg-purple-600":user?.is_commercial?"bg-blue-600":"bg-gray-500"}`}>
                {user?.full_name?.charAt(0)?.toUpperCase()||"U"}
              </div>
              <button onClick={()=>{logout();onClose?.()}} title="Déconnexion"
                className="p-1 text-gray-400 hover:text-red-500 hover:bg-red-50 dark:hover:bg-red-900/20 rounded-lg transition-colors">
                <svg className="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1"/></svg>
              </button>
            </div>
          ) : (
            <div className="flex items-center gap-2 px-1 py-1">
              <div className={`w-7 h-7 flex-shrink-0 rounded-lg flex items-center justify-center text-white text-[10px] font-bold ${user?.is_admin?"bg-purple-600":user?.is_commercial?"bg-blue-600":"bg-gray-500"}`}>
                {user?.full_name?.charAt(0)?.toUpperCase()||"U"}
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-[11px] font-semibold text-gray-900 dark:text-white truncate">{user?.full_name}</p>
                <p className="text-[9px] text-gray-400">{user?.is_admin?"Admin":user?.is_commercial?"Commercial":"Utilisateur"}</p>
              </div>
              <button onClick={()=>{logout();onClose?.()}} title="Déconnexion"
                className="flex-shrink-0 p-1 text-gray-400 hover:text-red-500 hover:bg-red-50 dark:hover:bg-red-900/20 rounded-lg transition-colors">
                <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1"/></svg>
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
"""

# ════════════════════════════════════════════════════════════════════════
# FRONTEND: pages/resources/ResourcesList.jsx  (FIX: load employees properly)
# ════════════════════════════════════════════════════════════════════════
files["frontend/src/pages/resources/ResourcesList.jsx"] = r"""
import { useEffect, useState, useCallback } from "react"
import API from "../../api"
import SearchBar from "../../components/ui/SearchBar"
import Pagination from "../../components/ui/Pagination"
import Modal from "../../components/ui/Modal"
import { sidebarEvents } from "../../components/layout/Sidebar"
import useAuthStore from "../../store/authStore"

const EMPTY_RES  = {type:"equipement",nom:"",description:"",numero_serie:"",immatriculation:"",marque:"",modele:"",annee:"",notes:""}
const TYPES      = {vehicule:"Véhicule",equipement:"Équipement",autre:"Autre"}
const STATUTS    = {disponible:"Disponible",assigne:"Assigné",maintenance:"Maintenance",hors_service:"Hors service"}
const ST_CLS     = {disponible:"bg-green-100 text-green-700",assigne:"bg-blue-100 text-blue-700",maintenance:"bg-yellow-100 text-yellow-700",hors_service:"bg-red-100 text-red-700"}
const TYPE_ICON  = {vehicule:"🚗",equipement:"🖥️",autre:"📦"}

export default function ResourcesList() {
  const { user }  = useAuthStore()
  const [resources,setResources] = useState([])
  const [employees,setEmployees] = useState([])  // liste simplifiée pour les selects
  const [total,setTotal]         = useState(0)
  const [page,setPage]           = useState(1)
  const [search,setSearch]       = useState("")
  const [typeF,setTypeF]         = useState("")
  const [statF,setStatF]         = useState("")
  const [loading,setLoading]     = useState(true)
  const [open,setOpen]           = useState(false)
  const [assignOpen,setAssignOpen] = useState(false)
  const [detailOpen,setDetailOpen] = useState(false)
  const [saving,setSaving]       = useState(false)
  const [form,setForm]           = useState(EMPTY_RES)
  const [selected,setSelected]   = useState(null)
  const [assignForm,setAssignForm] = useState({employee_id:"",date_debut:new Date().toISOString().split("T")[0],notes:""})

  const load = useCallback(async()=>{
    setLoading(true)
    try {
      const p={page,page_size:20}
      if(search) p.search=search; if(typeF) p.type=typeF; if(statF) p.statut=statF
      const {data}=await API.get("/ressources/",{params:p})
      setResources(data.results||[]); setTotal(data.total||0)
    } finally { setLoading(false) }
  },[page,search,typeF,statF])

  useEffect(()=>{load()},[load])
  useEffect(()=>{setPage(1)},[search,typeF,statF])

  // Charge la liste simplifiée des employés actifs (endpoint dédié)
  useEffect(()=>{
    API.get("/employes/liste")
      .then(({data})=>setEmployees(Array.isArray(data)?data:[]))
      .catch(()=>setEmployees([]))
  },[])

  useEffect(()=>{
    const h=()=>{setForm(EMPTY_RES);setOpen(true)}
    sidebarEvents.on("new-ressource",h); return ()=>sidebarEvents.off("new-ressource",h)
  },[])

  const loadDetail = async(rid)=>{
    try {
      const {data}=await API.get(`/ressources/${rid}`)
      setSelected(data); setDetailOpen(true)
    } catch { /* ignore */ }
  }

  const save = async()=>{
    if(!form.nom.trim()){alert("Nom requis");return}
    setSaving(true)
    try {
      const body={...form}; if(!body.annee) delete body.annee
      await API.post("/ressources/",body); setOpen(false); setForm(EMPTY_RES); load()
    } catch(e){ alert(e.response?.data?.detail||"Erreur") }
    finally { setSaving(false) }
  }

  const delRes = async(rid,e)=>{
    e.stopPropagation()
    if(!confirm("Supprimer cette ressource ?")) return
    await API.delete(`/ressources/${rid}`); load()
  }

  const assign = async()=>{
    if(!assignForm.employee_id){alert("Sélectionnez un employé");return}
    setSaving(true)
    try {
      await API.post(`/ressources/${selected.id}/affecter`,{
        employee_id:parseInt(assignForm.employee_id),
        date_debut:assignForm.date_debut,
        notes:assignForm.notes||null
      })
      setAssignOpen(false)
      setAssignForm({employee_id:"",date_debut:new Date().toISOString().split("T")[0],notes:""})
      await loadDetail(selected.id); load()
    } catch(e){ alert(e.response?.data?.detail||"Erreur") }
    finally { setSaving(false) }
  }

  const returnRes = async(aid)=>{
    if(!confirm("Marquer comme retourné ?")) return
    await API.post(`/ressources/assignments/${aid}/retourner`)
    await loadDetail(selected.id); load()
  }

  const FMT = v=>v?new Date(v).toLocaleDateString("fr-FR"):"—"

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Ressources</h1>
          <p className="text-gray-500 text-sm mt-0.5">{total} ressource(s)</p>
        </div>
        {user?.is_admin && (
          <button onClick={()=>{setForm(EMPTY_RES);setOpen(true)}} className="btn-primary">+ Nouvelle ressource</button>
        )}
      </div>

      {/* Filters */}
      <div className="flex flex-col sm:flex-row gap-3">
        <div className="flex-1"><SearchBar value={search} onChange={setSearch} placeholder="Nom, immatriculation, numéro de série..."/></div>
        <select value={typeF} onChange={e=>setTypeF(e.target.value)} className="input w-auto min-w-[150px]">
          <option value="">Tous types</option>
          {Object.entries(TYPES).map(([k,v])=><option key={k} value={k}>{v}</option>)}
        </select>
        <select value={statF} onChange={e=>setStatF(e.target.value)} className="input w-auto min-w-[150px]">
          <option value="">Tous statuts</option>
          {Object.entries(STATUTS).map(([k,v])=><option key={k} value={k}>{v}</option>)}
        </select>
      </div>

      {/* Table */}
      <div className="card p-0 overflow-hidden">
        <table className="table">
          <thead>
            <tr><th>Type</th><th>Nom</th><th>Marque / Modèle</th><th>Identifiant</th><th>Statut</th><th>Affecté à</th><th></th></tr>
          </thead>
          <tbody>
            {loading && (
              <tr><td colSpan={7} className="py-16 text-center">
                <div className="flex justify-center"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"/></div>
              </td></tr>
            )}
            {!loading && resources.length===0 && (
              <tr><td colSpan={7} className="py-16 text-center text-gray-400">
                <span className="text-4xl block mb-2">🚗</span>Aucune ressource
              </td></tr>
            )}
            {resources.map(r=>(
              <tr key={r.id} className="cursor-pointer" onClick={()=>loadDetail(r.id)}>
                <td><span className="text-xl" title={TYPES[r.type]}>{TYPE_ICON[r.type]||"📦"}</span></td>
                <td className="font-semibold text-gray-900 dark:text-white">{r.nom}</td>
                <td className="text-gray-500 text-sm">
                  {[r.marque,r.modele].filter(Boolean).join(" ")||"—"}
                  {r.annee&&<span className="text-gray-400 ml-1">({r.annee})</span>}
                </td>
                <td className="font-mono text-xs text-gray-500">{r.immatriculation||r.numero_serie||"—"}</td>
                <td>
                  <span className={`text-xs px-2 py-1 rounded-lg font-medium ${ST_CLS[r.statut]||"bg-gray-100 text-gray-500"}`}>
                    {STATUTS[r.statut]||r.statut}
                  </span>
                </td>
                <td>
                  {r.assigned_to
                    ? <span className="text-sm text-blue-600 font-medium">{r.assigned_to.prenom} {r.assigned_to.nom}</span>
                    : <span className="text-gray-300">—</span>}
                </td>
                <td onClick={e=>e.stopPropagation()}>
                  <div className="flex gap-1">
                    <button onClick={()=>loadDetail(r.id)} className="btn-secondary px-2 py-1.5 text-xs">👁</button>
                    {user?.is_admin && (
                      <button onClick={e=>delRes(r.id,e)} className="text-red-400 hover:text-red-600 p-1.5 rounded-lg hover:bg-red-50 transition-colors">🗑</button>
                    )}
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="px-6 py-4 border-t border-gray-100 dark:border-gray-800">
          <Pagination page={page} pageSize={20} total={total} onPageChange={setPage}/>
        </div>
      </div>

      {/* Modal Création */}
      <Modal isOpen={open} onClose={()=>setOpen(false)} title="Nouvelle ressource" size="lg">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="label">Type</label>
            <select className="input" value={form.type} onChange={e=>setForm({...form,type:e.target.value})}>
              {Object.entries(TYPES).map(([k,v])=><option key={k} value={k}>{TYPE_ICON[k]} {v}</option>)}
            </select>
          </div>
          <div><label className="label">Nom *</label><input className="input" value={form.nom} onChange={e=>setForm({...form,nom:e.target.value})}/></div>
          <div><label className="label">Marque</label><input className="input" value={form.marque} onChange={e=>setForm({...form,marque:e.target.value})}/></div>
          <div><label className="label">Modèle</label><input className="input" value={form.modele} onChange={e=>setForm({...form,modele:e.target.value})}/></div>
          <div><label className="label">Année</label><input className="input" type="number" min="1990" max="2030" value={form.annee} onChange={e=>setForm({...form,annee:e.target.value})}/></div>
          {form.type==="vehicule"
            ? <div><label className="label">Immatriculation</label><input className="input" value={form.immatriculation} onChange={e=>setForm({...form,immatriculation:e.target.value})}/></div>
            : <div><label className="label">Numéro de série</label><input className="input" value={form.numero_serie} onChange={e=>setForm({...form,numero_serie:e.target.value})}/></div>
          }
          <div className="sm:col-span-2"><label className="label">Description</label><input className="input" value={form.description} onChange={e=>setForm({...form,description:e.target.value})}/></div>
          <div className="sm:col-span-2"><label className="label">Notes</label><textarea className="input" rows={2} value={form.notes} onChange={e=>setForm({...form,notes:e.target.value})}/></div>
        </div>
        <div className="flex justify-end gap-3 mt-5 pt-4 border-t border-gray-100 dark:border-gray-800">
          <button onClick={()=>setOpen(false)} className="btn-secondary">Annuler</button>
          <button onClick={save} disabled={saving||!form.nom.trim()} className="btn-primary">{saving?"...":"Créer"}</button>
        </div>
      </Modal>

      {/* Modal Détail */}
      {selected && (
        <Modal isOpen={detailOpen} onClose={()=>setDetailOpen(false)} title={`${TYPE_ICON[selected.type]||"📦"} ${selected.nom}`} size="xl">
          <div className="space-y-5">
            {/* Info grid */}
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
              {[
                ["Type",   TYPES[selected.type]||selected.type],
                ["Statut", STATUTS[selected.statut]||selected.statut],
                ["Marque", selected.marque||"—"],
                ["Modèle", selected.modele||"—"],
                ["Année",  selected.annee||"—"],
                ["Immatriculation", selected.immatriculation||"—"],
                ["N° série", selected.numero_serie||"—"],
              ].map(([l,v])=>(
                <div key={l} className="bg-gray-50 dark:bg-gray-800 rounded-xl p-3">
                  <p className="text-[10px] text-gray-400 uppercase font-bold mb-1">{l}</p>
                  <p className="font-medium text-gray-900 dark:text-white text-sm">{String(v)}</p>
                </div>
              ))}
            </div>

            {/* Affectation actuelle */}
            {selected.assigned_to ? (
              <div className="p-4 bg-blue-50 dark:bg-blue-900/20 rounded-xl flex items-center justify-between gap-4 flex-wrap">
                <div>
                  <p className="text-xs font-bold text-blue-500 mb-1">AFFECTÉ À</p>
                  <p className="font-bold text-gray-900 dark:text-white">
                    {selected.assigned_to.prenom} {selected.assigned_to.nom}
                  </p>
                  {selected.assigned_to.poste&&<p className="text-xs text-gray-500">{selected.assigned_to.poste}</p>}
                  <p className="text-xs text-gray-400 mt-1">Depuis : {FMT(selected.assigned_to.date_debut)}</p>
                </div>
                {user?.is_admin && (
                  <button onClick={()=>returnRes(selected.assigned_to.assignment_id)} className="btn-secondary text-sm">
                    ↩ Marquer retourné
                  </button>
                )}
              </div>
            ) : user?.is_admin && (
              <div className="flex justify-center">
                <button
                  onClick={()=>{
                    setAssignForm({employee_id:"",date_debut:new Date().toISOString().split("T")[0],notes:""})
                    setAssignOpen(true)
                  }}
                  className="btn-primary"
                >
                  ➕ Affecter à un employé
                </button>
              </div>
            )}

            {/* Historique */}
            {selected.historique?.length>0 && (
              <div>
                <h4 className="font-semibold text-gray-700 dark:text-gray-300 mb-3">Historique d'affectation</h4>
                <div className="space-y-2">
                  {selected.historique.map(h=>(
                    <div key={h.id} className={`flex items-center justify-between p-3 rounded-xl text-sm ${!h.date_fin?"bg-blue-50 dark:bg-blue-900/20":"bg-gray-50 dark:bg-gray-800"}`}>
                      <div>
                        <span className="font-medium">{h.employee_nom}</span>
                        {h.employee_poste&&<span className="text-gray-400 ml-2 text-xs">{h.employee_poste}</span>}
                      </div>
                      <div className="text-right text-xs text-gray-500">
                        <p>{FMT(h.date_debut)} → {h.date_fin?FMT(h.date_fin):<span className="text-blue-500 font-medium">Actuel</span>}</p>
                        {h.notes&&<p className="text-gray-400 mt-0.5">{h.notes}</p>}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </Modal>
      )}

      {/* Modal Affecter */}
      <Modal isOpen={assignOpen} onClose={()=>setAssignOpen(false)} title={`Affecter : ${selected?.nom||""}`}>
        <div className="space-y-4">
          <div>
            <label className="label">Employé * <span className="text-gray-400 font-normal text-xs">({employees.length} actifs)</span></label>
            <select className="input" value={assignForm.employee_id}
              onChange={e=>setAssignForm({...assignForm,employee_id:e.target.value})}>
              <option value="">— Sélectionner un employé —</option>
              {employees.map(e=>(
                <option key={e.id} value={e.id}>
                  {e.prenom} {e.nom}
                  {e.poste?` — ${e.poste}`:""}
                  {e.departement?` (${e.departement})`:""}
                </option>
              ))}
            </select>
            {employees.length===0 && (
              <p className="text-xs text-orange-500 mt-1">⚠️ Aucun employé actif trouvé. Créez d'abord un employé.</p>
            )}
          </div>
          <div>
            <label className="label">Date d'affectation *</label>
            <input className="input" type="date" value={assignForm.date_debut}
              onChange={e=>setAssignForm({...assignForm,date_debut:e.target.value})}/>
          </div>
          <div>
            <label className="label">Notes</label>
            <textarea className="input" rows={2} value={assignForm.notes}
              onChange={e=>setAssignForm({...assignForm,notes:e.target.value})}/>
          </div>
        </div>
        <div className="flex justify-end gap-3 mt-5 pt-4 border-t border-gray-100 dark:border-gray-800">
          <button onClick={()=>setAssignOpen(false)} className="btn-secondary">Annuler</button>
          <button onClick={assign} disabled={saving||!assignForm.employee_id} className="btn-primary">
            {saving?"Affectation...":"Affecter"}
          </button>
        </div>
      </Modal>
    </div>
  )
}
"""

# ════════════════════════════════════════════════════════════════════════
# FRONTEND: pages/finance/FinanceList.jsx
# ════════════════════════════════════════════════════════════════════════
files["frontend/src/pages/finance/FinanceList.jsx"] = r"""
import { useEffect, useState, useCallback } from "react"
import API from "../../api"
import SearchBar from "../../components/ui/SearchBar"
import Pagination from "../../components/ui/Pagination"
import Modal from "../../components/ui/Modal"
import { sidebarEvents } from "../../components/layout/Sidebar"

const TODAY = new Date().toISOString().split("T")[0]
const EMPTY = {type:"recette",categorie:"",montant:"",description:"",date_op:TODAY,reference:"",notes:""}

const CAT_RECETTES = ["Ventes","Prestations","Paiement client","Remboursement","Autre recette"]
const CAT_DEPENSES = ["Salaires","Loyer","Charges","Fournisseur","Carburant","Maintenance","Communication","Autre dépense"]

const fmt = (v) => parseFloat(v||0).toLocaleString("fr-TN",{minimumFractionDigits:3,maximumFractionDigits:3})

export default function FinanceList() {
  const [ops,setOps]         = useState([])
  const [stats,setStats]     = useState(null)
  const [total,setTotal]     = useState(0)
  const [page,setPage]       = useState(1)
  const [typeF,setTypeF]     = useState("")
  const [search,setSearch]   = useState("")
  const [loading,setLoading] = useState(true)
  const [open,setOpen]       = useState(false)
  const [editOp,setEditOp]   = useState(null)
  const [saving,setSaving]   = useState(false)
  const [form,setForm]       = useState(EMPTY)
  const [catInput,setCatInput] = useState("")

  const loadOps = useCallback(async()=>{
    setLoading(true)
    try {
      const p={page,page_size:20}
      if(typeF)  p.type=typeF
      if(search) p.search=search
      const {data}=await API.get("/finance/",{params:p})
      setOps(data.results||[]); setTotal(data.total||0)
    } finally { setLoading(false) }
  },[page,typeF,search])

  const loadStats = useCallback(async()=>{
    try {
      const y=new Date().getFullYear()
      const {data}=await API.get("/finance/stats",{params:{annee:y}})
      setStats(data)
    } catch { /* ignore */ }
  },[])

  useEffect(()=>{ loadOps(); loadStats() },[loadOps])
  useEffect(()=>{ setPage(1) },[typeF,search])

  useEffect(()=>{
    const h=()=>{ setForm(EMPTY); setCatInput(""); setEditOp(null); setOpen(true) }
    sidebarEvents.on("new-op",h); return ()=>sidebarEvents.off("new-op",h)
  },[])

  const openEdit = (op,e)=>{
    e.stopPropagation()
    setForm({type:op.type,categorie:op.categorie,montant:String(op.montant),
             description:op.description||"",date_op:op.date_op,
             reference:op.reference||"",notes:op.notes||""})
    setCatInput(op.categorie)
    setEditOp(op)
    setOpen(true)
  }

  const save = async()=>{
    const cat = catInput.trim() || form.categorie
    if(!cat){alert("Catégorie requise");return}
    if(!form.montant||parseFloat(form.montant)<=0){alert("Montant requis et > 0");return}
    if(!form.date_op){alert("Date requise");return}
    setSaving(true)
    try {
      const body={type:form.type,categorie:cat,montant:parseFloat(form.montant),
                  description:form.description||null,date_op:form.date_op,
                  reference:form.reference||null,notes:form.notes||null}
      if(editOp) await API.put(`/finance/${editOp.id}`,body)
      else       await API.post("/finance/",body)
      setOpen(false); setForm(EMPTY); setCatInput(""); setEditOp(null)
      loadOps(); loadStats()
    } catch(e){ alert(e.response?.data?.detail||"Erreur") }
    finally { setSaving(false) }
  }

  const del = async(id,e)=>{
    e.stopPropagation()
    if(!confirm("Supprimer cette opération ?")) return
    await API.delete(`/finance/${id}`)
    loadOps(); loadStats()
  }

  const cats = form.type==="recette" ? CAT_RECETTES : CAT_DEPENSES

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Finance</h1>
          <p className="text-gray-500 text-sm mt-0.5">{total} opération(s)</p>
        </div>
        <div className="flex gap-2">
          <button onClick={()=>{setForm({...EMPTY,type:"depense"});setCatInput("");setEditOp(null);setOpen(true)}} className="btn-secondary">+ Dépense</button>
          <button onClick={()=>{setForm({...EMPTY,type:"recette"});setCatInput("");setEditOp(null);setOpen(true)}} className="btn-primary">+ Recette</button>
        </div>
      </div>

      {/* Stat cards */}
      {stats && (
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div className="card p-5">
            <p className="text-xs text-gray-400 uppercase font-bold mb-1">Recettes (année)</p>
            <p className="text-2xl font-bold text-green-600">+{fmt(stats.total_recettes)} TND</p>
          </div>
          <div className="card p-5">
            <p className="text-xs text-gray-400 uppercase font-bold mb-1">Dépenses (année)</p>
            <p className="text-2xl font-bold text-red-500">-{fmt(stats.total_depenses)} TND</p>
          </div>
          <div className={`card p-5 ${stats.solde>=0?"border-l-4 border-green-400":"border-l-4 border-red-400"}`}>
            <p className="text-xs text-gray-400 uppercase font-bold mb-1">Solde net</p>
            <p className={`text-2xl font-bold ${stats.solde>=0?"text-green-600":"text-red-500"}`}>
              {stats.solde>=0?"+":""}{fmt(stats.solde)} TND
            </p>
          </div>
        </div>
      )}

      {/* Catégories breakdown */}
      {stats?.by_categorie?.length>0 && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          {["recette","depense"].map(t=>{
            const items = stats.by_categorie.filter(c=>c.type===t).slice(0,6)
            if(!items.length) return null
            const maxV = Math.max(...items.map(i=>i.total),1)
            return (
              <div key={t} className="card p-5">
                <h3 className={`font-semibold mb-4 ${t==="recette"?"text-green-600":"text-red-500"}`}>
                  {t==="recette"?"📈 Recettes par catégorie":"📉 Dépenses par catégorie"}
                </h3>
                <div className="space-y-3">
                  {items.map(c=>(
                    <div key={c.categorie}>
                      <div className="flex justify-between text-sm mb-1">
                        <span className="text-gray-700 dark:text-gray-300 font-medium">{c.categorie}</span>
                        <span className={`font-bold ${t==="recette"?"text-green-600":"text-red-500"}`}>{fmt(c.total)} TND</span>
                      </div>
                      <div className="h-1.5 bg-gray-100 dark:bg-gray-800 rounded-full">
                        <div className={`h-1.5 rounded-full ${t==="recette"?"bg-green-400":"bg-red-400"}`}
                          style={{width:`${Math.min(100,c.total/maxV*100)}%`}}/>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )
          })}
        </div>
      )}

      {/* Filters */}
      <div className="flex flex-col sm:flex-row gap-3">
        <div className="flex-1"><SearchBar value={search} onChange={setSearch} placeholder="Description, référence, catégorie..."/></div>
        <select value={typeF} onChange={e=>setTypeF(e.target.value)} className="input w-auto min-w-[160px]">
          <option value="">Toutes opérations</option>
          <option value="recette">Recettes seulement</option>
          <option value="depense">Dépenses seulement</option>
        </select>
      </div>

      {/* Table */}
      <div className="card p-0 overflow-hidden">
        <table className="table">
          <thead>
            <tr><th>Date</th><th>Type</th><th>Catégorie</th><th>Description</th><th>Référence</th><th>Montant</th><th></th></tr>
          </thead>
          <tbody>
            {loading && (
              <tr><td colSpan={7} className="py-16 text-center">
                <div className="flex justify-center"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"/></div>
              </td></tr>
            )}
            {!loading && ops.length===0 && (
              <tr><td colSpan={7} className="py-16 text-center text-gray-400">
                <span className="text-4xl block mb-2">💳</span>Aucune opération financière
              </td></tr>
            )}
            {ops.map(op=>(
              <tr key={op.id}>
                <td className="text-sm text-gray-500 whitespace-nowrap">
                  {new Date(op.date_op).toLocaleDateString("fr-FR")}
                </td>
                <td>
                  <span className={`text-xs px-2 py-1 rounded-lg font-bold ${op.type==="recette"?"bg-green-100 text-green-700":"bg-red-100 text-red-600"}`}>
                    {op.type==="recette"?"↑ Recette":"↓ Dépense"}
                  </span>
                </td>
                <td>
                  <span className="text-xs bg-gray-100 dark:bg-gray-800 text-gray-600 dark:text-gray-300 px-2 py-1 rounded-lg">
                    {op.categorie}
                  </span>
                </td>
                <td className="text-gray-700 dark:text-gray-300 max-w-[200px] truncate">{op.description||"—"}</td>
                <td className="font-mono text-xs text-gray-400">{op.reference||"—"}</td>
                <td className={`font-bold text-right whitespace-nowrap ${op.type==="recette"?"text-green-600":"text-red-500"}`}>
                  {op.type==="recette"?"+":"-"}{fmt(op.montant)} TND
                </td>
                <td>
                  <div className="flex gap-1">
                    <button onClick={e=>openEdit(op,e)} className="btn-secondary px-2 py-1.5 text-xs">✏️</button>
                    <button onClick={e=>del(op.id,e)} className="text-red-400 hover:text-red-600 p-1.5 rounded-lg hover:bg-red-50 transition-colors">🗑</button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="px-6 py-4 border-t border-gray-100 dark:border-gray-800">
          <Pagination page={page} pageSize={20} total={total} onPageChange={setPage}/>
        </div>
      </div>

      {/* Modal Création / Édition */}
      <Modal isOpen={open} onClose={()=>setOpen(false)}
        title={editOp?"Modifier l'opération":form.type==="recette"?"Nouvelle recette":"Nouvelle dépense"}>
        <div className="space-y-4">
          {/* Type */}
          <div className="flex gap-3">
            {["recette","depense"].map(t=>(
              <button key={t} onClick={()=>{setForm({...form,type:t});setCatInput("")}}
                className={["flex-1 py-3 rounded-xl font-bold text-sm border-2 transition-colors",
                  form.type===t
                    ? t==="recette"?"border-green-500 bg-green-50 text-green-700":"border-red-500 bg-red-50 text-red-600"
                    : "border-gray-200 dark:border-gray-700 text-gray-500 hover:border-gray-300"
                ].join(" ")}>
                {t==="recette"?"📈 Recette":"📉 Dépense"}
              </button>
            ))}
          </div>

          {/* Catégorie */}
          <div>
            <label className="label">Catégorie *</label>
            <input className="input mb-2" value={catInput}
              onChange={e=>setCatInput(e.target.value)}
              placeholder="Saisir ou choisir ci-dessous..."/>
            <div className="flex flex-wrap gap-1.5">
              {cats.map(c=>(
                <button key={c} type="button"
                  onClick={()=>setCatInput(c)}
                  className={["text-xs px-2.5 py-1.5 rounded-lg border transition-colors",
                    catInput===c
                      ? form.type==="recette"?"bg-green-100 border-green-400 text-green-700":"bg-red-100 border-red-400 text-red-600"
                      : "border-gray-200 dark:border-gray-700 text-gray-500 hover:border-gray-300"
                  ].join(" ")}>
                  {c}
                </button>
              ))}
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="label">Montant (TND) *</label>
              <input className="input" type="number" step="0.001" min="0" value={form.montant}
                onChange={e=>setForm({...form,montant:e.target.value})}
                placeholder="0.000"/>
            </div>
            <div>
              <label className="label">Date *</label>
              <input className="input" type="date" value={form.date_op}
                onChange={e=>setForm({...form,date_op:e.target.value})}/>
            </div>
          </div>

          <div>
            <label className="label">Description</label>
            <input className="input" value={form.description}
              onChange={e=>setForm({...form,description:e.target.value})}
              placeholder="Détails de l'opération..."/>
          </div>

          <div>
            <label className="label">Référence / N° pièce</label>
            <input className="input" value={form.reference}
              onChange={e=>setForm({...form,reference:e.target.value})}
              placeholder="N° facture, reçu, virement..."/>
          </div>

          <div>
            <label className="label">Notes internes</label>
            <textarea className="input" rows={2} value={form.notes}
              onChange={e=>setForm({...form,notes:e.target.value})}/>
          </div>

          {form.montant && parseFloat(form.montant)>0 && (
            <div className={`p-3 rounded-xl text-center ${form.type==="recette"?"bg-green-50 dark:bg-green-900/20":"bg-red-50 dark:bg-red-900/20"}`}>
              <p className={`font-bold text-lg ${form.type==="recette"?"text-green-600":"text-red-500"}`}>
                {form.type==="recette"?"+":"-"}{fmt(form.montant)} TND
              </p>
              <p className="text-xs text-gray-400 mt-0.5">{catInput||"—"} · {form.date_op}</p>
            </div>
          )}
        </div>

        <div className="flex justify-end gap-3 mt-5 pt-4 border-t border-gray-100 dark:border-gray-800">
          <button onClick={()=>setOpen(false)} className="btn-secondary">Annuler</button>
          <button onClick={save} disabled={saving||!catInput.trim()||!form.montant||parseFloat(form.montant)<=0}
            className="btn-primary min-w-[160px]">
            {saving?"Enregistrement...":editOp?"Modifier":"Enregistrer"}
          </button>
        </div>
      </Modal>
    </div>
  )
}
"""

# ════════════════════════════════════════════════════════════════════════
# FRONTEND: App.jsx
# ════════════════════════════════════════════════════════════════════════
files["frontend/src/App.jsx"] = r"""
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom"
import useAuthStore from "./store/authStore"
import Layout from "./components/layout/Layout"
import Login from "./pages/Login"
import Dashboard from "./pages/Dashboard"
import ClientsList   from "./pages/clients/ClientsList"
import ClientDetail  from "./pages/clients/ClientDetail"
import InventoryList from "./pages/inventory/InventoryList"
import InvoicesList  from "./pages/invoices/InvoicesList"
import InvoiceDetail from "./pages/invoices/InvoiceDetail"
import TicketsList   from "./pages/tickets/TicketsList"
import TicketDetail  from "./pages/tickets/TicketDetail"
import DocumentsList from "./pages/documents/DocumentsList"
import TransactionsList from "./pages/transactions/TransactionsList"
import AdminUsers    from "./pages/admin/AdminUsers"
import Settings      from "./pages/admin/Settings"
import EmployeesList  from "./pages/employees/EmployeesList"
import EmployeeDetail from "./pages/employees/EmployeeDetail"
import ResourcesList  from "./pages/resources/ResourcesList"
import FinanceList    from "./pages/finance/FinanceList"

function PrivateRoute({ children }) {
  const { token } = useAuthStore()
  return token ? children : <Navigate to="/login" replace />
}
function AdminRoute({ children }) {
  const { user } = useAuthStore()
  return user?.is_admin ? children : <Navigate to="/" replace />
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<Login/>}/>
        <Route path="/" element={<PrivateRoute><Layout/></PrivateRoute>}>
          <Route index element={<Dashboard/>}/>
          <Route path="clients"       element={<ClientsList/>}/>
          <Route path="clients/:id"   element={<ClientDetail/>}/>
          <Route path="inventaire"    element={<InventoryList/>}/>
          <Route path="factures"      element={<InvoicesList/>}/>
          <Route path="factures/:id"  element={<InvoiceDetail/>}/>
          <Route path="tickets"       element={<TicketsList/>}/>
          <Route path="tickets/:id"   element={<TicketDetail/>}/>
          <Route path="documents"     element={<DocumentsList/>}/>
          <Route path="transactions"  element={<TransactionsList/>}/>
          <Route path="finance"       element={<FinanceList/>}/>
          <Route path="employes"      element={<EmployeesList/>}/>
          <Route path="employes/:id"  element={<EmployeeDetail/>}/>
          <Route path="ressources"    element={<ResourcesList/>}/>
          <Route path="settings"      element={<AdminRoute><Settings/></AdminRoute>}/>
          <Route path="admin"         element={<AdminRoute><AdminUsers/></AdminRoute>}/>
        </Route>
        <Route path="*" element={<Navigate to="/" replace/>}/>
      </Routes>
    </BrowserRouter>
  )
}
"""

# ════════════════════════════════════════════════════════════════════════
# WRITER
# ════════════════════════════════════════════════════════════════════════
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
    print("="*65)
    print(f"  {ok} fichiers écrits,  {fail} erreurs")
    print("="*65)
    print()
    print("ÉTAPES:")
    print("  1. Adminer → stcrm2 → finance_migration.sql")
    print("  2. python -m uvicorn main:app --reload --port 8800")
    print("  3. npm run dev")

if __name__ == "__main__":
    write()
