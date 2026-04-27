from infrastructure.db.session import SessionLocal
from infrastructure.repositories.user_repository import SqlAlchemyUserRepository
from domain.entities.user import Role
from infrastructure.security.auth import hash_password


def test_admin_user_can_be_created_with_supported_hash() -> None:
    session = SessionLocal()
    try:
        repo = SqlAlchemyUserRepository(session)
        existing = repo.get_by_username("admin_smoke")
        if existing is None:
            user = repo.create(username="admin_smoke", password_hash=hash_password("Admin123!"), role=Role.ADMIN)
        else:
            user = existing
        assert user.username == "admin_smoke"
        assert user.role == Role.ADMIN
    finally:
        session.close()
