"""
User Service Layer

This module provides the service layer for user management operations.
The service layer acts as an intermediary between the API handlers and the repository layer,
providing business logic and validation.

Design Patterns:
- Null Object Pattern: Placeholder logger
- Factory Pattern: Logger factory
- Strategy Pattern: Logging handler
"""

from .user_service import UserService
from .base_user_service import BaseUserService
from .logger import UserLogger, get_user_logger
from .log_handler import UserLogHandler, get_user_log_handler

__all__ = [
    'UserService',
    'BaseUserService',
    'UserLogger',
    'get_user_logger',
    'UserLogHandler',
    'get_user_log_handler'
]
