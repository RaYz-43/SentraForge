from domain.entities.incident import IncidentStatus, Severity
from infrastructure.repositories.incident_repository import IncidentRepository


class IncidentService:
    def __init__(self, repo: IncidentRepository) -> None:
        self._repo = repo

    def create(self, title: str, description: str, severity: Severity, source_event_id: str):
        return self._repo.create_incident(title=title, description=description, severity=severity, source_event_id=source_event_id)

    def list_all(self):
        return self._repo.list_incidents()

    def update_status(self, incident_id: int, status: IncidentStatus):
        return self._repo.update_status(incident_id=incident_id, status=status)
