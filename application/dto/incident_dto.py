from pydantic import BaseModel, Field

from domain.entities.incident import IncidentStatus, Severity


class CreateIncidentRequest(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=3, max_length=5000)
    severity: Severity
    source_event_id: str = Field(min_length=3, max_length=200)


class IncidentResponse(BaseModel):
    id: int
    title: str
    description: str
    severity: Severity
    status: IncidentStatus
    source_event_id: str


class UpdateIncidentStatusRequest(BaseModel):
    status: IncidentStatus
