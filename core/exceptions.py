class DomainError(Exception):
    """Raised when a domain invariant is violated."""


class NotFoundError(Exception):
    """Raised when a requested entity is not found."""


class AuthorizationError(Exception):
    """Raised when authorization fails."""
