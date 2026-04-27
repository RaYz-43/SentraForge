import json
import logging
from collections import defaultdict
from dataclasses import asdict
from typing import Awaitable, Callable

from redis.asyncio import Redis

from domain.entities.event import SecurityEvent
from domain.services.event_bus import EventBus

EventHandler = Callable[[SecurityEvent], Awaitable[None]]


class InMemoryEventBus(EventBus):
    def __init__(self) -> None:
        self._subscribers: dict[str, list[EventHandler]] = defaultdict(list)

    def subscribe(self, event_type: str, handler: EventHandler) -> None:
        self._subscribers[event_type].append(handler)

    async def publish(self, event: SecurityEvent) -> None:
        for handler in self._subscribers.get(event.event_type, []):
            await handler(event)


class RedisEventBus(EventBus):
    def __init__(self, redis_client: Redis, stream_name: str = "sentraforge.events") -> None:
        self._redis = redis_client
        self._stream = stream_name
        self._logger = logging.getLogger(__name__)

    async def publish(self, event: SecurityEvent) -> None:
        payload = asdict(event)
        payload["created_at"] = event.created_at.isoformat()
        await self._redis.xadd(self._stream, {"event": json.dumps(payload)})


class ResilientEventBus(EventBus):
    """Primary bus with transparent fallback to local in-memory bus."""

    def __init__(self, primary: EventBus, fallback: EventBus) -> None:
        self._primary = primary
        self._fallback = fallback
        self._logger = logging.getLogger(__name__)

    async def publish(self, event: SecurityEvent) -> None:
        try:
            await self._primary.publish(event)
        except Exception as exc:  # pragma: no cover - resilience branch
            self._logger.warning("Primary event bus failed, using fallback", extra={"error": str(exc)})
            await self._fallback.publish(event)
