from sqlalchemy.orm import Session
from app.models.transaction import Transaction, TransactionType


def log_transaction(
    db: Session,
    client_id: int,
    type: TransactionType,
    description: str,
    user_id: int = None,
    reference_id: int = None,
    reference_type: str = None,
    montant: float = None,
):
    transaction = Transaction(
        client_id=client_id,
        user_id=user_id,
        type=type,
        description=description,
        reference_id=reference_id,
        reference_type=reference_type,
        montant=montant,
    )
    db.add(transaction)