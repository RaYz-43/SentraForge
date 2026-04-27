from pydantic import BaseModel, Field


class ExecutionWebhookRequest(BaseModel):
    approval_id: str = Field(min_length=2, max_length=200)
    execution_status: str = Field(pattern="^(success|failed)$")
    execution_reference: str | None = Field(default=None, max_length=200)
