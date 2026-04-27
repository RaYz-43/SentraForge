from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from application.dto.auth_dto import CreateUserRequest, LoginRequest, TokenResponse
from application.use_cases.auth_use_cases import AuthService
from domain.entities.user import Role
from infrastructure.db.session import get_db_session
from infrastructure.repositories.audit_repository import AuditRepository
from infrastructure.repositories.user_repository import SqlAlchemyUserRepository
from interfaces.api.dependencies.auth import require_roles

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, session: Session = Depends(get_db_session)) -> TokenResponse:
    service = AuthService(SqlAlchemyUserRepository(session))
    token = service.login(payload.username, payload.password)
    return TokenResponse(access_token=token)


@router.post("/users")
def create_user(
    payload: CreateUserRequest,
    session: Session = Depends(get_db_session),
    admin=Depends(require_roles(Role.ADMIN)),
):
    service = AuthService(SqlAlchemyUserRepository(session))
    user = service.register_user(payload.username, payload.password, payload.role)
    AuditRepository(session).log(
        actor_user_id=admin.id,
        action="create_user",
        target_type="user",
        target_id=str(user.id),
        details=f"created user {user.username} with role {user.role.value}",
    )
    return {"id": user.id, "username": user.username, "role": user.role.value}
