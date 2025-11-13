"""Unit tests for Log Processor Lambda."""
import pytest
from unittest.mock import Mock, patch, MagicMock
import json


class TestLogProcessorLambda:
    """Test log processor Lambda function."""
    
    @patch('backend.log.lambda_handler.user_activity_table')
    @patch('backend.log.lambda_handler.transaction_logs_table')
    @patch('backend.log.lambda_handler.application_logs_table')
    def test_lambda_handler_user_activity_event(self, mock_app_table, mock_tx_table, mock_user_table):
        """Test processing user activity event."""
        from backend.log.lambda_handler import lambda_handler
        
        # Arrange
        mock_batch_writer = MagicMock()
        mock_user_table.batch_writer.return_value.__enter__.return_value = mock_batch_writer
        
        event = {
            'Records': [{
                'messageId': 'msg-123',
                'body': json.dumps({
                    'event_type': 'USER_LOGIN',
                    'user_id': 'user123',
                    'timestamp': '2024-01-01T00:00:00Z',
                    'details': {'ip_address': '192.168.1.1'}
                })
            }]
        }
        
        context = Mock()
        
        # Act
        response = lambda_handler(event, context)
        
        # Assert
        assert response['statusCode'] == 200
        body = json.loads(response['body'])
        assert body['written'] >= 1
    
    @patch('backend.log.lambda_handler.transaction_logs_table')
    def test_lambda_handler_transaction_event(self, mock_tx_table):
        """Test processing transaction log event."""
        from backend.log.lambda_handler import lambda_handler
        
        # Arrange
        mock_batch_writer = MagicMock()
        mock_tx_table.batch_writer.return_value.__enter__.return_value = mock_batch_writer
        
        event = {
            'Records': [{
                'messageId': 'msg-123',
                'body': json.dumps({
                    'event_type': 'TRANSACTION_CREATED',
                    'transaction_id': 'tx123',
                    'account_id': 'acc123',
                    'timestamp': '2024-01-01T00:00:00Z'
                })
            }]
        }
        
        context = Mock()
        
        # Act
        response = lambda_handler(event, context)
        
        # Assert
        assert response['statusCode'] == 200
    
    @patch('backend.log.lambda_handler.application_logs_table')
    def test_lambda_handler_application_event(self, mock_app_table):
        """Test processing application log event."""
        from backend.log.lambda_handler import lambda_handler
        
        # Arrange
        mock_batch_writer = MagicMock()
        mock_app_table.batch_writer.return_value.__enter__.return_value = mock_batch_writer
        
        event = {
            'Records': [{
                'messageId': 'msg-123',
                'body': json.dumps({
                    'event_type': 'APPLICATION_ERROR',
                    'service': 'client-service',
                    'error_message': 'Test error',
                    'timestamp': '2024-01-01T00:00:00Z'
                })
            }]
        }
        
        context = Mock()
        
        # Act
        response = lambda_handler(event, context)
        
        # Assert
        assert response['statusCode'] == 200
    
    @patch('backend.log.lambda_handler.user_activity_table')
    def test_lambda_handler_batch_processing(self, mock_user_table):
        """Test processing multiple log events."""
        from backend.log.lambda_handler import lambda_handler
        
        # Arrange
        mock_batch_writer = MagicMock()
        mock_user_table.batch_writer.return_value.__enter__.return_value = mock_batch_writer
        
        event = {
            'Records': [
                {
                    'messageId': 'msg-1',
                    'body': json.dumps({
                        'event_type': 'USER_LOGIN',
                        'user_id': 'user1',
                        'timestamp': '2024-01-01T00:00:00Z'
                    })
                },
                {
                    'messageId': 'msg-2',
                    'body': json.dumps({
                        'event_type': 'USER_LOGOUT',
                        'user_id': 'user2',
                        'timestamp': '2024-01-01T00:01:00Z'
                    })
                }
            ]
        }
        
        context = Mock()
        
        # Act
        response = lambda_handler(event, context)
        
        # Assert
        assert response['statusCode'] == 200
        body = json.loads(response['body'])
        assert body['written'] >= 2


class TestGetTableNameFromEvent:
    """Test event routing to correct table."""
    
    def test_user_activity_routing(self):
        """Test user activity events route to correct table."""
        from backend.log.lambda_handler import get_table_name_from_event
        from backend.log.config import USER_ACTIVITY_TABLE
        
        # Act
        table = get_table_name_from_event('USER_LOGIN')
        
        # Assert
        assert table == USER_ACTIVITY_TABLE
    
    def test_transaction_log_routing(self):
        """Test transaction events route to correct table."""
        from backend.log.lambda_handler import get_table_name_from_event
        from backend.log.config import TRANSACTION_LOGS_TABLE
        
        # Act
        table = get_table_name_from_event('TRANSACTION_CREATED')
        
        # Assert
        assert table == TRANSACTION_LOGS_TABLE
    
    def test_unknown_event_routing(self):
        """Test unknown events route to application logs."""
        from backend.log.lambda_handler import get_table_name_from_event
        from backend.log.config import APPLICATION_LOGS_TABLE
        
        # Act
        table = get_table_name_from_event('UNKNOWN_EVENT')
        
        # Assert
        assert table == APPLICATION_LOGS_TABLE
