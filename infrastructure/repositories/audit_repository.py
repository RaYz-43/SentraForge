from sqlalchemy.orm import Session

from infrastructure.db.models import AuditLogModel


class AuditRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def log(self, actor_user_id: int, action: str, target_type: str, target_id: str, details: str) -> None:
        row = AuditLogModel(
            actor_user_id=actor_user_id,
            action=action,
            target_type=target_type,
            target_id=target_id,
            details=details,
        )
        self._session.add(row)
        self._session.commit()
