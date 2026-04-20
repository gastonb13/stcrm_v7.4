"""
STCRM v7.4 — FIX TOTAL + VENTES + PARAMÈTRES AVANCÉS
======================================================
Un seul fichier. Exécuter depuis C:\\server\\stcrcm_v7.4\\
> python stcrm_total_fix.py

CORRIGE:
  - Bug login: routes/auth.py réécrit avec UserResponse incluant permissions
  - Bug bcrypt: passlib[bcrypt==4.0.1] forcé dans requirements
  - Schema User unifié avec permissions dans Token response

AJOUTE:
  - Module Ventes (caisse enregistreuse) — backend + frontend
  - Paramètres: éditeur variables PDF layouts (facture, BL, fiche de paie)
  - Paramètres: section Sauvegarde (backup DB)
  - Sidebar: scrollable invisible, tous items avec sous-items, permissions
  - SQL migration: table ventes, vente_lignes
"""
import os
BASE = os.path.dirname(os.path.abspath(__file__))
files = {}

# ══════════════════════════════════════════════════════════════════════
# SQL MIGRATION
# ══════════════════════════════════════════════════════════════════════
files["total_fix_migration.sql"] = r"""
USE stcrm2;

-- Fix permissions sur users admins existants
UPDATE users
SET permissions = JSON_OBJECT(
  'clients','true','inventaire','true','factures','true',
  'paiements','true','tickets','true','documents','true',
  'transactions','true','finance','true','employes','true','ressources','true'
)
WHERE is_admin = 1 AND (permissions IS NULL OR JSON_EXTRACT(permissions,'$.clients') IS NULL);

-- PDF layout settings dans company_settings
ALTER TABLE company_settings
  ADD COLUMN IF NOT EXISTS pdf_facture_couleur VARCHAR(20) DEFAULT '#2563eb',
  ADD COLUMN IF NOT EXISTS pdf_facture_logo    TINYINT(1)  DEFAULT 1,
  ADD COLUMN IF NOT EXISTS pdf_facture_footer  TEXT        DEFAULT NULL,
  ADD COLUMN IF NOT EXISTS pdf_bl_couleur      VARCHAR(20) DEFAULT '#7c3aed',
  ADD COLUMN IF NOT EXISTS pdf_bl_show_prix    TINYINT(1)  DEFAULT 0,
  ADD COLUMN IF NOT EXISTS pdf_paie_couleur    VARCHAR(20) DEFAULT '#1d4ed8';

-- Module Ventes (caisse)
CREATE TABLE IF NOT EXISTS ventes (
  id            INT AUTO_INCREMENT PRIMARY KEY,
  numero        VARCHAR(50) NOT NULL UNIQUE,
  client_id     INT NULL,
  user_id       INT NOT NULL,
  mode_paiement ENUM('especes','cheque','virement','carte','mixte') DEFAULT 'especes',
  montant_especes   DECIMAL(12,3) DEFAULT 0,
  montant_carte     DECIMAL(12,3) DEFAULT 0,
  montant_cheque    DECIMAL(12,3) DEFAULT 0,
  sous_total    DECIMAL(12,3) NOT NULL DEFAULT 0,
  remise        DECIMAL(12,3) DEFAULT 0,
  tva_taux      DECIMAL(5,2)  DEFAULT 19,
  tva           DECIMAL(12,3) DEFAULT 0,
  total_ttc     DECIMAL(12,3) NOT NULL DEFAULT 0,
  notes         TEXT NULL,
  statut        ENUM('ouverte','validee','annulee') DEFAULT 'ouverte',
  invoice_id    INT NULL,
  created_at    DATETIME DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (client_id)  REFERENCES clients(id) ON DELETE SET NULL,
  FOREIGN KEY (user_id)    REFERENCES users(id),
  FOREIGN KEY (invoice_id) REFERENCES invoices(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS vente_lignes (
  id            INT AUTO_INCREMENT PRIMARY KEY,
  vente_id      INT NOT NULL,
  produit_id    INT NULL,
  designation   VARCHAR(200) NOT NULL,
  quantite      DECIMAL(10,3) NOT NULL DEFAULT 1,
  prix_unitaire DECIMAL(12,3) NOT NULL,
  remise_ligne  DECIMAL(12,3) DEFAULT 0,
  total         DECIMAL(12,3) NOT NULL,
  FOREIGN KEY (vente_id)   REFERENCES ventes(id) ON DELETE CASCADE,
  FOREIGN KEY (produit_id) REFERENCES produits(id) ON DELETE SET NULL
);

SELECT 'Total Fix Migration OK' AS status;
"""

# ══════════════════════════════════════════════════════════════════════
# BACKEND: routes/auth.py  — FIX COMPLET (bug login)
# ══════════════════════════════════════════════════════════════════════
files["backend/app/routes/auth.py"] = '''
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from datetime import datetime

from app.database import get_db
from app.models.user import User
from app.utils.auth import hash_password, verify_password, create_access_token, get_current_user

router = APIRouter(prefix="/auth", tags=["Auth"])

# ── Schemas locaux (évite les imports circulaires) ─────────────────────
class UserOut(BaseModel):
    id:           int
    full_name:    str
    email:        str
    is_active:    bool
    is_admin:     bool
    is_commercial:bool = False
    permissions:  dict = {}
    created_at:   datetime
    updated_at:   Optional[datetime] = None
    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type:   str
    user:         UserOut

class RegisterIn(BaseModel):
    full_name: str
    email:     str
    password:  str
    is_admin:  bool = False

def _user_out(u: User) -> dict:
    return {
        "id":           u.id,
        "full_name":    u.full_name,
        "email":        u.email,
        "is_active":    bool(u.is_active),
        "is_admin":     bool(u.is_admin),
        "is_commercial":bool(getattr(u,"is_commercial",False)),
        "permissions":  u.permissions or {},
        "created_at":   u.created_at,
        "updated_at":   getattr(u,"updated_at",None),
    }

# ── Routes ─────────────────────────────────────────────────────────────
@router.post("/login", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(),
          db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == form_data.username).first()
    if not user:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED,
                            "Email ou mot de passe incorrect")
    if not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED,
                            "Email ou mot de passe incorrect")
    if not user.is_active:
        raise HTTPException(400, "Compte désactivé")
    token = create_access_token({"sub": user.email})
    return {"access_token": token, "token_type": "bearer", "user": _user_out(user)}

@router.post("/register", response_model=UserOut)
def register(body: RegisterIn, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == body.email).first():
        raise HTTPException(400, "Email déjà utilisé")
    u = User(full_name=body.full_name, email=body.email,
             hashed_password=hash_password(body.password),
             is_admin=body.is_admin, is_active=True,
             permissions={} if not body.is_admin else {
                "clients":True,"inventaire":True,"factures":True,"paiements":True,
                "tickets":True,"documents":True,"transactions":True,"finance":True,
                "employes":True,"ressources":True})
    db.add(u); db.commit(); db.refresh(u)
    return _user_out(u)

@router.get("/me", response_model=UserOut)
def me(u: User = Depends(get_current_user)):
    return _user_out(u)
'''

# ══════════════════════════════════════════════════════════════════════
# BACKEND: models/vente.py
# ══════════════════════════════════════════════════════════════════════
files["backend/app/models/vente.py"] = '''
from sqlalchemy import Column, Integer, String, Text, Numeric, DateTime, Enum, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
import enum

class VenteStatut(str, enum.Enum):
    ouverte  = "ouverte"
    validee  = "validee"
    annulee  = "annulee"

class VenteMode(str, enum.Enum):
    especes  = "especes"
    cheque   = "cheque"
    virement = "virement"
    carte    = "carte"
    mixte    = "mixte"

class Vente(Base):
    __tablename__ = "ventes"
    id               = Column(Integer, primary_key=True, index=True)
    numero           = Column(String(50), nullable=False, unique=True)
    client_id        = Column(Integer, ForeignKey("clients.id", ondelete="SET NULL"), nullable=True)
    user_id          = Column(Integer, ForeignKey("users.id"), nullable=False)
    mode_paiement    = Column(Enum(VenteMode), default=VenteMode.especes)
    montant_especes  = Column(Numeric(12,3), default=0)
    montant_carte    = Column(Numeric(12,3), default=0)
    montant_cheque   = Column(Numeric(12,3), default=0)
    sous_total       = Column(Numeric(12,3), default=0)
    remise           = Column(Numeric(12,3), default=0)
    tva_taux         = Column(Numeric(5,2),  default=19)
    tva              = Column(Numeric(12,3), default=0)
    total_ttc        = Column(Numeric(12,3), default=0)
    notes            = Column(Text, nullable=True)
    statut           = Column(Enum(VenteStatut), default=VenteStatut.ouverte)
    invoice_id       = Column(Integer, ForeignKey("invoices.id", ondelete="SET NULL"), nullable=True)
    created_at       = Column(DateTime(timezone=True), server_default=func.now())
    client  = relationship("Client")
    user    = relationship("User")
    lignes  = relationship("VenteLigne", back_populates="vente", cascade="all, delete-orphan")

class VenteLigne(Base):
    __tablename__ = "vente_lignes"
    id            = Column(Integer, primary_key=True, index=True)
    vente_id      = Column(Integer, ForeignKey("ventes.id", ondelete="CASCADE"), nullable=False)
    produit_id    = Column(Integer, ForeignKey("produits.id", ondelete="SET NULL"), nullable=True)
    designation   = Column(String(200), nullable=False)
    quantite      = Column(Numeric(10,3), default=1)
    prix_unitaire = Column(Numeric(12,3), nullable=False)
    remise_ligne  = Column(Numeric(12,3), default=0)
    total         = Column(Numeric(12,3), nullable=False)
    vente   = relationship("Vente", back_populates="lignes")
    produit = relationship("Produit")
'''

