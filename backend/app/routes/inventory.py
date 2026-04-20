import io, json
from datetime import date
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import Optional, List
from pydantic import BaseModel

from app.database import get_db
from app.models.inventory import (Categorie, Produit, Lot, Serie, SerieStatut,
                                   Transfert, TransfertSens, Depot, TypeSerie)
from app.models.user import User
from app.utils.auth import get_current_user, require_permission, has_perm

router = APIRouter(prefix="/inventaire", tags=["Inventaire"])

def _perm(u): return require_permission("inventaire")

def _pout(p):
    return {"id":p.id,"nom":p.nom,"description":p.description,"reference":p.reference,
            "code_barres":p.code_barres,"categorie_id":p.categorie_id,
            "prix_unitaire":p.prix_unitaire,"prix_achat":float(p.prix_achat) if p.prix_achat else None,
            "prix_vente":float(p.prix_vente) if p.prix_vente else None,
            "unite":p.unite,"emplacement":p.emplacement,"fournisseur":p.fournisseur,
            "stock_minimum":p.stock_minimum,"actif":p.actif,"notes":p.notes,
            "is_serialise":bool(p.is_serialise),
            "type_serie":str(p.type_serie.value if hasattr(p.type_serie,"value") else (p.type_serie or "sn"))}

def _lot_stats(lot):
    s=lot.series
    return {"total_disponible":sum(1 for x in s if x.statut==SerieStatut.disponible),
            "total_transfere":sum(1 for x in s if x.statut==SerieStatut.transfere),
            "total_injecte":sum(1 for x in s if x.statut==SerieStatut.injecte)}

def _lout(lot):
    d={c.name:getattr(lot,c.name) for c in lot.__table__.columns}
    d.update(_lot_stats(lot)); return d

def _sout(s):
    return {"id":s.id,"lot_id":s.lot_id,"produit_id":s.produit_id,"numero":s.numero,
            "statut":str(s.statut.value if hasattr(s.statut,"value") else s.statut),
            "depot_id":s.depot_id,"commercial_id":s.commercial_id,"pos_client_id":s.pos_client_id,
            "destination_injection":s.destination_injection,
            "date_transfert":str(s.date_transfert) if s.date_transfert else None,
            "date_injection":str(s.date_injection) if s.date_injection else None}

def _tout(t):
    return {"id":t.id,"numero":t.numero,
            "sens":str(t.sens.value if hasattr(t.sens,"value") else t.sens) if t.sens else None,
            "direction":t.direction,"statut":t.statut,"produit_id":t.produit_id,"lot_id":t.lot_id,
            "depot_id":t.depot_id,"expediteur_id":t.expediteur_id,"from_user_id":t.from_user_id,
            "to_user_id":t.to_user_id,"to_client_id":t.to_client_id,
            "quantite":t.quantite,"date_transfert":str(t.date_transfert),
            "notes":t.notes,"series_ids":t.series_ids,"series":t.series}

def _gen_trf_num(db):
    y=date.today().year; c=db.query(Transfert).filter(Transfert.numero.like(f"TRF-{y}-%")).count()
    return f"TRF-{y}-{str(c+1).zfill(4)}"

# ── Schémas ───────────────────────────────────────────────────────────
class DepotBody(BaseModel):
    nom:str; adresse:Optional[str]=None; responsable:Optional[str]=None

class CatBody(BaseModel):
    nom:str; description:Optional[str]=None

class ProduitBody(BaseModel):
    nom:str; description:Optional[str]=None; reference:Optional[str]=None
    code_barres:Optional[str]=None; categorie_id:Optional[int]=None
    prix_unitaire:Optional[float]=None; prix_achat:Optional[float]=None
    prix_vente:Optional[float]=None; unite:Optional[str]=None
    emplacement:Optional[str]=None; fournisseur:Optional[str]=None
    stock_minimum:Optional[int]=0; notes:Optional[str]=None
    is_serialise:Optional[bool]=False; type_serie:Optional[str]="sn"

class LotBody(BaseModel):
    produit_id:int; depot_id:Optional[int]=None
    kit_debut:str; kit_fin:str
    date_lot:Optional[date]=None; notes:Optional[str]=None

class LotSNBody(BaseModel):
    """Pour les produits sérialisés en mode S/N individuel."""
    produit_id:int; depot_id:Optional[int]=None
    numeros:List[str]  # liste d'IMEI/SN
    date_lot:Optional[date]=None; notes:Optional[str]=None

