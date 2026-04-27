import pytest

from application.use_cases.security_orchestrator import SecurityOrchestrator
from domain.entities.incident import Severity
from domain.services.response_policy import ResponsePolicyEngine
from infrastructure.messaging.event_bus import InMemoryEventBus
from infrastructure.messaging.in_memory_approval_queue import InMemoryApprovalQueue
from infrastructure.services.agents import (
    AutomatedResponseAgent,
    FeedbackLearningAgent,
    HybridReasoningAgent,
    RuleBasedDetectionAgent,
    SimpleAttackAgent,
)


@pytest.mark.asyncio
async def test_simulation_cycle_runs_end_to_end() -> None:
    orchestrator = SecurityOrchestrator(
        attack_agent=SimpleAttackAgent(),
        detection_agent=RuleBasedDetectionAgent(),
        reasoning_agent=HybridReasoningAgent(),
        response_agent=AutomatedResponseAgent(),
        learning_agent=FeedbackLearningAgent(),
        event_bus=InMemoryEventBus(),
        policy_engine=ResponsePolicyEngine(),
        approval_queue=InMemoryApprovalQueue(),
    )

    event, detected, analysis, response, mode, reason, approval_id = await orchestrator.run_simulation_cycle(
        "credential stuffing attempt",
        severity=Severity.MEDIUM,
    )

    assert event.event_type == "attack.simulated"
    assert detected is True
    assert "Likely ATT&CK-aligned" in analysis
    assert response in {
        "disable_suspect_accounts_and_force_mfa_reset",
        "isolate_host_and_open_investigation",
        "escalate_to_human_analyst",
    }
    assert mode in {"auto", "human_approval_required"}
    assert len(reason) > 0
    if mode == "human_approval_required":
        assert approval_id is not None
