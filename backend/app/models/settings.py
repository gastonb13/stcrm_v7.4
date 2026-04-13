from sqlalchemy import Column, Integer, String, Text
from app.database import Base


class CompanySettings(Base):
    __tablename__ = "company_settings"

    id = Column(Integer, primary_key=True, index=True)
    company_name = Column(String(200), default="Mon Entreprise")
    company_address = Column(Text, nullable=True)
    company_phone = Column(String(50), nullable=True)
    company_email = Column(String(100), nullable=True)
    company_website = Column(String(100), nullable=True)
    company_logo_path = Column(String(500), nullable=True)
    tax_number = Column(String(100), nullable=True)
    rne = Column(String(100), nullable=True)
    bank_name = Column(String(100), nullable=True)
    bank_rib = Column(String(100), nullable=True)
    bank_iban = Column(String(100), nullable=True)
    invoice_footer = Column(Text, nullable=True)
    invoice_prefix = Column(String(20), default="FAC")
    devis_prefix = Column(String(20), default="DEV")
    currency = Column(String(10), default="TND")