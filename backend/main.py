import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.config import settings
from app.database import Base, engine, SessionLocal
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
from app.routes.finance     import router as finance_router
from app.routes.vente       import router as vente_router

Base.metadata.create_all(bind=engine)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Sync finance au démarrage
    db = SessionLocal()
    try:
        from app.utils.finance_sync import sync_all_payments, sync_all_salaries
        sync_all_payments(db)
        sync_all_salaries(db)
    except Exception as e:
        print(f"[Startup] Finance sync: {e}")
    finally:
        db.close()

    # Scheduler fiches de paie auto (1er du mois)
    try:
        from apscheduler.schedulers.asyncio import AsyncIOScheduler
        from apscheduler.triggers.cron import CronTrigger
        scheduler = AsyncIOScheduler()
        def _monthly():
            db2 = SessionLocal()
            try:
                from app.utils.finance_sync import generate_monthly_fiches
                generate_monthly_fiches(db2)
            except Exception as ex:
                print(f"[Scheduler] {ex}")
            finally:
                db2.close()
        scheduler.add_job(_monthly, CronTrigger(day=1, hour=6, minute=0))
        scheduler.start()
        app.state.scheduler = scheduler
        print("[Scheduler] Actif — fiches de paie auto le 1er/mois")
    except ImportError:
        print("[Scheduler] pip install apscheduler")
    except Exception as e:
        print(f"[Scheduler] {e}")

    yield

    if hasattr(app.state, "scheduler"):
        app.state.scheduler.shutdown()

app = FastAPI(title="STCRM API", version="7.4.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for d in [
    settings.UPLOAD_DIR,
    os.path.join("uploads", "employes"),
    os.path.join("uploads", "logo"),
    os.path.join("uploads", "backups"),
]:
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
app.include_router(finance_router)
app.include_router(vente_router)

@app.get("/")
def root():
    return {"message": "STCRM API v7.4"}
