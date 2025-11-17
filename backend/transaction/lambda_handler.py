"""
AWS Lambda handler for transaction processing triggered by EventBridge Scheduler.
Fetches transaction files from SFTP (last 15 minutes) and processes them using TransactionProcessor.
"""
import json
import logging
import os
import sys
from typing import Dict, Any, List
from datetime import date, datetime, timezone, timedelta
import boto3

# Use absolute imports for Lambda compatibility (Lambda executes this file directly)
try:
    # Try Lambda-style import (when directory is in sys.path)
    from service import TransactionService
    from repository import TransactionRepository
    from processor import TransactionProcessor
    from sqs_logger import initialize_sqs_logger, SQSLogger
except ImportError:
    # Fall back to package import (for testing)
    from backend.transaction.service import TransactionService
    from backend.transaction.repository import TransactionRepository
    from backend.transaction.processor import TransactionProcessor
    from backend.transaction.sqs_logger import initialize_sqs_logger, SQSLogger

# Configure logging for AWS Lambda
# Lambda already has a root logger, so we need to configure it properly
logger = logging.getLogger()
logger.setLevel(os.getenv("LOG_LEVEL", "INFO")) 

# Ensure logs are written to stdout (CloudWatch Logs)
if not logger.handlers:
    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(logging.INFO)
    formatter = logging.Formatter('[%(levelname)s] %(asctime)s %(name)s - %(message)s')
    handler.setFormatter(formatter)
    logger.addHandler(handler)

# Force flush after every log
for handler in logger.handlers:
    handler.flush = lambda: sys.stdout.flush()

logger.info("Lambda function initialized - logging configured")

# Set up connectivity to RDS  
repo = None
service = None
processor = None
sqs_logger = None

# Configuration from environment variables
TIME_WINDOW_MINUTES = int(os.getenv("TIME_WINDOW_MINUTES", "15"))
SFTP_SECRET_NAME = os.getenv("SFTP_SECRET_NAME")

def is_eventbridge_scheduled(event: Dict[str, Any]) -> bool:
    """Detect EventBridge / Scheduler scheduled event."""
    if not isinstance(event, dict):
        return False
    
    # Check for ALB/API Gateway first to avoid false positives
    if "requestContext" in event or "httpMethod" in event:
        return False
    
    # EventBridge scheduled events commonly include "detail-type": "Scheduled Event"
    if event.get("detail-type") == "Scheduled Event":
        return True
    
    # AWS Scheduler can use source "aws.scheduler" or "aws.events"
    source = event.get("source", "")
    if source in ("aws.scheduler", "aws.events"):
        return True
    
    # CloudWatch Events / EventBridge also have "version" and "region" keys
    # But be more specific to avoid matching other event types
    if "detail" in event and "version" in event and source.startswith("aws."):
        return True
        
    return False 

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

def _alb_response(body: Any, status_code: int = 200) -> Dict[str, Any]:
    """Return ALB-compatible Lambda response."""
    return {
        "statusCode": status_code,
        "statusDescription": f"{status_code} {'OK' if status_code == 200 else 'ERROR'}",
        "isBase64Encoded": False,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": os.getenv("CORS_ALLOW_ORIGIN", "https://crm.itsag1t3.com"),
            "Access-Control-Allow-Credentials": "true",
            "Access-Control-Allow-Headers": "Content-Type, Authorization",
            "Access-Control-Allow-Methods": "GET, POST, OPTIONS"
        },
        "body": json.dumps(body, default=str),
    }

def get_transaction_components():
    """Lazily initialize and return (repo, service, processor).""" 
    global repo, service, processor, sqs_logger
    if service is None:
        repo = TransactionRepository()
        service = TransactionService(repo)
        processor = TransactionProcessor(service)
        sqs_logger = initialize_sqs_logger()
    return repo, service, processor, sqs_logger

def serialize_to_json(items: List[Any]) -> List[Dict[str, Any]]:
    return [
        (item.model_dump() if hasattr(item, "model_dump") else item.dict())
        for item in items
    ]

