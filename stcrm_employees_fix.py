"""
STCRM v7.4 — MODULE EMPLOYÉS
Fichier unique, tout inclus:
  - SQL migration (4 nouvelles tables)
  - Backend: models/employee.py, routes/employee.py, main.py mis à jour
  - Frontend: Sidebar mis à jour, EmployeesList.jsx, EmployeeDetail.jsx

Exécuter depuis: C:\server\stcrcm_v7.4\
> python stcrm_employees_fix.py
"""
import os

BASE  = os.path.dirname(os.path.abspath(__file__))
BACK  = os.path.join(BASE, "backend")
FRONT = os.path.join(BASE, "frontend", "src")

files = {}

# ════════════════════════════════════════════════════════════════════════
# SQL MIGRATION
# ════════════════════════════════════════════════════════════════════════
files["employees_migration.sql"] = r"""
-- ============================================================
-- STCRM v7.4 - Migration Module Employés
-- Coller dans Adminer > stcrm2 > Commande SQL
-- ============================================================
USE stcrm2;

-- TABLE: employees
CREATE TABLE IF NOT EXISTS employees (
  id                INT AUTO_INCREMENT PRIMARY KEY,
  user_id           INT NULL,
  matricule         VARCHAR(50) NULL,
  nom               VARCHAR(100) NOT NULL,
  prenom            VARCHAR(100) NOT NULL,
  date_naissance    DATE NULL,
  cin               VARCHAR(50) NULL,
  cin_expiry        DATE NULL,
  photo_path        VARCHAR(500) NULL,
  poste             VARCHAR(150) NULL,
  departement       VARCHAR(100) NULL,
  date_embauche     DATE NULL,
  type_contrat      ENUM('cdi','cdd','stage','freelance','autre') DEFAULT 'cdi',
  statut            ENUM('actif','inactif','conge','suspendu') DEFAULT 'actif',
  telephone         VARCHAR(30) NULL,
  email             VARCHAR(150) NULL,
  adresse           TEXT NULL,
  contact_urgence   VARCHAR(200) NULL,
  tel_urgence       VARCHAR(30) NULL,
  notes             TEXT NULL,
  created_at        DATETIME DEFAULT CURRENT_TIMESTAMP,
  updated_at        DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
);

-- TABLE: employee_salaries
CREATE TABLE IF NOT EXISTS employee_salaries (
  id            INT AUTO_INCREMENT PRIMARY KEY,
  employee_id   INT NOT NULL,
  montant_base  DECIMAL(10,3) NOT NULL,
  bonus         DECIMAL(10,3) DEFAULT 0,
  deductions    DECIMAL(10,3) DEFAULT 0,
  net           DECIMAL(10,3) GENERATED ALWAYS AS (montant_base + bonus - deductions) STORED,
  mois          DATE NOT NULL COMMENT 'Premier jour du mois concerné',
  notes         TEXT NULL,
  created_at    DATETIME DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE CASCADE
);

-- TABLE: employee_documents
CREATE TABLE IF NOT EXISTS employee_documents (
  id            INT AUTO_INCREMENT PRIMARY KEY,
  employee_id   INT NOT NULL,
  type          ENUM('cin','permis','contrat','certificat','diplome','assurance','autre') DEFAULT 'autre',
  nom           VARCHAR(200) NOT NULL,
  fichier_path  VARCHAR(500) NOT NULL,
  fichier_nom   VARCHAR(200) NOT NULL,
  date_expiry   DATE NULL,
  notes         TEXT NULL,
  created_at    DATETIME DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE CASCADE
);

-- TABLE: resources (véhicules, équipements)
CREATE TABLE IF NOT EXISTS resources (
  id              INT AUTO_INCREMENT PRIMARY KEY,
  type            ENUM('vehicule','equipement','autre') NOT NULL DEFAULT 'equipement',
  nom             VARCHAR(200) NOT NULL,
  description     TEXT NULL,
  numero_serie    VARCHAR(100) NULL,
  immatriculation VARCHAR(50)  NULL,
  marque          VARCHAR(100) NULL,
  modele          VARCHAR(100) NULL,
  annee           INT          NULL,
  statut          ENUM('disponible','assigne','maintenance','hors_service') DEFAULT 'disponible',
  notes           TEXT NULL,
  created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
  updated_at      DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- TABLE: resource_assignments
CREATE TABLE IF NOT EXISTS resource_assignments (
  id            INT AUTO_INCREMENT PRIMARY KEY,
  resource_id   INT NOT NULL,
  employee_id   INT NOT NULL,
  date_debut    DATE NOT NULL,
  date_fin      DATE NULL,
  notes         TEXT NULL,
  created_at    DATETIME DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (resource_id)  REFERENCES resources(id)  ON DELETE CASCADE,
  FOREIGN KEY (employee_id)  REFERENCES employees(id)  ON DELETE CASCADE
);

SELECT 'Migration Employés OK — 4 tables créées' AS status;
"""

# ════════════════════════════════════════════════════════════════════════
# BACKEND: models/employee.py
# ════════════════════════════════════════════════════════════════════════
files["backend/app/models/employee.py"] = '''
from sqlalchemy import Column, Integer, String, Text, Date, DateTime, Enum, ForeignKey, Numeric
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
import enum

class ContratType(str, enum.Enum):
    cdi       = "cdi"
    cdd       = "cdd"
    stage     = "stage"
    freelance = "freelance"
    autre     = "autre"

class EmployeeStatut(str, enum.Enum):
    actif     = "actif"
    inactif   = "inactif"
    conge     = "conge"
    suspendu  = "suspendu"

class DocType(str, enum.Enum):
    cin        = "cin"
    permis     = "permis"
    contrat    = "contrat"
    certificat = "certificat"
    diplome    = "diplome"
    assurance  = "assurance"
    autre      = "autre"

class ResourceType(str, enum.Enum):
    vehicule   = "vehicule"
    equipement = "equipement"
    autre      = "autre"

class ResourceStatut(str, enum.Enum):
    disponible   = "disponible"
    assigne      = "assigne"
    maintenance  = "maintenance"
    hors_service = "hors_service"


class Employee(Base):
    __tablename__ = "employees"
    id              = Column(Integer, primary_key=True, index=True)
    user_id         = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    matricule       = Column(String(50), nullable=True)
    nom             = Column(String(100), nullable=False)
    prenom          = Column(String(100), nullable=False)
    date_naissance  = Column(Date, nullable=True)
    cin             = Column(String(50), nullable=True)
    cin_expiry      = Column(Date, nullable=True)
    photo_path      = Column(String(500), nullable=True)
    poste           = Column(String(150), nullable=True)
    departement     = Column(String(100), nullable=True)
    date_embauche   = Column(Date, nullable=True)
    type_contrat    = Column(Enum(ContratType), default=ContratType.cdi, nullable=True)
    statut          = Column(Enum(EmployeeStatut), default=EmployeeStatut.actif, nullable=True)
    telephone       = Column(String(30), nullable=True)
    email           = Column(String(150), nullable=True)
    adresse         = Column(Text, nullable=True)
    contact_urgence = Column(String(200), nullable=True)
    tel_urgence     = Column(String(30), nullable=True)
    notes           = Column(Text, nullable=True)
    created_at      = Column(DateTime(timezone=True), server_default=func.now())
    updated_at      = Column(DateTime(timezone=True), onupdate=func.now())

    user         = relationship("User", foreign_keys=[user_id])
    salaires     = relationship("EmployeeSalary",   back_populates="employee", cascade="all, delete-orphan", order_by="EmployeeSalary.mois.desc()")
    documents    = relationship("EmployeeDocument", back_populates="employee", cascade="all, delete-orphan")
    assignments  = relationship("ResourceAssignment", back_populates="employee", cascade="all, delete-orphan")


class EmployeeSalary(Base):
    __tablename__ = "employee_salaries"
    id           = Column(Integer, primary_key=True, index=True)
    employee_id  = Column(Integer, ForeignKey("employees.id", ondelete="CASCADE"), nullable=False)
    montant_base = Column(Numeric(10, 3), nullable=False)
    bonus        = Column(Numeric(10, 3), default=0)
    deductions   = Column(Numeric(10, 3), default=0)
    mois         = Column(Date, nullable=False)
    notes        = Column(Text, nullable=True)
    created_at   = Column(DateTime(timezone=True), server_default=func.now())
    employee     = relationship("Employee", back_populates="salaires")


class EmployeeDocument(Base):
    __tablename__ = "employee_documents"
    id           = Column(Integer, primary_key=True, index=True)
    employee_id  = Column(Integer, ForeignKey("employees.id", ondelete="CASCADE"), nullable=False)
    type         = Column(Enum(DocType), default=DocType.autre, nullable=False)
    nom          = Column(String(200), nullable=False)
    fichier_path = Column(String(500), nullable=False)
    fichier_nom  = Column(String(200), nullable=False)
    date_expiry  = Column(Date, nullable=True)
    notes        = Column(Text, nullable=True)
    created_at   = Column(DateTime(timezone=True), server_default=func.now())
    employee     = relationship("Employee", back_populates="documents")


class Resource(Base):
    __tablename__ = "resources"
    id              = Column(Integer, primary_key=True, index=True)
    type            = Column(Enum(ResourceType), default=ResourceType.equipement, nullable=False)
    nom             = Column(String(200), nullable=False)
    description     = Column(Text, nullable=True)
    numero_serie    = Column(String(100), nullable=True)
    immatriculation = Column(String(50), nullable=True)
    marque          = Column(String(100), nullable=True)
    modele          = Column(String(100), nullable=True)
    annee           = Column(Integer, nullable=True)
    statut          = Column(Enum(ResourceStatut), default=ResourceStatut.disponible, nullable=False)
    notes           = Column(Text, nullable=True)
    created_at      = Column(DateTime(timezone=True), server_default=func.now())
    updated_at      = Column(DateTime(timezone=True), onupdate=func.now())
    assignments     = relationship("ResourceAssignment", back_populates="resource", cascade="all, delete-orphan")


class ResourceAssignment(Base):
    __tablename__ = "resource_assignments"
    id          = Column(Integer, primary_key=True, index=True)
    resource_id = Column(Integer, ForeignKey("resources.id", ondelete="CASCADE"), nullable=False)
    employee_id = Column(Integer, ForeignKey("employees.id", ondelete="CASCADE"), nullable=False)
    date_debut  = Column(Date, nullable=False)
    date_fin    = Column(Date, nullable=True)
    notes       = Column(Text, nullable=True)
    created_at  = Column(DateTime(timezone=True), server_default=func.now())
    resource    = relationship("Resource",  back_populates="assignments")
    employee    = relationship("Employee",  back_populates="assignments")
'''

