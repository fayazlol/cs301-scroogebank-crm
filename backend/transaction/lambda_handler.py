"""
AWS Lambda handler for transaction processing triggered by EventBridge Scheduler.
Fetches transaction files from SFTP (last 15 minutes) and processes them using TransactionProcessor.
"""
import json
import logging
import os
from typing import Dict, Any
from datetime import datetime, timezone, timedelta
import boto3

from service import TransactionService
from repository import InMemoryTransactionRepository
from processor import TransactionProcessor

# Configure logging
logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
logger = logging.getLogger("transaction_ingest")

# Initialize service and processor
repo = InMemoryTransactionRepository()
service = TransactionService(repo)
processor = TransactionProcessor(service)

# Configuration from environment variables
SIMULATE_SFTP_FAILURE = os.getenv("SIMULATE_SFTP_FAILURE") == "1"
TIME_WINDOW_MINUTES = int(os.getenv("TIME_WINDOW_MINUTES", "15"))
SFTP_SECRET_NAME = os.getenv("SFTP_SECRET_NAME", "sftp/transaction-ingest-key")


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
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
    logger.info("Transaction ingestion Lambda started.")
    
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
            end_timestamp=end_timestamp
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

        logger.info("Ingestion completed. Summary: %s", json.dumps(summary, default=str))

    except Exception as ex:
        logger.exception("Unexpected error in lambda_handler")
        summary["status"] = "FAILED"
        summary["errors"].append(f"Unexpected error: {str(ex)}")

    return summary


def get_sftp_credentials() -> Dict[str, str]:
    """Fetch SFTP credentials from AWS Secrets Manager."""
    try:
        secrets_client = boto3.client('secretsmanager')
        response = secrets_client.get_secret_value(SecretId=SFTP_SECRET_NAME)
        
        # Parse JSON secret
        secret_data = json.loads(response['SecretString'])
        
        logger.info("Successfully retrieved SFTP credentials from Secrets Manager")
        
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
    end_timestamp: int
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
    
    if SIMULATE_SFTP_FAILURE:
        msg = "Simulated SFTP processing failure"
        logger.error(msg)
        summary["errors"].append(msg)
        return summary

    logger.info("Connecting to SFTP: %s@%s:%d%s", sftp_username, sftp_host, sftp_port, sftp_path)
    
    try:
        # List files in SFTP directory using processor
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
        
        if not matching_files:
            logger.info("No files found in time window")
            return summary
        
        # Sort by timestamp (oldest first)
        matching_files.sort(key=lambda x: x['timestamp'])
        
        # Process each matching file using processor
        total_processed = 0
        total_failed = 0
        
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
                
                total_processed += result['processed']
                total_failed += result['failed']
                
                # Archive processed file using processor
                processor.archive_sftp_file(
                    host=sftp_host,
                    remote_path=remote_path,
                    username=sftp_username,
                    private_key=sftp_private_key,
                    port=sftp_port
                )
                
            except Exception as file_ex:
                logger.error("Failed to process file %s: %s", filename, file_ex)
                summary["errors"].append(f"Failed to process {filename}: {str(file_ex)}")
                total_failed += 1
        
        return {
            "records_received": total_processed + total_failed,
            "records_processed": total_processed,
            "records_failed": total_failed,
            "source_location": f"sftp://{sftp_host}{sftp_path}"
        }
        
    except Exception as e:
        msg = f"SFTP processing failed: {str(e)}"
        logger.exception(msg)
        summary["errors"].append(msg)
        return summary


# For local testing
if __name__ == "__main__":
    # Test with minimal event (credentials from Secrets Manager)
    test_event = {
        "detail-type": "Scheduled Event",
        "source": "aws.scheduler",
        "detail": {
            "action": "process_transactions",
            "sftp_path": "/home/ec2-user/sftp/transactions",
            "time_window_minutes": 15
        }
    }
    
    result = lambda_handler(test_event, None)
    print(json.dumps(result, default=str, indent=2))
