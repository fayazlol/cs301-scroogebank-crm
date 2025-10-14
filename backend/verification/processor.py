import boto3
import os
import json
from datetime import datetime
import psycopg2
from models import Document
from exceptions import DocumentProcessingError, DatabaseError, S3Error


class VerificationProcessor:
    def __init__(self, event):
        self.event = event
        self.s3 = boto3.client('s3')
        self.db_conn = None
        self.sqs = boto3.client('sqs')

    def process(self):
        """Main processing method for verification documents"""
        try:
            self._connect_db()
            document = self._process_document()
            self._update_client_verification(document)
            return {
                'statusCode': 200,
                'body': json.dumps({
                    'message': 'Document processed successfully',
                    'document': document.to_dict()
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

    def _connect_db(self):
        """Establish database connection"""
        try:
            self.db_conn = psycopg2.connect(os.getenv('DATABASE_URL'))
        except Exception as e:
            raise DatabaseError(f"Failed to connect to database: {str(e)}")

    def _process_document(self):
        """Process document from S3 event"""
        try:
            # Extract S3 event details
            record = self.event['Records'][0]['s3']
            bucket = record['bucket']['name']
            key = record['object']['key']

            # Parse document info from key
            # Expected format: clients/{client_id}/documents/{document_type}/{filename}
            parts = key.split('/')
            client_id = int(parts[1])
            document_type = parts[3]

            # Create document object
            document = Document(
                client_id=client_id,
                document_type=document_type,
                file_path=key,
                status='verified',
                verified_at=datetime.utcnow()
            )

            self._log_document_processed(document)
            return document

        except Exception as e:
            raise DocumentProcessingError(
                f"Failed to process document: {str(e)}")

    def _update_client_verification(self, document):
        """Update client verification status in database"""
        try:
            with self.db_conn.cursor() as cur:
                cur.execute("""
                    UPDATE clients
                    SET verification_status = %s,
                        updated_at = %s
                    WHERE id = %s
                """, ('verified', datetime.utcnow(), document.client_id))
            self.db_conn.commit()
        except Exception as e:
            self.db_conn.rollback()
            raise DatabaseError(
                f"Failed to update client verification: {str(e)}")

    def _log_document_processed(self, document):
        """Log document processing to SQS"""
        self.sqs.send_message(
            QueueUrl=os.getenv('SQS_QUEUE_URL'),
            MessageBody=json.dumps({
                'action': 'process_document',
                'data': document.to_dict(),
                'service': 'verification_lambda'
            })
        )

    def _log_error(self, error_message):
        """Log error to SQS"""
        self.sqs.send_message(
            QueueUrl=os.getenv('SQS_QUEUE_URL'),
            MessageBody=json.dumps({
                'action': 'error',
                'error': error_message,
                'service': 'verification_lambda'
            })
        )

    def _cleanup(self):
        """Clean up connections"""
        if self.db_conn:
            self.db_conn.close()
