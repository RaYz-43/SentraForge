from domain.services.approval_queue import ApprovalItem, ApprovalQueue, ApprovalStatus, can_transition


class InMemoryApprovalQueue(ApprovalQueue):
    def __init__(self) -> None:
        self._items: dict[str, ApprovalItem] = {}

    async def enqueue(self, item: ApprovalItem) -> None:
        self._items[item.approval_id] = item

    async def list_pending(self) -> list[ApprovalItem]:
        return [item for item in self._items.values() if item.status == ApprovalStatus.PENDING]

    async def get(self, approval_id: str) -> ApprovalItem | None:
        return self._items.get(approval_id)

    async def approve(self, approval_id: str) -> bool:
        item = self._items.get(approval_id)
        if item is None or not can_transition(item.status, ApprovalStatus.APPROVED):
            return False
        item.status = ApprovalStatus.APPROVED
        self._items[approval_id] = item
        return True

    async def reject(self, approval_id: str) -> bool:
        item = self._items.get(approval_id)
        if item is None or not can_transition(item.status, ApprovalStatus.REJECTED):
            return False
        item.status = ApprovalStatus.REJECTED
        self._items[approval_id] = item
        return True

    async def mark_executed(self, approval_id: str) -> bool:
        item = self._items.get(approval_id)
        if item is None or not can_transition(item.status, ApprovalStatus.EXECUTED):
            return False
        item.status = ApprovalStatus.EXECUTED
        self._items[approval_id] = item
        return True
