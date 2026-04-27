import pytest

from domain.services.approval_queue import ApprovalItem, ApprovalStatus
from infrastructure.messaging.in_memory_approval_queue import InMemoryApprovalQueue


@pytest.mark.asyncio
async def test_approval_queue_state_machine() -> None:
    queue = InMemoryApprovalQueue()
    from datetime import UTC, datetime

    item = ApprovalItem(
        approval_id="a1",
        event_id="e1",
        proposed_action="isolate_host_and_open_investigation",
        reason="requires human review",
        requested_at=datetime.now(UTC),
        status=ApprovalStatus.PENDING,
    )
    await queue.enqueue(item)

    approved = await queue.approve("a1")
    assert approved is True

    executed = await queue.mark_executed("a1")
    assert executed is True

    rejected_after_executed = await queue.reject("a1")
    assert rejected_after_executed is False


@pytest.mark.asyncio
async def test_approval_queue_reject_transition() -> None:
    queue = InMemoryApprovalQueue()
    from datetime import UTC, datetime

    item = ApprovalItem(
        approval_id="a2",
        event_id="e2",
        proposed_action="disable_suspect_accounts_and_force_mfa_reset",
        reason="requires human review",
        requested_at=datetime.now(UTC),
        status=ApprovalStatus.PENDING,
    )
    await queue.enqueue(item)
    rejected = await queue.reject("a2")
    assert rejected is True
    assert await queue.approve("a2") is False
