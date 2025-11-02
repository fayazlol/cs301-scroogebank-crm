"""
Failure tracking utility for persistent failures and DLQ management.
Tracks failures and sends them to DLQ when they exceed retry thresholds.
"""
import json
import logging
import os
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, Optional, List
import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)


class FailureTracker:
    """Tracks persistent failures and manages DLQ operations."""
    
    def __init__(self, dlq_url: str = None, region_name: str = None):
        """
        Initialize failure tracker.
        
        """
        self.dlq_url = dlq_url or os.getenv('SQS_LOG_DLQ_URL')
        self.region_name = region_name or os.getenv('AWS_REGION', 'ap-southeast-1')
        
        # In-memory failure tracking (for Lambda execution)
        self.failure_counts: Dict[str, int] = {}
        self.failure_timestamps: Dict[str, datetime] = {}
        
        if not self.dlq_url:
            logger.warning("SQS_LOG_DLQ_URL not configured - failure tracking disabled")
            self.enabled = False
            return
        
        try:
            self.sqs_client = boto3.client('sqs', region_name=self.region_name)
            self.enabled = True
            logger.info(f"Failure tracker initialized with DLQ: {self.dlq_url}")
        except Exception as e:
            logger.error(f"Failed to initialize failure tracker: {str(e)}")
            self.enabled = False
    
    def track_failure(
        self,
        failure_key: str,
        failure_type: str,
        error_message: str,
        context: Dict[str, Any] = None,
        max_retries: int = 3
    ) -> bool:
        """
        Track a failure and send to DLQ if it exceeds retry threshold.
        
        Args:
            failure_key: Unique identifier for this failure (e.g., transaction_id, filename)
            failure_type: Type of failure (e.g., 'transaction_save', 'file_processing')
            error_message: Error message
            context: Additional context information
            max_retries: Maximum number of retries before sending to DLQ
        
        Returns:
            bool: True if sent to DLQ, False if still within retry limit
        """
        current_time = datetime.now(timezone.utc)
        
        # Initialize or increment failure count
        if failure_key not in self.failure_counts:
            self.failure_counts[failure_key] = 0
            self.failure_timestamps[failure_key] = current_time
        
        self.failure_counts[failure_key] += 1
        failure_count = self.failure_counts[failure_key]
        
        logger.warning(
            f"Failure tracked: {failure_type} for {failure_key} "
            f"(attempt {failure_count}/{max_retries + 1})"
        )
        
        # Check if we've exceeded retry threshold
        if failure_count > max_retries:
            return self._send_to_dlq(
                failure_key=failure_key,
                failure_type=failure_type,
                error_message=error_message,
                failure_count=failure_count,
                first_failure_time=self.failure_timestamps[failure_key],
                context=context or {}
            )
        
        return False
    
    def _send_to_dlq(
        self,
        failure_key: str,
        failure_type: str,
        error_message: str,
        failure_count: int,
        first_failure_time: datetime,
        context: Dict[str, Any]
    ) -> bool:
        """
        Send persistent failure to Dead Letter Queue.
        
        Args:
            failure_key: Unique identifier for this failure
            failure_type: Type of failure
            error_message: Error message
            failure_count: Number of failures
            first_failure_time: When the first failure occurred
            context: Additional context
        
        Returns:
            bool: True if successfully sent to DLQ
        """
        if not self.enabled:
            logger.error(f"Cannot send to DLQ - failure tracker disabled")
            return False
        
        try:
            dlq_message = {
                "failure_key": failure_key,
                "failure_type": failure_type,
                "error_message": error_message,
                "failure_count": failure_count,
                "first_failure_time": first_failure_time.isoformat(),
                "dlq_timestamp": datetime.now(timezone.utc).isoformat(),
                "context": context,
                "source": "transaction_processor",
                "severity": "CRITICAL"
            }
            
            response = self.sqs_client.send_message(
                QueueUrl=self.dlq_url,
                MessageBody=json.dumps(dlq_message, default=str),
                MessageAttributes={
                    'FailureType': {
                        'StringValue': failure_type,
                        'DataType': 'String'
                    },
                    'FailureKey': {
                        'StringValue': failure_key,
                        'DataType': 'String'
                    },
                    'Severity': {
                        'StringValue': 'CRITICAL',
                        'DataType': 'String'
                    },
                    'FailureCount': {
                        'StringValue': str(failure_count),
                        'DataType': 'Number'
                    }
                }
            )
            
            logger.error(
                f"Persistent failure sent to DLQ: {failure_key} "
                f"({failure_type}) - MessageId: {response.get('MessageId')}"
            )
            
            # Clear the failure tracking for this key since it's now in DLQ
            self._clear_failure_tracking(failure_key)
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to send persistent failure to DLQ: {str(e)}")
            return False
    
    def _clear_failure_tracking(self, failure_key: str):
        """Clear failure tracking for a specific key."""
        if failure_key in self.failure_counts:
            del self.failure_counts[failure_key]
        if failure_key in self.failure_timestamps:
            del self.failure_timestamps[failure_key]
    
    def clear_success(self, failure_key: str):
        """Clear failure tracking when operation succeeds."""
        if failure_key in self.failure_counts:
            logger.info(f"Clearing failure tracking for successful operation: {failure_key}")
            self._clear_failure_tracking(failure_key)
    
    def get_failure_stats(self) -> Dict[str, Any]:
        """Get current failure statistics."""
        return {
            "total_tracked_failures": len(self.failure_counts),
            "failure_counts": dict(self.failure_counts),
            "oldest_failure": min(self.failure_timestamps.values()).isoformat() if self.failure_timestamps else None,
            "newest_failure": max(self.failure_timestamps.values()).isoformat() if self.failure_timestamps else None
        }
    
    def cleanup_old_failures(self, max_age_hours: int = 24):
        """Clean up failure tracking for entries older than specified hours."""
        cutoff_time = datetime.now(timezone.utc) - timedelta(hours=max_age_hours)
        keys_to_remove = []
        
        for key, timestamp in self.failure_timestamps.items():
            if timestamp < cutoff_time:
                keys_to_remove.append(key)
        
        for key in keys_to_remove:
            self._clear_failure_tracking(key)
        
        if keys_to_remove:
            logger.info(f"Cleaned up {len(keys_to_remove)} old failure tracking entries")


# Global failure tracker instance
failure_tracker = FailureTracker()
