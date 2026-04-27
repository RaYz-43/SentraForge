from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4
import json

from domain.entities.event import SecurityEvent
from domain.services.agent_protocols import (
    AttackAgent,
    DetectionAgent,
    LearningAgent,
    ReasoningAgent,
    ResponseAgent,
)
from infrastructure.ai.llm_client import FallbackLLMClient
from infrastructure.repositories.memory_repository import MemoryRepository
from application.use_cases.simulation_prompts import BLUE_TEAM_PROMPT, RED_TEAM_PROMPT, REASONING_PROMPT


RED_ATTACK_KEYS = {"attack_name", "phase", "tactic", "technique", "vulnerability", "detail", "target", "summary"}
BLUE_RESPONSE_KEYS = {"detected", "confidence", "defense_action", "reason", "containment_scope", "follow_up"}


def _extract_json_object(text: str) -> dict[str, object]:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise ValueError("no JSON object found")
    return json.loads(cleaned[start : end + 1])


def _extract_nonempty_text_fields(parsed: dict[str, object]) -> int:
    total = 0
    for value in parsed.values():
        if isinstance(value, str) and value.strip() and value.strip().lower() not in {"unknown", "n/a", "none", "null", "generic"}:
            total += 1
    return total


def _normalize_text(value: object, default: str) -> str:
    text = str(value).strip()
    return text if text and text.lower() not in {"unknown", "n/a", "none", "null", "generic"} else default


def _normalize_attack(parsed: dict[str, object], fallback: dict[str, object]) -> dict[str, object]:
    data = {**fallback, **parsed}
    data["attack_name"] = _normalize_text(data.get("attack_name"), str(fallback["attack_name"]))
    data["phase"] = _normalize_text(data.get("phase"), str(fallback["phase"]))
    data["tactic"] = _normalize_text(data.get("tactic"), str(fallback["tactic"]))
    data["technique"] = _normalize_text(data.get("technique"), str(fallback["technique"]))
    data["vulnerability"] = _normalize_text(data.get("vulnerability"), str(fallback["vulnerability"]))
    data["detail"] = _normalize_text(data.get("detail"), str(fallback["detail"]))
    data["target"] = _normalize_text(data.get("target"), str(fallback["target"]))
    data["summary"] = _normalize_text(data.get("summary"), str(fallback["summary"]))
    return data


def _normalize_blue(parsed: dict[str, object], fallback: dict[str, object]) -> dict[str, object]:
    data = {**fallback, **parsed}
    detected_value = str(data.get("detected", fallback["detected"]))
    data["detected"] = detected_value.lower() in {"true", "1", "yes", "y"}
    try:
        confidence = float(data.get("confidence", fallback["confidence"]))
    except Exception:
        confidence = float(fallback["confidence"])
    data["confidence"] = max(0.0, min(1.0, confidence))
    data["defense_action"] = _normalize_text(data.get("defense_action"), str(fallback["defense_action"]))
    data["reason"] = _normalize_text(data.get("reason"), str(fallback["reason"]))
    data["containment_scope"] = _normalize_text(data.get("containment_scope"), str(fallback["containment_scope"]))
    data["follow_up"] = _normalize_text(data.get("follow_up"), str(fallback["follow_up"]))
    return data


async def _generate_valid_json(llm: FallbackLLMClient | None, prompt: str, keys: set[str], fallback: dict[str, object], retries: int = 2, min_meaningful_fields: int = 4) -> dict[str, object]:
    if llm is None:
        return fallback
    last_error = None
    for attempt in range(retries + 1):
        try:
            request = prompt if attempt == 0 else f"{prompt}\n\nYour previous answer was invalid or too vague. Return ONLY valid JSON containing: {', '.join(sorted(keys))}."
            response = await llm.generate_security_analysis(request)
            parsed = _extract_json_object(response.content)
            if not keys.issubset(parsed.keys()):
                raise ValueError("missing required keys")
            if _extract_nonempty_text_fields(parsed) < min_meaningful_fields:
                raise ValueError("too vague")
            return parsed
        except Exception as exc:
            last_error = exc
    _ = last_error
    return fallback


