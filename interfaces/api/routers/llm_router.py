from fastapi import APIRouter, Depends

from application.dto.llm_dto import LLMHealthResponse
from infrastructure.ai.llm_client import build_default_llm_client

router = APIRouter(prefix="/llm", tags=["llm"])


@router.get("/health", response_model=list[LLMHealthResponse])
async def llm_health() -> list[LLMHealthResponse]:
    client = build_default_llm_client()
    health = await client.health()
    return [LLMHealthResponse(provider=item.provider, healthy=item.healthy, detail=item.detail) for item in health]
