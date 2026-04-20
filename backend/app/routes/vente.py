import io
from datetime import date, datetime
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import func, extract
from pydantic import BaseModel

from app.database import get_db
from app.models.vente import Vente, VenteLigne, VenteStatut, VenteMode
from app.models.invoice import Invoice, InvoiceLigne, Payment, InvoiceStatut, InvoiceType, PaymentMode
from app.models.client import Client
from app.models.user import User
from app.utils.auth import get_current_user
from app.utils.numerotation import generer_numero_facture, generer_numero_paiement

router = APIRouter(prefix="/ventes", tags=["Ventes"])

def _f(v): return float(v) if v is not None else 0.0
def _s(v): return str(v) if v is not None else None

def _cnom(client):
    if not client: return "—"
    return client.nom_pos or f"{client.prenom or ''} {client.nom or ''}".strip() or f"#{client.id}"

def _vout(v):
    return {
        "id": v.id, "numero": v.numero,
        "client_id": v.client_id,
        "client_nom": _cnom(v.client),
        "user_id": v.user_id,
        "user_nom": v.user.full_name if v.user else "—",
        "mode_paiement": _s(v.mode_paiement.value if hasattr(v.mode_paiement,"value") else v.mode_paiement),
        "montant_especes": _f(v.montant_especes),
        "montant_carte":   _f(v.montant_carte),
        "montant_cheque":  _f(v.montant_cheque),
        "sous_total": _f(v.sous_total),
        "remise":     _f(v.remise),
        "tva_taux":   _f(v.tva_taux),
        "tva":        _f(v.tva),
        "total_ttc":  _f(v.total_ttc),
        "notes": v.notes,
        "invoice_id": v.invoice_id,
        "statut": _s(v.statut.value if hasattr(v.statut,"value") else v.statut),
        "created_at": _s(v.created_at),
        "lignes": [{
            "id": l.id, "vente_id": l.vente_id, "produit_id": l.produit_id,
            "designation": l.designation, "quantite": _f(l.quantite),
            "prix_unitaire": _f(l.prix_unitaire), "remise_ligne": _f(l.remise_ligne),
            "total": _f(l.total),
        } for l in v.lignes],
    }

def _gen_num(db):
    y = date.today().year
    c = db.query(Vente).filter(Vente.numero.like(f"VNT-{y}-%")).count()
    return f"VNT-{y}-{str(c+1).zfill(4)}"

# ── Schémas ────────────────────────────────────────────────────────────
class LigneIn(BaseModel):
    produit_id:    Optional[int] = None
    designation:   str
    quantite:      float = 1
    prix_unitaire: float
    remise_ligne:  float = 0

class VenteCreate(BaseModel):
    client_id:        Optional[int]   = None
    mode_paiement:    str              = "especes"
    montant_especes:  Optional[float] = 0
    montant_carte:    Optional[float] = 0
    montant_cheque:   Optional[float] = 0
    remise:           Optional[float] = 0
    tva_taux:         Optional[float] = 19
    notes:            Optional[str]   = None
    lignes:           List[LigneIn]
    create_facture:   bool             = False  # si True → génère la facture en même temps

# ── Routes ─────────────────────────────────────────────────────────────
@router.get("/stats")
def vente_stats(db: Session = Depends(get_db), u: User = Depends(get_current_user)):
    today = date.today()
    ca_jour  = float(db.query(func.sum(Vente.total_ttc)).filter(
        Vente.statut == "validee",
        func.date(Vente.created_at) == today
    ).scalar() or 0)
    ca_mois  = float(db.query(func.sum(Vente.total_ttc)).filter(
        Vente.statut == "validee",
        extract("month", Vente.created_at) == today.month,
        extract("year",  Vente.created_at) == today.year,
    ).scalar() or 0)
    nb_jour  = db.query(Vente).filter(
        Vente.statut == "validee",
        func.date(Vente.created_at) == today
    ).count()
    nb_total = db.query(Vente).count()
    ca_total = float(db.query(func.sum(Vente.total_ttc)).filter(Vente.statut=="validee").scalar() or 0)
    return {"ca_jour": ca_jour, "ca_mois": ca_mois, "nb_jour": nb_jour,
            "nb_total": nb_total, "ca_total": ca_total}