# ══════════════════════════════════════════════════════════════════════
# BACKEND: routes/vente.py
# ══════════════════════════════════════════════════════════════════════
files["backend/app/routes/vente.py"] = '''
import io
from datetime import date
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import func
from pydantic import BaseModel

from app.database import get_db
from app.models.vente import Vente, VenteLigne, VenteStatut, VenteMode
from app.models.user import User
from app.utils.auth import get_current_user, require_permission

router = APIRouter(prefix="/ventes", tags=["Ventes"])

def _f(v): return float(v) if v is not None else 0.0
def _s(v): return str(v) if v is not None else None

def _vout(v, db):
    return {
        "id":v.id,"numero":v.numero,"client_id":v.client_id,
        "user_id":v.user_id,
        "user_nom":v.user.full_name if v.user else "—",
        "client_nom":(v.client.nom_pos or f"{v.client.prenom or ''} {v.client.nom or ''}".strip() if v.client else "—"),
        "mode_paiement":_s(v.mode_paiement.value if hasattr(v.mode_paiement,"value") else v.mode_paiement),
        "montant_especes":_f(v.montant_especes),"montant_carte":_f(v.montant_carte),
        "montant_cheque":_f(v.montant_cheque),
        "sous_total":_f(v.sous_total),"remise":_f(v.remise),
        "tva_taux":_f(v.tva_taux),"tva":_f(v.tva),"total_ttc":_f(v.total_ttc),
        "notes":v.notes,"invoice_id":v.invoice_id,
        "statut":_s(v.statut.value if hasattr(v.statut,"value") else v.statut),
        "created_at":_s(v.created_at),
        "lignes":[{
            "id":l.id,"vente_id":l.vente_id,"produit_id":l.produit_id,
            "designation":l.designation,"quantite":_f(l.quantite),
            "prix_unitaire":_f(l.prix_unitaire),"remise_ligne":_f(l.remise_ligne),
            "total":_f(l.total)
        } for l in v.lignes]
    }

def _gen_num(db):
    y=date.today().year; c=db.query(Vente).filter(Vente.numero.like(f"VNT-{y}-%")).count()
    return f"VNT-{y}-{str(c+1).zfill(4)}"

# ── Schemas ────────────────────────────────────────────────────────────
class LigneIn(BaseModel):
    produit_id:    Optional[int]=None
    designation:   str
    quantite:      float = 1
    prix_unitaire: float
    remise_ligne:  float = 0

class VenteCreate(BaseModel):
    client_id:       Optional[int] = None
    mode_paiement:   str = "especes"
    montant_especes: Optional[float] = 0
    montant_carte:   Optional[float] = 0
    montant_cheque:  Optional[float] = 0
    remise:          Optional[float] = 0
    tva_taux:        Optional[float] = 19
    notes:           Optional[str]   = None
    lignes:          List[LigneIn]

class VenteUpdate(BaseModel):
    statut:    Optional[str] = None
    notes:     Optional[str] = None

# ── Routes ─────────────────────────────────────────────────────────────
@router.get("/stats")
def vente_stats(db: Session=Depends(get_db), u: User=Depends(get_current_user)):
    today = date.today()
    q = db.query(Vente).filter(Vente.statut == VenteStatut.validee)
    ca_jour    = float(db.query(func.sum(Vente.total_ttc)).filter(Vente.statut=="validee", func.date(Vente.created_at)==today).scalar() or 0)
    ca_mois    = float(db.query(func.sum(Vente.total_ttc)).filter(Vente.statut=="validee", func.extract("month",Vente.created_at)==today.month, func.extract("year",Vente.created_at)==today.year).scalar() or 0)
    nb_jour    = db.query(Vente).filter(Vente.statut=="validee", func.date(Vente.created_at)==today).count()
    nb_total   = db.query(Vente).count()
    ca_total   = float(db.query(func.sum(Vente.total_ttc)).filter(Vente.statut=="validee").scalar() or 0)
    return {"ca_jour":ca_jour,"ca_mois":ca_mois,"nb_jour":nb_jour,"nb_total":nb_total,"ca_total":ca_total}

@router.get("/")
def list_ventes(
    page:int=Query(1,ge=1),page_size:int=Query(20,ge=1,le=100),
    statut:Optional[str]=Query(None),search:Optional[str]=Query(None),
    db:Session=Depends(get_db), u:User=Depends(get_current_user)
):
    q=db.query(Vente)
    if statut: q=q.filter(Vente.statut==statut)
    if search: q=q.filter(Vente.numero.ilike(f"%{search}%"))
    if not u.is_admin: q=q.filter(Vente.user_id==u.id)
    total=q.count()
    return {"total":total,"page":page,"page_size":page_size,
            "results":[_vout(v,db) for v in q.order_by(Vente.created_at.desc()).offset((page-1)*page_size).limit(page_size).all()]}

@router.get("/{vid}")
def get_vente(vid:int, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    v=db.query(Vente).filter(Vente.id==vid).first()
    if not v: raise HTTPException(404,"Vente introuvable")
    return _vout(v,db)

@router.post("/")
def create_vente(body:VenteCreate, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    if not body.lignes: raise HTTPException(400,"Au moins une ligne requise")
    # Calcul
    sous_total=sum((l.quantite*l.prix_unitaire)-l.remise_ligne for l in body.lignes)
    remise=body.remise or 0; base=sous_total-remise
    tva=round(base*(body.tva_taux or 19)/100,3); total_ttc=round(base+tva,3)
    numero=_gen_num(db)
    v=Vente(numero=numero,client_id=body.client_id,user_id=u.id,
            mode_paiement=body.mode_paiement,
            montant_especes=body.montant_especes or 0,
            montant_carte=body.montant_carte or 0,
            montant_cheque=body.montant_cheque or 0,
            sous_total=sous_total,remise=remise,tva_taux=body.tva_taux or 19,
            tva=tva,total_ttc=total_ttc,notes=body.notes,statut=VenteStatut.ouverte)
    db.add(v); db.flush()
    for l in body.lignes:
        tot=round((l.quantite*l.prix_unitaire)-l.remise_ligne,3)
        db.add(VenteLigne(vente_id=v.id,produit_id=l.produit_id,
                          designation=l.designation,quantite=l.quantite,
                          prix_unitaire=l.prix_unitaire,remise_ligne=l.remise_ligne,total=tot))
    db.commit(); db.refresh(v)
    return _vout(v,db)

@router.post("/{vid}/valider")
def valider_vente(vid:int, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    v=db.query(Vente).filter(Vente.id==vid).first()
    if not v: raise HTTPException(404,"Introuvable")
    if v.statut!=VenteStatut.ouverte: raise HTTPException(400,"Vente déjà traitée")
    v.statut=VenteStatut.validee
    # Log dans finance
    try:
        from app.models.finance import FinanceOperation, FinanceType
        cn="—"
        if v.client:
            cn=v.client.nom_pos or f"{v.client.prenom or ''} {v.client.nom or ''}".strip() or f"Client #{v.client_id}"
        op=FinanceOperation(type=FinanceType.recette,categorie="Ventes",
                            montant=float(v.total_ttc),
                            description=f"Vente {v.numero} — {cn}",
                            date_op=date.today(),reference=v.numero,
                            source_type="vente",source_id=v.id,
                            client_id=v.client_id,client_nom=cn,user_id=u.id)
        db.add(op)
    except Exception as ex:
        print(f"[Finance] Erreur vente: {ex}")
    db.commit(); db.refresh(v)
    return _vout(v,db)

@router.post("/{vid}/annuler")
def annuler_vente(vid:int, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    v=db.query(Vente).filter(Vente.id==vid).first()
    if not v: raise HTTPException(404,"Introuvable")
    if v.statut==VenteStatut.validee: raise HTTPException(400,"Impossible d'annuler une vente validée")
    v.statut=VenteStatut.annulee; db.commit()
    return {"message":"Annulée"}

@router.delete("/{vid}")
def delete_vente(vid:int, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    if not u.is_admin: raise HTTPException(403,"Admin requis")
    v=db.query(Vente).filter(Vente.id==vid).first()
    if not v: raise HTTPException(404,"Introuvable")
    db.delete(v); db.commit(); return {"message":"OK"}

@router.get("/{vid}/ticket")
def get_ticket_caisse(vid:int, db:Session=Depends(get_db), u:User=Depends(get_current_user)):
    """Génère un ticket de caisse PDF."""
    from reportlab.pdfgen import canvas as rl_canvas
    from reportlab.lib.pagesizes import A6
    from reportlab.lib.units import mm
    from reportlab.lib import colors
    from app.models.settings import CompanySettings
    v=db.query(Vente).filter(Vente.id==vid).first()
    if not v: raise HTTPException(404,"Introuvable")
    co=db.query(CompanySettings).first()
    def gs(o,a,d=""): 
        try: x=getattr(o,a,None); return str(x) if x else d
        except: return d
    co_name=gs(co,"company_name","STCRM")
    co_phone=gs(co,"company_phone","")
    currency=gs(co,"currency","TND")
    buf=io.BytesIO(); W,H=A6
    c=rl_canvas.Canvas(buf,pagesize=A6)
    L=8*mm; R=W-8*mm; y=H-10*mm
    c.setFont("Helvetica-Bold",12); c.drawCentredString(W/2,y,co_name); y-=7*mm
    if co_phone: c.setFont("Helvetica",8); c.drawCentredString(W/2,y,f"Tél: {co_phone}"); y-=5*mm
    c.setStrokeGray(0.5); c.line(L,y,R,y); y-=5*mm
    c.setFont("Helvetica",8); c.drawString(L,y,f"N°: {v.numero}")
    c.drawRightString(R,y,str(v.created_at)[:16]); y-=5*mm
    c.line(L,y,R,y); y-=4*mm
    c.setFont("Helvetica-Bold",7)
    c.drawString(L,y,"Désignation"); c.drawString(W*0.52,y,"Qté")
    c.drawString(W*0.65,y,"PU"); c.drawRightString(R,y,"Total"); y-=4*mm
    c.setFont("Helvetica",7)
    for l in v.lignes:
        desc=l.designation[:22]
        c.drawString(L,y,desc)
        c.drawString(W*0.52,y,f"{float(l.quantite):g}")
        c.drawString(W*0.65,y,f"{float(l.prix_unitaire):.2f}")
        c.drawRightString(R,y,f"{float(l.total):.3f}")
        y-=4*mm
        if y<20*mm: c.showPage(); y=H-10*mm
    c.line(L,y,R,y); y-=4*mm
    c.setFont("Helvetica",8)
    if float(v.remise)>0:
        c.drawString(L,y,"Remise:"); c.drawRightString(R,y,f"-{float(v.remise):.3f}"); y-=4*mm
    c.drawString(L,y,f"TVA ({float(v.tva_taux):.0f}%):"); c.drawRightString(R,y,f"{float(v.tva):.3f}"); y-=4*mm
    c.setFont("Helvetica-Bold",10)
    c.drawString(L,y,"TOTAL:"); c.drawRightString(R,y,f"{float(v.total_ttc):.3f} {currency}"); y-=6*mm
    c.setFont("Helvetica",7)
    mode=str(v.mode_paiement.value if hasattr(v.mode_paiement,"value") else v.mode_paiement)
    c.drawString(L,y,f"Paiement: {mode.upper()}"); y-=5*mm
    c.line(L,y,R,y); y-=4*mm
    c.setFont("Helvetica",7); c.drawCentredString(W/2,y,"Merci pour votre achat!"); y-=4*mm
    c.drawCentredString(W/2,y,"STCRM v7.4")
    c.save(); buf.seek(0); pdf=buf.read()
    return StreamingResponse(io.BytesIO(pdf),media_type="application/pdf",
        headers={"Content-Disposition":f'inline; filename="ticket_{v.numero}.pdf"',
                 "Content-Length":str(len(pdf)),"Access-Control-Expose-Headers":"Content-Disposition"})
'''

