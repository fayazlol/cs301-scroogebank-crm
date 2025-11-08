"""Shared utility functions for log processing."""
import logging
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Dict

logger = logging.getLogger(__name__)


def get_unix_timestamp(iso_time_string: str) -> int:
    """Converts an ISO 8601 string to an integer Unix epoch timestamp."""
    try:
        dt = datetime.fromisoformat(iso_time_string.replace('Z', '+00:00'))
        return int(dt.timestamp())
    except Exception:
        logger.warning(f"Failed to parse timestamp: {iso_time_string}. Using current time.")
        return int(datetime.now(timezone.utc).timestamp())


def clean_none_values(data: dict) -> dict:
    """Remove None values from dictionary."""
    return {k: v for k, v in data.items() if v is not None}


def convert_floats_to_decimal(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Recursively convert all float values to Decimal for DynamoDB compatibility.
    DynamoDB does not support float types - only Decimal.
    
    Args:
        data: Dictionary that may contain float values
    
    Returns:
        Dictionary with all floats converted to Decimal
    """
    if isinstance(data, dict):
        return {k: convert_floats_to_decimal(v) for k, v in data.items()}
    elif isinstance(data, list):
        return [convert_floats_to_decimal(item) for item in data]
    elif isinstance(data, float):
        return Decimal(str(data))
    else:
        return data