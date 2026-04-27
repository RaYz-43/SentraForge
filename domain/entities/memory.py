from dataclasses import dataclass
from datetime import datetime


@dataclass(slots=True)
class IncidentMemory:
    id: int
    incident_id: int
    summary: str
    embedding_ref: str
    created_at: datetime
