import boto3
from typing import List, Dict, Any, Optional
import json
import logging
import os
import sys

# Force paramiko to use pure Python mode BEFORE importing paramiko
os.environ['PARAMIKO_PURE_PYTHON'] = '1'

# Disable paramiko's attempt to use system SSH binaries
import paramiko

# Disable verbose paramiko logging - only show warnings and errors
paramiko.util.logging.getLogger("paramiko").setLevel(logging.WARNING)

# Force paramiko to NOT use system SSH by disabling SSH agent and subprocess
try:
    # Disable SSH agent authentication
    paramiko.agent.AgentServerProxy = None
except AttributeError:
    pass

from io import StringIO

from models import Transaction
from service import TransactionService
from exceptions import SFTPConnectionError

# Get logger instance (will use the root logger configured in lambda_handler)
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)
logger.info("TransactionProcessor initialized - Paramiko configured for Lambda (pure Python, no system dependencies)")


class TransactionProcessor:
    """Processes transaction files from SFTP and saves via TransactionService."""
    
    def __init__(self, service: TransactionService):
        self.service = service
    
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
        logger.info(f"Processing SFTP file: {filename}")
        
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
            
            logger.info(f"File content ({len(file_content)} bytes):\n{file_content[:500]}...")
            
            # Parse and save transactions
            transactions = self._parse_file_content(file_content)
            saved = self._save_transactions(transactions)
            
            result = {
                'filename': filename,
                'processed': len(saved),
                'failed': len(transactions) - len(saved),
                'total': len(transactions)
            }
            
            logger.info(
                f"Completed {filename}: {result['processed']}/{result['total']} transactions saved"
            )
            
            return result
            
        except Exception as e:
            logger.error(f"Failed to process SFTP file {remote_path}: {str(e)}", exc_info=True)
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
        
        sftp_client = None
        transport = None
        
        try:
            logger.info(f"Listing SFTP directory: {username}@{host}:{port}{remote_dir}")
            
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
            logger.info(f"Successfully connected to SFTP for listing: {username}@{host}:{port}")
            
            # List files in directory
            logger.debug(f"Changing to directory: {remote_dir}")
            sftp_client.chdir(remote_dir)
            
            logger.debug(f"Listing directory contents...")
            all_files = sftp_client.listdir_attr()
            logger.info(f"Found {len(all_files)} total items in directory")
            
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
            logger.error(f"Failed to list SFTP directory {remote_dir}: {str(e)}", exc_info=True)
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
            
            logger.info(f"Parsing {len(data)} transaction records from JSON")
            
            for idx, record in enumerate(data, start=1):
                try:
                    # Add auto-generated ID if not present
                    if 'id' not in record:
                        record['id'] = f"{record['client_id']}_{record['date']}_{idx}"
                    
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
    
    def _save_transactions(self, transactions: List[Transaction]) -> List[Transaction]:
        """Save transactions via TransactionService to RDS."""
        saved = []
        
        logger.info(f"💾 Saving {len(transactions)} transactions to RDS database...")
        sys.stdout.flush()
        
        for idx, transaction in enumerate(transactions, 1):
            try:
                logger.debug(f"Saving transaction {idx}/{len(transactions)}: {transaction.id}")
                saved_tx = self.service.create_transaction(transaction)
                saved.append(saved_tx)
                logger.debug(f"✓ Saved transaction {transaction.id}")
            except Exception as e:
                logger.error(f"✗ Failed to save transaction {transaction.id}: {str(e)}", exc_info=True)
                # Continue processing other transactions even if one fails
        
        logger.info(f"✅ Successfully saved {len(saved)}/{len(transactions)} transactions to RDS")
        sys.stdout.flush()
        return saved