def lambda_handler(event: Dict[str, Any], context: Any) -> Any:
    """Main Lambda handler - routes based on invocation source.""" 
    logger.info(f"Lambda invoked with event keys: {list(event.keys())}")
    
    # Check ALB first (more specific)
    if is_alb_event(event):
        logger.info("Detected ALB invocation")
        return handle_alb_request(event, context) 
    
    # Then check EventBridge
    if is_eventbridge_scheduled(event):
        logger.info("Detected EventBridge scheduled invocation")
        return handle_scheduled_event(event, context)
    
    logger.warning(f"Unknown invocation source. Event: {json.dumps(event, default=str)[:500]}")
    return _alb_response({"message": "unknown invocation source"}, 400)

def handle_scheduled_event(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    AWS Lambda entrypoint triggered by EventBridge Scheduler.
    
    Expected event format:
    {
      "detail-type": "Scheduled Event",
      "source": "aws.scheduler",
      "detail": {
        "action": "process_transactions",
        "sftp_path": "/uploads/transactions",  # optional, defaults to /transactions
        "time_window_minutes": 15  # optional, defaults to 15
      }
    }
    
    SFTP credentials are fetched from AWS Secrets Manager (sftp/transaction-ingest-key)
    """
    _, _, _, sqs_logger = get_transaction_components()
    
    summary = {
        "status": "FAILED",
        "files_scanned": 0,
        "files_matched": 0,
        "records_received": 0,
        "records_processed": 0,
        "records_failed": 0,
        "source": "sftp",
        "time_window_start": None,
        "time_window_end": None,
        "errors": []
    }

    try:
        detail = event.get("detail", {})
        
        action = detail.get("action", "process_transactions")

        if action != "process_transactions":
            msg = f"Unknown action: {action}"
            logger.warning(msg)
            summary["errors"].append(msg)
            return summary
 
        # Calculate time window (last 15 minutes)
        time_window = detail.get("time_window_minutes", TIME_WINDOW_MINUTES)
        now_utc = datetime.now(timezone.utc)
        start_time = now_utc - timedelta(minutes=time_window)
        start_timestamp = int(start_time.timestamp())
        end_timestamp = int(now_utc.timestamp())
        
        summary["time_window_start"] = start_time.isoformat()
        summary["time_window_end"] = now_utc.isoformat()
        
        logger.info(
            "Processing files from %s to %s",
            start_time.isoformat(),
            now_utc.isoformat()
        )

        # Process SFTP files within time window
        result = handle_sftp_processing_with_time_filter(
            detail=detail,
            summary=summary,
            start_timestamp=start_timestamp,
            end_timestamp=end_timestamp,
            sqs_logger=sqs_logger
        )
        
        summary.update(result)
        
        # Determine final status
        if summary["records_failed"] == 0 and summary["records_processed"] > 0:
            summary["status"] = "SUCCESS"
        elif summary["records_processed"] > 0:
            summary["status"] = "PARTIAL"
        elif summary["files_matched"] == 0:
            summary["status"] = "SUCCESS"  # No files in time window is OK
        else:
            summary["status"] = "FAILED"

        # Note: Failures are logged as events to DynamoDB via SQS
        # DLQ is only used when SQS queue itself is unavailable
        
        logger.info("Ingestion completed. Summary: %s", json.dumps(summary, default=str))
        sys.stdout.flush()  

    except Exception as ex:
        logger.exception("Unexpected error in lambda_handler")
        summary["status"] = "FAILED"
        error_msg = f"Unexpected error: {str(ex)}"
        summary["errors"].append(error_msg)
        
        # Log critical Lambda execution failure
        # This is a system-level error, not a business logic failure
        logger.error(f"Lambda execution failed: {error_msg}")

    sys.stdout.flush()  
    return summary


def get_sftp_credentials() -> Dict[str, str]:
    """Fetch SFTP credentials from AWS Secrets Manager."""
    try:
        secrets_client = boto3.client('secretsmanager')
        response = secrets_client.get_secret_value(SecretId=SFTP_SECRET_NAME)
        
        # Parse JSON secret
        secret_data = json.loads(response['SecretString'])
        
        return {
            'host': secret_data.get('host'),
            'username': secret_data.get('username'),
            'private_key': secret_data.get('private_key'),
            'port': int(secret_data.get('port', 22))
        }
    except Exception as e:
        logger.error(f"Failed to retrieve SFTP credentials: {str(e)}")
        raise


def handle_sftp_processing_with_time_filter(
    detail: Dict[str, Any],
    summary: Dict[str, Any],
    start_timestamp: int,
    end_timestamp: int,
    sqs_logger: SQSLogger
) -> Dict[str, Any]:
    """Process transaction files from SFTP server within the specified time window."""
    
    # Get SFTP credentials from Secrets Manager
    try:
        sftp_creds = get_sftp_credentials()
    except Exception as e:
        msg = f"Failed to retrieve SFTP credentials: {str(e)}"
        logger.error(msg)
        summary["errors"].append(msg)
        return summary
    
    sftp_host = sftp_creds['host']
    sftp_username = sftp_creds['username']
    sftp_private_key = sftp_creds['private_key']
    sftp_port = sftp_creds['port']
    
    # Get SFTP path from event or environment
    sftp_path = detail.get("sftp_path") or os.getenv("SFTP_PATH", "/transactions")
    
    if not sftp_host or not sftp_path:
        msg = "Missing sftp_host or sftp_path"
        logger.error(msg)
        summary["errors"].append(msg)
        return summary
    
    try:
        # List files in SFTP directory using processor
        _, _, processor, _ = get_transaction_components()
        pattern = r'^transactions?_(\d+)\.json$'
        all_files = processor.list_sftp_files(
            host=sftp_host,
            remote_dir=sftp_path,
            username=sftp_username,
            private_key=sftp_private_key,
            port=sftp_port,
            pattern=pattern
        )
        
        summary["files_scanned"] = len(all_files)
        
        # Filter by time window
        matching_files = [
            f for f in all_files
            if f['timestamp'] and start_timestamp <= f['timestamp'] <= end_timestamp
        ]
        
        summary["files_matched"] = len(matching_files)
        logger.info("Found %d files within time window", len(matching_files))
        sys.stdout.flush()  # Force flush to CloudWatch
        
        if not matching_files:
            logger.info("No files found in time window")
            return summary
        
        # Sort by timestamp (oldest first)
        matching_files.sort(key=lambda x: x['timestamp'])
        
        # Process each matching file using processor
        total_processed = 0
        total_failed = 0
        total_skipped_files = 0
        total_skipped_transactions = 0
        
        for file_info in matching_files:
            filename = file_info['filename']
            remote_path = f"{sftp_path}/{filename}"
            
            try:
                # Process file using processor
                result = processor.process_sftp_file(
                    host=sftp_host,
                    remote_path=remote_path,
                    username=sftp_username,
                    private_key=sftp_private_key,
                    port=sftp_port
                )
                
                if result.get('skipped', False):
                    total_skipped_files += 1
                    logger.info(f"File {filename} was skipped (already processed)")
                else:
                    total_processed += result['processed']
                    total_failed += result['failed']
                    total_skipped_transactions += result.get('skipped', 0)
                
            except Exception as file_ex:
                logger.error("Failed to process file %s: %s", filename, file_ex)
                summary["errors"].append(f"Failed to process {filename}: {str(file_ex)}")
                
                # Log failure event to SQS for DynamoDB storage
                sqs_logger.log_file_processing_event(
                    event_type="file_processing_failure",
                    filename=filename,
                    message=f"Failed to process {filename}: {str(file_ex)}",
                    metadata={
                        "error_type": type(file_ex).__name__,
                        "error_details": str(file_ex),
                        "sftp_host": sftp_host,
                        "sftp_path": sftp_path
                    },
                    level="ERROR"
                )
                
                total_failed += 1
        
        result_payload = {
            "records_received": total_processed + total_failed + total_skipped_transactions,
            "records_processed": total_processed,
            "records_failed": total_failed,
            "records_skipped": total_skipped_transactions,
            "files_skipped": total_skipped_files,
            "source_location": f"sftp://{sftp_host}{sftp_path}"
        }
        
        logger.info("SFTP Processing Summary:")
        logger.info(f"   Files scanned: {summary['files_scanned']}")
        logger.info(f"   Files matched: {summary['files_matched']}")
        logger.info(f"   Files skipped: {total_skipped_files}")
        logger.info(f"   Transactions processed: {total_processed}")
        logger.info(f"   Transactions skipped: {total_skipped_transactions}")
        logger.info(f"   Transactions failed: {total_failed}")
        sys.stdout.flush()  

        return result_payload
        
    except Exception as e:
        msg = f"SFTP processing failed: {str(e)}"
        logger.exception(msg)
        summary["errors"].append(msg)
        
        # Log SFTP processing failure as an event
        # DLQ will only be used if SQS queue is unavailable
        sqs_logger.log_file_processing_event(
            event_type="file_processing_failure",
            filename=f"sftp_processing_{detail.get('sftp_path', 'unknown')}",
            message=msg,
            metadata={
                "detail": detail,
                "sftp_host": sftp_host,
                "sftp_path": sftp_path,
                "time_window_start": start_timestamp,
                "time_window_end": end_timestamp,
                "error_type": type(e).__name__,
                "error_details": str(e)
            },
            level="ERROR"
        )

        return summary

# for the routing for retrieving data from the rds to display on frontend
def handle_alb_request(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    ALB -> Lambda HTTP handler.
    - OPTIONS * -> CORS preflight
    - GET /health -> health check
    - GET /api/transactions -> returns all transactions
    - POST /api/transactions -> returns transactions for account IDs in body
    
    Authentication is enforced by ALB with Cognito before requests reach this Lambda.
    """
    # Determine method/path
    method = event.get("httpMethod") or event.get("requestContext", {}).get("http", {}).get("method")
    path = event.get("path") or event.get("rawPath") or "/"
    query = event.get("queryStringParameters") or {}
    
    # Handle CORS preflight
    if method == "OPTIONS":
        return _alb_response({}, 200)

    # Health check (no auth required)
    if method == "GET" and path == "/health":
        return _alb_response({"status": "ok", "service": "transaction-processor"}, 200)

    # Check if POST /api/transactions with account_ids
    if method == "POST" and path == "/api/transactions":
        try:
            body = event.get("body", "{}")
            if event.get("isBase64Encoded", False):
                import base64
                body = base64.b64decode(body).decode('utf-8')
            
            request_data = json.loads(body) if isinstance(body, str) else body
            account_ids = request_data.get("account_ids", [])

            if not isinstance(account_ids, list):
                return _alb_response({"error": "account_ids must be a list"}, 400)
            
            if not account_ids:
                return _alb_response({"error": "account_ids list cannot be empty"}, 400)

            limit = int((query or {}).get("limit") or os.getenv("DEFAULT_LIST_LIMIT", "100"))
            offset = int((query or {}).get("offset") or 0)

        except json.JSONDecodeError:
            return _alb_response({"error": "invalid JSON in request body"}, 400)
        except ValueError:
            return _alb_response({"error": "invalid pagination parameters"}, 400)

        # Lazy init service
        _, svc, _, _= get_transaction_components()
        try:
            items = svc.get_transactions_by_accounts(account_ids, limit, offset)
            serialized_items = serialize_to_json(items)
            
            response_body = {
                "account_ids": account_ids,
                "transactions": serialized_items,
                "count": len(serialized_items)
            }
            return _alb_response(response_body, 200)
            
        except Exception as ex:
            logger.exception("Error retrieving transactions for accounts %s", account_ids)
            return _alb_response({"error": str(ex)}, 500)

    return _alb_response({"message": "not found"}, 404)

