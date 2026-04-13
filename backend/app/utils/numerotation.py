from sqlalchemy.orm import Session
from datetime import date


def generer_numero_facture(db: Session, type: str) -> str:
    from app.models.invoice import Invoice, InvoiceType
    annee = date.today().year
    prefix = "DEV" if type == InvoiceType.devis else "FAC"
    count = db.query(Invoice).filter(
        Invoice.numero.like(f"{prefix}-{annee}-%")
    ).count()
    return f"{prefix}-{annee}-{str(count + 1).zfill(4)}"


def generer_numero_paiement(db: Session) -> str:
    from app.models.invoice import Payment
    annee = date.today().year
    count = db.query(Payment).filter(
        Payment.numero.like(f"PAY-{annee}-%")
    ).count()
    return f"PAY-{annee}-{str(count + 1).zfill(4)}"