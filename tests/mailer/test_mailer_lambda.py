"""Unit tests for Mailer Lambda."""
import pytest
from unittest.mock import Mock, patch
import json


class TestMailerLambda:
    """Test mailer Lambda function."""
    
    @patch('backend.mailer.lambda_handler.ses_client')
    def test_lambda_handler_success(self, mock_ses):
        """Test successful email sending."""
        from backend.mailer.lambda_handler import lambda_handler
        
        # Arrange
        mock_ses.send_templated_email.return_value = {'MessageId': 'test-message-id'}
        
        event = {
            'Records': [{
                'messageId': 'msg-123',
                'body': json.dumps({
                    'to': 'test@example.com',
                    'template': 'ClientCreated',
                    'templateData': {'client_name': 'John Doe'}
                })
            }]
        }
        
        context = Mock()
        context.aws_request_id = 'req-123'
        context.function_name = 'mailer-lambda'
        context.function_version = '1'
        context.get_remaining_time_in_millis = Mock(return_value=30000)
        
        # Act
        response = lambda_handler(event, context)
        
        # Assert
        assert response['statusCode'] == 200
        body = json.loads(response['body'])
        assert body['successful'] == 1
        assert body['failed'] == 0
        mock_ses.send_templated_email.assert_called_once()
    
    @patch('backend.mailer.lambda_handler.ses_client')
    def test_lambda_handler_missing_required_fields(self, mock_ses):
        """Test email sending with missing fields."""
        from backend.mailer.lambda_handler import lambda_handler
        
        # Arrange
        event = {
            'Records': [{
                'messageId': 'msg-123',
                'body': json.dumps({
                    'to': 'test@example.com'
                    # Missing 'template' field
                })
            }]
        }
        
        context = Mock()
        context.aws_request_id = 'req-123'
        context.function_name = 'mailer-lambda'
        context.function_version = '1'
        context.get_remaining_time_in_millis = Mock(return_value=30000)
        
        # Act
        response = lambda_handler(event, context)
        
        # Assert
        assert response['statusCode'] == 200
        body = json.loads(response['body'])
        assert body['successful'] == 0
        assert body['failed'] == 1
    
    @patch('backend.mailer.lambda_handler.ses_client')
    def test_lambda_handler_ses_error(self, mock_ses):
        """Test handling SES client error."""
        from backend.mailer.lambda_handler import lambda_handler
        from botocore.exceptions import ClientError
        
        # Arrange
        error_response = {
            'Error': {
                'Code': 'MessageRejected',
                'Message': 'Email address not verified'
            }
        }
        mock_ses.send_templated_email.side_effect = ClientError(error_response, 'SendTemplatedEmail')
        
        event = {
            'Records': [{
                'messageId': 'msg-123',
                'body': json.dumps({
                    'to': 'test@example.com',
                    'template': 'ClientCreated',
                    'templateData': {}
                })
            }]
        }
        
        context = Mock()
        context.aws_request_id = 'req-123'
        context.function_name = 'mailer-lambda'
        context.function_version = '1'
        context.get_remaining_time_in_millis = Mock(return_value=30000)
        
        # Act
        response = lambda_handler(event, context)
        
        # Assert
        assert response['statusCode'] == 200
        body = json.loads(response['body'])
        assert body['failed'] == 1
    
    @patch('backend.mailer.lambda_handler.ses_client')
    def test_lambda_handler_invalid_json(self, mock_ses):
        """Test handling invalid JSON in message body."""
        from backend.mailer.lambda_handler import lambda_handler
        
        # Arrange
        event = {
            'Records': [{
                'messageId': 'msg-123',
                'body': 'invalid-json-content'
            }]
        }
        
        context = Mock()
        context.aws_request_id = 'req-123'
        context.function_name = 'mailer-lambda'
        context.function_version = '1'
        context.get_remaining_time_in_millis = Mock(return_value=30000)
        
        # Act
        response = lambda_handler(event, context)
        
        # Assert
        assert response['statusCode'] == 200
        body = json.loads(response['body'])
        assert body['failed'] == 1
    
    @patch('backend.mailer.lambda_handler.ses_client')
    def test_lambda_handler_batch_processing(self, mock_ses):
        """Test processing multiple emails in batch."""
        from backend.mailer.lambda_handler import lambda_handler
        
        # Arrange
        mock_ses.send_templated_email.return_value = {'MessageId': 'test-message-id'}
        
        event = {
            'Records': [
                {
                    'messageId': 'msg-1',
                    'body': json.dumps({
                        'to': 'user1@example.com',
                        'template': 'ClientCreated',
                        'templateData': {}
                    })
                },
                {
                    'messageId': 'msg-2',
                    'body': json.dumps({
                        'to': 'user2@example.com',
                        'template': 'AccountCreated',
                        'templateData': {}
                    })
                }
            ]
        }
        
        context = Mock()
        context.aws_request_id = 'req-123'
        context.function_name = 'mailer-lambda'
        context.function_version = '1'
        context.get_remaining_time_in_millis = Mock(return_value=30000)
        
        # Act
        response = lambda_handler(event, context)
        
        # Assert
        assert response['statusCode'] == 200
        body = json.loads(response['body'])
        assert body['successful'] == 2
        assert body['failed'] == 0
        assert mock_ses.send_templated_email.call_count == 2
