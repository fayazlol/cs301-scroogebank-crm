"""
Client service package.
Contains business logic for client operations.

Design Patterns:
- Strategy Pattern: Verification strategies
- Template Method Pattern: Verification workflow
- Null Object Pattern: Placeholder logger
- Factory Pattern: Logger factory
"""
from .client_service import ClientService
from .logger import ClientLogger, NullClientLogger, get_client_logger
from .verification_strategy import VerificationStrategy, DefaultVerificationStrategy

__all__ = [
    'ClientService',
    'ClientLogger',
    'NullClientLogger',
    'get_client_logger',
    'VerificationStrategy',
    'DefaultVerificationStrategy'
]

