"""Tests for transaction log handler."""
import pytest
from decimal import Decimal
from datetime import datetime, timezone

from backend.log.transaction_handler import TransactionLogHandler


class TestTransactionLogHandler:
    """Test transaction log handler."""
    
    def test_create_dynamodb_item_file_processing_completed(self):
        """Test create_dynamodb_item for file_processing_completed event"""
        handler = TransactionLogHandler(table_name='test-logs')
        
        audit_payload = {
            'event_type': 'file_processing_completed',
            'level': 'INFO',
            'filename': 'transactions_2024.csv',
            'records_processed': 100,
            'records_failed': 5,
            'message': 'File processing completed successfully',
            'metadata': {
                'total_transactions': 100,
                'transactions_skipped': 5,
                'success_rate': 0.95
            }
        }
        
        item = handler.create_dynamodb_item(audit_payload)
        
        assert item['event_type'] == 'file_processing_completed'
        assert item['level'] == 'INFO'
        assert item['filename'] == 'transactions_2024.csv'
        assert item['records_processed'] == 100
        assert item['records_failed'] == 5
        assert item['message'] == 'File processing completed successfully'
        assert item['total_transactions'] == 100
        assert item['transactions_skipped'] == 5
        assert item['success_rate'] == Decimal('0.95')
        assert 'log_id' in item
        assert 'timestamp' in item
    
    def test_create_dynamodb_item_file_processing_completed_without_metadata(self):
        """Test file_processing_completed event without metadata"""
        handler = TransactionLogHandler(table_name="test-logs")
        
        audit_payload = {
            'event_type': 'file_processing_completed',
            'filename': 'test.csv',
            'records_processed': 50,
            'records_failed': 0,
            'message': 'Processing done'
        }
        
        item = handler.create_dynamodb_item(audit_payload)
        
        assert item['event_type'] == 'file_processing_completed'
        assert item['filename'] == 'test.csv'
        assert item['records_processed'] == 50
        assert item['records_failed'] == 0
        # Metadata fields should not be present
        assert 'total_transactions' not in item
        assert 'success_rate' not in item
    
    def test_create_dynamodb_item_file_content_retrieved(self):
        """Test create_dynamodb_item for file_content_retrieved event"""
        handler = TransactionLogHandler(table_name="test-logs")
        
        audit_payload = {
            'event_type': 'file_content_retrieved',
            'level': 'INFO',
            'filename': 'data.csv',
            'message': 'File content retrieved from SFTP',
            'metadata': {
                'remote_path': '/uploads/data.csv',
                'host': 'sftp.example.com',
                'content_preview': 'id,amount,date\n1,100.50,2024-01-01\n' * 50  # Long preview
            }
        }
        
        item = handler.create_dynamodb_item(audit_payload)
        
        assert item['event_type'] == 'file_content_retrieved'
        assert item['filename'] == 'data.csv'
        assert item['message'] == 'File content retrieved from SFTP'
        assert item['remote_path'] == '/uploads/data.csv'
        assert item['host'] == 'sftp.example.com'
        # Content preview should be truncated to 500 chars
        assert len(item['content_preview']) <= 500
    
    def test_create_dynamodb_item_file_content_retrieved_without_metadata(self):
        """Test file_content_retrieved event without metadata"""
        handler = TransactionLogHandler(table_name="test-logs")
        
        audit_payload = {
            'event_type': 'file_content_retrieved',
            'filename': 'test.csv',
            'message': 'Retrieved file'
        }
        
        item = handler.create_dynamodb_item(audit_payload)
        
        assert item['event_type'] == 'file_content_retrieved'
        assert item['filename'] == 'test.csv'
        # Metadata fields should not be present
        assert 'remote_path' not in item
        assert 'content_preview' not in item
    
    def test_create_dynamodb_item_file_processing_failure(self):
        """Test create_dynamodb_item for file_processing_failure event"""
        handler = TransactionLogHandler(table_name="test-logs")
        
        audit_payload = {
            'event_type': 'file_processing_failure',
            'level': 'ERROR',
            'filename': 'bad_file.csv',
            'message': 'Failed to process file',
            'metadata': {
                'error_type': 'ValidationError',
                'error_details': 'Invalid CSV format',
                'remote_path': '/errors/bad_file.csv',
                'host': 'sftp.example.com',
                'sftp_host': 'sftp.example.com',
                'sftp_path': '/uploads/bad_file.csv',
                'username': 'ftpuser',
                'port': 22
            }
        }
        
        item = handler.create_dynamodb_item(audit_payload)
        
        assert item['event_type'] == 'file_processing_failure'
        assert item['level'] == 'ERROR'
        assert item['filename'] == 'bad_file.csv'
        assert item['message'] == 'Failed to process file'
        assert item['error_type'] == 'ValidationError'
        assert item['error_details'] == 'Invalid CSV format'
        assert item['remote_path'] == '/errors/bad_file.csv'
        assert item['host'] == 'sftp.example.com'
        assert item['sftp_host'] == 'sftp.example.com'
        assert item['sftp_path'] == '/uploads/bad_file.csv'
        assert item['username'] == 'ftpuser'
        assert item['port'] == 22
    
    def test_create_dynamodb_item_file_processing_failure_without_metadata(self):
        """Test file_processing_failure event without metadata"""
        handler = TransactionLogHandler(table_name="test-logs")
        
        audit_payload = {
            'event_type': 'file_processing_failure',
            'filename': 'error.csv',
            'message': 'Processing failed'
        }
        
        item = handler.create_dynamodb_item(audit_payload)
        
        assert item['event_type'] == 'file_processing_failure'
        assert item['filename'] == 'error.csv'
        # Metadata fields should not be present
        assert 'error_type' not in item
        assert 'error_details' not in item
    
    def test_create_dynamodb_item_unknown_event_type(self):
        """Test create_dynamodb_item for unknown event type"""
        handler = TransactionLogHandler(table_name="test-logs")
        
        audit_payload = {
            'event_type': 'unknown_event',
            'level': 'INFO',
            'filename': 'test.csv',
            'records_processed': 10,
            'records_failed': 0,
            'message': 'Unknown event occurred',
            'metadata': {
                'custom_field': 'custom_value',
                'float_value': 123.45
            }
        }
        
        item = handler.create_dynamodb_item(audit_payload)
        
        assert item['event_type'] == 'unknown_event'
        assert item['filename'] == 'test.csv'
        assert item['records_processed'] == 10
        assert item['records_failed'] == 0
        assert item['message'] == 'Unknown event occurred'
        # Metadata should be included with floats converted to Decimal
        assert item['custom_field'] == 'custom_value'
        assert item['float_value'] == Decimal('123.45')
    
    def test_create_dynamodb_item_with_provided_log_id(self):
        """Test that provided log_id is used"""
        handler = TransactionLogHandler(table_name="test-logs")
        
        audit_payload = {
            'log_id': 'custom-log-id-123',
            'event_type': 'file_processing_completed',
            'filename': 'test.csv'
        }
        
        item = handler.create_dynamodb_item(audit_payload)
        
        assert item['log_id'] == 'custom-log-id-123'
    
    def test_create_dynamodb_item_without_log_id(self):
        """Test that UUID is generated when log_id not provided"""
        handler = TransactionLogHandler(table_name="test-logs")
        
        audit_payload = {
            'event_type': 'file_processing_completed',
            'filename': 'test.csv'
        }
        
        item = handler.create_dynamodb_item(audit_payload)
        
        # Should have a log_id (UUID)
        assert 'log_id' in item
        assert len(item['log_id']) > 0
    
    def test_create_dynamodb_item_with_provided_timestamp(self):
        """Test that provided timestamp is converted to numeric"""
        handler = TransactionLogHandler(table_name="test-logs")
        
        timestamp_str = '2024-01-01T12:00:00Z'
        audit_payload = {
            'timestamp': timestamp_str,
            'event_type': 'file_processing_completed',
            'filename': 'test.csv'
        }
        
        item = handler.create_dynamodb_item(audit_payload)
        
        # Timestamp should be numeric
        assert isinstance(item['timestamp'], (int, float))
        assert item['timestamp'] > 0
    
    def test_create_dynamodb_item_default_level(self):
        """Test that default level is INFO"""
        handler = TransactionLogHandler(table_name="test-logs")
        
        audit_payload = {
            'event_type': 'file_processing_completed',
            'filename': 'test.csv'
        }
        
        item = handler.create_dynamodb_item(audit_payload)
        
        assert item['level'] == 'INFO'
    
    def test_create_dynamodb_item_none_values_removed(self):
        """Test that None values are removed from the item"""
        handler = TransactionLogHandler(table_name="test-logs")
        
        audit_payload = {
            'event_type': 'file_processing_completed',
            'filename': 'test.csv',
            'message': None,  # This should be removed
            'records_processed': 10
        }
        
        item = handler.create_dynamodb_item(audit_payload)
        
        # None values should be cleaned
        assert 'message' not in item or item['message'] is not None
    
    def test_create_dynamodb_item_float_to_decimal_conversion(self):
        """Test that all floats are converted to Decimal"""
        handler = TransactionLogHandler(table_name="test-logs")
        
        audit_payload = {
            'event_type': 'file_processing_completed',
            'filename': 'test.csv',
            'metadata': {
                'success_rate': 0.95,
                'processing_time': 12.34,
                'count': 100
            }
        }
        
        item = handler.create_dynamodb_item(audit_payload)
        
        # All float values should be Decimal
        assert isinstance(item['success_rate'], Decimal)
        assert item['success_rate'] == Decimal('0.95')