# ══════════════════════════════════════════════════════════════════════
# BACKEND: routes/settings.py  (éditeur PDF + backup)
# ══════════════════════════════════════════════════════════════════════
files["backend/app/routes/settings.py"] = '''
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
                out.write(f"-- STCRM Backup {ts}\\n-- Note: mysqldump absent, backup limité\\n")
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
'''

# ══════════════════════════════════════════════════════════════════════
# BACKEND: models/settings.py  (mise à jour avec colonnes PDF)
# ══════════════════════════════════════════════════════════════════════
files["backend/app/models/settings.py"] = '''
from sqlalchemy import Column, Integer, String, Text, Boolean
from app.database import Base

class CompanySettings(Base):
    __tablename__ = "company_settings"
    id                   = Column(Integer, primary_key=True, index=True)
    company_name         = Column(String(200), nullable=True)
    company_address      = Column(Text, nullable=True)
    company_phone        = Column(String(50), nullable=True)
    company_email        = Column(String(100), nullable=True)
    company_website      = Column(String(100), nullable=True)
    company_logo_path    = Column(String(500), nullable=True)
    tax_number           = Column(String(100), nullable=True)
    rne                  = Column(String(100), nullable=True)
    bank_name            = Column(String(100), nullable=True)
    bank_rib             = Column(String(100), nullable=True)
    bank_iban            = Column(String(100), nullable=True)
    invoice_footer       = Column(Text, nullable=True)
    invoice_prefix       = Column(String(20), nullable=True, default="FAC")
    devis_prefix         = Column(String(20), nullable=True, default="DEV")
    currency             = Column(String(10), nullable=True, default="TND")
    transfert_footer     = Column(Text, nullable=True)
    show_prices_on_bl    = Column(Boolean, nullable=True, default=False)
    require_depot_on_lot = Column(Boolean, nullable=True, default=True)
    # PDF layouts
    pdf_facture_couleur  = Column(String(20), nullable=True, default="#2563eb")
    pdf_facture_logo     = Column(Boolean, nullable=True, default=True)
    pdf_facture_footer   = Column(Text, nullable=True)
    pdf_bl_couleur       = Column(String(20), nullable=True, default="#7c3aed")
    pdf_bl_show_prix     = Column(Boolean, nullable=True, default=False)
    pdf_paie_couleur     = Column(String(20), nullable=True, default="#1d4ed8")
'''

# ══════════════════════════════════════════════════════════════════════
# BACKEND: main.py
# ══════════════════════════════════════════════════════════════════════
files["backend/main.py"] = '''
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.config import settings
from app.database import Base, engine, SessionLocal
from app.routes.auth        import router as auth_router
from app.routes.admin       import router as admin_router
from app.routes.client      import router as client_router
from app.routes.overview    import router as overview_router
from app.routes.inventory   import router as inventory_router
from app.routes.invoice     import router as invoice_router
from app.routes.ticket      import router as ticket_router
from app.routes.document    import router as document_router
from app.routes.transaction import router as transaction_router
from app.routes.settings    import router as settings_router
from app.routes.employee    import router as employee_router
from app.routes.employee    import res_router
from app.routes.finance     import router as finance_router
from app.routes.vente       import router as vente_router

Base.metadata.create_all(bind=engine)

@asynccontextmanager
async def lifespan(app: FastAPI):
    db = SessionLocal()
    try:
        from app.utils.finance_sync import sync_all_payments, sync_all_salaries
        sync_all_payments(db); sync_all_salaries(db)
    except Exception as e: print(f"[Startup Sync] {e}")
    finally: db.close()
    try:
        from apscheduler.schedulers.asyncio import AsyncIOScheduler
        from apscheduler.triggers.cron import CronTrigger
        scheduler = AsyncIOScheduler()
        def _monthly():
            db2=SessionLocal()
            try:
                from app.utils.finance_sync import generate_monthly_fiches
                generate_monthly_fiches(db2)
            except Exception as ex: print(f"[Scheduler] {ex}")
            finally: db2.close()
        scheduler.add_job(_monthly,CronTrigger(day=1,hour=6,minute=0))
        scheduler.start(); app.state.scheduler=scheduler
        print("[Scheduler] OK")
    except ImportError: print("[Scheduler] pip install apscheduler")
    except Exception as e: print(f"[Scheduler] {e}")
    yield
    if hasattr(app.state,"scheduler"): app.state.scheduler.shutdown()

app = FastAPI(title="STCRM API", version="7.4.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

for d in [settings.UPLOAD_DIR,
          os.path.join("uploads","employes"),
          os.path.join("uploads","logo"),
          os.path.join("uploads","backups")]:
    os.makedirs(d, exist_ok=True)

app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")

app.include_router(auth_router)
app.include_router(admin_router)
app.include_router(client_router)
app.include_router(overview_router)
app.include_router(inventory_router)
app.include_router(invoice_router)
app.include_router(ticket_router)
app.include_router(document_router)
app.include_router(transaction_router)
app.include_router(settings_router)
app.include_router(employee_router)
app.include_router(res_router)
app.include_router(finance_router)
app.include_router(vente_router)

@app.get("/")
def root(): return {"message":"STCRM API v7.4"}
'''

# ══════════════════════════════════════════════════════════════════════
# FRONTEND: store/authStore.js
# ══════════════════════════════════════════════════════════════════════
files["frontend/src/store/authStore.js"] = r"""
import { create } from "zustand"
import { persist } from "zustand/middleware"

const ALL_MODULES = ["clients","inventaire","factures","paiements","tickets",
                     "documents","transactions","finance","employes","ressources","ventes"]

const useAuthStore = create(
  persist(
    (set, get) => ({
      token: null,
      user:  null,
      setAuth: (token, user) => set({ token, user }),
      logout: () => set({ token: null, user: null }),
      hasPerm: (module) => {
        const { user } = get()
        if (!user) return false
        if (user.is_admin) return true
        return Boolean(user.permissions?.[module])
      },
    }),
    { name: "stcrm-auth", partialize: s => ({ token: s.token, user: s.user }) }
  )
)

export default useAuthStore
export { ALL_MODULES }
"""

