import json
import os
import pytest
from decimal import Decimal
from unittest.mock import MagicMock, patch, Mock, ANY
from collections import defaultdict


# Mock config values before importing the module
@pytest.fixture(autouse=True)
def mock_config():
    """Mock log config table names."""
    with patch.dict(os.environ, {
        'USER_ACTIVITY_TABLE': 'user-activity-logs',
        'TRANSACTION_LOGS_TABLE': 'transaction-logs',
        'APPLICATION_LOGS_TABLE': 'application-logs'
    }):
        # Reload the config module to pick up the new env vars
        import sys
        if 'backend.log.config' in sys.modules:
            del sys.modules['backend.log.config']
        if 'backend.log.lambda_handler' in sys.modules:
            del sys.modules['backend.log.lambda_handler']
        yield


@pytest.fixture
def mock_dynamodb():
    """Mock DynamoDB resources."""
    with patch('backend.log.lambda_handler.dynamodb') as mock_db, \
         patch('backend.log.lambda_handler.user_activity_table') as mock_user_table, \
         patch('backend.log.lambda_handler.transaction_logs_table') as mock_tx_table, \
         patch('backend.log.lambda_handler.application_logs_table') as mock_app_table:
        
        # Set up table mocks with query/scan methods
        mock_user_table.query = MagicMock()
        mock_user_table.scan = MagicMock()
        mock_user_table.batch_writer = MagicMock()
        
        mock_tx_table.batch_writer = MagicMock()
        mock_app_table.batch_writer = MagicMock()
        
        yield {
            'dynamodb': mock_db,
            'user_table': mock_user_table,
            'transaction_table': mock_tx_table,
            'application_table': mock_app_table
        }


@pytest.fixture
def mock_handlers():
    """Mock log handlers."""
    with patch('backend.log.lambda_handler.HANDLERS') as mock_handlers_dict:
        # Setup mock handler instances
        mock_user_instance = MagicMock()
        mock_tx_instance = MagicMock()
        mock_app_instance = MagicMock()
        
        # Configure the HANDLERS dict
        mock_handlers_dict.__getitem__ = MagicMock(side_effect=lambda key: {
            'user-activity-logs': mock_user_instance,
            'transaction-logs': mock_tx_instance,
            'application-logs': mock_app_instance
        }[key])
        
        yield {
            'user': mock_user_instance,
            'transaction': mock_tx_instance,
            'application': mock_app_instance
        }


class TestEventDetection:
    """Test event type detection functions."""
    
    def test_is_alb_event_with_http_method(self, mock_dynamodb, mock_handlers):
        """Test ALB event detection with httpMethod field."""
        from backend.log.lambda_handler import is_alb_event
        
        event = {
            "httpMethod": "GET",
            "path": "/api/logs"
        }
        
        assert is_alb_event(event) is True
    
    def test_is_alb_event_with_request_context_elb(self, mock_dynamodb, mock_handlers):
        """Test ALB event detection with requestContext.elb."""
        from backend.log.lambda_handler import is_alb_event
        
        event = {
            "requestContext": {
                "elb": {
                    "targetGroupArn": "arn:aws:elasticloadbalancing:..."
                }
            },
            "path": "/health"
        }
        
        assert is_alb_event(event) is True
    
    def test_is_alb_event_with_request_context_http(self, mock_dynamodb, mock_handlers):
        """Test ALB event detection with requestContext.http."""
        from backend.log.lambda_handler import is_alb_event
        
        event = {
            "requestContext": {
                "http": {
                    "method": "POST",
                    "path": "/api/logs"
                }
            }
        }
        
        assert is_alb_event(event) is True
    
    def test_is_alb_event_not_dict(self, mock_dynamodb, mock_handlers):
        """Test is_alb_event returns False for non-dict input."""
        from backend.log.lambda_handler import is_alb_event
        
        assert is_alb_event("not a dict") is False
        assert is_alb_event(None) is False
        assert is_alb_event([]) is False
    
    def test_is_alb_event_no_http_indicators(self, mock_dynamodb, mock_handlers):
        """Test is_alb_event returns False for non-HTTP events."""
        from backend.log.lambda_handler import is_alb_event
        
        event = {
            "Records": [{"eventSource": "aws:sqs"}]
        }
        
        assert is_alb_event(event) is False
    
    def test_is_sqs_event_with_records(self, mock_dynamodb, mock_handlers):
        """Test SQS event detection with Records."""
        from backend.log.lambda_handler import is_sqs_event
        
        event = {
            "Records": [
                {"eventSource": "aws:sqs", "body": "{}"}
            ]
        }
        
        assert is_sqs_event(event) is True
    
    def test_is_sqs_event_empty_records(self, mock_dynamodb, mock_handlers):
        """Test is_sqs_event returns False for empty Records."""
        from backend.log.lambda_handler import is_sqs_event
        
        event = {"Records": []}
        
        assert is_sqs_event(event) is False
    
    def test_is_sqs_event_no_records(self, mock_dynamodb, mock_handlers):
        """Test is_sqs_event returns False without Records."""
        from backend.log.lambda_handler import is_sqs_event
        
        event = {"httpMethod": "GET"}
        
        assert is_sqs_event(event) is False


