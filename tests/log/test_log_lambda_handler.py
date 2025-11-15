"""Tests for backend/log/lambda_handler.py - targeting missing lines."""
import pytest
import json
from unittest.mock import Mock, MagicMock, patch
import sys
import os

# Import config constants
from backend.log.config import (
    USER_ACTIVITY_TABLE, TRANSACTION_LOGS_TABLE, APPLICATION_LOGS_TABLE,
    USER_ACTIVITY_EVENTS, TRANSACTION_LOG_EVENTS, APPLICATION_LOG_EVENTS,
)


# Fixture to import the module fresh for each test
@pytest.fixture
def handler_module():
    """Import backend.log.lambda_handler module - reimported if deleted by other tests."""
    # Force reimport if module was deleted by other tests
    if 'backend.log.lambda_handler' in sys.modules:
        del sys.modules['backend.log.lambda_handler']
    
    # Also clear dependencies that might need reloading
    for mod in ['backend.log.config', 'backend.log.transaction_handler', 
                'backend.log.user_activity_handler', 'backend.log.application_handler']:
        if mod in sys.modules:
            del sys.modules[mod]
    
    # Reimport the module
    import backend.log.lambda_handler
    return backend.log.lambda_handler


class TestGetTableNameFromEvent:
    """Test get_table_name_from_event function."""
    
    def test_user_activity_event(self, handler_module):
        """Test routing of user activity events (lines 41-42)."""
        result = handler_module.get_table_name_from_event('client_profile_action')
        assert result == USER_ACTIVITY_TABLE
    
    def test_transaction_log_event(self, handler_module):
        """Test routing of transaction events (lines 43-44)."""
        result = handler_module.get_table_name_from_event('file_processing_completed')
        assert result == TRANSACTION_LOGS_TABLE
    
    def test_application_log_event(self, handler_module):
        """Test routing of application log events (lines 45-46)."""
        result = handler_module.get_table_name_from_event('lambda_started')
        assert result == APPLICATION_LOGS_TABLE
    
    def test_unknown_event_type(self, handler_module):
        """Test unknown event defaults to APPLICATION_LOGS (lines 48-49)."""
        result = handler_module.get_table_name_from_event('completely_unknown_event')
        assert result == APPLICATION_LOGS_TABLE


class TestGetTableResource:
    """Test get_table_resource function."""
    
    def test_get_user_activity_table(self, handler_module):
        """Test getting user activity table resource (lines 54-55)."""
        result = handler_module.get_table_resource(USER_ACTIVITY_TABLE)
        assert result == handler_module.user_activity_table
    
    def test_get_transaction_logs_table(self, handler_module):
        """Test getting transaction logs table resource (lines 56-57)."""
        result = handler_module.get_table_resource(TRANSACTION_LOGS_TABLE)
        assert result == handler_module.transaction_logs_table
    
    def test_get_application_logs_table(self, handler_module):
        """Test getting application logs table resource (lines 58-59)."""
        result = handler_module.get_table_resource(APPLICATION_LOGS_TABLE)
        assert result == handler_module.application_logs_table


class TestProcessAuditRecord:
    """Test process_audit_record function."""
    
    def test_missing_event_type(self, handler_module):
        """Test processing record with missing event_type (lines 67-70)."""
        record = {
            'messageId': 'msg-123',
            'body': json.dumps({'timestamp': '2024-01-01T00:00:00Z'})
        }
        
        result = handler_module.process_audit_record(record)
        
        assert result is None
    
    def test_malformed_json_body(self, handler_module):
        """Test processing record with malformed JSON (lines 84-85)."""
        record = {
            'messageId': 'msg-456',
            'body': '{invalid json'
        }
        
        result = handler_module.process_audit_record(record)
        
        assert result is None
    
    def test_successful_processing(self, handler_module):
        """Test successful record processing (lines 73, 76, 79, 81)."""
        record = {
            'messageId': 'msg-789',
            'body': json.dumps({
                'event_type': 'client_profile_action',
                'user_id': 'user-123',
                'timestamp': '2024-01-01T00:00:00Z'
            })
        }
        
        result = handler_module.process_audit_record(record)
        
        assert result is not None
        assert 'table_name' in result
        assert 'item' in result
        assert result['table_name'] == USER_ACTIVITY_TABLE


