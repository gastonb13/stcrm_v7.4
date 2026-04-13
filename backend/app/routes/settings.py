import os
import uuid
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from app.database import get_db
from app.models.settings import CompanySettings
from app.utils.auth import get_current_user, get_current_admin
from app.models.user import User
from app.config import settings

router = APIRouter(prefix="/settings", tags=["Parametres"])


class SettingsUpdate(BaseModel):
    company_name: Optional[str] = None
    company_address: Optional[str] = None
    company_phone: Optional[str] = None
    company_email: Optional[str] = None
    company_website: Optional[str] = None
    tax_number: Optional[str] = None
    rne: Optional[str] = None
    bank_name: Optional[str] = None
    bank_rib: Optional[str] = None
    bank_iban: Optional[str] = None
    invoice_footer: Optional[str] = None
    currency: Optional[str] = None


class SettingsResponse(BaseModel):
    id: int
    company_name: str
    company_address: Optional[str] = None
    company_phone: Optional[str] = None
    company_email: Optional[str] = None
    company_website: Optional[str] = None
    company_logo_path: Optional[str] = None
    tax_number: Optional[str] = None
    rne: Optional[str] = None
    bank_name: Optional[str] = None
    bank_rib: Optional[str] = None
    bank_iban: Optional[str] = None
    invoice_footer: Optional[str] = None
    currency: str

    class Config:
        from_attributes = True


def get_or_create_settings(db: Session) -> CompanySettings:
    s = db.query(CompanySettings).first()
    if not s:
        s = CompanySettings(company_name="Mon Entreprise", currency="TND")
        db.add(s)
        db.commit()
        db.refresh(s)
    return s


@router.get("/", response_model=SettingsResponse)
def get_settings(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_or_create_settings(db)


@router.put("/", response_model=SettingsResponse)
def update_settings(
    data: SettingsUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    s = get_or_create_settings(db)
    for key, value in data.model_dump(exclude_unset=True).items():
        if value is not None:
            setattr(s, key, value)
    db.commit()
    db.refresh(s)
    return s


@router.post("/logo")
async def upload_logo(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    allowed = ["image/jpeg", "image/png", "image/jpg", "image/svg+xml"]
    if file.content_type not in allowed:
        raise HTTPException(status_code=400, detail="Format non autorise. JPG, PNG uniquement.")

    logo_dir = os.path.join(settings.UPLOAD_DIR, "logo")
    os.makedirs(logo_dir, exist_ok=True)
    ext = file.filename.split(".")[-1]
    filename = f"logo.{ext}"
    path = os.path.join(logo_dir, filename)

    content = await file.read()
    with open(path, "wb") as f:
        f.write(content)

    s = get_or_create_settings(db)
    s.company_logo_path = path
    db.commit()

    return {"message": "Logo uploade", "path": path}