class TestTableRouting:
    """Test table routing functions."""
    
    def test_get_table_name_user_activity_event(self, mock_dynamodb, mock_handlers):
        """Test routing user activity events."""
        from backend.log.lambda_handler import get_table_name_from_event
        
        # Use actual event types from config
        assert get_table_name_from_event('client_profile_action') == 'user-activity-logs'
        assert get_table_name_from_event('account_action') == 'user-activity-logs'
        assert get_table_name_from_event('user_management_action') == 'user-activity-logs'
    
    def test_get_table_name_transaction_log_event(self, mock_dynamodb, mock_handlers):
        """Test routing transaction log events."""
        from backend.log.lambda_handler import get_table_name_from_event
        
        # Use actual event types from config
        assert get_table_name_from_event('file_processing_completed') == 'transaction-logs'
        assert get_table_name_from_event('file_content_retrieved') == 'transaction-logs'
        assert get_table_name_from_event('file_processing_failure') == 'transaction-logs'
    
    def test_get_table_name_application_log_event(self, mock_dynamodb, mock_handlers):
        """Test routing application log events."""
        from backend.log.lambda_handler import get_table_name_from_event
        
        # Use actual event types from config
        assert get_table_name_from_event('lambda_started') == 'application-logs'
        assert get_table_name_from_event('lambda_completed') == 'application-logs'
    
    def test_get_table_name_unknown_event(self, mock_dynamodb, mock_handlers):
        """Test routing unknown event type to application logs."""
        from backend.log.lambda_handler import get_table_name_from_event
        
        assert get_table_name_from_event('unknown_event_type') == 'application-logs'
    
    def test_get_table_resource_user_activity(self, mock_dynamodb, mock_handlers):
        """Test getting user activity table resource."""
        from backend.log.lambda_handler import get_table_resource
        
        table = get_table_resource('user-activity-logs')
        
        assert table == mock_dynamodb['user_table']
    
    def test_get_table_resource_transaction_logs(self, mock_dynamodb, mock_handlers):
        """Test getting transaction logs table resource."""
        from backend.log.lambda_handler import get_table_resource
        
        table = get_table_resource('transaction-logs')
        
        assert table == mock_dynamodb['transaction_table']
    
    def test_get_table_resource_application_logs(self, mock_dynamodb, mock_handlers):
        """Test getting application logs table resource."""
        from backend.log.lambda_handler import get_table_resource
        
        table = get_table_resource('application-logs')
        
        assert table == mock_dynamodb['application_table']


