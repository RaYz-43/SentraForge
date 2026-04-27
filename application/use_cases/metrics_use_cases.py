from application.dto.metrics_dto import MetricsResponse
from infrastructure.repositories.metrics_repository import MetricsRepository


class MetricsService:
    def __init__(self, metrics_repo: MetricsRepository) -> None:
        self._metrics_repo = metrics_repo

    def get_metrics(self) -> MetricsResponse:
        row = self._metrics_repo.get_latest_or_default()
        return MetricsResponse(
            open_incidents=row.open_incidents,
            mttr_minutes=row.mttr_minutes,
            detection_rate=row.detection_rate,
            simulations_run=row.simulations_run,
        )
