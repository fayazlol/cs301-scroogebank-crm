"""AWS Lambda handler for the Audit Logging pipeline."""
import json
import logging
import os
import sys
from typing import Dict, Any, Optional, List
from collections import defaultdict
import uuid
from decimal import Decimal

import boto3
from botocore.exceptions import ClientError
from boto3.dynamodb.conditions import Key, Attr

try:
    from config import (
        USER_ACTIVITY_TABLE, TRANSACTION_LOGS_TABLE, APPLICATION_LOGS_TABLE,
        USER_ACTIVITY_EVENTS, TRANSACTION_LOG_EVENTS, APPLICATION_LOG_EVENTS,
    )
    from transaction_handler import TransactionLogHandler
    from user_activity_handler import UserActivityHandler
    from application_handler import ApplicationLogHandler
except ImportError:
    from backend.log.config import (
        USER_ACTIVITY_TABLE, TRANSACTION_LOGS_TABLE, APPLICATION_LOGS_TABLE,
        USER_ACTIVITY_EVENTS, TRANSACTION_LOG_EVENTS, APPLICATION_LOG_EVENTS,
    )
    from backend.log.transaction_handler import TransactionLogHandler
    from backend.log.user_activity_handler import UserActivityHandler
    from backend.log.application_handler import ApplicationLogHandler

# Configuration
logger = logging.getLogger()
logger.setLevel(os.getenv("LOG_LEVEL", "INFO"))

# Ensure logs are written to stdout (CloudWatch Logs)
if not logger.handlers:
    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(logging.INFO)
    formatter = logging.Formatter(
        '[%(levelname)s] %(asctime)s %(name)s - %(message)s')
    handler.setFormatter(formatter)
    logger.addHandler(handler)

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
        logger.warning(
            f"Unknown event_type '{event_type}', routing to APPLICATION_LOGS")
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
            logger.error(
                f"Missing event_type in message {record.get('messageId')}")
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


def is_alb_event(event: Dict[str, Any]) -> bool:
    """Detect ALB (HTTP) invocation payload shape."""
    if not isinstance(event, dict):
        return False

    # Check for HTTP method first (most reliable)
    if "httpMethod" in event:
        return True

    # Classic ALB payloads include "requestContext": {"elb": {...}}
    rc = event.get("requestContext", {})
    if isinstance(rc, dict) and "elb" in rc:
        return True

    # Lambda as ALB target (HTTP API) may include requestContext.http
    if isinstance(rc, dict) and "http" in rc:
        return True

    return False


def is_sqs_event(event: Dict[str, Any]) -> bool:
    """Detect SQS event."""
    return isinstance(event, dict) and "Records" in event and len(event.get("Records", [])) > 0


def _alb_response(body: Any, status_code: int = 200) -> Dict[str, Any]:
    """Return ALB-compatible Lambda response."""
    return {
        "statusCode": status_code,
        "statusDescription": f"{status_code} {'OK' if status_code == 200 else 'ERROR'}",
        "isBase64Encoded": False,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": os.getenv("CORS_ALLOW_ORIGIN", "*"),
            "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type, Authorization"
        },
        "body": json.dumps(body, default=decimal_default),
    }


def decimal_default(obj):
    """JSON serializer for Decimal objects."""
    if isinstance(obj, Decimal):
        return float(obj)
    raise TypeError(f"Object of type {type(obj)} is not JSON serializable")


def parse_attributes_changed(attributes_changed: Dict[str, Any]) -> Dict[str, Any]:
    """
    Parse DynamoDB's nested Map structure for attributes_changed.

    DynamoDB structure:
    {
        "postal_code": {
            "M": {
                "before": {"S": "123456"},
                "after": {"S": "123455"}
            }
        }
    }

    Converted to:
    {
        "postal_code": {
            "before": "123456",
            "after": "123455"
        }
    }
    """
    if not attributes_changed:
        return {}

    parsed = {}
    for key, value in attributes_changed.items():
        if isinstance(value, dict) and 'M' in value:
            # DynamoDB Map type
            m_value = value['M']
            parsed[key] = {
                'before': m_value.get('before', {}).get('S', '') if 'before' in m_value else '',
                'after': m_value.get('after', {}).get('S', '') if 'after' in m_value else ''
            }
        elif isinstance(value, dict) and 'before' in value and 'after' in value:
            # Already parsed
            parsed[key] = value
        else:
            # Unknown format, keep as-is
            parsed[key] = value

    return parsed


