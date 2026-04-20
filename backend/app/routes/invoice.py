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
        return StreamingResponse(io.BytesIO(pdf),media_type="application/pdf",headers={"Content-Disposition":f'inline; filename="{fname}"', "Content-Length":str(len(pdf)),"Access-Control-Expose-Headers":"Content-Disposition"})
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
