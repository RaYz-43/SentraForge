from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class Severity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class IncidentStatus(str, Enum):
    OPEN = "open"
    INVESTIGATING = "investigating"
    RESOLVED = "resolved"


@dataclass(slots=True)
class Incident:
    id: int
    title: str
    description: str
    severity: Severity
    status: IncidentStatus
    source_event_id: str
    created_at: datetime
    updated_at: datetime
