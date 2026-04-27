from typing import Protocol

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from domain.entities.incident import Incident, IncidentStatus, Severity
from infrastructure.db.models import IncidentModel


class IncidentRepository(Protocol):
    def list_incidents(self) -> list[Incident]:
        ...

    def create_incident(self, title: str, description: str, severity: Severity, source_event_id: str) -> Incident:
        ...

    def update_status(self, incident_id: int, status: IncidentStatus) -> Incident | None:
        ...

    def count_open(self) -> int:
        ...


class SqlAlchemyIncidentRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def list_incidents(self) -> list[Incident]:
        rows = self._session.execute(select(IncidentModel).order_by(IncidentModel.created_at.desc())).scalars().all()
        return [
            Incident(
                id=row.id,
                title=row.title,
                description=row.description,
                severity=row.severity,
                status=row.status,
                source_event_id=row.source_event_id,
                created_at=row.created_at,
                updated_at=row.updated_at,
            )
            for row in rows
        ]

    def create_incident(self, title: str, description: str, severity: Severity, source_event_id: str) -> Incident:
        model = IncidentModel(title=title, description=description, severity=severity, source_event_id=source_event_id)
        self._session.add(model)
        self._session.commit()
        self._session.refresh(model)
        return Incident(
            id=model.id,
            title=model.title,
            description=model.description,
            severity=model.severity,
            status=model.status,
            source_event_id=model.source_event_id,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )

    def update_status(self, incident_id: int, status: IncidentStatus) -> Incident | None:
        model = self._session.get(IncidentModel, incident_id)
        if model is None:
            return None
        model.status = status
        self._session.commit()
        self._session.refresh(model)
        return Incident(
            id=model.id,
            title=model.title,
            description=model.description,
            severity=model.severity,
            status=model.status,
            source_event_id=model.source_event_id,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )

    def count_open(self) -> int:
        stmt = select(func.count()).select_from(IncidentModel).where(IncidentModel.status != IncidentStatus.RESOLVED)
        return int(self._session.execute(stmt).scalar_one())
