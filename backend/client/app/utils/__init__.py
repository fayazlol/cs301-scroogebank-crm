"""
Utility modules for client application.

These modules follow SOLID principles and design patterns:
- Single Responsibility: Each utility has one clear purpose
- Open/Closed: Utilities can be extended without modification
- Dependency Inversion: Utilities depend on abstractions where applicable
"""
from app.utils.date_parser import DateParser
from app.utils.field_comparator import FieldComparator, FieldComparisonStrategy
from app.utils.validation_error_handler import extract_validation_error_message

__all__ = [
    'DateParser', 
    'FieldComparator', 
    'FieldComparisonStrategy',
    'extract_validation_error_message'
]