def get_user_activities(
    user_id: str = None,
    limit: int = 50,
    event_type: str = None,
    activity_type: str = None,
    last_evaluated_key: Dict[str, Any] = None
) -> Dict[str, Any]:
    """
    Get user activities from DynamoDB with proper timestamp-based sorting.

    For agents: Filter by user_id (their own activities)
    For admins: Get all system activities
    Supports filtering by event_type, activity_type, and pagination

    This implementation fetches ALL matching items, sorts them by timestamp,
    then returns the requested page. The pagination token contains the last
    item's timestamp and activity_id for cursor-based pagination.

    Args:
        user_id: Filter by user ID (for agent view)
        limit: Maximum number of activities to return
        event_type: Filter by event type (e.g., 'client_profile_action', 'account_action', 'user_management_action')
        activity_type: Filter by activity type (CREATE, UPDATE, DELETE, READ)
        last_evaluated_key: Pagination token from previous request (contains timestamp and activity_id)

    Returns:
        Dict with activities, count, and optional next_token for pagination
    """
    try:
        table = user_activity_table
        has_filters = event_type is not None or activity_type is not None

        # Extract cursor from pagination token (if provided)
        cursor_timestamp = None
        cursor_activity_id = None
        if last_evaluated_key:
            cursor_timestamp = last_evaluated_key.get('timestamp')
            cursor_activity_id = last_evaluated_key.get('activity_id')
            logger.info(
                f"Using cursor: timestamp={cursor_timestamp}, activity_id={cursor_activity_id}")

        # Fetch ALL items (up to a reasonable limit to prevent memory issues)
        all_items = []
        scan_last_key = None
        fetch_count = 0
        max_fetches = 20  # Increased safety limit
        max_total_items = 1000  # Don't fetch more than 1000 items total

        while fetch_count < max_fetches and len(all_items) < max_total_items:
            fetch_count += 1

            # Build parameters for this fetch
            params = {
                'Limit': 100  # Fetch in batches of 100
            }

            # Add DynamoDB pagination token if we have one
            if scan_last_key:
                params['ExclusiveStartKey'] = scan_last_key

            if user_id:
                # Agent: Query by user_id using GSI
                params['IndexName'] = 'UserActivityIndex'
                params['KeyConditionExpression'] = Key('user_id').eq(user_id)

                # Add filter expressions for event_type and/or activity_type if specified
                filter_conditions = []
                if event_type:
                    filter_conditions.append(Attr('event_type').eq(event_type))
                if activity_type:
                    filter_conditions.append(
                        Attr('activity_type').eq(activity_type))

                if filter_conditions:
                    # Combine multiple conditions with AND
                    filter_expr = filter_conditions[0]
                    for condition in filter_conditions[1:]:
                        filter_expr = filter_expr & condition
                    params['FilterExpression'] = filter_expr

                response = table.query(**params)
            else:
                # Admin: Scan all activities
                filter_conditions = []
                if event_type:
                    filter_conditions.append(Attr('event_type').eq(event_type))
                if activity_type:
                    filter_conditions.append(
                        Attr('activity_type').eq(activity_type))

                if filter_conditions:
                    # Combine multiple conditions with AND
                    filter_expr = filter_conditions[0]
                    for condition in filter_conditions[1:]:
                        filter_expr = filter_expr & condition
                    params['FilterExpression'] = filter_expr

                response = table.scan(**params)

            items = response.get('Items', [])
            all_items.extend(items)
            scan_last_key = response.get('LastEvaluatedKey')

            logger.info(
                f"Fetch {fetch_count}: Retrieved {len(items)} items, total so far: {len(all_items)}")

            # Stop if no more data from DynamoDB
            if not scan_last_key:
                logger.info(f"Fetch {fetch_count}: No more data from DynamoDB")
                break

        logger.info(f"Total items fetched from DynamoDB: {len(all_items)}")

        # Sort ALL items by timestamp descending (newest first)
        all_items_sorted = sorted(
            all_items,
            key=lambda x: (x.get('timestamp', 0), x.get('activity_id', '')),
            reverse=True  # Descending order (newest first)
        )
        logger.info(f"Sorted {len(all_items_sorted)} items by timestamp")

        # Apply cursor-based filtering if we have a cursor
        if cursor_timestamp is not None and cursor_activity_id:
            # Filter out items that are newer than or equal to the cursor
            filtered_items = []
            for item in all_items_sorted:
                item_timestamp = item.get('timestamp', 0)
                item_activity_id = item.get('activity_id', '')

                # Skip items until we find the cursor
                if item_timestamp > cursor_timestamp:
                    continue
                elif item_timestamp == cursor_timestamp and item_activity_id >= cursor_activity_id:
                    continue
                else:
                    # This item is older than the cursor, include it
                    filtered_items.append(item)

            all_items_sorted = filtered_items
            logger.info(
                f"After cursor filtering: {len(all_items_sorted)} items remain")

        # Take only the requested limit
        items = all_items_sorted[:limit]
        logger.info(f"Returning {len(items)} items (limit={limit})")

        # Parse and format activities
        activities = []
        for item in items:
            # Parse attributes_changed if present
            attributes_changed = item.get('attributes_changed')
            if attributes_changed:
                item['attributes_changed'] = parse_attributes_changed(
                    attributes_changed)

            activities.append(item)

        # Log first and last activity for debugging
        if activities:
            logger.info(
                f"First activity: timestamp={activities[0].get('timestamp')}, id={activities[0].get('activity_id')}")
            logger.info(
                f"Last activity: timestamp={activities[-1].get('timestamp')}, id={activities[-1].get('activity_id')}")

        # Build response
        result = {
            'activities': activities,
            'count': len(activities)
        }

        # Include next_token if there are more items available
        has_more_data = len(all_items_sorted) > limit
        if has_more_data and activities:
            # Create cursor from the last item in the current page
            last_item = activities[-1]
            result['next_token'] = {
                'timestamp': last_item.get('timestamp'),
                'activity_id': last_item.get('activity_id')
            }
            logger.info(
                f"Including next_token with cursor: timestamp={last_item.get('timestamp')}, activity_id={last_item.get('activity_id')}")
        else:
            logger.info(
                f"No next_token - last page (has_more={has_more_data}, items={len(activities)})")

        return result

    except Exception as e:
        logger.error(f"Failed to get user activities: {str(e)}", exc_info=True)
        raise


