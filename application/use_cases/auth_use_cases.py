from core.exceptions import AuthorizationError
from domain.entities.user import Role
from infrastructure.repositories.user_repository import UserRepository
from infrastructure.security.auth import create_access_token, hash_password, verify_password


class AuthService:
    def __init__(self, user_repo: UserRepository) -> None:
        self._user_repo = user_repo

    def register_user(self, username: str, password: str, role: Role):
        return self._user_repo.create(username=username, password_hash=hash_password(password), role=role)

    def login(self, username: str, password: str) -> str:
        user = self._user_repo.get_by_username(username)
        if user is None or not verify_password(password, user.password_hash):
            raise AuthorizationError("Invalid username or password")
        return create_access_token(subject=user.username)
