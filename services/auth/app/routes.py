from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from passlib.context import CryptContext
from datetime import datetime, timedelta, timezone
import jwt
import os

from app.db import SessionLocal
from app.models import Utilisateur
from app.schemas import UtilisateurCreate, TokenResponse

router = APIRouter(tags=["Authentification"])

pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")
SECRET = os.environ["JWT_SECRET"]

if not SECRET or len(SECRET) < 32:
    raise RuntimeError("JWT_SECRET manquant ou trop court")


async def get_db():
    async with SessionLocal() as db:
        yield db


def creer_token(user: Utilisateur) -> str:
    payload = {
        "sub": str(user.id),
        "role": user.role,
        "exp": datetime.now(timezone.utc) + timedelta(hours=8),
    }
    return jwt.encode(payload, SECRET, algorithm="HS256")


@router.post("/register", status_code=201)
async def register(
    data: UtilisateurCreate,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Utilisateur).where(Utilisateur.email == data.email)
    )
    if result.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Email déjà utilisé")

    user = Utilisateur(
        email=data.email,
        mot_de_passe_hache=pwd.hash(data.mot_de_passe),
        role="client",
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    return {"id": user.id, "email": user.email, "role": user.role}


@router.post("/token", response_model=TokenResponse)
async def login(
    data: UtilisateurCreate,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Utilisateur).where(Utilisateur.email == data.email)
    )
    user = result.scalar_one_or_none()

    if user is None or not pwd.verify(
        data.mot_de_passe, user.mot_de_passe_hache
    ):
        raise HTTPException(status_code=401, detail="Email ou mot de passe incorrect")

    return {
        "access_token": creer_token(user),
        "token_type": "bearer",
    }
