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
