"""
STCRM v7.4 — FINANCE MODULE COMPLET + FICHE DE PAIE AUTO
==========================================================
Fichier unique. Exécuter depuis: C:\\server\\stcrcm_v7.4\\
> python stcrm_finance_complete.py

Ce que ça fait:
  SQL:
    - Ajoute source_type / source_id / invoice_id / payment_id / salary_id /
      employee_id / client_id / client_nom à finance_operations
    - Crée fiche_paie_files (PDF sauvegardés)
    - Crée trigger auto-log paiements (optionnel, fait aussi côté Python)

  Backend:
    - models/finance.py        — modèle enrichi + FicheDepaieFile
    - routes/finance.py        — dashboard unifié, vue factures/paiements/salaires
    - utils/pdf_paie.py        — PDF canvas pur corrigé (zéro Paragraph)
    - utils/finance_sync.py    — sync invoices+payments→finance, log salaire→finance
    - routes/employee.py       — fiche de paie sauvegardée + endpoint /paies
    - routes/invoice.py        — log auto dans finance à chaque paiement
    - main.py                  — startup sync + scheduler mensuel

  Frontend:
    - pages/finance/FinanceList.jsx  — dashboard complet onglets:
        Vue globale | Factures | Paiements | Salaires | Opérations manuelles
"""
import os

BASE  = os.path.dirname(os.path.abspath(__file__))
files = {}

# ══════════════════════════════════════════════════════════════════════════
# SQL MIGRATION
# ══════════════════════════════════════════════════════════════════════════
files["finance_v2_migration.sql"] = r"""
USE stcrm2;

-- Enrichir finance_operations avec les liens vers les autres modules
ALTER TABLE finance_operations
  ADD COLUMN IF NOT EXISTS source_type  VARCHAR(50)  NULL COMMENT 'invoice|payment|salary|manual',
  ADD COLUMN IF NOT EXISTS source_id    INT          NULL,
  ADD COLUMN IF NOT EXISTS invoice_id   INT          NULL,
  ADD COLUMN IF NOT EXISTS payment_id   INT          NULL,
  ADD COLUMN IF NOT EXISTS salary_id    INT          NULL,
  ADD COLUMN IF NOT EXISTS employee_id  INT          NULL,
  ADD COLUMN IF NOT EXISTS client_id    INT          NULL,
  ADD COLUMN IF NOT EXISTS client_nom   VARCHAR(200) NULL;

-- Index pour les lookups fréquents
CREATE INDEX IF NOT EXISTS idx_fo_source   ON finance_operations(source_type, source_id);
CREATE INDEX IF NOT EXISTS idx_fo_invoice  ON finance_operations(invoice_id);
CREATE INDEX IF NOT EXISTS idx_fo_payment  ON finance_operations(payment_id);
CREATE INDEX IF NOT EXISTS idx_fo_salary   ON finance_operations(salary_id);
CREATE INDEX IF NOT EXISTS idx_fo_date     ON finance_operations(date_op);

-- Table fiches de paie sauvegardées
CREATE TABLE IF NOT EXISTS fiche_paie_files (
  id          INT AUTO_INCREMENT PRIMARY KEY,
  salary_id   INT NOT NULL,
  employee_id INT NOT NULL,
  mois        DATE NOT NULL,
  file_path   VARCHAR(500) NOT NULL,
  genere_auto TINYINT(1) DEFAULT 0 COMMENT '1=auto le 1er du mois, 0=manuel',
  created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (salary_id)   REFERENCES employee_salaries(id) ON DELETE CASCADE,
  FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE CASCADE,
  UNIQUE KEY uq_salary_file (salary_id)
);

SELECT 'Finance v2 migration OK' AS status;
"""

# ══════════════════════════════════════════════════════════════════════════
# BACKEND: models/finance.py
# ══════════════════════════════════════════════════════════════════════════
files["backend/app/models/finance.py"] = '''
from sqlalchemy import Column, Integer, String, Text, Date, DateTime, Enum, ForeignKey, Numeric, SmallInteger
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
    notes       = Column(Text, nullable=True)
    created_at  = Column(DateTime(timezone=True), server_default=func.now())
    # Liens
    user_id     = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    source_type = Column(String(50), nullable=True)   # invoice|payment|salary|manual
    source_id   = Column(Integer, nullable=True)
    invoice_id  = Column(Integer, ForeignKey("invoices.id", ondelete="SET NULL"), nullable=True)
    payment_id  = Column(Integer, ForeignKey("payments.id", ondelete="SET NULL"), nullable=True)
    salary_id   = Column(Integer, ForeignKey("employee_salaries.id", ondelete="SET NULL"), nullable=True)
    employee_id = Column(Integer, ForeignKey("employees.id", ondelete="SET NULL"), nullable=True)
    client_id   = Column(Integer, ForeignKey("clients.id", ondelete="SET NULL"), nullable=True)
    client_nom  = Column(String(200), nullable=True)

    user     = relationship("User")
    invoice  = relationship("Invoice",  foreign_keys=[invoice_id])
    payment  = relationship("Payment",  foreign_keys=[payment_id])
    salary   = relationship("EmployeeSalary", foreign_keys=[salary_id])
    employee = relationship("Employee", foreign_keys=[employee_id])
    client   = relationship("Client",   foreign_keys=[client_id])


class FicheDepaieFile(Base):
    __tablename__ = "fiche_paie_files"
    id          = Column(Integer, primary_key=True, index=True)
    salary_id   = Column(Integer, ForeignKey("employee_salaries.id", ondelete="CASCADE"), nullable=False)
    employee_id = Column(Integer, ForeignKey("employees.id", ondelete="CASCADE"), nullable=False)
    mois        = Column(Date, nullable=False)
    file_path   = Column(String(500), nullable=False)
    genere_auto = Column(SmallInteger, default=0)
    created_at  = Column(DateTime(timezone=True), server_default=func.now())
    salary      = relationship("EmployeeSalary")
    employee    = relationship("Employee")
'''

# ══════════════════════════════════════════════════════════════════════════
# BACKEND: utils/finance_sync.py
# ══════════════════════════════════════════════════════════════════════════
files["backend/app/utils/finance_sync.py"] = '''
"""
Synchronise les paiements / factures / salaires dans finance_operations.
Appelé:
  - au démarrage (sync full des paiements existants)
  - à chaque nouveau paiement
  - à chaque nouveau salaire
"""
from datetime import date
from sqlalchemy.orm import Session
from sqlalchemy import text


def _client_nom(client) -> str:
    if not client: return ""
    if client.nom_pos: return client.nom_pos
    return f"{client.prenom or ''} {client.nom or ''}".strip() or f"Client #{client.id}"


def log_payment_to_finance(db: Session, payment, invoice=None, client=None, user_id=None):
    """Enregistre un paiement dans finance_operations (recette)."""
    from app.models.finance import FinanceOperation, FinanceType
    # Éviter les doublons
    existing = db.query(FinanceOperation).filter(
        FinanceOperation.payment_id == payment.id
    ).first()
    if existing:
        return existing
    nom = _client_nom(client) if client else (f"Client #{payment.client_id}" if payment.client_id else "—")
    mode = str(payment.mode.value if hasattr(payment.mode,"value") else payment.mode)
    inv_num = invoice.numero if invoice else f"#{payment.invoice_id}"
    op = FinanceOperation(
        type        = FinanceType.recette,
        categorie   = "Paiement client",
        montant     = float(payment.montant or 0),
        description = f"Paiement {mode} — Facture {inv_num} — {nom}",
        date_op     = payment.date_paiement,
        reference   = payment.numero,
        source_type = "payment",
        source_id   = payment.id,
        payment_id  = payment.id,
        invoice_id  = payment.invoice_id,
        client_id   = payment.client_id,
        client_nom  = nom,
        user_id     = user_id,
    )
    db.add(op)
    return op


def log_salary_to_finance(db: Session, salary, employee=None, user_id=None):
    """Enregistre un salaire dans finance_operations (dépense)."""
    from app.models.finance import FinanceOperation, FinanceType
    existing = db.query(FinanceOperation).filter(
        FinanceOperation.salary_id == salary.id
    ).first()
    if existing:
        return existing
    emp_name = f"{employee.prenom} {employee.nom}" if employee else f"Employé #{salary.employee_id}"
    net = float(salary.montant_base or 0) + float(salary.bonus or 0) - float(salary.deductions or 0)
    op = FinanceOperation(
        type        = FinanceType.depense,
        categorie   = "Salaires",
        montant     = net,
        description = f"Salaire {str(salary.mois)[:7]} — {emp_name}",
        date_op     = salary.mois,
        reference   = f"PAY-{salary.id}",
        source_type = "salary",
        source_id   = salary.id,
        salary_id   = salary.id,
        employee_id = salary.employee_id,
        user_id     = user_id,
    )
    db.add(op)
    return op


def sync_all_payments(db: Session):
    """Sync au démarrage: tous les paiements existants → finance."""
    from app.models.invoice import Payment, Invoice
    from app.models.client  import Client
    from app.models.finance import FinanceOperation
    try:
        payments = db.query(Payment).all()
        n = 0
        for pay in payments:
            existing = db.query(FinanceOperation).filter(
                FinanceOperation.payment_id == pay.id
            ).first()
            if not existing:
                inv    = db.query(Invoice).filter(Invoice.id == pay.invoice_id).first() if pay.invoice_id else None
                client = db.query(Client).filter(Client.id == pay.client_id).first()    if pay.client_id  else None
                log_payment_to_finance(db, pay, inv, client)
                n += 1
        if n: db.commit()
        print(f"[Finance Sync] {n} paiements synchronisés")
    except Exception as e:
        db.rollback()
        print(f"[Finance Sync] Erreur: {e}")


def sync_all_salaries(db: Session):
    """Sync au démarrage: tous les salaires existants → finance."""
    from app.models.employee import EmployeeSalary, Employee
    from app.models.finance  import FinanceOperation
    try:
        sals = db.query(EmployeeSalary).all()
        n = 0
        for sal in sals:
            existing = db.query(FinanceOperation).filter(
                FinanceOperation.salary_id == sal.id
            ).first()
            if not existing:
                emp = db.query(Employee).filter(Employee.id == sal.employee_id).first()
                log_salary_to_finance(db, sal, emp)
                n += 1
        if n: db.commit()
        print(f"[Finance Sync] {n} salaires synchronisés")
    except Exception as e:
        db.rollback()
        print(f"[Finance Sync] Erreur salaires: {e}")


def generate_monthly_fiches(db: Session):
    """Appelé le 1er de chaque mois: génère les fiches de paie pour tous les employés actifs."""
    from app.models.employee import Employee, EmployeeSalary, EmployeeStatut
    from app.models.finance  import FicheDepaieFile
    from app.utils.pdf_paie  import generate_fiche_paie
    import os
    from datetime import date

    today   = date.today()
    mois_1  = today.replace(day=1)
    # On génère pour le mois PRÉCÉDENT (le 1er du mois = génération du mois M-1)
    import calendar
    if mois_1.month == 1:
        mois_cible = mois_1.replace(year=mois_1.year-1, month=12)
    else:
        mois_cible = mois_1.replace(month=mois_1.month-1)

    employees = db.query(Employee).filter(Employee.statut == EmployeeStatut.actif).all()
    n = 0
    for emp in employees:
        # Chercher la fiche salariale du mois cible
        sal = db.query(EmployeeSalary).filter(
            EmployeeSalary.employee_id == emp.id,
            EmployeeSalary.mois == mois_cible
        ).first()
        if not sal:
            # Utiliser le dernier salaire connu
            sal = db.query(EmployeeSalary).filter(
                EmployeeSalary.employee_id == emp.id
            ).order_by(EmployeeSalary.mois.desc()).first()
        if not sal:
            continue
        # Déjà généré ?
        existing = db.query(FicheDepaieFile).filter(
            FicheDepaieFile.salary_id == sal.id,
            FicheDepaieFile.mois == mois_cible
        ).first()
        if existing:
            continue
        try:
            pdf  = generate_fiche_paie(sal.id, db, mois_override=mois_cible)
            ddir = os.path.join("uploads","employes",str(emp.id),"fiches")
            os.makedirs(ddir, exist_ok=True)
            fname = f"paie_{emp.matricule or emp.id}_{str(mois_cible)[:7]}.pdf"
            fpath = os.path.join(ddir, fname)
            with open(fpath,"wb") as f: f.write(pdf)
            fp = FicheDepaieFile(salary_id=sal.id, employee_id=emp.id,
                                  mois=mois_cible, file_path=fpath, genere_auto=1)
            db.add(fp)
            log_salary_to_finance(db, sal, emp)
            n += 1
        except Exception as e:
            print(f"[Paie Auto] Erreur {emp.nom}: {e}")
    if n: db.commit()
    print(f"[Paie Auto] {n} fiches générées pour {mois_cible}")
'''

