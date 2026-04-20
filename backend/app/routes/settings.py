import os, subprocess, shutil
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional

from app.database import get_db
from app.models.settings import CompanySettings
from app.utils.auth import get_current_user, get_current_admin
from app.models.user import User

router = APIRouter(prefix="/settings", tags=["Paramètres"])

class SettingsUpdate(BaseModel):
    company_name:         Optional[str]  = None
    company_address:      Optional[str]  = None
    company_phone:        Optional[str]  = None
    company_email:        Optional[str]  = None
    company_website:      Optional[str]  = None
    tax_number:           Optional[str]  = None
    rne:                  Optional[str]  = None
    bank_name:            Optional[str]  = None
    bank_rib:             Optional[str]  = None
    bank_iban:            Optional[str]  = None
    invoice_footer:       Optional[str]  = None
    invoice_prefix:       Optional[str]  = None
    devis_prefix:         Optional[str]  = None
    transfert_footer:     Optional[str]  = None
    currency:             Optional[str]  = None
    show_prices_on_bl:    Optional[bool] = None
    require_depot_on_lot: Optional[bool] = None
    # PDF Layout vars
    pdf_facture_couleur:  Optional[str]  = None
    pdf_facture_logo:     Optional[bool] = None
    pdf_facture_footer:   Optional[str]  = None
    pdf_bl_couleur:       Optional[str]  = None
    pdf_bl_show_prix:     Optional[bool] = None
    pdf_paie_couleur:     Optional[str]  = None

def _get_or_create(db):
    s=db.query(CompanySettings).first()
    if not s:
        s=CompanySettings(company_name="Mon Entreprise",currency="TND")
        db.add(s); db.commit(); db.refresh(s)
    return s

def _safe(o,a,d=None):
    try: return getattr(o,a,d)
    except: return d

def _sout(s):
    return {
        "id":s.id,
        "company_name":        _safe(s,"company_name"),
        "company_address":     _safe(s,"company_address"),
        "company_phone":       _safe(s,"company_phone"),
        "company_email":       _safe(s,"company_email"),
        "company_website":     _safe(s,"company_website"),
        "company_logo_path":   _safe(s,"company_logo_path"),
        "tax_number":          _safe(s,"tax_number"),
        "rne":                 _safe(s,"rne"),
        "bank_name":           _safe(s,"bank_name"),
        "bank_rib":            _safe(s,"bank_rib"),
        "bank_iban":           _safe(s,"bank_iban"),
        "invoice_footer":      _safe(s,"invoice_footer"),
        "invoice_prefix":      _safe(s,"invoice_prefix","FAC"),
        "devis_prefix":        _safe(s,"devis_prefix","DEV"),
        "transfert_footer":    _safe(s,"transfert_footer"),
        "currency":            _safe(s,"currency","TND"),
        "show_prices_on_bl":   bool(_safe(s,"show_prices_on_bl",False)),
        "require_depot_on_lot":bool(_safe(s,"require_depot_on_lot",True)),
        "pdf_facture_couleur": _safe(s,"pdf_facture_couleur","#2563eb"),
        "pdf_facture_logo":    bool(_safe(s,"pdf_facture_logo",True)),
        "pdf_facture_footer":  _safe(s,"pdf_facture_footer"),
        "pdf_bl_couleur":      _safe(s,"pdf_bl_couleur","#7c3aed"),
        "pdf_bl_show_prix":    bool(_safe(s,"pdf_bl_show_prix",False)),
        "pdf_paie_couleur":    _safe(s,"pdf_paie_couleur","#1d4ed8"),
    }

