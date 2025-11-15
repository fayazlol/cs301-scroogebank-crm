import boto3
from typing import List, Dict, Any, Optional
import json
import logging
import os
import sys

from io import StringIO

try:
    from models import Transaction
    from service import TransactionService
    from exceptions import SFTPConnectionError
    from sqs_logger import initialize_sqs_logger
except ImportError:
    from backend.transaction.models import Transaction
    from backend.transaction.service import TransactionService
    from backend.transaction.exceptions import SFTPConnectionError
    from backend.transaction.sqs_logger import initialize_sqs_logger

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

def _import_paramiko():
    """Lazy import of paramiko for SFTP operations."""
    os.environ['PARAMIKO_PURE_PYTHON'] = '1'
    
    import paramiko
    
    paramiko.util.logging.getLogger("paramiko").setLevel(logging.WARNING)
    
    try:
        # Disable SSH agent authentication
        paramiko.agent.AgentServerProxy = None
    except AttributeError:
        pass
    
    return paramiko


class TransactionProcessor:
    """Processes transaction files from SFTP and saves via TransactionService."""
    
    def __init__(self, service: TransactionService):
        self.service = service
        # Track already processed files so no duplicates
        self.processed_files = set()
    
    def process_sftp_file(
        self,
        host: str,
        remote_path: str,
        username: str,
        private_key: str,
        port: int = 22
    ) -> Dict[str, int]:
        """
        Download, parse, and save a single file from SFTP.
        
        Args:
            host: SFTP server hostname
            remote_path: Full path to file (e.g., /transactions/file.json)
            username: SFTP username
            private_key: Private key content (PEM format)
            port: SFTP port (default: 22)
        
        Returns:
            Dict with 'processed', 'failed', and 'filename' counts
        """
        filename = remote_path.split('/')[-1]
        
        if filename in self.processed_files:
            logger.info(f"ℹ️ File {filename} has already been processed - skipping")
            return {
                'filename': filename,
                'processed': 0,
                'failed': 0,
                'total': 0,
                'skipped': True
            }
        
        logger.info(f"Processing SFTP file: {filename}")
        
        # Lazy import paramiko only when actually needed
        paramiko = _import_paramiko()
        
        sftp_client = None
        transport = None
        
        try:
            # Connect to SFTP using pure Python paramiko (no system SSH dependency)
            transport = paramiko.Transport((host, port))
            
            # Use RSA key from string (no file system dependency)
            try:
                pkey = paramiko.RSAKey.from_private_key(StringIO(private_key))
            except Exception as key_error:
                logger.error(f"Failed to load RSA private key: {str(key_error)}")
                raise ValueError(f"Invalid RSA private key format: {str(key_error)}")
            
            # Connect with key-based authentication
            transport.connect(username=username, pkey=pkey)
            
            sftp_client = paramiko.SFTPClient.from_transport(transport)
            logger.info(f"Connected to SFTP server: {host}")
            
            # Download file content
            with sftp_client.open(remote_path, 'r') as remote_file:
                file_content = remote_file.read().decode('utf-8')
            
            # log event into sqs
            sqs_logger = initialize_sqs_logger()
            sqs_logger.log_file_processing_event(
                event_type="file_content_retrieved",
                filename=filename,
                message=f"Retrieved file content from SFTP: {filename}",
                metadata={
                    "remote_path": remote_path,
                    "host": host,
                    "content_preview": file_content[:200] if len(file_content) > 200 else file_content
                }
            )
            # logger.info(f"File content ({len(file_content)} bytes):\n{file_content[:500]}...")
            
            # Parse and save transactions
            transactions = self._parse_file_content(file_content)
            save_result = self._save_transactions(transactions)
            
            # mark as provessed
            self.processed_files.add(filename)
            
            result = {
                'filename': filename,
                'processed': len(save_result['saved']),
                'skipped': len(save_result['skipped']),
                'failed': len(save_result['failed']),
                'total': save_result['total'],
                'skipped': False
            }
            # Log file processing completion to SQS
            sqs_logger = initialize_sqs_logger()
            sqs_logger.log_file_processing_event(
                event_type="file_processing_completed",
                filename=filename,
                records_processed=result['processed'],
                records_failed=result['failed'],
                message=f"Completed processing {filename}: {result['processed']} saved, {result['skipped']} skipped, {result['failed']} failed",
                metadata={
                    "total_transactions": result['total'],
                    "transactions_skipped": result['skipped'],
                    "success_rate": result['processed'] / result['total'] if result['total'] > 0 else 0
                },
                level="INFO" if result['failed'] == 0 else "WARNING"
            )
            logger.info(
                f"Completed {filename}: {result['processed']} saved, {result['skipped']} skipped, {result['failed']} failed out of {result['total']} total"
            )
            
            return result
            
        except Exception as e:
            error_msg = f"Failed to process SFTP file {remote_path}: {str(e)}"
            logger.error(error_msg, exc_info=True)
            
            # Log failure event to SQS for DynamoDB storage
            # DLQ will only be used if SQS queue is unavailable
            sqs_logger = initialize_sqs_logger()
            sqs_logger.log_file_processing_event(
                event_type="file_processing_failure",
                filename=filename,
                message=error_msg,
                metadata={
                    "remote_path": remote_path,
                    "host": host,
                    "username": username,
                    "port": port,
                    "error_type": type(e).__name__,
                    "error_details": str(e)
                },
                level="ERROR"
            )
            
            raise SFTPConnectionError(f"SFTP processing failed: {str(e)}")
        
        finally:
            if sftp_client:
                try:
                    sftp_client.close()
                except Exception as close_error:
                    logger.warning(f"Error closing SFTP client: {str(close_error)}")
            if transport:
                try:
                    transport.close()
                except Exception as close_error:
                    logger.warning(f"Error closing transport: {str(close_error)}")
    
    def list_sftp_files(
        self,
        host: str,
        remote_dir: str,
        username: str,
        private_key: str,
        port: int = 22,
        pattern: str = None
    ) -> List[Dict[str, Any]]:
        """
        List files in SFTP directory.
        
        Args:
            host: SFTP server hostname
            remote_dir: Directory path
            username: SFTP username
            private_key: Private key content
            port: SFTP port
            pattern: Optional regex pattern to filter files
        
        Returns:
            List of dicts with 'filename' and 'timestamp' keys
        """
        import re
        
        # Lazy import paramiko only when actually needed
        paramiko = _import_paramiko()
        
        sftp_client = None
        transport = None
        
        try:
            transport = paramiko.Transport((host, port))
            
            try:
                pkey = paramiko.RSAKey.from_private_key(StringIO(private_key))
            except Exception as key_error:
                logger.error(f"Failed to load RSA private key: {str(key_error)}")
                raise ValueError(f"Invalid RSA private key format: {str(key_error)}")
            
            transport.connect(username=username, pkey=pkey)
            
            sftp_client = paramiko.SFTPClient.from_transport(transport)
            logger.info(f"Successfully connected to SFTP for listing: {username}@{host}:{port}")
            
            # List files in directory
            sftp_client.chdir(remote_dir)
            
            all_files = sftp_client.listdir_attr()
            
            # Filter by pattern if provided
            files = []
            if pattern:
                regex = re.compile(pattern, re.IGNORECASE)
                for file_attr in all_files:
                    match = regex.match(file_attr.filename)
                    if match:
                        timestamp = int(match.group(1)) if match.groups() else None
                        files.append({
                            'filename': file_attr.filename,
                            'timestamp': timestamp,
                            'size': file_attr.st_size
                        })
            else:
                files = [
                    {
                        'filename': f.filename,
                        'timestamp': None,
                        'size': f.st_size
                    }
                    for f in all_files
                ]
            
            logger.info(f"Listed {len(files)} files matching pattern in {remote_dir}")
            return files
            
        except Exception as e:
            error_msg = f"Failed to list SFTP directory {remote_dir}: {str(e)}"
            logger.error(error_msg, exc_info=True)
            
            # Log failure event to SQS for DynamoDB storage
            # DLQ will only be used if SQS queue is unavailable
            sqs_logger = initialize_sqs_logger()
            sqs_logger.log_file_processing_event(
                event_type="file_processing_failure",
                filename=f"directory_listing_{remote_dir}",
                message=error_msg,
                metadata={
                    "host": host,
                    "remote_dir": remote_dir,
                    "username": username,
                    "port": port,
                    "pattern": pattern,
                    "error_type": type(e).__name__,
                    "error_details": str(e)
                },
                level="ERROR"
            )
            
            raise SFTPConnectionError(f"SFTP listing failed: {str(e)}")
        
        finally:
            if sftp_client:
                try:
                    sftp_client.close()
                except Exception as close_error:
                    logger.warning(f"Error closing SFTP client: {str(close_error)}")
            if transport:
                try:
                    transport.close()
                except Exception as close_error:
                    logger.warning(f"Error closing transport: {str(close_error)}")
    
    def _parse_file_content(self, content: str) -> List[Transaction]:
        """Parse JSON file content into Transaction objects."""
        transactions = []
        
        try:
            data = json.loads(content)
            
            if not isinstance(data, list):
                logger.error(f"Expected JSON array, got {type(data).__name__}")
                return transactions
            
            for idx, record in enumerate(data, start=1):
                try:
                    # Add auto-generated ID if not present, using account_id
                    if 'id' not in record:
                        id_prefix = record.get('account_id') or 'unknown'
                        record['id'] = f"{id_prefix}_{record['date']}_{idx}"
                    
                    transaction = Transaction(**record)
                    transactions.append(transaction)
                    
                except Exception as e:
                    logger.warning(f"Failed to parse transaction record {idx}: {record} - {str(e)}")
                    continue
            
            logger.info(f"Successfully parsed {len(transactions)}/{len(data)} transactions")
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON content: {str(e)}")
        except Exception as e:
            logger.error(f"Unexpected error parsing content: {str(e)}")
        
        return transactions
    
    def _save_transactions(self, transactions: List[Transaction]) -> Dict[str, Any]:
        """Save transactions via TransactionService to RDS."""
        saved = []
        skipped = []
        failed = []
    
        sys.stdout.flush()
        
        for idx, transaction in enumerate(transactions, 1):
            try:
                saved_tx = self.service.create_transaction(transaction)
                saved.append(saved_tx)
                logger.debug(f"✓ Saved transaction {transaction.id}")
                
            except Exception as e:
                error_msg = f"Failed to save transaction {transaction.id}: {str(e)}"
                
                if "already exists" in str(e).lower() or "duplicate" in str(e).lower():
                    logger.info(f"ℹ️ Transaction {transaction.id} already exists in database - skipping")
                    skipped.append(transaction)
                    # skip if not real failure
                    continue
                
                logger.error(f"✗ {error_msg}", exc_info=True)
                failed.append(transaction)
                # Continue processing other transactions even if one fails
                # Note: Transaction-level failures are logged in aggregate by file_processing_completed event
        
        logger.info(f"✅ Processing complete: {len(saved)} saved, {len(skipped)} skipped, {len(failed)} failed out of {len(transactions)} total")
        sys.stdout.flush()
        return {
            'saved': saved,
            'skipped': skipped,
            'failed': failed,
            'total': len(transactions)
        }