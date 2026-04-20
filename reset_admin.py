"""
Exécuter depuis: C:\server\stcrcm_v7.4\backend\
> python reset_admin.py

Ce script:
1. Teste si bcrypt fonctionne
2. Crée/reset l'admin avec email=admin@stcrm.com, password=admin123
3. Affiche le hash généré pour vérification
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def make_hash(password: str) -> str:
    """Hash robuste compatible tous bcrypt."""
    try:
        import bcrypt
        salt = bcrypt.gensalt(rounds=12)
        h = bcrypt.hashpw(password.encode("utf-8"), salt)
        result = h.decode("utf-8")
        # Vérifier immédiatement
        ok = bcrypt.checkpw(password.encode("utf-8"), h)
        if not ok:
            raise RuntimeError("Hash verify failed")
        return result
    except ImportError:
        pass
    try:
        from passlib.context import CryptContext
        ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")
        h = ctx.hash(password)
        ok = ctx.verify(password, h)
        if not ok:
            raise RuntimeError("passlib verify failed")
        return h
    except Exception as e:
        raise RuntimeError(f"Impossible de hasher: {e}")

def verify_hash(password: str, hashed: str) -> bool:
    try:
        import bcrypt
        return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))
    except ImportError:
        pass
    try:
        from passlib.context import CryptContext
        ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")
        return ctx.verify(password, hashed)
    except:
        return False

print("="*55)
print("  STCRM — Reset Admin")
print("="*55)

# Test hash
try:
    h = make_hash("admin123")
    ok = verify_hash("admin123", h)
    print(f"  ✓ bcrypt OK — hash: {h[:30]}...")
    if not ok:
        print("  ✗ Verify FAILED — problème bcrypt")
        sys.exit(1)
except Exception as e:
    print(f"  ✗ Erreur hash: {e}")
    print("  Installez: pip install bcrypt")
    sys.exit(1)

# DB
try:
    from app.database import SessionLocal
    from app.models.user import User
    db = SessionLocal()

    email = "admin@stcrm.com"
    existing = db.query(User).filter(User.email == email).first()

    all_perms = {
        "clients":True,"inventaire":True,"factures":True,"paiements":True,
        "tickets":True,"documents":True,"transactions":True,"finance":True,
        "employes":True,"ressources":True,"ventes":True
    }

    hashed = make_hash("admin123")

    if existing:
        existing.hashed_password = hashed
        existing.is_admin = True
        existing.is_active = True
        existing.permissions = all_perms
        db.commit()
        print(f"  ✓ Admin mis à jour: {email}")
    else:
        u = User(
            full_name="Admin STCRM",
            email=email,
            hashed_password=hashed,
            is_admin=True,
            is_active=True,
            permissions=all_perms,
        )
        db.add(u); db.commit()
        print(f"  ✓ Admin créé: {email}")

    # Vérification finale
    u2 = db.query(User).filter(User.email == email).first()
    ok = verify_hash("admin123", u2.hashed_password)
    print(f"  ✓ Vérification login: {'OK' if ok else 'ÉCHEC'}")
    db.close()

    print()
    print(f"  Email:     {email}")
    print(f"  Password:  admin123")
    print()
    print("  Redémarrez le backend puis connectez-vous.")

except Exception as e:
    print(f"  ✗ Erreur DB: {e}")
    import traceback; traceback.print_exc()
