import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
import httpx
import pybreaker
from tenacity import RetryError

from app.db import SessionLocal
from app.models import Commande
from app.schemas import CommandeCreate, CommandeRead
from app.clients.catalogue import get_produit
from app.events.publisher import publier
from app.security import utilisateur_courant

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/commandes", tags=["commandes"])


async def get_db():
    async with SessionLocal() as session:
        yield session


@router.post("", response_model=CommandeRead, status_code=201)
async def creer(
    data: CommandeCreate,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(utilisateur_courant)
):
    try:
        produit = await get_produit(data.produit_id)
    except (httpx.HTTPError, RetryError, pybreaker.CircuitBreakerError):
        raise HTTPException(
            status_code=503,
            detail="catalogue momentanément indisponible"
        )

    if produit is None:
        raise HTTPException(
            status_code=422,
            detail=f"Produit {data.produit_id} introuvable dans Catalogue"
        )

    commande = Commande(
        produit_id=data.produit_id,
        quantite=data.quantite,
        prix_unitaire=produit["prix"],
        email=data.email,
        user_id=int(user["sub"])
    )

    db.add(commande)
    await db.commit()
    await db.refresh(commande)

    try:
        await publier("order.created", {
            "order_id": commande.id,
            "produit_id": commande.produit_id,
            "quantite": commande.quantite,
            "total": commande.quantite * commande.prix_unitaire,
            "email": commande.email
        })
    except Exception as e:
        logger.warning("Échec publication RabbitMQ : %s", e)

    return commande


@router.get("", response_model=list[CommandeRead])
async def lister(
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(utilisateur_courant)
):
    query = select(Commande)

    if user.get("role") != "admin":
        query = query.where(Commande.user_id == int(user["sub"]))

    result = await db.execute(query)
    return result.scalars().all()


@router.get("/{commande_id}", response_model=CommandeRead)
async def consulter(
    commande_id: int,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(utilisateur_courant)
):
    commande = await db.get(Commande, commande_id)

    if commande is None:
        raise HTTPException(status_code=404, detail="Commande introuvable")

    if (
        user.get("role") != "admin"
        and commande.user_id != int(user["sub"])
    ):
        raise HTTPException(status_code=403, detail="Accès interdit")

    return commandes