from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class AttackResult:
    attack_name: str
    phase: str
    tactic: str
    technique: str
    vulnerability: str
    detail: str
    target: str
    summary: str


@dataclass(slots=True)
class BlueResult:
    detected: bool
    confidence: float
    defense_action: str
    reason: str
    containment_scope: str
    follow_up: str
