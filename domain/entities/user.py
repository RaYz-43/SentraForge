from dataclasses import dataclass
from enum import Enum


class Role(str, Enum):
    ADMIN = "admin"
    ANALYST = "analyst"
    VIEWER = "viewer"


@dataclass(slots=True)
class User:
    id: int
    username: str
    password_hash: str
    role: Role
    is_active: bool = True
