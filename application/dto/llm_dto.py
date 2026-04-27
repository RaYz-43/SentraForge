from pydantic import BaseModel


class LLMHealthResponse(BaseModel):
    provider: str
    healthy: bool
    detail: str
