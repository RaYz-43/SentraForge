from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from application.dto.metrics_dto import MetricsResponse
from application.use_cases.metrics_use_cases import MetricsService
from domain.entities.user import Role
from infrastructure.db.session import get_db_session
from infrastructure.repositories.metrics_repository import MetricsRepository
from interfaces.api.dependencies.auth import require_roles

router = APIRouter(prefix="/metrics", tags=["metrics"])


@router.get("", response_model=MetricsResponse)
def get_metrics(
    session: Session = Depends(get_db_session),
    _=Depends(require_roles(Role.ADMIN, Role.ANALYST, Role.VIEWER)),
):
    service = MetricsService(MetricsRepository(session))
    return service.get_metrics()