# ════════════════════════════════════════════════════════════════════════
# BACKEND: routes/employee.py
# ════════════════════════════════════════════════════════════════════════
files["backend/app/routes/employee.py"] = r'''
import os, uuid
from datetime import date
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, Form
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.database import get_db
from app.models.employee import (
    Employee, EmployeeSalary, EmployeeDocument, Resource, ResourceAssignment,
    ContratType, EmployeeStatut, DocType, ResourceType, ResourceStatut
)
from app.models.user import User
from app.models.transaction import Transaction
from app.utils.auth import get_current_user, get_current_admin

router = APIRouter(prefix="/employes", tags=["Employés"])

UPLOAD_EMP = os.path.join("uploads", "employes")
ALLOWED    = ["application/pdf","image/jpeg","image/png","image/jpg",
               "application/msword",
               "application/vnd.openxmlformats-officedocument.wordprocessingml.document"]

# ── helpers ──────────────────────────────────────────────────────────────
def _s(v): return str(v) if v is not None else None
def _f(v): return float(v) if v is not None else None

def _emp_out(e: Employee, db: Session):
    # salaire courant = dernière ligne
    sal = e.salaires[0] if e.salaires else None
    # ressources actives (date_fin is null ou future)
    active_res = [
        a for a in e.assignments
        if a.date_fin is None or a.date_fin >= date.today()
    ]
    linked_user = None
    if e.user:
        linked_user = {"id": e.user.id, "full_name": e.user.full_name, "email": e.user.email,
                       "is_admin": bool(e.user.is_admin), "is_commercial": bool(e.user.is_commercial)}
    return {
        "id": e.id, "matricule": e.matricule,
        "nom": e.nom, "prenom": e.prenom,
        "date_naissance": _s(e.date_naissance), "cin": e.cin, "cin_expiry": _s(e.cin_expiry),
        "photo_path": e.photo_path, "poste": e.poste, "departement": e.departement,
        "date_embauche": _s(e.date_embauche),
        "type_contrat": _s(e.type_contrat.value if hasattr(e.type_contrat,"value") else e.type_contrat),
        "statut": _s(e.statut.value if hasattr(e.statut,"value") else e.statut),
        "telephone": e.telephone, "email": e.email, "adresse": e.adresse,
        "contact_urgence": e.contact_urgence, "tel_urgence": e.tel_urgence,
        "notes": e.notes, "user_id": e.user_id, "linked_user": linked_user,
        "created_at": _s(e.created_at),
        "salaire_actuel": {
            "id": sal.id, "montant_base": _f(sal.montant_base),
            "bonus": _f(sal.bonus), "deductions": _f(sal.deductions),
            "net": _f(sal.montant_base) + _f(sal.bonus) - _f(sal.deductions),
            "mois": _s(sal.mois)
        } if sal else None,
        "nb_documents": len(e.documents),
        "nb_ressources_actives": len(active_res),
    }

def _sal_out(s): return {
    "id": s.id, "employee_id": s.employee_id,
    "montant_base": _f(s.montant_base), "bonus": _f(s.bonus),
    "deductions": _f(s.deductions),
    "net": (_f(s.montant_base) or 0) + (_f(s.bonus) or 0) - (_f(s.deductions) or 0),
    "mois": _s(s.mois), "notes": s.notes, "created_at": _s(s.created_at)
}

def _doc_out(d): return {
    "id": d.id, "employee_id": d.employee_id,
    "type": _s(d.type.value if hasattr(d.type,"value") else d.type),
    "nom": d.nom, "fichier_path": d.fichier_path, "fichier_nom": d.fichier_nom,
    "date_expiry": _s(d.date_expiry), "notes": d.notes, "created_at": _s(d.created_at)
}

def _res_out(r, db: Session):
    active = db.query(ResourceAssignment).filter(
        ResourceAssignment.resource_id == r.id,
        ResourceAssignment.date_fin == None
    ).first()
    emp = None
    if active:
        e = db.query(Employee).filter(Employee.id == active.employee_id).first()
        if e: emp = {"id": e.id, "nom": e.nom, "prenom": e.prenom, "poste": e.poste,
                     "assignment_id": active.id, "date_debut": _s(active.date_debut)}
    return {
        "id": r.id,
        "type": _s(r.type.value if hasattr(r.type,"value") else r.type),
        "nom": r.nom, "description": r.description, "numero_serie": r.numero_serie,
        "immatriculation": r.immatriculation, "marque": r.marque,
        "modele": r.modele, "annee": r.annee,
        "statut": _s(r.statut.value if hasattr(r.statut,"value") else r.statut),
        "notes": r.notes, "created_at": _s(r.created_at),
        "assigned_to": emp
    }

def _asgn_out(a): return {
    "id": a.id, "resource_id": a.resource_id, "employee_id": a.employee_id,
    "date_debut": _s(a.date_debut), "date_fin": _s(a.date_fin),
    "notes": a.notes, "created_at": _s(a.created_at)
}

def _gen_matricule(db):
    y = date.today().year
    c = db.query(Employee).filter(Employee.matricule.like(f"EMP-{y}-%")).count()
    return f"EMP-{y}-{str(c+1).zfill(4)}"

# ════════════════════════════════════════════════════════════════════════
# SCHEMAS
# ════════════════════════════════════════════════════════════════════════
class EmployeeCreate(BaseModel):
    nom: str; prenom: str
    user_id: Optional[int]       = None
    matricule: Optional[str]     = None
    date_naissance: Optional[date] = None
    cin: Optional[str]           = None
    cin_expiry: Optional[date]   = None
    poste: Optional[str]         = None
    departement: Optional[str]   = None
    date_embauche: Optional[date] = None
    type_contrat: Optional[str]  = "cdi"
    telephone: Optional[str]     = None
    email: Optional[str]         = None
    adresse: Optional[str]       = None
    contact_urgence: Optional[str] = None
    tel_urgence: Optional[str]   = None
    notes: Optional[str]         = None

class EmployeeUpdate(BaseModel):
    nom: Optional[str]           = None
    prenom: Optional[str]        = None
    user_id: Optional[int]       = None
    matricule: Optional[str]     = None
    date_naissance: Optional[date] = None
    cin: Optional[str]           = None
    cin_expiry: Optional[date]   = None
    poste: Optional[str]         = None
    departement: Optional[str]   = None
    date_embauche: Optional[date] = None
    type_contrat: Optional[str]  = None
    statut: Optional[str]        = None
    telephone: Optional[str]     = None
    email: Optional[str]         = None
    adresse: Optional[str]       = None
    contact_urgence: Optional[str] = None
    tel_urgence: Optional[str]   = None
    notes: Optional[str]         = None

class SalaryCreate(BaseModel):
    montant_base: float
    bonus: Optional[float]      = 0
    deductions: Optional[float] = 0
    mois: date
    notes: Optional[str]        = None

class ResourceCreate(BaseModel):
    type: str = "equipement"
    nom: str
    description: Optional[str]     = None
    numero_serie: Optional[str]    = None
    immatriculation: Optional[str] = None
    marque: Optional[str]          = None
    modele: Optional[str]          = None
    annee: Optional[int]           = None
    notes: Optional[str]           = None

class ResourceUpdate(ResourceCreate):
    nom: Optional[str] = None
    statut: Optional[str] = None

class AssignBody(BaseModel):
    employee_id: int
    date_debut: date
    date_fin: Optional[date] = None
    notes: Optional[str]     = None

# ════════════════════════════════════════════════════════════════════════
# EMPLOYEES — CRUD
# ════════════════════════════════════════════════════════════════════════
@router.get("/")
def list_employees(
    page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
    search: Optional[str] = Query(None),
    statut: Optional[str] = Query(None),
    departement: Optional[str] = Query(None),
    db: Session = Depends(get_db), u: User = Depends(get_current_user)
):
    q = db.query(Employee)
    if search:
        q = q.filter(
            Employee.nom.ilike(f"%{search}%") |
            Employee.prenom.ilike(f"%{search}%") |
            Employee.matricule.ilike(f"%{search}%") |
            Employee.poste.ilike(f"%{search}%") |
            Employee.cin.ilike(f"%{search}%")
        )
    if statut:     q = q.filter(Employee.statut == statut)
    if departement: q = q.filter(Employee.departement.ilike(f"%{departement}%"))
    total = q.count()
    return {
        "total": total, "page": page, "page_size": page_size,
        "results": [_emp_out(e, db) for e in q.order_by(Employee.nom).offset((page-1)*page_size).limit(page_size).all()]
    }

@router.get("/{eid}")
def get_employee(eid: int, db: Session = Depends(get_db), u: User = Depends(get_current_user)):
    e = db.query(Employee).filter(Employee.id == eid).first()
    if not e: raise HTTPException(404, "Employé introuvable")
    return _emp_out(e, db)

@router.post("/")
def create_employee(body: EmployeeCreate, db: Session = Depends(get_db), u: User = Depends(get_current_user)):
    if not u.is_admin: raise HTTPException(403, "Admin requis")
    mat = body.matricule or _gen_matricule(db)
    e = Employee(
        matricule=mat, nom=body.nom, prenom=body.prenom, user_id=body.user_id,
        date_naissance=body.date_naissance, cin=body.cin, cin_expiry=body.cin_expiry,
        poste=body.poste, departement=body.departement, date_embauche=body.date_embauche,
        type_contrat=body.type_contrat, telephone=body.telephone, email=body.email,
        adresse=body.adresse, contact_urgence=body.contact_urgence,
        tel_urgence=body.tel_urgence, notes=body.notes, statut=EmployeeStatut.actif
    )
    db.add(e); db.commit(); db.refresh(e); return _emp_out(e, db)

@router.put("/{eid}")
def update_employee(eid: int, body: EmployeeUpdate, db: Session = Depends(get_db), u: User = Depends(get_current_user)):
    if not u.is_admin: raise HTTPException(403, "Admin requis")
    e = db.query(Employee).filter(Employee.id == eid).first()
    if not e: raise HTTPException(404, "Introuvable")
    for k, v in body.model_dump(exclude_unset=True).items():
        if hasattr(e, k): setattr(e, k, v)
    db.commit(); db.refresh(e); return _emp_out(e, db)

@router.delete("/{eid}")
def delete_employee(eid: int, db: Session = Depends(get_db), u: User = Depends(get_current_user)):
    if not u.is_admin: raise HTTPException(403, "Admin requis")
    e = db.query(Employee).filter(Employee.id == eid).first()
    if not e: raise HTTPException(404, "Introuvable")
    db.delete(e); db.commit(); return {"message": "Employé supprimé"}

# ────────────────────────────────────────────────────────────────
# PHOTO UPLOAD
# ────────────────────────────────────────────────────────────────
@router.post("/{eid}/photo")
async def upload_photo(eid: int, file: UploadFile = File(...),
                       db: Session = Depends(get_db), u: User = Depends(get_current_user)):
    if not u.is_admin: raise HTTPException(403, "Admin requis")
    e = db.query(Employee).filter(Employee.id == eid).first()
    if not e: raise HTTPException(404, "Introuvable")
    if file.content_type not in ["image/jpeg","image/png","image/jpg","image/webp"]:
        raise HTTPException(400, "Format image requis")
    d = os.path.join(UPLOAD_EMP, str(eid)); os.makedirs(d, exist_ok=True)
    ext = file.filename.rsplit(".",1)[-1] if "." in file.filename else "jpg"
    path = os.path.join(d, f"photo.{ext}")
    with open(path, "wb") as f: f.write(await file.read())
    e.photo_path = path; db.commit()
    return {"path": path}

# ════════════════════════════════════════════════════════════════════════
# SALAIRES
# ════════════════════════════════════════════════════════════════════════
@router.get("/{eid}/salaires")
def get_salaires(eid: int, db: Session = Depends(get_db), u: User = Depends(get_current_user)):
    e = db.query(Employee).filter(Employee.id == eid).first()
    if not e: raise HTTPException(404, "Introuvable")
    return [_sal_out(s) for s in e.salaires]

@router.post("/{eid}/salaires")
def add_salaire(eid: int, body: SalaryCreate, db: Session = Depends(get_db), u: User = Depends(get_current_user)):
    if not u.is_admin: raise HTTPException(403, "Admin requis")
    e = db.query(Employee).filter(Employee.id == eid).first()
    if not e: raise HTTPException(404, "Introuvable")
    s = EmployeeSalary(employee_id=eid, montant_base=body.montant_base,
                       bonus=body.bonus or 0, deductions=body.deductions or 0,
                       mois=body.mois, notes=body.notes)
    db.add(s); db.commit(); db.refresh(s); return _sal_out(s)

@router.delete("/{eid}/salaires/{sid}")
def del_salaire(eid: int, sid: int, db: Session = Depends(get_db), u: User = Depends(get_current_user)):
    if not u.is_admin: raise HTTPException(403, "Admin requis")
    s = db.query(EmployeeSalary).filter(EmployeeSalary.id == sid, EmployeeSalary.employee_id == eid).first()
    if not s: raise HTTPException(404, "Introuvable")
    db.delete(s); db.commit(); return {"message": "OK"}

# ════════════════════════════════════════════════════════════════════════
# DOCUMENTS EMPLOYÉ
# ════════════════════════════════════════════════════════════════════════
@router.get("/{eid}/documents")
def get_docs(eid: int, db: Session = Depends(get_db), u: User = Depends(get_current_user)):
    e = db.query(Employee).filter(Employee.id == eid).first()
    if not e: raise HTTPException(404, "Introuvable")
    return [_doc_out(d) for d in e.documents]

@router.post("/{eid}/documents")
async def upload_doc(
    eid: int,
    nom:  str = Form(...),
    type: str = Form("autre"),
    date_expiry: Optional[str] = Form(None),
    notes: Optional[str] = Form(None),
    fichier: UploadFile = File(...),
    db: Session = Depends(get_db), u: User = Depends(get_current_user)
):
    if not u.is_admin: raise HTTPException(403, "Admin requis")
    e = db.query(Employee).filter(Employee.id == eid).first()
    if not e: raise HTTPException(404, "Introuvable")
    if fichier.content_type not in ALLOWED: raise HTTPException(400, "Type de fichier non autorisé")
    d = os.path.join(UPLOAD_EMP, str(eid), "docs"); os.makedirs(d, exist_ok=True)
    ext = fichier.filename.rsplit(".",1)[-1] if "." in fichier.filename else "pdf"
    fname = f"{uuid.uuid4()}.{ext}"
    path  = os.path.join(d, fname)
    with open(path,"wb") as f: f.write(await fichier.read())
    exp = None
    if date_expiry and date_expiry.strip():
        try: exp = date.fromisoformat(date_expiry)
        except: pass
    doc = EmployeeDocument(employee_id=eid, type=type, nom=nom, fichier_path=path,
                           fichier_nom=fichier.filename, date_expiry=exp, notes=notes)
    db.add(doc); db.commit(); db.refresh(doc); return _doc_out(doc)

@router.get("/{eid}/documents/{did}/telecharger")
def dl_doc(eid: int, did: int, db: Session = Depends(get_db), u: User = Depends(get_current_user)):
    d = db.query(EmployeeDocument).filter(EmployeeDocument.id==did, EmployeeDocument.employee_id==eid).first()
    if not d: raise HTTPException(404, "Introuvable")
    if not os.path.exists(d.fichier_path): raise HTTPException(404, "Fichier manquant")
    return FileResponse(d.fichier_path, filename=d.fichier_nom)

@router.delete("/{eid}/documents/{did}")
def del_doc(eid: int, did: int, db: Session = Depends(get_db), u: User = Depends(get_current_user)):
    if not u.is_admin: raise HTTPException(403, "Admin requis")
    d = db.query(EmployeeDocument).filter(EmployeeDocument.id==did, EmployeeDocument.employee_id==eid).first()
    if not d: raise HTTPException(404, "Introuvable")
    if os.path.exists(d.fichier_path): os.remove(d.fichier_path)
    db.delete(d); db.commit(); return {"message": "OK"}

# ════════════════════════════════════════════════════════════════════════
# ACTIVITÉ (logs via transactions table — user_id de l'employé lié)
# ════════════════════════════════════════════════════════════════════════
@router.get("/{eid}/activite")
def get_activite(
    eid: int,
    page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db), u: User = Depends(get_current_user)
):
    e = db.query(Employee).filter(Employee.id == eid).first()
    if not e: raise HTTPException(404, "Introuvable")
    if not e.user_id:
        return {"total": 0, "page": page, "page_size": page_size,
                "results": [], "message": "Aucun compte utilisateur lié"}
    q = db.query(Transaction).filter(Transaction.user_id == e.user_id)
    total = q.count()
    rows  = q.order_by(Transaction.created_at.desc()).offset((page-1)*page_size).limit(page_size).all()
    def tout(t): return {
        "id": t.id, "type": str(t.type.value if hasattr(t.type,"value") else t.type),
        "description": t.description, "montant": t.montant,
        "reference_type": t.reference_type, "reference_id": t.reference_id,
        "client_id": t.client_id, "created_at": str(t.created_at)
    }
    return {"total": total, "page": page, "page_size": page_size, "results": [tout(t) for t in rows]}

# ════════════════════════════════════════════════════════════════════════
# RESSOURCES — CRUD
# ════════════════════════════════════════════════════════════════════════
res_router = APIRouter(prefix="/ressources", tags=["Ressources"])

@res_router.get("/")
def list_resources(
    page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
    search: Optional[str] = Query(None), type: Optional[str] = Query(None),
    statut: Optional[str] = Query(None),
    db: Session = Depends(get_db), u: User = Depends(get_current_user)
):
    q = db.query(Resource)
    if search: q = q.filter(Resource.nom.ilike(f"%{search}%") | Resource.immatriculation.ilike(f"%{search}%") | Resource.numero_serie.ilike(f"%{search}%"))
    if type:   q = q.filter(Resource.type == type)
    if statut: q = q.filter(Resource.statut == statut)
    total = q.count()
    return {"total": total, "page": page, "page_size": page_size,
            "results": [_res_out(r, db) for r in q.order_by(Resource.nom).offset((page-1)*page_size).limit(page_size).all()]}

@res_router.get("/{rid}")
def get_resource(rid: int, db: Session = Depends(get_db), u: User = Depends(get_current_user)):
    r = db.query(Resource).filter(Resource.id == rid).first()
    if not r: raise HTTPException(404, "Introuvable")
    # historique affectations
    hist = db.query(ResourceAssignment).filter(ResourceAssignment.resource_id == rid).order_by(ResourceAssignment.date_debut.desc()).all()
    out = _res_out(r, db)
    out["historique"] = []
    for a in hist:
        e = db.query(Employee).filter(Employee.id == a.employee_id).first()
        out["historique"].append({
            "id": a.id, "employee_id": a.employee_id,
            "employee_nom": f"{e.prenom} {e.nom}" if e else "?",
            "employee_poste": e.poste if e else None,
            "date_debut": _s(a.date_debut), "date_fin": _s(a.date_fin), "notes": a.notes
        })
    return out

@res_router.post("/")
def create_resource(body: ResourceCreate, db: Session = Depends(get_db), u: User = Depends(get_current_user)):
    if not u.is_admin: raise HTTPException(403, "Admin requis")
    r = Resource(**body.model_dump()); db.add(r); db.commit(); db.refresh(r)
    return _res_out(r, db)

@res_router.put("/{rid}")
def update_resource(rid: int, body: ResourceUpdate, db: Session = Depends(get_db), u: User = Depends(get_current_user)):
    if not u.is_admin: raise HTTPException(403, "Admin requis")
    r = db.query(Resource).filter(Resource.id == rid).first()
    if not r: raise HTTPException(404, "Introuvable")
    for k,v in body.model_dump(exclude_unset=True).items():
        if hasattr(r,k): setattr(r,k,v)
    db.commit(); db.refresh(r); return _res_out(r, db)

@res_router.delete("/{rid}")
def delete_resource(rid: int, db: Session = Depends(get_db), u: User = Depends(get_current_user)):
    if not u.is_admin: raise HTTPException(403, "Admin requis")
    r = db.query(Resource).filter(Resource.id == rid).first()
    if not r: raise HTTPException(404, "Introuvable")
    db.delete(r); db.commit(); return {"message": "OK"}

# ── Affectations ──────────────────────────────────────────────────────
@res_router.post("/{rid}/affecter")
def assign_resource(rid: int, body: AssignBody, db: Session = Depends(get_db), u: User = Depends(get_current_user)):
    if not u.is_admin: raise HTTPException(403, "Admin requis")
    r = db.query(Resource).filter(Resource.id == rid).first()
    if not r: raise HTTPException(404, "Ressource introuvable")
    if not db.query(Employee).filter(Employee.id == body.employee_id).first():
        raise HTTPException(404, "Employé introuvable")
    # clôturer affectation active si existante
    active = db.query(ResourceAssignment).filter(
        ResourceAssignment.resource_id == rid, ResourceAssignment.date_fin == None
    ).first()
    if active: active.date_fin = body.date_debut
    a = ResourceAssignment(resource_id=rid, employee_id=body.employee_id,
                           date_debut=body.date_debut, date_fin=body.date_fin, notes=body.notes)
    db.add(a); r.statut = ResourceStatut.assigne; db.commit(); db.refresh(a)
    return _asgn_out(a)

@res_router.post("/assignments/{aid}/retourner")
def return_resource(aid: int, db: Session = Depends(get_db), u: User = Depends(get_current_user)):
    if not u.is_admin: raise HTTPException(403, "Admin requis")
    a = db.query(ResourceAssignment).filter(ResourceAssignment.id == aid).first()
    if not a: raise HTTPException(404, "Introuvable")
    a.date_fin = date.today()
    r = db.query(Resource).filter(Resource.id == a.resource_id).first()
    if r: r.statut = ResourceStatut.disponible
    db.commit(); return {"message": "Ressource retournée", "date_fin": str(date.today())}

# ── Ressources d'un employé ───────────────────────────────────────────
@router.get("/{eid}/ressources")
def emp_resources(eid: int, db: Session = Depends(get_db), u: User = Depends(get_current_user)):
    rows = db.query(ResourceAssignment).filter(ResourceAssignment.employee_id == eid).order_by(ResourceAssignment.date_debut.desc()).all()
    result = []
    for a in rows:
        r = db.query(Resource).filter(Resource.id == a.resource_id).first()
        if r:
            result.append({
                "assignment_id": a.id, "resource_id": r.id,
                "type": _s(r.type.value if hasattr(r.type,"value") else r.type),
                "nom": r.nom, "marque": r.marque, "modele": r.modele,
                "immatriculation": r.immatriculation, "numero_serie": r.numero_serie,
                "date_debut": _s(a.date_debut), "date_fin": _s(a.date_fin),
                "actif": a.date_fin is None, "notes": a.notes
            })
    return result
'''

