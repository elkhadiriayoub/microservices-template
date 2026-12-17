
import asyncio
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from app.consumer import arret, consommer

app = FastAPI(title="Service Catalogue")


@app.get("/health", tags=["monitoring"])
async def health():
    return {"status": "ok", "service": "catalogue"}


try:
    from app.routes import router
    app.include_router(router)
except ImportError:
    pass


@asynccontextmanager
async def lifespan(_app: FastAPI):
    task = None
    if os.environ.get("CONSOMMATEUR_ACTIF", "1") != "0":
        task = asyncio.create_task(consommer())
    yield
    if task is not None:
        arret.set()
        task.cancel()
        await asyncio.wait([task], timeout=10)


app.router.lifespan_context = lifespan
