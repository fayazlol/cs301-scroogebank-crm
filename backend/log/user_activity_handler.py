"""Handler for user activity log events."""
import json
import uuid
from typing import Dict, Any
from datetime import datetime, timezone

try:
    from base_handler import BaseLogHandler
    from helpers import get_unix_timestamp, clean_none_values
except ImportError:
    from backend.log.base_handler import BaseLogHandler
    from backend.log.helpers import get_unix_timestamp, clean_none_values


class UserActivityHandler(BaseLogHandler):
    """Handler for user activity log events."""

    def create_dynamodb_item(self, audit_payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create DynamoDB item for user activity.
        
        Handles both:
        - client_profile_action events from client service (has client_id)
        - user_management_action events from user service (has target_user_id and target_username)
        
        Payload fields now match DynamoDB field names (snake_case).
        Maps to user_activity table schema:
        - activity_id (hash key): activity_id from payload
        - timestamp (range key): Unix timestamp from date_time
        - user_id (GSI): user_id from payload
        - activity_type (GSI): activity_type from payload
        """
        # Get activity_id or generate one
        activity_id = audit_payload.get('activity_id') or str(uuid.uuid4())
        
        # Get timestamp and convert to Unix timestamp
        date_time = audit_payload.get('date_time', datetime.now(timezone.utc).isoformat())
        numeric_timestamp = get_unix_timestamp(date_time)
        
        event_type = audit_payload.get('event_type', 'client_profile_action')
        
        # Build DynamoDB item - payload fields now match DynamoDB schema
        item = {
            'activity_id': activity_id,  # Hash key
            'timestamp': numeric_timestamp,  # Range key (Unix timestamp)
            'user_id': audit_payload.get('user_id', ''),  # GSI: UserActivityIndex hash key
            'activity_type': audit_payload.get('activity_type', ''),  # GSI: ActivityTypeIndex hash key
            'event_type': event_type,
            'user_name': audit_payload.get('user_name', ''),
            'date_time': date_time,  # Keep ISO format for reference
        }
        
        # Handle different event types with their specific fields
        if event_type == 'client_profile_action':
            # Client service logs have client_id
            item['client_id'] = audit_payload.get('client_id', '')
        elif event_type == 'user_management_action':
            # User service logs have target_user_id and target_username
            item['target_user_id'] = audit_payload.get('target_user_id', '')
            item['target_username'] = audit_payload.get('target_username', '')
        
        # Add attributes_changed if present (for UPDATE operations)
        attributes_changed = audit_payload.get('attributes_changed')
        if attributes_changed:
            item['attributes_changed'] = attributes_changed
        
        # Clean None values and return
        return clean_none_values(item)
