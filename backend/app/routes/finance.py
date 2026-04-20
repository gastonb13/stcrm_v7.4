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
from app.utils.auth     import get_current_user, require_permission

router = APIRouter(prefix="/finance", tags=["Finance"])
_perm = require_permission("finance")

def _cnom(c):
    if not c: return "—"
    if c.nom_pos: return c.nom_pos
    return f"{c.prenom or ''} {c.nom or ''}".strip() or f"Client #{c.id}"

def _op_out(o):
    return {"id":o.id,
            "type":str(o.type.value if hasattr(o.type,"value") else o.type),
            "categorie":o.categorie,"montant":float(o.montant or 0),
            "description":o.description,"date_op":str(o.date_op),
            "reference":o.reference,"notes":o.notes,
            "source_type":o.source_type,"source_id":o.source_id,
            "invoice_id":o.invoice_id,"payment_id":o.payment_id,
            "salary_id":o.salary_id,"employee_id":o.employee_id,
            "client_id":o.client_id,
            "client_nom":o.client_nom or (_cnom(o.client) if o.client else "—"),
            "user_id":o.user_id,
            "user_nom":o.user.full_name if o.user else None,
            "created_at":str(o.created_at)}

def _inv_out(inv, db):
    cl = db.query(Client).filter(Client.id==inv.client_id).first() if inv.client_id else None
    pays = db.query(Payment).filter(Payment.invoice_id==inv.id).order_by(Payment.date_paiement.desc()).all()
    st = str(inv.statut.value if hasattr(inv.statut,"value") else inv.statut)
    return {"id":inv.id,"numero":inv.numero,
            "type":str(inv.type.value if hasattr(inv.type,"value") else inv.type),
            "statut":st,"client_id":inv.client_id,"client_nom":_cnom(cl),
            "date_emission":str(inv.date_emission),
            "date_echeance":str(inv.date_echeance) if inv.date_echeance else None,
            "total_ttc":float(inv.total_ttc or 0),"total_paye":float(inv.total_paye or 0),
            "solde_restant":float(inv.solde_restant or 0),"nb_paiements":len(pays),
            "paiements":[{"id":p.id,"numero":p.numero,"montant":float(p.montant),
                          "mode":str(p.mode.value if hasattr(p.mode,"value") else p.mode),
                          "date_paiement":str(p.date_paiement),"reference":p.reference} for p in pays]}

def _pay_out(pay, db):
    inv = db.query(Invoice).filter(Invoice.id==pay.invoice_id).first() if pay.invoice_id else None
    cl  = db.query(Client).filter(Client.id==pay.client_id).first()   if pay.client_id else None
    return {"id":pay.id,"numero":pay.numero,"invoice_id":pay.invoice_id,
            "invoice_numero":inv.numero if inv else None,
            "invoice_statut":str(inv.statut.value if hasattr(inv.statut,"value") else inv.statut) if inv else None,
            "client_id":pay.client_id,"client_nom":_cnom(cl),
            "montant":float(pay.montant or 0),
            "mode":str(pay.mode.value if hasattr(pay.mode,"value") else pay.mode),
            "date_paiement":str(pay.date_paiement),
            "reference":pay.reference,"notes":pay.notes,"created_at":str(pay.created_at)}

def _sal_out(sal, db):
    emp = db.query(Employee).filter(Employee.id==sal.employee_id).first()
    net = float(sal.montant_base or 0)+float(sal.bonus or 0)-float(sal.deductions or 0)
    fp  = db.query(FicheDepaieFile).filter(FicheDepaieFile.salary_id==sal.id).first()
    return {"id":sal.id,"employee_id":sal.employee_id,
            "employee_nom":f"{emp.prenom} {emp.nom}" if emp else "—",
            "employee_poste":emp.poste if emp else "—","employee_mat":emp.matricule if emp else "—",
            "montant_base":float(sal.montant_base or 0),"bonus":float(sal.bonus or 0),
            "deductions":float(sal.deductions or 0),"net":net,"mois":str(sal.mois),
            "has_pdf":fp is not None,"pdf_id":fp.id if fp else None,
            "genere_auto":bool(fp.genere_auto) if fp else False,
            "notes":sal.notes,"created_at":str(sal.created_at)}

class OpCreate(BaseModel):
    type:str; categorie:str; montant:float
    description:Optional[str]=None; date_op:date
    reference:Optional[str]=None; notes:Optional[str]=None

class OpUpdate(BaseModel):
    type:Optional[str]=None; categorie:Optional[str]=None; montant:Optional[float]=None
    description:Optional[str]=None; date_op:Optional[date]=None
    reference:Optional[str]=None; notes:Optional[str]=None

