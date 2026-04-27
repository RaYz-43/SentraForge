from sqlalchemy import func, select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from domain.entities.incident import Severity
from infrastructure.db.models import IncidentModel, MemoryModel


class MemoryRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def _table_has_column(self, column_name: str) -> bool:
        try:
            result = self._session.execute(
                text(
                    """
                    SELECT 1
                    FROM information_schema.columns
                    WHERE table_name = 'incident_memory'
                      AND column_name = :column_name
                    LIMIT 1
                    """
                ),
                {"column_name": column_name},
            ).first()
            return result is not None
        except SQLAlchemyError:
            self._session.rollback()
            return False

    def _get_or_create_incident_id(self, summary: str, session_id: str) -> int:
        incident = self._session.query(IncidentModel).order_by(IncidentModel.created_at.desc()).first()
        if incident is not None:
            return incident.id
        model = IncidentModel(
            title="Purple-team learning event",
            description=summary,
            severity=Severity.MEDIUM,
            source_event_id=session_id,
        )
        self._session.add(model)
        self._session.flush()
        return model.id

    def save(self, session_id: str, round_number: int, category: str, summary: str, outcome: str, bias_score: float) -> None:
        try:
            incident_id = self._get_or_create_incident_id(summary, session_id)
            if self._table_has_column("session_id"):
                row = MemoryModel(
                    session_id=session_id,
                    round_number=round_number,
                    category=category,
                    summary=summary,
                    outcome=outcome,
                    bias_score=bias_score,
                )
                self._session.add(row)
            else:
                self._session.execute(
                    text(
                        """
                        INSERT INTO incident_memory (incident_id, summary, embedding_ref, created_at)
                        VALUES (:incident_id, :summary, :embedding_ref, NOW())
                        """
                    ),
                    {"incident_id": incident_id, "summary": summary, "embedding_ref": session_id},
                )
            self._session.commit()
        except SQLAlchemyError:
            self._session.rollback()

    def export_rows(self, limit: int = 1000) -> list[dict[str, object]]:
        try:
            if self._table_has_column("session_id"):
                rows = self._session.query(MemoryModel).order_by(MemoryModel.created_at.desc()).limit(limit).all()
                return [
                    {
                        "session_id": row.session_id,
                        "round_number": row.round_number,
                        "category": row.category,
                        "summary": row.summary,
                        "outcome": row.outcome,
                        "bias_score": row.bias_score,
                        "created_at": row.created_at.isoformat() if row.created_at else "",
                    }
                    for row in rows
                ]
            rows = self._session.execute(text("SELECT id, incident_id, summary, embedding_ref, created_at FROM incident_memory ORDER BY created_at DESC LIMIT :limit"), {"limit": limit}).mappings().all()
            return [
                {
                    "session_id": str(row.get("embedding_ref", "")),
                    "round_number": 0,
                    "category": "legacy_memory",
                    "summary": str(row.get("summary", "")),
                    "outcome": "legacy",
                    "bias_score": 0.0,
                    "created_at": row.get("created_at").isoformat() if row.get("created_at") else "",
                }
                for row in rows
            ]
        except SQLAlchemyError:
            self._session.rollback()
            return []

    def count_sessions(self) -> int:
        try:
            if self._table_has_column("session_id"):
                stmt = select(func.count(func.distinct(MemoryModel.session_id)))
                return int(self._session.execute(stmt).scalar_one())
            stmt = text("SELECT COUNT(DISTINCT embedding_ref) FROM incident_memory")
            return int(self._session.execute(stmt).scalar_one() or 0)
        except SQLAlchemyError:
            self._session.rollback()
            return 0

    def count_rows(self) -> int:
        try:
            if self._table_has_column("session_id"):
                stmt = select(func.count()).select_from(MemoryModel)
                return int(self._session.execute(stmt).scalar_one())
            stmt = text("SELECT COUNT(*) FROM incident_memory")
            return int(self._session.execute(stmt).scalar_one() or 0)
        except SQLAlchemyError:
            self._session.rollback()
            return 0
