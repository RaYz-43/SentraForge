from sqlalchemy import desc
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from infrastructure.db.models import SimulationRoundModel, SimulationSessionModel


class SimulationRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def create_session(self, session_id: str, scenario: str) -> None:
        try:
            row = SimulationSessionModel(session_id=session_id, scenario=scenario, status="running", rounds_completed=0)
            self._session.add(row)
            self._session.commit()
        except SQLAlchemyError:
            self._session.rollback()

    def update_session(self, session_id: str, rounds_completed: int, status: str, review: str, next_steps: str) -> None:
        try:
            row = self._session.query(SimulationSessionModel).filter_by(session_id=session_id).one_or_none()
            if row is None:
                return
            row.rounds_completed = rounds_completed
            row.status = status
            row.review = review
            row.next_steps = next_steps
            self._session.commit()
        except SQLAlchemyError:
            self._session.rollback()

    def add_round(self, session_id: str, round_number: int, phase: str, event_id: str, detected: bool, analysis: str, response_action: str, response_mode: str, policy_reason: str, approval_id: str | None, status: str) -> None:
        try:
            row = SimulationRoundModel(
                session_id=session_id,
                round_number=round_number,
                phase=phase,
                event_id=event_id,
                detected=detected,
                analysis=analysis,
                response_action=response_action,
                response_mode=response_mode,
                policy_reason=policy_reason,
                approval_id=approval_id,
                status=status,
            )
            self._session.add(row)
            self._session.commit()
        except SQLAlchemyError:
            self._session.rollback()

    def get_session(self, session_id: str):
        return self._session.query(SimulationSessionModel).filter_by(session_id=session_id).one_or_none()

    def get_rounds(self, session_id: str):
        return self._session.query(SimulationRoundModel).filter_by(session_id=session_id).order_by(desc(SimulationRoundModel.round_number)).all()

    def list_recent_sessions(self, limit: int = 10):
        return self._session.query(SimulationSessionModel).order_by(desc(SimulationSessionModel.created_at)).limit(limit).all()
