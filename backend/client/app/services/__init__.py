"""
Client service package.
Contains business logic for client operations.

Design Patterns:
- Null Object Pattern: Placeholder logger
- Factory Pattern: Logger factory
"""
from app.services.client_service import ClientService
from app.services.logger import ClientLogger, get_client_logger
from app.services.log_handler import ClientLogHandler, get_client_log_handler
from app.services.email_notifier import EmailNotifier
from app.services.email_handler import ClientEmailHandler, get_client_email_handler
from app.services.error_handler import ErrorHandler, get_client_error_handler

__all__ = [
    'ClientService',
    'ClientLogger',
    'get_client_logger',
    'ClientLogHandler',
    'get_client_log_handler',
    'EmailNotifier',
    'ClientEmailHandler',
    'get_client_email_handler',
    'ErrorHandler',
    'get_client_error_handler'
]

