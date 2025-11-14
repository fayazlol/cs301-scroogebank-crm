"""Handler for transaction log events."""
import json
from typing import Dict, Any
from datetime import datetime, timezone
from decimal import Decimal
import uuid

try:
    from base_handler import BaseLogHandler
    from helpers import get_unix_timestamp, clean_none_values, convert_floats_to_decimal
except ImportError:
    from backend.log.base_handler import BaseLogHandler
    from backend.log.helpers import get_unix_timestamp, clean_none_values, convert_floats_to_decimal


class TransactionLogHandler(BaseLogHandler):
    """Handler for transaction log events with event-specific attributes."""
    
    def create_dynamodb_item(self, audit_payload: Dict[str, Any]) -> Dict[str, Any]:
        """Create DynamoDB item for transaction logs with event-specific attributes."""
        
        log_id = audit_payload.get('log_id') or str(uuid.uuid4())
        timestamp_string = audit_payload.get('timestamp', datetime.now(timezone.utc).isoformat())
        numeric_timestamp = get_unix_timestamp(timestamp_string)
        event_type = audit_payload.get('event_type')
        
        # Base item with required keys (partition, sort, GSI keys)
        item = {
            'log_id': log_id,
            'timestamp': numeric_timestamp,
            'level': audit_payload.get('level', 'INFO'),
            'event_type': event_type,
        }
        
        # Add event-specific attributes based on event type
        if event_type == 'file_processing_completed':
            # Attributes for completed file processing
            item.update({
                'filename': audit_payload.get('filename'),
                'records_processed': audit_payload.get('records_processed', 0),
                'records_failed': audit_payload.get('records_failed', 0),
                'message': audit_payload.get('message'),
            })
            
            # Add metadata fields if present
            metadata = audit_payload.get('metadata', {})
            if metadata:
                # Convert success_rate from float to Decimal for DynamoDB
                success_rate = metadata.get('success_rate', 0.0)
                if isinstance(success_rate, float):
                    success_rate = Decimal(str(success_rate))
                
                item.update({
                    'total_transactions': metadata.get('total_transactions', 0),
                    'transactions_skipped': metadata.get('transactions_skipped', 0),
                    'success_rate': success_rate,
                })
        
        elif event_type == 'file_content_retrieved':
            # Attributes for file content retrieval
            item.update({
                'filename': audit_payload.get('filename'),
                'message': audit_payload.get('message'),
            })
            
            # Add metadata fields if present
            metadata = audit_payload.get('metadata', {})
            if metadata:
                item.update({
                    'remote_path': metadata.get('remote_path'),
                    'host': metadata.get('host'),
                    'content_preview': metadata.get('content_preview', '')[:500],  # Limit preview size
                })
        
        elif event_type == 'file_processing_failure':
            # Attributes for file processing failures
            item.update({
                'filename': audit_payload.get('filename'),
                'message': audit_payload.get('message'),
            })
            
            # Add metadata fields if present
            metadata = audit_payload.get('metadata', {})
            if metadata:
                item.update({
                    'error_type': metadata.get('error_type'),
                    'error_details': metadata.get('error_details'),
                    'remote_path': metadata.get('remote_path'),
                    'host': metadata.get('host'),
                    'sftp_host': metadata.get('sftp_host'),
                    'sftp_path': metadata.get('sftp_path'),
                    'username': metadata.get('username'),
                    'port': metadata.get('port'),
                })
        
        else:
            # Generic handler for other event types
            item.update({
                'filename': audit_payload.get('filename'),
                'records_processed': audit_payload.get('records_processed', 0),
                'records_failed': audit_payload.get('records_failed', 0),
                'message': audit_payload.get('message'),
            })
            
            # Add all metadata as-is for unknown event types
            metadata = audit_payload.get('metadata', {})
            if metadata:
                # Convert any floats to Decimal for DynamoDB compatibility
                item.update(convert_floats_to_decimal(metadata))
        
        # Convert any remaining floats to Decimal and clean None values
        item = convert_floats_to_decimal(item)
        return clean_none_values(item)
