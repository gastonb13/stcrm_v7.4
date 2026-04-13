import io
import os
import qrcode
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.platypus import Image as RLImage
from reportlab.lib.enums import TA_RIGHT, TA_CENTER, TA_LEFT
from sqlalchemy.orm import Session
from app.models.invoice import Invoice
from app.models.client import Client
from app.models.settings import CompanySettings


PRIMARY = colors.HexColor("#0284c7")
DARK = colors.HexColor("#1e293b")
GRAY = colors.HexColor("#64748b")
LIGHT = colors.HexColor("#f8fafc")
BORDER = colors.HexColor("#e2e8f0")
SUCCESS = colors.HexColor("#16a34a")
WARNING = colors.HexColor("#d97706")
DANGER = colors.HexColor("#dc2626")


def get_statut_color(statut):
    return {
        "payee": SUCCESS,
        "partiellement_payee": WARNING,
        "annulee": DANGER,
        "envoyee": PRIMARY,
        "brouillon": GRAY,
    }.get(statut, GRAY)


def get_statut_label(statut):
    return {
        "payee": "PAYEE",
        "partiellement_payee": "PARTIELLEMENT PAYEE",
        "annulee": "ANNULEE",
        "envoyee": "ENVOYEE",
        "brouillon": "BROUILLON",
        "devis": "DEVIS",
    }.get(statut, statut.upper())


