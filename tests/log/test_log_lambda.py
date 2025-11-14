"""Unit tests for Log Processor Lambda."""
import pytest
from unittest.mock import Mock, patch, MagicMock
import json
import os


class TestGetTableNameFromEvent:
    """Test event routing to correct table."""
    
    @patch('backend.log.lambda_handler.USER_ACTIVITY_TABLE', 'test-user-activity')
    @patch('backend.log.lambda_handler.TRANSACTION_LOGS_TABLE', 'test-transaction-log')
    @patch('backend.log.lambda_handler.APPLICATION_LOGS_TABLE', 'test-application-log')
    def test_user_activity_routing(self):
        """Test user activity events route to correct table."""
        from backend.log.lambda_handler import get_table_name_from_event
        
        # User activity event
        result = get_table_name_from_event('client_profile_action')
        assert result == 'test-user-activity'
    
    @patch('backend.log.lambda_handler.USER_ACTIVITY_TABLE', 'test-user-activity')
    @patch('backend.log.lambda_handler.TRANSACTION_LOGS_TABLE', 'test-transaction-log')
    @patch('backend.log.lambda_handler.APPLICATION_LOGS_TABLE', 'test-application-log')
    def test_transaction_log_routing(self):
        """Test transaction events route to correct table."""
        from backend.log.lambda_handler import get_table_name_from_event
        
        # Transaction log events
        assert get_table_name_from_event('file_processing_completed') == 'test-transaction-log'
        assert get_table_name_from_event('file_content_retrieved') == 'test-transaction-log'
        assert get_table_name_from_event('file_processing_failure') == 'test-transaction-log'
    
    @patch('backend.log.lambda_handler.USER_ACTIVITY_TABLE', 'test-user-activity')
    @patch('backend.log.lambda_handler.TRANSACTION_LOGS_TABLE', 'test-transaction-log')
    @patch('backend.log.lambda_handler.APPLICATION_LOGS_TABLE', 'test-application-log')
    def test_application_log_routing(self):
        """Test application events route to correct table."""
        from backend.log.lambda_handler import get_table_name_from_event
        
        # Application log events
        assert get_table_name_from_event('lambda_started') == 'test-application-log'
        assert get_table_name_from_event('lambda_completed') == 'test-application-log'
    
    @patch('backend.log.lambda_handler.USER_ACTIVITY_TABLE', 'test-user-activity')
    @patch('backend.log.lambda_handler.TRANSACTION_LOGS_TABLE', 'test-transaction-log')
    @patch('backend.log.lambda_handler.APPLICATION_LOGS_TABLE', 'test-application-log')
    def test_unknown_event_routing(self):
        """Test unknown events route to application logs."""
        from backend.log.lambda_handler import get_table_name_from_event
        
        # Unknown event type should default to application logs
        result = get_table_name_from_event('unknown_event_type')
        assert result == 'test-application-log'


class TestProcessAuditRecord:
    """Test audit record processing."""
    
    @patch('backend.log.lambda_handler.HANDLERS')
    @patch('backend.log.lambda_handler.get_table_name_from_event')
    def test_process_valid_record(self, mock_get_table, mock_handlers):
        """Test processing a valid audit record."""
        from backend.log.lambda_handler import process_audit_record
        
        # Setup mocks
        mock_get_table.return_value = 'test-user-activity'
        mock_handler = Mock()
        mock_handler.process_record.return_value = {'activity_id': '123', 'user_id': 'user1'}
        mock_handlers.__getitem__.return_value = mock_handler
        
        # Create test record
        record = {
            'messageId': 'msg-123',
            'body': json.dumps({
                'event_type': 'client_profile_action',
                'user_id': 'user1',
                'timestamp': '2025-11-14T10:00:00Z'
            })
        }
        
        # Process record
        result = process_audit_record(record)
        
        # Verify
        assert result is not None
        assert result['table_name'] == 'test-user-activity'
        assert result['item']['activity_id'] == '123'
        mock_handler.process_record.assert_called_once()
    
    @patch('backend.log.lambda_handler.HANDLERS')
    def test_process_record_missing_event_type(self, mock_handlers):
        """Test processing record with missing event_type."""
        from backend.log.lambda_handler import process_audit_record
        
        # Record without event_type
        record = {
            'messageId': 'msg-456',
            'body': json.dumps({'user_id': 'user1'})
        }
        
        result = process_audit_record(record)
        assert result is None
    
    @patch('backend.log.lambda_handler.HANDLERS')
    def test_process_record_invalid_json(self, mock_handlers):
        """Test processing record with invalid JSON."""
        from backend.log.lambda_handler import process_audit_record
        
        # Invalid JSON
        record = {
            'messageId': 'msg-789',
            'body': 'not valid json'
        }
        
        result = process_audit_record(record)
        assert result is None


