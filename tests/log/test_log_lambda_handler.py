"""Tests for backend/log/lambda_handler.py - targeting missing lines."""
import pytest
import json
from unittest.mock import Mock, MagicMock, patch
import sys

# Import all functions from the module using * import
from backend.log.lambda_handler import *
# Get references to the constants we need
from backend.log.config import (
    USER_ACTIVITY_TABLE, TRANSACTION_LOGS_TABLE, APPLICATION_LOGS_TABLE,
    USER_ACTIVITY_EVENTS, TRANSACTION_LOG_EVENTS, APPLICATION_LOG_EVENTS,
)


class TestGetTableNameFromEvent:
    """Test get_table_name_from_event function."""
    
    def test_user_activity_event(self):
        """Test routing of user activity events (lines 41-42)."""
        result = get_table_name_from_event('client_profile_action')
        assert result == USER_ACTIVITY_TABLE
    
    def test_transaction_log_event(self):
        """Test routing of transaction events (lines 43-44)."""
        result = get_table_name_from_event('file_processing_completed')
        assert result == TRANSACTION_LOGS_TABLE
    
    def test_application_log_event(self):
        """Test routing of application log events (lines 45-46)."""
        result = get_table_name_from_event('lambda_started')
        assert result == APPLICATION_LOGS_TABLE
    
    def test_unknown_event_type(self):
        """Test unknown event defaults to APPLICATION_LOGS (lines 48-49)."""
        result = get_table_name_from_event('completely_unknown_event')
        assert result == APPLICATION_LOGS_TABLE


class TestGetTableResource:
    """Test get_table_resource function."""
    
    def test_get_user_activity_table(self):
        """Test getting user activity table resource (lines 54-55)."""
        result = get_table_resource(USER_ACTIVITY_TABLE)
        assert result == user_activity_table
    
    def test_get_transaction_logs_table(self):
        """Test getting transaction logs table resource (lines 56-57)."""
        result = get_table_resource(TRANSACTION_LOGS_TABLE)
        assert result == transaction_logs_table
    
    def test_get_application_logs_table(self):
        """Test getting application logs table resource (lines 58-59)."""
        result = get_table_resource(APPLICATION_LOGS_TABLE)
        assert result == application_logs_table


class TestProcessAuditRecord:
    """Test process_audit_record function."""
    
    def test_missing_event_type(self):
        """Test processing record with missing event_type (lines 67-70)."""
        record = {
            'messageId': 'msg-123',
            'body': json.dumps({'timestamp': '2024-01-01T00:00:00Z'})
        }
        
        result = process_audit_record(record)
        
        assert result is None
    
    def test_malformed_json_body(self):
        """Test processing record with malformed JSON (lines 84-85)."""
        record = {
            'messageId': 'msg-456',
            'body': '{invalid json'
        }
        
        result = process_audit_record(record)
        
        assert result is None
    
    def test_successful_processing(self):
        """Test successful record processing (lines 73, 76, 79, 81)."""
        record = {
            'messageId': 'msg-789',
            'body': json.dumps({
                'event_type': 'client_profile_action',
                'user_id': 'user-123',
                'timestamp': '2024-01-01T00:00:00Z'
            })
        }
        
        result = process_audit_record(record)
        
        assert result is not None
        assert 'table_name' in result
        assert 'item' in result
        assert result['table_name'] == USER_ACTIVITY_TABLE


class TestLambdaHandler:
    """Test main lambda_handler function."""
    
    @patch('backend.log.lambda_handler.get_table_resource')
    def test_batch_write_multiple_tables(self, mock_get_table):
        """Test batch writing to multiple tables (lines 103-113)."""
        # Mock table resources
        mock_user_table = MagicMock()
        mock_transaction_table = MagicMock()
        mock_app_table = MagicMock()
        
        def get_table_side_effect(table_name):
            if table_name == USER_ACTIVITY_TABLE:
                return mock_user_table
            elif table_name == TRANSACTION_LOGS_TABLE:
                return mock_transaction_table
            elif table_name == APPLICATION_LOGS_TABLE:
                return mock_app_table
        
        mock_get_table.side_effect = get_table_side_effect
        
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
        
        result = lambda_handler(event, context)
        
        # Verify response
        assert result['statusCode'] == 200
        body = json.loads(result['body'])
        assert body['written'] == 3
        assert body['failed'] == 0
        
        # Verify tables were accessed
        assert mock_get_table.call_count >= 2
    
    @patch('backend.log.lambda_handler.get_table_resource')
    def test_failed_records(self, mock_get_table):
        """Test handling of failed records (lines 95-98, 100)."""
        mock_table = MagicMock()
        mock_get_table.return_value = mock_table
        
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
        
        result = lambda_handler(event, context)
        
        # Verify response
        assert result['statusCode'] == 200
        body = json.loads(result['body'])
        assert body['written'] == 1  # Only one valid record
        assert body['failed'] == 2  # Two failed records
    
    @patch('backend.log.lambda_handler.get_table_resource')
    def test_empty_records(self, mock_get_table):
        """Test handling empty records list (lines 90, 92-93)."""
        event = {'Records': []}
        context = Mock()
        
        result = lambda_handler(event, context)
        
        assert result['statusCode'] == 200
        body = json.loads(result['body'])
        assert body['written'] == 0
        assert body['failed'] == 0
        
        # Table should not be accessed
        mock_get_table.assert_not_called()