@router.get("/")
def get_settings(db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    return _sout(_get_or_create(db))

@router.put("/")
def update_settings(body:SettingsUpdate, db:Session=Depends(get_db), u:User=Depends(get_current_admin)):
    s=_get_or_create(db)
    for k,v in body.model_dump(exclude_unset=True).items():
        try:
            if hasattr(s,k): setattr(s,k,v)
        except: pass
    try: db.commit(); db.refresh(s)
    except Exception as e: db.rollback(); raise HTTPException(500,f"Erreur: {e}")
    return _sout(s)

@router.post("/logo")
async def upload_logo(file:UploadFile=File(...), db:Session=Depends(get_db), u:User=Depends(get_current_admin)):
    if file.content_type not in ["image/jpeg","image/png","image/jpg","image/svg+xml","image/webp"]:
        raise HTTPException(400,"Format non autorisé")
    d=os.path.join("uploads","logo"); os.makedirs(d,exist_ok=True)
    ext=file.filename.rsplit(".",1)[-1] if "." in file.filename else "png"
    path=os.path.join(d,f"logo.{ext}")
    with open(path,"wb") as f: f.write(await file.read())
    s=_get_or_create(db); s.company_logo_path=path; db.commit()
    return {"path":path}

# ── Backup ────────────────────────────────────────────────────────────
BACKUP_DIR = os.path.join("uploads","backups")

@router.get("/backup/list")
def list_backups(u:User=Depends(get_current_admin)):
    os.makedirs(BACKUP_DIR,exist_ok=True)
    files_list=[]
    for f in sorted(os.listdir(BACKUP_DIR),reverse=True):
        if f.endswith(".sql"):
            fp=os.path.join(BACKUP_DIR,f)
            files_list.append({"name":f,"size":os.path.getsize(fp),
                               "created":datetime.fromtimestamp(os.path.getctime(fp)).isoformat()})
    return files_list

@router.post("/backup/create")
def create_backup(db:Session=Depends(get_db), u:User=Depends(get_current_admin)):
    os.makedirs(BACKUP_DIR,exist_ok=True)
    ts=datetime.now().strftime("%Y%m%d_%H%M%S")
    fname=f"backup_{ts}.sql"
    fpath=os.path.join(BACKUP_DIR,fname)
    from app.config import settings as cfg
    # Parser DATABASE_URL
    url=cfg.DATABASE_URL  # mysql+pymysql://root:@127.0.0.1:3306/stcrm2
    try:
        import re
        m=re.match(r"mysql\+pymysql://([^:]*):([^@]*)@([^:/]+):?(\d+)?/(.+)",url)
        if not m: raise ValueError("URL DB non parsable")
        user_db,pwd,host,port,dbname=m.groups()
        port=port or "3306"
        cmd=["mysqldump",f"--user={user_db}",f"--host={host}",f"--port={port}",
             "--single-transaction","--routines","--triggers",dbname]
        if pwd: cmd.insert(2,f"--password={pwd}")
        with open(fpath,"w",encoding="utf-8") as out:
            result=subprocess.run(cmd,stdout=out,stderr=subprocess.PIPE,timeout=120)
        if result.returncode!=0:
            if os.path.exists(fpath): os.remove(fpath)
            # Fallback: dump manual via SQLAlchemy metadata
            return {"message":"mysqldump non disponible — sauvegarde partielle","file":None,"warning":True}
        size=os.path.getsize(fpath)
        return {"message":"Sauvegarde créée","file":fname,"size":size}
    except FileNotFoundError:
        # mysqldump absent: dump simple
        try:
            from sqlalchemy import text
            with open(fpath,"w",encoding="utf-8") as out:
                out.write(f"-- STCRM Backup {ts}\n-- Note: mysqldump absent, backup limité\n")
            return {"message":"mysqldump absent. Installez MySQL client pour les backups complets.","warning":True}
        except Exception as ex:
            raise HTTPException(500,f"Erreur backup: {ex}")
    except Exception as ex:
        if os.path.exists(fpath): os.remove(fpath)
        raise HTTPException(500,f"Erreur backup: {ex}")

@router.get("/backup/download/{filename}")
def download_backup(filename:str, u:User=Depends(get_current_admin)):
    if ".." in filename or "/" in filename: raise HTTPException(400,"Nom invalide")
    path=os.path.join(BACKUP_DIR,filename)
    if not os.path.exists(path): raise HTTPException(404,"Fichier introuvable")
    return FileResponse(path,filename=filename,media_type="application/sql")

@router.delete("/backup/{filename}")
def delete_backup(filename:str, u:User=Depends(get_current_admin)):
    if ".." in filename or "/" in filename: raise HTTPException(400,"Nom invalide")
    path=os.path.join(BACKUP_DIR,filename)
    if not os.path.exists(path): raise HTTPException(404,"Introuvable")
    os.remove(path); return {"message":"Supprimé"}