# ══════════════════════════════════════════════════════════════════════════
# BACKEND: utils/pdf_paie.py  (canvas pur, corrigé, supporte mois_override)
# ══════════════════════════════════════════════════════════════════════════
files["backend/app/utils/pdf_paie.py"] = r'''
"""Fiche de paie PDF - canvas ReportLab pur, zéro Paragraph"""
import io
from datetime import date as _date

def generate_fiche_paie(salary_id: int, db, mois_override=None) -> bytes:
    from reportlab.pdfgen import canvas as rl_canvas
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.lib import colors as rl_colors

    from app.models.employee import Employee, EmployeeSalary
    from app.models.settings import CompanySettings

    sal = db.query(EmployeeSalary).filter(EmployeeSalary.id == salary_id).first()
    if not sal: raise ValueError(f"Salaire {salary_id} introuvable")
    emp = db.query(Employee).filter(Employee.id == sal.employee_id).first()
    if not emp: raise ValueError("Employé introuvable")
    co  = db.query(CompanySettings).first()

    def gs(o, a, d=""):
        try:
            v = getattr(o, a, None)
            return str(v) if v is not None else d
        except:
            return d

    co_name  = gs(co,"company_name","Mon Entreprise")
    co_addr  = gs(co,"company_address","")
    co_phone = gs(co,"company_phone","")
    co_email = gs(co,"company_email","")
    co_tax   = gs(co,"tax_number","")
    co_rne   = gs(co,"rne","")
    co_bank  = gs(co,"bank_name","")
    co_rib   = gs(co,"bank_rib","")
    currency = gs(co,"currency","TND")

    emp_full   = f"{emp.prenom} {emp.nom}"
    emp_mat    = emp.matricule or f"EMP-{emp.id:04d}"
    emp_poste  = emp.poste or "—"
    emp_dept   = emp.departement or "—"
    emp_cin    = emp.cin or "—"
    emp_addr   = (emp.adresse or "—")[:38]
    emp_hire   = str(emp.date_embauche) if emp.date_embauche else "—"
    contrat_v  = emp.type_contrat
    emp_contrat= str(contrat_v.value if hasattr(contrat_v,"value") else contrat_v).upper() if contrat_v else "CDI"

    base       = float(sal.montant_base or 0)
    bonus      = float(sal.bonus or 0)
    deductions = float(sal.deductions or 0)
    brut       = base + bonus
    net        = brut - deductions
    mois_d     = mois_override or sal.mois or _date.today().replace(day=1)
    mois_str   = str(mois_d)[:7]

    # Couleurs
    C_PRIM  = rl_colors.HexColor("#1d4ed8")
    C_DARK  = rl_colors.HexColor("#0f172a")
    C_GRAY  = rl_colors.HexColor("#64748b")
    C_LIGHT = rl_colors.HexColor("#f8fafc")
    C_BORD  = rl_colors.HexColor("#e2e8f0")
    C_GREEN = rl_colors.HexColor("#16a34a")
    C_RED   = rl_colors.HexColor("#dc2626")
    C_NET   = rl_colors.HexColor("#1e40af")
    C_WHITE = rl_colors.white
    C_BLUE2 = rl_colors.HexColor("#dbeafe")
    C_GRN2  = rl_colors.HexColor("#dcfce7")
    C_RED2  = rl_colors.HexColor("#fee2e2")

    buf = io.BytesIO()
    W, H = A4
    c = rl_canvas.Canvas(buf, pagesize=A4)
    L = 15*mm; R = W-15*mm; CW = R-L

    # ── HEADER ──────────────────────────────────────────────────────
    c.setFillColor(C_PRIM)
    c.rect(0, H-30*mm, W, 30*mm, fill=1, stroke=0)
    c.setFillColor(C_WHITE)
    c.setFont("Helvetica-Bold", 16)
    c.drawString(L, H-11*mm, co_name)
    c.setFont("Helvetica", 8)
    info_parts = [x for x in [co_addr, f"Tél: {co_phone}" if co_phone else "", co_email] if x]
    c.drawString(L, H-18*mm, "  ·  ".join(info_parts)[:90])
    tax_parts = [x for x in [f"MF: {co_tax}" if co_tax else "", f"RNE: {co_rne}" if co_rne else ""] if x]
    if tax_parts:
        c.drawString(L, H-24*mm, "  ·  ".join(tax_parts))
    c.setFont("Helvetica-Bold", 13)
    c.drawRightString(R, H-11*mm, "BULLETIN DE PAIE")
    c.setFont("Helvetica-Bold", 10)
    c.drawRightString(R, H-19*mm, f"Période : {mois_str}")
    c.setFont("Helvetica", 8)
    c.drawRightString(R, H-25*mm, f"Édité le : {_date.today().strftime('%d/%m/%Y')}")
    y = H - 35*mm

    # ── EMPLOYEE INFO ────────────────────────────────────────────────
    bh = 34*mm
    c.setFillColor(C_LIGHT); c.setStrokeColor(C_BORD)
    c.roundRect(L, y-bh, CW, bh, 2*mm, fill=1, stroke=1)
    # Titre bande
    c.setFillColor(C_DARK); c.roundRect(L, y-8*mm, CW, 8*mm, 2*mm, fill=1, stroke=0)
    c.rect(L, y-8*mm, CW, 4*mm, fill=1, stroke=0)
    c.setFillColor(C_WHITE); c.setFont("Helvetica-Bold", 9)
    c.drawString(L+4*mm, y-5.5*mm, "EMPLOYÉ")
    c.drawRightString(R-4*mm, y-5.5*mm, f"Matricule : {emp_mat}")
    # Colonnes
    col2 = L + CW*0.52
    left_rows  = [("Nom complet", emp_full), ("Poste", emp_poste), ("Département", emp_dept), ("CIN", emp_cin)]
    right_rows = [("Contrat", emp_contrat), ("Date embauche", emp_hire), ("Adresse", emp_addr)]
    yl = y - 12*mm
    for lbl, val in left_rows:
        c.setFont("Helvetica", 7.5); c.setFillColor(C_GRAY)
        c.drawString(L+4*mm, yl, lbl + " :")
        c.setFont("Helvetica-Bold", 7.5); c.setFillColor(C_DARK)
        c.drawString(L+30*mm, yl, val[:32])
        yl -= 5*mm
    yr = y - 12*mm
    for lbl, val in right_rows:
        c.setFont("Helvetica", 7.5); c.setFillColor(C_GRAY)
        c.drawString(col2, yr, lbl + " :")
        c.setFont("Helvetica-Bold", 7.5); c.setFillColor(C_DARK)
        c.drawString(col2+26*mm, yr, val[:28])
        yr -= 5*mm
    y -= bh + 6*mm

    # ── TABLE RÉMUNÉRATION ───────────────────────────────────────────
    c.setFont("Helvetica-Bold", 8.5); c.setFillColor(C_DARK)
    c.drawString(L, y, "DÉTAIL DE LA RÉMUNÉRATION")
    y -= 5*mm
    cw = [CW*0.56, CW*0.22, CW*0.22]
    cx = [L, L+cw[0], L+cw[0]+cw[1]]
    # En-tête
    c.setFillColor(C_DARK); c.roundRect(L, y-8*mm, CW, 8*mm, 1.5*mm, fill=1, stroke=0)
    c.setFillColor(C_WHITE); c.setFont("Helvetica-Bold", 8)
    for i,(h,w,x) in enumerate(zip(["Libellé","Base / Quantité","Montant"], cw, cx)):
        if i==0: c.drawString(x+3*mm, y-5*mm, h)
        else:    c.drawRightString(x+w-3*mm, y-5*mm, h)
    y -= 8*mm

    def trow(label, base_s, mont, bg=None, bold=False, color=None):
        nonlocal y
        rh = 7.5*mm
        if bg: c.setFillColor(bg); c.rect(L, y-rh, CW, rh, fill=1, stroke=0)
        c.setStrokeColor(C_BORD); c.line(L, y-rh, R, y-rh)
        fnt = "Helvetica-Bold" if bold else "Helvetica"
        clr = color or (C_DARK if not bold else C_PRIM)
        c.setFont(fnt, 8); c.setFillColor(clr)
        c.drawString(cx[0]+3*mm, y-rh/2-1.5*mm, str(label))
        c.setFont("Helvetica", 8); c.setFillColor(C_GRAY)
        c.drawRightString(cx[1]+cw[1]-3*mm, y-rh/2-1.5*mm, str(base_s))
        c.setFont(fnt, 8); c.setFillColor(clr)
        c.drawRightString(cx[2]+cw[2]-3*mm, y-rh/2-1.5*mm, f"{mont:,.3f} {currency}")
        y -= rh

    def sep(label):
        nonlocal y
        c.setFont("Helvetica-Bold", 7); c.setFillColor(C_GRAY)
        c.drawString(L+3*mm, y-4*mm, f"── {label} ──────────────────────────────────────────────")
        y -= 7*mm

    sep("GAINS")
    trow("Salaire de base", "1 mois", base, bg=C_BLUE2)
    if bonus > 0:
        trow("Bonus / Prime", "", bonus, bg=C_GRN2, color=C_GREEN)

    # Sous-total brut
    c.setStrokeColor(C_PRIM); c.setLineWidth(0.8)
    c.line(L, y, R, y); c.setLineWidth(0.5)
    trow("TOTAL BRUT", "", brut, bg=C_BLUE2, bold=True)
    y -= 4*mm

    sep("DÉDUCTIONS")
    if deductions > 0:
        trow("Déductions / Retenues", "", deductions, bg=C_RED2, color=C_RED)
    else:
        trow("Déductions", "—", 0, color=C_GRAY)

    # ── NET À PAYER ──────────────────────────────────────────────────
    y -= 5*mm
    c.setFillColor(C_NET)
    c.roundRect(L, y-16*mm, CW, 16*mm, 3*mm, fill=1, stroke=0)
    c.setFillColor(C_WHITE)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(L+6*mm, y-10*mm, "NET À PAYER")
    c.setFont("Helvetica-Bold", 18)
    c.drawRightString(R-6*mm, y-10.5*mm, f"{net:,.3f} {currency}")
    y -= 20*mm

    # ── RÉCAP + BANQUE ───────────────────────────────────────────────
    rh_box = 18*mm
    c.setFillColor(C_LIGHT); c.setStrokeColor(C_BORD)
    c.roundRect(L, y-rh_box, CW, rh_box, 2*mm, fill=1, stroke=1)
    c.setFont("Helvetica-Bold", 7.5); c.setFillColor(C_GRAY)
    c.drawString(L+4*mm, y-5*mm, "Récapitulatif")
    c.setFont("Helvetica", 8); c.setFillColor(C_DARK)
    c.drawString(L+4*mm, y-11*mm,
        f"Brut: {brut:,.3f}  |  Déductions: {deductions:,.3f}  |  Net: {net:,.3f} {currency}")
    if co_bank or co_rib:
        c.setFont("Helvetica", 7.5); c.setFillColor(C_GRAY)
        bk = f"Virement bancaire — {co_bank}" + (f" · RIB: {co_rib}" if co_rib else "")
        c.drawString(L+4*mm, y-rh_box+4*mm, bk[:70])
    y -= rh_box + 8*mm

    # ── SIGNATURES ───────────────────────────────────────────────────
    sw = CW/2 - 5*mm
    for i,(title,name) in enumerate([("L'Employeur",co_name),("L'Employé(e)",emp_full)]):
        bx = L + i*(sw+10*mm)
        c.setFillColor(C_LIGHT); c.setStrokeColor(C_BORD)
        c.roundRect(bx, y-22*mm, sw, 22*mm, 2*mm, fill=1, stroke=1)
        c.setFont("Helvetica-Bold", 8); c.setFillColor(C_GRAY)
        c.drawString(bx+4*mm, y-5.5*mm, title)
        c.setFont("Helvetica", 8); c.setFillColor(C_DARK)
        c.drawString(bx+4*mm, y-10.5*mm, name[:30])
        c.setStrokeColor(C_BORD)
        c.line(bx+4*mm, y-17*mm, bx+sw-4*mm, y-17*mm)
        c.setFont("Helvetica", 7); c.setFillColor(C_GRAY)
        c.drawString(bx+4*mm, y-20*mm, "Signature & cachet")
    y -= 26*mm

    # ── FOOTER ───────────────────────────────────────────────────────
    c.setStrokeColor(C_BORD); c.line(L, 20*mm, R, 20*mm)
    c.setFont("Helvetica", 7); c.setFillColor(C_GRAY)
    c.drawCentredString(W/2, 14*mm, f"Bulletin de paie — {co_name} — {mois_str} — Document confidentiel")
    c.drawCentredString(W/2, 10*mm, "STCRM v7.4")

    c.save(); buf.seek(0); return buf.read()
'''

