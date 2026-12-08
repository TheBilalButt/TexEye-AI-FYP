"""Domain errors. Every error has a stable machine-readable code, an HTTP status
and a message that is safe to show to the user."""
from typing import Any


class DomainError(Exception):
    status_code = 400

    def __init__(self, code: str, message: str, details: list[dict[str, Any]] | None = None,
                 status_code: int | None = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = details or []
        if status_code is not None:
            self.status_code = status_code


class ValidationFailed(DomainError):
    status_code = 422


class NotFound(DomainError):
    status_code = 404


class Conflict(DomainError):
    status_code = 409


class Unauthenticated(DomainError):
    status_code = 401


class Forbidden(DomainError):
    status_code = 403
