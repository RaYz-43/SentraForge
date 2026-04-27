import asyncio
import json
import logging

from redis.asyncio import Redis
from redis.exceptions import ResponseError

from core.config import get_settings

logger = logging.getLogger(__name__)


async def process_event(payload: dict) -> None:
    logger.info(
        "processed security event",
        extra={
            "event_id": payload.get("event_id"),
            "event_type": payload.get("event_type"),
            "source": payload.get("source"),
        },
    )


async def _ensure_group(redis_client: Redis, stream_name: str, group_name: str) -> None:
    try:
        await redis_client.xgroup_create(name=stream_name, groupname=group_name, id="0", mkstream=True)
    except ResponseError as exc:
        if "BUSYGROUP" not in str(exc):
            raise


async def _reclaim_pending(redis_client: Redis, stream_name: str, group_name: str, consumer_name: str) -> None:
    pending = await redis_client.xpending_range(
        name=stream_name,
        groupname=group_name,
        min="-",
        max="+",
        count=10,
    )
    if not pending:
        return

    message_ids = [entry["message_id"] for entry in pending if entry.get("time_since_delivered", 0) > 60000]
    if not message_ids:
        return

    reclaimed = await redis_client.xclaim(
        name=stream_name,
        groupname=group_name,
        consumername=consumer_name,
        min_idle_time=60000,
        message_ids=message_ids,
    )

    for message_id, fields in reclaimed:
        raw = fields.get("event")
        if raw is None:
            await redis_client.xack(stream_name, group_name, message_id)
            continue
        payload = json.loads(raw)
        await process_event(payload)
        await redis_client.xack(stream_name, group_name, message_id)


async def redis_stream_worker(stop_event: asyncio.Event) -> None:
    settings = get_settings()
    redis_client = Redis.from_url(settings.redis_url, decode_responses=True)
    stream_name = settings.redis_stream_name
    group_name = settings.redis_consumer_group
    consumer_name = settings.redis_consumer_name

    await _ensure_group(redis_client, stream_name, group_name)

    while not stop_event.is_set():
        try:
            await _reclaim_pending(redis_client, stream_name, group_name, consumer_name)

            result = await redis_client.xreadgroup(
                groupname=group_name,
                consumername=consumer_name,
                streams={stream_name: ">"},
                count=10,
                block=1000,
            )
            if not result:
                continue

            for stream, messages in result:
                for message_id, fields in messages:
                    raw = fields.get("event")
                    if raw is None:
                        await redis_client.xack(stream, group_name, message_id)
                        continue

                    payload = json.loads(raw)
                    await process_event(payload)
                    await redis_client.xack(stream, group_name, message_id)

        except Exception as exc:  # pragma: no cover
            logger.warning("redis worker loop error", extra={"error": str(exc)})
            await asyncio.sleep(1)

    await redis_client.close()