@router.get("/")
def list_ventes(
    page:   int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    statut: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    u:  User    = Depends(get_current_user),
):
    q = db.query(Vente)
    if statut: q = q.filter(Vente.statut == statut)
    if search: q = q.filter(Vente.numero.ilike(f"%{search}%"))
    if not u.is_admin:
        q = q.filter(Vente.user_id == u.id)
    total = q.count()
    rows  = q.order_by(Vente.created_at.desc()).offset((page-1)*page_size).limit(page_size).all()
    return {"total": total, "page": page, "page_size": page_size,
            "results": [_vout(v) for v in rows]}

@router.get("/{vid}")
def get_vente(vid: int, db: Session = Depends(get_db), u: User = Depends(get_current_user)):
    v = db.query(Vente).filter(Vente.id == vid).first()
    if not v: raise HTTPException(404, "Vente introuvable")
    return _vout(v)

@router.post("/")
def create_vente(body: VenteCreate, db: Session = Depends(get_db), u: User = Depends(get_current_user)):
    if not body.lignes:
        raise HTTPException(400, "Au moins une ligne requise")

    # Calcul
    sous_total = sum(
        (l.quantite * l.prix_unitaire) - l.remise_ligne
        for l in body.lignes
    )
    remise   = body.remise or 0
    base     = sous_total - remise
    tva_taux = body.tva_taux or 19
    tva      = round(base * tva_taux / 100, 3)
    total_ttc = round(base + tva, 3)

    numero = _gen_num(db)
    v = Vente(
        numero=numero,
        client_id=body.client_id,
        user_id=u.id,
        mode_paiement=body.mode_paiement,
        montant_especes=body.montant_especes or 0,
        montant_carte=body.montant_carte   or 0,
        montant_cheque=body.montant_cheque or 0,
        sous_total=sous_total, remise=remise,
        tva_taux=tva_taux, tva=tva, total_ttc=total_ttc,
        notes=body.notes, statut=VenteStatut.ouverte,
    )
    db.add(v); db.flush()

    for l in body.lignes:
        tot = round((l.quantite * l.prix_unitaire) - l.remise_ligne, 3)
        db.add(VenteLigne(
            vente_id=v.id, produit_id=l.produit_id,
            designation=l.designation, quantite=l.quantite,
            prix_unitaire=l.prix_unitaire, remise_ligne=l.remise_ligne,
            total=tot,
        ))

    db.commit(); db.refresh(v)
    return _vout(v)

