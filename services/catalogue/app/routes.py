from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy import select

from app.db import SessionLocal
from app.models import Produit
from app.schemas import ProduitCreate, ProduitRead
from app.security import exiger_role

router = APIRouter(prefix="/produits", tags=["produits"])


@router.get("", response_model=list[ProduitRead])
async def lister():
    async with SessionLocal() as session:
        result = await session.execute(select(Produit))
        return result.scalars().all()


@router.get("/{produit_id}", response_model=ProduitRead)
async def consulter(produit_id: int):
    async with SessionLocal() as session:
        produit = await session.get(Produit, produit_id)
        if produit is None:
            raise HTTPException(status_code=404, detail="Produit introuvable")
        return produit


@router.post("", response_model=ProduitRead, status_code=201)
async def creer(
    produit: ProduitCreate,
    user: dict = Depends(exiger_role("admin"))
):
    async with SessionLocal() as session:
        nouveau = Produit(**produit.model_dump())
        session.add(nouveau)
        await session.commit()
        await session.refresh(nouveau)
        return nouveau


@router.put("/{produit_id}", response_model=ProduitRead)
async def modifier(
    produit_id: int,
    produit: ProduitCreate,
    user: dict = Depends(exiger_role("admin"))
):
    async with SessionLocal() as session:
        produit_db = await session.get(Produit, produit_id)
        if produit_db is None:
            raise HTTPException(status_code=404, detail="Produit introuvable")

        produit_db.nom = produit.nom
        produit_db.prix = produit.prix
        produit_db.stock = produit.stock

        await session.commit()
        await session.refresh(produit_db)
        return produit_db


@router.delete("/{produit_id}", status_code=204)
async def supprimer(
    produit_id: int,
    user: dict = Depends(exiger_role("admin"))
):
    async with SessionLocal() as session:
        produit = await session.get(Produit, produit_id)
        if produit is None:
            raise HTTPException(status_code=404, detail="Produit introuvable")

        await session.delete(produit)
        await session.commit()