# ══════════════════════════════════════════════════════════════════════════
# BACKEND: routes/finance.py  — dashboard complet
# ══════════════════════════════════════════════════════════════════════════
files["backend/app/routes/finance.py"] = '''
from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, extract, or_
from pydantic import BaseModel

from app.database import get_db
from app.models.finance import FinanceOperation, FinanceType, FicheDepaieFile
from app.models.invoice import Invoice, Payment, InvoiceStatut
from app.models.client  import Client
from app.models.employee import Employee, EmployeeSalary
from app.models.user    import User
from app.utils.auth     import get_current_user

router = APIRouter(prefix="/finance", tags=["Finance"])

# ── helpers ──────────────────────────────────────────────────────────────
def _cnom(c):
    if not c: return "—"
    if c.nom_pos: return c.nom_pos
    return f"{c.prenom or ''} {c.nom or ''}".strip() or f"Client #{c.id}"

def _op_out(o):
    return {
        "id":o.id,
        "type": str(o.type.value if hasattr(o.type,"value") else o.type),
        "categorie":o.categorie, "montant":float(o.montant or 0),
        "description":o.description, "date_op":str(o.date_op),
        "reference":o.reference, "notes":o.notes,
        "source_type":o.source_type, "source_id":o.source_id,
        "invoice_id":o.invoice_id, "payment_id":o.payment_id,
        "salary_id":o.salary_id, "employee_id":o.employee_id,
        "client_id":o.client_id,
        "client_nom": o.client_nom or (o.client.nom_pos or _cnom(o.client) if o.client else "—"),
        "user_id":o.user_id,
        "user_nom": o.user.full_name if o.user else None,
        "created_at":str(o.created_at),
    }

def _inv_out(inv, db):
    cl = db.query(Client).filter(Client.id==inv.client_id).first() if inv.client_id else None
    pays = db.query(Payment).filter(Payment.invoice_id==inv.id).all()
    statut = str(inv.statut.value if hasattr(inv.statut,"value") else inv.statut)
    return {
        "id":inv.id, "numero":inv.numero,
        "type": str(inv.type.value if hasattr(inv.type,"value") else inv.type),
        "statut":statut,
        "client_id":inv.client_id, "client_nom":_cnom(cl),
        "date_emission":str(inv.date_emission),
        "date_echeance":str(inv.date_echeance) if inv.date_echeance else None,
        "total_ttc":float(inv.total_ttc or 0),
        "total_paye":float(inv.total_paye or 0),
        "solde_restant":float(inv.solde_restant or 0),
        "nb_paiements":len(pays),
        "paiements":[{"id":p.id,"numero":p.numero,"montant":float(p.montant),
                      "mode":str(p.mode.value if hasattr(p.mode,"value") else p.mode),
                      "date_paiement":str(p.date_paiement)} for p in pays],
    }

def _pay_out(pay, db):
    inv = db.query(Invoice).filter(Invoice.id==pay.invoice_id).first() if pay.invoice_id else None
    cl  = db.query(Client).filter(Client.id==pay.client_id).first()   if pay.client_id else None
    return {
        "id":pay.id,"numero":pay.numero,
        "invoice_id":pay.invoice_id,
        "invoice_numero": inv.numero if inv else None,
        "client_id":pay.client_id, "client_nom":_cnom(cl),
        "montant":float(pay.montant or 0),
        "mode":str(pay.mode.value if hasattr(pay.mode,"value") else pay.mode),
        "date_paiement":str(pay.date_paiement),
        "reference":pay.reference, "notes":pay.notes,
        "created_at":str(pay.created_at),
    }

def _sal_fin_out(sal, db):
    emp = db.query(Employee).filter(Employee.id==sal.employee_id).first()
    net = float(sal.montant_base or 0)+float(sal.bonus or 0)-float(sal.deductions or 0)
    # Fiche de paie sauvegardée ?
    fp  = db.query(FicheDepaieFile).filter(FicheDepaieFile.salary_id==sal.id).first()
    return {
        "id":sal.id, "employee_id":sal.employee_id,
        "employee_nom": f"{emp.prenom} {emp.nom}" if emp else "—",
        "employee_poste": emp.poste if emp else "—",
        "employee_mat": emp.matricule if emp else "—",
        "montant_base":float(sal.montant_base or 0),
        "bonus":float(sal.bonus or 0),
        "deductions":float(sal.deductions or 0),
        "net":net, "mois":str(sal.mois),
        "has_pdf": fp is not None,
        "pdf_id":fp.id if fp else None,
        "genere_auto": bool(fp.genere_auto) if fp else False,
        "notes":sal.notes, "created_at":str(sal.created_at),
    }

# ── Schémas ───────────────────────────────────────────────────────────────
class OpCreate(BaseModel):
    type:str; categorie:str; montant:float
    description:Optional[str]=None; date_op:date
    reference:Optional[str]=None; notes:Optional[str]=None

class OpUpdate(BaseModel):
    type:Optional[str]=None; categorie:Optional[str]=None; montant:Optional[float]=None
    description:Optional[str]=None; date_op:Optional[date]=None
    reference:Optional[str]=None; notes:Optional[str]=None

# ══════════════════════════════════════════════════════════════════════════
# STATS GLOBALES
# ══════════════════════════════════════════════════════════════════════════
@router.get("/stats")
def get_stats(
    annee:Optional[int]=Query(None), mois:Optional[int]=Query(None),
    db:Session=Depends(get_db), u:User=Depends(get_current_user)
):
    q = db.query(FinanceOperation)
    if annee: q = q.filter(extract("year",  FinanceOperation.date_op)==annee)
    if mois:  q = q.filter(extract("month", FinanceOperation.date_op)==mois)

    all_ops = q.all()
    total_rec = sum(float(o.montant or 0) for o in all_ops if str(o.type.value if hasattr(o.type,"value") else o.type)=="recette")
    total_dep = sum(float(o.montant or 0) for o in all_ops if str(o.type.value if hasattr(o.type,"value") else o.type)=="depense")

    # Stats factures
    inv_q = db.query(Invoice)
    total_factures   = inv_q.count()
    total_ttc        = float(db.query(func.sum(Invoice.total_ttc)).scalar() or 0)
    total_paye_inv   = float(db.query(func.sum(Invoice.total_paye)).scalar() or 0)
    solde_restant    = float(db.query(func.sum(Invoice.solde_restant)).scalar() or 0)
    nb_impayees      = inv_q.filter(Invoice.statut.in_(["envoyee","partiellement_payee"])).count()
    nb_payees        = inv_q.filter(Invoice.statut=="payee").count()

    # Stats paiements
    nb_paiements     = db.query(Payment).count()
    total_encaisse   = float(db.query(func.sum(Payment.montant)).scalar() or 0)

    # Stats salaires
    nb_salaires      = db.query(EmployeeSalary).count()
    total_masse_sal  = float(db.query(func.sum(EmployeeSalary.montant_base)).scalar() or 0)

    # Par catégorie
    by_cat = {}
    for o in all_ops:
        t = str(o.type.value if hasattr(o.type,"value") else o.type)
        key = f"{t}:{o.categorie}"
        by_cat[key] = by_cat.get(key,0)+float(o.montant or 0)
    cats = [{"type":k.split(":")[0],"categorie":k.split(":")[1],"total":v} for k,v in by_cat.items()]
    cats.sort(key=lambda x:-x["total"])

    # Mensuel (12 derniers mois)
    from sqlalchemy import text
    monthly = db.execute(text(
        "SELECT DATE_FORMAT(date_op,'%Y-%m') as m, type, SUM(montant) as t "
        "FROM finance_operations GROUP BY m,type ORDER BY m DESC LIMIT 24"
    )).fetchall()
    monthly_data = [{"mois":r[0],"type":r[1],"total":float(r[2] or 0)} for r in monthly]

    return {
        "total_recettes":total_rec, "total_depenses":total_dep, "solde":total_rec-total_dep,
        "factures":{"total":total_factures,"total_ttc":total_ttc,"total_paye":total_paye_inv,
                    "solde_restant":solde_restant,"nb_impayees":nb_impayees,"nb_payees":nb_payees},
        "paiements":{"nb":nb_paiements,"total_encaisse":total_encaisse},
        "salaires":{"nb":nb_salaires,"masse_salariale":total_masse_sal},
        "by_categorie":cats, "monthly":monthly_data,
    }

# ══════════════════════════════════════════════════════════════════════════
# FACTURES (vue finance)
# ══════════════════════════════════════════════════════════════════════════
@router.get("/factures")
def get_factures_finance(
    page:int=Query(1,ge=1), page_size:int=Query(20,ge=1,le=100),
    statut:Optional[str]=Query(None),
    search:Optional[str]=Query(None),
    db:Session=Depends(get_db), u:User=Depends(get_current_user)
):
    q = db.query(Invoice)
    if statut: q=q.filter(Invoice.statut==statut)
    if search: q=q.filter(Invoice.numero.ilike(f"%{search}%"))
    total = q.count()
    invs  = q.order_by(Invoice.date_emission.desc()).offset((page-1)*page_size).limit(page_size).all()
    return {"total":total,"page":page,"page_size":page_size,
            "results":[_inv_out(i,db) for i in invs]}

# ══════════════════════════════════════════════════════════════════════════
# PAIEMENTS (vue finance)
# ══════════════════════════════════════════════════════════════════════════
@router.get("/paiements")
def get_paiements_finance(
    page:int=Query(1,ge=1), page_size:int=Query(20,ge=1,le=100),
    search:Optional[str]=Query(None),
    db:Session=Depends(get_db), u:User=Depends(get_current_user)
):
    q = db.query(Payment)
    if search: q=q.filter(Payment.numero.ilike(f"%{search}%"))
    total = q.count()
    pays  = q.order_by(Payment.date_paiement.desc()).offset((page-1)*page_size).limit(page_size).all()
    return {"total":total,"page":page,"page_size":page_size,
            "results":[_pay_out(p,db) for p in pays]}

# ══════════════════════════════════════════════════════════════════════════
# SALAIRES (vue finance)
# ══════════════════════════════════════════════════════════════════════════
@router.get("/salaires")
def get_salaires_finance(
    page:int=Query(1,ge=1), page_size:int=Query(20,ge=1,le=100),
    search:Optional[str]=Query(None), mois:Optional[str]=Query(None),
    db:Session=Depends(get_db), u:User=Depends(get_current_user)
):
    q = db.query(EmployeeSalary)
    if mois:
        try:
            from datetime import datetime
            m = datetime.strptime(mois+"-01","%Y-%m-%d").date()
            q = q.filter(EmployeeSalary.mois==m)
        except: pass
    if search:
        emp_ids = [e.id for e in db.query(Employee).filter(
            Employee.nom.ilike(f"%{search}%")|Employee.prenom.ilike(f"%{search}%")
        ).all()]
        q = q.filter(EmployeeSalary.employee_id.in_(emp_ids))
    total = q.count()
    sals  = q.order_by(EmployeeSalary.mois.desc()).offset((page-1)*page_size).limit(page_size).all()
    return {"total":total,"page":page,"page_size":page_size,
            "results":[_sal_fin_out(s,db) for s in sals]}

# ══════════════════════════════════════════════════════════════════════════
# OPÉRATIONS MANUELLES
# ══════════════════════════════════════════════════════════════════════════
@router.get("/")
def list_ops(
    page:int=Query(1,ge=1), page_size:int=Query(20,ge=1,le=100),
    type:Optional[str]=Query(None), search:Optional[str]=Query(None),
    source_type:Optional[str]=Query(None),
    date_debut:Optional[date]=Query(None), date_fin:Optional[date]=Query(None),
    db:Session=Depends(get_db), u:User=Depends(get_current_user)
):
    q = db.query(FinanceOperation)
    if type:        q=q.filter(FinanceOperation.type==type)
    if source_type: q=q.filter(FinanceOperation.source_type==source_type)
    if date_debut:  q=q.filter(FinanceOperation.date_op>=date_debut)
    if date_fin:    q=q.filter(FinanceOperation.date_op<=date_fin)
    if search:
        q=q.filter(or_(
            FinanceOperation.description.ilike(f"%{search}%"),
            FinanceOperation.reference.ilike(f"%{search}%"),
            FinanceOperation.categorie.ilike(f"%{search}%"),
            FinanceOperation.client_nom.ilike(f"%{search}%"),
        ))
    total = q.count()
    rows  = q.order_by(FinanceOperation.date_op.desc(),FinanceOperation.id.desc()).offset((page-1)*page_size).limit(page_size).all()
    return {"total":total,"page":page,"page_size":page_size,"results":[_op_out(o) for o in rows]}

@router.post("/")
def create_op(body:OpCreate, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    o = FinanceOperation(type=body.type,categorie=body.categorie,montant=body.montant,
                         description=body.description,date_op=body.date_op,
                         reference=body.reference,notes=body.notes,
                         source_type="manual",user_id=u.id)
    db.add(o); db.commit(); db.refresh(o); return _op_out(o)

@router.put("/{oid}")
def update_op(oid:int, body:OpUpdate, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    o=db.query(FinanceOperation).filter(FinanceOperation.id==oid).first()
    if not o: raise HTTPException(404,"Introuvable")
    if o.source_type and o.source_type!="manual":
        raise HTTPException(400,"Impossible de modifier une opération automatique")
    for k,v in body.model_dump(exclude_unset=True).items():
        if hasattr(o,k): setattr(o,k,v)
    db.commit(); db.refresh(o); return _op_out(o)

@router.delete("/{oid}")
def delete_op(oid:int, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    o=db.query(FinanceOperation).filter(FinanceOperation.id==oid).first()
    if not o: raise HTTPException(404,"Introuvable")
    if o.source_type and o.source_type!="manual":
        raise HTTPException(400,"Impossible de supprimer une opération automatique")
    db.delete(o); db.commit(); return {"message":"OK"}

# ── Forcer sync manuel ────────────────────────────────────────────────────
@router.post("/sync")
def force_sync(db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    if not u.is_admin: raise HTTPException(403,"Admin requis")
    from app.utils.finance_sync import sync_all_payments, sync_all_salaries
    sync_all_payments(db); sync_all_salaries(db)
    return {"message":"Sync terminé"}
'''

