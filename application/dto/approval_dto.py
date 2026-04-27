from datetime import datetime

from pydantic import BaseModel


class ApprovalItemResponse(BaseModel):
    approval_id: str
    event_id: str
    proposed_action: str
    reason: str
    requested_at: datetime
    status: str


class ApprovalDecisionResponse(BaseModel):
    approval_id: str
    status: str
