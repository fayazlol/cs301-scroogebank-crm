"""
Error Handler - Extensible error handling following Open/Closed Principle.

Design Patterns:
- Registry Pattern: Maps exception types to HTTP status codes
- Strategy Pattern: Allows custom error handling strategies
- Open/Closed Principle: Extensible without modifying base class

This handler separates error handling logic from route handlers, making it:
- Extensible: Add new exception mappings without modifying existing code
- Testable: Can be tested independently
- Reusable: Can be used across different services
"""
from abc import ABC, abstractmethod
import logging
import traceback
from typing import Dict, Type, Tuple, Any, Optional
from sqlalchemy.exc import IntegrityError, OperationalError, DatabaseError

logger = logging.getLogger(__name__)


class IErrorHandler(ABC):
    """
    Interface for error handler operations.
    
    Follows Dependency Inversion Principle:
    - Defines abstraction that command handlers depend on
    - Concrete implementations can be swapped without changing command handlers
    """
    
    @abstractmethod
    def handle_error(self, error: Exception) -> Tuple[Dict[str, str], int]:
        """
        Handle an exception and return appropriate HTTP response.
        
        Args:
            error: The exception that occurred
            
        Returns:
            tuple: (error_response_dict, status_code)
        """
        pass


class ErrorHandler(IErrorHandler):
    """
    Handler for mapping exceptions to HTTP status codes and error responses.
    
    Follows Open/Closed Principle:
    - Open for extension: Can register new exception mappings
    - Closed for modification: Base class doesn't need changes
    
    Follows Single Responsibility Principle:
    - Only handles error-to-response mapping
    """
    
    def __init__(self):
        """Initialize error handler with default exception mappings."""
        # Registry: Maps exception types to (status_code, error_formatter)
        # error_formatter is a callable that takes the exception and returns the error message
        self._exception_registry: Dict[Type[Exception], Tuple[int, callable]] = {}
        self._default_status_code = 500
        self._setup_default_mappings()
    
    def _setup_default_mappings(self) -> None:
        """Setup default exception mappings for common exceptions."""
        # Default formatter: just return str(exception)
        default_formatter = lambda e: str(e)
        
        # Database errors - need special formatting
        def format_database_error(error: Exception) -> str:
            error_message = str(error.orig) if hasattr(error, 'orig') else str(error)
            return f"Database error: {error_message}"
        
        # Register database errors
        self.register_exception(IntegrityError, 500, format_database_error)
        self.register_exception(OperationalError, 500, format_database_error)
        self.register_exception(DatabaseError, 500, format_database_error)
    
    def register_exception(
        self,
        exception_type: Type[Exception],
        status_code: int,
        error_formatter: Optional[callable] = None
    ) -> None:
        """
        Register an exception type with its HTTP status code and optional formatter.
        
        This allows extending error handling without modifying the base class,
        following the Open/Closed Principle.
        
        Args:
            exception_type: The exception class to register
            status_code: HTTP status code to return for this exception
            error_formatter: Optional callable to format the error message.
                           Takes exception as argument, returns str.
                           Defaults to str(exception).
        """
        if error_formatter is None:
            error_formatter = lambda e: str(e)
        
        self._exception_registry[exception_type] = (status_code, error_formatter)
        logger.debug(f"Registered exception {exception_type.__name__} -> {status_code}")
    
    def register_exceptions(
        self,
        exception_types: Tuple[Type[Exception], ...],
        status_code: int,
        error_formatter: Optional[callable] = None
    ) -> None:
        """
        Register multiple exception types with the same status code.
        
        Args:
            exception_types: Tuple of exception classes to register
            status_code: HTTP status code to return for these exceptions
            error_formatter: Optional callable to format the error message
        """
        for exception_type in exception_types:
            self.register_exception(exception_type, status_code, error_formatter)
    
    def handle_error(self, error: Exception) -> Tuple[Dict[str, str], int]:
        """
        Handle an exception and return appropriate HTTP response.
        
        Looks up the exception in the registry and returns the mapped
        status code and formatted error message.
        
        Args:
            error: The exception that occurred
            
        Returns:
            tuple: (error_response_dict, status_code)
        """
        # Check if exact exception type is registered
        error_type = type(error)
        if error_type in self._exception_registry:
            status_code, formatter = self._exception_registry[error_type]
            error_message = formatter(error)
            return {'error': error_message}, status_code
        
        # Check if any parent class is registered (isinstance check)
        for registered_type, (status_code, formatter) in self._exception_registry.items():
            if isinstance(error, registered_type):
                error_message = formatter(error)
                return {'error': error_message}, status_code
        
        # No mapping found - use default handling
        return self._handle_unmapped_error(error)
    
    def _handle_unmapped_error(self, error: Exception) -> Tuple[Dict[str, str], int]:
        """
        Handle errors that don't have a registered mapping.
        
        Logs the error and returns a generic 500 response.
        
        Args:
            error: The unmapped exception
            
        Returns:
            tuple: (error_response_dict, 500)
        """
        # Log unexpected errors for debugging
        logger.error(f"Unexpected error: {type(error).__name__}: {str(error)}")
        logger.error(traceback.format_exc())
        
        # Return actual error message for better debugging
        # In production, you might want to hide details, but for now show the error
        error_message = str(error) if str(error) else 'Internal server error'
        
        # Provide context based on error type
        error_type_name = type(error).__name__
        if 'AttributeError' in error_type_name or 'TypeError' in error_type_name:
            error_message = f"Application error: {error_message}"
        
        return {'error': error_message}, self._default_status_code


def create_client_error_handler() -> ErrorHandler:
    """
    Factory function to create a pre-configured error handler for client service.
    
    Registers all client-specific exceptions with their appropriate status codes.
    
    Returns:
        ErrorHandler: Configured error handler instance
    """
    from app.exceptions.client_exceptions import (
        ClientNotFoundError,
        DuplicateEmailError,
        DuplicatePhoneError,
        InvalidClientDataError,
        InvalidDateOfBirthError,
        InvalidPhoneFormatError,
        InvalidNameError,
        InvalidPostalCodeError,
        InvalidCountryError,
        InvalidGenderError,
    )
    
    handler = ErrorHandler()
    
    # 404 - Not Found errors
    handler.register_exception(ClientNotFoundError, 404)
    
    # 409 - Conflict errors (duplicates)
    handler.register_exceptions((DuplicateEmailError, DuplicatePhoneError), 409)
    
    # 400 - Bad Request errors (validation failures)
    handler.register_exceptions((
        InvalidClientDataError,
        InvalidDateOfBirthError,
        InvalidPhoneFormatError,
        InvalidNameError,
        InvalidPostalCodeError,
        InvalidCountryError,
        InvalidGenderError,
    ), 400)
    
    # Also register ValueError as 400
    handler.register_exception(ValueError, 400)
    
    return handler


# Singleton instance for client service
_client_error_handler: Optional[ErrorHandler] = None


def get_client_error_handler() -> ErrorHandler:
    """
    Get the singleton error handler instance for client service.
    
    Returns:
        ErrorHandler: Configured error handler instance
    """
    global _client_error_handler
    if _client_error_handler is None:
        _client_error_handler = create_client_error_handler()
    return _client_error_handler

