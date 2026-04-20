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