# ════════════════════════════════════════════════════════════════════════
# BACKEND: main.py (updated with employees + resources routers)
# ════════════════════════════════════════════════════════════════════════
files["backend/main.py"] = '''
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.config import settings
from app.database import Base, engine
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

Base.metadata.create_all(bind=engine)

app = FastAPI(title="STCRM API", version="7.4.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for d in [settings.UPLOAD_DIR, os.path.join("uploads","employes"), os.path.join("uploads","logo")]:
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

@app.get("/")
def root():
    return {"message": "STCRM API v7.4"}
'''

# ════════════════════════════════════════════════════════════════════════
# FRONTEND: Sidebar.jsx (with Employees & Resources section)
# ════════════════════════════════════════════════════════════════════════
files["frontend/src/components/layout/Sidebar.jsx"] = r"""
import { useState, useEffect } from "react"
import { NavLink, useNavigate, useLocation } from "react-router-dom"
import useAuthStore from "../../store/authStore"

const _ev = {}
export const sidebarEvents = {
  on:   (e,cb) => { if(!_ev[e])_ev[e]=[]; _ev[e].push(cb) },
  off:  (e,cb) => { if(_ev[e])_ev[e]=_ev[e].filter(f=>f!==cb) },
  emit: (e)    => { if(_ev[e])_ev[e].forEach(cb=>cb()) },
}

const NAV = [
  { section:null, items:[{ to:"/", exact:true, icon:"📊", label:"Dashboard" }] },
  { section:"Clients", items:[
    { to:"/clients", icon:"👥", label:"Clients" },
    { action:"new-client", path:"/clients", icon:"➕", label:"Nouveau client", sub:true },
  ]},
  { section:"Inventaire", items:[
    { to:"/inventaire", icon:"📦", label:"Stock & Séries" },
    { action:"new-produit", path:"/inventaire", icon:"➕", label:"Nouveau produit", sub:true },
    { action:"new-lot",     path:"/inventaire", icon:"📋", label:"Nouveau lot",     sub:true },
  ]},
  { section:"Commercial", items:[
    { to:"/factures", icon:"🧾", label:"Factures & Devis" },
    { action:"new-facture", path:"/factures", icon:"➕", label:"Nouvelle facture", sub:true },
    { action:"new-devis",   path:"/factures", icon:"📄", label:"Nouveau devis",    sub:true },
  ]},
  { section:"Support", items:[
    { to:"/tickets", icon:"🎫", label:"Tickets" },
    { action:"new-ticket", path:"/tickets", icon:"➕", label:"Nouveau ticket", sub:true },
  ]},
  { section:"RH & Ressources", items:[
    { to:"/employes",   icon:"👔", label:"Employés" },
    { to:"/ressources", icon:"🚗", label:"Ressources" },
    { action:"new-employe",   path:"/employes",   icon:"➕", label:"Nouvel employé",   sub:true },
    { action:"new-ressource", path:"/ressources", icon:"➕", label:"Nouvelle ressource", sub:true },
  ]},
  { section:"Archives", items:[
    { to:"/documents",    icon:"📁", label:"Documents" },
    { to:"/transactions", icon:"📋", label:"Transactions" },
  ]},
]
const ADMIN_NAV = [
  { to:"/settings", icon:"⚙️",  label:"Paramètres",    ac:"text-orange-600 bg-orange-50 dark:bg-orange-900/20" },
  { to:"/admin",    icon:"🛡️", label:"Administration", ac:"text-purple-600 bg-purple-50 dark:bg-purple-900/20" },
]

export default function Sidebar({ collapsed, onToggle, onClose }) {
  const { user, logout } = useAuthStore()
  const navigate  = useNavigate()
  const location  = useLocation()
  const isAdmin   = user?.is_admin

  useEffect(()=>{ localStorage.setItem("sidebar_collapsed", collapsed?"1":"0") },[collapsed])

  const go = (action, path) => { onClose?.(); navigate(path); setTimeout(()=>sidebarEvents.emit(action),220) }

  const lc = (active, sub=false) => [
    "flex items-center gap-3 rounded-xl text-sm font-medium transition-all",
    collapsed ? "justify-center px-2 py-2.5" : sub ? "px-3 py-2 ml-3" : "px-3 py-2.5",
    active
      ? "bg-blue-50 dark:bg-blue-900/20 text-blue-700 dark:text-blue-400 font-semibold shadow-sm"
      : sub
        ? "text-gray-400 dark:text-gray-500 hover:bg-gray-100 dark:hover:bg-gray-800 hover:text-gray-600"
        : "text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800 hover:text-gray-800 dark:hover:text-gray-200",
  ].join(" ")

  const bc = (sub=false) => [
    "w-full flex items-center gap-3 rounded-xl text-sm font-medium transition-all text-gray-400 dark:text-gray-500 hover:bg-gray-100 dark:hover:bg-gray-800 hover:text-gray-600 dark:hover:text-gray-300",
    collapsed?"justify-center px-2 py-2.5":sub?"px-3 py-2 ml-3":"px-3 py-2.5",
  ].join(" ")

  return (
    <div className={["flex flex-col h-full bg-white dark:bg-gray-900 border-r border-gray-200 dark:border-gray-800 transition-all duration-300 overflow-hidden",collapsed?"w-[64px]":"w-[240px]"].join(" ")}>
      {/* Logo */}
      <div className="flex items-center justify-between px-3 py-3 border-b border-gray-200 dark:border-gray-800 min-h-[56px]">
        {!collapsed && (
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 bg-gradient-to-br from-blue-600 to-blue-800 rounded-xl flex items-center justify-center text-white font-bold text-xs shadow">ST</div>
            <div><p className="font-bold text-gray-900 dark:text-white text-sm">STCRM</p><p className="text-[10px] text-gray-400">v7.4 Pro</p></div>
          </div>
        )}
        {collapsed && <div className="w-8 h-8 bg-gradient-to-br from-blue-600 to-blue-800 rounded-xl flex items-center justify-center text-white font-bold text-xs shadow mx-auto">ST</div>}
        <button onClick={onToggle} className={["flex items-center justify-center w-7 h-7 rounded-lg text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800 hover:text-gray-600 transition-colors flex-shrink-0",collapsed?"mx-auto mt-1":""].join(" ")} title={collapsed?"Agrandir":"Réduire"}>
          <svg className={`w-4 h-4 transition-transform duration-300 ${collapsed?"rotate-180":""}`} fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M11 19l-7-7 7-7m8 14l-7-7 7-7"/>
          </svg>
        </button>
      </div>

      {/* Nav */}
      <nav className="flex-1 overflow-y-auto overflow-x-hidden px-2 py-2 space-y-0.5">
        {NAV.map((group,gi)=>(
          <div key={gi}>
            {group.section && !collapsed && <p className="px-3 pt-3 pb-1 text-[10px] font-bold text-gray-400 uppercase tracking-widest">{group.section}</p>}
            {group.section && collapsed && <div className="pt-2 pb-1 border-t border-gray-100 dark:border-gray-800 mx-2 mt-1"/>}
            {group.items.map((item,ii)=>{
              if(item.to){
                const active = item.exact ? location.pathname===item.to : location.pathname.startsWith(item.to)
                return <NavLink key={ii} to={item.to} end={item.exact} onClick={onClose} className={lc(active,item.sub)} title={collapsed?item.label:undefined}><span className="text-base flex-shrink-0">{item.icon}</span>{!collapsed&&<span className="truncate">{item.label}</span>}</NavLink>
              }
              return <button key={ii} className={bc(item.sub)} onClick={()=>go(item.action,item.path)} title={collapsed?item.label:undefined}><span className="text-base flex-shrink-0">{item.icon}</span>{!collapsed&&<span className="truncate">{item.label}</span>}</button>
            })}
          </div>
        ))}
        {isAdmin&&(
          <div>
            {!collapsed&&<p className="px-3 pt-3 pb-1 text-[10px] font-bold text-gray-400 uppercase tracking-widest border-t border-gray-100 dark:border-gray-800 mt-2">Administration</p>}
            {collapsed&&<div className="pt-2 pb-1 border-t border-gray-100 dark:border-gray-800 mx-2 mt-1"/>}
            {ADMIN_NAV.map((item,i)=>{
              const active=location.pathname.startsWith(item.to)
              return <NavLink key={i} to={item.to} onClick={onClose} title={collapsed?item.label:undefined} className={["flex items-center gap-3 rounded-xl text-sm font-medium transition-all",collapsed?"justify-center px-2 py-2.5":"px-3 py-2.5",active?item.ac:"text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800"].join(" ")}><span className="text-base flex-shrink-0">{item.icon}</span>{!collapsed&&<span className="truncate">{item.label}</span>}</NavLink>
            })}
          </div>
        )}
      </nav>

      {/* User */}
      <div className="px-2 py-2.5 border-t border-gray-200 dark:border-gray-800">
        {collapsed?(
          <div className="flex flex-col items-center gap-1.5">
            <div className={`w-8 h-8 rounded-lg flex items-center justify-center text-white text-xs font-bold ${user?.is_admin?"bg-purple-600":user?.is_commercial?"bg-blue-600":"bg-gray-500"}`}>{user?.full_name?.charAt(0)?.toUpperCase()||"U"}</div>
            <button onClick={()=>{logout();onClose?.()}} title="Déconnexion" className="p-1 text-gray-400 hover:text-red-500 hover:bg-red-50 dark:hover:bg-red-900/20 rounded-lg transition-colors">
              <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1"/></svg>
            </button>
          </div>
        ):(
          <div className="flex items-center gap-2.5 px-1">
            <div className={`w-8 h-8 rounded-lg flex items-center justify-center text-white text-xs font-bold flex-shrink-0 ${user?.is_admin?"bg-purple-600":user?.is_commercial?"bg-blue-600":"bg-gray-500"}`}>{user?.full_name?.charAt(0)?.toUpperCase()||"U"}</div>
            <div className="flex-1 min-w-0">
              <p className="text-xs font-semibold text-gray-900 dark:text-white truncate">{user?.full_name}</p>
              <p className="text-[10px] text-gray-400">{user?.is_admin?"Admin":user?.is_commercial?"Commercial":"Utilisateur"}</p>
            </div>
            <button onClick={()=>{logout();onClose?.()}} title="Déconnexion" className="p-1.5 text-gray-400 hover:text-red-500 hover:bg-red-50 dark:hover:bg-red-900/20 rounded-lg transition-colors flex-shrink-0">
              <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1"/></svg>
            </button>
          </div>
        )}
      </div>
    </div>
  )
}
"""

