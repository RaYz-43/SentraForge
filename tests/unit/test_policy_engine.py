from domain.entities.incident import Severity
from domain.services.response_policy import ResponsePolicyEngine


def test_policy_engine_blocks_high_risk_low_confidence_actions() -> None:
    engine = ResponsePolicyEngine()
    decision = engine.evaluate(
        severity=Severity.HIGH,
        detection_confidence=0.5,
        action="isolate_host_and_open_investigation",
    )
    assert decision.allowed is False
    assert decision.mode == "human_approval_required"


def test_policy_engine_allows_safe_high_confidence_actions() -> None:
    engine = ResponsePolicyEngine()
    decision = engine.evaluate(
        severity=Severity.MEDIUM,
        detection_confidence=0.99,
        action="isolate_host_and_open_investigation",
    )
    assert decision.allowed is True
    assert decision.mode == "auto"
