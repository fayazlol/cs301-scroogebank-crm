"""
Transaction repository with support for both in-memory and RDS storage.
Automatically detects storage backend based on environment variables.
"""
import os
import json
import logging
from typing import List, Optional, Dict

import boto3
from botocore.exceptions import ClientError

from models import Transaction
from exceptions import DatabaseError
from failure_tracker import failure_tracker

logger = logging.getLogger(__name__)

# Try to import PostgreSQL driver
try:
    import psycopg2
    from psycopg2.extras import RealDictCursor
    from psycopg2.pool import SimpleConnectionPool
    PSYCOPG2_AVAILABLE = True
except ImportError:
    PSYCOPG2_AVAILABLE = False
    logger.warning("psycopg2 not available, RDS storage will not be available")


class TransactionRepository:
    """
    RDS-only transaction repository for AWS Lambda.
    
    Requires environment variables:
    - DB_ENDPOINT: RDS cluster endpoint
    - DB_NAME: Database name
    - DB_USERNAME: Database username
    - DB_PASSWORD_SECRET_ARN: ARN of AWS Secrets Manager secret containing DB password
    - DB_PORT: Database port (optional, default 5432)
    - AWS_REGION: AWS region for Secrets Manager (optional, default ap-southeast-1)
    """
    
    def __init__(
        self,
        db_host: str = None,
        db_name: str = None,
        db_user: str = None,
        db_password: str = None,
        db_password_secret_arn: str = None,
        db_port: int = None
    ):
        """
        Initialize RDS repository.
        
        Raises:
            ValueError: If required database configuration is missing
            DatabaseError: If database connection fails or secret retrieval fails
        """
        # Get database config from environment or parameters
        self.db_host = db_host or os.getenv('DB_ENDPOINT')
        self.db_name = db_name or os.getenv('DB_NAME')
        self.db_user = db_user or os.getenv('DB_USERNAME')
        self.db_port = db_port or int(os.getenv('DB_PORT', '5432'))
        
        # Get password - either directly provided or from Secrets Manager
        if db_password:
            self.db_password = db_password
        else:
            # Get secret ARN from parameter or environment
            secret_arn = db_password_secret_arn or os.getenv('DB_PASSWORD_SECRET_ARN')
            if not secret_arn:
                raise ValueError("Missing DB_PASSWORD_SECRET_ARN - required to retrieve database password from Secrets Manager")
            
            self.db_password = self._get_secret_from_secrets_manager(secret_arn)
        
        # Validate required configuration
        if not all([self.db_host, self.db_name, self.db_user, self.db_password]):
            missing = []
            if not self.db_host: missing.append('DB_ENDPOINT')
            if not self.db_name: missing.append('DB_NAME')
            if not self.db_user: missing.append('DB_USERNAME')
            if not self.db_password: missing.append('DB_PASSWORD or DB_PASSWORD_SECRET_ARN')
            raise ValueError(f"Missing required database configuration: {', '.join(missing)}")
        
        if not PSYCOPG2_AVAILABLE:
            raise ValueError("psycopg2 not available - cannot connect to RDS")
        
        logger.info(f"Initializing RDS repository: {self.db_user}@{self.db_host}:{self.db_port}/{self.db_name}")
        self._init_rds()
    
    def _get_secret_from_secrets_manager(self, secret_arn: str) -> str:
        """
        Retrieve database password from AWS Secrets Manager.
        
        Args:
            secret_arn: ARN or name of the secret in Secrets Manager
        
        Returns:
            str: The database password
        
        Raises:
            DatabaseError: If secret retrieval fails
        """
        # Get AWS region from environment or use default
        region_name = os.getenv('AWS_REGION', 'ap-southeast-1')
        
        try:
            # Create a Secrets Manager client
            session = boto3.session.Session()
            client = session.client(
                service_name='secretsmanager',
                region_name=region_name
            )
            
            # Retrieve the secret value
            get_secret_value_response = client.get_secret_value(
                SecretId=secret_arn
            )
            
            # Extract the secret string
            secret_string = get_secret_value_response['SecretString']
            
            # Parse if it's JSON, otherwise return as-is
            try:
                secret_dict = json.loads(secret_string)
                # If it's a dict, try to get 'password' key, otherwise return the whole dict
                if isinstance(secret_dict, dict):
                    # Try common password key names
                    password = secret_dict.get('password') or secret_dict.get('Password') or secret_dict.get('db_password')
                    if password:
                        return password
                    else:
                        raise DatabaseError(f"Secret format error: Expected 'password' key in secret dict")
            except json.JSONDecodeError:
                return secret_string
            
        except ClientError as e:
            error_code = e.response['Error']['Code']
            logger.error(f"❌ Failed to retrieve secret from Secrets Manager: {error_code} - {str(e)}")
            
            # Provide helpful error messages
            if error_code == 'ResourceNotFoundException':
                raise DatabaseError(f"Secret not found: {secret_arn}")
            elif error_code == 'InvalidRequestException':
                raise DatabaseError(f"Invalid request to Secrets Manager: {str(e)}")
            elif error_code == 'InvalidParameterException':
                raise DatabaseError(f"Invalid parameter: {str(e)}")
            elif error_code == 'DecryptionFailure':
                raise DatabaseError("Cannot decrypt secret - check KMS permissions")
            elif error_code == 'InternalServiceError':
                raise DatabaseError("Secrets Manager internal error - try again")
            else:
                raise DatabaseError(f"Failed to retrieve secret: {str(e)}")
        except Exception as e:
            logger.error(f"❌ Unexpected error retrieving secret: {str(e)}", exc_info=True)
            raise DatabaseError(f"Secret retrieval failed: {str(e)}")
    
    def _init_rds(self):
        """Initialize RDS connection pool and schema."""
        try:
            # Create connection pool
            self.pool = SimpleConnectionPool(
                1,  # min connections
                5,  # max connections
                host=self.db_host,
                port=self.db_port,
                database=self.db_name,
                user=self.db_user,
                password=self.db_password,
                connect_timeout=10
            )
            logger.info("Connection pool created successfully")
            
            # Initialize schema
            self._init_schema()
            logger.info("RDS connection pool and schema initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize RDS connection: {str(e)}", exc_info=True)
            raise DatabaseError(f"RDS initialization failed: {str(e)}")
    
    def _init_schema(self):
        """Create transactions table and indexes if they don't exist."""
        conn = None
        try:
            conn = self._ensure_connection(self.pool.getconn())
            cursor = conn.cursor()
            
            logger.info("Creating transactions table if not exists...")
            # Create transactions table
            try:
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS transactions (
                        id VARCHAR(255) PRIMARY KEY,
                        client_id VARCHAR(255) NOT NULL,
                        account_id VARCHAR(255) NOT NULL,
                        transaction VARCHAR(50) NOT NULL,
                        amount DECIMAL(15, 2) NOT NULL,
                        date VARCHAR(50) NOT NULL,
                        status VARCHAR(50) NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """)
            except Exception as table_error:
                logger.error(f"❌ Failed to create transactions table: {str(table_error)}")
                raise DatabaseError(f"Failed to create transactions table: {str(table_error)}")
            
            # Create indexes if they don't exist (PostgreSQL syntax)
            try:
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_client_id ON transactions(client_id);
                """)
                logger.info("✓ Index idx_client_id created/verified")
            except Exception as idx_error:
                logger.error(f"❌ Failed to create idx_client_id index: {str(idx_error)}")
                raise DatabaseError(f"Failed to create idx_client_id index: {str(idx_error)}")

            try:
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_account_id ON transactions(account_id);
                """)
                logger.info("✓ Index idx_account_id created/verified")
            except Exception as idx_error:
                logger.error(f"❌ Failed to create idx_account_id index: {str(idx_error)}")
                raise DatabaseError(f"Failed to create idx_account_id index: {str(idx_error)}")

            try:
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_date ON transactions(date);
                """)
                logger.info("✓ Index idx_date created/verified")
            except Exception as idx_error:
                logger.error(f"❌ Failed to create idx_date index: {str(idx_error)}")
                raise DatabaseError(f"Failed to create idx_date index: {str(idx_error)}")
            
            try:
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_status ON transactions(status);
                """)
                logger.info("✓ Index idx_status created/verified")
            except Exception as idx_error:
                logger.error(f"❌ Failed to create idx_status index: {str(idx_error)}")
                raise DatabaseError(f"Failed to create idx_status index: {str(idx_error)}")
            
            conn.commit()
            logger.info("✅ Database schema initialization completed successfully")
            
        except Exception as e:
            if conn:
                conn.rollback()
            logger.error(f"❌ Failed to initialize schema: {str(e)}", exc_info=True)
            raise DatabaseError(f"Schema initialization failed: {str(e)}")
        finally:
            if conn:
                self.pool.putconn(conn)
    
    def save(self, transaction: Transaction) -> Transaction:
        """Save transaction to RDS."""
        conn = None
        try:
            conn = self._ensure_connection(self.pool.getconn())
            cursor = conn.cursor()
        
            # Check if transaction already exists
            transaction_exists = self._transaction_exists(transaction.id)
            
            if transaction_exists:
                logger.info(f"ℹ️ Transaction {transaction.id} already exists - skipping")
                return transaction  # Return the transaction as if it was saved
            
            try:
                cursor.execute("""
                    INSERT INTO transactions (id, client_id, account_id, transaction, amount, date, status)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, (
                    transaction.id,
                    transaction.client_id,
                    transaction.account_id,
                    transaction.transaction,
                    transaction.amount,
                    transaction.date,
                    transaction.status
                ))
                
                
                logger.debug(f"✓ Executed INSERT for new transaction {transaction.id}")
                    
            except Exception as insert_error:
                logger.error(f"❌ Failed to execute INSERT for transaction {transaction.id}: {str(insert_error)}")
                raise DatabaseError(f"INSERT failed for transaction {transaction.id}: {str(insert_error)}")
            
            try:
                conn.commit()
                logger.debug(f"✓ Committed transaction {transaction.id} to RDS")
            except Exception as commit_error:
                logger.error(f"❌ Failed to commit transaction {transaction.id}: {str(commit_error)}")
                raise DatabaseError(f"Commit failed for transaction {transaction.id}: {str(commit_error)}")
            
            return transaction
            
        except Exception as e:
            if conn:
                try:
                    conn.rollback()
                    logger.debug(f"✓ Rolled back transaction {transaction.id}")
                except Exception as rollback_error:
                    logger.error(f"❌ Failed to rollback transaction {transaction.id}: {str(rollback_error)}")
            
            error_msg = f"Failed to save transaction {transaction.id}: {str(e)}"
            logger.error(f"❌ {error_msg}", exc_info=True)
            
            failure_tracker.track_failure(
                failure_key=f"db_save_{transaction.id}",
                failure_type="database_save",
                error_message=error_msg,
                context={
                    "transaction_id": transaction.id,
                    "client_id": transaction.client_id,
                    "account_id": transaction.account_id,
                    "database_host": self.db_host,
                    "database_name": self.db_name,
                    "operation": "save_transaction"
                }
            )
            
            raise DatabaseError(f"Save failed for transaction {transaction.id}: {str(e)}")
        finally:
            if conn:
                self.pool.putconn(conn)
    
    def _transaction_exists(self, transaction_id: str) -> bool:
        """Check if a transaction exists in the database."""
        conn = None
        try:
            conn = self._ensure_connection(self.pool.getconn())
            cursor = conn.cursor()
            
            cursor.execute(
                "SELECT 1 FROM transactions WHERE id = %s LIMIT 1",
                (transaction_id,)
            )
            
            return cursor.fetchone() is not None
            
        except Exception as e:
            logger.warning(f"Failed to check if transaction {transaction_id} exists: {str(e)}")
            return False
        finally:
            if conn:
                self.pool.putconn(conn)
    
    def find_by_id(self, transaction_id: str) -> Optional[Transaction]:
        """Find transaction by ID in RDS."""
        conn = None
        try:
            conn = self._ensure_connection(self.pool.getconn())
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            try:
                cursor.execute(
                    "SELECT id, client_id, account_id, transaction, amount, date, status FROM transactions WHERE id = %s",
                    (transaction_id,)
                )
            except Exception as query_error:
                logger.error(f"❌ Failed to execute SELECT query for transaction {transaction_id}: {str(query_error)}")
                raise DatabaseError(f"SELECT query failed for transaction {transaction_id}: {str(query_error)}")
            
            try:
                row = cursor.fetchone()
                if row:
                    return Transaction(**dict(row))
                return None
            except Exception as fetch_error:
                logger.error(f"❌ Failed to fetch result for transaction {transaction_id}: {str(fetch_error)}")
                raise DatabaseError(f"Fetch failed for transaction {transaction_id}: {str(fetch_error)}")
            
        except Exception as e:
            error_msg = f"Failed to find transaction {transaction_id}: {str(e)}"
            logger.error(f"❌ {error_msg}", exc_info=True)
            
            # Track persistent failure for database find operation
            failure_tracker.track_failure(
                failure_key=f"db_find_{transaction_id}",
                failure_type="database_find",
                error_message=error_msg,
                context={
                    "transaction_id": transaction_id,
                    "database_host": self.db_host,
                    "database_name": self.db_name,
                    "operation": "find_transaction"
                }
            )
            
            raise DatabaseError(f"Find failed for transaction {transaction_id}: {str(e)}")
        finally:
            if conn:
                self.pool.putconn(conn)
    
    def find_all(self) -> List[Transaction]:
        """Get all transactions from RDS."""
        conn = None
        try:
            conn = self._ensure_connection(self.pool.getconn())
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            cursor.execute(
                "SELECT id, client_id, account_id, transaction, amount, date, status FROM transactions ORDER BY date DESC"
            )
            
            rows = cursor.fetchall()
            return [Transaction(**dict(row)) for row in rows]
            
        except Exception as e:
            logger.error(f"Failed to list transactions: {str(e)}")
            raise DatabaseError(f"List failed: {str(e)}")
        finally:
            if conn:
                self.pool.putconn(conn)
    
    def find_by_client_id(self, client_id: str) -> List[Transaction]:
        """Find transactions by client ID in RDS."""
        conn = None
        try:
            conn = self._ensure_connection(self.pool.getconn())
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            cursor.execute(
                "SELECT id, client_id, account_id, transaction, amount, date, status FROM transactions WHERE client_id = %s ORDER BY date DESC",
                (client_id,)
            )
            
            rows = cursor.fetchall()
            return [Transaction(**dict(row)) for row in rows]
            
        except Exception as e:
            logger.error(f"Failed to find transactions for client {client_id}: {str(e)}")
            raise DatabaseError(f"Find by client failed: {str(e)}")
        finally:
            if conn:
                self.pool.putconn(conn)

    def find_by_account_id(self, account_id: str, limit: int, offset: int) -> List[Transaction]:
        """Find transactions by account ID in RDS."""
        conn = None
        try:
            conn = self._ensure_connection(self.pool.getconn())
            cursor = conn.cursor(cursor_factory=RealDictCursor)

            cursor.execute(
                "SELECT id, client_id, account_id, transaction, amount, date, status FROM transactions WHERE account_id = %s ORDER BY date DESC LIMIT %s OFFSET %s",
                (account_id, limit, offset)
            )

            
            cursor.execute(
                "SELECT id, client_id, account_id, transaction, amount, date, status FROM transactions WHERE account_id = %s ORDER BY date DESC",
                (account_id,)
            )
            
            rows = cursor.fetchall()
            return [Transaction(**dict(row)) for row in rows]
            
        except Exception as e:
            logger.error(f"Failed to find transactions for account {account_id}: {str(e)}")
            raise DatabaseError(f"Find by account failed: {str(e)}")
        finally:
            if conn:
                self.pool.putconn(conn)

    def delete(self, transaction_id: str) -> bool:
        """Delete transaction from RDS."""
        conn = None
        try:
            conn = self._ensure_connection(self.pool.getconn())
            cursor = conn.cursor()
            
            cursor.execute(
                "DELETE FROM transactions WHERE id = %s",
                (transaction_id,)
            )
            
            conn.commit()
            deleted = cursor.rowcount > 0
            
            if deleted:
                logger.debug(f"Deleted transaction {transaction_id}")
            
            return deleted
            
        except Exception as e:
            if conn:
                conn.rollback()
            logger.error(f"Failed to delete transaction {transaction_id}: {str(e)}")
            raise DatabaseError(f"Delete failed: {str(e)}")
        finally:
            if conn:
                self.pool.putconn(conn)
    
    def count(self) -> int:
        """Count transactions in RDS."""
        conn = None
        try:
            conn = self._ensure_connection(self.pool.getconn())
            cursor = conn.cursor()
            
            cursor.execute("SELECT COUNT(*) FROM transactions")
            count = cursor.fetchone()[0]
            
            return count
            
        except Exception as e:
            logger.error(f"Failed to count transactions: {str(e)}")
            raise DatabaseError(f"Count failed: {str(e)}")
        finally:
            if conn:
                self.pool.putconn(conn)
    
    def _ensure_connection(self, conn):
        try:
            cur = conn.cursor()
            cur.execute("SELECT 1")
            cur.close()
            return conn
        except Exception:
            # Close and discard bad connection
            try:
                self.pool.putconn(conn, close=True)
            except Exception:
                pass

            # Get a new one
            conn = self.pool.getconn()

            try:
                cur = conn.cursor()
                cur.execute("SELECT 1")
                cur.close()
                return conn
            except Exception:
                # If even the new one is bad, something is wrong upstream (e.g., DB down)
                self.pool.putconn(conn, close=True)
                raise DatabaseError("Database connection is not available")

    def close(self):
        """Close RDS database connections."""
        if self.pool:
            self.pool.closeall()
            logger.info("RDS connection pool closed")


# Backwards compatibility alias
InMemoryTransactionRepository = TransactionRepository
    