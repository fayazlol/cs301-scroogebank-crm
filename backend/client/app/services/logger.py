"""
Logging abstraction following Interface Segregation Principle.
Separates logging concerns from business logic.
"""
import json
import logging
import os
import uuid
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Optional, Dict, Any
import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)


class ClientLogger(ABC):
    """
    Abstract interface for client action logging.
    
    Follows Interface Segregation Principle:
    - Clients depend only on the logging methods they need
    - Can have multiple implementations (file, database, cloud, null)
    """
    
    @abstractmethod
    def log_client_action(
        self,
        action: str,
        client_id: str,
        agent_id: Optional[str] = None,
        agent_name: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Log a client-related action.
        
        Args:
            action: Action type (CREATE_CLIENT, UPDATE_CLIENT, etc.)
            client_id: Client identifier
            agent_id: Agent identifier (optional, for audit purposes)
            agent_name: Agent name (optional, for frontend display)
            details: Additional details to log (optional, may contain updated_fields for UPDATE operations)
        """
        pass


class SQSClientLogger(ClientLogger):
    """
    SQS-based implementation of ClientLogger.
    Sends client action logs to SQS queue for processing by log service.
    
    """
    
    def __init__(self, queue_url: str = None, dlq_url: str = None, region_name: str = None):
        """
        Initialize SQS client logger.
        
        Args:
            queue_url: SQS queue URL (optional, reads from SQS_LOG_QUEUE_URL env var)
            dlq_url: SQS DLQ URL (optional, reads from SQS_LOG_DLQ_URL env var)
            region_name: AWS region (optional, reads from AWS_REGION env var)
        """
        self.queue_url = queue_url or os.getenv('SQS_LOG_QUEUE_URL')
        self.dlq_url = dlq_url or os.getenv('SQS_LOG_DLQ_URL')
        self.region_name = region_name or os.getenv('AWS_REGION', 'ap-southeast-1')
        
        if not self.queue_url:
            logger.warning("SQS_LOG_QUEUE_URL not configured - SQS logging disabled")
            self.enabled = False
            return
        
        try:
            self.sqs_client = boto3.client('sqs', region_name=self.region_name)
            self.enabled = True
            logger.info(f"SQS client logger initialized with queue: {self.queue_url}")
            if self.dlq_url:
                logger.info(f"SQS DLQ configured: {self.dlq_url}")
        except Exception as e:
            logger.error(f"Failed to initialize SQS client: {str(e)}")
            self.enabled = False
    
    def log_client_action(
        self,
        action: str,
        client_id: str,
        agent_id: Optional[str] = None,
        agent_name: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Log a client-related action to SQS.
        
        Args:
            action: Action type (CREATE_CLIENT, UPDATE_CLIENT, etc.)
            client_id: Client identifier
            agent_id: Agent identifier (optional, for audit purposes)
            agent_name: Agent name (optional, for frontend display)
            details: Additional details to log (optional, may contain updated_fields for UPDATE operations)
        """
        if not self.enabled:
            return
        
        log_entry = self._build_log_entry(action, client_id, agent_id, agent_name, details)
        self._send_to_sqs(log_entry)
    
    def _build_log_entry(
        self,
        action: str,
        client_id: str,
        agent_id: Optional[str],
        agent_name: Optional[str],
        details: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Build log entry according to specified format.
        
        Follows Single Responsibility Principle:
        - Separates log entry construction from SQS sending
        - Makes log entry building testable independently
        
        Args:
            action: Action type (CREATE_CLIENT, UPDATE_CLIENT, etc.)
            client_id: Client identifier
            agent_id: Agent identifier (optional)
            agent_name: Agent name (optional)
            details: Additional details to log (optional)
            
        Returns:
            Dict: Formatted log entry ready for SQS
        """
        # Map action to CRUD operation
        crud = self._map_action_to_crud(action)
        
        # Activity is fixed to "Client Profile" for this service
        activity = "Client Profile"
        
        # Build attributesChanged for UPDATE operations
        attributes_changed = self._build_attributes_changed(crud, details)
        
        # Build log entry according to specified format
        log_entry = {
            "logId": str(uuid.uuid4()),
            "clientId": client_id,
            "agentId": agent_id or "",
            "agentName": agent_name or "",
            "crud": crud,
            "activity": activity,
            "dateTime": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        }
        
        # Only include attributesChanged for UPDATE operations
        if attributes_changed:
            log_entry["attributesChanged"] = attributes_changed
        
        return log_entry
    
    def _map_action_to_crud(self, action: str) -> str:
        """
        Map action string to CRUD operation.
        
        Args:
            action: Action type (CREATE_CLIENT, UPDATE_CLIENT, etc.)
            
        Returns:
            str: CRUD operation (CREATE, UPDATE, DELETE, READ)
        """
        crud_mapping = {
            "CREATE_CLIENT": "CREATE",
            "UPDATE_CLIENT": "UPDATE",
            "UPDATE_VERIFICATION_STATUS": "UPDATE",
            "DELETE_CLIENT": "DELETE",
            "VIEW_CLIENT": "READ"
        }
        return crud_mapping.get(action, action)
    
    def _build_attributes_changed(
        self,
        crud: str,
        details: Optional[Dict[str, Any]]
    ) -> Optional[Dict[str, str]]:
        """
        Build attributesChanged dictionary for UPDATE operations.
        
        Args:
            crud: CRUD operation type
            details: Details dictionary containing updated_fields or verification_status
            
        Returns:
            Optional[Dict]: Formatted attributesChanged dict, or None if not applicable
        """
        if crud != "UPDATE" or not details:
            return None
        
        # Handle regular field updates
        updated_fields = details.get("updated_fields", {})
        if updated_fields:
            attributes_changed = {}
            for field_name, field_data in updated_fields.items():
                # Format field name for display (e.g., "first_name" -> "First Name")
                display_name = field_name.replace("_", " ").title()
                
                # Handle both old format (just value) and new format (dict with before/after)
                if isinstance(field_data, dict) and "before" in field_data and "after" in field_data:
                    # New format with before/after
                    before_value = field_data.get("before")
                    after_value = field_data.get("after")
                else:
                    # Old format - just the value (backward compatibility)
                    before_value = None
                    after_value = field_data
                
                attributes_changed[display_name] = {
                    "before": str(before_value) if before_value is not None else "",
                    "after": str(after_value) if after_value is not None else ""
                }
            return attributes_changed
        
        # Handle verification status updates
        if "verification_status" in details:
            verification_status_data = details.get("verification_status")
            
            # Handle both old format (just string) and new format (dict with before/after)
            if isinstance(verification_status_data, dict) and "before" in verification_status_data and "after" in verification_status_data:
                # New format with before/after
                before_status = verification_status_data.get("before", "")
                after_status = verification_status_data.get("after", "")
            else:
                # Old format - just the status string (backward compatibility)
                before_status = ""
                after_status = str(verification_status_data) if verification_status_data is not None else ""
            
            return {
                "Verification Status": {
                    "before": str(before_status) if before_status is not None else "",
                    "after": str(after_status) if after_status is not None else ""
                }
            }
        
        return None
    
    def _send_to_sqs(self, log_entry: Dict[str, Any]) -> bool:
        """
        Send log entry to SQS queue with DLQ fallback.
        
        Args:
            log_entry: Log entry dictionary
        
        Returns:
            bool: True if successfully sent, False otherwise
        """
        try:
            response = self.sqs_client.send_message(
                QueueUrl=self.queue_url,
                MessageBody=json.dumps(log_entry, default=str),
                MessageAttributes={
                    'CRUD': {
                        'StringValue': log_entry.get('crud', 'unknown'),
                        'DataType': 'String'
                    },
                    'Activity': {
                        'StringValue': log_entry.get('activity', 'unknown'),
                        'DataType': 'String'
                    },
                    'ClientId': {
                        'StringValue': log_entry.get('clientId', ''),
                        'DataType': 'String'
                    },
                    'DateTime': {
                        'StringValue': log_entry.get('dateTime', ''),
                        'DataType': 'String'
                    },
                    'Service': {
                        'StringValue': 'client',
                        'DataType': 'String'
                    }
                }
            )
            
            logger.debug(f"SQS client log sent successfully: {response.get('MessageId')}")
            return True
            
        except ClientError as e:
            error_code = e.response['Error']['Code']
            logger.error(f"Failed to send SQS client log ({error_code}): {str(e)}")
            
            # Send to DLQ if available
            if self.dlq_url:
                self._send_to_dlq(log_entry, f"SQS send failed: {error_code} - {str(e)}")
            
            return False
        except Exception as e:
            logger.error(f"Unexpected error sending SQS client log: {str(e)}")
            
            # Send to DLQ if available
            if self.dlq_url:
                self._send_to_dlq(log_entry, f"Unexpected SQS error: {str(e)}")
            
            return False
    
    def _send_to_dlq(self, log_entry: Dict[str, Any], error_reason: str) -> bool:
        """
        Send failed log entry to Dead Letter Queue.
        
        Args:
            log_entry: Original log entry dictionary
            error_reason: Reason for the failure
        
        Returns:
            bool: True if successfully sent to DLQ, False otherwise
        """
        if not self.dlq_url:
            logger.warning("DLQ not configured - cannot send failed log entry")
            return False
        
        try:
            # Enhance log entry with failure information
            dlq_entry = {
                **log_entry,
                "dlq_reason": "SQS_SEND_FAILED",
                "dlq_error": error_reason,
                "dlq_timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
                "original_dateTime": log_entry.get('dateTime')
            }
            
            response = self.sqs_client.send_message(
                QueueUrl=self.dlq_url,
                MessageBody=json.dumps(dlq_entry, default=str),
                MessageAttributes={
                    'EventType': {
                        'StringValue': 'dlq_log_entry',
                        'DataType': 'String'
                    },
                    'OriginalCRUD': {
                        'StringValue': log_entry.get('crud', 'unknown'),
                        'DataType': 'String'
                    },
                    'Level': {
                        'StringValue': 'ERROR',
                        'DataType': 'String'
                    },
                    'DLQReason': {
                        'StringValue': 'SQS_SEND_FAILED',
                        'DataType': 'String'
                    }
                }
            )
            
            logger.info(f"Failed client log entry sent to DLQ: {response.get('MessageId')}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send to DLQ: {str(e)}")
            return False


# Eager initialization of SQS logger at module import time
# This ensures the logger is ready immediately for this frequently-used service
def _initialize_sqs_logger() -> ClientLogger:
    """
    Initialize SQS logger eagerly at module load time.
    
    Returns:
        ClientLogger: Initialized logger instance
    """
    try:
        sqs_logger = SQSClientLogger()
        if not sqs_logger.enabled:
            logger.warning("SQS logging not available - logs will be silently ignored")
        return sqs_logger
    except Exception as e:
        logger.error(f"Failed to initialize SQS logger: {str(e)} - logs will be silently ignored")
        # Create a minimal disabled logger instance
        return type('DisabledLogger', (ClientLogger,), {
            'enabled': False,
            'log_client_action': lambda self, action, client_id, agent_id=None, agent_name=None, details=None: None
        })()

# Eagerly initialize the logger singleton at module import
_sqs_logger = _initialize_sqs_logger()


def get_client_logger() -> ClientLogger:
    """
    Factory function to get client logger instance.
    
    Follows Dependency Inversion Principle:
    - Returns abstraction (ClientLogger), not concrete implementation
    - Can be easily swapped with real implementation later
    
    Returns:
        ClientLogger: Logger instance (SQSClientLogger, disabled if queue not configured)
        
    Note: Logger is eagerly initialized at module import time for performance.
    """
    return _sqs_logger

