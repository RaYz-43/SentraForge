from __future__ import annotations

from dataclasses import dataclass
from typing import Literal
import json

import httpx

from core.config import get_settings


@dataclass(slots=True)
class LLMResponse:
    provider: str
    content: str


@dataclass(slots=True)
class LLMHealth:
    provider: str
    healthy: bool
    detail: str


class LLMClient:
    async def generate_security_analysis(self, prompt: str) -> LLMResponse:
        raise NotImplementedError

    async def health(self) -> LLMHealth:
        raise NotImplementedError


class OllamaClient(LLMClient):
    def __init__(self, model: str) -> None:
        settings = get_settings()
        self._base_url = settings.ollama_base_url.rstrip("/")
        self._model = model

    async def generate_security_analysis(self, prompt: str) -> LLMResponse:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.post(
                f"{self._base_url}/api/generate",
                json={"model": self._model, "prompt": prompt, "stream": False},
            )
            resp.raise_for_status()
            data = resp.json()
            return LLMResponse(provider=f"ollama:{self._model}", content=str(data.get("response", "")).strip())

    async def health(self) -> LLMHealth:
        async with httpx.AsyncClient(timeout=5) as client:
            resp = await client.get(f"{self._base_url}/api/tags")
            resp.raise_for_status()
        return LLMHealth(provider=f"ollama:{self._model}", healthy=True, detail="reachable")


class GeminiClient(LLMClient):
    def __init__(self) -> None:
        settings = get_settings()
        self._api_key = settings.gemini_api_key
        self._model = settings.gemini_model

    async def generate_security_analysis(self, prompt: str) -> LLMResponse:
        if not self._api_key:
            raise RuntimeError("Gemini API key not configured")

        endpoint = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self._model}:generateContent?key={self._api_key}"
        )

        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.post(
                endpoint,
                json={"contents": [{"parts": [{"text": prompt}]}]},
            )
            resp.raise_for_status()
            data = resp.json()

        candidates = data.get("candidates", [])
        if not candidates:
            raise RuntimeError("Gemini returned no candidates")

        parts = candidates[0].get("content", {}).get("parts", [])
        text = "\n".join(str(p.get("text", "")) for p in parts).strip()
        return LLMResponse(provider=f"gemini:{self._model}", content=text)

    async def health(self) -> LLMHealth:
        return LLMHealth(provider=f"gemini:{self._model}", healthy=bool(self._api_key), detail="api_key_present" if self._api_key else "missing_api_key")


class FallbackLLMClient(LLMClient):
    def __init__(self, providers: list[LLMClient]) -> None:
        self._providers = providers

    async def generate_security_analysis(self, prompt: str) -> LLMResponse:
        errors: list[str] = []
        for provider in self._providers:
            try:
                return await provider.generate_security_analysis(prompt)
            except Exception as exc:
                errors.append(str(exc))
        raise RuntimeError("All LLM providers failed: " + " | ".join(errors))

    async def generate_json(self, prompt: str, fallback: dict[str, object] | None = None) -> dict[str, object]:
        response = await self.generate_security_analysis(prompt)
        return self.parse_json(response.content, fallback=fallback)

    def parse_json(self, content: str, fallback: dict[str, object] | None = None) -> dict[str, object]:
        try:
            cleaned = content.strip()
            if cleaned.startswith("```"):
                cleaned = cleaned.strip("`")
            return json.loads(cleaned)
        except Exception:
            return fallback or {}

    async def health(self) -> list[LLMHealth]:
        return [await provider.health() for provider in self._providers]


def build_default_llm_client() -> FallbackLLMClient:
    settings = get_settings()
    order = [item.strip() for item in settings.llm_provider_order.split(",") if item.strip()]

    providers: list[LLMClient] = []
    for key in order:
        if key == "ollama_llama3":
            providers.append(OllamaClient(settings.ollama_llama3_model))
        elif key == "ollama_qwen":
            providers.append(OllamaClient(settings.ollama_qwen_model))
        elif key == "gemini":
            providers.append(GeminiClient())

    if not providers:
        providers.append(OllamaClient(settings.ollama_llama3_model))

    return FallbackLLMClient(providers)