class TestLambdaHandler:
    """Test main lambda_handler function."""
    
    @patch('backend.log.lambda_handler.user_activity_table')
    @patch('backend.log.lambda_handler.transaction_logs_table')
    @patch('backend.log.lambda_handler.application_logs_table')
    def test_batch_write_multiple_tables(self, mock_app_table, mock_tx_table, mock_user_table, handler_module):
        """Test batch writing to multiple tables (lines 103-113)."""
        # Create mock context managers for batch_writer  
        from unittest.mock import MagicMock
        
        mock_user_batch = MagicMock()
        mock_user_context = MagicMock()
        mock_user_context.__enter__ = MagicMock(return_value=mock_user_batch)
        mock_user_context.__exit__ = MagicMock(return_value=False)
        mock_user_table.batch_writer = MagicMock(return_value=mock_user_context)
        
        mock_transaction_batch = MagicMock()
        mock_transaction_context = MagicMock()
        mock_transaction_context.__enter__ = MagicMock(return_value=mock_transaction_batch)
        mock_transaction_context.__exit__ = MagicMock(return_value=False)
        mock_tx_table.batch_writer = MagicMock(return_value=mock_transaction_context)
        
        mock_app_batch = MagicMock()
        mock_app_context = MagicMock()
        mock_app_context.__enter__ = MagicMock(return_value=mock_app_batch)
        mock_app_context.__exit__ = MagicMock(return_value=False)
        mock_app_table.batch_writer = MagicMock(return_value=mock_app_context)
        
        # Create event with multiple records
        event = {
            'Records': [
                {
                    'messageId': 'msg-1',
                    'body': json.dumps({
                        'event_type': 'client_profile_action',
                        'user_id': 'user-1',
                        'timestamp': '2024-01-01T00:00:00Z'
                    })
                },
                {
                    'messageId': 'msg-2',
                    'body': json.dumps({
                        'event_type': 'file_processing_completed',
                        'transaction_id': 'txn-1',
                        'timestamp': '2024-01-01T00:00:01Z'
                    })
                },
                {
                    'messageId': 'msg-3',
                    'body': json.dumps({
                        'event_type': 'lambda_started',
                        'error_message': 'Test error',
                        'timestamp': '2024-01-01T00:00:02Z'
                    })
                }
            ]
        }
        
        context = Mock()

        result = handler_module.lambda_handler(event, context)
        
        # Verify response
        assert result['statusCode'] == 200
        body = json.loads(result['body'])
        assert body['written'] == 3
        assert body['failed'] == 0
    
    @patch('backend.log.lambda_handler.user_activity_table')
    def test_failed_records(self, mock_user_table, handler_module):
        """Test handling of failed records (lines 95-98, 100)."""
        from unittest.mock import MagicMock
        
        mock_batch = MagicMock()
        mock_context = MagicMock()
        mock_context.__enter__ = MagicMock(return_value=mock_batch)
        mock_context.__exit__ = MagicMock(return_value=False)
        
        mock_user_table.batch_writer = MagicMock(return_value=mock_context)
        
        event = {
            'Records': [
                {
                    'messageId': 'msg-valid',
                    'body': json.dumps({
                        'event_type': 'client_profile_action',
                        'user_id': 'user-1',
                        'timestamp': '2024-01-01T00:00:00Z'
                    })
                },
                {
                    'messageId': 'msg-invalid',
                    'body': json.dumps({'no_event_type': True})
                },
                {
                    'messageId': 'msg-malformed',
                    'body': '{invalid json'
                }
            ]
        }
        
        context = Mock()
        
        result = handler_module.lambda_handler(event, context)
        
        # Verify response
        assert result['statusCode'] == 200
        body = json.loads(result['body'])
        assert body['written'] == 1  # Only one valid record
        assert body['failed'] == 2  # Two failed records
    
    @patch('backend.log.lambda_handler.get_table_resource')
    def test_empty_records(self, mock_get_table, handler_module):
        """Test handling empty records list - should return 400 for unknown source."""
        event = {'Records': []}
        context = Mock()
        
        result = handler_module.lambda_handler(event, context)
        
        # Empty Records doesn't match SQS event criteria (needs len > 0)
        assert result['statusCode'] == 400
        body = json.loads(result['body'])
        assert body['message'] == 'unknown invocation source'
        
        # Table should not be accessed
        mock_get_table.assert_not_called()
