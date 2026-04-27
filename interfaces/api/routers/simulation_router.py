from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from application.dto.simulation_dto import LearningExplanationResponse, SimulationResultResponse, SimulationRoundResponse, SimulationStatusResponse, TriggerSimulationRequest
from application.use_cases.security_orchestrator import SecurityOrchestrator
from application.use_cases.simulation_learning import SimulationLearningService
from application.use_cases.simulation_use_cases import SimulationService
from domain.entities.user import Role
from domain.services.approval_queue import ApprovalQueue
from domain.services.response_policy import ResponsePolicyEngine
from infrastructure.ai.llm_client import build_default_llm_client
from infrastructure.db.session import get_db_session
from infrastructure.messaging.event_bus import ResilientEventBus
from infrastructure.observability.metrics import POLICY_BLOCK_COUNTER, SIMULATION_COUNTER, SIMULATION_LATENCY
from infrastructure.repositories.audit_repository import AuditRepository
from infrastructure.repositories.memory_repository import MemoryRepository
from infrastructure.repositories.simulation_repository import SimulationRepository
from infrastructure.services.agents import AdaptiveDetectionAgent, AdaptiveResponseAgent, FeedbackLearningAgent, HybridReasoningAgent, LLMDrivenAttackAgent
from interfaces.api.dependencies.auth import require_roles
from interfaces.api.dependencies.runtime import get_approval_queue, get_event_bus, get_policy_engine

router = APIRouter(prefix="/simulations", tags=["simulations"])


def build_orchestrator(bus: ResilientEventBus, policy_engine: ResponsePolicyEngine, approval_queue: ApprovalQueue, memory_repo: MemoryRepository, simulation_repo: SimulationRepository) -> SecurityOrchestrator:
    llm_client = build_default_llm_client()
    return SecurityOrchestrator(
        attack_agent=LLMDrivenAttackAgent(llm_client=llm_client),
        detection_agent=AdaptiveDetectionAgent(memory_repo=memory_repo),
        reasoning_agent=HybridReasoningAgent(llm_client=llm_client),
        response_agent=AdaptiveResponseAgent(memory_repo=memory_repo, llm_client=llm_client),
        learning_agent=FeedbackLearningAgent(),
        event_bus=bus,
        policy_engine=policy_engine,
        approval_queue=approval_queue,
        simulation_repo=simulation_repo,
    )


@router.post("/trigger", response_model=SimulationResultResponse)
async def trigger_simulation(
    payload: TriggerSimulationRequest,
    session: Session = Depends(get_db_session),
    bus: ResilientEventBus = Depends(get_event_bus),
    policy_engine: ResponsePolicyEngine = Depends(get_policy_engine),
    approval_queue: ApprovalQueue = Depends(get_approval_queue),
    analyst=Depends(require_roles(Role.ADMIN, Role.ANALYST)),
):
    memory_repo = MemoryRepository(session)
    simulation_repo = SimulationRepository(session)
    orchestrator = build_orchestrator(bus, policy_engine, approval_queue, memory_repo, simulation_repo)
    service = SimulationService(orchestrator)
    learning_service = SimulationLearningService()

    try:
        with SIMULATION_LATENCY.time():
            session_id, rounds, review, next_steps, approval_ids, prediction = await service.trigger(
                None,
                payload.severity,
                payload.rounds,
                memory_repo,
            )
            status = learning_service.train_from_memory(memory_repo)

        SIMULATION_COUNTER.inc()
        if approval_ids:
            POLICY_BLOCK_COUNTER.inc(len(approval_ids))

        try:
            AuditRepository(session).log(
                actor_user_id=analyst.id,
                action="trigger_simulation",
                target_type="session",
                target_id=session_id,
                details=f"cycles={len(rounds)}, approvals={len(approval_ids)}, csv={status.csv_path}",
            )
        except Exception:
            pass

        learning = None
        if prediction is not None:
            learning = LearningExplanationResponse(
                predicted_phase=prediction.phase,
                confidence=prediction.confidence,
                reason=prediction.reason,
                memory_signal=prediction.memory_signal,
            )

        return SimulationResultResponse(
            session_id=session_id,
            scenario="auto-selected by learning model",
            rounds=[SimulationRoundResponse(**round_item) for round_item in rounds],
            review=review,
            next_steps=next_steps,
            approval_ids=approval_ids,
            learning=learning,
            status="completed",
        )
    except Exception as exc:
        session.rollback()
        raise HTTPException(status_code=500, detail=f"Simulation trigger failed: {exc}")


@router.get("/status/{session_id}", response_model=SimulationStatusResponse)
def simulation_status(
    session_id: str,
    session: Session = Depends(get_db_session),
    _=Depends(require_roles(Role.ADMIN, Role.ANALYST, Role.VIEWER)),
):
    repo = SimulationRepository(session)
    current = repo.get_session(session_id)
    if current is None:
        raise HTTPException(status_code=404, detail="Simulation session not found")
    rounds = repo.get_rounds(session_id)
    return SimulationStatusResponse(
        session_id=current.session_id,
        scenario=current.scenario,
        status=current.status,
        rounds_completed=current.rounds_completed,
        review=current.review,
        next_steps=current.next_steps,
        created_at=current.created_at.isoformat() if current.created_at else None,
        updated_at=current.updated_at.isoformat() if current.updated_at else None,
        rounds=[SimulationRoundResponse(
            round_number=row.round_number,
            phase=row.phase,
            event_id=row.event_id,
            detected=row.detected,
            analysis=row.analysis,
            response_action=row.response_action,
            response_mode=row.response_mode,
            policy_reason=row.policy_reason,
            approval_id=row.approval_id,
            status=row.status,
        ) for row in rounds],
    )


@router.get("/training-status")
def training_status(
    _=Depends(require_roles(Role.ADMIN, Role.ANALYST, Role.VIEWER)),
):
    learning_service = SimulationLearningService()
    return learning_service.get_training_status()
