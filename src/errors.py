"""Error handling with machine-readable error codes."""

from typing import Optional, Dict, Any
from pydantic import BaseModel, Field


class ScrapingError(BaseModel):
    """Structured error response for scraping operations."""
    error_code: str = Field(..., description="Machine-readable error code")
    message: str = Field(..., description="Human-readable error message")
    details: Optional[Dict[str, Any]] = Field(default=None, description="Additional error details")


# Error codes
class ErrorCodes:
    """Standard error codes for the scraping service."""
    DOMAIN_NOT_ALLOWED = "DOMAIN_NOT_ALLOWED"
    INVALID_URL = "INVALID_URL"
    CONTENT_BLOCKED = "CONTENT_BLOCKED"
    TIMEOUT = "TIMEOUT"
    NETWORK_ERROR = "NETWORK_ERROR"
    PARSING_ERROR = "PARSING_ERROR"
    RATE_LIMIT_EXCEEDED = "RATE_LIMIT_EXCEEDED"
    CONTENT_TOO_LARGE = "CONTENT_TOO_LARGE"
    EXTRACTION_FAILED = "EXTRACTION_FAILED"
    INVALID_INTENT = "INVALID_INTENT"


def create_error(error_code: str, message: str, details: Optional[Dict[str, Any]] = None) -> ScrapingError:
    """Create a structured error response."""
    return ScrapingError(
        error_code=error_code,
        message=message,
        details=details
    )

