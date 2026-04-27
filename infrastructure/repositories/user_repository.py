from typing import Protocol

from sqlalchemy import select
from sqlalchemy.orm import Session

from domain.entities.user import Role, User
from infrastructure.db.models import UserModel


class UserRepository(Protocol):
    def get_by_username(self, username: str) -> User | None:
        ...

    def create(self, username: str, password_hash: str, role: Role) -> User:
        ...


class SqlAlchemyUserRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_username(self, username: str) -> User | None:
        model = self._session.execute(select(UserModel).where(UserModel.username == username)).scalar_one_or_none()
        if model is None:
            return None
        return User(id=model.id, username=model.username, password_hash=model.password_hash, role=model.role, is_active=model.is_active)

    def create(self, username: str, password_hash: str, role: Role) -> User:
        model = UserModel(username=username, password_hash=password_hash, role=role)
        self._session.add(model)
        self._session.commit()
        self._session.refresh(model)
        return User(id=model.id, username=model.username, password_hash=model.password_hash, role=model.role, is_active=model.is_active)
