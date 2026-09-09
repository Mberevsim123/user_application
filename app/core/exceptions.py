from typing import Optional, Dict, Any
from datetime import datetime
import traceback
import logging


class BaseAppException(Exception):
    """Base exception for all application exceptions"""

    def __init__(
            self,
            message: str,
            status_code: int = 400,
            details: Optional[Dict[str, Any]] = None,
            log_level: str = "ERROR"
    ):
        self.message = message
        self.status_code = status_code
        self.details = details or {}
        self.log_level = log_level
        self.timestamp = datetime.utcnow().isoformat()
        super().__init__(message)


class ValidationError(BaseAppException):
    """Validation error"""

    def __init__(self, message: str, field_errors: Dict[str, str]):
        super().__init__(
            message=message,
            status_code=422,
            details={"field_errors": field_errors},
            log_level="WARNING"
        )


class NotFoundError(BaseAppException):
    """Resource not found"""

    def __init__(self, resource: str, identifier: Any):
        super().__init__(
            message=f"{resource} not found: {identifier}",
            status_code=404,
            details={"resource": resource, "identifier": str(identifier)},
            log_level="WARNING"
        )


class AuthenticationError(BaseAppException):
    """Authentication error"""

    def __init__(self, message: str = "Authentication required"):
        super().__init__(
            message=message,
            status_code=401,
            log_level="WARNING"
        )


class AuthorizationError(BaseAppException):
    """Authorization error"""

    def __init__(self, message: str = "Permission denied"):
        super().__init__(
            message=message,
            status_code=403,
            log_level="WARNING"
        )


class ConflictError(BaseAppException):
    """Resource conflict"""

    def __init__(self, message: str):
        super().__init__(
            message=message,
            status_code=409,
            log_level="WARNING"
        )


class RateLimitExceeded(BaseAppException):
    """Rate limit exceeded"""

    def __init__(self, message: str = "Rate limit exceeded. Please try again later"):
        super().__init__(
            message=message,
            status_code=429,
            log_level="WARNING"
        )


class DatabaseError(BaseAppException):
    """Database error"""

    def __init__(self, message: str = "Database operation failed", error: Optional[Exception] = None):
        details = {}
        if error:
            details["error_type"] = type(error).__name__
            details["error_message"] = str(error)
            if hasattr(error, '__traceback__'):
                details["traceback"] = ''.join(traceback.format_tb(error.__traceback__))

        super().__init__(
            message=message,
            status_code=500,
            details=details,
            log_level="ERROR"
        )


class ExternalServiceError(BaseAppException):
    """External service error"""

    def __init__(self, service: str, message: str):
        super().__init__(
            message=f"External service '{service}' error: {message}",
            status_code=503,
            details={"service": service},
            log_level="ERROR"
        )


class BusinessLogicError(BaseAppException):
    """Business logic violation"""

    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            status_code=400,
            details=details or {},
            log_level="WARNING"
        )


class InvalidStateError(BaseAppException):
    """Invalid state transition"""

    def __init__(self, current_state: str, target_state: str):
        super().__init__(
            message=f"Cannot transition from '{current_state}' to '{target_state}'",
            status_code=400,
            details={"current_state": current_state, "target_state": target_state},
            log_level="WARNING"
        )


class ResourceLockedError(BaseAppException):
    """Resource is locked"""

    def __init__(self, resource: str, locked_by: Optional[str] = None):
        details = {"resource": resource}
        if locked_by:
            details["locked_by"] = locked_by

        super().__init__(
            message=f"Resource '{resource}' is currently locked",
            status_code=423,
            details=details,
            log_level="WARNING"
        )


def handle_exception(exception: Exception) -> Dict[str, Any]:
    """Convert exception to dictionary for JSON responses"""
    if isinstance(exception, BaseAppException):
        return {
            "error": exception.message,
            "status_code": exception.status_code,
            "details": exception.details,
            "timestamp": exception.timestamp
        }
    else:
        logging.error(f"Unexpected error: {str(exception)}", exc_info=True)
        return {
            "error": "An unexpected error occurred",
            "status_code": 500,
            "timestamp": datetime.utcnow().isoformat()
        }