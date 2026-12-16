
import json
import uuid
import aio_pika


async def publier(routing_key: str, payload: dict):
    connexion = await aio_pika.connect(
        "amqp://guest:guest@rabbitmq/",
        timeout=2
    )

    async with connexion:
        canal = await connexion.channel()

        exchange = await canal.declare_exchange(
            "events",
            aio_pika.ExchangeType.TOPIC
        )

        message = aio_pika.Message(
            body=json.dumps({
                "message_id": str(uuid.uuid4()),
                **payload
            }).encode(),
            content_type="application/json",
        )

        await exchange.publish(message, routing_key=routing_key)
