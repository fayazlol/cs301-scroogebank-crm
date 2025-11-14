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


class UserLogger(ABC):
    """
    Abstract interface for user action logging.
    
    Follows Interface Segregation Principle:
    - Clients depend only on the logging methods they need
    - Can have multiple implementations (file, database, cloud, null)
    """
    
    @abstractmethod
    def log_user_action(
        self,
        action: str,
        target_user_id: Optional[str] = None,
        target_username: Optional[str] = None,
        user_id: Optional[str] = None,
        user_name: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Log a user-related action.
        
        Args:
            action: Action type (CREATE_USER, UPDATE_USER, etc.)
            target_user_id: Target user's ID (optional, Cognito sub of the user being acted upon)
            target_username: Target user's username (optional, username of the user being acted upon)
            user_id: User identifier (optional, for audit purposes - the user performing the action)
            user_name: User name (optional, for frontend display - the user performing the action)
            details: Additional details to log (optional, may contain updated_fields for UPDATE operations)
        """
        pass


class SQSUserLogger(UserLogger):
    """
    SQS-based implementation of UserLogger.
    Sends user action logs to SQS queue for processing by log service.
    
    """
    
    def __init__(self, queue_url: str = None, dlq_url: str = None, region_name: str = None):
        """
        Initialize SQS user logger.
        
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
            logger.info(f"SQS user logger initialized with queue: {self.queue_url}")
            if self.dlq_url:
                logger.info(f"SQS DLQ configured: {self.dlq_url}")
        except Exception as e:
            logger.error(f"Failed to initialize SQS client: {str(e)}")
            self.enabled = False
    
    def log_user_action(
        self,
        action: str,
        target_user_id: Optional[str] = None,
        target_username: Optional[str] = None,
        user_id: Optional[str] = None,
        user_name: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Log a user-related action to SQS.
        
        Args:
            action: Action type (CREATE_USER, UPDATE_USER, etc.)
            target_user_id: Target user's ID (optional, Cognito sub of the user being acted upon)
            target_username: Target user's username (optional, username of the user being acted upon)
            user_id: User identifier (optional, for audit purposes - the user performing the action)
            user_name: User name (optional, for frontend display - the user performing the action)
            details: Additional details to log (optional, may contain updated_fields for UPDATE operations)
        """
        if not self.enabled:
            return
        
        log_entry = self._build_log_entry(action, target_user_id, target_username, user_id, user_name, details)
        self._send_to_sqs(log_entry)
    
    def _build_log_entry(
        self,
        action: str,
        target_user_id: Optional[str],
        target_username: Optional[str],
        user_id: Optional[str],
        user_name: Optional[str],
        details: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Build log entry according to specified format.
        
        Follows Single Responsibility Principle:
        - Separates log entry construction from SQS sending
        - Makes log entry building testable independently
        
        Args:
            action: Action type (CREATE_USER, UPDATE_USER, etc.)
            target_user_id: Target user's ID (optional - Cognito sub of the user being acted upon)
            target_username: Target user's username (optional - username of the user being acted upon)
            user_id: User identifier (optional - the user performing the action)
            user_name: User name (optional - the user performing the action)
            details: Additional details to log (optional)
            
        Returns:
            Dict: Formatted log entry ready for SQS
        """
        # Map action to CRUD operation
        activity_type = self._map_action_to_crud(action)
        
        # Build attributes_changed for UPDATE operations
        attributes_changed = self._build_attributes_changed(activity_type, details)
        
        # Build log entry with field names matching DynamoDB schema
        log_entry = {
            "event_type": "user_management_action",  # Required for log processor routing
            "activity_id": str(uuid.uuid4()),
            "target_user_id": target_user_id or "",
            "target_username": target_username or "",
            "user_id": user_id or "",
            "user_name": user_name or "",
            "activity_type": activity_type,
            "date_time": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        }
        
        # Only include attributes_changed for UPDATE operations
        if attributes_changed:
            log_entry["attributes_changed"] = attributes_changed
        
        return log_entry
    
    def _map_action_to_crud(self, action: str) -> str:
        """
        Map action string to CRUD operation.
        
        Args:
            action: Action type (CREATE_USER, UPDATE_USER, etc.)
            
        Returns:
            str: CRUD operation (CREATE, UPDATE, DELETE, READ)
        """
        crud_mapping = {
            "CREATE_USER": "CREATE",
            "UPDATE_USER": "UPDATE",
            "DISABLE_USER": "DELETE",
            "VIEW_USER": "READ",
            "GET_ALL_USERS": "READ"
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
            details: Details dictionary containing updated_fields
            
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
                # Handle both old format (just value) and new format (dict with before/after)
                if isinstance(field_data, dict) and "before" in field_data and "after" in field_data:
                    # New format with before/after
                    before_value = field_data.get("before")
                    after_value = field_data.get("after")
                else:
                    # Old format - just the value (backward compatibility)
                    before_value = None
                    after_value = field_data
                
                attributes_changed[field_name] = {
                    "before": str(before_value) if before_value is not None else "",
                    "after": str(after_value) if after_value is not None else ""
                }
            return attributes_changed
        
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
                        'StringValue': log_entry.get('activity_type', 'unknown'),
                        'DataType': 'String'
                    },
                    'TargetUserId': {
                        'StringValue': log_entry.get('target_user_id', ''),
                        'DataType': 'String'
                    },
                    'TargetUsername': {
                        'StringValue': log_entry.get('target_username', ''),
                        'DataType': 'String'
                    },
                    'DateTime': {
                        'StringValue': log_entry.get('date_time', ''),
                        'DataType': 'String'
                    },
                    'Service': {
                        'StringValue': 'user',
                        'DataType': 'String'
                    }
                }
            )
            
            logger.debug(f"SQS user log sent successfully: {response.get('MessageId')}")
            return True
            
        except ClientError as e:
            error_code = e.response['Error']['Code']
            logger.error(f"Failed to send SQS user log ({error_code}): {str(e)}")
            
            # Send to DLQ if available
            if self.dlq_url:
                self._send_to_dlq(log_entry, f"SQS send failed: {error_code} - {str(e)}")
            
            return False
        except Exception as e:
            logger.error(f"Unexpected error sending SQS user log: {str(e)}")
            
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
                        'StringValue': log_entry.get('activity_type', 'unknown'),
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
            
            logger.info(f"Failed user log entry sent to DLQ: {response.get('MessageId')}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send to DLQ: {str(e)}")
            return False


