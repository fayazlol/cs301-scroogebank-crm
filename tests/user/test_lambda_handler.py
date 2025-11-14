"""Tests for backend/user/lambda_handler.py"""
import pytest
import sys
import os
from unittest.mock import Mock, patch, MagicMock


class TestUserLambdaHandler:
    """Test user Lambda handler function."""
    
    def test_lambda_handler_with_full_event(self):
        """Test lambda handler with complete event (lines 5, 7, 10, 14-15, 17-18, 20)."""
        # Mock both awsgi and app before importing
        with patch.dict('sys.modules', {'awsgi': MagicMock(), 'app': MagicMock()}):
            # Need to mock awsgi.response
            sys.modules['awsgi'].response = MagicMock(return_value={'statusCode': 200, 'body': 'Success'})
            
            # Now we can import the module
            import importlib.util
            spec = importlib.util.spec_from_file_location(
                "lambda_handler_module",
                os.path.join(os.path.dirname(__file__), '..', '..', 'backend', 'user', 'lambda_handler.py')
            )
            lambda_handler_module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(lambda_handler_module)
            
            # Complete event with all fields
            event = {
                'queryStringParameters': {'key': 'value'},
                'headers': {'Content-Type': 'application/json'},
                'path': '/users',
                'httpMethod': 'GET'
            }
            context = Mock()
            
            result = lambda_handler_module.lambda_handler(event, context)
            
            # Verify awsgi.response was called
            sys.modules['awsgi'].response.assert_called_once()
            
            # Verify event was not modified (already had fields)
            assert event['queryStringParameters'] == {'key': 'value'}
            assert event['headers'] == {'Content-Type': 'application/json'}
            
            assert result == {'statusCode': 200, 'body': 'Success'}
    
    def test_lambda_handler_without_query_params(self):
        """Test lambda handler when queryStringParameters is missing (lines 14-15)."""
        with patch.dict('sys.modules', {'awsgi': MagicMock(), 'app': MagicMock()}):
            sys.modules['awsgi'].response = MagicMock(return_value={'statusCode': 200})
            
            import importlib.util
            spec = importlib.util.spec_from_file_location(
                "lambda_handler_module2",
                os.path.join(os.path.dirname(__file__), '..', '..', 'backend', 'user', 'lambda_handler.py')
            )
            lambda_handler_module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(lambda_handler_module)
            
            # Event without queryStringParameters
            event = {
                'headers': {'Content-Type': 'application/json'},
                'path': '/users',
                'httpMethod': 'GET'
            }
            context = Mock()
            
            result = lambda_handler_module.lambda_handler(event, context)
            
            # Verify queryStringParameters was set to None (line 15)
            assert event['queryStringParameters'] is None
            
            sys.modules['awsgi'].response.assert_called_once()
            assert result == {'statusCode': 200}
    
    def test_lambda_handler_without_headers(self):
        """Test lambda handler when headers is missing (lines 17-18)."""
        with patch.dict('sys.modules', {'awsgi': MagicMock(), 'app': MagicMock()}):
            sys.modules['awsgi'].response = MagicMock(return_value={'statusCode': 200})
            
            import importlib.util
            spec = importlib.util.spec_from_file_location(
                "lambda_handler_module3",
                os.path.join(os.path.dirname(__file__), '..', '..', 'backend', 'user', 'lambda_handler.py')
            )
            lambda_handler_module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(lambda_handler_module)
            
            # Event without headers
            event = {
                'queryStringParameters': None,
                'path': '/users',
                'httpMethod': 'POST'
            }
            context = Mock()
            
            result = lambda_handler_module.lambda_handler(event, context)
            
            # Verify headers was set to empty dict (line 18)
            assert event['headers'] == {}
            
            sys.modules['awsgi'].response.assert_called_once()
            assert result == {'statusCode': 200}
    
    def test_lambda_handler_without_query_params_and_headers(self):
        """Test lambda handler with minimal event (lines 14-15, 17-18)."""
        with patch.dict('sys.modules', {'awsgi': MagicMock(), 'app': MagicMock()}):
            sys.modules['awsgi'].response = MagicMock(return_value={'statusCode': 404, 'body': 'Not found'})
            
            import importlib.util
            spec = importlib.util.spec_from_file_location(
                "lambda_handler_module4",
                os.path.join(os.path.dirname(__file__), '..', '..', 'backend', 'user', 'lambda_handler.py')
            )
            lambda_handler_module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(lambda_handler_module)
            
            # Minimal event without queryStringParameters and headers
            event = {
                'path': '/unknown',
                'httpMethod': 'DELETE'
            }
            context = Mock()
            
            result = lambda_handler_module.lambda_handler(event, context)
            
            # Verify both fields were added (lines 15, 18)
            assert event['queryStringParameters'] is None
            assert event['headers'] == {}
            
            # Verify awsgi.response was called (line 20)
            sys.modules['awsgi'].response.assert_called_once()
            call_args = sys.modules['awsgi'].response.call_args
            assert call_args[1]['base64_content_types'] == set()
            
            assert result == {'statusCode': 404, 'body': 'Not found'}
    
    def test_lambda_handler_with_alb_event(self):
        """Test lambda handler with ALB-style event."""
        with patch.dict('sys.modules', {'awsgi': MagicMock(), 'app': MagicMock()}):
            sys.modules['awsgi'].response = MagicMock(return_value={
                'statusCode': 200,
                'headers': {'Content-Type': 'application/json'},
                'body': '{"message": "success"}'
            })
            
            import importlib.util
            spec = importlib.util.spec_from_file_location(
                "lambda_handler_module5",
                os.path.join(os.path.dirname(__file__), '..', '..', 'backend', 'user', 'lambda_handler.py')
            )
            lambda_handler_module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(lambda_handler_module)
            
            # ALB-style event
            event = {
                'requestContext': {
                    'elb': {
                        'targetGroupArn': 'arn:aws:elasticloadbalancing:...'
                    }
                },
                'httpMethod': 'GET',
                'path': '/health',
                'queryStringParameters': {'check': 'all'},
                'headers': {
                    'accept': 'application/json',
                    'user-agent': 'ELB-HealthChecker'
                },
                'body': None,
                'isBase64Encoded': False
            }
            context = Mock()
            
            result = lambda_handler_module.lambda_handler(event, context)
            
            # Verify awsgi.response called with base64_content_types=set()
            sys.modules['awsgi'].response.assert_called_once()
            call_args = sys.modules['awsgi'].response.call_args
            assert call_args[1]['base64_content_types'] == set()
            
            assert result['statusCode'] == 200
            assert 'Content-Type' in result['headers']
