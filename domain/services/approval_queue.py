from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class ApprovalStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXECUTED = "executed"


@dataclass(slots=True)
class ApprovalItem:
    approval_id: str
    event_id: str
    proposed_action: str
    reason: str
    requested_at: datetime
    status: ApprovalStatus


def can_transition(current: ApprovalStatus, target: ApprovalStatus) -> bool:
    allowed: dict[ApprovalStatus, set[ApprovalStatus]] = {
        ApprovalStatus.PENDING: {ApprovalStatus.APPROVED, ApprovalStatus.REJECTED},
        ApprovalStatus.APPROVED: {ApprovalStatus.EXECUTED},
        ApprovalStatus.REJECTED: set(),
        ApprovalStatus.EXECUTED: set(),
    }
    return target in allowed[current]


class ApprovalQueue(ABC):
    @abstractmethod
    async def enqueue(self, item: ApprovalItem) -> None:
        raise NotImplementedError

    @abstractmethod
    async def list_pending(self) -> list[ApprovalItem]:
        raise NotImplementedError

    @abstractmethod
    async def get(self, approval_id: str) -> ApprovalItem | None:
        raise NotImplementedError

    @abstractmethod
    async def approve(self, approval_id: str) -> bool:
        raise NotImplementedError

    @abstractmethod
    async def reject(self, approval_id: str) -> bool:
        raise NotImplementedError

    @abstractmethod
    async def mark_executed(self, approval_id: str) -> bool:
        raise NotImplementedError
