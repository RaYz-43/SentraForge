import json
from datetime import datetime

from redis.asyncio import Redis

from domain.services.approval_queue import ApprovalItem, ApprovalQueue, ApprovalStatus, can_transition


class RedisApprovalQueue(ApprovalQueue):
    def __init__(self, redis_client: Redis, queue_key: str = "sentraforge.approvals") -> None:
        self._redis = redis_client
        self._queue_key = queue_key

    async def enqueue(self, item: ApprovalItem) -> None:
        payload = {
            "approval_id": item.approval_id,
            "event_id": item.event_id,
            "proposed_action": item.proposed_action,
            "reason": item.reason,
            "requested_at": item.requested_at.isoformat(),
            "status": item.status.value,
        }
        await self._redis.hset(self._queue_key, item.approval_id, json.dumps(payload))

    async def list_pending(self) -> list[ApprovalItem]:
        rows = await self._redis.hgetall(self._queue_key)
        items: list[ApprovalItem] = []
        for raw in rows.values():
            payload = json.loads(raw)
            status = ApprovalStatus(payload["status"])
            if status != ApprovalStatus.PENDING:
                continue
            items.append(
                ApprovalItem(
                    approval_id=payload["approval_id"],
                    event_id=payload["event_id"],
                    proposed_action=payload["proposed_action"],
                    reason=payload["reason"],
                    requested_at=datetime.fromisoformat(payload["requested_at"]),
                    status=status,
                )
            )
        return items

    async def get(self, approval_id: str) -> ApprovalItem | None:
        raw = await self._redis.hget(self._queue_key, approval_id)
        if raw is None:
            return None
        payload = json.loads(raw)
        return ApprovalItem(
            approval_id=payload["approval_id"],
            event_id=payload["event_id"],
            proposed_action=payload["proposed_action"],
            reason=payload["reason"],
            requested_at=datetime.fromisoformat(payload["requested_at"]),
            status=ApprovalStatus(payload["status"]),
        )

    async def _transition(self, approval_id: str, target_status: ApprovalStatus) -> bool:
        current = await self.get(approval_id)
        if current is None or not can_transition(current.status, target_status):
            return False
        payload = {
            "approval_id": current.approval_id,
            "event_id": current.event_id,
            "proposed_action": current.proposed_action,
            "reason": current.reason,
            "requested_at": current.requested_at.isoformat(),
            "status": target_status.value,
        }
        await self._redis.hset(self._queue_key, approval_id, json.dumps(payload))
        return True

    async def approve(self, approval_id: str) -> bool:
        return await self._transition(approval_id, ApprovalStatus.APPROVED)

    async def reject(self, approval_id: str) -> bool:
        return await self._transition(approval_id, ApprovalStatus.REJECTED)

    async def mark_executed(self, approval_id: str) -> bool:
        return await self._transition(approval_id, ApprovalStatus.EXECUTED)
