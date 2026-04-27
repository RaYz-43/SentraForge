from pydantic import BaseModel


class MetricsResponse(BaseModel):
    open_incidents: int
    mttr_minutes: float
    detection_rate: float
    simulations_run: int
