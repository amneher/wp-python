"""
WordPress REST API Python Client

A full-featured Python 3.12 interface to the WordPress REST API.
"""

from .auth import ApplicationPasswordAuth, BasicAuth, JWTAuth, OAuth2Auth
from .client import WordPressClient
from .paginated_result import PaginatedResult
from .exceptions import (
    AuthenticationError,
    NotFoundError,
    RateLimitError,
    ServerError,
    ValidationError,
    WordPressError,
)

__version__ = "0.1.3"
__all__ = [
    "WordPressClient",
    "PaginatedResult",
    "ApplicationPasswordAuth",
    "BasicAuth",
    "JWTAuth",
    "OAuth2Auth",
    "WordPressError",
    "AuthenticationError",
    "NotFoundError",
    "ValidationError",
    "RateLimitError",
    "ServerError",
]
