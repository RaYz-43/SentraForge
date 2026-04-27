from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from domain.entities.user import Role
from infrastructure.db.session import get_db_session
from interfaces.api.dependencies.auth import require_roles
from infrastructure.db.models import AuditLogModel

router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("")
def list_audit_log(
    session: Session = Depends(get_db_session),
    _=Depends(require_roles(Role.ADMIN, Role.ANALYST, Role.VIEWER)),
):
    rows = session.query(AuditLogModel).order_by(AuditLogModel.created_at.desc()).limit(100).all()
    return [
        {
            "id": row.id,
            "actor_user_id": row.actor_user_id,
            "action": row.action,
            "target_type": row.target_type,
            "target_id": row.target_id,
            "details": row.details,
            "created_at": row.created_at.isoformat(),
        }
        for row in rows
    ]
