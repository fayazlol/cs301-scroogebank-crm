"""Handler for transaction log events."""
import json
from typing import Dict, Any
from datetime import datetime, timezone
import uuid

from base_handler import BaseLogHandler
from helpers import get_unix_timestamp, clean_none_values


class TransactionLogHandler(BaseLogHandler):
    """Handler for transaction log events."""
    
    def create_dynamodb_item(self, audit_payload: Dict[str, Any]) -> Dict[str, Any]:
        """Create DynamoDB item for transaction logs."""
        
        log_id = audit_payload.get('log_id') or str(uuid.uuid4())

        # Convert timestamp
        timestamp_string = audit_payload.get('timestamp', datetime.now(timezone.utc).isoformat())
        numeric_timestamp = get_unix_timestamp(timestamp_string)
        
        # Build base item
        item = {
            'log_id': log_id,
            'timestamp': numeric_timestamp,
            'level': audit_payload.get('level'),
            'event_type': audit_payload.get('event_type'),
            'filename': audit_payload.get('filename'),
            'records_processed': audit_payload.get('records_processed', 0),
            'records_failed': audit_payload.get('records_failed', 0),
        }
        
        return clean_none_values(item)