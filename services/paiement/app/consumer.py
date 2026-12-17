
import asyncio
import json
import logging
import os

import aio_pika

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

        if event["total"] > 1000:
            await publier("payment.failed", {
                "message_id": mid,
                "order_id": event["order_id"]
            })
            logger.info("Paiement refusé : commande %s", event["order_id"])
        else:
            await publier("payment.processed", {
                "message_id": mid,
                "order_id": event["order_id"]
            })
            logger.info("Paiement accepté : commande %s", event["order_id"])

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
                queue = await canal.declare_queue("paiement", durable=True)
                await queue.bind(exchange, "stock.reserved")

                async with queue.iterator() as iterator:
                    async for message in iterator:
                        if arret.is_set():
                            break
                        await traiter(message)

        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("Erreur Payment Consumer")
            await asyncio.sleep(3)
