"""
Date parsing utility following Single Responsibility Principle.

This module handles all date parsing and normalization logic,
separating it from business logic in commands.
"""
from datetime import datetime, date
from typing import Optional, Union


class DateParser:
    """
    Utility class for parsing and normalizing dates.
    
    Follows Single Responsibility Principle:
    - Only handles date parsing and normalization
    - Reusable across different commands
    """
    
    # Supported date formats (ordered by most common first)
    DATE_FORMATS = [
        '%Y-%m-%d',  # ISO format (frontend standard)
        '%m/%d/%Y',  # US format
        '%d/%m/%Y',  # European format
        '%Y/%m/%d',  # Alternative ISO format
    ]
    
    @classmethod
    def parse_date(cls, value: Optional[Union[str, datetime, date]]) -> Optional[date]:
        """
        Parse a date value from various formats.
        
        Args:
            value: Date value as string, datetime, date, or None
            
        Returns:
            Parsed date object or None
            
        Raises:
            ValueError: If date cannot be parsed from any supported format
        """
        if value is None:
            return None
        
        # If already a date object, return it
        if isinstance(value, date):
            return value
        
        # If datetime, convert to date
        if isinstance(value, datetime):
            return value.date()
        
        # If string, try to parse
        if isinstance(value, str):
            value = value.strip()
            if not value:
                return None
            
            # Try each format
            for fmt in cls.DATE_FORMATS:
                try:
                    return datetime.strptime(value, fmt).date()
                except ValueError:
                    continue
            
            # If all formats fail, raise error
            raise ValueError(
                f'Invalid date format: {value}. '
                f'Expected format: {cls.DATE_FORMATS[0]}'
            )
        
        raise ValueError(f'Unsupported date type: {type(value)}')
    
    @classmethod
    def normalize_for_comparison(
        cls, 
        value: Optional[Union[str, datetime, date]]
    ) -> Optional[date]:
        """
        Normalize a date value for comparison purposes.
        
        Similar to parse_date but more lenient - returns None if parsing fails
        instead of raising an error. Used when comparing existing vs new values.
        
        Args:
            value: Date value to normalize
            
        Returns:
            Normalized date object or None if cannot be parsed
        """
        try:
            return cls.parse_date(value)
        except ValueError:
            return None

