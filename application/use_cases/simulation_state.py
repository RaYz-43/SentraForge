from __future__ import annotations

from dataclasses import dataclass, field, asdict


@dataclass
class SimulationState:
    session_id: str
    cycle_number: int
    current_phase: str
    current_objective: str
    recent_red_actions: list[dict[str, object]] = field(default_factory=list)
    recent_blue_actions: list[dict[str, object]] = field(default_factory=list)
    detection_confidence: float = 0.0
    blocked_techniques: list[str] = field(default_factory=list)
    approved_actions: list[str] = field(default_factory=list)
    memory_summary: str = ""
    last_outcome: str = ""
    last_attack_name: str = ""
    last_attack_technique: str = ""
    last_blue_action: str = ""

    def snapshot(self) -> dict[str, object]:
        return asdict(self)