class TestLambdaHandler:
    """Test main Lambda handler."""
    
    @patch('backend.log.lambda_handler.get_table_resource')
    @patch('backend.log.lambda_handler.process_audit_record')
    def test_lambda_handler_success(self, mock_process_record, mock_get_table):
        """Test successful Lambda handler execution."""
        from backend.log.lambda_handler import lambda_handler
        
        # Setup mock table with batch_writer
        mock_table = MagicMock()
        mock_batch_writer = MagicMock()
        mock_table.batch_writer.return_value.__enter__.return_value = mock_batch_writer
        mock_table.batch_writer.return_value.__exit__.return_value = None
        mock_get_table.return_value = mock_table
        
        # Mock process_audit_record to return valid results
        mock_process_record.side_effect = [
            {'table_name': 'test-user-activity', 'item': {'activity_id': '1'}},
            {'table_name': 'test-user-activity', 'item': {'activity_id': '2'}},
        ]
        
        # Create test event with 2 records
        event = {
            'Records': [
                {
                    'messageId': 'msg-1',
                    'body': json.dumps({'event_type': 'client_profile_action'})
                },
                {
                    'messageId': 'msg-2',
                    'body': json.dumps({'event_type': 'client_profile_action'})
                }
            ]
        }
        
        # Execute
        result = lambda_handler(event, None)
        
        # Verify
        assert result['statusCode'] == 200
        body = json.loads(result['body'])
        assert body['written'] == 2
        assert body['failed'] == 0
        assert mock_batch_writer.put_item.call_count == 2
    
    @patch('backend.log.lambda_handler.get_table_resource')
    @patch('backend.log.lambda_handler.process_audit_record')
    def test_lambda_handler_with_failures(self, mock_process_record, mock_get_table):
        """Test Lambda handler with some failed records."""
        from backend.log.lambda_handler import lambda_handler
        
        # Setup mock table
        mock_table = MagicMock()
        mock_batch_writer = MagicMock()
        mock_table.batch_writer.return_value.__enter__.return_value = mock_batch_writer
        mock_table.batch_writer.return_value.__exit__.return_value = None
        mock_get_table.return_value = mock_table
        
        # Mock process_audit_record - 1 success, 1 failure
        mock_process_record.side_effect = [
            {'table_name': 'test-user-activity', 'item': {'activity_id': '1'}},
            None,  # Failed record
        ]
        
        # Create test event
        event = {
            'Records': [
                {'messageId': 'msg-1', 'body': json.dumps({'event_type': 'client_profile_action'})},
                {'messageId': 'msg-2', 'body': json.dumps({'invalid': 'data'})}
            ]
        }
        
        # Execute
        result = lambda_handler(event, None)
        
        # Verify
        assert result['statusCode'] == 200
        body = json.loads(result['body'])
        assert body['written'] == 1
        assert body['failed'] == 1
    
    @patch('backend.log.lambda_handler.get_table_resource')
    @patch('backend.log.lambda_handler.process_audit_record')
    def test_lambda_handler_empty_records(self, mock_process_record, mock_get_table):
        """Test Lambda handler with no records."""
        from backend.log.lambda_handler import lambda_handler
        
        # Empty event
        event = {'Records': []}
        
        # Execute
        result = lambda_handler(event, None)
        
        # Verify
        assert result['statusCode'] == 200
        body = json.loads(result['body'])
        assert body['written'] == 0
        assert body['failed'] == 0
