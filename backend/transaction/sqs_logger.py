"""
SQS logging utility for transaction processing.
Sends structured logs to SQS for monitoring and debugging.
"""
import json
import logging
import os
from datetime import datetime, timezone
from typing import Dict, Any, Optional
import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)


class SQSLogger:
    """SQS logging utility for transaction processing events with DLQ support."""
    
    def __init__(self, queue_url: str = None, dlq_url: str = None, region_name: str = None):
        """
        Initialize SQS logger with DLQ support.
        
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
            logger.info(f"SQS logger initialized with queue: {self.queue_url}")
            if self.dlq_url:
                logger.info(f"SQS DLQ configured: {self.dlq_url}")
        except Exception as e:
            logger.error(f"Failed to initialize SQS client: {str(e)}")
            self.enabled = False
    
    def log_transaction_event(
        self,
        event_type: str,
        transaction_id: str = None,
        client_id: str = None,
        message: str = None,
        metadata: Dict[str, Any] = None,
        level: str = "INFO"
    ) -> bool:
        """
        Log a transaction-related event to SQS.
        
        Args:
            event_type: Type of event (e.g., 'transaction_processed', 'transaction_failed')
            transaction_id: Transaction ID (optional)
            client_id: Client ID (optional)
            message: Human-readable message (optional)
            metadata: Additional metadata (optional)
            level: Log level (INFO, WARNING, ERROR)
        
        Returns:
            bool: True if successfully sent, False otherwise
        """
        if not self.enabled:
            return False
        
        log_entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": level,
            "event_type": event_type,
            "transaction_id": transaction_id,
            "client_id": client_id,
            "message": message,
            "metadata": metadata or {}
        }
        
        return self._send_to_sqs(log_entry)
    
    def log_file_processing_event(
        self,
        event_type: str,
        filename: str = None,
        file_size: int = None,
        records_processed: int = None,
        records_failed: int = None,
        message: str = None,
        metadata: Dict[str, Any] = None,
        level: str = "INFO"
    ) -> bool:
        """
        Log a file processing event to SQS.
        
        Args:
            event_type: Type of event (e.g., 'file_processed', 'file_failed')
            filename: Name of the file (optional)
            file_size: Size of the file in bytes (optional)
            records_processed: Number of records processed (optional)
            records_failed: Number of records that failed (optional)
            message: Human-readable message (optional)
            metadata: Additional metadata (optional)
            level: Log level (INFO, WARNING, ERROR)
        
        Returns:
            bool: True if successfully sent, False otherwise
        """
        if not self.enabled:
            return False
        
        log_entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": level,
            "event_type": event_type,
            "filename": filename,
            "file_size": file_size,
            "records_processed": records_processed,
            "records_failed": records_failed,
            "message": message,
            "metadata": metadata or {}
        }
        
        return self._send_to_sqs(log_entry)
    
    def log_system_event(
        self,
        event_type: str,
        message: str,
        metadata: Dict[str, Any] = None,
        level: str = "INFO"
    ) -> bool:
        """
        Log a system-level event to SQS.
        
        Args:
            event_type: Type of event (e.g., 'lambda_started', 'lambda_completed')
            message: Human-readable message
            metadata: Additional metadata (optional)
            level: Log level (INFO, WARNING, ERROR)
        
        Returns:
            bool: True if successfully sent, False otherwise
        """
        if not self.enabled:
            return False
        
        log_entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": level,
            "event_type": event_type,
            "message": message,
            "metadata": metadata or {}
        }
        
        return self._send_to_sqs(log_entry)
    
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
                    'EventType': {
                        'StringValue': log_entry.get('event_type', 'unknown'),
                        'DataType': 'String'
                    },
                    'Level': {
                        'StringValue': log_entry.get('level', 'INFO'),
                        'DataType': 'String'
                    },
                    'Timestamp': {
                        'StringValue': log_entry.get('timestamp', ''),
                        'DataType': 'String'
                    }
                }
            )
            
            logger.debug(f"SQS log sent successfully: {response.get('MessageId')}")
            return True
            
        except ClientError as e:
            error_code = e.response['Error']['Code']
            logger.error(f"Failed to send SQS log ({error_code}): {str(e)}")
            
            # Send to DLQ if available
            if self.dlq_url:
                self._send_to_dlq(log_entry, f"SQS send failed: {error_code} - {str(e)}")
            
            return False
        except Exception as e:
            logger.error(f"Unexpected error sending SQS log: {str(e)}")
            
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
                "dlq_timestamp": datetime.now(timezone.utc).isoformat(),
                "original_timestamp": log_entry.get('timestamp')
            }
            
            response = self.sqs_client.send_message(
                QueueUrl=self.dlq_url,
                MessageBody=json.dumps(dlq_entry, default=str),
                MessageAttributes={
                    'EventType': {
                        'StringValue': 'dlq_log_entry',
                        'DataType': 'String'
                    },
                    'OriginalEventType': {
                        'StringValue': log_entry.get('event_type', 'unknown'),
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
            
            logger.info(f"Failed log entry sent to DLQ: {response.get('MessageId')}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send to DLQ: {str(e)}")
            return False


# Global SQS logger instance - will be initialized in lambda_handler
sqs_logger = None

def initialize_sqs_logger():
    """Initialize the global SQS logger instance."""
    global sqs_logger
    if sqs_logger is None:
        sqs_logger = SQSLogger()
    return sqs_logger
