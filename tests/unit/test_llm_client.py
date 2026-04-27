import pytest

from infrastructure.ai.llm_client import FallbackLLMClient, LLMHealth, LLMResponse, LLMClient


class DummyClient(LLMClient):
    def __init__(self, should_fail: bool = False) -> None:
        self.should_fail = should_fail

    async def generate_security_analysis(self, prompt: str) -> LLMResponse:
        if self.should_fail:
            raise RuntimeError("boom")
        return LLMResponse(provider="dummy", content=f"ok:{prompt}")

    async def health(self) -> LLMHealth:
        return LLMHealth(provider="dummy", healthy=not self.should_fail, detail="ok")


@pytest.mark.asyncio
async def test_fallback_llm_client_uses_first_working_provider() -> None:
    client = FallbackLLMClient([DummyClient(should_fail=True), DummyClient(should_fail=False)])
    response = await client.generate_security_analysis("test prompt")
    assert response.provider == "dummy"
    assert response.content == "ok:test prompt"


@pytest.mark.asyncio
async def test_fallback_llm_client_health_reports_all_providers() -> None:
    client = FallbackLLMClient([DummyClient(should_fail=True), DummyClient(should_fail=False)])
    health = await client.health()
    assert len(health) == 2
    assert health[0].healthy is False
    assert health[1].healthy is True