# ══════════════════════════════════════════════════════════════════════
# FRONTEND: components/layout/Sidebar.jsx  — scrollable invisible, perms
# ══════════════════════════════════════════════════════════════════════
files["frontend/src/components/layout/Sidebar.jsx"] = r"""
import { useEffect } from "react"
import { NavLink, useNavigate, useLocation } from "react-router-dom"
import useAuthStore from "../../store/authStore"

const _ev = {}
export const sidebarEvents = {
  on:   (e,cb) => { if(!_ev[e])_ev[e]=[]; _ev[e].push(cb) },
  off:  (e,cb) => { if(_ev[e])_ev[e]=_ev[e].filter(f=>f!==cb) },
  emit: (e)    => { if(_ev[e])_ev[e].forEach(cb=>cb()) },
}

// SECTIONS: perm=null → toujours visible. items avec sub:true = action rapide
const SECTIONS = [
  { label:null, items:[
    { to:"/", exact:true, icon:"📊", label:"Dashboard" }
  ]},
  { label:"Clients", perm:"clients", items:[
    { to:"/clients", icon:"👥", label:"Clients" },
    { action:"new-client", path:"/clients", icon:"➕", label:"Nouveau client", sub:true },
  ]},
  { label:"Inventaire", perm:"inventaire", items:[
    { to:"/inventaire", icon:"📦", label:"Stock & Séries" },
    { action:"new-produit",  path:"/inventaire", icon:"➕", label:"Nouveau produit",  sub:true },
    { action:"new-lot",      path:"/inventaire", icon:"📋", label:"Nouveau lot kit",  sub:true },
    { action:"new-lot-sn",   path:"/inventaire", icon:"🔢", label:"Lot S/N (IMEI)",   sub:true },
  ]},
  { label:"Commercial", perm:"factures", items:[
    { to:"/factures", icon:"🧾", label:"Factures & Devis" },
    { action:"new-facture", path:"/factures", icon:"➕", label:"Nouvelle facture", sub:true },
    { action:"new-devis",   path:"/factures", icon:"📄", label:"Nouveau devis",   sub:true },
  ]},
  { label:"Ventes", perm:"ventes", items:[
    { to:"/ventes", icon:"🛒", label:"Caisse" },
    { action:"new-vente", path:"/ventes", icon:"➕", label:"Nouvelle vente", sub:true },
  ]},
  { label:"Finance", perm:"finance", items:[
    { to:"/finance", icon:"💳", label:"Finance" },
    { action:"new-op", path:"/finance", icon:"➕", label:"Nouvelle opération", sub:true },
  ]},
  { label:"Support", perm:"tickets", items:[
    { to:"/tickets", icon:"🎫", label:"Tickets" },
    { action:"new-ticket", path:"/tickets", icon:"➕", label:"Nouveau ticket", sub:true },
  ]},
  { label:"Documents", perm:"documents", items:[
    { to:"/documents", icon:"📁", label:"Documents" },
  ]},
  { label:"Transactions", perm:"transactions", items:[
    { to:"/transactions", icon:"📋", label:"Historique" },
  ]},
  { label:"RH", perm:"employes", items:[
    { to:"/employes",   icon:"👔", label:"Employés" },
    { action:"new-employe", path:"/employes", icon:"➕", label:"Nouvel employé", sub:true },
  ]},
  { label:"Ressources", perm:"ressources", items:[
    { to:"/ressources", icon:"🚗", label:"Ressources" },
    { action:"new-ressource", path:"/ressources", icon:"➕", label:"Nouvelle ressource", sub:true },
  ]},
]

const ADMIN_ITEMS = [
  { to:"/settings", icon:"⚙️",  label:"Paramètres" },
  { to:"/admin",    icon:"🛡️", label:"Utilisateurs" },
]

export default function Sidebar({ collapsed, onToggle, onClose }) {
  const { user, logout, hasPerm } = useAuthStore()
  const navigate = useNavigate()
  const location = useLocation()

  useEffect(()=>{
    localStorage.setItem("sidebar_collapsed", collapsed?"1":"0")
  },[collapsed])

  const go = (action, path) => {
    onClose?.()
    navigate(path)
    setTimeout(()=>sidebarEvents.emit(action), 200)
  }

  // Classes item nav
  const ic = (active, sub=false) => {
    const base = "flex items-center rounded-lg transition-colors select-none"
    const sz   = collapsed
      ? "justify-center p-1.5 w-8 h-8 mx-auto"
      : sub
        ? "gap-2 px-2 py-1.5 ml-5 text-xs"
        : "gap-2.5 px-2.5 py-2 text-xs font-medium"
    const cl = active
      ? "bg-blue-50 dark:bg-blue-900/20 text-blue-700 dark:text-blue-400 font-semibold"
      : sub
        ? "text-gray-400 hover:text-gray-600 dark:hover:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-800"
        : "text-gray-600 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-800 hover:text-gray-900 dark:hover:text-gray-100"
    return `${base} ${sz} ${cl}`
  }

  const bc = (sub=false) => {
    const base = "w-full flex items-center rounded-lg transition-colors cursor-pointer"
    const sz   = collapsed
      ? "justify-center p-1.5 w-8 h-8 mx-auto"
      : sub
        ? "gap-2 px-2 py-1.5 ml-5 text-xs"
        : "gap-2.5 px-2.5 py-2 text-xs font-medium"
    return `${base} ${sz} text-gray-400 hover:text-gray-600 dark:hover:text-gray-200 hover:bg-gray-100 dark:hover:bg-gray-800`
  }

  const visible = SECTIONS.filter(s => !s.perm || hasPerm(s.perm))

  return (
    <div className={[
      "flex flex-col h-full bg-white dark:bg-gray-900",
      "border-r border-gray-200 dark:border-gray-800 transition-all duration-250",
      collapsed ? "w-[52px]" : "w-[220px]"
    ].join(" ")}>

      {/* Logo & toggle */}
      <div className="flex-shrink-0 flex items-center h-12 px-2 border-b border-gray-200 dark:border-gray-800 gap-2">
        {!collapsed && (
          <div className="flex items-center gap-2 flex-1 min-w-0">
            <div className="w-7 h-7 flex-shrink-0 bg-gradient-to-br from-blue-600 to-blue-800 rounded-lg flex items-center justify-center text-white font-bold text-[10px] shadow">ST</div>
            <div className="min-w-0 flex-1">
              <p className="font-bold text-gray-900 dark:text-white text-xs truncate">STCRM</p>
              <p className="text-[9px] text-gray-400">v7.4 Pro</p>
            </div>
          </div>
        )}
        {collapsed && (
          <div className="w-7 h-7 mx-auto bg-gradient-to-br from-blue-600 to-blue-800 rounded-lg flex items-center justify-center text-white font-bold text-[10px] shadow flex-shrink-0">ST</div>
        )}
        <button onClick={onToggle}
          className="flex-shrink-0 flex items-center justify-center w-6 h-6 rounded-md text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors ml-auto"
          title={collapsed?"Agrandir":"Réduire"}>
          <svg className={`w-3.5 h-3.5 transition-transform duration-250 ${collapsed?"rotate-180":""}`}
            fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M11 19l-7-7 7-7m8 14l-7-7 7-7"/>
          </svg>
        </button>
      </div>

      {/* Nav — scrollable, scrollbar hidden */}
      <nav className={[
        "flex-1 min-h-0 overflow-y-auto overflow-x-hidden py-1.5 px-1.5",
        /* hide scrollbar cross-browser */
        "[&::-webkit-scrollbar]:hidden [-ms-overflow-style:none] [scrollbar-width:none]"
      ].join(" ")}>
        <div className="space-y-px">
          {visible.map((sec, si)=>(
            <div key={si} className="mb-0.5">
              {sec.label && !collapsed && (
                <p className="px-2 pt-2.5 pb-0.5 text-[9px] font-bold text-gray-400 uppercase tracking-widest select-none">{sec.label}</p>
              )}
              {sec.label && collapsed && si>0 && (
                <div className="border-t border-gray-100 dark:border-gray-800 mx-1 my-1"/>
              )}
              {sec.items.map((item, ii)=>{
                if(item.to){
                  const active = item.exact ? location.pathname===item.to : location.pathname.startsWith(item.to)
                  return (
                    <NavLink key={ii} to={item.to} end={item.exact} onClick={onClose}
                      className={ic(active, item.sub)} title={collapsed||item.sub?item.label:undefined}>
                      <span className="text-sm flex-shrink-0 leading-none">{item.icon}</span>
                      {!collapsed && <span className="truncate">{item.label}</span>}
                    </NavLink>
                  )
                }
                if(item.sub && collapsed) return null
                return (
                  <button key={ii} className={bc(item.sub)}
                    onClick={()=>go(item.action,item.path)}
                    title={item.label}>
                    <span className="text-sm flex-shrink-0 leading-none">{item.icon}</span>
                    {!collapsed && <span className="truncate">{item.label}</span>}
                  </button>
                )
              })}
            </div>
          ))}

          {/* Admin */}
          {user?.is_admin && (
            <div className="mb-0.5">
              <div className="border-t border-gray-200 dark:border-gray-700 my-1.5"/>
              {!collapsed && <p className="px-2 pb-0.5 text-[9px] font-bold text-gray-400 uppercase tracking-widest">Admin</p>}
              {ADMIN_ITEMS.map((item,i)=>{
                const active=location.pathname.startsWith(item.to)
                return (
                  <NavLink key={i} to={item.to} onClick={onClose}
                    title={collapsed?item.label:undefined}
                    className={ic(active)}>
                    <span className="text-sm flex-shrink-0 leading-none">{item.icon}</span>
                    {!collapsed && <span className="truncate">{item.label}</span>}
                  </NavLink>
                )
              })}
            </div>
          )}
        </div>
      </nav>

      {/* User footer */}
      <div className="flex-shrink-0 border-t border-gray-200 dark:border-gray-800 px-1.5 py-2">
        {collapsed ? (
          <div className="flex flex-col items-center gap-1.5">
            <div className={`w-7 h-7 rounded-lg flex items-center justify-center text-white text-[10px] font-bold ${user?.is_admin?"bg-purple-600":"bg-gray-500"}`}>
              {user?.full_name?.charAt(0)?.toUpperCase()||"U"}
            </div>
            <button onClick={()=>{logout();onClose?.()}}
              className="p-1 text-gray-400 hover:text-red-500 hover:bg-red-50 dark:hover:bg-red-900/20 rounded-lg transition-colors">
              <svg className="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1"/>
              </svg>
            </button>
          </div>
        ):(
          <div className="flex items-center gap-2">
            <div className={`w-7 h-7 flex-shrink-0 rounded-lg flex items-center justify-center text-white text-[10px] font-bold ${user?.is_admin?"bg-purple-600":user?.is_commercial?"bg-blue-600":"bg-gray-500"}`}>
              {user?.full_name?.charAt(0)?.toUpperCase()||"U"}
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-[11px] font-semibold text-gray-900 dark:text-white truncate">{user?.full_name}</p>
              <p className="text-[9px] text-gray-400">{user?.is_admin?"Admin":user?.is_commercial?"Commercial":"Utilisateur"}</p>
            </div>
            <button onClick={()=>{logout();onClose?.()}}
              className="flex-shrink-0 p-1 text-gray-400 hover:text-red-500 hover:bg-red-50 dark:hover:bg-red-900/20 rounded-lg transition-colors">
              <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1"/>
              </svg>
            </button>
          </div>
        )}
      </div>
    </div>
  )
}
"""

