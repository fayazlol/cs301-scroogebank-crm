"""
AWS Lambda handler for the Audit Logging pipeline.
This Lambda is triggered by an SQS queue containing structured audit events 
from other microservices (e.g., Client Service, User Service, Transaction Processor).
It processes the SQS batch and routes records to the appropriate DynamoDB table 
based on event_type.
"""
import json
import logging
import os
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone
import uuid
from collections import defaultdict

import boto3
from botocore.exceptions import ClientError

# --- Configuration ---
logger = logging.getLogger()
logger.setLevel(os.getenv("LOG_LEVEL", "INFO"))

# DynamoDB table names from environment variables
USER_ACTIVITY_TABLE = os.getenv("USER_ACTIVITY_TABLE")
TRANSACTION_LOGS_TABLE = os.getenv("TRANSACTION_LOGS_TABLE")
APPLICATION_LOGS_TABLE = os.getenv("APPLICATION_LOGS_TABLE")

# Initialize Boto3 client outside the handler for connection reuse
dynamodb = boto3.resource('dynamodb')

# Initialize table resources
try:
    user_activity_table = dynamodb.Table(USER_ACTIVITY_TABLE)
    transaction_logs_table = dynamodb.Table(TRANSACTION_LOGS_TABLE)
    application_logs_table = dynamodb.Table(APPLICATION_LOGS_TABLE)
    
    logger.info("DynamoDB tables initialized:")
    logger.info(f"  - User Activity: {USER_ACTIVITY_TABLE}")
    logger.info(f"  - Transaction Logs: {TRANSACTION_LOGS_TABLE}")
    logger.info(f"  - Application Logs: {APPLICATION_LOGS_TABLE}")
except ClientError as e:
    logger.error(f"Error initializing DynamoDB clients: {e}")
    raise
except Exception as e:
    logger.error(f"General error during DynamoDB client initialization: {e}")
    raise


# Event type routing configuration
USER_ACTIVITY_EVENTS = {}

TRANSACTION_LOG_EVENTS = {
    'sftp_processing_summary',
    'file_content_retrieved',
    'file_processing_completed',
    'transaction_skipped',
    'transaction_saved'
}

APPLICATION_LOG_EVENTS = {
    'lambda_started',
    'lambda_completed'
}


def get_table_name_from_event(event_type: str) -> Optional[str]:
    """
    Route event_type to the appropriate DynamoDB table name.
    
    Args:
        event_type: The type of event from the audit payload
        
    Returns:
        Table name string or None if event type is unknown
    """
    
    if event_type in USER_ACTIVITY_EVENTS:
        return USER_ACTIVITY_TABLE
    elif event_type in TRANSACTION_LOG_EVENTS:
        return TRANSACTION_LOGS_TABLE
    elif event_type in APPLICATION_LOG_EVENTS:
        return APPLICATION_LOGS_TABLE
    else:
        # Unknown event types go to application logs for investigation
        logger.warning(f"Unknown event_type '{event_type}', routing to APPLICATION_LOGS")
        return APPLICATION_LOGS_TABLE


def get_table_resource(table_name: str):
    """Get the DynamoDB table resource for a given table name."""
    if table_name == USER_ACTIVITY_TABLE:
        return user_activity_table
    elif table_name == TRANSACTION_LOGS_TABLE:
        return transaction_logs_table
    elif table_name == APPLICATION_LOGS_TABLE:
        return application_logs_table
    else:
        raise ValueError(f"Unknown table name: {table_name}")


def build_summary_message(payload: Dict[str, Any]) -> str:
    """
    Creates a human-readable summary based on the event_type.
    Automatically determines the log type from the event.
    
    Args:
        payload: The audit event payload
        
    Returns:
        Human-readable summary message
    """
    metadata = payload.get('metadata', {})
    event_type = payload.get('event_type', 'unknown_event')
    message = payload.get('message', 'No details available.')
    
    # Determine log type based on event_type
    if event_type in USER_ACTIVITY_EVENTS:
        return _build_user_activity_summary(payload, event_type, metadata)
    elif event_type in TRANSACTION_LOG_EVENTS:
        return _build_transaction_summary(payload, event_type, metadata)
    elif event_type in APPLICATION_LOG_EVENTS:
        return _build_application_summary(payload, event_type, metadata)
    else:
        # Fallback to original message
        return message


