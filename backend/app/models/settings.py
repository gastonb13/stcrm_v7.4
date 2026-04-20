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
