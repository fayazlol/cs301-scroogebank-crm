"""Shared utility functions for log processing."""
import logging
from datetime import datetime, timezone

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