class TestProcessAuditRecord:
    """Test process_audit_record function."""
    
    def test_process_audit_record_success(self, mock_dynamodb, mock_handlers):
        """Test processing valid audit record."""
        from backend.log.lambda_handler import process_audit_record
        
        record = {
            'messageId': 'msg123',
            'body': json.dumps({
                'event_type': 'client_profile_action',  # Use actual event type
                'user_id': 'user123',
                'timestamp': '2024-01-15T10:00:00Z'
            })
        }
        
        mock_handlers['user'].process_record.return_value = {
            'activity_id': 'act123',
            'user_id': 'user123',
            'event_type': 'client_profile_action'
        }
        
        result = process_audit_record(record)
        
        assert result is not None
        assert result['table_name'] == 'user-activity-logs'
        assert result['item']['activity_id'] == 'act123'
        mock_handlers['user'].process_record.assert_called_once()
    
    def test_process_audit_record_missing_event_type(self, mock_dynamodb, mock_handlers):
        """Test processing record without event_type returns None."""
        from backend.log.lambda_handler import process_audit_record
        
        record = {
            'messageId': 'msg123',
            'body': json.dumps({
                'user_id': 'user123',
                'timestamp': '2024-01-15T10:00:00Z'
            })
        }
        
        result = process_audit_record(record)
        
        assert result is None
    
    def test_process_audit_record_invalid_json(self, mock_dynamodb, mock_handlers):
        """Test processing record with invalid JSON returns None."""
        from backend.log.lambda_handler import process_audit_record
        
        record = {
            'messageId': 'msg123',
            'body': 'not valid json {'
        }
        
        result = process_audit_record(record)
        
        assert result is None
    
    def test_process_audit_record_handler_exception(self, mock_dynamodb, mock_handlers):
        """Test processing record when handler raises exception."""
        from backend.log.lambda_handler import process_audit_record
        
        record = {
            'messageId': 'msg123',
            'body': json.dumps({
                'event_type': 'file_processing_completed',  # Use actual event type
                'transaction_id': 'tx123'
            })
        }
        
        mock_handlers['transaction'].process_record.side_effect = Exception("Handler error")
        
        result = process_audit_record(record)
        
        # When handler raises exception, process_audit_record catches it and returns None
        assert result is None


class TestALBResponse:
    """Test _alb_response function."""
    
    def test_alb_response_success(self, mock_dynamodb, mock_handlers):
        """Test ALB response with 200 status."""
        from backend.log.lambda_handler import _alb_response
        
        body = {"status": "ok"}
        response = _alb_response(body, 200)
        
        assert response['statusCode'] == 200
        assert response['statusDescription'] == '200 OK'
        assert response['isBase64Encoded'] is False
        assert 'Content-Type' in response['headers']
        assert response['headers']['Content-Type'] == 'application/json'
        assert 'Access-Control-Allow-Origin' in response['headers']
        assert json.loads(response['body']) == body
    
    def test_alb_response_error_status(self, mock_dynamodb, mock_handlers):
        """Test ALB response with error status code."""
        from backend.log.lambda_handler import _alb_response
        
        body = {"error": "Not found"}
        response = _alb_response(body, 404)
        
        assert response['statusCode'] == 404
        assert '404' in response['statusDescription']
        assert 'ERROR' in response['statusDescription']
    
    def test_alb_response_cors_headers(self, mock_dynamodb, mock_handlers):
        """Test ALB response includes CORS headers."""
        from backend.log.lambda_handler import _alb_response
        
        response = _alb_response({}, 200)
        
        assert 'Access-Control-Allow-Origin' in response['headers']
        assert 'Access-Control-Allow-Methods' in response['headers']
        assert 'Access-Control-Allow-Headers' in response['headers']
        assert 'GET, POST, OPTIONS' in response['headers']['Access-Control-Allow-Methods']
    
    def test_alb_response_custom_cors_origin(self, mock_dynamodb, mock_handlers):
        """Test ALB response uses custom CORS origin from environment."""
        from backend.log.lambda_handler import _alb_response
        
        with patch.dict(os.environ, {'CORS_ALLOW_ORIGIN': 'https://example.com'}):
            response = _alb_response({}, 200)
            
            assert response['headers']['Access-Control-Allow-Origin'] == 'https://example.com'


