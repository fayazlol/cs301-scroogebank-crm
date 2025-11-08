"""
Client service package.
Contains business logic for client operations.

Design Patterns:
- Strategy Pattern: Verification strategies
- Template Method Pattern: Verification workflow
- Null Object Pattern: Placeholder logger
- Factory Pattern: Logger factory
"""
from app.services.client_service import ClientService
from app.services.logger import ClientLogger, NullClientLogger, get_client_logger
from app.services.verification_strategy import VerificationStrategy, DefaultVerificationStrategy
from app.services.email_notifier import EmailNotifier

__all__ = [
    'ClientService',
    'ClientLogger',
    'NullClientLogger',
    'get_client_logger',
    'VerificationStrategy',
    'DefaultVerificationStrategy',
    'EmailNotifier'
]