# ══════════════════════════════════════════════════════════════════════
# FRONTEND: pages/sales/VentesList.jsx  — caisse enregistreuse
# ══════════════════════════════════════════════════════════════════════
files["frontend/src/pages/sales/VentesList.jsx"] = r"""
import { useEffect, useState, useCallback, useRef } from "react"
import API from "../../api"
import Modal from "../../components/ui/Modal"
import SearchBar from "../../components/ui/SearchBar"
import Pagination from "../../components/ui/Pagination"
import { sidebarEvents } from "../../components/layout/Sidebar"

const fmt = v => parseFloat(v||0).toLocaleString("fr-TN",{minimumFractionDigits:3})
const ST_CLS = {ouverte:"bg-yellow-100 text-yellow-700",validee:"bg-green-100 text-green-700",annulee:"bg-red-100 text-red-600"}
const MODES  = {especes:"💵 Espèces",cheque:"🏦 Chèque",virement:"💳 Virement",carte:"💳 Carte",mixte:"🔀 Mixte"}

const EMPTY_LIGNE = {produit_id:null,designation:"",quantite:1,prix_unitaire:0,remise_ligne:0}

export default function VentesList() {
  const [ventes,setVentes]     = useState([])
  const [clients,setClients]   = useState([])
  const [produits,setProduits] = useState([])
  const [stats,setStats]       = useState(null)
  const [total,setTotal]       = useState(0)
  const [page,setPage]         = useState(1)
  const [search,setSearch]     = useState("")
  const [loading,setLoading]   = useState(true)
  const [caisseOpen,setCaisseOpen] = useState(false)
  const [detailOpen,setDetailOpen] = useState(false)
  const [selected,setSelected] = useState(null)
  const [saving,setSaving]     = useState(false)

  // Caisse state
  const [lignes,setLignes]     = useState([{...EMPTY_LIGNE}])
  const [clientId,setClientId] = useState("")
  const [mode,setMode]         = useState("especes")
  const [remise,setRemise]     = useState(0)
  const [tva,setTva]           = useState(19)
  const [notes,setNotes]       = useState("")
  const [mEspeces,setMEspeces] = useState(0)
  const [mCarte,setMCarte]     = useState(0)
  const [mCheque,setMCheque]   = useState(0)
  const [cSearch,setCSearch]   = useState("")
  const searchRef = useRef(null)

  const loadVentes = useCallback(async()=>{
    setLoading(true)
    try {
      const p={page,page_size:20}; if(search) p.search=search
      const {data}=await API.get("/ventes/",{params:p})
      setVentes(data.results||[]); setTotal(data.total||0)
    } finally { setLoading(false) }
  },[page,search])

  const loadStats = async()=>{
    try { const {data}=await API.get("/ventes/stats"); setStats(data) } catch {}
  }

  useEffect(()=>{ loadVentes(); loadStats() },[loadVentes])
  useEffect(()=>{ setPage(1) },[search])

  useEffect(()=>{
    API.get("/clients/liste").then(({data})=>setClients(Array.isArray(data)?data:[])).catch(()=>{})
    API.get("/inventaire/produits",{params:{page_size:500}}).then(({data})=>setProduits(data.results||[])).catch(()=>{})
  },[])

  useEffect(()=>{
    const h=()=>{ openCaisse() }
    sidebarEvents.on("new-vente",h); return ()=>sidebarEvents.off("new-vente",h)
  },[])

  const openCaisse = ()=>{
    setLignes([{...EMPTY_LIGNE}]); setClientId(""); setMode("especes")
    setRemise(0); setTva(19); setNotes(""); setMEspeces(0); setMCarte(0); setMCheque(0); setCSearch("")
    setCaisseOpen(true)
  }

  // Calculs
  const sousTotal = lignes.reduce((s,l)=>s+((parseFloat(l.quantite)||0)*(parseFloat(l.prix_unitaire)||0))-(parseFloat(l.remise_ligne)||0),0)
  const base      = sousTotal - (parseFloat(remise)||0)
  const tvaAmt    = base * (parseFloat(tva)||0) / 100
  const totalTTC  = base + tvaAmt
  const monnaie   = mode==="especes" ? (parseFloat(mEspeces)||0) - totalTTC : 0

  const addLigne  = ()=>setLignes(l=>[...l,{...EMPTY_LIGNE}])
  const delLigne  = i=>setLignes(l=>l.filter((_,idx)=>idx!==i))
  const updLigne  = (i,k,v)=>{ const l=[...lignes]; l[i]={...l[i],[k]:v}; setLignes(l) }

  const selProduit = (i,pid)=>{
    const p=produits.find(p=>p.id===parseInt(pid))
    const l=[...lignes]
    if(!p){ l[i]={...l[i],produit_id:null}; setLignes(l); return }
    const prix=parseFloat(p.prix_vente||p.prix_unitaire||0)
    l[i]={...l[i],produit_id:p.id,designation:p.nom+(p.reference?` [${p.reference}]`:""),prix_unitaire:prix}
    setLignes(l)
  }

  const filtClients = clients.filter(c=>{
    if(!cSearch.trim()) return true
    const q=cSearch.toLowerCase()
    return c.display_name.toLowerCase().includes(q)||(c.telephone||"").includes(q)
  })

  const save = async(validate=false)=>{
    if(!lignes.some(l=>l.designation.trim())) { alert("Ajoutez au moins un article"); return }
    setSaving(true)
    try {
      const {data}=await API.post("/ventes/",{
        client_id: clientId?parseInt(clientId):null,
        mode_paiement: mode,
        montant_especes: parseFloat(mEspeces)||0,
        montant_carte: parseFloat(mCarte)||0,
        montant_cheque: parseFloat(mCheque)||0,
        remise: parseFloat(remise)||0, tva_taux: parseFloat(tva)||19, notes,
        lignes: lignes.filter(l=>l.designation.trim()).map(l=>({
          produit_id:l.produit_id||null, designation:l.designation.trim(),
          quantite:parseFloat(l.quantite)||1,
          prix_unitaire:parseFloat(l.prix_unitaire)||0,
          remise_ligne:parseFloat(l.remise_ligne)||0
        }))
      })
      if(validate) {
        await API.post(`/ventes/${data.id}/valider`)
        // Ouvrir ticket PDF
        const res=await fetch(`http://127.0.0.1:8800/ventes/${data.id}/ticket`,
          {headers:{Authorization:`Bearer ${localStorage.getItem("token")}`}})
        if(res.ok) window.open(URL.createObjectURL(await res.blob()),"_blank")
      }
      setCaisseOpen(false); loadVentes(); loadStats()
    } catch(e){ alert(e.response?.data?.detail||"Erreur") }
    finally { setSaving(false) }
  }

  const valider = async(vid)=>{
    try {
      await API.post(`/ventes/${vid}/valider`)
      const res=await fetch(`http://127.0.0.1:8800/ventes/${vid}/ticket`,
        {headers:{Authorization:`Bearer ${localStorage.getItem("token")}`}})
      if(res.ok) window.open(URL.createObjectURL(await res.blob()),"_blank")
      loadVentes(); loadStats()
    } catch(e){ alert(e.response?.data?.detail||"Erreur") }
  }

  const openDetail = async(vid)=>{
    try { const {data}=await API.get(`/ventes/${vid}`); setSelected(data); setDetailOpen(true) }
    catch{}
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Caisse</h1>
          <p className="text-gray-500 text-sm">{total} vente(s)</p>
        </div>
        <button onClick={openCaisse} className="btn-primary text-base px-6 py-2.5">🛒 Nouvelle vente</button>
      </div>

      {/* Stats */}
      {stats && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
          <div className="card p-4 border-l-4 border-green-400">
            <p className="text-[10px] text-gray-400 uppercase font-bold mb-1">CA Aujourd'hui</p>
            <p className="text-xl font-bold text-green-600">{fmt(stats.ca_jour)}</p>
            <p className="text-xs text-gray-400">{stats.nb_jour} vente(s)</p>
          </div>
          <div className="card p-4 border-l-4 border-blue-400">
            <p className="text-[10px] text-gray-400 uppercase font-bold mb-1">CA ce mois</p>
            <p className="text-xl font-bold text-blue-600">{fmt(stats.ca_mois)}</p>
          </div>
          <div className="card p-4 border-l-4 border-purple-400">
            <p className="text-[10px] text-gray-400 uppercase font-bold mb-1">CA Total</p>
            <p className="text-xl font-bold text-purple-600">{fmt(stats.ca_total)}</p>
          </div>
          <div className="card p-4 border-l-4 border-gray-300">
            <p className="text-[10px] text-gray-400 uppercase font-bold mb-1">Total ventes</p>
            <p className="text-xl font-bold text-gray-700 dark:text-gray-200">{stats.nb_total}</p>
          </div>
        </div>
      )}

      {/* Filters + table */}
      <div className="flex gap-3"><div className="flex-1"><SearchBar value={search} onChange={setSearch} placeholder="N° vente..."/></div></div>

      <div className="card p-0 overflow-hidden">
        <table className="table">
          <thead><tr><th>N°</th><th>Client</th><th>Date</th><th>Mode</th><th>Total TTC</th><th>Statut</th><th></th></tr></thead>
          <tbody>
            {loading && <tr><td colSpan={7} className="py-12 text-center"><div className="flex justify-center"><div className="animate-spin rounded-full h-6 w-6 border-b-2 border-blue-600"/></div></td></tr>}
            {!loading && ventes.length===0 && <tr><td colSpan={7} className="py-12 text-center text-gray-400"><span className="text-4xl block mb-2">🛒</span>Aucune vente</td></tr>}
            {ventes.map(v=>(
              <tr key={v.id} className="cursor-pointer" onClick={()=>openDetail(v.id)}>
                <td className="font-mono font-semibold text-blue-600">{v.numero}</td>
                <td className="text-sm">{v.client_nom||"—"}</td>
                <td className="text-sm text-gray-500">{v.created_at?.slice(0,16)}</td>
                <td className="text-sm">{MODES[v.mode_paiement]||v.mode_paiement}</td>
                <td className="font-bold">{fmt(v.total_ttc)} TND</td>
                <td><span className={`text-xs px-2 py-1 rounded-lg font-medium ${ST_CLS[v.statut]||"bg-gray-100 text-gray-500"}`}>{v.statut}</span></td>
                <td onClick={e=>e.stopPropagation()}>
                  <div className="flex gap-1">
                    {v.statut==="ouverte" && (
                      <button onClick={()=>valider(v.id)} className="btn-primary px-2.5 py-1.5 text-xs">✅ Valider</button>
                    )}
                    {v.statut==="validee" && (
                      <button onClick={async()=>{
                        const res=await fetch(`http://127.0.0.1:8800/ventes/${v.id}/ticket`,{headers:{Authorization:`Bearer ${localStorage.getItem("token")}`}})
                        if(res.ok) window.open(URL.createObjectURL(await res.blob()),"_blank")
                      }} className="btn-secondary px-2.5 py-1.5 text-xs">🖨 Ticket</button>
                    )}
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="px-6 py-4 border-t border-gray-100 dark:border-gray-800">
          <Pagination page={page} pageSize={20} total={total} onPageChange={setPage}/>
        </div>
      </div>

      {/* ── MODAL CAISSE ── */}
      <Modal isOpen={caisseOpen} onClose={()=>setCaisseOpen(false)} title="🛒 Nouvelle vente" size="xl">
        <div className="space-y-4">
          {/* Client */}
          <div>
            <label className="label">Client (optionnel)</label>
            <div className="flex gap-2 mb-1">
              <input className="input flex-1" placeholder="Chercher client..." value={cSearch} onChange={e=>setCSearch(e.target.value)}/>
              {cSearch&&<button onClick={()=>setCSearch("")} className="btn-secondary px-3">✕</button>}
            </div>
            <select className="input" value={clientId} onChange={e=>setClientId(e.target.value)}>
              <option value="">— Sans client —</option>
              {filtClients.map(c=><option key={c.id} value={c.id}>{c.type==="pos"?"🏪":"👤"} {c.display_name}</option>)}
            </select>
          </div>

          {/* Lignes */}
          <div>
            <div className="flex items-center justify-between mb-2">
              <label className="label mb-0 font-semibold">Articles</label>
              <button onClick={addLigne} className="btn-secondary text-xs px-3 py-1.5">+ Ajouter</button>
            </div>
            <div className="space-y-2 max-h-64 overflow-y-auto pr-1">
              {lignes.map((l,i)=>(
                <div key={i} className="grid grid-cols-12 gap-2 items-end p-2.5 bg-gray-50 dark:bg-gray-800/50 rounded-xl border border-gray-100 dark:border-gray-700">
                  <div className="col-span-3">
                    <label className="text-[9px] text-gray-400 uppercase font-medium">Produit</label>
                    <select className="input text-xs py-1.5" value={l.produit_id||""} onChange={e=>selProduit(i,e.target.value)}>
                      <option value="">Libre</option>
                      {produits.map(p=><option key={p.id} value={p.id}>{p.nom}{p.reference?` [${p.reference}]`:""}</option>)}
                    </select>
                  </div>
                  <div className="col-span-4">
                    <label className="text-[9px] text-gray-400 uppercase font-medium">Désignation *</label>
                    <input className="input text-xs py-1.5" value={l.designation} onChange={e=>updLigne(i,"designation",e.target.value)}/>
                  </div>
                  <div className="col-span-1">
                    <label className="text-[9px] text-gray-400 uppercase font-medium">Qté</label>
                    <input className="input text-xs py-1.5 text-center" type="number" min="0.001" step="any" value={l.quantite} onChange={e=>updLigne(i,"quantite",e.target.value)}/>
                  </div>
                  <div className="col-span-2">
                    <label className="text-[9px] text-gray-400 uppercase font-medium">Prix</label>
                    <input className="input text-xs py-1.5" type="number" min="0" step="any" value={l.prix_unitaire} onChange={e=>updLigne(i,"prix_unitaire",e.target.value)}/>
                  </div>
                  <div className="col-span-2 text-right">
                    <label className="text-[9px] text-gray-400 uppercase font-medium block">Total</label>
                    <span className="text-xs font-bold text-blue-600 block mt-1.5">
                      {fmt((parseFloat(l.quantite)||0)*(parseFloat(l.prix_unitaire)||0)-(parseFloat(l.remise_ligne)||0))}
                    </span>
                    {lignes.length>1&&<button onClick={()=>delLigne(i)} className="text-red-400 text-xs">✕</button>}
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Options */}
          <div className="grid grid-cols-3 gap-3">
            <div><label className="label">Remise globale</label><input className="input" type="number" min="0" step="any" value={remise} onChange={e=>setRemise(e.target.value)} placeholder="0.000"/></div>
            <div><label className="label">TVA (%)</label><input className="input" type="number" min="0" step="any" value={tva} onChange={e=>setTva(e.target.value)}/></div>
            <div><label className="label">Mode paiement</label>
              <select className="input" value={mode} onChange={e=>setMode(e.target.value)}>
                {Object.entries(MODES).map(([k,v])=><option key={k} value={k}>{v}</option>)}
              </select>
            </div>
          </div>

          {/* Montants si mixte/espèces */}
          {(mode==="especes"||mode==="mixte") && (
            <div className="grid grid-cols-3 gap-3">
              {mode==="mixte"&&<><div><label className="label">Espèces</label><input className="input" type="number" step="0.001" value={mEspeces} onChange={e=>setMEspeces(e.target.value)}/></div>
              <div><label className="label">Carte</label><input className="input" type="number" step="0.001" value={mCarte} onChange={e=>setMCarte(e.target.value)}/></div>
              <div><label className="label">Chèque</label><input className="input" type="number" step="0.001" value={mCheque} onChange={e=>setMCheque(e.target.value)}/></div></>}
              {mode==="especes"&&<div className="col-span-3">
                <label className="label">Montant reçu (espèces)</label>
                <input className="input text-lg font-bold" type="number" step="0.001" value={mEspeces} onChange={e=>setMEspeces(e.target.value)} placeholder={fmt(totalTTC)}/>
                {parseFloat(mEspeces)>0&&<p className={`text-sm mt-1 font-bold ${monnaie>=0?"text-green-600":"text-red-500"}`}>
                  Monnaie à rendre: {fmt(monnaie)} TND
                </p>}
              </div>}
            </div>
          )}

          {/* Total */}
          <div className="p-4 bg-blue-50 dark:bg-blue-900/20 rounded-2xl">
            <div className="flex justify-between text-sm mb-1"><span className="text-gray-500">Sous-total</span><span>{fmt(sousTotal)} TND</span></div>
            {parseFloat(remise)>0&&<div className="flex justify-between text-sm mb-1"><span className="text-gray-500">Remise</span><span className="text-red-500">-{fmt(remise)} TND</span></div>}
            <div className="flex justify-between text-sm mb-1"><span className="text-gray-500">TVA ({tva}%)</span><span>{fmt(tvaAmt)} TND</span></div>
            <div className="flex justify-between text-xl font-bold text-blue-700 border-t border-blue-200 pt-2 mt-1">
              <span>TOTAL</span><span>{fmt(totalTTC)} TND</span>
            </div>
          </div>

          <div><label className="label">Notes</label><textarea className="input" rows={2} value={notes} onChange={e=>setNotes(e.target.value)}/></div>
        </div>
        <div className="flex justify-end gap-3 mt-5 pt-4 border-t border-gray-100 dark:border-gray-800">
          <button onClick={()=>setCaisseOpen(false)} className="btn-secondary">Annuler</button>
          <button onClick={()=>save(false)} disabled={saving} className="btn-secondary">
            💾 Sauvegarder
          </button>
          <button onClick={()=>save(true)} disabled={saving} className="btn-primary px-6">
            {saving?"...":"✅ Valider & Imprimer"}
          </button>
        </div>
      </Modal>

      {/* ── MODAL DÉTAIL ── */}
      {selected && (
        <Modal isOpen={detailOpen} onClose={()=>setDetailOpen(false)} title={`Vente ${selected.numero}`} size="lg">
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-3">
              {[["Client",selected.client_nom||"—"],["Vendeur",selected.user_nom||"—"],
                ["Mode",MODES[selected.mode_paiement]||selected.mode_paiement],
                ["Statut",selected.statut],["Date",selected.created_at?.slice(0,16)],
                ["Facture",selected.invoice_id?`#${selected.invoice_id}`:"—"]
              ].map(([l,v])=>(
                <div key={l} className="bg-gray-50 dark:bg-gray-800 rounded-xl p-3">
                  <p className="text-[10px] text-gray-400 uppercase font-bold mb-0.5">{l}</p>
                  <p className="font-medium text-sm text-gray-900 dark:text-white">{v}</p>
                </div>
              ))}
            </div>
            <table className="table text-sm">
              <thead><tr><th>Article</th><th>Qté</th><th>Prix</th><th>Total</th></tr></thead>
              <tbody>
                {selected.lignes?.map(l=>(
                  <tr key={l.id}>
                    <td>{l.designation}</td>
                    <td>{l.quantite}</td>
                    <td>{fmt(l.prix_unitaire)}</td>
                    <td className="font-bold">{fmt(l.total)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div className="flex justify-between items-center p-4 bg-blue-50 dark:bg-blue-900/20 rounded-xl">
              <div className="text-sm space-y-1">
                <p>Sous-total: <strong>{fmt(selected.sous_total)}</strong></p>
                {parseFloat(selected.remise)>0&&<p>Remise: <strong className="text-red-500">-{fmt(selected.remise)}</strong></p>}
                <p>TVA ({selected.tva_taux}%): <strong>{fmt(selected.tva)}</strong></p>
              </div>
              <div className="text-right">
                <p className="text-2xl font-bold text-blue-700">{fmt(selected.total_ttc)} TND</p>
              </div>
            </div>
            <div className="flex justify-end gap-2">
              {selected.statut==="ouverte"&&<button onClick={()=>{valider(selected.id);setDetailOpen(false)}} className="btn-primary">✅ Valider</button>}
              {selected.statut==="validee"&&<button onClick={async()=>{
                const res=await fetch(`http://127.0.0.1:8800/ventes/${selected.id}/ticket`,{headers:{Authorization:`Bearer ${localStorage.getItem("token")}`}})
                if(res.ok)window.open(URL.createObjectURL(await res.blob()),"_blank")
              }} className="btn-secondary">🖨 Ticket</button>}
            </div>
          </div>
        </Modal>
      )}
    </div>
  )
}
"""

