from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime


class Permissions(BaseModel):
    clients: bool = False
    inventaire: bool = False
    factures: bool = False
    paiements: bool = False
    tickets: bool = False
    documents: bool = False
    transactions: bool = False
    transferts: bool = False


class UserCreate(BaseModel):
    full_name: str
    email: EmailStr
    password: str
    is_admin: bool = False
    is_commercial: bool = False
    permissions: Permissions = Permissions()


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    email: Optional[EmailStr] = None
    password: Optional[str] = None
    is_active: Optional[bool] = None
    is_admin: Optional[bool] = None
    is_commercial: Optional[bool] = None
    permissions: Optional[Permissions] = None


class UserResponse(BaseModel):
    id: int
    full_name: str
    email: str
    is_active: bool
    is_admin: bool
    is_commercial: bool = False
    permissions: dict
    created_at: datetime
    updated_at: Optional[datetime] = None
    class Config:
        from_attributes = True


class TokenData(BaseModel):
    email: Optional[str] = None


class Token(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse