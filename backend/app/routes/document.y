import os
import uuid
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from typing import Optional
from app.database import get_db
from app.models.document import Document, DocumentType
from app.models.transaction import TransactionType
from app.schemas.document import DocumentResponse, DocumentListResponse
from app.utils.auth import get_current_user
from app.utils.transaction_logger import log_transaction
from app.models.user import User
from app.config import settings

router = APIRouter(prefix="/documents", tags=["Documents"])

ALLOWED_TYPES = [
    "application/pdf",
    "image/jpeg",
    "image/png",
    "image/jpg",
    "application/msword",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
]


@router.post("/", response_model=DocumentResponse)
async def upload_document(
    client_id: int = Form(...),
    nom: str = Form(...),
    type: DocumentType = Form(DocumentType.autre),
    notes: Optional[str] = Form(None),
    fichier: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if fichier.content_type not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"Type de fichier non autorisé. Autorisés: PDF, JPG, PNG, DOC, DOCX"
        )

    ext = fichier.filename.split(".")[-1]
    fichier_nom = f"{uuid.uuid4()}.{ext}"
    client_dir = os.path.join(settings.UPLOAD_DIR, f"client_{client_id}")
    os.makedirs(client_dir, exist_ok=True)
    fichier_path = os.path.join(client_dir, fichier_nom)

    content = await fichier.read()
    with open(fichier_path, "wb") as f:
        f.write(content)

    document = Document(
        client_id=client_id,
        nom=nom,
        type=type,
        fichier_path=fichier_path,
        fichier_nom_original=fichier.filename,
        fichier_taille=len(content),
        fichier_type=fichier.content_type,
        notes=notes,
    )
    db.add(document)
    db.flush()

    log_transaction(
        db=db,
        client_id=client_id,
        type=TransactionType.document_ajoute,
        description=f"Document ajouté : {nom} ({fichier.filename})",
        user_id=current_user.id,
        reference_id=document.id,
        reference_type="document",
    )

    db.commit()
    db.refresh(document)
    return document


@router.get("/", response_model=DocumentListResponse)
def get_documents(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    client_id: Optional[int] = Query(None),
    type: Optional[DocumentType] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Document)
    if client_id:
        query = query.filter(Document.client_id == client_id)
    if type:
        query = query.filter(Document.type == type)

    total = query.count()
    documents = query.order_by(Document.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return {"total": total, "page": page, "page_size": page_size, "results": documents}


@router.get("/{document_id}", response_model=DocumentResponse)
def get_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document introuvable")
    return document


@router.get("/{document_id}/telecharger")
def telecharger_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document introuvable")
    if not os.path.exists(document.fichier_path):
        raise HTTPException(status_code=404, detail="Fichier physique introuvable")
    return FileResponse(
        path=document.fichier_path,
        filename=document.fichier_nom_original,
        media_type=document.fichier_type,
    )


@router.delete("/{document_id}")
def delete_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document introuvable")

    if os.path.exists(document.fichier_path):
        os.remove(document.fichier_path)

    log_transaction(
        db=db,
        client_id=document.client_id,
        type=TransactionType.document_supprime,
        description=f"Document supprimé : {document.nom}",
        user_id=current_user.id,
        reference_id=document.id,
        reference_type="document",
    )

    db.delete(document)
    db.commit()
    return {"message": "Document supprimé"}