@router.post("/{vid}/valider")
def valider_vente(
    vid: int,
    generate_invoice: bool = False,  # query param optionnel
    db: Session = Depends(get_db),
    u:  User    = Depends(get_current_user),
):
    v = db.query(Vente).filter(Vente.id == vid).first()
    if not v: raise HTTPException(404, "Vente introuvable")
    if v.statut != VenteStatut.ouverte:
        raise HTTPException(400, "Vente déjà traitée")

    v.statut = VenteStatut.validee

    # ── Générer facture liée si demandé ou si client présent ──────────
    invoice_id = None
    if (generate_invoice or v.client_id):
        try:
            from app.utils.numerotation import generer_numero_facture
            inv_num = generer_numero_facture(db, "facture")
            sous_total = float(v.sous_total or 0)
            remise     = float(v.remise or 0)
            tva_taux   = float(v.tva_taux or 19)
            base       = sous_total - remise
            tva        = round(base * tva_taux / 100, 3)
            total_ttc  = float(v.total_ttc or 0)

            inv = Invoice(
                numero=inv_num,
                type=InvoiceType.facture,
                statut=InvoiceStatut.payee,  # directement payée en caisse
                client_id=v.client_id or 1,  # fallback si pas de client
                date_emission=date.today(),
                tva_taux=tva_taux,
                sous_total=base,
                tva=tva,
                total_ttc=total_ttc,
                total_paye=total_ttc,
                solde_restant=0,
                notes=f"Vente caisse {v.numero}",
            )
            db.add(inv); db.flush()

            for l in v.lignes:
                db.add(InvoiceLigne(
                    invoice_id=inv.id,
                    designation=l.designation,
                    quantite=float(l.quantite or 1),
                    prix_unitaire=float(l.prix_unitaire or 0),
                    total=float(l.total or 0),
                    produit_id=l.produit_id,
                ))

            # Paiement automatique
            pay_num = generer_numero_paiement(db)
            mode_map = {
                "especes":PaymentMode.especes,"cheque":PaymentMode.cheque,
                "virement":PaymentMode.virement,"carte":PaymentMode.carte,
            }
            pay_mode = mode_map.get(
                str(v.mode_paiement.value if hasattr(v.mode_paiement,"value") else v.mode_paiement),
                PaymentMode.especes
            )
            pay = Payment(
                numero=pay_num,
                invoice_id=inv.id,
                client_id=v.client_id or 1,
                montant=total_ttc,
                mode=pay_mode,
                date_paiement=date.today(),
                reference=v.numero,
            )
            db.add(pay)
            v.invoice_id = inv.id
            invoice_id = inv.id

            # Log finance
            try:
                from app.models.finance import FinanceOperation, FinanceType
                cn = _cnom(v.client) if v.client else "—"
                op = FinanceOperation(
                    type=FinanceType.recette, categorie="Ventes",
                    montant=total_ttc,
                    description=f"Vente caisse {v.numero} — {cn}",
                    date_op=date.today(), reference=v.numero,
                    source_type="vente", source_id=v.id,
                    client_id=v.client_id, client_nom=cn, user_id=u.id,
                )
                db.add(op)
            except Exception as ex:
                print(f"[Finance] {ex}")
        except Exception as ex:
            print(f"[Facture auto] Erreur: {ex}")

    db.commit(); db.refresh(v)
    return {**_vout(v), "invoice_id": invoice_id}

@router.post("/{vid}/annuler")
def annuler_vente(vid: int, db: Session = Depends(get_db), u: User = Depends(get_current_user)):
    v = db.query(Vente).filter(Vente.id == vid).first()
    if not v: raise HTTPException(404, "Introuvable")
    if v.statut == VenteStatut.validee:
        raise HTTPException(400, "Impossible d'annuler une vente validée")
    v.statut = VenteStatut.annulee
    db.commit()
    return {"message": "Annulée"}

@router.delete("/{vid}")
def delete_vente(vid: int, db: Session = Depends(get_db), u: User = Depends(get_current_user)):
    if not u.is_admin: raise HTTPException(403, "Admin requis")
    v = db.query(Vente).filter(Vente.id == vid).first()
    if not v: raise HTTPException(404, "Introuvable")
    db.delete(v); db.commit()
    return {"message": "OK"}

@router.get("/{vid}/ticket")
def get_ticket_pdf(vid: int, db: Session = Depends(get_db), u: User = Depends(get_current_user)):
    """Ticket de caisse PDF A6."""
    from reportlab.pdfgen import canvas as rl_canvas
    from reportlab.lib.pagesizes import A6
    from reportlab.lib.units import mm
    from app.models.settings import CompanySettings

    v = db.query(Vente).filter(Vente.id == vid).first()
    if not v: raise HTTPException(404, "Introuvable")

    co = db.query(CompanySettings).first()
    def gs(o, a, d=""):
        try: x = getattr(o, a, None); return str(x) if x else d
        except: return d

    co_name  = gs(co, "company_name", "STCRM")
    co_phone = gs(co, "company_phone")
    currency = gs(co, "currency", "TND")

    buf = io.BytesIO()
    W, H = A6
    c = rl_canvas.Canvas(buf, pagesize=A6)
    L = 8*mm; R = W-8*mm; y = H-10*mm

    # Header
    c.setFont("Helvetica-Bold", 13); c.drawCentredString(W/2, y, co_name); y -= 7*mm
    if co_phone:
        c.setFont("Helvetica", 8); c.drawCentredString(W/2, y, f"Tél: {co_phone}"); y -= 5*mm
    c.setStrokeGray(0.6); c.line(L, y, R, y); y -= 5*mm

    c.setFont("Helvetica-Bold", 8); c.drawString(L, y, f"Ticket: {v.numero}")
    created = str(v.created_at)[:16] if v.created_at else str(date.today())
    c.drawRightString(R, y, created); y -= 4*mm
    if v.client:
        c.setFont("Helvetica", 7.5); c.drawString(L, y, f"Client: {_cnom(v.client)}"); y -= 4*mm
    c.line(L, y, R, y); y -= 4*mm

    # En-têtes lignes
    c.setFont("Helvetica-Bold", 7)
    c.drawString(L, y, "Article")
    c.drawString(W*0.52, y, "Qté")
    c.drawString(W*0.65, y, "PU")
    c.drawRightString(R, y, "Total")
    y -= 4*mm
    c.setFont("Helvetica", 7)

    for l in v.lignes:
        desc = l.designation[:24]
        c.drawString(L, y, desc)
        c.drawString(W*0.52, y, f"{float(l.quantite):g}")
        c.drawString(W*0.65, y, f"{float(l.prix_unitaire):.2f}")
        c.drawRightString(R, y, f"{float(l.total):.3f}")
        y -= 4*mm
        if y < 20*mm:
            c.showPage(); y = H - 10*mm

    c.line(L, y, R, y); y -= 4*mm
    c.setFont("Helvetica", 8)
    if float(v.remise or 0) > 0:
        c.drawString(L, y, "Remise:"); c.drawRightString(R, y, f"-{float(v.remise):.3f}"); y -= 4*mm
    c.drawString(L, y, f"TVA ({float(v.tva_taux or 19):.0f}%):")
    c.drawRightString(R, y, f"{float(v.tva or 0):.3f}"); y -= 4*mm

    c.setFont("Helvetica-Bold", 11)
    c.drawString(L, y, "TOTAL:")
    c.drawRightString(R, y, f"{float(v.total_ttc):.3f} {currency}"); y -= 6*mm

    c.setFont("Helvetica", 7.5)
    mode_str = str(v.mode_paiement.value if hasattr(v.mode_paiement,"value") else v.mode_paiement).upper()
    c.drawString(L, y, f"Paiement: {mode_str}")
    if float(v.montant_especes or 0) > 0:
        monnaie = float(v.montant_especes) - float(v.total_ttc)
        if monnaie > 0:
            c.drawRightString(R, y, f"Rendu: {monnaie:.3f}")
    y -= 4*mm
    if v.invoice_id:
        c.drawString(L, y, f"Facture: FAC-{v.invoice_id}"); y -= 4*mm

    c.line(L, y, R, y); y -= 4*mm
    c.setFont("Helvetica", 7)
    c.drawCentredString(W/2, y, "Merci pour votre achat!"); y -= 4*mm
    c.drawCentredString(W/2, y, "STCRM v7.4")
    c.save(); buf.seek(0)
    pdf = buf.read()

    return StreamingResponse(
        io.BytesIO(pdf), media_type="application/pdf",
        headers={
            "Content-Disposition": f'inline; filename="ticket_{v.numero}.pdf"',
            "Content-Length": str(len(pdf)),
            "Access-Control-Expose-Headers": "Content-Disposition",
        }
    )
