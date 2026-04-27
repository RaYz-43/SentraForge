from dataclasses import dataclass

from domain.entities.incident import Severity


@dataclass(slots=True)
class PolicyDecision:
    allowed: bool
    mode: str
    reason: str


class ResponsePolicyEngine:
    """Policy gate for automated remediation actions."""

    def evaluate(self, severity: Severity, detection_confidence: float, action: str) -> PolicyDecision:
        high_risk_actions = {
            "disable_suspect_accounts_and_force_mfa_reset",
            "isolate_host_and_open_investigation",
        }

        if severity == Severity.CRITICAL:
            return PolicyDecision(
                allowed=False,
                mode="human_approval_required",
                reason="Critical incidents require human approval before remediation",
            )

        if severity == Severity.HIGH and action in high_risk_actions:
            return PolicyDecision(
                allowed=False,
                mode="human_approval_required",
                reason="High-severity high-risk action requires human approval",
            )

        if action in high_risk_actions and detection_confidence < 0.85:
            return PolicyDecision(
                allowed=False,
                mode="human_approval_required",
                reason="High-risk action blocked due to insufficient confidence",
            )

        return PolicyDecision(allowed=True, mode="auto", reason="Policy conditions satisfied")