# Eager initialization of SQS logger at module import time
# This ensures the logger is ready immediately for this frequently-used service
def _initialize_sqs_logger() -> UserLogger:
    """
    Initialize SQS logger eagerly at module load time.
    
    Returns:
        UserLogger: Initialized logger instance
    """
    try:
        sqs_logger = SQSUserLogger()
        if not sqs_logger.enabled:
            logger.warning("SQS logging not available - logs will be silently ignored")
        return sqs_logger
    except Exception as e:
        logger.error(f"Failed to initialize SQS logger: {str(e)} - logs will be silently ignored")
        # Create a minimal disabled logger instance
        return type('DisabledLogger', (UserLogger,), {
            'enabled': False,
            'log_user_action': lambda self, action, target_user_id=None, target_username=None, user_id=None, user_name=None, details=None: None
        })()

# Eagerly initialize the logger singleton at module import
_sqs_logger = _initialize_sqs_logger()


def get_user_logger() -> UserLogger:
    """
    Factory function to get user logger instance.
    
    Follows Dependency Inversion Principle:
    - Returns abstraction (UserLogger), not concrete implementation
    - Can be easily swapped with real implementation later
    
    Returns:
        UserLogger: Logger instance (SQSUserLogger, disabled if queue not configured)
        
    Note: Logger is eagerly initialized at module import time for performance.
    """
    return _sqs_logger