def handle_alb_request(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    ALB -> Lambda HTTP handler for activity logs.

    - GET /health -> health check
    - GET /api/activities?user_id={user_id}&limit={limit} -> get activities
    """
    # Determine method/path
    method = event.get("httpMethod") or event.get(
        "requestContext", {}).get("http", {}).get("method")
    path = event.get("path") or event.get("rawPath") or "/"
    query = event.get("queryStringParameters") or {}

    logger.info(f"ALB request: {method} {path}")

    # Health check
    if method == "GET" and path == "/health":
        return _alb_response({"status": "ok", "service": "log-processor"}, 200)

    # GET activities
    if method == "GET" and path == "/api/logs":
        try:
            user_id = query.get("user_id")
            limit = int(query.get("limit", "50"))
            event_type = query.get("event_type")
            activity_type = query.get("activity_type")

            # Parse pagination token if provided
            last_evaluated_key = None
            next_token = query.get("next_token")
            if next_token:
                try:
                    import base64
                    from urllib.parse import unquote

                    # URL-decode the token first (handles %3D -> = conversion)
                    decoded_token = unquote(next_token)
                    logger.info(f"URL-decoded token: {decoded_token}")

                    # Then base64 decode
                    decoded = base64.b64decode(decoded_token)
                    decoded_dict = json.loads(decoded)

                    # Convert timestamp back to Decimal for DynamoDB
                    if 'timestamp' in decoded_dict:
                        decoded_dict['timestamp'] = Decimal(
                            str(decoded_dict['timestamp']))

                    last_evaluated_key = decoded_dict
                    logger.info(
                        f"Decoded pagination token: {last_evaluated_key}")
                except Exception as e:
                    logger.error(
                        f"Failed to decode next_token: {e}. Token: {next_token}")
                    # Don't silently fail - return error to help debug
                    return _alb_response({"error": f"Invalid pagination token: {str(e)}"}, 400)

            # Validate limit (remove max limit for proper pagination)
            if limit < 1:
                limit = 50

            result = get_user_activities(
                user_id=user_id,
                limit=limit,
                event_type=event_type,
                activity_type=activity_type,
                last_evaluated_key=last_evaluated_key
            )

            logger.info(
                f"Query returned {len(result.get('activities', []))} activities")
            logger.info(f"Has next_token: {'next_token' in result}")
            if 'next_token' in result:
                logger.info(
                    f"Raw next_token from DynamoDB: {result['next_token']}")

            # Encode next_token if present
            if 'next_token' in result:
                import base64
                encoded_token = base64.b64encode(
                    json.dumps(result['next_token'],
                               default=decimal_default).encode()
                ).decode()
                logger.info(
                    f"Encoded next_token for response: {encoded_token}")
                result['next_token'] = encoded_token

            # Add user_id to response for context
            result['user_id'] = user_id

            return _alb_response(result, 200)

        except Exception as e:
            logger.error(f"Error getting activities: {str(e)}", exc_info=True)
            return _alb_response({"error": str(e)}, 500)

    return _alb_response({"message": "not found"}, 404)


def handle_sqs_event(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """Handle SQS event for batch log processing."""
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


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """Main Lambda handler - routes based on invocation source."""
    logger.info(f"Lambda invoked with event keys: {list(event.keys())}")

    # Check ALB first (more specific)
    if is_alb_event(event):
        logger.info("Detected ALB invocation")
        return handle_alb_request(event, context)

    # Then check SQS
    if is_sqs_event(event):
        logger.info("Detected SQS invocation")
        return handle_sqs_event(event, context)

    logger.warning(
        f"Unknown invocation source. Event: {json.dumps(event, default=str)[:500]}")
    return _alb_response({"message": "unknown invocation source"}, 400)
