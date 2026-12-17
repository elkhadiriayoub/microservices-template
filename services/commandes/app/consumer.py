
import asyncio
import json
import logging
import os

import aio_pika

from app.db import SessionLocal
from app.models import Commande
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
            commande = await db.get(Commande, event["order_id"])

            if commande is not None:
                if key == "stock.reserved":
                    commande.statut = "RESERVED"

                elif key == "stock.rejected":
                    commande.statut = "CANCELLED"

                elif key == "payment.processed":
                    commande.statut = "PAID"

                elif key == "payment.failed":
                    commande.statut = "CANCELLED"
                    await db.commit()

                    await publier("stock.release", {
                        "message_id": mid,
                        "order_id": commande.id,
                        "produit_id": commande.produit_id,
                        "quantite": commande.quantite
                    })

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
                    "commandes", durable=True
                )

                for key in (
                    "stock.reserved",
                    "stock.rejected",
                    "payment.processed",
                    "payment.failed"
                ):
                    await queue.bind(exchange, key)

                async with queue.iterator() as iterator:
                    async for message in iterator:
                        if arret.is_set():
                            break
                        await traiter(message)

        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("Erreur Commandes Consumer")
            await asyncio.sleep(3)
