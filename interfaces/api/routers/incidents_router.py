from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from application.dto.incident_dto import CreateIncidentRequest, IncidentResponse, UpdateIncidentStatusRequest
from application.use_cases.incident_use_cases import IncidentService
from domain.entities.user import Role
from infrastructure.db.session import get_db_session
from infrastructure.repositories.audit_repository import AuditRepository
from infrastructure.repositories.incident_repository import SqlAlchemyIncidentRepository
from interfaces.api.dependencies.auth import require_roles

router = APIRouter(prefix="/incidents", tags=["incidents"])


@router.get("", response_model=list[IncidentResponse])
def list_incidents(
    session: Session = Depends(get_db_session),
    _=Depends(require_roles(Role.ADMIN, Role.ANALYST, Role.VIEWER)),
):
    service = IncidentService(SqlAlchemyIncidentRepository(session))
    rows = service.list_all()
    return [
        IncidentResponse(
            id=row.id,
            title=row.title,
            description=row.description,
            severity=row.severity,
            status=row.status,
            source_event_id=row.source_event_id,
        )
        for row in rows
    ]


@router.post("", response_model=IncidentResponse)
def create_incident(
    payload: CreateIncidentRequest,
    session: Session = Depends(get_db_session),
    analyst=Depends(require_roles(Role.ADMIN, Role.ANALYST)),
):
    service = IncidentService(SqlAlchemyIncidentRepository(session))
    row = service.create(payload.title, payload.description, payload.severity, payload.source_event_id)
    AuditRepository(session).log(
        actor_user_id=analyst.id,
        action="create_incident",
        target_type="incident",
        target_id=str(row.id),
        details=f"incident severity {row.severity.value}",
    )
    return IncidentResponse(
        id=row.id,
        title=row.title,
        description=row.description,
        severity=row.severity,
        status=row.status,
        source_event_id=row.source_event_id,
    )


@router.patch("/{incident_id}/status", response_model=IncidentResponse)
def update_status(
    incident_id: int,
    payload: UpdateIncidentStatusRequest,
    session: Session = Depends(get_db_session),
    analyst=Depends(require_roles(Role.ADMIN, Role.ANALYST)),
):
    service = IncidentService(SqlAlchemyIncidentRepository(session))
    row = service.update_status(incident_id, payload.status)
    if row is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    AuditRepository(session).log(
        actor_user_id=analyst.id,
        action="update_incident_status",
        target_type="incident",
        target_id=str(row.id),
        details=f"new status {row.status.value}",
    )
    return IncidentResponse(
        id=row.id,
        title=row.title,
        description=row.description,
        severity=row.severity,
        status=row.status,
        source_event_id=row.source_event_id,
    )
