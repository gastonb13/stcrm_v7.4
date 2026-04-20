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
