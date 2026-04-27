from sqlalchemy import select
from sqlalchemy.orm import Session

from infrastructure.db.models import MetricModel


class MetricsRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_latest_or_default(self) -> MetricModel:
        row = self._session.execute(select(MetricModel).order_by(MetricModel.created_at.desc())).scalar_one_or_none()
        if row is not None:
            return row
        row = MetricModel(simulations_run=0, detection_rate=0.0, mttr_minutes=0.0, open_incidents=0)
        self._session.add(row)
        self._session.commit()
        self._session.refresh(row)
        return row