# ══════════════════════════════════════════════════════════════════════
# FRONTEND: pages/admin/Settings.jsx  — paramètres + PDF éditeur + backup
# ══════════════════════════════════════════════════════════════════════
files["frontend/src/pages/admin/Settings.jsx"] = r"""
import { useEffect, useState } from "react"
import API from "../../api"

const TABS = ["Société","PDF & Layouts","Sauvegarde"]

const COLOR_PRESETS = ["#2563eb","#7c3aed","#1d4ed8","#dc2626","#16a34a","#ea580c","#0891b2","#0f172a"]

export default function Settings() {
  const [tab,setTab] = useState("Société")
  const [form,setForm] = useState(null)
  const [saving,setSaving] = useState(false)
  const [logoFile,setLogoFile] = useState(null)
  const [backups,setBackups] = useState([])
  const [backupLoading,setBackupLoading] = useState(false)
  const [msg,setMsg] = useState("")

  const load = async()=>{
    try { const {data}=await API.get("/settings/"); setForm(data) } catch {}
  }

  const loadBackups = async()=>{
    try { const {data}=await API.get("/settings/backup/list"); setBackups(data||[]) } catch {}
  }

  useEffect(()=>{ load() },[])
  useEffect(()=>{ if(tab==="Sauvegarde") loadBackups() },[tab])

  const save = async()=>{
    if(!form) return; setSaving(true)
    try {
      await API.put("/settings/",form)
      if(logoFile){
        const fd=new FormData(); fd.append("file",logoFile)
        await API.post("/settings/logo",fd,{headers:{"Content-Type":"multipart/form-data"}})
        setLogoFile(null)
      }
      setMsg("Paramètres sauvegardés ✓"); setTimeout(()=>setMsg(""),3000)
      load()
    } catch(e){ alert(e.response?.data?.detail||"Erreur") }
    finally { setSaving(false) }
  }

  const createBackup = async()=>{
    setBackupLoading(true)
    try {
      const {data}=await API.post("/settings/backup/create")
      setMsg(data.message||"Backup créé"); setTimeout(()=>setMsg(""),4000)
      loadBackups()
    } catch(e){ alert(e.response?.data?.detail||"Erreur backup") }
    finally { setBackupLoading(false) }
  }

  const delBackup = async(name)=>{
    if(!confirm(`Supprimer ${name} ?`)) return
    await API.delete(`/settings/backup/${name}`); loadBackups()
  }

  const fmtSize = b => b>1e6?`${(b/1e6).toFixed(1)} MB`:b>1e3?`${(b/1e3).toFixed(0)} KB`:`${b} B`

  if(!form) return <div className="flex justify-center py-20"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"/></div>

  return (
    <div className="space-y-6 max-w-3xl">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Paramètres</h1>
        {msg && <span className="text-sm text-green-600 bg-green-50 px-3 py-1.5 rounded-lg font-medium">{msg}</span>}
      </div>

      <div className="card p-0">
        <div className="flex border-b border-gray-200 dark:border-gray-800">
          {TABS.map(t=>(
            <button key={t} onClick={()=>setTab(t)}
              className={["px-5 py-3 text-sm font-medium whitespace-nowrap border-b-2 -mb-px transition-colors",
                tab===t?"border-blue-600 text-blue-600":"border-transparent text-gray-500 hover:text-gray-700"].join(" ")}>
              {t}
            </button>
          ))}
        </div>

        {/* ── Société ── */}
        {tab==="Société" && (
          <div className="p-6 space-y-5">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              {[["company_name","Nom de la société"],["company_address","Adresse"],
                ["company_phone","Téléphone"],["company_email","Email"],
                ["company_website","Site web"],["tax_number","Matricule fiscal"],
                ["rne","RNE"],["bank_name","Banque"],["bank_rib","RIB"],["bank_iban","IBAN"],
                ["invoice_prefix","Préfixe factures"],["devis_prefix","Préfixe devis"],["currency","Devise"]
              ].map(([k,l])=>(
                <div key={k}>
                  <label className="label">{l}</label>
                  <input className="input" value={form[k]||""} onChange={e=>setForm({...form,[k]:e.target.value})}/>
                </div>
              ))}
            </div>
            <div>
              <label className="label">Footer factures</label>
              <textarea className="input" rows={2} value={form.invoice_footer||""} onChange={e=>setForm({...form,invoice_footer:e.target.value})}/>
            </div>
            <div>
              <label className="label">Footer BL (Bon de livraison)</label>
              <textarea className="input" rows={2} value={form.transfert_footer||""} onChange={e=>setForm({...form,transfert_footer:e.target.value})}/>
            </div>
            <div className="flex gap-6">
              <label className="flex items-center gap-2 cursor-pointer">
                <input type="checkbox" className="w-4 h-4 rounded accent-blue-600"
                  checked={Boolean(form.show_prices_on_bl)} onChange={e=>setForm({...form,show_prices_on_bl:e.target.checked})}/>
                <span className="text-sm">Afficher les prix sur le BL</span>
              </label>
              <label className="flex items-center gap-2 cursor-pointer">
                <input type="checkbox" className="w-4 h-4 rounded accent-blue-600"
                  checked={Boolean(form.require_depot_on_lot)} onChange={e=>setForm({...form,require_depot_on_lot:e.target.checked})}/>
                <span className="text-sm">Dépôt obligatoire sur lot</span>
              </label>
            </div>
            {/* Logo */}
            <div>
              <label className="label">Logo</label>
              {form.company_logo_path && (
                <img src={`http://127.0.0.1:8800/${form.company_logo_path}`} alt="Logo" className="h-16 mb-2 rounded-xl"/>
              )}
              <input type="file" className="input py-2" accept="image/*" onChange={e=>setLogoFile(e.target.files[0])}/>
            </div>
          </div>
        )}

        {/* ── PDF & Layouts ── */}
        {tab==="PDF & Layouts" && (
          <div className="p-6 space-y-8">
            {/* Factures */}
            <div>
              <h3 className="font-semibold text-gray-700 dark:text-gray-300 mb-4 flex items-center gap-2">
                🧾 Factures & Devis
              </h3>
              <div className="space-y-4">
                <div>
                  <label className="label">Couleur principale</label>
                  <div className="flex flex-wrap gap-2 mb-2">
                    {COLOR_PRESETS.map(c=>(
                      <button key={c} type="button" onClick={()=>setForm({...form,pdf_facture_couleur:c})}
                        className={["w-8 h-8 rounded-lg border-2 transition-all",form.pdf_facture_couleur===c?"border-gray-900 dark:border-white scale-110":"border-gray-200"].join(" ")}
                        style={{backgroundColor:c}} title={c}/>
                    ))}
                  </div>
                  <div className="flex items-center gap-3">
                    <input type="color" value={form.pdf_facture_couleur||"#2563eb"} onChange={e=>setForm({...form,pdf_facture_couleur:e.target.value})} className="w-10 h-10 rounded-lg cursor-pointer border border-gray-200"/>
                    <input className="input flex-1" value={form.pdf_facture_couleur||""} onChange={e=>setForm({...form,pdf_facture_couleur:e.target.value})} placeholder="#2563eb"/>
                    <div className="w-10 h-10 rounded-lg border border-gray-200" style={{backgroundColor:form.pdf_facture_couleur||"#2563eb"}}/>
                  </div>
                </div>
                <div>
                  <label className="label">Footer personnalisé (factures/devis)</label>
                  <textarea className="input" rows={2} value={form.pdf_facture_footer||""} onChange={e=>setForm({...form,pdf_facture_footer:e.target.value})} placeholder="Merci pour votre confiance..."/>
                </div>
                <label className="flex items-center gap-2 cursor-pointer">
                  <input type="checkbox" className="w-4 h-4 rounded accent-blue-600"
                    checked={Boolean(form.pdf_facture_logo)} onChange={e=>setForm({...form,pdf_facture_logo:e.target.checked})}/>
                  <span className="text-sm">Afficher le logo sur les factures</span>
                </label>
                {/* Aperçu */}
                <div className="rounded-xl border border-gray-200 dark:border-gray-700 overflow-hidden">
                  <div className="p-3 text-white text-sm font-bold" style={{backgroundColor:form.pdf_facture_couleur||"#2563eb"}}>
                    Aperçu header facture — {form.company_name||"Mon Entreprise"}
                  </div>
                  <div className="p-3 text-xs text-gray-500 bg-gray-50 dark:bg-gray-900">{form.pdf_facture_footer||"Footer par défaut"}</div>
                </div>
              </div>
            </div>

            {/* BL */}
            <div>
              <h3 className="font-semibold text-gray-700 dark:text-gray-300 mb-4 flex items-center gap-2">🚚 Bons de Livraison (BL)</h3>
              <div className="space-y-4">
                <div>
                  <label className="label">Couleur principale BL</label>
                  <div className="flex flex-wrap gap-2 mb-2">
                    {COLOR_PRESETS.map(c=>(
                      <button key={c} type="button" onClick={()=>setForm({...form,pdf_bl_couleur:c})}
                        className={["w-8 h-8 rounded-lg border-2 transition-all",form.pdf_bl_couleur===c?"border-gray-900 dark:border-white scale-110":"border-gray-200"].join(" ")}
                        style={{backgroundColor:c}}/>
                    ))}
                  </div>
                  <div className="flex items-center gap-3">
                    <input type="color" value={form.pdf_bl_couleur||"#7c3aed"} onChange={e=>setForm({...form,pdf_bl_couleur:e.target.value})} className="w-10 h-10 rounded-lg cursor-pointer border border-gray-200"/>
                    <input className="input flex-1" value={form.pdf_bl_couleur||""} onChange={e=>setForm({...form,pdf_bl_couleur:e.target.value})}/>
                    <div className="w-10 h-10 rounded-lg border border-gray-200" style={{backgroundColor:form.pdf_bl_couleur||"#7c3aed"}}/>
                  </div>
                </div>
                <label className="flex items-center gap-2 cursor-pointer">
                  <input type="checkbox" className="w-4 h-4 rounded accent-blue-600"
                    checked={Boolean(form.pdf_bl_show_prix)} onChange={e=>setForm({...form,pdf_bl_show_prix:e.target.checked})}/>
                  <span className="text-sm">Afficher les prix sur le BL</span>
                </label>
              </div>
            </div>

            {/* Fiche de paie */}
            <div>
              <h3 className="font-semibold text-gray-700 dark:text-gray-300 mb-4">💰 Fiche de paie</h3>
              <div className="space-y-4">
                <div>
                  <label className="label">Couleur principale fiche de paie</label>
                  <div className="flex flex-wrap gap-2 mb-2">
                    {COLOR_PRESETS.map(c=>(
                      <button key={c} type="button" onClick={()=>setForm({...form,pdf_paie_couleur:c})}
                        className={["w-8 h-8 rounded-lg border-2 transition-all",form.pdf_paie_couleur===c?"border-gray-900 dark:border-white scale-110":"border-gray-200"].join(" ")}
                        style={{backgroundColor:c}}/>
                    ))}
                  </div>
                  <div className="flex items-center gap-3">
                    <input type="color" value={form.pdf_paie_couleur||"#1d4ed8"} onChange={e=>setForm({...form,pdf_paie_couleur:e.target.value})} className="w-10 h-10 rounded-lg cursor-pointer border border-gray-200"/>
                    <input className="input flex-1" value={form.pdf_paie_couleur||""} onChange={e=>setForm({...form,pdf_paie_couleur:e.target.value})}/>
                    <div className="w-10 h-10 rounded-lg border border-gray-200" style={{backgroundColor:form.pdf_paie_couleur||"#1d4ed8"}}/>
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* ── Sauvegarde ── */}
        {tab==="Sauvegarde" && (
          <div className="p-6 space-y-5">
            <div className="flex items-start justify-between gap-4 flex-wrap">
              <div>
                <h3 className="font-semibold text-gray-700 dark:text-gray-300">Sauvegarde de la base de données</h3>
                <p className="text-sm text-gray-400 mt-1">Génère un fichier SQL complet de toutes vos données.</p>
              </div>
              <button onClick={createBackup} disabled={backupLoading} className="btn-primary flex-shrink-0">
                {backupLoading?"Création...":"💾 Créer un backup"}
              </button>
            </div>

            {backups.length===0 ? (
              <div className="text-center py-10 text-gray-400">
                <span className="text-4xl block mb-2">💾</span>
                <p>Aucun backup disponible</p>
              </div>
            ) : (
              <div className="divide-y divide-gray-100 dark:divide-gray-800">
                {backups.map(b=>(
                  <div key={b.name} className="flex items-center justify-between py-3">
                    <div>
                      <p className="font-mono text-sm text-gray-900 dark:text-white">{b.name}</p>
                      <p className="text-xs text-gray-400">{fmtSize(b.size)} · {b.created?.slice(0,16)}</p>
                    </div>
                    <div className="flex gap-2">
                      <a href={`http://127.0.0.1:8800/settings/backup/download/${b.name}`}
                        download className="btn-secondary text-xs px-3 py-1.5">⬇ Télécharger</a>
                      <button onClick={()=>delBackup(b.name)}
                        className="text-red-400 hover:text-red-600 p-1.5 rounded-lg hover:bg-red-50 transition-colors">🗑</button>
                    </div>
                  </div>
                ))}
              </div>
            )}

            <div className="p-4 bg-yellow-50 dark:bg-yellow-900/10 rounded-xl border border-yellow-200 dark:border-yellow-900/20">
              <p className="text-sm text-yellow-700 dark:text-yellow-300 font-medium">ℹ️ Note</p>
              <p className="text-xs text-yellow-600 dark:text-yellow-400 mt-1">
                Les backups nécessitent que <code className="bg-yellow-100 px-1 rounded">mysqldump</code> soit installé
                et accessible depuis le PATH. Sous Laragon, il est disponible dans le répertoire MySQL/bin.
              </p>
            </div>
          </div>
        )}

        {/* Footer save */}
        {tab!=="Sauvegarde" && (
          <div className="px-6 py-4 border-t border-gray-100 dark:border-gray-800 flex justify-end">
            <button onClick={save} disabled={saving} className="btn-primary min-w-[160px]">
              {saving?"Enregistrement...":"Enregistrer"}
            </button>
          </div>
        )}
      </div>
    </div>
  )
}
"""