class TransfertBody(BaseModel):
    direction:str; produit_id:int; lot_id:int
    depot_id:Optional[int]=None
    to_user_id:Optional[int]=None; to_client_id:Optional[int]=None
    series_numeros:List[str]
    date_transfert:date; notes:Optional[str]=None

# ── Dépôts ────────────────────────────────────────────────────────────
@router.get("/depots")
def get_depots(db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    return [{"id":d.id,"nom":d.nom,"adresse":d.adresse,"responsable":d.responsable,"actif":d.actif} for d in db.query(Depot).all()]

@router.post("/depots")
def create_depot(body:DepotBody, db:Session=Depends(get_db), u:User=Depends(require_permission("inventaire"))):
    if not u.is_admin: raise HTTPException(403,"Admin requis")
    d=Depot(nom=body.nom,adresse=body.adresse,responsable=body.responsable,actif=True)
    db.add(d); db.commit(); db.refresh(d)
    return {"id":d.id,"nom":d.nom,"adresse":d.adresse,"responsable":d.responsable,"actif":d.actif}

@router.put("/depots/{did}")
def update_depot(did:int, body:DepotBody, db:Session=Depends(get_db), u:User=Depends(require_permission("inventaire"))):
    d=db.query(Depot).filter(Depot.id==did).first()
    if not d: raise HTTPException(404,"Introuvable")
    d.nom=body.nom; d.adresse=body.adresse; d.responsable=body.responsable
    db.commit(); db.refresh(d)
    return {"id":d.id,"nom":d.nom,"adresse":d.adresse,"responsable":d.responsable,"actif":d.actif}

@router.delete("/depots/{did}")
def delete_depot(did:int, db:Session=Depends(get_db), u:User=Depends(require_permission("inventaire"))):
    d=db.query(Depot).filter(Depot.id==did).first()
    if not d: raise HTTPException(404,"Introuvable")
    d.actif=False; db.commit(); return {"message":"OK"}

# ── Catégories ────────────────────────────────────────────────────────
@router.get("/categories")
def get_categories(db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    return [{"id":c.id,"nom":c.nom,"description":c.description} for c in db.query(Categorie).all()]

@router.post("/categories")
def create_categorie(body:CatBody, db:Session=Depends(get_db), u:User=Depends(require_permission("inventaire"))):
    if db.query(Categorie).filter(Categorie.nom==body.nom).first(): raise HTTPException(400,"Existe déjà")
    c=Categorie(nom=body.nom,description=body.description); db.add(c); db.commit(); db.refresh(c)
    return {"id":c.id,"nom":c.nom,"description":c.description}

@router.delete("/categories/{cid}")
def delete_categorie(cid:int, db:Session=Depends(get_db), u:User=Depends(require_permission("inventaire"))):
    c=db.query(Categorie).filter(Categorie.id==cid).first()
    if not c: raise HTTPException(404,"Introuvable")
    db.delete(c); db.commit(); return {"message":"OK"}

# ── Produits ─────────────────────────────────────────────────────────
@router.get("/produits")
def get_produits(page:int=Query(1,ge=1),page_size:int=Query(200,ge=1,le=500),
                 search:Optional[str]=Query(None),categorie_id:Optional[int]=Query(None),
                 db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    q=db.query(Produit)
    if search: q=q.filter(Produit.nom.ilike(f"%{search}%")|Produit.reference.ilike(f"%{search}%"))
    if categorie_id: q=q.filter(Produit.categorie_id==categorie_id)
    total=q.count()
    return {"total":total,"page":page,"page_size":page_size,
            "results":[_pout(p) for p in q.offset((page-1)*page_size).limit(page_size).all()]}

@router.get("/produits/{pid}")
def get_produit(pid:int, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    p=db.query(Produit).filter(Produit.id==pid).first()
    if not p: raise HTTPException(404,"Introuvable")
    return _pout(p)

@router.post("/produits")
def create_produit(body:ProduitBody, db:Session=Depends(get_db), u:User=Depends(require_permission("inventaire"))):
    data=body.model_dump()
    p=Produit(**data); db.add(p); db.commit(); db.refresh(p); return _pout(p)

@router.put("/produits/{pid}")
def update_produit(pid:int, body:ProduitBody, db:Session=Depends(get_db), u:User=Depends(require_permission("inventaire"))):
    p=db.query(Produit).filter(Produit.id==pid).first()
    if not p: raise HTTPException(404,"Introuvable")
    for k,v in body.model_dump(exclude_unset=True).items(): setattr(p,k,v)
    db.commit(); db.refresh(p); return _pout(p)

@router.delete("/produits/{pid}")
def delete_produit(pid:int, db:Session=Depends(get_db), u:User=Depends(require_permission("inventaire"))):
    p=db.query(Produit).filter(Produit.id==pid).first()
    if not p: raise HTTPException(404,"Introuvable")
    db.delete(p); db.commit(); return {"message":"OK"}

# ── Lots ──────────────────────────────────────────────────────────────
@router.get("/lots")
def get_lots(produit_id:Optional[int]=Query(None),depot_id:Optional[int]=Query(None),
             db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    q=db.query(Lot)
    if produit_id: q=q.filter(Lot.produit_id==produit_id)
    if depot_id:   q=q.filter(Lot.depot_id==depot_id)
    return [_lout(lot) for lot in q.all()]

@router.post("/lots")
def create_lot(body:LotBody, db:Session=Depends(get_db), u:User=Depends(require_permission("inventaire"))):
    p=db.query(Produit).filter(Produit.id==body.produit_id).first()
    if not p: raise HTTPException(404,"Produit introuvable")
    try: debut=int(body.kit_debut); fin=int(body.kit_fin)
    except: raise HTTPException(400,"kit_debut et kit_fin doivent être numériques")
    if fin<debut: raise HTTPException(400,"kit_fin >= kit_debut")
    quantite=fin-debut+1; pad=len(body.kit_fin)
    lot=Lot(produit_id=body.produit_id,depot_id=body.depot_id,
            kit_debut=body.kit_debut,kit_fin=body.kit_fin,
            quantite=quantite,date_lot=body.date_lot,notes=body.notes)
    db.add(lot); db.flush()
    db.bulk_save_objects([
        Serie(lot_id=lot.id,produit_id=body.produit_id,depot_id=body.depot_id,
              numero=str(i).zfill(pad),statut=SerieStatut.disponible)
        for i in range(debut,fin+1)
    ])
    db.commit(); db.refresh(lot)
    d={c.name:getattr(lot,c.name) for c in lot.__table__.columns}
    d.update({"total_disponible":quantite,"total_transfere":0,"total_injecte":0})
    return d

@router.post("/lots/sn")
def create_lot_sn(body:LotSNBody, db:Session=Depends(get_db), u:User=Depends(require_permission("inventaire"))):
    """Crée un lot à partir d'une liste de numéros de série / IMEI."""
    p=db.query(Produit).filter(Produit.id==body.produit_id).first()
    if not p: raise HTTPException(404,"Produit introuvable")
    if not body.numeros: raise HTTPException(400,"Liste de numéros vide")
    lot=Lot(produit_id=body.produit_id,depot_id=body.depot_id,
            kit_debut=body.numeros[0],kit_fin=body.numeros[-1],
            quantite=len(body.numeros),date_lot=body.date_lot,notes=body.notes)
    db.add(lot); db.flush()
    db.bulk_save_objects([
        Serie(lot_id=lot.id,produit_id=body.produit_id,depot_id=body.depot_id,
              numero=n.strip(),statut=SerieStatut.disponible)
        for n in body.numeros if n.strip()
    ])
    db.commit(); db.refresh(lot)
    d={c.name:getattr(lot,c.name) for c in lot.__table__.columns}
    d.update({"total_disponible":len(body.numeros),"total_transfere":0,"total_injecte":0})
    return d

@router.delete("/lots/{lid}")
def delete_lot(lid:int, db:Session=Depends(get_db), u:User=Depends(require_permission("inventaire"))):
    lot=db.query(Lot).filter(Lot.id==lid).first()
    if not lot: raise HTTPException(404,"Introuvable")
    db.delete(lot); db.commit(); return {"message":"OK"}

# ── Séries ────────────────────────────────────────────────────────────
@router.get("/series")
def get_series(page:int=Query(1,ge=1),page_size:int=Query(500,ge=1,le=2000),
               lot_id:Optional[int]=Query(None),statut:Optional[str]=Query(None),
               produit_id:Optional[int]=Query(None),commercial_id:Optional[int]=Query(None),
               depot_id:Optional[int]=Query(None),search:Optional[str]=Query(None),
               db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    q=db.query(Serie)
    if lot_id:        q=q.filter(Serie.lot_id==lot_id)
    if produit_id:    q=q.filter(Serie.produit_id==produit_id)
    if commercial_id: q=q.filter(Serie.commercial_id==commercial_id)
    if depot_id:      q=q.filter(Serie.depot_id==depot_id)
    if search:        q=q.filter(Serie.numero.ilike(f"%{search}%"))
    if statut:
        try: q=q.filter(Serie.statut==SerieStatut(statut))
        except: pass
    total=q.count()
    return {"total":total,"page":page,"page_size":page_size,
            "results":[_sout(s) for s in q.offset((page-1)*page_size).limit(page_size).all()]}

# ── Transferts ────────────────────────────────────────────────────────
def _can_trf(u): return u.is_admin or u.is_commercial or has_perm(u,"inventaire")

@router.post("/transferts")
def create_transfert(body:TransfertBody, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    if not _can_trf(u): raise HTTPException(403,"Permission transfert requise")
    direction=str(body.direction); is_comm="entrepot" in direction
    expected=SerieStatut.disponible if is_comm else SerieStatut.transfere
    series=db.query(Serie).filter(Serie.numero.in_(body.series_numeros)).all()
    found={s.numero for s in series}; missing=[n for n in body.series_numeros if n not in found]
    if missing: raise HTTPException(404,f"Séries introuvables: {missing[:5]}")
    bad=[s.numero for s in series if s.statut!=expected]
    if bad: raise HTTPException(400,f"Statut invalide: {bad[:5]}")
    for s in series:
        s.date_transfert=body.date_transfert
        if is_comm:
            s.statut=SerieStatut.transfere
            if body.to_user_id: s.commercial_id=body.to_user_id
        else:
            s.statut=SerieStatut.injecte; s.date_injection=body.date_transfert
            if body.to_client_id: s.pos_client_id=body.to_client_id
    sens_val=TransfertSens.entrepot_commercial if is_comm else TransfertSens.commercial_pos
    numero=_gen_trf_num(db)
    ids_csv=",".join(str(s.id) for s in series)
    nums_json=json.dumps([s.numero for s in series])
    trf=Transfert(numero=numero,sens=sens_val,direction=direction,statut="confirme",
                  produit_id=body.produit_id,lot_id=body.lot_id,depot_id=body.depot_id,
                  expediteur_id=u.id,from_user_id=u.id,to_user_id=body.to_user_id,
                  to_client_id=body.to_client_id,destinataire_commercial_id=body.to_user_id,
                  destinataire_client_id=body.to_client_id,
                  quantite=len(series),series_ids=ids_csv,series=nums_json,
                  date_transfert=body.date_transfert,notes=body.notes)
    db.add(trf); db.commit(); db.refresh(trf); return _tout(trf)

@router.get("/transferts")
def get_transferts(page:int=Query(1,ge=1),page_size:int=Query(20,ge=1,le=100),
                   direction:Optional[str]=Query(None),produit_id:Optional[int]=Query(None),
                   db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    q=db.query(Transfert)
    if direction:  q=q.filter(Transfert.direction==direction)
    if produit_id: q=q.filter(Transfert.produit_id==produit_id)
    if not u.is_admin: q=q.filter((Transfert.from_user_id==u.id)|(Transfert.to_user_id==u.id)|(Transfert.expediteur_id==u.id))
    total=q.count()
    return {"total":total,"page":page,"page_size":page_size,
            "results":[_tout(t) for t in q.order_by(Transfert.created_at.desc()).offset((page-1)*page_size).limit(page_size).all()]}

@router.get("/transferts/{tid}")
def get_transfert(tid:int, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    t=db.query(Transfert).filter(Transfert.id==tid).first()
    if not t: raise HTTPException(404,"Introuvable")
    return _tout(t)

@router.get("/transferts/{tid}/bl")
def get_bl(tid:int, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    from app.utils.pdf_bl import generate_bl_pdf
    try:
        pdf=generate_bl_pdf(tid,db)
        t=db.query(Transfert).filter(Transfert.id==tid).first()
        fname=f"BL_{t.numero if t else tid}.pdf"
        return StreamingResponse(io.BytesIO(pdf),media_type="application/pdf",
            headers={"Content-Disposition":f'inline; filename="{fname}"',
                     "Content-Length":str(len(pdf)),"Access-Control-Expose-Headers":"Content-Disposition"})
    except ValueError as e: raise HTTPException(404,str(e))
    except Exception as e:
        import traceback; traceback.print_exc(); raise HTTPException(500,f"Erreur PDF BL: {e}")

@router.get("/commerciaux")
def get_commerciaux(db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    from app.models.user import User as UserModel
    users=db.query(UserModel).filter(((UserModel.is_commercial==True)|(UserModel.is_admin==True))&(UserModel.is_active==True)).all()
    return [{"id":usr.id,"full_name":usr.full_name,"email":usr.email,"is_admin":bool(usr.is_admin),"is_commercial":bool(usr.is_commercial)} for usr in users]
