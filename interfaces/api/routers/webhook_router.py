from fastapi import APIRouter, Depends, HTTPException, status

from application.dto.approval_dto import ApprovalDecisionResponse
from application.dto.webhook_dto import ExecutionWebhookRequest
from domain.services.approval_queue import ApprovalQueue
from interfaces.api.dependencies.runtime import get_approval_queue
from interfaces.api.dependencies.webhook import verify_execution_webhook

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


@router.post("/execution-complete", response_model=ApprovalDecisionResponse)
async def execution_complete(
    payload: ExecutionWebhookRequest,
    _: None = Depends(verify_execution_webhook),
    queue: ApprovalQueue = Depends(get_approval_queue),
):
    if payload.execution_status != "success":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Execution failed; approval not marked executed")

    ok = await queue.mark_executed(payload.approval_id)
    if not ok:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Approval not found or invalid transition")

    return ApprovalDecisionResponse(approval_id=payload.approval_id, status="executed")