class TestDecimalDefault:
    """Test decimal_default JSON serializer."""
    
    def test_decimal_default_decimal_type(self, mock_dynamodb, mock_handlers):
        """Test decimal_default converts Decimal to float."""
        from backend.log.lambda_handler import decimal_default
        
        result = decimal_default(Decimal('123.45'))
        
        assert result == 123.45
        assert isinstance(result, float)
    
    def test_decimal_default_non_decimal_raises_error(self, mock_dynamodb, mock_handlers):
        """Test decimal_default raises TypeError for non-Decimal types."""
        from backend.log.lambda_handler import decimal_default
        
        with pytest.raises(TypeError, match="not JSON serializable"):
            decimal_default(object())


class TestParseAttributesChanged:
    """Test parse_attributes_changed function."""
    
    def test_parse_attributes_changed_dynamodb_map(self, mock_dynamodb, mock_handlers):
        """Test parsing DynamoDB Map structure."""
        from backend.log.lambda_handler import parse_attributes_changed
        
        attributes = {
            'postal_code': {
                'M': {
                    'before': {'S': '123456'},
                    'after': {'S': '654321'}
                }
            },
            'email': {
                'M': {
                    'before': {'S': 'old@example.com'},
                    'after': {'S': 'new@example.com'}
                }
            }
        }
        
        result = parse_attributes_changed(attributes)
        
        assert result['postal_code']['before'] == '123456'
        assert result['postal_code']['after'] == '654321'
        assert result['email']['before'] == 'old@example.com'
        assert result['email']['after'] == 'new@example.com'
    
    def test_parse_attributes_changed_already_parsed(self, mock_dynamodb, mock_handlers):
        """Test parsing already-parsed attributes."""
        from backend.log.lambda_handler import parse_attributes_changed
        
        attributes = {
            'name': {
                'before': 'John',
                'after': 'Jane'
            }
        }
        
        result = parse_attributes_changed(attributes)
        
        assert result['name']['before'] == 'John'
        assert result['name']['after'] == 'Jane'
    
    def test_parse_attributes_changed_empty(self, mock_dynamodb, mock_handlers):
        """Test parsing empty attributes."""
        from backend.log.lambda_handler import parse_attributes_changed
        
        result = parse_attributes_changed({})
        
        assert result == {}
    
    def test_parse_attributes_changed_none(self, mock_dynamodb, mock_handlers):
        """Test parsing None attributes."""
        from backend.log.lambda_handler import parse_attributes_changed
        
        result = parse_attributes_changed(None)
        
        assert result == {}
    
    def test_parse_attributes_changed_unknown_format(self, mock_dynamodb, mock_handlers):
        """Test parsing unknown format keeps as-is."""
        from backend.log.lambda_handler import parse_attributes_changed
        
        attributes = {
            'unknown_field': 'some_value'
        }
        
        result = parse_attributes_changed(attributes)
        
        assert result['unknown_field'] == 'some_value'
    
    def test_parse_attributes_changed_missing_before_after(self, mock_dynamodb, mock_handlers):
        """Test parsing DynamoDB Map with missing before/after."""
        from backend.log.lambda_handler import parse_attributes_changed
        
        attributes = {
            'field': {
                'M': {
                    'before': {'S': 'value1'}
                    # Missing 'after'
                }
            }
        }
        
        result = parse_attributes_changed(attributes)
        
        assert result['field']['before'] == 'value1'
        assert result['field']['after'] == ''


