"""
Synchronise les paiements / factures / salaires dans finance_operations.
Appelé:
  - au démarrage (sync full des paiements existants)
  - à chaque nouveau paiement
  - à chaque nouveau salaire
"""
from datetime import date
from sqlalchemy.orm import Session
from sqlalchemy import text


def _client_nom(client) -> str:
    if not client: return ""
    if client.nom_pos: return client.nom_pos
    return f"{client.prenom or ''} {client.nom or ''}".strip() or f"Client #{client.id}"


def log_payment_to_finance(db: Session, payment, invoice=None, client=None, user_id=None):
    """Enregistre un paiement dans finance_operations (recette)."""
    from app.models.finance import FinanceOperation, FinanceType
    # Éviter les doublons
    existing = db.query(FinanceOperation).filter(
        FinanceOperation.payment_id == payment.id
    ).first()
    if existing:
        return existing
    nom = _client_nom(client) if client else (f"Client #{payment.client_id}" if payment.client_id else "—")
    mode = str(payment.mode.value if hasattr(payment.mode,"value") else payment.mode)
    inv_num = invoice.numero if invoice else f"#{payment.invoice_id}"
    op = FinanceOperation(
        type        = FinanceType.recette,
        categorie   = "Paiement client",
        montant     = float(payment.montant or 0),
        description = f"Paiement {mode} — Facture {inv_num} — {nom}",
        date_op     = payment.date_paiement,
        reference   = payment.numero,
        source_type = "payment",
        source_id   = payment.id,
        payment_id  = payment.id,
        invoice_id  = payment.invoice_id,
        client_id   = payment.client_id,
        client_nom  = nom,
        user_id     = user_id,
    )
    db.add(op)
    return op


def log_salary_to_finance(db: Session, salary, employee=None, user_id=None):
    """Enregistre un salaire dans finance_operations (dépense)."""
    from app.models.finance import FinanceOperation, FinanceType
    existing = db.query(FinanceOperation).filter(
        FinanceOperation.salary_id == salary.id
    ).first()
    if existing:
        return existing
    emp_name = f"{employee.prenom} {employee.nom}" if employee else f"Employé #{salary.employee_id}"
    net = float(salary.montant_base or 0) + float(salary.bonus or 0) - float(salary.deductions or 0)
    op = FinanceOperation(
        type        = FinanceType.depense,
        categorie   = "Salaires",
        montant     = net,
        description = f"Salaire {str(salary.mois)[:7]} — {emp_name}",
        date_op     = salary.mois,
        reference   = f"PAY-{salary.id}",
        source_type = "salary",
        source_id   = salary.id,
        salary_id   = salary.id,
        employee_id = salary.employee_id,
        user_id     = user_id,
    )
    db.add(op)
    return op


def sync_all_payments(db: Session):
    """Sync au démarrage: tous les paiements existants → finance."""
    from app.models.invoice import Payment, Invoice
    from app.models.client  import Client
    from app.models.finance import FinanceOperation
    try:
        payments = db.query(Payment).all()
        n = 0
        for pay in payments:
            existing = db.query(FinanceOperation).filter(
                FinanceOperation.payment_id == pay.id
            ).first()
            if not existing:
                inv    = db.query(Invoice).filter(Invoice.id == pay.invoice_id).first() if pay.invoice_id else None
                client = db.query(Client).filter(Client.id == pay.client_id).first()    if pay.client_id  else None
                log_payment_to_finance(db, pay, inv, client)
                n += 1
        if n: db.commit()
        print(f"[Finance Sync] {n} paiements synchronisés")
    except Exception as e:
        db.rollback()
        print(f"[Finance Sync] Erreur: {e}")


def sync_all_salaries(db: Session):
    """Sync au démarrage: tous les salaires existants → finance."""
    from app.models.employee import EmployeeSalary, Employee
    from app.models.finance  import FinanceOperation
    try:
        sals = db.query(EmployeeSalary).all()
        n = 0
        for sal in sals:
            existing = db.query(FinanceOperation).filter(
                FinanceOperation.salary_id == sal.id
            ).first()
            if not existing:
                emp = db.query(Employee).filter(Employee.id == sal.employee_id).first()
                log_salary_to_finance(db, sal, emp)
                n += 1
        if n: db.commit()
        print(f"[Finance Sync] {n} salaires synchronisés")
    except Exception as e:
        db.rollback()
        print(f"[Finance Sync] Erreur salaires: {e}")


def generate_monthly_fiches(db: Session):
    """Appelé le 1er de chaque mois: génère les fiches de paie pour tous les employés actifs."""
    from app.models.employee import Employee, EmployeeSalary, EmployeeStatut
    from app.models.finance  import FicheDepaieFile
    from app.utils.pdf_paie  import generate_fiche_paie
    import os
    from datetime import date

    today   = date.today()
    mois_1  = today.replace(day=1)
    # On génère pour le mois PRÉCÉDENT (le 1er du mois = génération du mois M-1)
    import calendar
    if mois_1.month == 1:
        mois_cible = mois_1.replace(year=mois_1.year-1, month=12)
    else:
        mois_cible = mois_1.replace(month=mois_1.month-1)

    employees = db.query(Employee).filter(Employee.statut == EmployeeStatut.actif).all()
    n = 0
    for emp in employees:
        # Chercher la fiche salariale du mois cible
        sal = db.query(EmployeeSalary).filter(
            EmployeeSalary.employee_id == emp.id,
            EmployeeSalary.mois == mois_cible
        ).first()
        if not sal:
            # Utiliser le dernier salaire connu
            sal = db.query(EmployeeSalary).filter(
                EmployeeSalary.employee_id == emp.id
            ).order_by(EmployeeSalary.mois.desc()).first()
        if not sal:
            continue
        # Déjà généré ?
        existing = db.query(FicheDepaieFile).filter(
            FicheDepaieFile.salary_id == sal.id,
            FicheDepaieFile.mois == mois_cible
        ).first()
        if existing:
            continue
        try:
            pdf  = generate_fiche_paie(sal.id, db, mois_override=mois_cible)
            ddir = os.path.join("uploads","employes",str(emp.id),"fiches")
            os.makedirs(ddir, exist_ok=True)
            fname = f"paie_{emp.matricule or emp.id}_{str(mois_cible)[:7]}.pdf"
            fpath = os.path.join(ddir, fname)
            with open(fpath,"wb") as f: f.write(pdf)
            fp = FicheDepaieFile(salary_id=sal.id, employee_id=emp.id,
                                  mois=mois_cible, file_path=fpath, genere_auto=1)
            db.add(fp)
            log_salary_to_finance(db, sal, emp)
            n += 1
        except Exception as e:
            print(f"[Paie Auto] Erreur {emp.nom}: {e}")
    if n: db.commit()
    print(f"[Paie Auto] {n} fiches générées pour {mois_cible}")