def _build_user_activity_summary(payload: Dict[str, Any], event_type: str, metadata: Dict[str, Any]) -> str:
    """Build summary for user activity events."""

    return f"User Activity: {event_type}."


def _build_transaction_summary(payload: Dict[str, Any], event_type: str, metadata: Dict[str, Any]) -> str:
    """Build summary for transaction log events."""
    client_id = payload.get('client_id', 'N/A')
    transaction_id = payload.get('transaction_id', 'N/A')
    
    if event_type == 'transaction_saved':
        tx_type = metadata.get('transaction_type')
        amount = metadata.get('amount', 'N/A')
        status = metadata.get('status', 'completed')
        
        if amount != 'N/A':
            return f"{tx_type} of ${float(amount):,.2f} processed. Status: {status} (Client {client_id})."
        return f"{tx_type} recorded for Client {client_id}."
    
    elif event_type == 'transaction_skipped':
        message = payload.get('message', 'duplicate')
        return f"Transaction {transaction_id} skipped: {message}"
    
    elif event_type == 'file_processing_completed':
        filename = payload.get('filename', 'unknown file')
        records_processed = payload.get('records_processed', metadata.get('records_processed', 0))
        records_failed = payload.get('records_failed', metadata.get('records_failed', 0))
        total = metadata.get('total_transactions', records_processed + records_failed)
        
        return f"Completed processing {filename}: {records_processed}/{total} transactions saved, {records_failed} failed."
    
    elif event_type == 'file_content_retrieved':
        message = payload.get('message', 'No details available.')
        return message
    
    elif event_type == 'sftp_processing_summary':
        source_location = metadata.get('source_location', 'unknown')
        return f"SFTP Processing completed from {source_location}"
    
    else:
        return f"Transaction Event: {event_type}"


def _build_application_summary(payload: Dict[str, Any], event_type: str, metadata: Dict[str, Any]) -> str:
    """Build summary for application log events."""
    message = payload.get('message', '')
    
    if event_type == 'lambda_started':
        return message

    elif event_type == 'lambda_completed':
        return message
    
    else:
        return message if message else f"Application Event: {event_type}"


