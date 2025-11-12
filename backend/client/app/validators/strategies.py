"""
Client validators using Strategy pattern.
Each validator follows Single Responsibility Principle.
"""
from abc import ABC, abstractmethod
from datetime import date
from typing import Any, Dict, Optional
import re
from app.exceptions.client_exceptions import (
    InvalidNameError,
    InvalidDateOfBirthError,
    InvalidPhoneFormatError,
    InvalidPostalCodeError,
    InvalidCountryError,
    InvalidGenderError
)


class ValidatorStrategy(ABC):
    """Abstract base class for validation strategies (Strategy Pattern)"""
    
    @abstractmethod
    def validate(self, value: Any, context: Optional[Dict[str, Any]] = None) -> Any:
        """
        Validate a value and return the cleaned/normalized value.
        
        Args:
            value: The value to validate
            context: Optional context (e.g., other field values)
            
        Returns:
            The cleaned/normalized value
            
        Raises:
            Validation exception if validation fails
        """
        pass


class NameValidator(ValidatorStrategy):
    """Validator for name fields (alphabetic and spaces only)"""
    
    def _get_field_name(self, context: Optional[Dict[str, Any]] = None) -> str:
        """Get field name from context (raw field name, not formatted)"""
        if context and 'field_name' in context:
            return context['field_name']
        return 'name'  # Fallback
    
    def validate(self, value: Any, context: Optional[Dict[str, Any]] = None) -> str:
        """Validate name contains only alphabetic characters and spaces, and has minimum length"""
        field_name = self._get_field_name(context)
        MIN_LENGTH = 2
        MAX_LENGTH = 50
        
        if value is None:
            raise InvalidNameError(f'{field_name} cannot be None')
            
        if not isinstance(value, str):
            raise InvalidNameError(f'{field_name} must be a string')
        
        # Check length first (before other validations)
        if len(value.strip()) < MIN_LENGTH:
            raise InvalidNameError(f'{field_name} should have at least {MIN_LENGTH} characters')
        
        if len(value) > MAX_LENGTH:
            raise InvalidNameError(f'{field_name} should have at most {MAX_LENGTH} characters')
            
        if not re.match(r'^[A-Za-z\s]+$', value):
            raise InvalidNameError(f'{field_name} must contain only alphabetic characters and spaces')
            
        return value.strip()


class DateOfBirthValidator(ValidatorStrategy):
    """Validator for date of birth (age 18-100)"""
    
    MIN_AGE = 18
    MAX_AGE = 100
    
    def validate(self, value: Any, context: Optional[Dict[str, Any]] = None) -> date:
        """Validate date of birth is in past and age is between 18-100"""
        if value is None:
            return value
            
        if not isinstance(value, date):
            raise InvalidDateOfBirthError('Date of birth must be a valid date')
            
        if value >= date.today():
            raise InvalidDateOfBirthError('Date of birth must be in the past')
        
        today = date.today()
        age = today.year - value.year - ((today.month, today.day) < (value.month, value.day))
        
        if age < self.MIN_AGE:
            raise InvalidDateOfBirthError(f'Age must be at least {self.MIN_AGE} years')
        if age > self.MAX_AGE:
            raise InvalidDateOfBirthError(f'Age must be at most {self.MAX_AGE} years')
        
        return value


