import boto3
import json
import os
from datetime import datetime
from models import LogEntry
from exceptions import DynamoDBError, MessageProcessingError


class LogProcessor:
    def __init__(self, event):
        self.event = event
        self.dynamodb = boto3.client('dynamodb')

    def process(self):
        """Process SQS messages and store in DynamoDB"""
        processed_count = 0
        failed_count = 0

        try:
            for record in self.event['Records']:
                try:
                    message = json.loads(record['body'])
                    log_entry = self._create_log_entry(message)
                    self._store_log_entry(log_entry)
                    processed_count += 1
                except Exception as e:
                    failed_count += 1
                    self._handle_processing_error(str(e), message)

            return {
                'statusCode': 200,
                'body': json.dumps({
                    'processed': processed_count,
                    'failed': failed_count
                })
            }

        except Exception as e:
            return {
                'statusCode': 500,
                'body': json.dumps({'error': str(e)})
            }

    def _create_log_entry(self, message):
        """Create LogEntry from SQS message"""
        try:
            return LogEntry(
                action=message['action'],
                service=message.get('service', 'unknown'),
                data=message.get('data', {}),
                timestamp=datetime.utcnow()
            )
        except KeyError as e:
            raise MessageProcessingError(f"Invalid message format: {str(e)}")

    def _store_log_entry(self, log_entry):
        """Store log entry in DynamoDB"""
        try:
            self.dynamodb.put_item(
                TableName=os.getenv('DYNAMODB_TABLE'),
                Item=log_entry.to_dynamodb_item()
            )
        except Exception as e:
            raise DynamoDBError(f"Failed to store log entry: {str(e)}")

    def _handle_processing_error(self, error_message, original_message):
        """Handle and log processing errors"""
        error_log = LogEntry(
            action='error',
            service='logging_lambda',
            data={
                'error': error_message,
                'original_message': original_message
            }
        )
        self._store_log_entry(error_log)
