from redis.asyncio import Redis

from core.config import get_settings
from domain.services.approval_queue import ApprovalQueue
from domain.services.response_policy import ResponsePolicyEngine
from infrastructure.messaging.approval_queue import RedisApprovalQueue
from infrastructure.messaging.event_bus import InMemoryEventBus, RedisEventBus, ResilientEventBus
from infrastructure.messaging.in_memory_approval_queue import InMemoryApprovalQueue


async def get_event_bus() -> ResilientEventBus:
    settings = get_settings()
    redis_client = Redis.from_url(settings.redis_url, decode_responses=True)
    return ResilientEventBus(primary=RedisEventBus(redis_client), fallback=InMemoryEventBus())


def get_policy_engine() -> ResponsePolicyEngine:
    return ResponsePolicyEngine()


async def get_approval_queue() -> ApprovalQueue:
    settings = get_settings()
    redis_client = Redis.from_url(settings.redis_url, decode_responses=True)
    return RedisApprovalQueue(redis_client) if settings.redis_url else InMemoryApprovalQueue()
