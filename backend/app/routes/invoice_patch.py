"""
Ce fichier est un PATCH à insérer dans create_payment dans routes/invoice.py
Après db.add(payment) et avant db.commit(), ajouter:

    # Log automatique dans finance
    try:
        from app.utils.finance_sync import log_payment_to_finance
        inv_obj    = db.query(Invoice).filter(Invoice.id==pay_in.invoice_id).first()
        client_obj = db.query(Client).filter(Client.id==pay_in.client_id).first() if pay_in.client_id else None
        from app.models.client import Client as ClientModel
        log_payment_to_finance(db, payment, inv_obj, client_obj, user_id=current_user.id)
    except Exception as ex:
        print(f"[Finance] Erreur log paiement: {ex}")

Ce patch s'applique manuellement car routes/invoice.py est déjà stable.
Ou relancer stcrm_finance_complete.py qui écrit la version complète.