# ── Stats / widgets ────────────────────────────────────────────────────
@router.get("/stats")
def get_stats(annee:Optional[int]=Query(None), mois:Optional[int]=Query(None),
              db:Session=Depends(get_db), u:User=Depends(_perm)):
    q = db.query(FinanceOperation)
    if annee: q=q.filter(extract("year",  FinanceOperation.date_op)==annee)
    if mois:  q=q.filter(extract("month", FinanceOperation.date_op)==mois)
    all_ops=q.all()
    total_rec=sum(float(o.montant or 0) for o in all_ops if str(o.type.value if hasattr(o.type,"value") else o.type)=="recette")
    total_dep=sum(float(o.montant or 0) for o in all_ops if str(o.type.value if hasattr(o.type,"value") else o.type)=="depense")

    # Widgets factures détaillés
    inv_q=db.query(Invoice)
    nb_payees        = inv_q.filter(Invoice.statut=="payee").count()
    nb_impayees      = inv_q.filter(Invoice.statut.in_(["envoyee","partiellement_payee"])).count()
    nb_brouillons    = inv_q.filter(Invoice.statut=="brouillon").count()
    nb_annulees      = inv_q.filter(Invoice.statut=="annulee").count()
    total_ttc_payees    = float(db.query(func.sum(Invoice.total_ttc)).filter(Invoice.statut=="payee").scalar() or 0)
    total_ttc_impayees  = float(db.query(func.sum(Invoice.solde_restant)).filter(Invoice.statut.in_(["envoyee","partiellement_payee"])).scalar() or 0)
    total_paye_partiel  = float(db.query(func.sum(Invoice.total_paye)).filter(Invoice.statut=="partiellement_payee").scalar() or 0)
    total_all_ttc       = float(db.query(func.sum(Invoice.total_ttc)).scalar() or 0)
    total_all_paye      = float(db.query(func.sum(Invoice.total_paye)).scalar() or 0)

    # Paiements stats
    nb_paiements    = db.query(Payment).count()
    total_encaisse  = float(db.query(func.sum(Payment.montant)).scalar() or 0)

    # Salaires stats
    nb_salaires     = db.query(EmployeeSalary).count()
    total_masse     = float(db.query(func.sum(EmployeeSalary.montant_base)).scalar() or 0)

    # Catégories
    by_cat={}
    for o in all_ops:
        t=str(o.type.value if hasattr(o.type,"value") else o.type)
        key=f"{t}:{o.categorie}"; by_cat[key]=by_cat.get(key,0)+float(o.montant or 0)
    cats=[{"type":k.split(":")[0],"categorie":k.split(":")[1],"total":v} for k,v in by_cat.items()]
    cats.sort(key=lambda x:-x["total"])

    # Mensuel
    from sqlalchemy import text
    monthly=db.execute(text(
        "SELECT DATE_FORMAT(date_op,'%Y-%m') m, type, SUM(montant) t "
        "FROM finance_operations GROUP BY m,type ORDER BY m DESC LIMIT 24"
    )).fetchall()
    monthly_data=[{"mois":r[0],"type":r[1],"total":float(r[2] or 0)} for r in monthly]

    return {
        "total_recettes":total_rec,"total_depenses":total_dep,"solde":total_rec-total_dep,
        "factures":{
            "nb_payees":nb_payees,"nb_impayees":nb_impayees,
            "nb_brouillons":nb_brouillons,"nb_annulees":nb_annulees,
            "total_ttc_payees":total_ttc_payees,"total_ttc_impayees":total_ttc_impayees,
            "total_paye_partiel":total_paye_partiel,
            "total_all_ttc":total_all_ttc,"total_all_paye":total_all_paye,
            "solde_restant":total_all_ttc-total_all_paye,
        },
        "paiements":{"nb":nb_paiements,"total_encaisse":total_encaisse},
        "salaires":{"nb":nb_salaires,"masse_salariale":total_masse},
        "by_categorie":cats,"monthly":monthly_data,
    }

# ── Factures (vue finance) avec filtres ────────────────────────────────
@router.get("/factures")
def get_factures_finance(
    page:int=Query(1,ge=1),page_size:int=Query(20,ge=1,le=100),
    statut:Optional[str]=Query(None),search:Optional[str]=Query(None),
    db:Session=Depends(get_db),u:User=Depends(_perm)
):
    q=db.query(Invoice)
    if statut: q=q.filter(Invoice.statut==statut)
    if search: q=q.filter(Invoice.numero.ilike(f"%{search}%"))
    total=q.count()
    return {"total":total,"page":page,"page_size":page_size,
            "results":[_inv_out(i,db) for i in q.order_by(Invoice.date_emission.desc()).offset((page-1)*page_size).limit(page_size).all()]}