class LLMDrivenAttackAgent(AttackAgent):
    def __init__(self, llm_client: FallbackLLMClient | None = None) -> None:
        self._llm = llm_client

    async def simulate(self, scenario: str) -> SecurityEvent:
        scenario = scenario or "auto-selected adaptive purple-team exercise"
        prompt = RED_TEAM_PROMPT.format(scenario=scenario)

        fallback = {
            "attack_name": "Credential stuffing",
            "phase": "initial_access",
            "tactic": "credential_stuffing",
            "technique": "brute force login",
            "vulnerability": "weak authentication",
            "detail": "credential stuffing against exposed service",
            "target": "vpn portal",
            "summary": "Red team simulated credential stuffing against exposed service.",
        }

        parsed = await _generate_valid_json(self._llm, prompt, RED_ATTACK_KEYS, fallback)
        data = _normalize_attack(parsed, fallback)

        return SecurityEvent(
            event_id=str(uuid4()),
            event_type="attack.simulated",
            source="red-team-ai",
            payload={
                "scenario": scenario,
                "name": data["attack_name"],
                "phase": data["phase"],
                "tactic": data["tactic"],
                "technique": data["technique"],
                "vulnerability": data["vulnerability"],
                "target": data["target"],
                "detail": data["detail"],
                "actor": "red-team",
                "summary": data["summary"],
                "timestamp": datetime.now(UTC).isoformat(),
            },
        )


class RuleBasedDetectionAgent(DetectionAgent):
    async def detect(self, event: SecurityEvent) -> bool:
        scenario = str(event.payload.get("scenario", "")).lower()
        phase = str(event.payload.get("phase", "")).lower()
        keywords = ["credential", "exfiltration", "privilege", "ransomware", "bruteforce", "phishing", "lateral"]
        return any(word in scenario for word in keywords) or phase in {"initial_access", "execution", "defense_evasion", "privilege_escalation"}


class HybridReasoningAgent(ReasoningAgent):
    def __init__(self, llm_client: FallbackLLMClient | None = None) -> None:
        self._llm = llm_client

    async def analyze(self, event: SecurityEvent) -> str:
        scenario = str(event.payload.get("scenario", "unknown"))
        phase = str(event.payload.get("phase", "unknown"))
        prompt = REASONING_PROMPT.format(scenario=scenario, phase=phase, event=event.payload)

        if self._llm is not None:
            try:
                response = await self._llm.generate_security_analysis(prompt)
                if response.content:
                    return f"[{response.provider}] {response.content}"
            except Exception:
                pass

        return f"Likely ATT&CK-aligned malicious behavior in phase '{phase}' for scenario '{scenario}'. Recommend containment and credential reset."


class AdaptiveDetectionAgent(DetectionAgent):
    def __init__(self, memory_repo: MemoryRepository | None = None) -> None:
        self._memory_repo = memory_repo

    async def detect(self, event: SecurityEvent) -> bool:
        scenario = str(event.payload.get("scenario", "")).lower()
        phase = str(event.payload.get("phase", "")).lower()
        memory_bias = 0
        if self._memory_repo is not None:
            memory_bias = min(self._memory_repo.count_rows(), 10)
        baseline = any(word in scenario for word in ["credential", "phishing", "exfiltration", "privilege", "lateral"])
        return baseline or phase in {"initial_access", "execution", "defense_evasion", "privilege_escalation"} or memory_bias >= 5


class AdaptiveResponseAgent(ResponseAgent):
    def __init__(self, memory_repo: MemoryRepository | None = None, llm_client: FallbackLLMClient | None = None) -> None:
        self._memory_repo = memory_repo
        self._llm = llm_client

    async def respond(self, event: SecurityEvent, analysis: str) -> str:
        scenario = str(event.payload.get("scenario", "unknown"))
        phase = str(event.payload.get("phase", "unknown"))
        memory_rows = self._memory_repo.count_rows() if self._memory_repo is not None else 0
        prompt = BLUE_TEAM_PROMPT.format(event=event.payload, analysis=analysis, memory_rows=memory_rows, phase=phase, scenario=scenario)
        fallback = {
            "detected": True,
            "confidence": 0.8,
            "defense_action": "contain_host",
            "reason": "policy conditions satisfied",
            "containment_scope": "host",
            "follow_up": "monitor and preserve evidence",
        }
        parsed = await _generate_valid_json(self._llm, prompt, BLUE_RESPONSE_KEYS, fallback)
        data = _normalize_blue(parsed, fallback)
        if data["detected"]:
            return str(data["defense_action"])

        if memory_rows >= 10 and phase in {"persistence", "lateral_movement", "defense_evasion"}:
            return "contain_host_and_isolate_segment"
        if "credential" in scenario.lower() or phase == "initial_access":
            return "disable_suspect_accounts_and_force_mfa_reset"
        if phase in {"defense_evasion", "privilege_escalation", "lateral_movement"}:
            return "isolate_host_and_open_investigation"
        return "contain_host_and_increase_monitoring"


class FeedbackLearningAgent(LearningAgent):
    async def learn(self, event: SecurityEvent, outcome: str) -> None:
        _ = event
        _ = outcome
        return None
