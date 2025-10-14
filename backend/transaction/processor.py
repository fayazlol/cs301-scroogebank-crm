import boto3
import paramiko
import os
import json
import psycopg2
from models import Transaction
from exceptions import TransactionFileError, DatabaseError, SFTPConnectionError


class TransactionProcessor:
    def __init__(self, event):
        self.event = event
        self.sftp = None
        self.db_conn = None
        self.sqs = boto3.client('sqs')

    def process(self):
        """Main processing method for transaction files"""
        try:
            self._connect_sftp()
            self._connect_db()
            transactions = self._process_transaction_files()
            self._save_transactions(transactions)
            return {
                'statusCode': 200,
                'body': json.dumps({
                    'message': f'Processed {len(transactions)} transactions'
                })
            }
        except Exception as e:
            self._log_error(str(e))
            return {
                'statusCode': 500,
                'body': json.dumps({'error': str(e)})
            }
        finally:
            self._cleanup()

    def _connect_sftp(self):
        """Establish SFTP connection"""
        try:
            transport = paramiko.Transport((
                os.getenv('SFTP_HOST'),
                int(os.getenv('SFTP_PORT', 22))
            ))
            transport.connect(
                username=os.getenv('SFTP_USERNAME'),
                password=os.getenv('SFTP_PASSWORD')
            )
            self.sftp = paramiko.SFTPClient.from_transport(transport)
        except Exception as e:
            raise SFTPConnectionError(f"Failed to connect to SFTP: {str(e)}")

    def _connect_db(self):
        """Establish database connection"""
        try:
            self.db_conn = psycopg2.connect(os.getenv('DATABASE_URL'))
        except Exception as e:
            raise DatabaseError(f"Failed to connect to database: {str(e)}")

    def _process_transaction_files(self):
        """Process all transaction files in SFTP directory"""
        transactions = []
        try:
            files = self.sftp.listdir(os.getenv('SFTP_PATH', '/transactions'))
            for filename in files:
                if filename.endswith('.csv'):
                    transactions.extend(self._process_file(filename))
                    self.sftp.remove(
                        f"{os.getenv('SFTP_PATH', '/transactions')}/{filename}")
            return transactions
        except Exception as e:
            raise TransactionFileError(f"Error processing files: {str(e)}")

    def _process_file(self, filename):
        """Process a single transaction file"""
        transactions = []
        path = f"{os.getenv('SFTP_PATH', '/transactions')}/{filename}"
        with self.sftp.open(path) as f:
            for line in f:
                if line.strip():  # Skip empty lines
                    transaction = Transaction.from_file_line(line.decode())
                    transactions.append(transaction)
        return transactions

    def _save_transactions(self, transactions):
        """Save transactions to database"""
        try:
            with self.db_conn.cursor() as cur:
                for transaction in transactions:
                    cur.execute("""
                        INSERT INTO transactions 
                        (account_id, transaction_type, amount, timestamp, reference, status)
                        VALUES (%s, %s, %s, %s, %s, %s)
                    """, (
                        transaction.account_id,
                        transaction.transaction_type,
                        transaction.amount,
                        transaction.timestamp,
                        transaction.reference,
                        transaction.status
                    ))
                    self._log_transaction(transaction)
            self.db_conn.commit()
        except Exception as e:
            self.db_conn.rollback()
            raise DatabaseError(f"Failed to save transactions: {str(e)}")

    def _log_transaction(self, transaction):
        """Log transaction to SQS"""
        self.sqs.send_message(
            QueueUrl=os.getenv('SQS_QUEUE_URL'),
            MessageBody=json.dumps({
                'action': 'process_transaction',
                'data': transaction.to_dict(),
                'service': 'transaction_lambda'
            })
        )

    def _log_error(self, error_message):
        """Log error to SQS"""
        self.sqs.send_message(
            QueueUrl=os.getenv('SQS_QUEUE_URL'),
            MessageBody=json.dumps({
                'action': 'error',
                'error': error_message,
                'service': 'transaction_lambda'
            })
        )

    def _cleanup(self):
        """Clean up connections"""
        if self.sftp:
            self.sftp.close()
        if self.db_conn:
            self.db_conn.close()
