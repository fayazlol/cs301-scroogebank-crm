"""Handler for application log events."""
import json
from typing import Dict, Any
from datetime import datetime, timezone

try:
    from base_handler import BaseLogHandler
    from helpers import get_unix_timestamp, clean_none_values
except ImportError:
    from backend.log.base_handler import BaseLogHandler
    from backend.log.helpers import get_unix_timestamp, clean_none_values


class ApplicationLogHandler(BaseLogHandler): 
    """Handler for application log events."""

    def create_dynamodb_item(self, audit_payload: Dict[str, Any]) -> Dict[str, Any]:
        """Create DynamoDB item for application logs.""" 