class PhoneValidator(ValidatorStrategy):
    """Validator for phone number format"""
    
    def validate(self, value: Any, context: Optional[Dict[str, Any]] = None) -> str:
        """Validate phone number format (+1234567890 or +12 34567890, 10-15 digits after +)
        Spaces are ignored during validation but preserved in storage.
        """
        if value is None:
            return value
            
        if not isinstance(value, str):
            raise InvalidPhoneFormatError('Phone number must be a string')
            
        value = value.strip()
        
        # Remove spaces for validation, but keep original for storage
        value_no_spaces = value.replace(' ', '')
        
        # Must start with + and contain 10-15 digits after + (total length 11-16 with space)
        if not re.match(r'^\+\d{10,15}$', value_no_spaces):
            raise InvalidPhoneFormatError(
                'Phone number must be in format +1234567890 or +12 34567890 with 10-15 digits after +'
            )
        
        # Normalize to format with space: +XX YYYYYYYY
        # If no space exists, add one after area code (for backward compatibility)
        if ' ' not in value:
            # Try to intelligently add space after area code
            # Try different area code lengths, preferring ones that result in 8-10 digit numbers
            digits_after_plus = value_no_spaces[1:]  # Remove +
            candidates = []
            
            # Try 3-digit area code
            if len(digits_after_plus) >= 10:
                area_code = digits_after_plus[:3]
                number = digits_after_plus[3:]
                if 7 <= len(number) <= 12:
                    # Prefer 8-10 digit numbers
                    score = 10 if 8 <= len(number) <= 10 else 5
                    candidates.append((f'+{area_code} {number}', score, 3))
            
            # Try 2-digit area code
            if len(digits_after_plus) >= 9:
                area_code = digits_after_plus[:2]
                number = digits_after_plus[2:]
                if 7 <= len(number) <= 13:
                    score = 10 if 8 <= len(number) <= 10 else 5
                    candidates.append((f'+{area_code} {number}', score, 2))
            
            # Try 1-digit area code
            if len(digits_after_plus) >= 8:
                area_code = digits_after_plus[:1]
                number = digits_after_plus[1:]
                if 7 <= len(number) <= 14:
                    score = 10 if 8 <= len(number) <= 10 else 5
                    candidates.append((f'+{area_code} {number}', score, 1))
            
            # Pick best candidate: highest score, then longer area code if tied
            if candidates:
                candidates.sort(key=lambda x: (-x[1], -x[2]))
                return candidates[0][0]
            
            # Fallback: assume 2-digit area code
            if len(digits_after_plus) >= 10:
                return f'+{digits_after_plus[:2]} {digits_after_plus[2:]}'
        
        # If space already exists, ensure it's in the right format
        if ' ' in value:
            parts = value.split(' ', 1)
            if len(parts) == 2:
                area_code = parts[0].replace('+', '')
                number = parts[1].replace(' ', '')
                return f'+{area_code} {number}'
        
        return value


class PostalCodeValidator(ValidatorStrategy):
    """Validator for postal code format (country-specific)"""
    
    # Country-specific postal code patterns
    POSTAL_CODE_PATTERNS = {
        'singapore': r'^\d{6}$'
    }
    
    def validate(self, value: Any, context: Optional[Dict[str, Any]] = None) -> str:
        """Validate postal code matches country format"""
        if value is None:
            return value
            
        if not isinstance(value, str):
            raise InvalidPostalCodeError('Postal code must be a string')
        
        # Get country from context
        country = ''
        if context:
            country_value = context.get('country', '')
            # Handle None values - convert to empty string before calling lower()
            if country_value is not None:
                country = str(country_value).lower()
        
        if country == 'singapore':
            if not re.match(self.POSTAL_CODE_PATTERNS['singapore'], value):
                raise InvalidPostalCodeError('Singapore postal code must be 6 digits')
        
        return value


class CountryValidator(ValidatorStrategy):
    """Validator for country field"""
    
    ALLOWED_COUNTRIES = {'singapore'}
    
    def validate(self, value: Any, context: Optional[Dict[str, Any]] = None) -> str:
        """Validate country is allowed"""
        if value is None:
            return value
            
        if not isinstance(value, str):
            raise InvalidCountryError('Country must be a string')
        
        country_lower = value.lower()
        if country_lower not in self.ALLOWED_COUNTRIES:
            raise InvalidCountryError(f'Country must be one of: {", ".join(self.ALLOWED_COUNTRIES)}')
        
        return value


class GenderValidator(ValidatorStrategy):
    """Validator for gender enum field"""
    
    def __init__(self, gender_enum):
        """
        Initialize validator with Gender enum.
        
        Args:
            gender_enum: The Gender enum class
        """
        self.gender_enum = gender_enum
        self.allowed_values = [member.value for member in gender_enum]
    
    def validate(self, value: Any, context: Optional[Dict[str, Any]] = None) -> Any:
        """
        Validate gender value matches enum.
        
        Supports both enum members and string values.
        """
        if value is None:
            return value
        
        # If already an enum member, return it
        if isinstance(value, self.gender_enum):
            return value
        
        # If string, try to match with enum values
        if isinstance(value, str):
            # Try exact match first
            try:
                return self.gender_enum(value)
            except ValueError:
                # Try case-insensitive match
                value_lower = value.lower()
                for member in self.gender_enum:
                    if member.value.lower() == value_lower:
                        return member
                
                # No match found
                raise InvalidGenderError(
                    f'Gender must be one of: {", ".join(self.allowed_values)}. '
                    f'Received: "{value}"'
                )
        
        # Invalid type
        raise InvalidGenderError(
            f'Gender must be a string or enum value. Allowed values: {", ".join(self.allowed_values)}'
        )

