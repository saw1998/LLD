"""
Custom Exception Hierarchy

Why custom exceptions:
- Domain specific error handling
- Consistent error responses accross api
- Decouples business logic from HTTP concerns
- Enables centralized error logging and monitoring
- Makes testing error scenario explicit
"""

from typing import Any, Dict, Optional


class BaseAppException(Exception):
    """
    Base exception for all application exceptions.

    Inheriting from this allows:
    - Catching all app exceptions in one handler
    - Adding common attributes (error_code, details)
    - Consistent exception interface
    """

    def __init__(
            self, 
            message: str, 
            error_code : str, 
            status_code: int = 500, 
            details : Optional[Dict[str, Any]] = None
            ):
        self.message = message
        self.error_code = error_code
        self.status_code = status_code
        self.details = details or {}
        super().__init__(self.message)


class EntityNotFoundError(BaseAppException):
    """Raised when a requested entity doesn't exist"""

    def __init__(self, entity: str, entity_id : Any):
        super().__init__(
            message=f"{entity} with id '{entity_id}' not found",
            error_code="ENTITY_NOT_FOUND",
            status_code=404,
            details={"entity" : entity, "id" : str(entity_id)}
        )