# ════════════════════════════════════════════════════════════════════════
# FRONTEND: App.jsx (updated with employees routes)
# ════════════════════════════════════════════════════════════════════════
files["frontend/src/App.jsx"] = r"""
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom"
import useAuthStore from "./store/authStore"
import Layout from "./components/layout/Layout"
import Login from "./pages/Login"
import Dashboard from "./pages/Dashboard"
import ClientsList   from "./pages/clients/ClientsList"
import ClientDetail  from "./pages/clients/ClientDetail"
import InventoryList from "./pages/inventory/InventoryList"
import InvoicesList  from "./pages/invoices/InvoicesList"
import InvoiceDetail from "./pages/invoices/InvoiceDetail"
import TicketsList   from "./pages/tickets/TicketsList"
import TicketDetail  from "./pages/tickets/TicketDetail"
import DocumentsList from "./pages/documents/DocumentsList"
import TransactionsList from "./pages/transactions/TransactionsList"
import AdminUsers    from "./pages/admin/AdminUsers"
import Settings      from "./pages/admin/Settings"
import EmployeesList  from "./pages/employees/EmployeesList"
import EmployeeDetail from "./pages/employees/EmployeeDetail"
import ResourcesList  from "./pages/resources/ResourcesList"

function PrivateRoute({ children }) {
  const { token } = useAuthStore()
  return token ? children : <Navigate to="/login" replace />
}
function AdminRoute({ children }) {
  const { user } = useAuthStore()
  return user?.is_admin ? children : <Navigate to="/" replace />
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<Login/>}/>
        <Route path="/" element={<PrivateRoute><Layout/></PrivateRoute>}>
          <Route index element={<Dashboard/>}/>
          <Route path="clients" element={<ClientsList/>}/>
          <Route path="clients/:id" element={<ClientDetail/>}/>
          <Route path="inventaire" element={<InventoryList/>}/>
          <Route path="factures" element={<InvoicesList/>}/>
          <Route path="factures/:id" element={<InvoiceDetail/>}/>
          <Route path="tickets" element={<TicketsList/>}/>
          <Route path="tickets/:id" element={<TicketDetail/>}/>
          <Route path="documents" element={<DocumentsList/>}/>
          <Route path="transactions" element={<TransactionsList/>}/>
          <Route path="employes" element={<EmployeesList/>}/>
          <Route path="employes/:id" element={<EmployeeDetail/>}/>
          <Route path="ressources" element={<ResourcesList/>}/>
          <Route path="settings" element={<AdminRoute><Settings/></AdminRoute>}/>
          <Route path="admin"    element={<AdminRoute><AdminUsers/></AdminRoute>}/>
        </Route>
        <Route path="*" element={<Navigate to="/" replace/>}/>
      </Routes>
    </BrowserRouter>
  )
}
"""

