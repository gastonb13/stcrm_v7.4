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
        cl_name  = client.nom_pos or client.code_pos or f"POS #{client.id}" if str(client.type)=="pos" else (f"{client.prenom or ''} {client.nom or ''}".strip() or f"Client #{client.id}")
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
    c.drawCentredString(W/2, 14*mm, co_footer.replace("\n"," ").strip()[:120])
    c.drawCentredString(W/2, 10*mm, "Document généré automatiquement — STCRM v7.4")

    c.save(); buf.seek(0); return buf.read()