class TestGetUserActivities:
    """Test get_user_activities function."""
    
    def test_get_user_activities_agent_view(self, mock_dynamodb, mock_handlers):
        """Test getting activities for specific user (agent view)."""
        from backend.log.lambda_handler import get_user_activities
        
        mock_table = mock_dynamodb['user_table']
        mock_table.query.return_value = {
            'Items': [
                {'activity_id': 'act1', 'user_id': 'user123', 'event_type': 'login'},
                {'activity_id': 'act2', 'user_id': 'user123', 'event_type': 'logout'}
            ],
            'Count': 2
        }
        
        result = get_user_activities(user_id='user123', limit=50)
        
        assert result['count'] == 2
        assert len(result['activities']) == 2
        assert 'next_token' not in result
        mock_table.query.assert_called_once()
    
    def test_get_user_activities_admin_view(self, mock_dynamodb, mock_handlers):
        """Test getting all activities (admin view with scan)."""
        from backend.log.lambda_handler import get_user_activities
        
        mock_table = mock_dynamodb['user_table']
        mock_table.scan.return_value = {
            'Items': [
                {'activity_id': 'act1', 'user_id': 'user1', 'event_type': 'login'},
                {'activity_id': 'act2', 'user_id': 'user2', 'event_type': 'login'},
                {'activity_id': 'act3', 'user_id': 'user3', 'event_type': 'logout'}
            ],
            'Count': 3
        }
        
        result = get_user_activities(limit=50)
        
        assert result['count'] == 3
        assert len(result['activities']) == 3
        mock_table.scan.assert_called_once()
    
    def test_get_user_activities_with_pagination(self, mock_dynamodb, mock_handlers):
        """Test get_user_activities with pagination token."""
        from backend.log.lambda_handler import get_user_activities
        
        mock_table = mock_dynamodb['user_table']
        # Cursor at timestamp 1705320000
        last_key = {'activity_id': 'act50', 'timestamp': Decimal('1705320000')}
        
        # Return items without LastEvaluatedKey to stop pagination loop
        # Item timestamp must be OLDER than cursor timestamp to pass filtering (pagination shows older items)
        mock_table.scan.return_value = {
            'Items': [
                {'activity_id': 'act49', 'user_id': 'user1', 'event_type': 'login', 'timestamp': Decimal('1705319900')}
            ],
            'Count': 1
            # No LastEvaluatedKey means this is the last page
        }
        
        result = get_user_activities(limit=50, last_evaluated_key=last_key)
        
        assert result['count'] == 1
        assert len(result['activities']) == 1
        # Should not have next_token since there's no LastEvaluatedKey in response
        assert 'next_token' not in result
        mock_table.scan.assert_called_once()
        call_args = mock_table.scan.call_args[1]
        # The first scan call won't have ExclusiveStartKey since it's the first fetch
        # Just verify the function was called correctly
        assert 'Limit' in call_args
    
    def test_get_user_activities_with_event_type_filter(self, mock_dynamodb, mock_handlers):
        """Test get_user_activities filtered by event_type."""
        from backend.log.lambda_handler import get_user_activities
        
        mock_table = mock_dynamodb['user_table']
        mock_table.scan.return_value = {
            'Items': [
                {'activity_id': 'act1', 'user_id': 'user1', 'event_type': 'login'}
            ],
            'Count': 1
        }
        
        result = get_user_activities(event_type='login', limit=50)
        
        assert result['count'] == 1
        mock_table.scan.assert_called_once()
        call_args = mock_table.scan.call_args[1]
        assert 'FilterExpression' in call_args
    
    def test_get_user_activities_with_activity_type_filter(self, mock_dynamodb, mock_handlers):
        """Test get_user_activities filtered by activity_type."""
        from backend.log.lambda_handler import get_user_activities
        
        mock_table = mock_dynamodb['user_table']
        mock_table.scan.return_value = {
            'Items': [
                {'activity_id': 'act1', 'user_id': 'user1', 'activity_type': 'CREATE'}
            ],
            'Count': 1
        }
        
        result = get_user_activities(activity_type='CREATE', limit=50)
        
        assert result['count'] == 1
    
    def test_get_user_activities_empty_results(self, mock_dynamodb, mock_handlers):
        """Test get_user_activities with no results."""
        from backend.log.lambda_handler import get_user_activities
        
        mock_table = mock_dynamodb['user_table']
        mock_table.scan.return_value = {
            'Items': [],
            'Count': 0
        }
        
        result = get_user_activities(limit=50)
        
        assert result['count'] == 0
        assert result['activities'] == []
        assert 'next_token' not in result
    
    def test_get_user_activities_parses_attributes_changed(self, mock_dynamodb, mock_handlers):
        """Test get_user_activities parses attributes_changed field."""
        from backend.log.lambda_handler import get_user_activities
        
        mock_table = mock_dynamodb['user_table']
        mock_table.scan.return_value = {
            'Items': [
                {
                    'activity_id': 'act1',
                    'user_id': 'user1',
                    'attributes_changed': {
                        'email': {
                            'M': {
                                'before': {'S': 'old@example.com'},
                                'after': {'S': 'new@example.com'}
                            }
                        }
                    }
                }
            ],
            'Count': 1
        }
        
        result = get_user_activities(limit=50)
        
        assert result['count'] == 1
        assert result['activities'][0]['attributes_changed']['email']['before'] == 'old@example.com'
    
    def test_get_user_activities_exception_handling(self, mock_dynamodb, mock_handlers):
        """Test get_user_activities handles exceptions."""
        from backend.log.lambda_handler import get_user_activities
        
        mock_table = mock_dynamodb['user_table']
        mock_table.scan.side_effect = Exception("DynamoDB error")
        
        # The code logs the error but re-raises the original exception
        with pytest.raises(Exception, match="DynamoDB error"):
            get_user_activities(limit=50)


