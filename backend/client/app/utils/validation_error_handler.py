"""
Utility for handling Pydantic ValidationError.

Follows Single Responsibility Principle:
- Only handles extraction of error messages from ValidationError
- Reusable across different commands
"""
from pydantic import ValidationError
from typing import Optional


def extract_validation_error_message(error: ValidationError) -> str:
    """
    Extract meaningful error message from Pydantic ValidationError.
    
    Pydantic wraps custom exceptions, so we need to extract the message
    from error details. Custom exceptions have descriptive messages like:
    - "Phone number must be in format +1234567890 with 10-15 digits after +"
    - "Date of birth must be in the past"
    
    Args:
        error: Pydantic ValidationError instance
        
    Returns:
        First (most relevant) error message, or 'Validation error' if none found
    """
    error_messages = []
    
    for validation_error in error.errors():
        # Pydantic stores custom exception messages in the 'msg' field
        if 'msg' in validation_error:
            msg = validation_error['msg']
            error_messages.append(msg)
        elif 'type' in validation_error:
            # Fallback to error type if message not available
            error_messages.append(f"Validation error: {validation_error.get('type', 'unknown')}")
        else:
            error_messages.append(str(validation_error))
    
    # Return the first error message (most relevant)
    # This will be the actual validation error message from our custom exceptions
    return error_messages[0] if error_messages else 'Validation error'

