
import asyncio
import json
import logging
import os

import aio_pika

from sqlalchemy import update
from app.db import SessionLocal
from app.models import Produit
from app.events.publisher import publier

logger = logging.getLogger(__name__)
arret = asyncio.Event()
_messages_traites = set()


async def traiter(message):
    async with message.process():
        event = json.loads(message.body)
        mid = event["message_id"]

        if mid in _messages_traites:
            return

        key = message.routing_key

        async with SessionLocal() as db:
            if key == "order.created":
                stmt = (
                    update(Produit)
                    .where(
                        Produit.id == event["produit_id"],
                        Produit.stock >= event["quantite"]
                    )
                    .values(stock=Produit.stock - event["quantite"])
                )
                result = await db.execute(stmt)
                await db.commit()

                if result.rowcount == 1:
                    await publier("stock.reserved", {
                        "message_id": mid,
                        "order_id": event["order_id"],
                        "total": event["total"]
                    })
                else:
                    await publier("stock.rejected", {
                        "message_id": mid,
                        "order_id": event["order_id"]
                    })

            elif key == "stock.release":
                await db.execute(
                    update(Produit)
                    .where(Produit.id == event["produit_id"])
                    .values(stock=Produit.stock + event["quantite"])
                )
                await db.commit()

        _messages_traites.add(mid)


async def consommer():
    url = os.environ.get(
        "RABBITMQ_URL", "amqp://guest:guest@rabbitmq/"
    )

    while not arret.is_set():
        try:
            connexion = await aio_pika.connect_robust(url)
            async with connexion:
                canal = await connexion.channel()
                exchange = await canal.declare_exchange(
                    "events", aio_pika.ExchangeType.TOPIC
                )
                queue = await canal.declare_queue(
                    "catalogue", durable=True
                )
                await queue.bind(exchange, "order.created")
                await queue.bind(exchange, "stock.release")

                async with queue.iterator() as iterator:
                    async for message in iterator:
                        if arret.is_set():
                            break
                        await traiter(message)

        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("Erreur Catalogue Consumer")
            await asyncio.sleep(3)
