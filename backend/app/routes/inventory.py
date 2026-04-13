from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional
from app.database import get_db
from app.models.inventory import Categorie, Produit, Lot, Serie, SerieStatut
from app.schemas.inventory import (
    CategorieCreate, CategorieResponse,
    ProduitCreate, ProduitUpdate, ProduitResponse, ProduitListResponse,
    LotCreate, LotResponse, LotSummaryResponse,
    SerieUpdate, SerieResponse, SerieListResponse,
)
from app.utils.auth import get_current_user
from app.models.user import User

router = APIRouter(prefix="/inventaire", tags=["Inventaire"])


# ─── CATEGORIES ──────────────────────────────────────────

@router.post("/categories", response_model=CategorieResponse)
def create_categorie(
    cat_in: CategorieCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    existing = db.query(Categorie).filter(Categorie.nom == cat_in.nom).first()
    if existing:
        raise HTTPException(status_code=400, detail="Catégorie déjà existante")
    cat = Categorie(**cat_in.model_dump())
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return cat


@router.get("/categories", response_model=list[CategorieResponse])
def get_categories(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return db.query(Categorie).all()


@router.delete("/categories/{cat_id}")
def delete_categorie(
    cat_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    cat = db.query(Categorie).filter(Categorie.id == cat_id).first()
    if not cat:
        raise HTTPException(status_code=404, detail="Catégorie introuvable")
    db.delete(cat)
    db.commit()
    return {"message": "Catégorie supprimée"}


# ─── PRODUITS ────────────────────────────────────────────

@router.post("/produits", response_model=ProduitResponse)
def create_produit(
    produit_in: ProduitCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if produit_in.reference:
        existing = db.query(Produit).filter(Produit.reference == produit_in.reference).first()
        if existing:
            raise HTTPException(status_code=400, detail="Référence déjà utilisée")
    produit = Produit(**produit_in.model_dump())
    db.add(produit)
    db.commit()
    db.refresh(produit)
    return produit


@router.get("/produits", response_model=ProduitListResponse)
def get_produits(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: Optional[str] = Query(None),
    categorie_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Produit)
    if search:
        query = query.filter(
            Produit.nom.ilike(f"%{search}%") |
            Produit.reference.ilike(f"%{search}%") |
            Produit.description.ilike(f"%{search}%")
        )
    if categorie_id:
        query = query.filter(Produit.categorie_id == categorie_id)

    total = query.count()
    produits = query.offset((page - 1) * page_size).limit(page_size).all()
    return {"total": total, "page": page, "page_size": page_size, "results": produits}


@router.get("/produits/{produit_id}", response_model=ProduitResponse)
def get_produit(
    produit_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    produit = db.query(Produit).filter(Produit.id == produit_id).first()
    if not produit:
        raise HTTPException(status_code=404, detail="Produit introuvable")
    return produit


@router.put("/produits/{produit_id}", response_model=ProduitResponse)
def update_produit(
    produit_id: int,
    produit_in: ProduitUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    produit = db.query(Produit).filter(Produit.id == produit_id).first()
    if not produit:
        raise HTTPException(status_code=404, detail="Produit introuvable")
    for key, value in produit_in.model_dump(exclude_unset=True).items():
        setattr(produit, key, value)
    db.commit()
    db.refresh(produit)
    return produit


@router.delete("/produits/{produit_id}")
def delete_produit(
    produit_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    produit = db.query(Produit).filter(Produit.id == produit_id).first()
    if not produit:
        raise HTTPException(status_code=404, detail="Produit introuvable")
    db.delete(produit)
    db.commit()
    return {"message": "Produit supprimé"}


# ─── LOTS ────────────────────────────────────────────────

@router.post("/lots", response_model=LotSummaryResponse)
def create_lot(
    lot_in: LotCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    produit = db.query(Produit).filter(Produit.id == lot_in.produit_id).first()
    if not produit:
        raise HTTPException(status_code=404, detail="Produit introuvable")

    debut = int(lot_in.kit_debut)
    fin = int(lot_in.kit_fin)
    quantite = (fin - debut) + 1
    pad = len(lot_in.kit_fin)

    lot = Lot(
        produit_id=lot_in.produit_id,
        kit_debut=lot_in.kit_debut,
        kit_fin=lot_in.kit_fin,
        quantite=quantite,
        date_lot=lot_in.date_lot,
        notes=lot_in.notes,
    )
    db.add(lot)
    db.flush()

    series = [
        Serie(
            lot_id=lot.id,
            produit_id=lot_in.produit_id,
            numero=str(i).zfill(pad),
            statut=SerieStatut.disponible,
        )
        for i in range(debut, fin + 1)
    ]
    db.bulk_save_objects(series)
    db.commit()
    db.refresh(lot)

    return {
        **lot.__dict__,
        "total_disponible": quantite,
        "total_transfere": 0,
        "total_injecte": 0,
    }


@router.get("/lots", response_model=list[LotSummaryResponse])
def get_lots(
    produit_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Lot)
    if produit_id:
        query = query.filter(Lot.produit_id == produit_id)
    lots = query.all()

    result = []
    for lot in lots:
        series = lot.series
        result.append({
            **lot.__dict__,
            "total_disponible": sum(1 for s in series if s.statut == SerieStatut.disponible),
            "total_transfere": sum(1 for s in series if s.statut == SerieStatut.transfere),
            "total_injecte": sum(1 for s in series if s.statut == SerieStatut.injecte),
        })
    return result


@router.get("/lots/{lot_id}", response_model=LotResponse)
def get_lot_detail(
    lot_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    lot = db.query(Lot).filter(Lot.id == lot_id).first()
    if not lot:
        raise HTTPException(status_code=404, detail="Lot introuvable")
    return lot


@router.delete("/lots/{lot_id}")
def delete_lot(
    lot_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    lot = db.query(Lot).filter(Lot.id == lot_id).first()
    if not lot:
        raise HTTPException(status_code=404, detail="Lot introuvable")
    db.delete(lot)
    db.commit()
    return {"message": "Lot et toutes ses séries supprimés"}


# ─── SERIES ──────────────────────────────────────────────

@router.get("/series", response_model=SerieListResponse)
def get_series(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    search: Optional[str] = Query(None),
    lot_id: Optional[int] = Query(None),
    produit_id: Optional[int] = Query(None),
    statut: Optional[SerieStatut] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Serie)
    if search:
        query = query.filter(Serie.numero.ilike(f"%{search}%"))
    if lot_id:
        query = query.filter(Serie.lot_id == lot_id)
    if produit_id:
        query = query.filter(Serie.produit_id == produit_id)
    if statut:
        query = query.filter(Serie.statut == statut)

    total = query.count()
    series = query.offset((page - 1) * page_size).limit(page_size).all()
    return {"total": total, "page": page, "page_size": page_size, "results": series}


@router.get("/series/{serie_id}", response_model=SerieResponse)
def get_serie(
    serie_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    serie = db.query(Serie).filter(Serie.id == serie_id).first()
    if not serie:
        raise HTTPException(status_code=404, detail="Série introuvable")
    return serie


@router.put("/series/{serie_id}", response_model=SerieResponse)
def update_serie(
    serie_id: int,
    serie_in: SerieUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    serie = db.query(Serie).filter(Serie.id == serie_id).first()
    if not serie:
        raise HTTPException(status_code=404, detail="Série introuvable")
    for key, value in serie_in.model_dump(exclude_unset=True).items():
        setattr(serie, key, value)
    db.commit()
    db.refresh(serie)
    return serie


@router.get("/series/search/{numero}", response_model=SerieResponse)
def search_serie_by_numero(
    numero: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    serie = db.query(Serie).filter(Serie.numero == numero).first()
    if not serie:
        raise HTTPException(status_code=404, detail="Série introuvable")
    return serie