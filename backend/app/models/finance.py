from sqlalchemy import Column, Integer, String, Text, Date, DateTime, Enum, ForeignKey, Numeric, SmallInteger
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
import enum

class FinanceType(str, enum.Enum):
    recette = "recette"
    depense = "depense"

class FinanceOperation(Base):
    __tablename__ = "finance_operations"
    id          = Column(Integer, primary_key=True, index=True)
    type        = Column(Enum(FinanceType), nullable=False)
    categorie   = Column(String(100), nullable=False)
    montant     = Column(Numeric(12,3), nullable=False)
    description = Column(Text, nullable=True)
    date_op     = Column(Date, nullable=False)
    reference   = Column(String(100), nullable=True)
    notes       = Column(Text, nullable=True)
    created_at  = Column(DateTime(timezone=True), server_default=func.now())
    # Liens
    user_id     = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    source_type = Column(String(50), nullable=True)   # invoice|payment|salary|manual
    source_id   = Column(Integer, nullable=True)
    invoice_id  = Column(Integer, ForeignKey("invoices.id", ondelete="SET NULL"), nullable=True)
    payment_id  = Column(Integer, ForeignKey("payments.id", ondelete="SET NULL"), nullable=True)
    salary_id   = Column(Integer, ForeignKey("employee_salaries.id", ondelete="SET NULL"), nullable=True)
    employee_id = Column(Integer, ForeignKey("employees.id", ondelete="SET NULL"), nullable=True)
    client_id   = Column(Integer, ForeignKey("clients.id", ondelete="SET NULL"), nullable=True)
    client_nom  = Column(String(200), nullable=True)

    user     = relationship("User")
    invoice  = relationship("Invoice",  foreign_keys=[invoice_id])
    payment  = relationship("Payment",  foreign_keys=[payment_id])
    salary   = relationship("EmployeeSalary", foreign_keys=[salary_id])
    employee = relationship("Employee", foreign_keys=[employee_id])
    client   = relationship("Client",   foreign_keys=[client_id])


class FicheDepaieFile(Base):
    __tablename__ = "fiche_paie_files"
    id          = Column(Integer, primary_key=True, index=True)
    salary_id   = Column(Integer, ForeignKey("employee_salaries.id", ondelete="CASCADE"), nullable=False)
    employee_id = Column(Integer, ForeignKey("employees.id", ondelete="CASCADE"), nullable=False)
    mois        = Column(Date, nullable=False)
    file_path   = Column(String(500), nullable=False)
    genere_auto = Column(SmallInteger, default=0)
    created_at  = Column(DateTime(timezone=True), server_default=func.now())
    salary      = relationship("EmployeeSalary")
    employee    = relationship("Employee")