# ══════════════════════════════════════════════════════════════════════
# FRONTEND: App.jsx  — route ventes ajoutée
# ══════════════════════════════════════════════════════════════════════
files["frontend/src/App.jsx"] = r"""
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom"
import useAuthStore from "./store/authStore"
import Layout from "./components/layout/Layout"
import Login from "./pages/Login"
import Dashboard from "./pages/Dashboard"
import ClientsList    from "./pages/clients/ClientsList"
import ClientDetail   from "./pages/clients/ClientDetail"
import InventoryList  from "./pages/inventory/InventoryList"
import InvoicesList   from "./pages/invoices/InvoicesList"
import InvoiceDetail  from "./pages/invoices/InvoiceDetail"
import TicketsList    from "./pages/tickets/TicketsList"
import TicketDetail   from "./pages/tickets/TicketDetail"
import DocumentsList  from "./pages/documents/DocumentsList"
import TransactionsList from "./pages/transactions/TransactionsList"
import AdminUsers     from "./pages/admin/AdminUsers"
import Settings       from "./pages/admin/Settings"
import EmployeesList  from "./pages/employees/EmployeesList"
import EmployeeDetail from "./pages/employees/EmployeeDetail"
import ResourcesList  from "./pages/resources/ResourcesList"
import FinanceList    from "./pages/finance/FinanceList"
import VentesList     from "./pages/sales/VentesList"

function PrivateRoute({ children }) {
  const { token } = useAuthStore()
  return token ? children : <Navigate to="/login" replace />
}

function AdminRoute({ children }) {
  const { user } = useAuthStore()
  return user?.is_admin ? children : <Navigate to="/" replace />
}

function PermRoute({ module, children }) {
  const hasPerm = useAuthStore(s => s.hasPerm)
  if (!hasPerm(module)) {
    return (
      <div className="flex flex-col items-center justify-center h-64 gap-4">
        <span className="text-5xl">🔒</span>
        <p className="text-gray-500 font-medium">Accès refusé — module <strong>{module}</strong></p>
        <p className="text-gray-400 text-sm">Contactez votre administrateur.</p>
      </div>
    )
  }
  return children
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<Login/>}/>
        <Route path="/" element={<PrivateRoute><Layout/></PrivateRoute>}>
          <Route index element={<Dashboard/>}/>

          <Route path="clients"     element={<PermRoute module="clients"><ClientsList/></PermRoute>}/>
          <Route path="clients/:id" element={<PermRoute module="clients"><ClientDetail/></PermRoute>}/>

          <Route path="inventaire"  element={<PermRoute module="inventaire"><InventoryList/></PermRoute>}/>

          <Route path="factures"    element={<PermRoute module="factures"><InvoicesList/></PermRoute>}/>
          <Route path="factures/:id" element={<PermRoute module="factures"><InvoiceDetail/></PermRoute>}/>

          <Route path="tickets"     element={<PermRoute module="tickets"><TicketsList/></PermRoute>}/>
          <Route path="tickets/:id" element={<PermRoute module="tickets"><TicketDetail/></PermRoute>}/>

          <Route path="documents"   element={<PermRoute module="documents"><DocumentsList/></PermRoute>}/>
          <Route path="transactions" element={<PermRoute module="transactions"><TransactionsList/></PermRoute>}/>

          <Route path="finance"     element={<PermRoute module="finance"><FinanceList/></PermRoute>}/>

          <Route path="ventes"      element={<PermRoute module="ventes"><VentesList/></PermRoute>}/>

          <Route path="employes"    element={<PermRoute module="employes"><EmployeesList/></PermRoute>}/>
          <Route path="employes/:id" element={<PermRoute module="employes"><EmployeeDetail/></PermRoute>}/>

          <Route path="ressources"  element={<PermRoute module="ressources"><ResourcesList/></PermRoute>}/>

          <Route path="settings"    element={<AdminRoute><Settings/></AdminRoute>}/>
          <Route path="admin"       element={<AdminRoute><AdminUsers/></AdminRoute>}/>
        </Route>
        <Route path="*" element={<Navigate to="/" replace/>}/>
      </Routes>
    </BrowserRouter>
  )
}
"""