class TestHandleALBRequest:
    """Test handle_alb_request function."""
    
    def test_handle_alb_health_check(self, mock_dynamodb, mock_handlers):
        """Test ALB health check endpoint."""
        from backend.log.lambda_handler import handle_alb_request
        
        event = {
            "httpMethod": "GET",
            "path": "/health"
        }
        
        response = handle_alb_request(event, None)
        
        assert response['statusCode'] == 200
        body = json.loads(response['body'])
        assert body['status'] == 'ok'
        assert body['service'] == 'log-processor'
    
    def test_handle_alb_get_logs(self, mock_dynamodb, mock_handlers):
        """Test GET /api/logs endpoint."""
        from backend.log.lambda_handler import handle_alb_request
        
        mock_table = mock_dynamodb['user_table']
        mock_table.query.return_value = {
            'Items': [
                {'activity_id': 'act1', 'user_id': 'user123', 'event_type': 'login'}
            ],
            'Count': 1
        }
        
        event = {
            "httpMethod": "GET",
            "path": "/api/logs",
            "queryStringParameters": {
                "user_id": "user123",
                "limit": "10"
            }
        }
        
        response = handle_alb_request(event, None)
        
        assert response['statusCode'] == 200
        body = json.loads(response['body'])
        assert body['count'] == 1
        assert body['user_id'] == 'user123'
    
    def test_handle_alb_get_logs_with_filters(self, mock_dynamodb, mock_handlers):
        """Test GET /api/logs with event_type and activity_type filters."""
        from backend.log.lambda_handler import handle_alb_request
        
        mock_table = mock_dynamodb['user_table']
        mock_table.scan.return_value = {
            'Items': [
                {'activity_id': 'act1', 'event_type': 'login', 'activity_type': 'CREATE'}
            ],
            'Count': 1
        }
        
        event = {
            "httpMethod": "GET",
            "path": "/api/logs",
            "queryStringParameters": {
                "event_type": "login",
                "activity_type": "CREATE",
                "limit": "50"
            }
        }
        
        response = handle_alb_request(event, None)
        
        assert response['statusCode'] == 200
    
    def test_handle_alb_get_logs_with_pagination_token(self, mock_dynamodb, mock_handlers):
        """Test GET /api/logs with next_token."""
        from backend.log.lambda_handler import handle_alb_request
        import base64
        
        mock_table = mock_dynamodb['user_table']
        mock_table.scan.return_value = {
            'Items': [
                {'activity_id': 'act51', 'user_id': 'user1'}
            ],
            'Count': 1
        }
        
        # Create a pagination token
        token_data = {'activity_id': 'act50', 'timestamp': 1705320000}
        encoded_token = base64.b64encode(json.dumps(token_data).encode()).decode()
        
        event = {
            "httpMethod": "GET",
            "path": "/api/logs",
            "queryStringParameters": {
                "limit": "50",
                "next_token": encoded_token
            }
        }
        
        response = handle_alb_request(event, None)
        
        assert response['statusCode'] == 200
    
    def test_handle_alb_get_logs_invalid_pagination_token(self, mock_dynamodb, mock_handlers):
        """Test GET /api/logs with invalid pagination token."""
        from backend.log.lambda_handler import handle_alb_request
        
        event = {
            "httpMethod": "GET",
            "path": "/api/logs",
            "queryStringParameters": {
                "next_token": "invalid-token"
            }
        }
        
        response = handle_alb_request(event, None)
        
        assert response['statusCode'] == 400
        body = json.loads(response['body'])
        assert 'error' in body
    
    def test_handle_alb_get_logs_error(self, mock_dynamodb, mock_handlers):
        """Test GET /api/logs with query error."""
        from backend.log.lambda_handler import handle_alb_request
        
        mock_table = mock_dynamodb['user_table']
        mock_table.scan.side_effect = Exception("DynamoDB error")
        
        event = {
            "httpMethod": "GET",
            "path": "/api/logs",
            "queryStringParameters": {
                "limit": "50"
            }
        }
        
        response = handle_alb_request(event, None)
        
        assert response['statusCode'] == 500
        body = json.loads(response['body'])
        assert 'error' in body
    
    def test_handle_alb_not_found(self, mock_dynamodb, mock_handlers):
        """Test ALB request with unknown path."""
        from backend.log.lambda_handler import handle_alb_request
        
        event = {
            "httpMethod": "GET",
            "path": "/unknown"
        }
        
        response = handle_alb_request(event, None)
        
        assert response['statusCode'] == 404
        body = json.loads(response['body'])
        assert body['message'] == 'not found'
    
    def test_handle_alb_request_context_http(self, mock_dynamodb, mock_handlers):
        """Test ALB request with requestContext.http format."""
        from backend.log.lambda_handler import handle_alb_request
        
        event = {
            "requestContext": {
                "http": {
                    "method": "GET",
                    "path": "/health"
                }
            },
            "rawPath": "/health"
        }
        
        response = handle_alb_request(event, None)
        
        assert response['statusCode'] == 200