# ════════════════════════════════════════════════════════════════════════
# FRONTEND: pages/employees/EmployeesList.jsx
# ════════════════════════════════════════════════════════════════════════
files["frontend/src/pages/employees/EmployeesList.jsx"] = r"""
import { useEffect, useState, useCallback } from "react"
import { useNavigate } from "react-router-dom"
import API from "../../api"
import SearchBar from "../../components/ui/SearchBar"
import Pagination from "../../components/ui/Pagination"
import Modal from "../../components/ui/Modal"
import { formatDate } from "../../utils/helpers"
import { sidebarEvents } from "../../components/layout/Sidebar"
import useAuthStore from "../../store/authStore"

const TODAY = new Date().toISOString().split("T")[0]
const EMPTY = {
  nom:"", prenom:"", user_id:"", matricule:"", date_naissance:"", cin:"", cin_expiry:"",
  poste:"", departement:"", date_embauche:TODAY, type_contrat:"cdi",
  telephone:"", email:"", adresse:"", contact_urgence:"", tel_urgence:"", notes:""
}
const CONTRATS = {cdi:"CDI",cdd:"CDD",stage:"Stage",freelance:"Freelance",autre:"Autre"}
const STATUTS  = {actif:"Actif",inactif:"Inactif",conge:"Congé",suspendu:"Suspendu"}
const ST_CLS   = {actif:"bg-green-100 text-green-700",inactif:"bg-gray-100 text-gray-600",conge:"bg-yellow-100 text-yellow-700",suspendu:"bg-red-100 text-red-700"}

export default function EmployeesList() {
  const nav = useNavigate()
  const { user } = useAuthStore()
  const [employees,setEmployees]=useState([])
  const [users,setUsers]=useState([])
  const [total,setTotal]=useState(0)
  const [page,setPage]=useState(1)
  const [search,setSearch]=useState("")
  const [statF,setStatF]=useState("")
  const [loading,setLoading]=useState(true)
  const [open,setOpen]=useState(false)
  const [saving,setSaving]=useState(false)
  const [form,setForm]=useState(EMPTY)

  const fetchEmployees = useCallback(async()=>{
    setLoading(true)
    try {
      const p={page,page_size:20}
      if(search) p.search=search
      if(statF)  p.statut=statF
      const {data} = await API.get("/employes/",{params:p})
      setEmployees(data.results||[]); setTotal(data.total||0)
    } finally { setLoading(false) }
  },[page,search,statF])

  useEffect(()=>{fetchEmployees()},[fetchEmployees])
  useEffect(()=>{setPage(1)},[search,statF])
  useEffect(()=>{
    API.get("/admin/users").then(({data})=>setUsers(data||[])).catch(()=>{})
  },[])

  useEffect(()=>{
    const handler = ()=>{ setForm(EMPTY); setOpen(true) }
    sidebarEvents.on("new-employe", handler)
    return ()=>sidebarEvents.off("new-employe", handler)
  },[])

  const save = async()=>{
    if(!form.nom.trim()||!form.prenom.trim()){alert("Nom et prénom requis");return}
    setSaving(true)
    try {
      const body={...form}
      if(!body.user_id) delete body.user_id
      if(!body.date_naissance) delete body.date_naissance
      if(!body.cin_expiry) delete body.cin_expiry
      if(!body.date_embauche) delete body.date_embauche
      await API.post("/employes/",body)
      setOpen(false); setForm(EMPTY); fetchEmployees()
    } catch(e){ alert(e.response?.data?.detail||"Erreur") }
    finally { setSaving(false) }
  }

  const initials = e => `${e.prenom?.charAt(0)||""}${e.nom?.charAt(0)||""}`.toUpperCase() || "?"
  const colors   = ["bg-blue-500","bg-purple-500","bg-green-500","bg-orange-500","bg-pink-500","bg-teal-500"]
  const color    = e => colors[e.id % colors.length]

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Employés</h1>
          <p className="text-gray-500 text-sm mt-0.5">{total} employé(s)</p>
        </div>
        {user?.is_admin && (
          <button onClick={()=>{setForm(EMPTY);setOpen(true)}} className="btn-primary">+ Nouvel employé</button>
        )}
      </div>

      {/* Filters */}
      <div className="flex flex-col sm:flex-row gap-3">
        <div className="flex-1"><SearchBar value={search} onChange={setSearch} placeholder="Nom, prénom, poste, CIN..."/></div>
        <select value={statF} onChange={e=>setStatF(e.target.value)} className="input w-auto min-w-[160px]">
          <option value="">Tous statuts</option>
          {Object.entries(STATUTS).map(([k,v])=><option key={k} value={k}>{v}</option>)}
        </select>
      </div>

      {/* Grid */}
      {loading ? (
        <div className="flex justify-center py-20"><div className="animate-spin rounded-full h-10 w-10 border-b-2 border-blue-600"/></div>
      ) : employees.length===0 ? (
        <div className="card py-20 text-center">
          <span className="text-5xl block mb-3">👔</span>
          <p className="text-gray-500">Aucun employé{search?" pour cette recherche":""}</p>
          {user?.is_admin && <button onClick={()=>setOpen(true)} className="btn-primary mt-4">Ajouter le premier employé</button>}
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
          {employees.map(e=>{
            const st = e.statut||"actif"
            return (
              <div key={e.id} onClick={()=>nav(`/employes/${e.id}`)}
                className="card cursor-pointer hover:shadow-md hover:-translate-y-0.5 transition-all p-5">
                {/* Avatar + statut */}
                <div className="flex items-start justify-between mb-4">
                  <div className="relative">
                    {e.photo_path ? (
                      <img src={`http://127.0.0.1:8800/${e.photo_path}`} alt=""
                        className="w-14 h-14 rounded-2xl object-cover"/>
                    ) : (
                      <div className={`w-14 h-14 rounded-2xl flex items-center justify-center text-white font-bold text-lg ${color(e)}`}>
                        {initials(e)}
                      </div>
                    )}
                  </div>
                  <span className={`text-xs px-2 py-1 rounded-lg font-medium ${ST_CLS[st]||"bg-gray-100 text-gray-600"}`}>
                    {STATUTS[st]||st}
                  </span>
                </div>
                {/* Info */}
                <h3 className="font-bold text-gray-900 dark:text-white text-base leading-tight">
                  {e.prenom} {e.nom}
                </h3>
                <p className="text-blue-600 text-sm font-medium mt-0.5">{e.poste||"—"}</p>
                {e.departement && <p className="text-gray-400 text-xs mt-0.5">{e.departement}</p>}
                {/* Meta */}
                <div className="mt-3 pt-3 border-t border-gray-100 dark:border-gray-800 space-y-1.5">
                  {e.matricule && (
                    <div className="flex items-center gap-2 text-xs text-gray-500">
                      <span>🪪</span><span className="font-mono">{e.matricule}</span>
                    </div>
                  )}
                  {e.telephone && (
                    <div className="flex items-center gap-2 text-xs text-gray-500">
                      <span>📞</span><span>{e.telephone}</span>
                    </div>
                  )}
                  {e.salaire_actuel && (
                    <div className="flex items-center gap-2 text-xs text-gray-500">
                      <span>💰</span>
                      <span className="font-semibold text-green-600">
                        {e.salaire_actuel.net?.toLocaleString("fr-TN",{minimumFractionDigits:3})} TND
                      </span>
                    </div>
                  )}
                  {e.linked_user && (
                    <div className="flex items-center gap-2 text-xs text-gray-500">
                      <span>🔗</span><span className="truncate">{e.linked_user.full_name}</span>
                    </div>
                  )}
                </div>
                {/* Badges bottom */}
                <div className="flex gap-2 mt-3 pt-3 border-t border-gray-100 dark:border-gray-800">
                  <span className="text-xs bg-gray-100 dark:bg-gray-800 text-gray-600 dark:text-gray-300 px-2 py-1 rounded-lg">
                    {CONTRATS[e.type_contrat]||e.type_contrat||"CDI"}
                  </span>
                  {e.nb_documents>0 && (
                    <span className="text-xs bg-blue-50 dark:bg-blue-900/20 text-blue-600 px-2 py-1 rounded-lg">
                      📎 {e.nb_documents}
                    </span>
                  )}
                  {e.nb_ressources_actives>0 && (
                    <span className="text-xs bg-orange-50 dark:bg-orange-900/20 text-orange-600 px-2 py-1 rounded-lg">
                      🚗 {e.nb_ressources_actives}
                    </span>
                  )}
                </div>
              </div>
            )
          })}
        </div>
      )}

      {/* Pagination */}
      {total>20 && (
        <div className="flex justify-center">
          <Pagination page={page} pageSize={20} total={total} onPageChange={setPage}/>
        </div>
      )}

      {/* Modal Création */}
      <Modal isOpen={open} onClose={()=>setOpen(false)} title="Nouvel employé" size="xl">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          {[
            ["Prénom *","prenom","text"],["Nom *","nom","text"],
            ["Poste","poste","text"],["Département","departement","text"],
            ["Date de naissance","date_naissance","date"],["CIN","cin","text"],
            ["Expiry CIN","cin_expiry","date"],["Date d'embauche","date_embauche","date"],
            ["Téléphone","telephone","text"],["Email","email","email"],
          ].map(([label,field,type])=>(
            <div key={field}>
              <label className="label">{label}</label>
              <input className="input" type={type} value={form[field]||""}
                onChange={e=>setForm({...form,[field]:e.target.value})}/>
            </div>
          ))}
          <div>
            <label className="label">Type de contrat</label>
            <select className="input" value={form.type_contrat} onChange={e=>setForm({...form,type_contrat:e.target.value})}>
              {Object.entries(CONTRATS).map(([k,v])=><option key={k} value={k}>{v}</option>)}
            </select>
          </div>
          <div>
            <label className="label">Compte utilisateur lié</label>
            <select className="input" value={form.user_id} onChange={e=>setForm({...form,user_id:e.target.value})}>
              <option value="">— Aucun —</option>
              {users.map(u=><option key={u.id} value={u.id}>{u.full_name} ({u.email})</option>)}
            </select>
          </div>
          <div className="sm:col-span-2">
            <label className="label">Adresse</label>
            <input className="input" value={form.adresse||""} onChange={e=>setForm({...form,adresse:e.target.value})}/>
          </div>
          <div>
            <label className="label">Contact urgence</label>
            <input className="input" value={form.contact_urgence||""} onChange={e=>setForm({...form,contact_urgence:e.target.value})}/>
          </div>
          <div>
            <label className="label">Tél urgence</label>
            <input className="input" value={form.tel_urgence||""} onChange={e=>setForm({...form,tel_urgence:e.target.value})}/>
          </div>
          <div className="sm:col-span-2">
            <label className="label">Notes</label>
            <textarea className="input" rows={2} value={form.notes||""} onChange={e=>setForm({...form,notes:e.target.value})}/>
          </div>
        </div>
        <div className="flex justify-end gap-3 mt-5 pt-4 border-t border-gray-100 dark:border-gray-800">
          <button onClick={()=>setOpen(false)} className="btn-secondary">Annuler</button>
          <button onClick={save} disabled={saving||!form.nom.trim()||!form.prenom.trim()} className="btn-primary min-w-[160px]">
            {saving?"Enregistrement...":"Créer l'employé"}
          </button>
        </div>
      </Modal>
    </div>
  )
}
"""

# ════════════════════════════════════════════════════════════════════════
# FRONTEND: pages/employees/EmployeeDetail.jsx
# ════════════════════════════════════════════════════════════════════════
files["frontend/src/pages/employees/EmployeeDetail.jsx"] = r"""
import { useEffect, useState, useCallback } from "react"
import { useParams, useNavigate } from "react-router-dom"
import API from "../../api"
import Modal from "../../components/ui/Modal"
import { formatDate, formatDateTime } from "../../utils/helpers"
import useAuthStore from "../../store/authStore"

const TABS = ["Informations","Salaires","Documents","Ressources","Activité"]
const CONTRATS = {cdi:"CDI",cdd:"CDD",stage:"Stage",freelance:"Freelance",autre:"Autre"}
const STATUTS  = {actif:"Actif",inactif:"Inactif",conge:"Congé",suspendu:"Suspendu"}
const ST_CLS   = {actif:"bg-green-100 text-green-700",inactif:"bg-gray-100 text-gray-600",conge:"bg-yellow-100 text-yellow-700",suspendu:"bg-red-100 text-red-700"}
const DOC_TYPES = {cin:"CIN",permis:"Permis",contrat:"Contrat",certificat:"Certificat",diplome:"Diplôme",assurance:"Assurance",autre:"Autre"}

export default function EmployeeDetail() {
  const { id } = useParams()
  const nav = useNavigate()
  const { user: me } = useAuthStore()
  const [emp, setEmp]     = useState(null)
  const [tab, setTab]     = useState("Informations")
  const [loading, setLoading] = useState(true)

  // Sub-data
  const [salaires,  setSalaires]  = useState([])
  const [docs,      setDocs]      = useState([])
  const [resources, setResources] = useState([])
  const [activite,  setActivite]  = useState([])
  const [users,     setUsers]     = useState([])

  // Modals
  const [editOpen,   setEditOpen]   = useState(false)
  const [salOpen,    setSalOpen]    = useState(false)
  const [docOpen,    setDocOpen]    = useState(false)
  const [photoOpen,  setPhotoOpen]  = useState(false)

  // Forms
  const [editForm,  setEditForm]  = useState({})
  const [salForm,   setSalForm]   = useState({montant_base:"",bonus:"0",deductions:"0",mois:new Date().toISOString().slice(0,7)+"-01",notes:""})
  const [docForm,   setDocForm]   = useState({nom:"",type:"autre",date_expiry:"",notes:""})
  const [docFile,   setDocFile]   = useState(null)
  const [photoFile, setPhotoFile] = useState(null)
  const [saving,    setSaving]    = useState(false)

  const loadEmp = useCallback(async()=>{
    setLoading(true)
    try {
      const {data} = await API.get(`/employes/${id}`)
      setEmp(data); setEditForm(data)
    } finally { setLoading(false) }
  },[id])

  useEffect(()=>{ loadEmp() },[loadEmp])

  useEffect(()=>{
    if(tab==="Salaires")   API.get(`/employes/${id}/salaires`).then(r=>setSalaires(r.data||[])).catch(()=>{})
    if(tab==="Documents")  API.get(`/employes/${id}/documents`).then(r=>setDocs(r.data||[])).catch(()=>{})
    if(tab==="Ressources") API.get(`/employes/${id}/ressources`).then(r=>setResources(r.data||[])).catch(()=>{})
    if(tab==="Activité")   API.get(`/employes/${id}/activite`).then(r=>setActivite(r.data?.results||[])).catch(()=>{})
  },[tab,id])

  useEffect(()=>{
    if(editOpen) API.get("/admin/users").then(({data})=>setUsers(data||[])).catch(()=>{})
  },[editOpen])

  const saveEdit = async()=>{
    setSaving(true)
    try {
      const body={...editForm}
      if(!body.user_id) delete body.user_id
      if(!body.date_naissance||!body.date_naissance.trim()) delete body.date_naissance
      if(!body.cin_expiry||!body.cin_expiry.trim()) delete body.cin_expiry
      if(!body.date_embauche||!body.date_embauche.trim()) delete body.date_embauche
      await API.put(`/employes/${id}`, body)
      setEditOpen(false); loadEmp()
    } catch(e){ alert(e.response?.data?.detail||"Erreur") }
    finally { setSaving(false) }
  }

  const saveSalaire = async()=>{
    if(!salForm.montant_base||!salForm.mois){alert("Montant et mois requis");return}
    setSaving(true)
    try {
      await API.post(`/employes/${id}/salaires`,{
        montant_base:parseFloat(salForm.montant_base),
        bonus:parseFloat(salForm.bonus||0),
        deductions:parseFloat(salForm.deductions||0),
        mois:salForm.mois,notes:salForm.notes
      })
      setSalOpen(false); setSalForm({montant_base:"",bonus:"0",deductions:"0",mois:new Date().toISOString().slice(0,7)+"-01",notes:""})
      API.get(`/employes/${id}/salaires`).then(r=>setSalaires(r.data||[]))
    } catch(e){ alert(e.response?.data?.detail||"Erreur") }
    finally { setSaving(false) }
  }

  const delSalaire = async(sid)=>{
    if(!confirm("Supprimer cette fiche de salaire ?")) return
    await API.delete(`/employes/${id}/salaires/${sid}`)
    API.get(`/employes/${id}/salaires`).then(r=>setSalaires(r.data||[]))
  }

  const saveDoc = async()=>{
    if(!docForm.nom||!docFile){alert("Nom et fichier requis");return}
    setSaving(true)
    try {
      const fd = new FormData()
      fd.append("nom",docForm.nom); fd.append("type",docForm.type)
      fd.append("fichier",docFile)
      if(docForm.date_expiry) fd.append("date_expiry",docForm.date_expiry)
      if(docForm.notes)       fd.append("notes",docForm.notes)
      await API.post(`/employes/${id}/documents`,fd,{headers:{"Content-Type":"multipart/form-data"}})
      setDocOpen(false); setDocForm({nom:"",type:"autre",date_expiry:"",notes:""}); setDocFile(null)
      API.get(`/employes/${id}/documents`).then(r=>setDocs(r.data||[]))
    } catch(e){ alert(e.response?.data?.detail||"Erreur") }
    finally { setSaving(false) }
  }

  const delDoc = async(did)=>{
    if(!confirm("Supprimer ce document ?")) return
    await API.delete(`/employes/${id}/documents/${did}`)
    API.get(`/employes/${id}/documents`).then(r=>setDocs(r.data||[]))
  }

  const savePhoto = async()=>{
    if(!photoFile) return
    setSaving(true)
    try {
      const fd = new FormData(); fd.append("file",photoFile)
      await API.post(`/employes/${id}/photo`,fd,{headers:{"Content-Type":"multipart/form-data"}})
      setPhotoOpen(false); setPhotoFile(null); loadEmp()
    } catch(e){ alert(e.response?.data?.detail||"Erreur") }
    finally { setSaving(false) }
  }

  const delEmployee = async()=>{
    if(!confirm(`Supprimer l'employé ${emp?.prenom} ${emp?.nom} ? Cette action est irréversible.`)) return
    try { await API.delete(`/employes/${id}`); nav("/employes") }
    catch(e){ alert(e.response?.data?.detail||"Erreur suppression") }
  }

  if(loading) return <div className="flex justify-center py-20"><div className="animate-spin rounded-full h-10 w-10 border-b-2 border-blue-600"/></div>
  if(!emp) return <div className="card p-10 text-center"><p className="text-gray-500">Employé introuvable</p></div>

  const st  = emp.statut||"actif"
  const NET = s=>((s.montant_base||0)+(s.bonus||0)-(s.deductions||0)).toLocaleString("fr-TN",{minimumFractionDigits:3})
  const FMT = v=>v ? new Date(v).toLocaleDateString("fr-FR") : "—"
  const TRX_CLS={facture_creee:"text-blue-600",facture_annulee:"text-red-500",paiement_recu:"text-green-600",paiement_supprime:"text-orange-500",ticket_ouvert:"text-purple-600",ticket_resolu:"text-green-600",ticket_ferme:"text-gray-500",document_ajoute:"text-blue-500",serie_transferee:"text-indigo-600",serie_injectee:"text-teal-600"}
  const TRX_LBL={facture_creee:"Facture créée",facture_annulee:"Facture annulée",facture_modifiee:"Facture modifiée",paiement_recu:"Paiement reçu",paiement_supprime:"Paiement supprimé",ticket_ouvert:"Ticket ouvert",ticket_resolu:"Ticket résolu",ticket_ferme:"Ticket fermé",document_ajoute:"Document ajouté",document_supprime:"Document supprimé",serie_transferee:"Série transférée",serie_injectee:"Série injectée"}

  const colors=["bg-blue-500","bg-purple-500","bg-green-500","bg-orange-500","bg-pink-500","bg-teal-500"]
  const color=colors[emp.id%colors.length]
  const initials=`${emp.prenom?.charAt(0)||""}${emp.nom?.charAt(0)||""}`.toUpperCase()

  return (
    <div className="space-y-6">
      {/* Header card */}
      <div className="card p-6">
        <div className="flex flex-col sm:flex-row items-start sm:items-center gap-5">
          {/* Avatar / photo */}
          <div className="relative group cursor-pointer" onClick={()=>me?.is_admin&&setPhotoOpen(true)}>
            {emp.photo_path ? (
              <img src={`http://127.0.0.1:8800/${emp.photo_path}`} alt=""
                className="w-20 h-20 rounded-2xl object-cover ring-2 ring-blue-100"/>
            ) : (
              <div className={`w-20 h-20 rounded-2xl flex items-center justify-center text-white font-bold text-2xl ${color}`}>
                {initials}
              </div>
            )}
            {me?.is_admin && <div className="absolute inset-0 bg-black/30 rounded-2xl opacity-0 group-hover:opacity-100 flex items-center justify-center text-white text-xs font-medium transition-opacity">📷</div>}
          </div>

          <div className="flex-1 min-w-0">
            <div className="flex flex-wrap items-start gap-3">
              <div>
                <h1 className="text-2xl font-bold text-gray-900 dark:text-white">{emp.prenom} {emp.nom}</h1>
                <p className="text-blue-600 font-medium">{emp.poste||"—"}{emp.departement&&<span className="text-gray-400 font-normal ml-2">· {emp.departement}</span>}</p>
              </div>
              <span className={`ml-auto text-sm px-3 py-1 rounded-xl font-semibold ${ST_CLS[st]}`}>{STATUTS[st]||st}</span>
            </div>
            <div className="flex flex-wrap gap-4 mt-3">
              {emp.matricule && <span className="text-sm text-gray-500 font-mono bg-gray-100 dark:bg-gray-800 px-2 py-1 rounded-lg">{emp.matricule}</span>}
              {emp.type_contrat && <span className="text-sm text-gray-500">{CONTRATS[emp.type_contrat]||emp.type_contrat}</span>}
              {emp.date_embauche && <span className="text-sm text-gray-500">🗓 Depuis {FMT(emp.date_embauche)}</span>}
              {emp.telephone && <span className="text-sm text-gray-500">📞 {emp.telephone}</span>}
              {emp.linked_user && (
                <span className="text-sm text-purple-600 bg-purple-50 dark:bg-purple-900/20 px-2 py-1 rounded-lg">
                  🔗 {emp.linked_user.full_name}
                </span>
              )}
              {emp.salaire_actuel && (
                <span className="text-sm text-green-600 font-semibold">💰 {NET(emp.salaire_actuel)} TND/mois</span>
              )}
            </div>
          </div>

          {me?.is_admin && (
            <div className="flex gap-2">
              <button onClick={()=>setEditOpen(true)} className="btn-secondary">✏️ Modifier</button>
              <button onClick={delEmployee} className="btn-danger">🗑</button>
            </div>
          )}
        </div>

        {/* Tabs */}
        <div className="flex gap-1 mt-6 border-b border-gray-200 dark:border-gray-700 overflow-x-auto">
          {TABS.map(t=>(
            <button key={t} onClick={()=>setTab(t)}
              className={["px-4 py-2.5 text-sm font-medium whitespace-nowrap border-b-2 -mb-px transition-colors",
                tab===t?"border-blue-600 text-blue-600":"border-transparent text-gray-500 hover:text-gray-700 dark:hover:text-gray-300"
              ].join(" ")}>
              {t}
            </button>
          ))}
        </div>
      </div>

      {/* ── TAB: Informations ── */}
      {tab==="Informations" && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Identité */}
          <div className="card p-5">
            <h3 className="font-semibold text-gray-700 dark:text-gray-300 mb-4 flex items-center gap-2">👤 Identité</h3>
            <div className="space-y-3">
              {[
                ["Nom complet", `${emp.prenom} ${emp.nom}`],
                ["CIN", emp.cin||"—"],
                ["Expiry CIN", FMT(emp.cin_expiry)],
                ["Date de naissance", FMT(emp.date_naissance)],
              ].map(([l,v])=>(
                <div key={l} className="flex justify-between text-sm">
                  <span className="text-gray-400">{l}</span>
                  <span className="font-medium text-gray-900 dark:text-white">{v}</span>
                </div>
              ))}
            </div>
          </div>
          {/* Poste */}
          <div className="card p-5">
            <h3 className="font-semibold text-gray-700 dark:text-gray-300 mb-4 flex items-center gap-2">💼 Poste</h3>
            <div className="space-y-3">
              {[
                ["Poste",       emp.poste||"—"],
                ["Département", emp.departement||"—"],
                ["Contrat",     CONTRATS[emp.type_contrat]||emp.type_contrat||"—"],
                ["Date embauche", FMT(emp.date_embauche)],
              ].map(([l,v])=>(
                <div key={l} className="flex justify-between text-sm">
                  <span className="text-gray-400">{l}</span>
                  <span className="font-medium text-gray-900 dark:text-white">{v}</span>
                </div>
              ))}
            </div>
          </div>
          {/* Contact */}
          <div className="card p-5">
            <h3 className="font-semibold text-gray-700 dark:text-gray-300 mb-4">📞 Contact</h3>
            <div className="space-y-3">
              {[
                ["Téléphone", emp.telephone||"—"],
                ["Email",     emp.email||"—"],
                ["Adresse",   emp.adresse||"—"],
              ].map(([l,v])=>(
                <div key={l} className="flex justify-between text-sm gap-4">
                  <span className="text-gray-400 flex-shrink-0">{l}</span>
                  <span className="font-medium text-gray-900 dark:text-white text-right">{v}</span>
                </div>
              ))}
            </div>
          </div>
          {/* Urgence + Notes */}
          <div className="card p-5">
            <h3 className="font-semibold text-gray-700 dark:text-gray-300 mb-4">🆘 Urgence & Notes</h3>
            <div className="space-y-3">
              {[
                ["Contact urgence", emp.contact_urgence||"—"],
                ["Tél urgence",     emp.tel_urgence||"—"],
              ].map(([l,v])=>(
                <div key={l} className="flex justify-between text-sm">
                  <span className="text-gray-400">{l}</span>
                  <span className="font-medium text-gray-900 dark:text-white">{v}</span>
                </div>
              ))}
              {emp.notes && <p className="text-sm text-gray-600 dark:text-gray-300 mt-2 bg-gray-50 dark:bg-gray-800 rounded-xl p-3">{emp.notes}</p>}
            </div>
            {emp.linked_user && (
              <div className="mt-4 p-3 bg-purple-50 dark:bg-purple-900/20 rounded-xl">
                <p className="text-xs font-bold text-purple-600 mb-1">COMPTE LIÉ</p>
                <p className="font-semibold text-gray-900 dark:text-white text-sm">{emp.linked_user.full_name}</p>
                <p className="text-xs text-gray-500">{emp.linked_user.email}</p>
                <p className="text-xs text-purple-500 mt-1">{emp.linked_user.is_admin?"Administrateur":emp.linked_user.is_commercial?"Commercial":"Utilisateur"}</p>
              </div>
            )}
          </div>
        </div>
      )}

      {/* ── TAB: Salaires ── */}
      {tab==="Salaires" && (
        <div className="card p-0 overflow-hidden">
          <div className="flex items-center justify-between p-5 border-b border-gray-100 dark:border-gray-800">
            <h3 className="font-semibold text-gray-700 dark:text-gray-300">Historique des salaires</h3>
            {me?.is_admin && <button onClick={()=>setSalOpen(true)} className="btn-primary text-sm">+ Ajouter</button>}
          </div>
          {salaires.length===0 ? (
            <div className="py-12 text-center text-gray-400">
              <span className="text-4xl block mb-2">💰</span>
              <p>Aucune fiche de salaire</p>
            </div>
          ) : (
            <table className="table">
              <thead><tr><th>Mois</th><th>Base</th><th>Bonus</th><th>Déductions</th><th>Net</th><th>Notes</th><th></th></tr></thead>
              <tbody>
                {salaires.map(s=>(
                  <tr key={s.id}>
                    <td className="font-mono text-sm">{s.mois?.slice(0,7)}</td>
                    <td>{(s.montant_base||0).toLocaleString("fr-TN",{minimumFractionDigits:3})} TND</td>
                    <td className="text-green-600">+{(s.bonus||0).toLocaleString("fr-TN",{minimumFractionDigits:3})}</td>
                    <td className="text-red-500">-{(s.deductions||0).toLocaleString("fr-TN",{minimumFractionDigits:3})}</td>
                    <td className="font-bold text-blue-600">{NET(s)} TND</td>
                    <td className="text-gray-400 text-sm">{s.notes||"—"}</td>
                    <td>
                      {me?.is_admin && (
                        <button onClick={()=>delSalaire(s.id)} className="text-red-400 hover:text-red-600 p-1 rounded">🗑</button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}

      {/* ── TAB: Documents ── */}
      {tab==="Documents" && (
        <div className="card p-0 overflow-hidden">
          <div className="flex items-center justify-between p-5 border-b border-gray-100 dark:border-gray-800">
            <h3 className="font-semibold text-gray-700 dark:text-gray-300">Documents ({docs.length})</h3>
            {me?.is_admin && <button onClick={()=>setDocOpen(true)} className="btn-primary text-sm">+ Ajouter</button>}
          </div>
          {docs.length===0 ? (
            <div className="py-12 text-center text-gray-400"><span className="text-4xl block mb-2">📎</span><p>Aucun document</p></div>
          ) : (
            <div className="divide-y divide-gray-100 dark:divide-gray-800">
              {docs.map(d=>{
                const expired = d.date_expiry && new Date(d.date_expiry)<new Date()
                const expires_soon = d.date_expiry && !expired && new Date(d.date_expiry)<new Date(Date.now()+30*864e5)
                return (
                  <div key={d.id} className="flex items-center justify-between p-4 hover:bg-gray-50 dark:hover:bg-gray-800/50">
                    <div className="flex items-center gap-3">
                      <div className="w-10 h-10 bg-blue-50 dark:bg-blue-900/20 rounded-xl flex items-center justify-center text-xl">
                        {d.fichier_nom?.endsWith(".pdf")?"📄":d.fichier_nom?.match(/\.(jpg|jpeg|png)$/i)?"🖼️":"📎"}
                      </div>
                      <div>
                        <p className="font-medium text-gray-900 dark:text-white text-sm">{d.nom}</p>
                        <div className="flex items-center gap-2 mt-0.5">
                          <span className="text-xs bg-gray-100 dark:bg-gray-800 text-gray-500 px-1.5 py-0.5 rounded">{DOC_TYPES[d.type]||d.type}</span>
                          {d.date_expiry && (
                            <span className={`text-xs px-1.5 py-0.5 rounded font-medium ${expired?"bg-red-100 text-red-600":expires_soon?"bg-yellow-100 text-yellow-600":"bg-green-100 text-green-600"}`}>
                              {expired?"Expiré":expires_soon?"Expire bientôt":"Valide"} · {FMT(d.date_expiry)}
                            </span>
                          )}
                        </div>
                      </div>
                    </div>
                    <div className="flex gap-2">
                      <a href={`http://127.0.0.1:8800/employes/${id}/documents/${d.id}/telecharger`}
                        target="_blank" rel="noreferrer" className="btn-secondary text-xs px-2.5 py-1.5">⬇ Télécharger</a>
                      {me?.is_admin && (
                        <button onClick={()=>delDoc(d.id)} className="text-red-400 hover:text-red-600 p-1.5 rounded-lg hover:bg-red-50 transition-colors">🗑</button>
                      )}
                    </div>
                  </div>
                )
              })}
            </div>
          )}
        </div>
      )}

      {/* ── TAB: Ressources ── */}
      {tab==="Ressources" && (
        <div className="card p-0 overflow-hidden">
          <div className="flex items-center justify-between p-5 border-b border-gray-100 dark:border-gray-800">
            <h3 className="font-semibold text-gray-700 dark:text-gray-300">Ressources affectées</h3>
            <button onClick={()=>nav("/ressources")} className="btn-secondary text-sm">Gérer les ressources →</button>
          </div>
          {resources.length===0 ? (
            <div className="py-12 text-center text-gray-400"><span className="text-4xl block mb-2">🚗</span><p>Aucune ressource</p></div>
          ) : (
            <table className="table">
              <thead><tr><th>Type</th><th>Nom</th><th>Marque / Modèle</th><th>Immatric.</th><th>N° série</th><th>Début</th><th>Fin</th><th>Statut</th></tr></thead>
              <tbody>
                {resources.map(r=>(
                  <tr key={r.assignment_id}>
                    <td><span className="text-lg">{r.type==="vehicule"?"🚗":r.type==="equipement"?"🖥️":"📦"}</span></td>
                    <td className="font-medium">{r.nom}</td>
                    <td className="text-gray-500 text-sm">{[r.marque,r.modele].filter(Boolean).join(" ")||"—"}</td>
                    <td className="font-mono text-sm">{r.immatriculation||"—"}</td>
                    <td className="font-mono text-xs text-gray-400">{r.numero_serie||"—"}</td>
                    <td className="text-sm">{FMT(r.date_debut)}</td>
                    <td className="text-sm">{r.date_fin?FMT(r.date_fin):"—"}</td>
                    <td>
                      <span className={`text-xs px-2 py-1 rounded-lg font-medium ${r.actif?"bg-green-100 text-green-700":"bg-gray-100 text-gray-500"}`}>
                        {r.actif?"Actif":"Retourné"}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}

      {/* ── TAB: Activité ── */}
      {tab==="Activité" && (
        <div className="card p-0 overflow-hidden">
          <div className="p-5 border-b border-gray-100 dark:border-gray-800">
            <h3 className="font-semibold text-gray-700 dark:text-gray-300">Journal d'activité</h3>
            {!emp.linked_user && <p className="text-sm text-yellow-600 mt-1">⚠️ Aucun compte utilisateur lié — aucune activité tracée</p>}
          </div>
          {activite.length===0 ? (
            <div className="py-12 text-center text-gray-400">
              <span className="text-4xl block mb-2">📋</span>
              <p>{emp.linked_user?"Aucune activité enregistrée":"Liez un compte utilisateur pour tracer l'activité"}</p>
            </div>
          ) : (
            <div className="divide-y divide-gray-100 dark:divide-gray-800">
              {activite.map(a=>(
                <div key={a.id} className="flex items-start gap-3 p-4">
                  <div className="w-2 h-2 rounded-full bg-blue-400 mt-2 flex-shrink-0"/>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className={`text-xs font-bold ${TRX_CLS[a.type]||"text-gray-500"}`}>{TRX_LBL[a.type]||a.type}</span>
                      {a.montant && <span className="text-xs font-semibold text-green-600">{a.montant.toLocaleString("fr-TN",{minimumFractionDigits:3})} TND</span>}
                    </div>
                    <p className="text-sm text-gray-700 dark:text-gray-300 mt-0.5">{a.description}</p>
                    <p className="text-xs text-gray-400 mt-1">{a.created_at?new Date(a.created_at).toLocaleString("fr-FR"):"—"}</p>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* ── MODAL: Edit ── */}
      <Modal isOpen={editOpen} onClose={()=>setEditOpen(false)} title="Modifier l'employé" size="xl">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          {[["Prénom","prenom","text"],["Nom","nom","text"],["Poste","poste","text"],["Département","departement","text"],["Date naissance","date_naissance","date"],["CIN","cin","text"],["Expiry CIN","cin_expiry","date"],["Date embauche","date_embauche","date"],["Téléphone","telephone","text"],["Email","email","email"],["Contact urgence","contact_urgence","text"],["Tél urgence","tel_urgence","text"]].map(([l,f,t])=>(
            <div key={f}>
              <label className="label">{l}</label>
              <input className="input" type={t} value={editForm[f]||""}
                onChange={e=>setEditForm({...editForm,[f]:e.target.value})}/>
            </div>
          ))}
          <div>
            <label className="label">Contrat</label>
            <select className="input" value={editForm.type_contrat||"cdi"} onChange={e=>setEditForm({...editForm,type_contrat:e.target.value})}>
              {Object.entries(CONTRATS).map(([k,v])=><option key={k} value={k}>{v}</option>)}
            </select>
          </div>
          <div>
            <label className="label">Statut</label>
            <select className="input" value={editForm.statut||"actif"} onChange={e=>setEditForm({...editForm,statut:e.target.value})}>
              {Object.entries(STATUTS).map(([k,v])=><option key={k} value={k}>{v}</option>)}
            </select>
          </div>
          <div>
            <label className="label">Compte utilisateur lié</label>
            <select className="input" value={editForm.user_id||""} onChange={e=>setEditForm({...editForm,user_id:e.target.value||null})}>
              <option value="">— Aucun —</option>
              {users.map(u=><option key={u.id} value={u.id}>{u.full_name} ({u.email})</option>)}
            </select>
          </div>
          <div className="sm:col-span-2">
            <label className="label">Adresse</label>
            <input className="input" value={editForm.adresse||""} onChange={e=>setEditForm({...editForm,adresse:e.target.value})}/>
          </div>
          <div className="sm:col-span-2">
            <label className="label">Notes</label>
            <textarea className="input" rows={2} value={editForm.notes||""} onChange={e=>setEditForm({...editForm,notes:e.target.value})}/>
          </div>
        </div>
        <div className="flex justify-end gap-3 mt-5 pt-4 border-t border-gray-100 dark:border-gray-800">
          <button onClick={()=>setEditOpen(false)} className="btn-secondary">Annuler</button>
          <button onClick={saveEdit} disabled={saving} className="btn-primary min-w-[140px]">
            {saving?"Enregistrement...":"Enregistrer"}
          </button>
        </div>
      </Modal>

      {/* ── MODAL: Salaire ── */}
      <Modal isOpen={salOpen} onClose={()=>setSalOpen(false)} title="Nouvelle fiche de salaire">
        <div className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <div><label className="label">Mois *</label><input className="input" type="month" value={salForm.mois?.slice(0,7)||""} onChange={e=>setSalForm({...salForm,mois:e.target.value+"-01"})}/></div>
            <div><label className="label">Salaire de base (TND) *</label><input className="input" type="number" step="0.001" value={salForm.montant_base} onChange={e=>setSalForm({...salForm,montant_base:e.target.value})}/></div>
            <div><label className="label">Bonus (TND)</label><input className="input" type="number" step="0.001" value={salForm.bonus} onChange={e=>setSalForm({...salForm,bonus:e.target.value})}/></div>
            <div><label className="label">Déductions (TND)</label><input className="input" type="number" step="0.001" value={salForm.deductions} onChange={e=>setSalForm({...salForm,deductions:e.target.value})}/></div>
          </div>
          {salForm.montant_base && (
            <div className="p-3 bg-green-50 dark:bg-green-900/20 rounded-xl">
              <p className="text-sm font-bold text-green-700 dark:text-green-400">
                Net : {((parseFloat(salForm.montant_base)||0)+(parseFloat(salForm.bonus)||0)-(parseFloat(salForm.deductions)||0)).toLocaleString("fr-TN",{minimumFractionDigits:3})} TND
              </p>
            </div>
          )}
          <div><label className="label">Notes</label><textarea className="input" rows={2} value={salForm.notes} onChange={e=>setSalForm({...salForm,notes:e.target.value})}/></div>
        </div>
        <div className="flex justify-end gap-3 mt-5 pt-4 border-t border-gray-100 dark:border-gray-800">
          <button onClick={()=>setSalOpen(false)} className="btn-secondary">Annuler</button>
          <button onClick={saveSalaire} disabled={saving||!salForm.montant_base} className="btn-primary">{saving?"...":"Enregistrer"}</button>
        </div>
      </Modal>

      {/* ── MODAL: Document ── */}
      <Modal isOpen={docOpen} onClose={()=>setDocOpen(false)} title="Ajouter un document">
        <div className="space-y-4">
          <div><label className="label">Nom *</label><input className="input" value={docForm.nom} onChange={e=>setDocForm({...docForm,nom:e.target.value})}/></div>
          <div><label className="label">Type</label>
            <select className="input" value={docForm.type} onChange={e=>setDocForm({...docForm,type:e.target.value})}>
              {Object.entries(DOC_TYPES).map(([k,v])=><option key={k} value={k}>{v}</option>)}
            </select>
          </div>
          <div><label className="label">Date d'expiration</label><input className="input" type="date" value={docForm.date_expiry} onChange={e=>setDocForm({...docForm,date_expiry:e.target.value})}/></div>
          <div><label className="label">Fichier *</label><input className="input py-2" type="file" accept=".pdf,.jpg,.jpeg,.png,.doc,.docx" onChange={e=>setDocFile(e.target.files[0])}/></div>
          <div><label className="label">Notes</label><textarea className="input" rows={2} value={docForm.notes} onChange={e=>setDocForm({...docForm,notes:e.target.value})}/></div>
        </div>
        <div className="flex justify-end gap-3 mt-5 pt-4 border-t border-gray-100 dark:border-gray-800">
          <button onClick={()=>setDocOpen(false)} className="btn-secondary">Annuler</button>
          <button onClick={saveDoc} disabled={saving||!docForm.nom||!docFile} className="btn-primary">{saving?"Upload...":"Ajouter"}</button>
        </div>
      </Modal>

      {/* ── MODAL: Photo ── */}
      <Modal isOpen={photoOpen} onClose={()=>setPhotoOpen(false)} title="Photo de profil">
        <div className="space-y-4">
          <input className="input py-2" type="file" accept="image/*" onChange={e=>setPhotoFile(e.target.files[0])}/>
          {photoFile && <p className="text-sm text-gray-500">Fichier : {photoFile.name}</p>}
        </div>
        <div className="flex justify-end gap-3 mt-5 pt-4 border-t border-gray-100 dark:border-gray-800">
          <button onClick={()=>setPhotoOpen(false)} className="btn-secondary">Annuler</button>
          <button onClick={savePhoto} disabled={saving||!photoFile} className="btn-primary">{saving?"Upload...":"Enregistrer"}</button>
        </div>
      </Modal>
    </div>
  )
}
"""