# ══════════════════════════════════════════════════════════════════════════
# BACKEND: routes/employee.py  (fiche de paie sauvegardée + lien finance)
# ══════════════════════════════════════════════════════════════════════════
files["backend/app/routes/employee.py"] = r'''
import os, uuid, io
from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, Form
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.database import get_db
from app.models.employee import (
    Employee, EmployeeSalary, EmployeeDocument, Resource, ResourceAssignment,
    EmployeeStatut, ResourceStatut
)
from app.models.user import User
from app.models.transaction import Transaction
from app.utils.auth import get_current_user

router     = APIRouter(prefix="/employes",  tags=["Employés"])
res_router = APIRouter(prefix="/ressources", tags=["Ressources"])

UPLOAD_EMP = os.path.join("uploads", "employes")
ALLOWED    = ["application/pdf","image/jpeg","image/png","image/jpg","image/webp",
               "application/msword",
               "application/vnd.openxmlformats-officedocument.wordprocessingml.document"]

def _s(v): return str(v) if v is not None else None
def _f(v): return float(v) if v is not None else 0.0

def _emp_out(e, db):
    sal = e.salaires[0] if e.salaires else None
    active_res = [a for a in e.assignments if a.date_fin is None or a.date_fin >= date.today()]
    lu = None
    if e.user:
        lu = {"id":e.user.id,"full_name":e.user.full_name,"email":e.user.email,
              "is_admin":bool(e.user.is_admin),"is_commercial":bool(getattr(e.user,"is_commercial",False))}
    return {
        "id":e.id,"matricule":e.matricule,"nom":e.nom,"prenom":e.prenom,
        "date_naissance":_s(e.date_naissance),"cin":e.cin,"cin_expiry":_s(e.cin_expiry),
        "photo_path":e.photo_path,"poste":e.poste,"departement":e.departement,
        "date_embauche":_s(e.date_embauche),
        "type_contrat":_s(e.type_contrat.value if hasattr(e.type_contrat,"value") else e.type_contrat),
        "statut":_s(e.statut.value if hasattr(e.statut,"value") else e.statut),
        "telephone":e.telephone,"email":e.email,"adresse":e.adresse,
        "contact_urgence":e.contact_urgence,"tel_urgence":e.tel_urgence,
        "notes":e.notes,"user_id":e.user_id,"linked_user":lu,
        "created_at":_s(e.created_at),
        "salaire_actuel":{
            "id":sal.id,"montant_base":_f(sal.montant_base),"bonus":_f(sal.bonus),
            "deductions":_f(sal.deductions),
            "net":_f(sal.montant_base)+_f(sal.bonus)-_f(sal.deductions),"mois":_s(sal.mois)
        } if sal else None,
        "nb_documents":len(e.documents),
        "nb_ressources_actives":len(active_res),
    }

def _sal_out(s, db=None):
    from app.models.finance import FicheDepaieFile
    fp = None
    if db:
        fp = db.query(FicheDepaieFile).filter(FicheDepaieFile.salary_id==s.id).first()
    return {
        "id":s.id,"employee_id":s.employee_id,
        "montant_base":_f(s.montant_base),"bonus":_f(s.bonus),"deductions":_f(s.deductions),
        "net":_f(s.montant_base)+_f(s.bonus)-_f(s.deductions),
        "mois":_s(s.mois),"notes":s.notes,"created_at":_s(s.created_at),
        "has_pdf": fp is not None,
        "pdf_id":  fp.id if fp else None,
    }

def _doc_out(d):
    return {"id":d.id,"employee_id":d.employee_id,
            "type":_s(d.type.value if hasattr(d.type,"value") else d.type),
            "nom":d.nom,"fichier_path":d.fichier_path,"fichier_nom":d.fichier_nom,
            "date_expiry":_s(d.date_expiry),"notes":d.notes,"created_at":_s(d.created_at)}

def _res_out(r, db):
    active = db.query(ResourceAssignment).filter(
        ResourceAssignment.resource_id==r.id,ResourceAssignment.date_fin==None).first()
    emp_info = None
    if active:
        e = db.query(Employee).filter(Employee.id==active.employee_id).first()
        if e: emp_info={"assignment_id":active.id,"employee_id":e.id,"prenom":e.prenom,"nom":e.nom,
                        "poste":e.poste,"date_debut":_s(active.date_debut)}
    return {"id":r.id,
            "type":_s(r.type.value if hasattr(r.type,"value") else r.type),
            "nom":r.nom,"description":r.description,"numero_serie":r.numero_serie,
            "immatriculation":r.immatriculation,"marque":r.marque,"modele":r.modele,
            "annee":r.annee,
            "statut":_s(r.statut.value if hasattr(r.statut,"value") else r.statut),
            "notes":r.notes,"created_at":_s(r.created_at),"assigned_to":emp_info}

def _gen_mat(db):
    y=date.today().year; c=db.query(Employee).filter(Employee.matricule.like(f"EMP-{y}-%")).count()
    return f"EMP-{y}-{str(c+1).zfill(4)}"

# ── Schemas ───────────────────────────────────────────────────────────────
class EmpCreate(BaseModel):
    nom:str; prenom:str; user_id:Optional[int]=None; matricule:Optional[str]=None
    date_naissance:Optional[date]=None; cin:Optional[str]=None; cin_expiry:Optional[date]=None
    poste:Optional[str]=None; departement:Optional[str]=None; date_embauche:Optional[date]=None
    type_contrat:Optional[str]="cdi"; telephone:Optional[str]=None; email:Optional[str]=None
    adresse:Optional[str]=None; contact_urgence:Optional[str]=None
    tel_urgence:Optional[str]=None; notes:Optional[str]=None

class EmpUpdate(BaseModel):
    nom:Optional[str]=None; prenom:Optional[str]=None; user_id:Optional[int]=None
    matricule:Optional[str]=None; date_naissance:Optional[date]=None
    cin:Optional[str]=None; cin_expiry:Optional[date]=None
    poste:Optional[str]=None; departement:Optional[str]=None; date_embauche:Optional[date]=None
    type_contrat:Optional[str]=None; statut:Optional[str]=None
    telephone:Optional[str]=None; email:Optional[str]=None; adresse:Optional[str]=None
    contact_urgence:Optional[str]=None; tel_urgence:Optional[str]=None; notes:Optional[str]=None

class SalCreate(BaseModel):
    montant_base:float; bonus:Optional[float]=0; deductions:Optional[float]=0
    mois:date; notes:Optional[str]=None

class ResCreate(BaseModel):
    type:str="equipement"; nom:str; description:Optional[str]=None
    numero_serie:Optional[str]=None; immatriculation:Optional[str]=None
    marque:Optional[str]=None; modele:Optional[str]=None; annee:Optional[int]=None; notes:Optional[str]=None

class ResUpdate(BaseModel):
    type:Optional[str]=None; nom:Optional[str]=None; description:Optional[str]=None
    numero_serie:Optional[str]=None; immatriculation:Optional[str]=None
    marque:Optional[str]=None; modele:Optional[str]=None; annee:Optional[int]=None
    statut:Optional[str]=None; notes:Optional[str]=None

class AssignBody(BaseModel):
    employee_id:int; date_debut:date; date_fin:Optional[date]=None; notes:Optional[str]=None

# ══════════════════════════════════════════════════════════════════════════
# EMPLOYEES
# ══════════════════════════════════════════════════════════════════════════
@router.get("/liste")
def liste_simple(db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    rows=db.query(Employee).filter(Employee.statut==EmployeeStatut.actif).order_by(Employee.nom).all()
    return [{"id":e.id,"nom":e.nom,"prenom":e.prenom,"poste":e.poste,
             "departement":e.departement,"matricule":e.matricule} for e in rows]

@router.get("/")
def list_employees(
    page:int=Query(1,ge=1),page_size:int=Query(20,ge=1,le=100),
    search:Optional[str]=Query(None),statut:Optional[str]=Query(None),
    departement:Optional[str]=Query(None),
    db:Session=Depends(get_db),u:User=Depends(get_current_user)
):
    q=db.query(Employee)
    if search: q=q.filter(Employee.nom.ilike(f"%{search}%")|Employee.prenom.ilike(f"%{search}%")|Employee.matricule.ilike(f"%{search}%")|Employee.poste.ilike(f"%{search}%"))
    if statut:      q=q.filter(Employee.statut==statut)
    if departement: q=q.filter(Employee.departement.ilike(f"%{departement}%"))
    total=q.count()
    return {"total":total,"page":page,"page_size":page_size,
            "results":[_emp_out(e,db) for e in q.order_by(Employee.nom).offset((page-1)*page_size).limit(page_size).all()]}

@router.get("/{eid}")
def get_employee(eid:int,db:Session=Depends(get_db),u:User=Depends(get_current_user)):
    e=db.query(Employee).filter(Employee.id==eid).first()
    if not e: raise HTTPException(404,"Employé introuvable")
    return _emp_out(e,db)

@router.post("/")
def create_employee(body:EmpCreate,db:Session=Depends(get_db),u:User=Depends(get_current_user)):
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
def update_employee(eid:int,body:EmpUpdate,db:Session=Depends(get_db),u:User=Depends(get_current_user)):
    if not u.is_admin: raise HTTPException(403,"Admin requis")
    e=db.query(Employee).filter(Employee.id==eid).first()
    if not e: raise HTTPException(404,"Introuvable")
    for k,v in body.model_dump(exclude_unset=True).items():
        if hasattr(e,k): setattr(e,k,v)
    db.commit(); db.refresh(e); return _emp_out(e,db)

@router.delete("/{eid}")
def delete_employee(eid:int,db:Session=Depends(get_db),u:User=Depends(get_current_user)):
    if not u.is_admin: raise HTTPException(403,"Admin requis")
    e=db.query(Employee).filter(Employee.id==eid).first()
    if not e: raise HTTPException(404,"Introuvable")
    db.delete(e); db.commit(); return {"message":"Employé supprimé"}

@router.post("/{eid}/photo")
async def upload_photo(eid:int,file:UploadFile=File(...),db:Session=Depends(get_db),u:User=Depends(get_current_user)):
    if not u.is_admin: raise HTTPException(403,"Admin requis")
    e=db.query(Employee).filter(Employee.id==eid).first()
    if not e: raise HTTPException(404,"Introuvable")
    if file.content_type not in ["image/jpeg","image/png","image/jpg","image/webp"]: raise HTTPException(400,"Image requise")
    d=os.path.join(UPLOAD_EMP,str(eid)); os.makedirs(d,exist_ok=True)
    ext=file.filename.rsplit(".",1)[-1] if "." in file.filename else "jpg"
    path=os.path.join(d,f"photo.{ext}")
    with open(path,"wb") as f: f.write(await file.read())
    e.photo_path=path; db.commit(); return {"path":path}

# ── SALAIRES ──────────────────────────────────────────────────────────────
@router.get("/{eid}/salaires")
def get_salaires(eid:int,db:Session=Depends(get_db),u:User=Depends(get_current_user)):
    e=db.query(Employee).filter(Employee.id==eid).first()
    if not e: raise HTTPException(404,"Introuvable")
    return [_sal_out(s,db) for s in e.salaires]

@router.post("/{eid}/salaires")
def add_salaire(eid:int,body:SalCreate,db:Session=Depends(get_db),u:User=Depends(get_current_user)):
    if not u.is_admin: raise HTTPException(403,"Admin requis")
    e=db.query(Employee).filter(Employee.id==eid).first()
    if not e: raise HTTPException(404,"Introuvable")
    s=EmployeeSalary(employee_id=eid,montant_base=body.montant_base,
                     bonus=body.bonus or 0,deductions=body.deductions or 0,
                     mois=body.mois,notes=body.notes)
    db.add(s); db.flush()
    # Log automatique dans finance
    try:
        from app.utils.finance_sync import log_salary_to_finance
        log_salary_to_finance(db, s, e, user_id=u.id)
    except Exception as ex:
        print(f"[Finance] Erreur log salaire: {ex}")
    db.commit(); db.refresh(s)
    return _sal_out(s, db)

@router.delete("/{eid}/salaires/{sid}")
def del_salaire(eid:int,sid:int,db:Session=Depends(get_db),u:User=Depends(get_current_user)):
    if not u.is_admin: raise HTTPException(403,"Admin requis")
    s=db.query(EmployeeSalary).filter(EmployeeSalary.id==sid,EmployeeSalary.employee_id==eid).first()
    if not s: raise HTTPException(404,"Introuvable")
    db.delete(s); db.commit(); return {"message":"OK"}

# ── FICHE DE PAIE PDF (génère ET sauvegarde) ──────────────────────────────
@router.get("/{eid}/salaires/{sid}/paie")
def get_fiche_paie(eid:int,sid:int,db:Session=Depends(get_db),u:User=Depends(get_current_user)):
    from app.utils.pdf_paie   import generate_fiche_paie
    from app.models.finance   import FicheDepaieFile
    try:
        e  = db.query(Employee).filter(Employee.id==eid).first()
        s  = db.query(EmployeeSalary).filter(EmployeeSalary.id==sid,EmployeeSalary.employee_id==eid).first()
        if not s: raise HTTPException(404,"Salaire introuvable")

        # Chercher PDF déjà sauvegardé
        fp = db.query(FicheDepaieFile).filter(FicheDepaieFile.salary_id==sid).first()
        if fp and os.path.exists(fp.file_path):
            with open(fp.file_path,"rb") as f: pdf = f.read()
        else:
            # Générer + sauvegarder
            pdf  = generate_fiche_paie(sid, db)
            ddir = os.path.join(UPLOAD_EMP,str(eid),"fiches"); os.makedirs(ddir,exist_ok=True)
            mois_str = str(s.mois)[:7] if s.mois else str(date.today())[:7]
            fname = f"paie_{e.matricule or eid}_{mois_str}.pdf"
            fpath = os.path.join(ddir,fname)
            with open(fpath,"wb") as f: f.write(pdf)
            if not fp:
                fp = FicheDepaieFile(salary_id=sid,employee_id=eid,
                                      mois=s.mois or date.today().replace(day=1),
                                      file_path=fpath,genere_auto=0)
                db.add(fp); db.commit()

        mois_str = str(s.mois)[:7] if s and s.mois else "paie"
        name = f"paie_{e.matricule or eid}_{mois_str}.pdf" if e else f"paie_{sid}.pdf"
        return StreamingResponse(io.BytesIO(pdf),media_type="application/pdf",
            headers={"Content-Disposition":f'inline; filename="{name}"',
                     "Content-Length":str(len(pdf)),
                     "Access-Control-Expose-Headers":"Content-Disposition"})
    except HTTPException: raise
    except Exception as err:
        import traceback; traceback.print_exc()
        raise HTTPException(500,f"Erreur PDF: {err}")

# ── DOCUMENTS ────────────────────────────────────────────────────────────
@router.get("/{eid}/documents")
def get_docs(eid:int,db:Session=Depends(get_db),u:User=Depends(get_current_user)):
    e=db.query(Employee).filter(Employee.id==eid).first()
    if not e: raise HTTPException(404,"Introuvable")
    return [_doc_out(d) for d in e.documents]

@router.post("/{eid}/documents")
async def upload_doc(
    eid:int, nom:str=Form(...), type:str=Form("autre"),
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
    from app.models.employee import EmployeeDocument
    doc=EmployeeDocument(employee_id=eid,type=type,nom=nom,fichier_path=path,
                         fichier_nom=fichier.filename,date_expiry=exp,notes=notes)
    db.add(doc); db.commit(); db.refresh(doc); return _doc_out(doc)

@router.get("/{eid}/documents/{did}/telecharger")
def dl_doc(eid:int,did:int,db:Session=Depends(get_db),u:User=Depends(get_current_user)):
    from app.models.employee import EmployeeDocument
    d=db.query(EmployeeDocument).filter(EmployeeDocument.id==did,EmployeeDocument.employee_id==eid).first()
    if not d: raise HTTPException(404,"Introuvable")
    if not os.path.exists(d.fichier_path): raise HTTPException(404,"Fichier manquant")
    return FileResponse(d.fichier_path,filename=d.fichier_nom)

@router.delete("/{eid}/documents/{did}")
def del_doc(eid:int,did:int,db:Session=Depends(get_db),u:User=Depends(get_current_user)):
    if not u.is_admin: raise HTTPException(403,"Admin requis")
    from app.models.employee import EmployeeDocument
    d=db.query(EmployeeDocument).filter(EmployeeDocument.id==did,EmployeeDocument.employee_id==eid).first()
    if not d: raise HTTPException(404,"Introuvable")
    if os.path.exists(d.fichier_path): os.remove(d.fichier_path)
    db.delete(d); db.commit(); return {"message":"OK"}

# ── ACTIVITÉ ──────────────────────────────────────────────────────────────
@router.get("/{eid}/activite")
def get_activite(eid:int,page:int=Query(1,ge=1),page_size:int=Query(20,ge=1,le=100),
                 db:Session=Depends(get_db),u:User=Depends(get_current_user)):
    e=db.query(Employee).filter(Employee.id==eid).first()
    if not e: raise HTTPException(404,"Introuvable")
    if not e.user_id: return {"total":0,"page":page,"page_size":page_size,"results":[],"message":"Aucun compte lié"}
    q=db.query(Transaction).filter(Transaction.user_id==e.user_id)
    total=q.count()
    rows=q.order_by(Transaction.created_at.desc()).offset((page-1)*page_size).limit(page_size).all()
    def tout(t): return {"id":t.id,"type":str(t.type.value if hasattr(t.type,"value") else t.type),"description":t.description,"montant":t.montant,"reference_type":t.reference_type,"reference_id":t.reference_id,"client_id":t.client_id,"created_at":str(t.created_at)}
    return {"total":total,"page":page,"page_size":page_size,"results":[tout(t) for t in rows]}

# ── RESSOURCES EMPLOYÉ ────────────────────────────────────────────────────
@router.get("/{eid}/ressources")
def emp_resources(eid:int,db:Session=Depends(get_db),u:User=Depends(get_current_user)):
    rows=db.query(ResourceAssignment).filter(ResourceAssignment.employee_id==eid).order_by(ResourceAssignment.date_debut.desc()).all()
    result=[]
    for a in rows:
        from app.models.employee import Resource
        r=db.query(Resource).filter(Resource.id==a.resource_id).first()
        if r: result.append({"assignment_id":a.id,"resource_id":r.id,
            "type":_s(r.type.value if hasattr(r.type,"value") else r.type),
            "nom":r.nom,"marque":r.marque,"modele":r.modele,
            "immatriculation":r.immatriculation,"numero_serie":r.numero_serie,
            "date_debut":_s(a.date_debut),"date_fin":_s(a.date_fin),
            "actif":a.date_fin is None,"notes":a.notes})
    return result

# ══════════════════════════════════════════════════════════════════════════
# RESOURCES
# ══════════════════════════════════════════════════════════════════════════
@res_router.get("/")
def list_resources(
    page:int=Query(1,ge=1),page_size:int=Query(20,ge=1,le=100),
    search:Optional[str]=Query(None),type:Optional[str]=Query(None),statut:Optional[str]=Query(None),
    db:Session=Depends(get_db),u:User=Depends(get_current_user)
):
    from app.models.employee import Resource
    q=db.query(Resource)
    if search: q=q.filter(Resource.nom.ilike(f"%{search}%")|Resource.immatriculation.ilike(f"%{search}%")|Resource.numero_serie.ilike(f"%{search}%"))
    if type:   q=q.filter(Resource.type==type)
    if statut: q=q.filter(Resource.statut==statut)
    total=q.count()
    return {"total":total,"page":page,"page_size":page_size,
            "results":[_res_out(r,db) for r in q.order_by(Resource.nom).offset((page-1)*page_size).limit(page_size).all()]}

@res_router.get("/{rid}")
def get_resource(rid:int,db:Session=Depends(get_db),u:User=Depends(get_current_user)):
    from app.models.employee import Resource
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
def create_resource(body:ResCreate,db:Session=Depends(get_db),u:User=Depends(get_current_user)):
    if not u.is_admin: raise HTTPException(403,"Admin requis")
    from app.models.employee import Resource
    r=Resource(**body.model_dump()); db.add(r); db.commit(); db.refresh(r); return _res_out(r,db)

@res_router.put("/{rid}")
def update_resource(rid:int,body:ResUpdate,db:Session=Depends(get_db),u:User=Depends(get_current_user)):
    if not u.is_admin: raise HTTPException(403,"Admin requis")
    from app.models.employee import Resource
    r=db.query(Resource).filter(Resource.id==rid).first()
    if not r: raise HTTPException(404,"Introuvable")
    for k,v in body.model_dump(exclude_unset=True).items():
        if hasattr(r,k): setattr(r,k,v)
    db.commit(); db.refresh(r); return _res_out(r,db)

@res_router.delete("/{rid}")
def delete_resource(rid:int,db:Session=Depends(get_db),u:User=Depends(get_current_user)):
    if not u.is_admin: raise HTTPException(403,"Admin requis")
    from app.models.employee import Resource
    r=db.query(Resource).filter(Resource.id==rid).first()
    if not r: raise HTTPException(404,"Introuvable")
    db.delete(r); db.commit(); return {"message":"OK"}

@res_router.post("/{rid}/affecter")
def assign_resource(rid:int,body:AssignBody,db:Session=Depends(get_db),u:User=Depends(get_current_user)):
    if not u.is_admin: raise HTTPException(403,"Admin requis")
    from app.models.employee import Resource
    r=db.query(Resource).filter(Resource.id==rid).first()
    if not r: raise HTTPException(404,"Ressource introuvable")
    if not db.query(Employee).filter(Employee.id==body.employee_id).first(): raise HTTPException(404,"Employé introuvable")
    active=db.query(ResourceAssignment).filter(ResourceAssignment.resource_id==rid,ResourceAssignment.date_fin==None).first()
    if active: active.date_fin=body.date_debut
    a=ResourceAssignment(resource_id=rid,employee_id=body.employee_id,
                         date_debut=body.date_debut,date_fin=body.date_fin,notes=body.notes)
    db.add(a); r.statut=ResourceStatut.assigne; db.commit(); db.refresh(a)
    return {"id":a.id,"resource_id":a.resource_id,"employee_id":a.employee_id,
            "date_debut":_s(a.date_debut),"date_fin":_s(a.date_fin)}

@res_router.post("/assignments/{aid}/retourner")
def return_resource(aid:int,db:Session=Depends(get_db),u:User=Depends(get_current_user)):
    if not u.is_admin: raise HTTPException(403,"Admin requis")
    from app.models.employee import Resource
    a=db.query(ResourceAssignment).filter(ResourceAssignment.id==aid).first()
    if not a: raise HTTPException(404,"Introuvable")
    a.date_fin=date.today()
    r=db.query(Resource).filter(Resource.id==a.resource_id).first()
    if r: r.statut=ResourceStatut.disponible
    db.commit(); return {"message":"Ressource retournée","date_fin":str(date.today())}
'''