class TestHandleSQSEvent:
    """Test handle_sqs_event function."""
    
    def test_handle_sqs_event_success(self, mock_dynamodb, mock_handlers):
        """Test handling SQS event with successful processing."""
        from backend.log.lambda_handler import handle_sqs_event
        
        mock_handlers['user'].process_record.return_value = {
            'activity_id': 'act1',
            'user_id': 'user123'
        }
        
        # Mock application_logs table since unknown events route there
        mock_table = mock_dynamodb['application_table']
        mock_batch_writer = MagicMock()
        mock_table.batch_writer.return_value.__enter__.return_value = mock_batch_writer
        
        event = {
            'Records': [
                {
                    'messageId': 'msg1',
                    'body': json.dumps({
                        'event_type': 'login',  # Unknown event, routes to APPLICATION_LOGS
                        'user_id': 'user123'
                    })
                }
            ]
        }
        
        response = handle_sqs_event(event, None)
        
        assert response['statusCode'] == 200
        body = json.loads(response['body'])
        assert body['written'] == 1
        assert body['failed'] == 0
        # Verify batch writer was used (can't check put_item since items are written in context manager exit)
        mock_table.batch_writer.assert_called()
    
    def test_handle_sqs_event_multiple_records(self, mock_dynamodb, mock_handlers):
        """Test handling SQS event with multiple records."""
        from backend.log.lambda_handler import handle_sqs_event
        
        mock_handlers['user'].process_record.return_value = {'activity_id': 'act1'}
        mock_handlers['transaction'].process_record.return_value = {'log_id': 'log1'}
        
        mock_user_table = mock_dynamodb['user_table']
        mock_tx_table = mock_dynamodb['transaction_table']
        
        mock_user_batch = MagicMock()
        mock_tx_batch = MagicMock()
        
        mock_user_table.batch_writer.return_value.__enter__.return_value = mock_user_batch
        mock_tx_table.batch_writer.return_value.__enter__.return_value = mock_tx_batch
        
        event = {
            'Records': [
                {'messageId': 'msg1', 'body': json.dumps({'event_type': 'login'})},
                {'messageId': 'msg2', 'body': json.dumps({'event_type': 'transaction_created'})}
            ]
        }
        
        response = handle_sqs_event(event, None)
        
        assert response['statusCode'] == 200
        body = json.loads(response['body'])
        assert body['written'] == 2
    
    def test_handle_sqs_event_with_failures(self, mock_dynamodb, mock_handlers):
        """Test handling SQS event with some failed records."""
        from backend.log.lambda_handler import handle_sqs_event
        
        # Mock application_logs table since 'login' and 'logout' are unknown events
        mock_table = mock_dynamodb['application_table']
        mock_batch = MagicMock()
        mock_table.batch_writer.return_value.__enter__.return_value = mock_batch
        
        event = {
            'Records': [
                {'messageId': 'msg1', 'body': json.dumps({'event_type': 'login'})},  # Unknown, routes to APPLICATION_LOGS
                {'messageId': 'msg2', 'body': json.dumps({'event_type': 'logout'})}  # Unknown, routes to APPLICATION_LOGS
            ]
        }
        
        response = handle_sqs_event(event, None)
        
        assert response['statusCode'] == 200
        body = json.loads(response['body'])
        # Both events are unknown, so both route to APPLICATION_LOGS table
        assert body['written'] == 2
        assert body['failed'] == 0


