from pydantic import BaseModel, Field

from domain.entities.incident import Severity


class TriggerSimulationRequest(BaseModel):
    severity: Severity = Severity.MEDIUM
    rounds: int = Field(default=3, ge=1, le=10)


class SimulationRoundResponse(BaseModel):
    round_number: int
    phase: str
    event_id: str
    detected: bool
    analysis: str
    response_action: str
    response_mode: str
    policy_reason: str
    approval_id: str | None = None
    status: str
    target: str | None = None
    detail: str | None = None
    round_name: str | None = None
    tactic: str | None = None
    vulnerability: str | None = None


class LearningExplanationResponse(BaseModel):
    predicted_phase: str
    confidence: float
    reason: str
    memory_signal: str


class SimulationResultResponse(BaseModel):
    session_id: str
    scenario: str
    rounds: list[SimulationRoundResponse]
    review: str
    next_steps: str
    approval_ids: list[str] = []
    learning: LearningExplanationResponse | None = None
    status: str = "completed"


class SimulationStatusResponse(BaseModel):
    session_id: str
    scenario: str
    status: str
    rounds_completed: int
    review: str
    next_steps: str
    created_at: str | None = None
    updated_at: str | None = None
    rounds: list[SimulationRoundResponse] = []
