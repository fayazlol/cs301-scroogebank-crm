"""Base handler for log processing."""
from abc import ABC, abstractmethod
from typing import Dict, Any
from datetime import datetime, timezone
import uuid

try:
    from helpers import get_unix_timestamp, clean_none_values
except ImportError:
    from backend.log.helpers import get_unix_timestamp, clean_none_values


class BaseLogHandler(ABC):
    """Abstract base class for log handlers."""
    
    def __init__(self, table_name: str):
        self.table_name = table_name
    
    @abstractmethod
    def create_dynamodb_item(self, audit_payload: Dict[str, Any]) -> Dict[str, Any]:
        """Create DynamoDB item with table-specific schema."""
        pass

    def process_record(self, audit_payload: Dict[str, Any]) -> Dict[str, Any]:
        """Process audit record and return DynamoDB item."""
        item = self.create_dynamodb_item(audit_payload=audit_payload)
        return item
