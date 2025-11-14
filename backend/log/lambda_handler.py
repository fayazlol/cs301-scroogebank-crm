"""AWS Lambda handler for the Audit Logging pipeline."""
import json
import logging
import os
from typing import Dict, Any, Optional
from collections import defaultdict
import uuid

import boto3
from botocore.exceptions import ClientError

from .config import (
    USER_ACTIVITY_TABLE, TRANSACTION_LOGS_TABLE, APPLICATION_LOGS_TABLE,
    USER_ACTIVITY_EVENTS, TRANSACTION_LOG_EVENTS, APPLICATION_LOG_EVENTS,
)
from .transaction_handler import TransactionLogHandler
from .user_activity_handler import UserActivityHandler
from .application_handler import ApplicationLogHandler

# Configuration
logger = logging.getLogger()
logger.setLevel(os.getenv("LOG_LEVEL", "INFO"))

# Initialize DynamoDB
dynamodb = boto3.resource('dynamodb')
user_activity_table = dynamodb.Table(USER_ACTIVITY_TABLE)
transaction_logs_table = dynamodb.Table(TRANSACTION_LOGS_TABLE)
application_logs_table = dynamodb.Table(APPLICATION_LOGS_TABLE)

# Initialize handlers
HANDLERS = {
    USER_ACTIVITY_TABLE: UserActivityHandler(table_name=USER_ACTIVITY_TABLE),
    TRANSACTION_LOGS_TABLE: TransactionLogHandler(table_name=TRANSACTION_LOGS_TABLE),
    APPLICATION_LOGS_TABLE: ApplicationLogHandler(table_name=APPLICATION_LOGS_TABLE),
}


def get_table_name_from_event(event_type: str) -> str:
    """Route event_type to table name."""
    
    if event_type in USER_ACTIVITY_EVENTS:
        return USER_ACTIVITY_TABLE
    elif event_type in TRANSACTION_LOG_EVENTS:
        return TRANSACTION_LOGS_TABLE
    elif event_type in APPLICATION_LOG_EVENTS:
        return APPLICATION_LOGS_TABLE
    else:
        logger.warning(f"Unknown event_type '{event_type}', routing to APPLICATION_LOGS")
        return APPLICATION_LOGS_TABLE


def get_table_resource(table_name: str):
    """Get DynamoDB table resource."""
    if table_name == USER_ACTIVITY_TABLE:
        return user_activity_table
    elif table_name == TRANSACTION_LOGS_TABLE:
        return transaction_logs_table
    elif table_name == APPLICATION_LOGS_TABLE:
        return application_logs_table


def process_audit_record(record: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Process SQS record and return table_name + item."""
    try:
        audit_payload = json.loads(record.get('body', '{}'))
        
        event_type = audit_payload.get('event_type')
        if not event_type:
            logger.error(f"Missing event_type in message {record.get('messageId')}")
            return None
        
        # Route to table
        table_name = get_table_name_from_event(event_type)
        
        # Get handler
        handler = HANDLERS[table_name]
        
        # Process record
        item = handler.process_record(audit_payload)
        
        return {'table_name': table_name, 'item': item}
    
    except Exception as e:
        logger.error(f"Error processing record: {e}", exc_info=True)
        return None


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """Main Lambda handler."""
    logger.info(f"Processing {len(event.get('Records', []))} records")
    
    items_by_table = defaultdict(list)
    failed = 0
    
    for record in event.get('Records', []):
        result = process_audit_record(record)
        if result:
            items_by_table[result['table_name']].append(result['item'])
        else:
            failed += 1
    
    # Batch write
    total_written = 0
    for table_name, items in items_by_table.items():
        if items:
            table = get_table_resource(table_name)
            with table.batch_writer() as batch:
                for item in items:
                    batch.put_item(Item=item)
            total_written += len(items)
            logger.info(f"Wrote {len(items)} to {table_name}")
    
    return {
        "statusCode": 200,
        "body": json.dumps({
            "written": total_written,
            "failed": failed
        })
    }
