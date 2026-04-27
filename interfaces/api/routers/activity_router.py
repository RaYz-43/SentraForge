from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from domain.entities.user import Role
from infrastructure.db.models import AuditLogModel, EventModel, IncidentModel, MetricModel
from infrastructure.db.session import get_db_session
from interfaces.api.dependencies.auth import require_roles

router = APIRouter(prefix="/activity", tags=["activity"])


@router.get("/live")
def live_feed(
    session: Session = Depends(get_db_session),
    _=Depends(require_roles(Role.ADMIN, Role.ANALYST, Role.VIEWER)),
):
    audit_rows = session.query(AuditLogModel).order_by(AuditLogModel.created_at.desc()).limit(10).all()
    event_rows = session.query(EventModel).order_by(EventModel.created_at.desc()).limit(10).all()
    incident_rows = session.query(IncidentModel).order_by(IncidentModel.updated_at.desc()).limit(10).all()

    items = []
    for row in event_rows:
        payload = row.payload if isinstance(row.payload, dict) else {}
        phase = payload.get("phase", "info")
        items.append({
            "time": row.created_at.strftime("%H:%M"),
            "title": payload.get("summary") or row.event_type,
            "detail": payload.get("scenario") or row.source,
            "tone": "danger" if phase == "initial_access" else "warn" if phase in {"execution", "defense_evasion"} else "good" if phase in {"containment", "recovery"} else "info",
            "phase": phase,
        })
    for row in incident_rows:
        items.append({
            "time": row.updated_at.strftime("%H:%M"),
            "title": f"Incident {row.id}: {row.title}",
            "detail": row.description[:120],
            "tone": "warn" if row.status.value == "open" else "good",
            "phase": "containment" if row.status.value == "open" else "recovery",
        })
    for row in audit_rows:
        items.append({
            "time": row.created_at.strftime("%H:%M"),
            "title": row.action,
            "detail": f"{row.target_type}:{row.target_id}",
            "tone": "good",
            "phase": "lessons_learned",
        })

    return items[:20]


@router.get("/history")
def metrics_history(
    session: Session = Depends(get_db_session),
    _=Depends(require_roles(Role.ADMIN, Role.ANALYST, Role.VIEWER)),
):
    rows = session.query(MetricModel).order_by(MetricModel.created_at.desc()).limit(30).all()
    return [
        {
            "time": row.created_at.isoformat(),
            "simulations_run": row.simulations_run,
            "detection_rate": row.detection_rate,
            "mttr_minutes": row.mttr_minutes,
            "open_incidents": row.open_incidents,
        }
        for row in rows
    ]
