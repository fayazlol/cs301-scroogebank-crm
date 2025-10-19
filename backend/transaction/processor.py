import boto3
from typing import List, Dict, Any, Optional
import json
import logging
import paramiko
from io import StringIO

from models import Transaction
from service import TransactionService
from exceptions import SFTPConnectionError

logger = logging.getLogger(__name__)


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
        logger.info(f"Processing SFTP file: {remote_path}")
        
        sftp_client = None
        transport = None
        
        try:
            # Connect to SFTP
            transport = paramiko.Transport((host, port))
            pkey = paramiko.RSAKey.from_private_key(StringIO(private_key))
            transport.connect(username=username, pkey=pkey)
            
            sftp_client = paramiko.SFTPClient.from_transport(transport)
            logger.debug(f"Connected to SFTP: {username}@{host}:{port}")
            
            # Download file content
            with sftp_client.open(remote_path, 'r') as remote_file:
                file_content = remote_file.read().decode('utf-8')
            
            logger.debug(f"Downloaded {len(file_content)} bytes from {filename}")
            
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
                f"Completed {filename}: {result['processed']} saved, {result['failed']} failed"
            )
            
            return result
            
        except Exception as e:
            logger.error(f"Failed to process SFTP file {remote_path}: {str(e)}")
            raise SFTPConnectionError(f"SFTP processing failed: {str(e)}")
        
        finally:
            if sftp_client:
                sftp_client.close()
            if transport:
                transport.close()
    
    def archive_sftp_file(
        self,
        host: str,
        remote_path: str,
        username: str,
        private_key: str,
        port: int = 22
    ) -> bool:
        """
        Archive (rename) a processed file on SFTP server.
        
        Args:
            host: SFTP server hostname
            remote_path: Full path to file
            username: SFTP username
            private_key: Private key content
            port: SFTP port
        
        Returns:
            True if archived successfully
        """
        sftp_client = None
        transport = None
        
        try:
            # Connect to SFTP
            transport = paramiko.Transport((host, port))
            pkey = paramiko.RSAKey.from_private_key(StringIO(private_key))
            transport.connect(username=username, pkey=pkey)
            
            sftp_client = paramiko.SFTPClient.from_transport(transport)
            
            # Rename file
            archive_path = f"{remote_path}.processed"
            sftp_client.rename(remote_path, archive_path)
            
            logger.info(f"Archived {remote_path} to {archive_path}")
            return True
            
        except Exception as e:
            logger.warning(f"Failed to archive {remote_path}: {str(e)}")
            return False
        
        finally:
            if sftp_client:
                sftp_client.close()
            if transport:
                transport.close()
    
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
            # Connect to SFTP
            transport = paramiko.Transport((host, port))
            pkey = paramiko.RSAKey.from_private_key(StringIO(private_key))
            transport.connect(username=username, pkey=pkey)
            
            sftp_client = paramiko.SFTPClient.from_transport(transport)
            
            # List files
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
            
            logger.info(f"Listed {len(files)} files in {remote_dir}")
            return files
            
        except Exception as e:
            logger.error(f"Failed to list SFTP directory {remote_dir}: {str(e)}")
            raise SFTPConnectionError(f"SFTP listing failed: {str(e)}")
        
        finally:
            if sftp_client:
                sftp_client.close()
            if transport:
                transport.close()
    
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
        """Save transactions via TransactionService."""
        saved = []
        
        for transaction in transactions:
            try:
                saved_tx = self.service.create_transaction(transaction)
                saved.append(saved_tx)
            except Exception as e:
                logger.error(f"Failed to save transaction {transaction.id}: {str(e)}")
        
        logger.info(f"Saved {len(saved)}/{len(transactions)} transactions")
        return saved