def process_audit_record(record: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """
    Process a single SQS message record and prepare it for DynamoDB insertion.
    
    Args:
        record: SQS message record
        
    Returns:
        Dictionary with 'table_name' and 'item' keys, or None if processing fails
    """
    try:
        # Parse SQS message body (JSON string containing audit event)
        audit_payload = json.loads(record.get('body', '{}'))
        
        # Validate required fields
        event_type = audit_payload.get('event_type')
        if not event_type:
            logger.error(f"Skipping malformed SQS message {record.get('messageId')}: Missing event_type")
            return None
        
        # Determine target table
        table_name = get_table_name_from_event(event_type)
        if not table_name:
            logger.error(f"Cannot route event_type '{event_type}' to any table")
            return None
        
        # Generate human-readable summary message
        summary_message = build_summary_message(audit_payload)

        # Build DynamoDB item
        dynamodb_item = {
            'id': audit_payload.get('messageId', str(uuid.uuid4())),
            'timestamp': audit_payload.get('timestamp', datetime.now(timezone.utc).isoformat()),
            'event_type': event_type,
            'level': audit_payload.get('level', 'INFO').upper(),
            'summary_message': summary_message,
        }
        
        # Store original payload for audit trail
        dynamodb_item['original_payload'] = record.get('body', '{}')
        
        # Add SQS metadata
        dynamodb_item['processed_at'] = datetime.now(timezone.utc).isoformat()
        
        return {
            'table_name': table_name,
            'item': dynamodb_item
        }
    
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse JSON from SQS message {record.get('messageId')}: {e}")
        return None
    except Exception as e:
        logger.error(f"Error processing SQS record {record.get('messageId')}: {e}", exc_info=True)
        return None


def batch_write_to_table(table_resource, items: List[Dict[str, Any]], table_name: str) -> int:
    """
    Write a batch of items to a specific DynamoDB table.
    
    Args:
        table_resource: DynamoDB table resource
        items: List of items to write
        table_name: Name of the table (for logging)
        
    Returns:
        Number of items successfully written
    """
    if not items:
        return 0
    
    try:
        with table_resource.batch_writer() as batch:
            for item in items:
                batch.put_item(Item=item)
        
        logger.info(f"Successfully wrote {len(items)} records to {table_name}")
        return len(items)
    
    except ClientError as e:
        logger.error(f"DynamoDB BatchWrite failed for {table_name}: {e.response['Error']['Message']}")
        raise
    except Exception as e:
        logger.error(f"Unexpected error writing to {table_name}: {e}", exc_info=True)
        raise


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Main handler for the Audit Logger Lambda.
    Processes SQS batch and routes records to appropriate DynamoDB tables.
    
    Args:
        event: SQS batch event
        context: Lambda context
        
    Returns:
        Response dictionary with processing summary
    """
    logger.info("=" * 60)
    logger.info("Logger Lambda invoked")
    logger.info(f"Request ID: {context.aws_request_id}")
    logger.info(f"Records in batch: {len(event.get('Records', []))}")
    logger.info("=" * 60)
    
    # Group items by target table for efficient batch writing
    items_by_table = defaultdict(list)
    
    failed_records = 0
    processed_records = 0
    
    # Process each SQS record
    for record in event.get('Records', []):
        processed_item = process_audit_record(record)
        
        if processed_item:
            table_name = processed_item['table_name']
            item = processed_item['item']
            items_by_table[table_name].append(item)
            processed_records += 1
        else:
            failed_records += 1
    
    # Summary of routing
    logger.info("Database Routing Summary:")
    logger.info(f"  - {USER_ACTIVITY_TABLE}: {len(items_by_table[USER_ACTIVITY_TABLE])} records")
    logger.info(f"  - {TRANSACTION_LOGS_TABLE}: {len(items_by_table[TRANSACTION_LOGS_TABLE])} records")
    logger.info(f"  - {APPLICATION_LOGS_TABLE}: {len(items_by_table[APPLICATION_LOGS_TABLE])} records")
    logger.info(f"  - Failed to process: {failed_records} records")
    
    if not items_by_table:
        logger.warning("No valid records to write. Exiting.")
        return {
            "statusCode": 200,
            "body": json.dumps({
                "status": "SUCCESS",
                "message": "No valid records found in batch",
                "processed_records": 0,
                "failed_records": failed_records
            })
        }
    
    # Batch write to each table
    total_written = 0
    write_summary = {}
    
    try:
        for table_name, items in items_by_table.items():
            table_resource = get_table_resource(table_name)
            written_count = batch_write_to_table(table_resource, items, table_name)
            total_written += written_count
            write_summary[table_name] = written_count
        
        logger.info("=" * 60)
        logger.info(f"Successfully processed {processed_records} records")
        logger.info(f"Successfully wrote {total_written} records to DynamoDB")
        logger.info("=" * 60)
        
        return {
            "statusCode": 200,
            "body": json.dumps({
                "status": "SUCCESS",
                "processed_records": processed_records,
                "failed_records": failed_records,
                "written_records": total_written,
                "write_summary": write_summary
            })
        }
    
    except Exception as e:
        logger.error("=" * 60)
        logger.error(f"Critical error during batch write: {e}", exc_info=True)
        logger.error("=" * 60)
        # Re-raise to trigger SQS retry mechanism
        raise