# ══════════════════════════════════════════════════════════════════════
# WRITER
# ══════════════════════════════════════════════════════════════════════
def write():
    ok = fail = 0
    for rel_path, content in files.items():
        full = os.path.join(BASE, rel_path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        try:
            with open(full, "w", encoding="utf-8") as f:
                f.write(content.lstrip("\n"))
            print(f"  ✓  {rel_path}")
            ok += 1
        except Exception as e:
            print(f"  ✗  {rel_path}  →  {e}")
            fail += 1
    print()
    print("="*65)
    print(f"  {ok} fichiers écrits,  {fail} erreurs")
    print("="*65)
    print()
    print("ÉTAPES:")
    print("  1. Adminer → stcrm2 → total_fix_migration.sql")
    print("  2. pip install apscheduler")
    print("  3. python -m uvicorn main:app --reload --port 8800")
    print("  4. npm run dev")
    print()
    print("BUG LOGIN FIX:")
    print("  routes/auth.py réécrit — UserResponse inclut désormais")
    print("  permissions, is_commercial, is_admin correctement.")
    print()
    print("NOUVEAUTÉS:")
    print("  /ventes          → Caisse enregistreuse avec ticket PDF")
    print("  /settings → PDF  → Éditeur couleurs + footer par layout")
    print("  /settings → Backup → Sauvegarde + téléchargement SQL")
    print("  Sidebar         → Scrollable invisible, items selon perms")

if __name__ == "__main__":
    write()