"""
Field comparison utility using Strategy Pattern.

Follows Open/Closed Principle:
- Easy to extend with new field comparison strategies
- Closed for modification of existing comparison logic

Follows Single Responsibility Principle:
- Each strategy handles one type of field comparison
"""
from abc import ABC, abstractmethod
from datetime import date, datetime
from typing import Any, Optional, Dict
from app.utils.date_parser import DateParser


class FieldComparisonStrategy(ABC):
    """
    Abstract base class for field comparison strategies.
    
    Strategy Pattern: Each field type can have its own comparison logic.
    """
    
    @abstractmethod
    def normalize(self, value: Any) -> Any:
        """
        Normalize a value for comparison.
        
        Args:
            value: Value to normalize
            
        Returns:
            Normalized value
        """
        pass
    
    @abstractmethod
    def are_equal(self, new_value: Any, existing_value: Any) -> bool:
        """
        Compare two values to determine if they are equal.
        
        Args:
            new_value: New value to compare
            existing_value: Existing value to compare
            
        Returns:
            True if values are equal, False otherwise
        """
        pass


class DefaultFieldComparisonStrategy(FieldComparisonStrategy):
    """
    Default comparison strategy for most fields.
    
    Uses simple equality comparison after normalization.
    """
    
    def normalize(self, value: Any) -> Any:
        """Normalize value (no-op for default strategy)"""
        return value
    
    def are_equal(self, new_value: Any, existing_value: Any) -> bool:
        """Compare values using simple equality"""
        return new_value == existing_value


class DateFieldComparisonStrategy(FieldComparisonStrategy):
    """
    Comparison strategy for date fields.
    
    Handles normalization of dates from various formats.
    """
    
    def normalize(self, value: Any) -> Optional[date]:
        """Normalize date value for comparison"""
        return DateParser.normalize_for_comparison(value)
    
    def are_equal(self, new_value: Any, existing_value: Any) -> bool:
        """Compare date values after normalization"""
        normalized_new = self.normalize(new_value)
        normalized_existing = self.normalize(existing_value)
        
        # Both None means equal
        if normalized_new is None and normalized_existing is None:
            return True
        
        # One None means not equal
        if normalized_new is None or normalized_existing is None:
            return False
        
        return normalized_new == normalized_existing


class FieldComparator:
    """
    Field comparator using Strategy Pattern.
    
    Follows Dependency Inversion Principle:
    - Depends on FieldComparisonStrategy abstraction
    - Concrete strategies can be injected or registered
    """
    
    def __init__(self):
        """Initialize with default strategies"""
        self._strategies: Dict[str, FieldComparisonStrategy] = {
            'date_of_birth': DateFieldComparisonStrategy(),
        }
        self._default_strategy = DefaultFieldComparisonStrategy()
    
    def register_strategy(
        self, 
        field_name: str, 
        strategy: FieldComparisonStrategy
    ) -> None:
        """
        Register a custom comparison strategy for a field.
        
        Follows Open/Closed Principle:
        - Can extend with new strategies without modifying existing code
        
        Args:
            field_name: Name of the field
            strategy: Comparison strategy to use
        """
        self._strategies[field_name] = strategy
    
    def get_strategy(self, field_name: str) -> FieldComparisonStrategy:
        """
        Get the comparison strategy for a field.
        
        Args:
            field_name: Name of the field
            
        Returns:
            Comparison strategy for the field (or default if not found)
        """
        return self._strategies.get(field_name, self._default_strategy)
    
    def has_changed(
        self, 
        field_name: str, 
        new_value: Any, 
        existing_value: Any
    ) -> bool:
        """
        Determine if a field value has changed.
        
        Args:
            field_name: Name of the field
            new_value: New value to compare
            existing_value: Existing value to compare
            
        Returns:
            True if field has changed, False otherwise
        """
        # Skip None values (they indicate field not being updated)
        if new_value is None:
            return False
        
        strategy = self.get_strategy(field_name)
        return not strategy.are_equal(new_value, existing_value)
    
    def find_changed_fields(
        self,
        new_data: Dict[str, Any],
        existing_data: Any
    ) -> Dict[str, Any]:
        """
        Find all fields that have changed between new and existing data.
        
        Args:
            new_data: Dictionary of new field values
            existing_data: Existing data object (with attributes)
            
        Returns:
            Dictionary of only changed fields
        """
        changed_fields = {}
        
        for field_name, new_value in new_data.items():
            if new_value is None:
                continue  # Skip None values
            
            # Get existing value from object
            existing_value = getattr(existing_data, field_name, None)
            
            # Check if field has changed
            if self.has_changed(field_name, new_value, existing_value):
                changed_fields[field_name] = new_value
        
        return changed_fields

