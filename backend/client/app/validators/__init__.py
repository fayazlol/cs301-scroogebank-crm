"""
Validators module for client models.

This module implements the Strategy pattern for validation logic,
following SOLID principles:
- Single Responsibility: Each validator handles one validation concern
- Open/Closed: Easy to extend with new validators without modifying existing code
- Dependency Inversion: Models depend on validator abstractions, not implementations
"""
from .strategies import (
    ValidatorStrategy,
    NameValidator,
    DateOfBirthValidator,
    PhoneValidator,
    PostalCodeValidator,
    CountryValidator,
    GenderValidator
)
from .registry import ValidatorRegistry, validator_registry, validate

__all__ = [
    'ValidatorStrategy',
    'NameValidator',
    'DateOfBirthValidator',
    'PhoneValidator',
    'PostalCodeValidator',
    'CountryValidator',
    'GenderValidator',
    'ValidatorRegistry',
    'validator_registry',
    'validate',
]

