import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.config import settings
from app.database import Base, engine
from app.routes.auth import router as auth_router
from app.routes.client import router as client_router
from app.routes.inventory import router as inventory_router
from app.routes.invoice import router as invoice_router
from app.routes.ticket import router as ticket_router
from app.routes.document import router as document_router
from app.routes.transaction import router as transaction_router
from app.routes.overview import router as overview_router
from app.routes.admin import router as admin_router
from app.routes.settings import router as settings_router

Base.metadata.create_all(bind=engine)

app = FastAPI(title="STCRM API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")

app.include_router(auth_router)
app.include_router(admin_router)
app.include_router(settings_router)
app.include_router(client_router)
app.include_router(overview_router)
app.include_router(inventory_router)
app.include_router(invoice_router)
app.include_router(ticket_router)
app.include_router(document_router)
app.include_router(transaction_router)


@app.get("/")
def root():
    return {"message": "STCRM API running"}