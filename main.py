import asyncio

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from core.config import get_settings
from core.exceptions import AuthorizationError, DomainError, NotFoundError
from core.logging import configure_logging
from domain.entities.user import Role
from infrastructure.db.base import Base
from infrastructure.db.session import SessionLocal, engine
from infrastructure.messaging.worker import redis_stream_worker
from infrastructure.observability.metrics import prometheus_metrics_response
from infrastructure.observability.tracing import configure_tracing
from infrastructure.repositories.user_repository import SqlAlchemyUserRepository
from application.use_cases.auth_use_cases import AuthService
from interfaces.api.routers.activity_router import router as activity_router
from interfaces.api.routers.approvals_router import router as approvals_router
from interfaces.api.routers.audit_router import router as audit_router
from interfaces.api.routers.auth_router import router as auth_router
from interfaces.api.routers.incidents_router import router as incidents_router
from interfaces.api.routers.llm_router import router as llm_router
from interfaces.api.routers.metrics_router import router as metrics_router
from interfaces.api.routers.simulation_router import router as simulation_router
from interfaces.api.routers.webhook_router import router as webhook_router

settings = get_settings()
configure_logging(settings.log_level)

app = FastAPI(title=settings.app_name)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
configure_tracing(app)
_worker_stop_event: asyncio.Event | None = None
_worker_task: asyncio.Task | None = None


@app.on_event("startup")
async def on_startup() -> None:
    global _worker_stop_event, _worker_task
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as session:
        repo = SqlAlchemyUserRepository(session)
        if repo.get_by_username("admin") is None:
            AuthService(repo).register_user("admin", "Admin123!", Role.ADMIN)
    if settings.enable_redis_worker:
        _worker_stop_event = asyncio.Event()
        _worker_task = asyncio.create_task(redis_stream_worker(_worker_stop_event))


@app.exception_handler(DomainError)
async def handle_domain_error(_: Request, exc: DomainError):
    return JSONResponse(status_code=400, content={"detail": str(exc)})


@app.exception_handler(NotFoundError)
async def handle_not_found(_: Request, exc: NotFoundError):
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.exception_handler(AuthorizationError)
async def handle_auth_error(_: Request, exc: AuthorizationError):
    return JSONResponse(status_code=401, content={"detail": str(exc)})


@app.on_event("shutdown")
async def on_shutdown() -> None:
    if _worker_stop_event is not None:
        _worker_stop_event.set()
    if _worker_task is not None:
        await _worker_task


app.include_router(auth_router, prefix="/api/v1")
app.include_router(incidents_router, prefix="/api/v1")
app.include_router(simulation_router, prefix="/api/v1")
app.include_router(approvals_router, prefix="/api/v1")
app.include_router(audit_router, prefix="/api/v1")
app.include_router(activity_router, prefix="/api/v1")
app.include_router(webhook_router, prefix="/api/v1")
app.include_router(llm_router, prefix="/api/v1")
app.include_router(metrics_router, prefix="/api/v1")


@app.get("/metrics")
def prometheus_metrics():
    return prometheus_metrics_response()


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}
