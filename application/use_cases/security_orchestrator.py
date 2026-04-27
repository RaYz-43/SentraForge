from datetime import UTC, datetime
from uuid import uuid4
import json

from domain.entities.event import SecurityEvent
from domain.entities.incident import Severity
from domain.services.agent_protocols import (
    AttackAgent,
    DetectionAgent,
    LearningAgent,
    ReasoningAgent,
    ResponseAgent,
)

from domain.services.approval_queue import ApprovalItem, ApprovalQueue, ApprovalStatus
from domain.services.event_bus import EventBus
from domain.services.response_policy import ResponsePolicyEngine
from infrastructure.repositories.memory_repository import MemoryRepository
from infrastructure.repositories.simulation_repository import SimulationRepository
from application.use_cases.simulation_learning import SimulationLearningService, LearningPrediction
from application.use_cases.simulation_state import SimulationState


class SecurityOrchestrator:
    def __init__(
        self,
        attack_agent: AttackAgent,
        detection_agent: DetectionAgent,
        reasoning_agent: ReasoningAgent,
        response_agent: ResponseAgent,
        learning_agent: LearningAgent,
        event_bus: EventBus,
        policy_engine: ResponsePolicyEngine,
        approval_queue: ApprovalQueue,
        learning_service: SimulationLearningService | None = None,
        simulation_repo: SimulationRepository | None = None,
    ) -> None:
        self._attack = attack_agent
        self._detect = detection_agent
        self._reason = reasoning_agent
        self._respond = response_agent
        self._learn = learning_agent
        self._event_bus = event_bus
        self._policy_engine = policy_engine
        self._approval_queue = approval_queue
        self._learning_service = learning_service or SimulationLearningService()
        self._simulation_repo = simulation_repo

    async def run_simulation_cycle(
        self, scenario: str | None, severity: Severity = Severity.MEDIUM, rounds: int = 3, memory_repo: MemoryRepository | None = None
    ) -> tuple[str, list[dict[str, object]], str, str, list[str], LearningPrediction | None]:
        session_id = str(uuid4())
        round_results: list[dict[str, object]] = []
        approval_ids: list[str] = []
        response_summary = ""
        learning_points: list[str] = []
        prediction: LearningPrediction | None = None
        memory_summary = ""

        if self._simulation_repo is not None:
            self._simulation_repo.create_session(session_id=session_id, scenario=scenario or "adaptive purple-team exercise")

        if memory_repo is not None:
            self._learning_service.train_from_memory(memory_repo)
            memory_summary = f"memory_rows={memory_repo.count_rows()}, sessions={memory_repo.count_sessions()}"

        state = SimulationState(
            session_id=session_id,
            cycle_number=0,
            current_phase="initial_access",
            current_objective=scenario or "adaptive purple-team exercise",
            memory_summary=memory_summary,
        )

        for round_number in range(1, rounds + 1):
            state.cycle_number = round_number
            state.current_objective = scenario or f"cycle {round_number} adaptive simulation"
            state.memory_summary = memory_summary

            attack_event = await self._attack.simulate(json.dumps(state.snapshot()))
            attack_event.payload["session_id"] = session_id
            attack_event.payload["round_number"] = round_number
            attack_event.payload["phase"] = attack_event.payload.get("phase", "initial_access")
            attack_event.payload["state"] = state.snapshot()
            attack_event.payload["round_name"] = attack_event.payload.get("name", f"attack_{round_number}")

            detected = await self._detect.detect(attack_event)
            analysis = await self._reason.analyze(attack_event)
            blue_response = await self._respond.respond(attack_event, analysis)
            confidence = 0.95 if detected else 0.4
            decision = self._policy_engine.evaluate(severity=severity, detection_confidence=confidence, action=blue_response)

            approval_id: str | None = None
            final_action = blue_response
            if not decision.allowed:
                approval_id = str(uuid4())
                approval_ids.append(approval_id)
                await self._approval_queue.enqueue(
                    ApprovalItem(
                        approval_id=approval_id,
                        event_id=attack_event.event_id,
                        proposed_action=blue_response,
                        reason=decision.reason,
                        requested_at=datetime.now(UTC),
                        status=ApprovalStatus.PENDING,
                    )
                )
                final_action = "escalate_to_human_analyst"

            blue_event = SecurityEvent(
                event_id=str(uuid4()),
                event_type="defense.response",
                source="blue-team-ai",
                payload={
                    "session_id": session_id,
                    "round_number": round_number,
                    "scenario": state.current_objective,
                    "phase": "blue_response",
                    "actor": "blue-team",
                    "detected": detected,
                    "analysis": analysis,
                    "response_action": final_action,
                    "policy_reason": decision.reason,
                    "timestamp": datetime.now(UTC).isoformat(),
                },
            )

            learning_summary = (
                f"Cycle {round_number}: {attack_event.payload.get('name', attack_event.payload.get('phase'))} -> {final_action}; "
                f"detected={detected}; confidence={decision.mode}."
            )
            learning_event = SecurityEvent(
                event_id=str(uuid4()),
                event_type="learning.review",
                source="learning-agent",
                payload={
                    "session_id": session_id,
                    "round_number": round_number,
                    "scenario": state.current_objective,
                    "phase": "lessons_learned",
                    "actor": "learning-agent",
                    "summary": learning_summary,
                    "timestamp": datetime.now(UTC).isoformat(),
                },
            )

            if memory_repo is not None:
                bias_score = 1.0 if detected else -1.0
                category = "successful_detection" if detected else "missed_detection"
                memory_repo.save(
                    session_id=session_id,
                    round_number=round_number,
                    category=category,
                    summary=learning_summary,
                    outcome=final_action,
                    bias_score=bias_score,
                )
                memory_summary = f"memory_rows={memory_repo.count_rows()}, sessions={memory_repo.count_sessions()}"
                state.memory_summary = memory_summary

            if self._simulation_repo is not None:
                self._simulation_repo.add_round(
                    session_id=session_id,
                    round_number=round_number,
                    phase=str(attack_event.payload.get("phase", "initial_access")),
                    event_id=attack_event.event_id,
                    detected=detected,
                    analysis=analysis,
                    response_action=final_action,
                    response_mode=decision.mode,
                    policy_reason=decision.reason,
                    approval_id=approval_id,
                    status="approved" if approval_id is None else "pending_approval",
                )
                self._simulation_repo.update_session(
                    session_id=session_id,
                    rounds_completed=round_number,
                    status="completed" if round_number == rounds else "running",
                    review=" | ".join(learning_points + [learning_summary]),
                    next_steps=f"Continue monitoring for {final_action}; improve response playbook based on cycles completed.",
                )

            await self._learn.learn(attack_event, final_action)
            await self._event_bus.publish(attack_event)
            await self._event_bus.publish(blue_event)
            await self._event_bus.publish(learning_event)

            round_results.append(
                {
                    "round_number": round_number,
                    "phase": attack_event.payload.get("phase", "initial_access"),
                    "event_id": attack_event.event_id,
                    "detected": detected,
                    "analysis": analysis,
                    "response_action": final_action,
                    "response_mode": decision.mode,
                    "policy_reason": decision.reason,
                    "approval_id": approval_id,
                    "status": "approved" if approval_id is None else "pending_approval",
                    "target": attack_event.payload.get("target"),
                    "detail": attack_event.payload.get("detail"),
                    "round_name": attack_event.payload.get("name"),
                    "tactic": attack_event.payload.get("tactic"),
                }
            )
            response_summary = final_action
            learning_points.append(learning_summary)

            state.recent_red_actions.append(attack_event.payload)
            state.recent_blue_actions.append(
                {
                    "response_action": final_action,
                    "policy_reason": decision.reason,
                    "detected": detected,
                    "analysis": analysis,
                }
            )
            state.last_outcome = final_action
            state.last_attack_name = str(attack_event.payload.get("name", ""))
            state.last_attack_technique = str(attack_event.payload.get("technique", ""))
            state.last_blue_action = final_action
            state.current_phase = str(attack_event.payload.get("phase", "initial_access"))
            state.detection_confidence = confidence
            state.approved_actions.append(final_action)

            if round_number == 1:
                prediction = self._learning_service.predict_next_phase(
                    {
                        "scenario": state.current_objective,
                        "severity": str(severity.value if hasattr(severity, 'value') else severity),
                        "round_number": round_number,
                        "phase": state.current_phase,
                        "detected": detected,
                    }
                )

        review = " | ".join(learning_points)
        next_steps = f"Continue monitoring for {response_summary}; improve response playbook based on cycles completed."
        if self._simulation_repo is not None:
            self._simulation_repo.update_session(
                session_id=session_id,
                rounds_completed=rounds,
                status="completed",
                review=review,
                next_steps=next_steps,
            )
        return session_id, round_results, review, next_steps, approval_ids, prediction