# ════════════════════════════════════════════════════════════════════════
# FRONTEND: pages/resources/ResourcesList.jsx
# ════════════════════════════════════════════════════════════════════════
files["frontend/src/pages/resources/ResourcesList.jsx"] = r"""
import { useEffect, useState, useCallback } from "react"
import API from "../../api"
import SearchBar from "../../components/ui/SearchBar"
import Pagination from "../../components/ui/Pagination"
import Modal from "../../components/ui/Modal"
import { sidebarEvents } from "../../components/layout/Sidebar"
import useAuthStore from "../../store/authStore"

const EMPTY_RES  = {type:"equipement",nom:"",description:"",numero_serie:"",immatriculation:"",marque:"",modele:"",annee:"",notes:""}
const TYPES      = {vehicule:"Véhicule",equipement:"Équipement",autre:"Autre"}
const STATUTS    = {disponible:"Disponible",assigne:"Assigné",maintenance:"Maintenance",hors_service:"Hors service"}
const ST_CLS     = {disponible:"bg-green-100 text-green-700",assigne:"bg-blue-100 text-blue-700",maintenance:"bg-yellow-100 text-yellow-700",hors_service:"bg-red-100 text-red-700"}
const TYPE_ICON  = {vehicule:"🚗",equipement:"🖥️",autre:"📦"}

export default function ResourcesList() {
  const { user }  = useAuthStore()
  const [resources,setResources]=useState([])
  const [employees,setEmployees]=useState([])
  const [total,setTotal]=useState(0)
  const [page,setPage]=useState(1)
  const [search,setSearch]=useState("")
  const [typeF,setTypeF]=useState("")
  const [statF,setStatF]=useState("")
  const [loading,setLoading]=useState(true)
  const [open,setOpen]=useState(false)
  const [assignOpen,setAssignOpen]=useState(false)
  const [detailOpen,setDetailOpen]=useState(false)
  const [saving,setSaving]=useState(false)
  const [form,setForm]=useState(EMPTY_RES)
  const [selected,setSelected]=useState(null)
  const [assignForm,setAssignForm]=useState({employee_id:"",date_debut:new Date().toISOString().split("T")[0],notes:""})

  const load = useCallback(async()=>{
    setLoading(true)
    try {
      const p={page,page_size:20}
      if(search) p.search=search; if(typeF) p.type=typeF; if(statF) p.statut=statF
      const {data}=await API.get("/ressources/",{params:p})
      setResources(data.results||[]); setTotal(data.total||0)
    } finally { setLoading(false) }
  },[page,search,typeF,statF])

  useEffect(()=>{load()},[load])
  useEffect(()=>{setPage(1)},[search,typeF,statF])
  useEffect(()=>{
    API.get("/employes/",{params:{page_size:200}}).then(({data})=>setEmployees(data.results||[])).catch(()=>{})
  },[])
  useEffect(()=>{
    const h=()=>{setForm(EMPTY_RES);setOpen(true)}
    sidebarEvents.on("new-ressource",h); return ()=>sidebarEvents.off("new-ressource",h)
  },[])

  const loadDetail = async(rid)=>{
    const {data}=await API.get(`/ressources/${rid}`); setSelected(data); setDetailOpen(true)
  }

  const save = async()=>{
    if(!form.nom.trim()){alert("Nom requis");return}
    setSaving(true)
    try {
      const body={...form}; if(!body.annee) delete body.annee
      await API.post("/ressources/",body); setOpen(false); setForm(EMPTY_RES); load()
    } catch(e){ alert(e.response?.data?.detail||"Erreur") }
    finally { setSaving(false) }
  }

  const delRes = async(rid)=>{
    if(!confirm("Supprimer cette ressource ?")) return
    await API.delete(`/ressources/${rid}`); load()
  }

  const assign = async()=>{
    if(!assignForm.employee_id){alert("Sélectionnez un employé");return}
    setSaving(true)
    try {
      await API.post(`/ressources/${selected.id}/affecter`,{
        employee_id:parseInt(assignForm.employee_id),
        date_debut:assignForm.date_debut, notes:assignForm.notes||null
      })
      setAssignOpen(false); loadDetail(selected.id); load()
    } catch(e){ alert(e.response?.data?.detail||"Erreur") }
    finally { setSaving(false) }
  }

  const returnRes = async(aid)=>{
    if(!confirm("Marquer comme retourné ?")) return
    await API.post(`/ressources/assignments/${aid}/retourner`)
    loadDetail(selected.id); load()
  }

  const FMT = v=>v?new Date(v).toLocaleDateString("fr-FR"):"—"

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Ressources</h1>
          <p className="text-gray-500 text-sm mt-0.5">{total} ressource(s)</p>
        </div>
        {user?.is_admin && <button onClick={()=>{setForm(EMPTY_RES);setOpen(true)}} className="btn-primary">+ Nouvelle ressource</button>}
      </div>

      {/* Filters */}
      <div className="flex flex-col sm:flex-row gap-3">
        <div className="flex-1"><SearchBar value={search} onChange={setSearch} placeholder="Nom, immatriculation, numéro de série..."/></div>
        <select value={typeF} onChange={e=>setTypeF(e.target.value)} className="input w-auto min-w-[150px]">
          <option value="">Tous types</option>
          {Object.entries(TYPES).map(([k,v])=><option key={k} value={k}>{v}</option>)}
        </select>
        <select value={statF} onChange={e=>setStatF(e.target.value)} className="input w-auto min-w-[160px]">
          <option value="">Tous statuts</option>
          {Object.entries(STATUTS).map(([k,v])=><option key={k} value={k}>{v}</option>)}
        </select>
      </div>

      {/* Table */}
      <div className="card p-0 overflow-hidden">
        <table className="table">
          <thead><tr><th>Type</th><th>Nom</th><th>Marque / Modèle</th><th>Identifiant</th><th>Statut</th><th>Affecté à</th><th></th></tr></thead>
          <tbody>
            {loading && <tr><td colSpan={7} className="py-16 text-center"><div className="flex justify-center"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"/></div></td></tr>}
            {!loading && resources.length===0 && (
              <tr><td colSpan={7} className="py-16 text-center text-gray-400">
                <span className="text-4xl block mb-2">🚗</span>Aucune ressource
              </td></tr>
            )}
            {resources.map(r=>(
              <tr key={r.id} className="cursor-pointer" onClick={()=>loadDetail(r.id)}>
                <td><span className="text-xl" title={TYPES[r.type]}>{TYPE_ICON[r.type]||"📦"}</span></td>
                <td className="font-semibold text-gray-900 dark:text-white">{r.nom}</td>
                <td className="text-gray-500 text-sm">{[r.marque,r.modele].filter(Boolean).join(" ")||"—"}{r.annee&&<span className="text-gray-400 ml-1">({r.annee})</span>}</td>
                <td className="font-mono text-xs text-gray-500">
                  {r.immatriculation||r.numero_serie||"—"}
                </td>
                <td>
                  <span className={`text-xs px-2 py-1 rounded-lg font-medium ${ST_CLS[r.statut]||"bg-gray-100 text-gray-500"}`}>
                    {STATUTS[r.statut]||r.statut}
                  </span>
                </td>
                <td>
                  {r.assigned_to ? (
                    <span className="text-sm text-blue-600 font-medium">{r.assigned_to.prenom} {r.assigned_to.nom}</span>
                  ) : <span className="text-gray-300">—</span>}
                </td>
                <td onClick={e=>e.stopPropagation()}>
                  <div className="flex gap-1">
                    <button onClick={()=>loadDetail(r.id)} className="btn-secondary px-2 py-1.5 text-xs">👁</button>
                    {user?.is_admin && <button onClick={()=>delRes(r.id)} className="text-red-400 hover:text-red-600 p-1.5 rounded-lg hover:bg-red-50 transition-colors">🗑</button>}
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

      {/* Modal Création */}
      <Modal isOpen={open} onClose={()=>setOpen(false)} title="Nouvelle ressource" size="lg">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div><label className="label">Type</label>
            <select className="input" value={form.type} onChange={e=>setForm({...form,type:e.target.value})}>
              {Object.entries(TYPES).map(([k,v])=><option key={k} value={k}>{TYPE_ICON[k]} {v}</option>)}
            </select>
          </div>
          <div><label className="label">Nom *</label><input className="input" value={form.nom} onChange={e=>setForm({...form,nom:e.target.value})}/></div>
          <div><label className="label">Marque</label><input className="input" value={form.marque} onChange={e=>setForm({...form,marque:e.target.value})}/></div>
          <div><label className="label">Modèle</label><input className="input" value={form.modele} onChange={e=>setForm({...form,modele:e.target.value})}/></div>
          <div><label className="label">Année</label><input className="input" type="number" min="1990" max="2030" value={form.annee} onChange={e=>setForm({...form,annee:e.target.value})}/></div>
          {form.type==="vehicule"
            ? <div><label className="label">Immatriculation</label><input className="input" value={form.immatriculation} onChange={e=>setForm({...form,immatriculation:e.target.value})}/></div>
            : <div><label className="label">Numéro de série</label><input className="input" value={form.numero_serie} onChange={e=>setForm({...form,numero_serie:e.target.value})}/></div>
          }
          <div className="sm:col-span-2"><label className="label">Description</label><input className="input" value={form.description} onChange={e=>setForm({...form,description:e.target.value})}/></div>
          <div className="sm:col-span-2"><label className="label">Notes</label><textarea className="input" rows={2} value={form.notes} onChange={e=>setForm({...form,notes:e.target.value})}/></div>
        </div>
        <div className="flex justify-end gap-3 mt-5 pt-4 border-t border-gray-100 dark:border-gray-800">
          <button onClick={()=>setOpen(false)} className="btn-secondary">Annuler</button>
          <button onClick={save} disabled={saving||!form.nom.trim()} className="btn-primary">{saving?"...":"Créer"}</button>
        </div>
      </Modal>

      {/* Modal Détail */}
      {selected && (
        <Modal isOpen={detailOpen} onClose={()=>setDetailOpen(false)} title={`${TYPE_ICON[selected.type]} ${selected.nom}`} size="xl">
          <div className="space-y-5">
            {/* Info */}
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
              {[
                ["Type",   TYPES[selected.type]||selected.type],
                ["Statut", STATUTS[selected.statut]||selected.statut],
                ["Marque", selected.marque||"—"],
                ["Modèle", selected.modele||"—"],
                ["Année",  selected.annee||"—"],
                ["Immatriculation", selected.immatriculation||"—"],
                ["N° série", selected.numero_serie||"—"],
              ].map(([l,v])=>(
                <div key={l} className="bg-gray-50 dark:bg-gray-800 rounded-xl p-3">
                  <p className="text-[10px] text-gray-400 uppercase font-bold mb-1">{l}</p>
                  <p className="font-medium text-gray-900 dark:text-white text-sm">{String(v)}</p>
                </div>
              ))}
            </div>

            {/* Affectation actuelle */}
            {selected.assigned_to ? (
              <div className="p-4 bg-blue-50 dark:bg-blue-900/20 rounded-xl flex items-center justify-between gap-4">
                <div>
                  <p className="text-xs font-bold text-blue-500 mb-1">AFFECTÉ À</p>
                  <p className="font-bold text-gray-900 dark:text-white">{selected.assigned_to.employee_nom||`${selected.assigned_to.prenom||""} ${selected.assigned_to.nom||""}`.trim()}</p>
                  {selected.assigned_to.employee_poste&&<p className="text-xs text-gray-500">{selected.assigned_to.employee_poste}</p>}
                  <p className="text-xs text-gray-400 mt-1">Depuis : {FMT(selected.assigned_to.date_debut)}</p>
                </div>
                {user?.is_admin && (
                  <button onClick={()=>returnRes(selected.assigned_to.assignment_id)} className="btn-secondary text-sm flex-shrink-0">↩ Retourner</button>
                )}
              </div>
            ) : (
              user?.is_admin && (
                <div className="flex justify-center">
                  <button onClick={()=>{setAssignForm({employee_id:"",date_debut:new Date().toISOString().split("T")[0],notes:""});setAssignOpen(true)}}
                    className="btn-primary">➕ Affecter à un employé</button>
                </div>
              )
            )}

            {/* Historique */}
            {selected.historique?.length>0 && (
              <div>
                <h4 className="font-semibold text-gray-700 dark:text-gray-300 mb-3">Historique d'affectation</h4>
                <div className="space-y-2">
                  {selected.historique.map(h=>(
                    <div key={h.id} className={`flex items-center justify-between p-3 rounded-xl text-sm ${!h.date_fin?"bg-blue-50 dark:bg-blue-900/20":"bg-gray-50 dark:bg-gray-800"}`}>
                      <div>
                        <span className="font-medium">{h.employee_nom}</span>
                        {h.employee_poste&&<span className="text-gray-400 ml-2 text-xs">{h.employee_poste}</span>}
                      </div>
                      <div className="text-right text-xs text-gray-500">
                        <p>{FMT(h.date_debut)} → {h.date_fin?FMT(h.date_fin):"Actuel"}</p>
                        {h.notes&&<p className="text-gray-400">{h.notes}</p>}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </Modal>
      )}

      {/* Modal Affecter */}
      <Modal isOpen={assignOpen} onClose={()=>setAssignOpen(false)} title={`Affecter : ${selected?.nom}`}>
        <div className="space-y-4">
          <div><label className="label">Employé *</label>
            <select className="input" value={assignForm.employee_id} onChange={e=>setAssignForm({...assignForm,employee_id:e.target.value})}>
              <option value="">— Sélectionner —</option>
              {employees.filter(e=>e.statut==="actif").map(e=>(
                <option key={e.id} value={e.id}>{e.prenom} {e.nom}{e.poste?` — ${e.poste}`:""}</option>
              ))}
            </select>
          </div>
          <div><label className="label">Date d'affectation *</label><input className="input" type="date" value={assignForm.date_debut} onChange={e=>setAssignForm({...assignForm,date_debut:e.target.value})}/></div>
          <div><label className="label">Notes</label><textarea className="input" rows={2} value={assignForm.notes} onChange={e=>setAssignForm({...assignForm,notes:e.target.value})}/></div>
        </div>
        <div className="flex justify-end gap-3 mt-5 pt-4 border-t border-gray-100 dark:border-gray-800">
          <button onClick={()=>setAssignOpen(false)} className="btn-secondary">Annuler</button>
          <button onClick={assign} disabled={saving||!assignForm.employee_id} className="btn-primary">{saving?"...":"Affecter"}</button>
        </div>
      </Modal>
    </div>
  )
}
"""

# ════════════════════════════════════════════════════════════════════════
# WRITER
# ════════════════════════════════════════════════════════════════════════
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
    print("  1. Exécuter employees_migration.sql dans Adminer (stcrm2)")
    print("  2. Redémarrer le backend: python -m uvicorn main:app --reload --port 8800")
    print("  3. npm run dev")

if __name__ == "__main__":
    write()