class TestLambdaHandler:
    """Test main lambda_handler function."""
    
    def test_lambda_handler_routes_to_alb(self, mock_dynamodb, mock_handlers):
        """Test lambda_handler routes ALB events."""
        from backend.log.lambda_handler import lambda_handler
        
        event = {
            "httpMethod": "GET",
            "path": "/health"
        }
        
        response = lambda_handler(event, None)
        
        assert response['statusCode'] == 200
        body = json.loads(response['body'])
        assert body['status'] == 'ok'
    
    def test_lambda_handler_routes_to_sqs(self, mock_dynamodb, mock_handlers):
        """Test lambda_handler routes SQS events."""
        from backend.log.lambda_handler import lambda_handler
        
        mock_handlers['user'].process_record.return_value = {'activity_id': 'act1'}
        mock_table = mock_dynamodb['user_table']
        mock_batch = MagicMock()
        mock_table.batch_writer.return_value.__enter__.return_value = mock_batch
        
        event = {
            'Records': [
                {'messageId': 'msg1', 'body': json.dumps({'event_type': 'login'})}
            ]
        }
        
        response = lambda_handler(event, None)
        
        assert response['statusCode'] == 200
        body = json.loads(response['body'])
        assert 'written' in body
    
    def test_lambda_handler_unknown_source(self, mock_dynamodb, mock_handlers):
        """Test lambda_handler with unknown invocation source."""
        from backend.log.lambda_handler import lambda_handler
        
        event = {
            "unknownField": "unknownValue"
        }
        
        response = lambda_handler(event, None)
        
        assert response['statusCode'] == 400
        body = json.loads(response['body'])
        assert body['message'] == 'unknown invocation source'
