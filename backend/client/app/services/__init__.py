"""
Client service package.
Contains business logic for client operations.

Design Patterns:
- Null Object Pattern: Placeholder logger
- Factory Pattern: Logger factory
"""
from app.services.client_service import IClientService, ClientService, get_client_service
from app.services.logger import ClientLogger, get_client_logger
from app.services.log_handler import ILogHandler, ClientLogHandler, get_client_log_handler
from app.services.email_notifier import EmailNotifier
from app.services.email_handler import IEmailHandler, ClientEmailHandler, get_client_email_handler
from app.services.error_handler import IErrorHandler, ErrorHandler, get_client_error_handler

__all__ = [
    'IClientService',
    'ClientService',
    'get_client_service',
    'ClientLogger',
    'get_client_logger',
    'ILogHandler',
    'ClientLogHandler',
    'get_client_log_handler',
    'EmailNotifier',
    'IEmailHandler',
    'ClientEmailHandler',
    'get_client_email_handler',
    'IErrorHandler',
    'ErrorHandler',
    'get_client_error_handler'
]

