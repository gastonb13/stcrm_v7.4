from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional
from pydantic import BaseModel
from datetime import date, datetime
from app.database import get_db
from app.models.client import Client, ClientType
from app.utils.auth import get_current_user, require_permission
from app.models.user import User

router = APIRouter(prefix="/clients", tags=["Clients"])

def _cnom(c):
    if c.type == ClientType.pos or str(c.type) == "pos":
        return c.nom_pos or c.code_pos or f"POS #{c.id}"
    return f"{c.prenom or ''} {c.nom or ''}".strip() or f"Client #{c.id}"

def _out(c):
    return {
        "id":c.id,"type":str(c.type.value if hasattr(c.type,"value") else c.type),
        "nom":c.nom,"prenom":c.prenom,"nom_pos":c.nom_pos,"code_pos":c.code_pos,
        "telephone":c.telephone,"email":c.email,"adresse":c.adresse,
        "zone":c.zone,"secteur":c.secteur,"responsable":c.responsable,
        "cin_responsable":c.cin_responsable,"rne":c.rne,"matricule_fiscale":c.matricule_fiscale,
        "date_creation":str(c.date_creation) if c.date_creation else None,
        "date_suspension":str(c.date_suspension) if c.date_suspension else None,
        "created_at":str(c.created_at),
        "display_name": _cnom(c),
    }

class ClientCreate(BaseModel):
    type: str
    nom: Optional[str]=None; prenom: Optional[str]=None
    code_pos: Optional[str]=None; nom_pos: Optional[str]=None
    date_creation: Optional[date]=None; date_suspension: Optional[date]=None
    zone: Optional[str]=None; secteur: Optional[str]=None; adresse: Optional[str]=None
    responsable: Optional[str]=None; cin_responsable: Optional[str]=None
    rne: Optional[str]=None; matricule_fiscale: Optional[str]=None
    telephone: Optional[str]=None; email: Optional[str]=None

class ClientUpdate(BaseModel):
    type: Optional[str]=None; nom: Optional[str]=None; prenom: Optional[str]=None
    code_pos: Optional[str]=None; nom_pos: Optional[str]=None
    date_creation: Optional[date]=None; date_suspension: Optional[date]=None
    zone: Optional[str]=None; secteur: Optional[str]=None; adresse: Optional[str]=None
    responsable: Optional[str]=None; cin_responsable: Optional[str]=None
    rne: Optional[str]=None; matricule_fiscale: Optional[str]=None
    telephone: Optional[str]=None; email: Optional[str]=None

# ── Endpoint léger pour tous les selects — pas de restriction perm (lecture seule)
@router.get("/liste")
def liste_clients(db: Session=Depends(get_db), u: User=Depends(get_current_user)):
    """Retourne tous les clients en format minimal pour les <select>."""
    rows = db.query(Client).order_by(Client.nom_pos, Client.nom).all()
    return [{"id":c.id,"type":str(c.type.value if hasattr(c.type,"value") else c.type),
             "display_name":_cnom(c),"telephone":c.telephone or "",
             "code_pos":c.code_pos or ""} for c in rows]

@router.get("/")
def get_clients(
    page:int=Query(1,ge=1), page_size:int=Query(20,ge=1,le=500),
    search:Optional[str]=Query(None), type:Optional[str]=Query(None),
    zone:Optional[str]=Query(None),
    db:Session=Depends(get_db), u:User=Depends(require_permission("clients"))
):
    q = db.query(Client)
    if search: q=q.filter(Client.nom.ilike(f"%{search}%")|Client.prenom.ilike(f"%{search}%")|Client.nom_pos.ilike(f"%{search}%")|Client.code_pos.ilike(f"%{search}%")|Client.telephone.ilike(f"%{search}%"))
    if type:   q=q.filter(Client.type==type)
    if zone:   q=q.filter(Client.zone.ilike(f"%{zone}%"))
    total=q.count()
    return {"total":total,"page":page,"page_size":page_size,
            "results":[_out(c) for c in q.offset((page-1)*page_size).limit(page_size).all()]}

@router.get("/{cid}")
def get_client(cid:int, db:Session=Depends(get_db), u:User=Depends(require_permission("clients"))):
    c=db.query(Client).filter(Client.id==cid).first()
    if not c: raise HTTPException(404,"Client introuvable")
    return _out(c)

@router.post("/")
def create_client(body:ClientCreate, db:Session=Depends(get_db), u:User=Depends(require_permission("clients"))):
    c=Client(**body.model_dump()); db.add(c); db.commit(); db.refresh(c); return _out(c)

@router.put("/{cid}")
def update_client(cid:int, body:ClientUpdate, db:Session=Depends(get_db), u:User=Depends(require_permission("clients"))):
    c=db.query(Client).filter(Client.id==cid).first()
    if not c: raise HTTPException(404,"Introuvable")
    for k,v in body.model_dump(exclude_unset=True).items(): setattr(c,k,v)
    db.commit(); db.refresh(c); return _out(c)

@router.delete("/{cid}")
def delete_client(cid:int, db:Session=Depends(get_db), u:User=Depends(require_permission("clients"))):
    c=db.query(Client).filter(Client.id==cid).first()
    if not c: raise HTTPException(404,"Introuvable")
    db.delete(c); db.commit(); return {"message":"Client supprimé"}