# ══════════════════════════════════════════════════════════════════════════
# BACKEND: routes/invoice.py  (patch: log paiement → finance)
# ══════════════════════════════════════════════════════════════════════════
files["backend/app/routes/invoice_patch.py"] = '''
"""
Ce fichier est un PATCH à insérer dans create_payment dans routes/invoice.py
Après db.add(payment) et avant db.commit(), ajouter:

    # Log automatique dans finance
    try:
        from app.utils.finance_sync import log_payment_to_finance
        inv_obj    = db.query(Invoice).filter(Invoice.id==pay_in.invoice_id).first()
        client_obj = db.query(Client).filter(Client.id==pay_in.client_id).first() if pay_in.client_id else None
        from app.models.client import Client as ClientModel
        log_payment_to_finance(db, payment, inv_obj, client_obj, user_id=current_user.id)
    except Exception as ex:
        print(f"[Finance] Erreur log paiement: {ex}")

Ce patch s'applique manuellement car routes/invoice.py est déjà stable.
Ou relancer stcrm_finance_complete.py qui écrit la version complète.
'''

# ══════════════════════════════════════════════════════════════════════════
# BACKEND: main.py  (startup sync + scheduler mensuel)
# ══════════════════════════════════════════════════════════════════════════
files["backend/main.py"] = '''
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.config import settings
from app.database import Base, engine, SessionLocal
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

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Sync au démarrage
    db = SessionLocal()
    try:
        from app.utils.finance_sync import sync_all_payments, sync_all_salaries
        sync_all_payments(db)
        sync_all_salaries(db)
    except Exception as e:
        print(f"[Startup Sync] {e}")
    finally:
        db.close()

    # Scheduler mensuel pour fiches de paie auto (1er du mois)
    try:
        from apscheduler.schedulers.asyncio import AsyncIOScheduler
        from apscheduler.triggers.cron import CronTrigger

        scheduler = AsyncIOScheduler()

        def _run_monthly():
            db2 = SessionLocal()
            try:
                from app.utils.finance_sync import generate_monthly_fiches
                generate_monthly_fiches(db2)
            except Exception as ex:
                print(f"[Scheduler] Erreur: {ex}")
            finally:
                db2.close()

        scheduler.add_job(_run_monthly, CronTrigger(day=1, hour=6, minute=0))
        scheduler.start()
        print("[Scheduler] Démarré — fiches de paie auto le 1er de chaque mois à 6h")
        app.state.scheduler = scheduler
    except ImportError:
        print("[Scheduler] APScheduler non installé — pip install apscheduler")
    except Exception as e:
        print(f"[Scheduler] Erreur démarrage: {e}")

    yield

    # Shutdown
    if hasattr(app.state, "scheduler"):
        app.state.scheduler.shutdown()

app = FastAPI(title="STCRM API", version="7.4.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for d in [settings.UPLOAD_DIR, os.path.join("uploads","employes"), os.path.join("uploads","logo")]:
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

# ══════════════════════════════════════════════════════════════════════════
# FRONTEND: pages/finance/FinanceList.jsx  — dashboard complet 5 onglets
# ══════════════════════════════════════════════════════════════════════════
files["frontend/src/pages/finance/FinanceList.jsx"] = r"""
import { useEffect, useState, useCallback } from "react"
import API from "../../api"
import SearchBar from "../../components/ui/SearchBar"
import Pagination from "../../components/ui/Pagination"
import Modal from "../../components/ui/Modal"
import { sidebarEvents } from "../../components/layout/Sidebar"

const TABS = ["Vue globale","Factures","Paiements","Salaires","Opérations"]
const TODAY = new Date().toISOString().split("T")[0]
const EMPTY_OP = {type:"recette",categorie:"",montant:"",description:"",date_op:TODAY,reference:"",notes:""}
const CAT_REC  = ["Ventes","Prestations","Paiement client","Remboursement","Subvention","Autre recette"]
const CAT_DEP  = ["Salaires","Loyer","Charges sociales","Fournisseur","Carburant","Maintenance","Communication","Autre dépense"]
const ST_INV   = {payee:"bg-green-100 text-green-700",partiellement_payee:"bg-yellow-100 text-yellow-700",envoyee:"bg-blue-100 text-blue-700",brouillon:"bg-gray-100 text-gray-500",annulee:"bg-red-100 text-red-600"}
const ST_LBL   = {payee:"Payée",partiellement_payee:"Part. payée",envoyee:"Envoyée",brouillon:"Brouillon",annulee:"Annulée"}
const MODE_LBL = {especes:"Espèces",cheque:"Chèque",virement:"Virement",carte:"Carte",autre:"Autre"}

const fmt = v => parseFloat(v||0).toLocaleString("fr-TN",{minimumFractionDigits:3})
const fmtDate = v => v ? new Date(v+"T00:00:00").toLocaleDateString("fr-FR") : "—"

export default function FinanceList() {
  const [tab,setTab]         = useState("Vue globale")
  const [stats,setStats]     = useState(null)
  const [loading,setLoading] = useState(true)

  // Factures
  const [invoices,setInvoices]   = useState([]); const [invTotal,setInvTotal] = useState(0)
  const [invPage,setInvPage]     = useState(1);  const [invStatF,setInvStatF] = useState("")
  const [invSearch,setInvSearch] = useState(""); const [invLoading,setInvLoading] = useState(false)

  // Paiements
  const [payments,setPayments]   = useState([]); const [payTotal,setPayTotal] = useState(0)
  const [payPage,setPayPage]     = useState(1);  const [paySearch,setPaySearch] = useState("")
  const [payLoading,setPayLoading] = useState(false)

  // Salaires
  const [salaires,setSalaires]   = useState([]); const [salTotal,setSalTotal] = useState(0)
  const [salPage,setSalPage]     = useState(1);  const [salSearch,setSalSearch] = useState("")
  const [salMois,setSalMois]     = useState(""); const [salLoading,setSalLoading] = useState(false)

  // Opérations manuelles
  const [ops,setOps]             = useState([]); const [opsTotal,setOpsTotal] = useState(0)
  const [opsPage,setOpsPage]     = useState(1);  const [opsSearch,setOpsSearch] = useState("")
  const [opsTypeF,setOpsTypeF]   = useState(""); const [opsLoading,setOpsLoading] = useState(false)
  const [opOpen,setOpOpen]       = useState(false); const [editOp,setEditOp] = useState(null)
  const [opForm,setOpForm]       = useState(EMPTY_OP); const [catInput,setCatInput] = useState("")
  const [saving,setSaving]       = useState(false)

  // Expanded invoice
  const [expandedInv,setExpandedInv] = useState(null)

  const loadStats = useCallback(async()=>{
    try {
      const y=new Date().getFullYear()
      const {data}=await API.get("/finance/stats",{params:{annee:y}})
      setStats(data)
    } catch {} finally { setLoading(false) }
  },[])

  const loadInvoices = useCallback(async()=>{
    setInvLoading(true)
    try {
      const p={page:invPage,page_size:20}
      if(invStatF)  p.statut=invStatF
      if(invSearch) p.search=invSearch
      const {data}=await API.get("/finance/factures",{params:p})
      setInvoices(data.results||[]); setInvTotal(data.total||0)
    } finally { setInvLoading(false) }
  },[invPage,invStatF,invSearch])

  const loadPayments = useCallback(async()=>{
    setPayLoading(true)
    try {
      const p={page:payPage,page_size:20}; if(paySearch) p.search=paySearch
      const {data}=await API.get("/finance/paiements",{params:p})
      setPayments(data.results||[]); setPayTotal(data.total||0)
    } finally { setPayLoading(false) }
  },[payPage,paySearch])

  const loadSalaires = useCallback(async()=>{
    setSalLoading(true)
    try {
      const p={page:salPage,page_size:20}
      if(salSearch) p.search=salSearch; if(salMois) p.mois=salMois
      const {data}=await API.get("/finance/salaires",{params:p})
      setSalaires(data.results||[]); setSalTotal(data.total||0)
    } finally { setSalLoading(false) }
  },[salPage,salSearch,salMois])

  const loadOps = useCallback(async()=>{
    setOpsLoading(true)
    try {
      const p={page:opsPage,page_size:20,source_type:"manual"}
      if(opsSearch) p.search=opsSearch; if(opsTypeF) p.type=opsTypeF
      const {data}=await API.get("/finance/",{params:p})
      setOps(data.results||[]); setOpsTotal(data.total||0)
    } finally { setOpsLoading(false) }
  },[opsPage,opsSearch,opsTypeF])

  useEffect(()=>{ loadStats() },[loadStats])
  useEffect(()=>{ if(tab==="Factures")          loadInvoices() },[tab,loadInvoices])
  useEffect(()=>{ if(tab==="Paiements")         loadPayments() },[tab,loadPayments])
  useEffect(()=>{ if(tab==="Salaires")          loadSalaires() },[tab,loadSalaires])
  useEffect(()=>{ if(tab==="Opérations")        loadOps()      },[tab,loadOps])
  useEffect(()=>{ setInvPage(1) },[invStatF,invSearch])
  useEffect(()=>{ setPayPage(1) },[paySearch])
  useEffect(()=>{ setSalPage(1) },[salSearch,salMois])
  useEffect(()=>{ setOpsPage(1) },[opsSearch,opsTypeF])

  useEffect(()=>{
    const h=()=>{ setOpForm(EMPTY_OP); setCatInput(""); setEditOp(null); setOpOpen(true) }
    sidebarEvents.on("new-op",h); return ()=>sidebarEvents.off("new-op",h)
  },[])

  // Fiche de paie PDF
  const openPaie = async(eid,sid)=>{
    try {
      const res=await fetch(`http://127.0.0.1:8800/employes/${eid}/salaires/${sid}/paie`,
        {headers:{Authorization:`Bearer ${localStorage.getItem("token")}`}})
      if(!res.ok) throw new Error(`HTTP ${res.status}`)
      const blob=await res.blob()
      window.open(URL.createObjectURL(blob),"_blank")
    } catch(e){ alert("Erreur PDF: "+e.message) }
  }

  // Sync manuelle
  const doSync = async()=>{
    try { await API.post("/finance/sync"); loadStats(); alert("Synchronisation terminée") }
    catch(e){ alert(e.response?.data?.detail||"Erreur sync") }
  }

  // Opération manuelle
  const saveOp = async()=>{
    const cat=catInput.trim()||opForm.categorie
    if(!cat||!opForm.montant||parseFloat(opForm.montant)<=0||!opForm.date_op){
      alert("Catégorie, montant > 0 et date requis"); return
    }
    setSaving(true)
    try {
      const body={type:opForm.type,categorie:cat,montant:parseFloat(opForm.montant),
                  description:opForm.description||null,date_op:opForm.date_op,
                  reference:opForm.reference||null,notes:opForm.notes||null}
      if(editOp) await API.put(`/finance/${editOp.id}`,body)
      else       await API.post("/finance/",body)
      setOpOpen(false); setOpForm(EMPTY_OP); setCatInput(""); setEditOp(null)
      loadOps(); loadStats()
    } catch(e){ alert(e.response?.data?.detail||"Erreur") }
    finally { setSaving(false) }
  }

  const delOp = async(id)=>{
    if(!confirm("Supprimer ?")) return
    await API.delete(`/finance/${id}`); loadOps(); loadStats()
  }

  // ── RENDER ───────────────────────────────────────────────────────────────
  const S = stats

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Finance</h1>
          <p className="text-gray-500 text-sm">Vue consolidée — factures, paiements, salaires</p>
        </div>
        <div className="flex gap-2">
          <button onClick={doSync} className="btn-secondary text-xs px-3 py-2">🔄 Sync</button>
          <button onClick={()=>{setOpForm(EMPTY_OP);setCatInput("");setEditOp(null);setOpOpen(true)}} className="btn-primary">+ Opération</button>
        </div>
      </div>

      {/* Stat cards */}
      {S && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
          <div className="card p-4 border-l-4 border-green-400">
            <p className="text-[10px] text-gray-400 uppercase font-bold mb-1">Recettes (année)</p>
            <p className="text-xl font-bold text-green-600">+{fmt(S.total_recettes)}</p>
            <p className="text-xs text-gray-400 mt-0.5">TND</p>
          </div>
          <div className="card p-4 border-l-4 border-red-400">
            <p className="text-[10px] text-gray-400 uppercase font-bold mb-1">Dépenses (année)</p>
            <p className="text-xl font-bold text-red-500">-{fmt(S.total_depenses)}</p>
            <p className="text-xs text-gray-400 mt-0.5">TND</p>
          </div>
          <div className={`card p-4 border-l-4 ${S.solde>=0?"border-blue-400":"border-orange-400"}`}>
            <p className="text-[10px] text-gray-400 uppercase font-bold mb-1">Solde net</p>
            <p className={`text-xl font-bold ${S.solde>=0?"text-blue-600":"text-orange-500"}`}>
              {S.solde>=0?"+":""}{fmt(S.solde)}
            </p>
            <p className="text-xs text-gray-400 mt-0.5">TND</p>
          </div>
          <div className="card p-4 border-l-4 border-yellow-400">
            <p className="text-[10px] text-gray-400 uppercase font-bold mb-1">Impayé</p>
            <p className="text-xl font-bold text-yellow-600">{fmt(S.factures?.solde_restant)}</p>
            <p className="text-xs text-gray-400 mt-0.5">{S.factures?.nb_impayees} facture(s)</p>
          </div>
        </div>
      )}

      {/* Tabs */}
      <div className="card p-0">
        <div className="flex border-b border-gray-200 dark:border-gray-800 overflow-x-auto">
          {TABS.map(t=>(
            <button key={t} onClick={()=>setTab(t)}
              className={["px-5 py-3 text-sm font-medium whitespace-nowrap border-b-2 -mb-px transition-colors",
                tab===t?"border-blue-600 text-blue-600":"border-transparent text-gray-500 hover:text-gray-700"
              ].join(" ")}>
              {t}
            </button>
          ))}
        </div>

        {/* ── VUE GLOBALE ── */}
        {tab==="Vue globale" && (
          <div className="p-5 space-y-6">
            {loading ? <div className="flex justify-center py-10"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"/></div> : !S ? <p className="text-gray-400 text-center py-10">Aucune donnée</p> : (
              <>
                {/* Mini stats modules */}
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                  <div className="bg-blue-50 dark:bg-blue-900/20 rounded-2xl p-4">
                    <p className="text-xs font-bold text-blue-600 mb-2">🧾 FACTURES</p>
                    <p className="text-2xl font-bold text-gray-900 dark:text-white">{fmt(S.factures?.total_ttc)} <span className="text-sm font-normal text-gray-400">TND</span></p>
                    <p className="text-xs text-gray-500 mt-1">Encaissé: {fmt(S.factures?.total_paye)} TND</p>
                    <p className="text-xs text-red-500">Impayé: {fmt(S.factures?.solde_restant)} TND</p>
                    <div className="flex gap-2 mt-2">
                      <span className="text-xs bg-green-100 text-green-700 px-2 py-0.5 rounded-lg">{S.factures?.nb_payees} payées</span>
                      <span className="text-xs bg-yellow-100 text-yellow-700 px-2 py-0.5 rounded-lg">{S.factures?.nb_impayees} impayées</span>
                    </div>
                  </div>
                  <div className="bg-green-50 dark:bg-green-900/20 rounded-2xl p-4">
                    <p className="text-xs font-bold text-green-600 mb-2">💰 PAIEMENTS</p>
                    <p className="text-2xl font-bold text-gray-900 dark:text-white">{fmt(S.paiements?.total_encaisse)} <span className="text-sm font-normal text-gray-400">TND</span></p>
                    <p className="text-xs text-gray-500 mt-1">{S.paiements?.nb} paiement(s) enregistré(s)</p>
                  </div>
                  <div className="bg-orange-50 dark:bg-orange-900/20 rounded-2xl p-4">
                    <p className="text-xs font-bold text-orange-600 mb-2">👔 MASSE SALARIALE</p>
                    <p className="text-2xl font-bold text-gray-900 dark:text-white">{fmt(S.salaires?.masse_salariale)} <span className="text-sm font-normal text-gray-400">TND</span></p>
                    <p className="text-xs text-gray-500 mt-1">{S.salaires?.nb} fiche(s) de salaire</p>
                  </div>
                </div>

                {/* Breakdown catégories */}
                {S.by_categorie?.length>0 && (
                  <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                    {["recette","depense"].map(t=>{
                      const items=S.by_categorie.filter(c=>c.type===t).slice(0,8)
                      if(!items.length) return null
                      const maxV=Math.max(...items.map(i=>i.total),1)
                      return (
                        <div key={t}>
                          <h3 className={`font-semibold mb-3 text-sm ${t==="recette"?"text-green-600":"text-red-500"}`}>
                            {t==="recette"?"📈 Recettes par catégorie":"📉 Dépenses par catégorie"}
                          </h3>
                          <div className="space-y-2">
                            {items.map(c=>(
                              <div key={c.categorie}>
                                <div className="flex justify-between text-xs mb-1">
                                  <span className="text-gray-600 dark:text-gray-300">{c.categorie}</span>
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

                {/* Mensuel */}
                {S.monthly?.length>0 && (
                  <div>
                    <h3 className="font-semibold text-sm text-gray-700 dark:text-gray-300 mb-3">📅 Historique mensuel</h3>
                    <div className="overflow-x-auto">
                      <table className="table text-xs">
                        <thead><tr><th>Mois</th><th className="text-green-600">Recettes</th><th className="text-red-500">Dépenses</th><th>Solde</th></tr></thead>
                        <tbody>
                          {(() => {
                            const byMois = {}
                            S.monthly.forEach(r=>{ if(!byMois[r.mois]) byMois[r.mois]={rec:0,dep:0}; if(r.type==="recette") byMois[r.mois].rec+=r.total; else byMois[r.mois].dep+=r.total })
                            return Object.entries(byMois).slice(0,12).map(([m,v])=>(
                              <tr key={m}>
                                <td className="font-mono">{m}</td>
                                <td className="text-green-600 font-medium">+{fmt(v.rec)}</td>
                                <td className="text-red-500 font-medium">-{fmt(v.dep)}</td>
                                <td className={`font-bold ${v.rec-v.dep>=0?"text-blue-600":"text-orange-500"}`}>
                                  {v.rec-v.dep>=0?"+":""}{fmt(v.rec-v.dep)}
                                </td>
                              </tr>
                            ))
                          })()}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}
              </>
            )}
          </div>
        )}

        {/* ── FACTURES ── */}
        {tab==="Factures" && (
          <div>
            <div className="flex gap-3 p-4 border-b border-gray-100 dark:border-gray-800 flex-wrap">
              <div className="flex-1"><SearchBar value={invSearch} onChange={setInvSearch} placeholder="N° facture..."/></div>
              <select value={invStatF} onChange={e=>setInvStatF(e.target.value)} className="input w-auto min-w-[160px]">
                <option value="">Tous statuts</option>
                {Object.entries(ST_LBL).map(([k,v])=><option key={k} value={k}>{v}</option>)}
              </select>
            </div>
            <table className="table">
              <thead><tr><th>N°</th><th>Client</th><th>Date</th><th>Total TTC</th><th>Encaissé</th><th>Reste</th><th>Statut</th><th></th></tr></thead>
              <tbody>
                {invLoading && <tr><td colSpan={8} className="py-12 text-center"><div className="flex justify-center"><div className="animate-spin rounded-full h-6 w-6 border-b-2 border-blue-600"/></div></td></tr>}
                {!invLoading && invoices.length===0 && <tr><td colSpan={8} className="py-12 text-center text-gray-400">Aucune facture</td></tr>}
                {invoices.map(inv=>(
                  <>
                    <tr key={inv.id} className="cursor-pointer" onClick={()=>setExpandedInv(expandedInv===inv.id?null:inv.id)}>
                      <td className="font-mono font-semibold text-blue-600">{inv.numero}</td>
                      <td className="text-sm">{inv.client_nom}</td>
                      <td className="text-sm text-gray-500">{fmtDate(inv.date_emission)}</td>
                      <td className="font-bold">{fmt(inv.total_ttc)}</td>
                      <td className="text-green-600 font-medium">{fmt(inv.total_paye)}</td>
                      <td className={`font-bold ${inv.solde_restant>0?"text-red-500":"text-gray-400"}`}>{fmt(inv.solde_restant)}</td>
                      <td><span className={`text-xs px-2 py-1 rounded-lg font-medium ${ST_INV[inv.statut]||"bg-gray-100 text-gray-500"}`}>{ST_LBL[inv.statut]||inv.statut}</span></td>
                      <td><span className="text-gray-400 text-xs">{expandedInv===inv.id?"▲":"▼"}</span></td>
                    </tr>
                    {expandedInv===inv.id && inv.paiements?.length>0 && (
                      <tr key={`exp-${inv.id}`}>
                        <td colSpan={8} className="bg-gray-50 dark:bg-gray-800/50 px-6 py-3">
                          <p className="text-xs font-bold text-gray-400 mb-2">PAIEMENTS ({inv.paiements.length})</p>
                          <div className="space-y-1">
                            {inv.paiements.map(p=>(
                              <div key={p.id} className="flex items-center gap-4 text-xs">
                                <span className="font-mono text-gray-500">{p.numero}</span>
                                <span className="font-bold text-green-600">+{fmt(p.montant)} TND</span>
                                <span className="bg-gray-200 dark:bg-gray-700 text-gray-600 dark:text-gray-300 px-2 py-0.5 rounded">{MODE_LBL[p.mode]||p.mode}</span>
                                <span className="text-gray-400">{fmtDate(p.date_paiement)}</span>
                              </div>
                            ))}
                          </div>
                        </td>
                      </tr>
                    )}
                    {expandedInv===inv.id && (!inv.paiements||inv.paiements.length===0) && (
                      <tr key={`exp0-${inv.id}`}>
                        <td colSpan={8} className="bg-gray-50 dark:bg-gray-800/50 px-6 py-2 text-xs text-gray-400">Aucun paiement enregistré</td>
                      </tr>
                    )}
                  </>
                ))}
              </tbody>
            </table>
            <div className="px-4 py-3 border-t border-gray-100 dark:border-gray-800">
              <Pagination page={invPage} pageSize={20} total={invTotal} onPageChange={setInvPage}/>
            </div>
          </div>
        )}

        {/* ── PAIEMENTS ── */}
        {tab==="Paiements" && (
          <div>
            <div className="flex gap-3 p-4 border-b border-gray-100 dark:border-gray-800">
              <div className="flex-1"><SearchBar value={paySearch} onChange={setPaySearch} placeholder="N° paiement..."/></div>
            </div>
            {/* Résumé rapide */}
            {payments.length>0 && (
              <div className="flex gap-4 px-4 py-2 bg-green-50 dark:bg-green-900/10 text-sm text-green-700 border-b border-green-100 dark:border-green-900/20">
                <span className="font-bold">Total page: {fmt(payments.reduce((s,p)=>s+p.montant,0))} TND</span>
                <span>· {payments.length} paiement(s)</span>
              </div>
            )}
            <table className="table">
              <thead><tr><th>N°</th><th>Facture</th><th>Client</th><th>Date</th><th>Mode</th><th>Montant</th><th>Réf.</th></tr></thead>
              <tbody>
                {payLoading && <tr><td colSpan={7} className="py-12 text-center"><div className="flex justify-center"><div className="animate-spin rounded-full h-6 w-6 border-b-2 border-blue-600"/></div></td></tr>}
                {!payLoading && payments.length===0 && <tr><td colSpan={7} className="py-12 text-center text-gray-400">Aucun paiement</td></tr>}
                {payments.map(p=>(
                  <tr key={p.id}>
                    <td className="font-mono text-sm text-blue-600">{p.numero}</td>
                    <td className="font-mono text-xs text-gray-500">{p.invoice_numero||"—"}</td>
                    <td className="text-sm">{p.client_nom}</td>
                    <td className="text-sm text-gray-500">{fmtDate(p.date_paiement)}</td>
                    <td><span className="text-xs bg-gray-100 dark:bg-gray-800 text-gray-600 dark:text-gray-300 px-2 py-1 rounded-lg">{MODE_LBL[p.mode]||p.mode}</span></td>
                    <td className="font-bold text-green-600">+{fmt(p.montant)} TND</td>
                    <td className="text-xs text-gray-400 font-mono">{p.reference||"—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div className="px-4 py-3 border-t border-gray-100 dark:border-gray-800">
              <Pagination page={payPage} pageSize={20} total={payTotal} onPageChange={setPayPage}/>
            </div>
          </div>
        )}

        {/* ── SALAIRES ── */}
        {tab==="Salaires" && (
          <div>
            <div className="flex gap-3 p-4 border-b border-gray-100 dark:border-gray-800 flex-wrap">
              <div className="flex-1"><SearchBar value={salSearch} onChange={setSalSearch} placeholder="Nom employé..."/></div>
              <input type="month" value={salMois} onChange={e=>setSalMois(e.target.value)}
                className="input w-auto" placeholder="Filtrer par mois"/>
            </div>
            <table className="table">
              <thead><tr><th>Employé</th><th>Matricule</th><th>Poste</th><th>Mois</th><th>Base</th><th>Bonus</th><th>Déductions</th><th>Net</th><th>Fiche</th></tr></thead>
              <tbody>
                {salLoading && <tr><td colSpan={9} className="py-12 text-center"><div className="flex justify-center"><div className="animate-spin rounded-full h-6 w-6 border-b-2 border-blue-600"/></div></td></tr>}
                {!salLoading && salaires.length===0 && <tr><td colSpan={9} className="py-12 text-center text-gray-400">Aucun salaire</td></tr>}
                {salaires.map(s=>(
                  <tr key={s.id}>
                    <td className="font-semibold text-gray-900 dark:text-white">{s.employee_nom}</td>
                    <td className="font-mono text-xs text-gray-400">{s.employee_mat}</td>
                    <td className="text-sm text-gray-500">{s.employee_poste||"—"}</td>
                    <td className="font-mono text-sm">{s.mois?.slice(0,7)}</td>
                    <td>{fmt(s.montant_base)}</td>
                    <td className="text-green-600">+{fmt(s.bonus)}</td>
                    <td className="text-red-500">-{fmt(s.deductions)}</td>
                    <td className="font-bold text-blue-600">{fmt(s.net)} TND</td>
                    <td>
                      <button onClick={()=>openPaie(s.employee_id,s.id)}
                        className={`text-xs px-2.5 py-1.5 rounded-lg font-medium transition-colors ${s.has_pdf?"bg-green-100 text-green-700 hover:bg-green-200":"bg-gray-100 text-gray-500 hover:bg-gray-200"}`}
                        title={s.has_pdf?"PDF disponible":"Générer le PDF"}>
                        {s.has_pdf?"📄 Voir":"🖨 Générer"}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div className="px-4 py-3 border-t border-gray-100 dark:border-gray-800">
              <Pagination page={salPage} pageSize={20} total={salTotal} onPageChange={setSalPage}/>
            </div>
          </div>
        )}

        {/* ── OPÉRATIONS MANUELLES ── */}
        {tab==="Opérations" && (
          <div>
            <div className="flex gap-3 p-4 border-b border-gray-100 dark:border-gray-800 flex-wrap">
              <div className="flex-1"><SearchBar value={opsSearch} onChange={setOpsSearch} placeholder="Description, catégorie, référence..."/></div>
              <select value={opsTypeF} onChange={e=>setOpsTypeF(e.target.value)} className="input w-auto min-w-[160px]">
                <option value="">Tous types</option>
                <option value="recette">Recettes</option>
                <option value="depense">Dépenses</option>
              </select>
              <button onClick={()=>{setOpForm(EMPTY_OP);setCatInput("");setEditOp(null);setOpOpen(true)}} className="btn-primary text-sm">+ Ajouter</button>
            </div>
            <table className="table">
              <thead><tr><th>Date</th><th>Type</th><th>Catégorie</th><th>Description</th><th>Référence</th><th>Montant</th><th></th></tr></thead>
              <tbody>
                {opsLoading && <tr><td colSpan={7} className="py-12 text-center"><div className="flex justify-center"><div className="animate-spin rounded-full h-6 w-6 border-b-2 border-blue-600"/></div></td></tr>}
                {!opsLoading && ops.length===0 && <tr><td colSpan={7} className="py-12 text-center text-gray-400"><span className="text-3xl block mb-2">💳</span>Aucune opération manuelle</td></tr>}
                {ops.map(op=>(
                  <tr key={op.id}>
                    <td className="text-sm text-gray-500">{fmtDate(op.date_op)}</td>
                    <td><span className={`text-xs px-2 py-1 rounded-lg font-bold ${op.type==="recette"?"bg-green-100 text-green-700":"bg-red-100 text-red-600"}`}>{op.type==="recette"?"↑":"↓"} {op.type}</span></td>
                    <td><span className="text-xs bg-gray-100 dark:bg-gray-800 text-gray-600 dark:text-gray-300 px-2 py-0.5 rounded">{op.categorie}</span></td>
                    <td className="text-sm max-w-[200px] truncate text-gray-600 dark:text-gray-300">{op.description||"—"}</td>
                    <td className="font-mono text-xs text-gray-400">{op.reference||"—"}</td>
                    <td className={`font-bold ${op.type==="recette"?"text-green-600":"text-red-500"}`}>
                      {op.type==="recette"?"+":"-"}{fmt(op.montant)} TND
                    </td>
                    <td>
                      <div className="flex gap-1">
                        <button onClick={()=>{setOpForm({type:op.type,categorie:op.categorie,montant:String(op.montant),description:op.description||"",date_op:op.date_op,reference:op.reference||"",notes:op.notes||""});setCatInput(op.categorie);setEditOp(op);setOpOpen(true)}} className="btn-secondary px-2 py-1.5 text-xs">✏️</button>
                        <button onClick={()=>delOp(op.id)} className="text-red-400 hover:text-red-600 p-1.5 rounded-lg hover:bg-red-50 transition-colors text-xs">🗑</button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div className="px-4 py-3 border-t border-gray-100 dark:border-gray-800">
              <Pagination page={opsPage} pageSize={20} total={opsTotal} onPageChange={setOpsPage}/>
            </div>
          </div>
        )}
      </div>

      {/* Modal Opération */}
      <Modal isOpen={opOpen} onClose={()=>setOpOpen(false)}
        title={editOp?"Modifier l'opération":opForm.type==="recette"?"Nouvelle recette":"Nouvelle dépense"}>
        <div className="space-y-4">
          <div className="flex gap-3">
            {["recette","depense"].map(t=>(
              <button key={t} onClick={()=>{setOpForm({...opForm,type:t});setCatInput("")}}
                className={["flex-1 py-2.5 rounded-xl font-bold text-sm border-2 transition-colors",
                  opForm.type===t
                    ? t==="recette"?"border-green-500 bg-green-50 text-green-700":"border-red-400 bg-red-50 text-red-600"
                    : "border-gray-200 dark:border-gray-700 text-gray-500 hover:border-gray-300"
                ].join(" ")}>
                {t==="recette"?"📈 Recette":"📉 Dépense"}
              </button>
            ))}
          </div>
          <div>
            <label className="label">Catégorie *</label>
            <input className="input mb-2" value={catInput} onChange={e=>setCatInput(e.target.value)} placeholder="Saisir ou choisir..."/>
            <div className="flex flex-wrap gap-1.5">
              {(opForm.type==="recette"?CAT_REC:CAT_DEP).map(c=>(
                <button key={c} type="button" onClick={()=>setCatInput(c)}
                  className={["text-xs px-2.5 py-1.5 rounded-lg border transition-colors",
                    catInput===c ? opForm.type==="recette"?"bg-green-100 border-green-400 text-green-700":"bg-red-100 border-red-400 text-red-600"
                    :"border-gray-200 dark:border-gray-700 text-gray-500 hover:border-gray-300"
                  ].join(" ")}>{c}</button>
              ))}
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div><label className="label">Montant (TND) *</label><input className="input" type="number" step="0.001" min="0" value={opForm.montant} onChange={e=>setOpForm({...opForm,montant:e.target.value})} placeholder="0.000"/></div>
            <div><label className="label">Date *</label><input className="input" type="date" value={opForm.date_op} onChange={e=>setOpForm({...opForm,date_op:e.target.value})}/></div>
          </div>
          <div><label className="label">Description</label><input className="input" value={opForm.description} onChange={e=>setOpForm({...opForm,description:e.target.value})} placeholder="Détails..."/></div>
          <div><label className="label">Référence</label><input className="input" value={opForm.reference} onChange={e=>setOpForm({...opForm,reference:e.target.value})} placeholder="N° pièce, reçu..."/></div>
          {opForm.montant&&parseFloat(opForm.montant)>0&&(
            <div className={`p-3 rounded-xl text-center ${opForm.type==="recette"?"bg-green-50":"bg-red-50"}`}>
              <p className={`font-bold text-lg ${opForm.type==="recette"?"text-green-600":"text-red-500"}`}>
                {opForm.type==="recette"?"+":"-"}{fmt(opForm.montant)} TND
              </p>
            </div>
          )}
        </div>
        <div className="flex justify-end gap-3 mt-5 pt-4 border-t border-gray-100 dark:border-gray-800">
          <button onClick={()=>setOpOpen(false)} className="btn-secondary">Annuler</button>
          <button onClick={saveOp} disabled={saving||!catInput.trim()||!opForm.montant||parseFloat(opForm.montant)<=0} className="btn-primary min-w-[140px]">
            {saving?"Enregistrement...":editOp?"Modifier":"Enregistrer"}
          </button>
        </div>
      </Modal>
    </div>
  )
}
"""

# ══════════════════════════════════════════════════════════════════════════
# WRITER
# ══════════════════════════════════════════════════════════════════════════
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
    print("  1. Adminer → stcrm2 → finance_v2_migration.sql")
    print("  2. pip install apscheduler   (scheduler mensuel)")
    print("  3. python -m uvicorn main:app --reload --port 8800")
    print("     → Au démarrage: sync auto tous paiements + salaires existants")
    print("  4. npm run dev")
    print()
    print("NOTE: Le patch invoice_patch.py contient les instructions")
    print("  pour ajouter le log auto dans routes/invoice.py (create_payment).")

if __name__ == "__main__":
    write()