# ── Paiements (vue finance) ────────────────────────────────────────────
@router.get("/paiements")
def get_paiements_finance(
    page:int=Query(1,ge=1),page_size:int=Query(20,ge=1,le=100),
    search:Optional[str]=Query(None),
    db:Session=Depends(get_db),u:User=Depends(_perm)
):
    q=db.query(Payment)
    if search: q=q.filter(Payment.numero.ilike(f"%{search}%"))
    total=q.count()
    return {"total":total,"page":page,"page_size":page_size,
            "results":[_pay_out(p,db) for p in q.order_by(Payment.date_paiement.desc()).offset((page-1)*page_size).limit(page_size).all()]}

# ── Salaires (vue finance) ─────────────────────────────────────────────
@router.get("/salaires")
def get_salaires_finance(
    page:int=Query(1,ge=1),page_size:int=Query(20,ge=1,le=100),
    search:Optional[str]=Query(None),mois:Optional[str]=Query(None),
    db:Session=Depends(get_db),u:User=Depends(_perm)
):
    q=db.query(EmployeeSalary)
    if mois:
        try:
            from datetime import datetime
            m=datetime.strptime(mois+"-01","%Y-%m-%d").date()
            q=q.filter(EmployeeSalary.mois==m)
        except: pass
    if search:
        emp_ids=[e.id for e in db.query(Employee).filter(Employee.nom.ilike(f"%{search}%")|Employee.prenom.ilike(f"%{search}%")).all()]
        q=q.filter(EmployeeSalary.employee_id.in_(emp_ids))
    total=q.count()
    return {"total":total,"page":page,"page_size":page_size,
            "results":[_sal_out(s,db) for s in q.order_by(EmployeeSalary.mois.desc()).offset((page-1)*page_size).limit(page_size).all()]}

# ── Opérations manuelles ───────────────────────────────────────────────
@router.get("/")
def list_ops(
    page:int=Query(1,ge=1),page_size:int=Query(20,ge=1,le=100),
    type:Optional[str]=Query(None),search:Optional[str]=Query(None),
    source_type:Optional[str]=Query(None),
    date_debut:Optional[date]=Query(None),date_fin:Optional[date]=Query(None),
    db:Session=Depends(get_db),u:User=Depends(_perm)
):
    q=db.query(FinanceOperation)
    if type:        q=q.filter(FinanceOperation.type==type)
    if source_type: q=q.filter(FinanceOperation.source_type==source_type)
    if date_debut:  q=q.filter(FinanceOperation.date_op>=date_debut)
    if date_fin:    q=q.filter(FinanceOperation.date_op<=date_fin)
    if search:
        q=q.filter(or_(FinanceOperation.description.ilike(f"%{search}%"),
                       FinanceOperation.reference.ilike(f"%{search}%"),
                       FinanceOperation.categorie.ilike(f"%{search}%"),
                       FinanceOperation.client_nom.ilike(f"%{search}%")))
    total=q.count()
    rows=q.order_by(FinanceOperation.date_op.desc(),FinanceOperation.id.desc()).offset((page-1)*page_size).limit(page_size).all()
    return {"total":total,"page":page,"page_size":page_size,"results":[_op_out(o) for o in rows]}

@router.post("/")
def create_op(body:OpCreate,db:Session=Depends(get_db),u:User=Depends(_perm)):
    o=FinanceOperation(type=body.type,categorie=body.categorie,montant=body.montant,
                       description=body.description,date_op=body.date_op,
                       reference=body.reference,notes=body.notes,
                       source_type="manual",user_id=u.id)
    db.add(o); db.commit(); db.refresh(o); return _op_out(o)

@router.put("/{oid}")
def update_op(oid:int,body:OpUpdate,db:Session=Depends(get_db),u:User=Depends(_perm)):
    o=db.query(FinanceOperation).filter(FinanceOperation.id==oid).first()
    if not o: raise HTTPException(404,"Introuvable")
    if o.source_type and o.source_type!="manual": raise HTTPException(400,"Opération automatique non modifiable")
    for k,v in body.model_dump(exclude_unset=True).items():
        if hasattr(o,k): setattr(o,k,v)
    db.commit(); db.refresh(o); return _op_out(o)

@router.delete("/{oid}")
def delete_op(oid:int,db:Session=Depends(get_db),u:User=Depends(_perm)):
    o=db.query(FinanceOperation).filter(FinanceOperation.id==oid).first()
    if not o: raise HTTPException(404,"Introuvable")
    if o.source_type and o.source_type!="manual": raise HTTPException(400,"Opération automatique non supprimable")
    db.delete(o); db.commit(); return {"message":"OK"}

@router.post("/sync")
def force_sync(db:Session=Depends(get_db),u:User=Depends(get_current_user)):
    if not u.is_admin: raise HTTPException(403,"Admin requis")
    from app.utils.finance_sync import sync_all_payments, sync_all_salaries
    sync_all_payments(db); sync_all_salaries(db)
    return {"message":"Sync terminé"}
