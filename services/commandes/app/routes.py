from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import SessionLocal
from app.models import Commande
from app.schemas import CommandeCreate, CommandeRead
from app.clients.catalogue import get_produit
import httpx
import pybreaker
router = APIRouter(prefix="/commandes", tags=["commandes"])


async def get_db():
    async with SessionLocal() as session:
        yield session


@router.post("", response_model=CommandeRead, status_code=201)
async def creer(data: CommandeCreate, db: AsyncSession = Depends(get_db)):
    try:
        produit = await get_produit(data.produit_id)

    except httpx.HTTPError:
        raise HTTPException(
            status_code=503,
            detail="catalogue momentanément indisponible"
        )

    except Exception as e:
        from tenacity import RetryError

        if isinstance(e, RetryError):
            raise HTTPException(
                status_code=503,
                detail="catalogue momentanément indisponible"
            )
        raise

    if produit is None:
        raise HTTPException(
            status_code=422,
            detail=f"Produit {data.produit_id} introuvable dans Catalogue"
        )

    commande = Commande(
        produit_id=data.produit_id,
        quantite=data.quantite,
        prix_unitaire=produit["prix"]
    )

    db.add(commande)
    await db.commit()
    await db.refresh(commande)

    return commande


@router.get("", response_model=list[CommandeRead])
async def lister(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Commande))
    return result.scalars().all()


@router.get("/{commande_id}", response_model=CommandeRead)
async def consulter(commande_id: int, db: AsyncSession = Depends(get_db)):
    commande = await db.get(Commande, commande_id)

    if commande is None:
        raise HTTPException(status_code=404, detail="Commande introuvable")

    return commande