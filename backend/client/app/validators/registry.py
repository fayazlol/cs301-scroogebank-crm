"""
Validator Registry pattern.
Centralizes validator management and allows easy extension.
"""
from typing import Any, Dict, Optional
from app.validators.strategies import (
    ValidatorStrategy, 
    NameValidator, 
    DateOfBirthValidator, 
    PhoneValidator, 
    PostalCodeValidator, 
    CountryValidator,
    GenderValidator
)


class ValidatorRegistry:
    """
    Registry pattern for validators.
    Centralizes validator management and allows easy extension.
    """
    
    _instance: Optional['ValidatorRegistry'] = None
    _validators: Dict[str, ValidatorStrategy] = {}
    
    def __new__(cls):
        """Singleton pattern for registry"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialize_defaults()
        return cls._instance
    
    def _initialize_defaults(self) -> None:
        """Initialize default validators"""
        # Import Gender enum here to avoid circular imports
        from app.models.enums import Gender
        
        self.register('first_name', NameValidator())
        self.register('last_name', NameValidator())
        self.register('date_of_birth', DateOfBirthValidator())
        self.register('phone', PhoneValidator())
        self.register('postal_code', PostalCodeValidator())
        self.register('country', CountryValidator())
        self.register('gender', GenderValidator(Gender))
    
    def register(self, field_name: str, validator: ValidatorStrategy) -> None:
        """Register a validator for a field"""
        self._validators[field_name] = validator
    
    def get_validator(self, field_name: str) -> Optional[ValidatorStrategy]:
        """Get validator for a field"""
        return self._validators.get(field_name)
    
    def validate_field(self, field_name: str, value: Any, context: Optional[Dict[str, Any]] = None) -> Any:
        """Validate a field using registered validator"""
        validator = self.get_validator(field_name)
        if validator:
            # Add field_name to context so validators can use it in error messages
            if context is None:
                context = {}
            context = {**context, 'field_name': field_name}
            return validator.validate(value, context)
        return value


# Global registry instance
validator_registry = ValidatorRegistry()


# Helper function for cleaner Pydantic validator syntax
def validate(field_name: str, value: Any, context: Optional[Dict[str, Any]] = None) -> Any:
    """
    Convenience function to validate a field using the registry.
    
    Usage in Pydantic validators:
        @validator('phone')
        def validate_phone(cls, v):
            return validate('phone', v)
    
    For context-dependent validation:
        @validator('postal_code')
        def validate_postal_code(cls, v, values):
            return validate('postal_code', v, {'country': values.get('country')})
    """
    return validator_registry.validate_field(field_name, value, context)
