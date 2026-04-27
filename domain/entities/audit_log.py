from dataclasses import dataclass
from datetime import datetime


@dataclass(slots=True)
class AuditLog:
    id: int
    actor_user_id: int
    action: str
    target_type: str
    target_id: str
    details: str
    created_at: datetime