def generate_invoice_pdf(invoice_id: int, db: Session) -> bytes:
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise ValueError("Facture introuvable")

    client = db.query(Client).filter(Client.id == invoice.client_id).first()
    company = db.query(CompanySettings).first()

    if not company:
        company = CompanySettings(company_name="Mon Entreprise", currency="TND")

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=15*mm,
        leftMargin=15*mm,
        topMargin=15*mm,
        bottomMargin=15*mm,
    )

    styles = getSampleStyleSheet()
    story = []

    # ─── HEADER ──────────────────────────────────────────
    header_data = []

    # Logo
    logo_cell = []
    if company.company_logo_path and os.path.exists(company.company_logo_path):
        try:
            logo = RLImage(company.company_logo_path, width=40*mm, height=20*mm)
            logo_cell.append(logo)
        except:
            pass
    logo_cell.append(Paragraph(
        f'<font size="16" color="#0284c7"><b>{company.company_name}</b></font>',
        ParagraphStyle("logo", fontName="Helvetica-Bold", fontSize=16, textColor=PRIMARY)
    ))

    # Company info
    company_info = f"""
    <font size="8" color="#64748b">
    {company.company_address or ""}<br/>
    {("Tel: " + company.company_phone) if company.company_phone else ""}<br/>
    {("Email: " + company.company_email) if company.company_email else ""}<br/>
    {("MF: " + company.tax_number) if company.tax_number else ""}<br/>
    {("RNE: " + company.rne) if company.rne else ""}
    </font>
    """

    # Invoice title + number
    doc_type = "DEVIS" if invoice.type == "devis" else "FACTURE"
    invoice_title = f"""
    <font size="22" color="#0284c7"><b>{doc_type}</b></font><br/>
    <font size="11" color="#1e293b"><b>{invoice.numero}</b></font>
    """

    header_table = Table([
        [
            Paragraph("\n".join([p.getPlainText() if hasattr(p, 'getPlainText') else str(p) for p in logo_cell]), ParagraphStyle("logo2", fontName="Helvetica-Bold", fontSize=14, textColor=PRIMARY)),
            Paragraph(company_info.strip(), ParagraphStyle("company", fontName="Helvetica", fontSize=8, textColor=GRAY, leading=12)),
            Paragraph(invoice_title.strip(), ParagraphStyle("title", fontName="Helvetica-Bold", fontSize=22, textColor=PRIMARY, alignment=TA_RIGHT)),
        ]
    ], colWidths=[55*mm, 75*mm, 55*mm])

    header_table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ALIGN", (2, 0), (2, 0), "RIGHT"),
    ]))

    story.append(header_table)
    story.append(Spacer(1, 4*mm))
    story.append(HRFlowable(width="100%", thickness=2, color=PRIMARY))
    story.append(Spacer(1, 4*mm))

    # ─── CLIENT + META ────────────────────────────────────
    if client:
        client_name = client.nom_pos if client.type == "pos" else f"{client.prenom or ''} {client.nom or ''}".strip()
        client_info = f"""<b>Facture a :</b><br/>
<b><font size="11">{client_name}</font></b><br/>"""
        if client.adresse:
            client_info += f"{client.adresse}<br/>"
        if client.telephone:
            client_info += f"Tel: {client.telephone}<br/>"
        if client.email:
            client_info += f"Email: {client.email}<br/>"
        if client.matricule_fiscale:
            client_info += f"MF: {client.matricule_fiscale}<br/>"
        if client.rne:
            client_info += f"RNE: {client.rne}"
    else:
        client_info = "Client inconnu"

    statut_color = get_statut_color(invoice.statut)
    statut_label = get_statut_label(invoice.type if invoice.type == "devis" else invoice.statut)

    meta_info = f"""
<b>Date d'emission :</b> {invoice.date_emission}<br/>
{f"<b>Date d'echeance :</b> {invoice.date_echeance}<br/>" if invoice.date_echeance else ""}
<b>TVA :</b> {invoice.tva_taux}%<br/>
<b>Devise :</b> {company.currency}
"""

    client_meta = Table([
        [
            Paragraph(client_info, ParagraphStyle("client", fontName="Helvetica", fontSize=9, leading=14)),
            Paragraph(meta_info.strip(), ParagraphStyle("meta", fontName="Helvetica", fontSize=9, leading=14)),
            Paragraph(f'<font color="white"><b>{statut_label}</b></font>',
                      ParagraphStyle("statut", fontName="Helvetica-Bold", fontSize=9, alignment=TA_CENTER, textColor=colors.white)),
        ]
    ], colWidths=[75*mm, 65*mm, 45*mm])

    client_meta.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("BACKGROUND", (2, 0), (2, 0), statut_color),
        ("ROUNDEDCORNERS", [4, 4, 4, 4]),
        ("TOPPADDING", (2, 0), (2, 0), 8),
        ("BOTTOMPADDING", (2, 0), (2, 0), 8),
        ("BOX", (0, 0), (0, 0), 0.5, BORDER),
        ("BOX", (1, 0), (1, 0), 0.5, BORDER),
        ("TOPPADDING", (0, 0), (1, 0), 8),
        ("BOTTOMPADDING", (0, 0), (1, 0), 8),
        ("LEFTPADDING", (0, 0), (1, 0), 8),
        ("RIGHTPADDING", (0, 0), (1, 0), 8),
    ]))

    story.append(client_meta)
    story.append(Spacer(1, 6*mm))

    # ─── LIGNES TABLE ────────────────────────────────────
    ligne_data = [[
        Paragraph("<b>Designation</b>", ParagraphStyle("th", fontName="Helvetica-Bold", fontSize=9, textColor=colors.white)),
        Paragraph("<b>Qte</b>", ParagraphStyle("th", fontName="Helvetica-Bold", fontSize=9, textColor=colors.white, alignment=TA_CENTER)),
        Paragraph("<b>Prix unitaire</b>", ParagraphStyle("th", fontName="Helvetica-Bold", fontSize=9, textColor=colors.white, alignment=TA_RIGHT)),
        Paragraph("<b>Total HT</b>", ParagraphStyle("th", fontName="Helvetica-Bold", fontSize=9, textColor=colors.white, alignment=TA_RIGHT)),
    ]]

    for i, ligne in enumerate(invoice.lignes):
        bg = LIGHT if i % 2 == 0 else colors.white
        ligne_data.append([
            Paragraph(ligne.designation, ParagraphStyle("td", fontName="Helvetica", fontSize=9)),
            Paragraph(str(ligne.quantite), ParagraphStyle("td", fontName="Helvetica", fontSize=9, alignment=TA_CENTER)),
            Paragraph(f"{ligne.prix_unitaire:.3f} {company.currency}", ParagraphStyle("td", fontName="Helvetica", fontSize=9, alignment=TA_RIGHT)),
            Paragraph(f"{ligne.total:.3f} {company.currency}", ParagraphStyle("td", fontName="Helvetica", fontSize=9, alignment=TA_RIGHT)),
        ])

    lignes_table = Table(ligne_data, colWidths=[95*mm, 20*mm, 40*mm, 30*mm])
    lignes_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), PRIMARY),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [LIGHT, colors.white]),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
    ]))

    story.append(lignes_table)
    story.append(Spacer(1, 4*mm))

    # ─── TOTAUX ───────────────────────────────────────────
    totaux_data = [
        ["Sous-total HT", f"{invoice.sous_total:.3f} {company.currency}"],
        [f"TVA ({invoice.tva_taux}%)", f"{invoice.tva:.3f} {company.currency}"],
        ["Total TTC", f"{invoice.total_ttc:.3f} {company.currency}"],
    ]

    if invoice.total_paye > 0:
        totaux_data.append(["Deja paye", f"{invoice.total_paye:.3f} {company.currency}"])
        totaux_data.append(["Solde restant", f"{invoice.solde_restant:.3f} {company.currency}"])

    totaux_styles = [
        ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("LINEABOVE", (0, 2), (-1, 2), 1, PRIMARY),
        ("FONTNAME", (0, 2), (-1, 2), "Helvetica-Bold"),
        ("FONTSIZE", (0, 2), (-1, 2), 11),
        ("TEXTCOLOR", (0, 2), (-1, 2), PRIMARY),
        ("BACKGROUND", (0, 2), (-1, 2), colors.HexColor("#e0f2fe")),
    ]

    if invoice.solde_restant > 0 and invoice.total_paye > 0:
        totaux_styles += [
            ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
            ("TEXTCOLOR", (0, -1), (-1, -1), WARNING),
        ]

    totaux_table = Table(totaux_data, colWidths=[125*mm, 60*mm])
    totaux_table.setStyle(TableStyle(totaux_styles))

    totaux_wrapper = Table([[totaux_table]], colWidths=[185*mm])
    story.append(totaux_wrapper)
    story.append(Spacer(1, 8*mm))

    # ─── BANK INFO + QR ──────────────────────────────────
    bank_info = ""
    if company.bank_name or company.bank_rib:
        bank_info = "<b>Informations bancaires :</b><br/>"
        if company.bank_name:
            bank_info += f"Banque : {company.bank_name}<br/>"
        if company.bank_rib:
            bank_info += f"RIB : {company.bank_rib}<br/>"
        if company.bank_iban:
            bank_info += f"IBAN : {company.bank_iban}"

    qr_data = f"{invoice.numero}|{invoice.total_ttc}|{invoice.statut}"
    qr_img = qrcode.make(qr_data)
    qr_buffer = io.BytesIO()
    qr_img.save(qr_buffer, format="PNG")
    qr_buffer.seek(0)
    qr = RLImage(qr_buffer, width=25*mm, height=25*mm)

    if bank_info or invoice.notes:
        bottom_data = [
            [
                Paragraph(bank_info or "", ParagraphStyle("bank", fontName="Helvetica", fontSize=8, textColor=GRAY, leading=12)),
                Paragraph(f"<i>{invoice.notes or ''}</i>", ParagraphStyle("notes", fontName="Helvetica-Oblique", fontSize=8, textColor=GRAY, leading=12)),
                qr,
            ]
        ]
        bottom_table = Table(bottom_data, colWidths=[70*mm, 80*mm, 35*mm])
        bottom_table.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("ALIGN", (2, 0), (2, 0), "RIGHT"),
            ("BOX", (0, 0), (1, 0), 0.5, BORDER),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ]))
        story.append(bottom_table)
        story.append(Spacer(1, 4*mm))

    # ─── FOOTER ──────────────────────────────────────────
    story.append(HRFlowable(width="100%", thickness=0.5, color=BORDER))
    story.append(Spacer(1, 2*mm))

    footer_text = company.invoice_footer or f"{company.company_name} — Merci pour votre confiance"
    story.append(Paragraph(
        f'<font size="7" color="#94a3b8">{footer_text}</font>',
        ParagraphStyle("footer", fontName="Helvetica", fontSize=7, textColor=GRAY, alignment=TA_CENTER)
    ))

    doc.build(story)
    buffer.seek(0)
    return buffer.read()