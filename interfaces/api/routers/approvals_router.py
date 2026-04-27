from fastapi import APIRouter, Depends, HTTPException

from application.dto.approval_dto import ApprovalDecisionResponse, ApprovalItemResponse
from domain.entities.user import Role
from domain.services.approval_queue import ApprovalQueue
from interfaces.api.dependencies.auth import require_roles
from interfaces.api.dependencies.runtime import get_approval_queue

router = APIRouter(prefix="/approvals", tags=["approvals"])


@router.get("", response_model=list[ApprovalItemResponse])
async def list_pending_approvals(
    queue: ApprovalQueue = Depends(get_approval_queue),
    _=Depends(require_roles(Role.ADMIN, Role.ANALYST)),
):
    rows = await queue.list_pending()
    return [
        ApprovalItemResponse(
            approval_id=row.approval_id,
            event_id=row.event_id,
            proposed_action=row.proposed_action,
            reason=row.reason,
            requested_at=row.requested_at,
            status=row.status.value,
        )
        for row in rows
    ]


@router.post("/{approval_id}/approve", response_model=ApprovalDecisionResponse)
async def approve_action(
    approval_id: str,
    queue: ApprovalQueue = Depends(get_approval_queue),
    _=Depends(require_roles(Role.ADMIN, Role.ANALYST)),
):
    approved = await queue.approve(approval_id)
    if not approved:
        raise HTTPException(status_code=404, detail="Approval item not found or invalid transition")
    return ApprovalDecisionResponse(approval_id=approval_id, status="approved")


@router.post("/{approval_id}/reject", response_model=ApprovalDecisionResponse)
async def reject_action(
    approval_id: str,
    queue: ApprovalQueue = Depends(get_approval_queue),
    _=Depends(require_roles(Role.ADMIN, Role.ANALYST)),
):
    rejected = await queue.reject(approval_id)
    if not rejected:
        raise HTTPException(status_code=404, detail="Approval item not found or invalid transition")
    return ApprovalDecisionResponse(approval_id=approval_id, status="rejected")


@router.post("/{approval_id}/execute", response_model=ApprovalDecisionResponse)
async def execute_action(
    approval_id: str,
    queue: ApprovalQueue = Depends(get_approval_queue),
    _=Depends(require_roles(Role.ADMIN, Role.ANALYST)),
):
    executed = await queue.mark_executed(approval_id)
    if not executed:
        raise HTTPException(status_code=404, detail="Approval item not found or invalid transition")
    return ApprovalDecisionResponse(approval_id=approval_id, status="executed")
