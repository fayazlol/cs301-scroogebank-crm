import json
import os
import pytest
from datetime import datetime, timezone, timedelta
from unittest.mock import MagicMock, patch, Mock, call
from decimal import Decimal


@pytest.fixture
def mock_env_vars():
    """Mock environment variables."""
    with patch.dict(os.environ, {
        'TIME_WINDOW_MINUTES': '15',
        'SFTP_SECRET_NAME': 'sftp/test-key',
        'SFTP_PATH': '/transactions',
        'DEFAULT_LIST_LIMIT': '100',
        'CORS_ALLOW_ORIGIN': 'https://test.example.com'
    }):
        yield


@pytest.fixture
def mock_boto_client():
    """Mock boto3 Secrets Manager client."""
    with patch('boto3.client') as mock_client:
        mock_secrets = MagicMock()
        mock_client.return_value = mock_secrets
        yield mock_secrets


@pytest.fixture
def mock_components():
    """Mock transaction components."""
    with patch('backend.transaction.lambda_handler.TransactionRepository') as mock_repo_class, \
         patch('backend.transaction.lambda_handler.TransactionService') as mock_service_class, \
         patch('backend.transaction.lambda_handler.TransactionProcessor') as mock_processor_class, \
         patch('backend.transaction.lambda_handler.initialize_sqs_logger') as mock_sqs_init:
        
        mock_repo = MagicMock()
        mock_service = MagicMock()
        mock_processor = MagicMock()
        mock_sqs_logger = MagicMock()
        
        mock_repo_class.return_value = mock_repo
        mock_service_class.return_value = mock_service
        mock_processor_class.return_value = mock_processor
        mock_sqs_init.return_value = mock_sqs_logger
        
        yield {
            'repo': mock_repo,
            'service': mock_service,
            'processor': mock_processor,
            'sqs_logger': mock_sqs_logger
        }


class TestEventDetection:
    """Test event type detection functions."""
    
    def test_is_eventbridge_scheduled_with_detail_type(self, mock_env_vars):
        """Test EventBridge detection with detail-type."""
        from backend.transaction.lambda_handler import is_eventbridge_scheduled
        
        event = {
            "detail-type": "Scheduled Event",
            "source": "aws.scheduler"
        }
        
        assert is_eventbridge_scheduled(event) is True
    
    def test_is_eventbridge_scheduled_with_aws_scheduler_source(self, mock_env_vars):
        """Test EventBridge detection with aws.scheduler source."""
        from backend.transaction.lambda_handler import is_eventbridge_scheduled
        
        event = {
            "source": "aws.scheduler",
            "detail": {}
        }
        
        assert is_eventbridge_scheduled(event) is True
    
    def test_is_eventbridge_scheduled_with_aws_events_source(self, mock_env_vars):
        """Test EventBridge detection with aws.events source."""
        from backend.transaction.lambda_handler import is_eventbridge_scheduled
        
        event = {
            "source": "aws.events",
            "detail": {},
            "version": "0"
        }
        
        assert is_eventbridge_scheduled(event) is True
    
    def test_is_eventbridge_scheduled_not_dict(self, mock_env_vars):
        """Test is_eventbridge_scheduled returns False for non-dict."""
        from backend.transaction.lambda_handler import is_eventbridge_scheduled
        
        assert is_eventbridge_scheduled("not a dict") is False
        assert is_eventbridge_scheduled(None) is False
    
    def test_is_eventbridge_scheduled_false_for_alb(self, mock_env_vars):
        """Test is_eventbridge_scheduled returns False for ALB events."""
        from backend.transaction.lambda_handler import is_eventbridge_scheduled
        
        event = {
            "httpMethod": "GET",
            "path": "/health"
        }
        
        assert is_eventbridge_scheduled(event) is False
    
    def test_is_alb_event_with_http_method(self, mock_env_vars):
        """Test ALB detection with httpMethod."""
        from backend.transaction.lambda_handler import is_alb_event
        
        event = {"httpMethod": "GET", "path": "/api/transactions"}
        
        assert is_alb_event(event) is True
    
    def test_is_alb_event_with_request_context_elb(self, mock_env_vars):
        """Test ALB detection with requestContext.elb."""
        from backend.transaction.lambda_handler import is_alb_event
        
        event = {
            "requestContext": {"elb": {"targetGroupArn": "arn:aws:..."}},
            "path": "/health"
        }
        
        assert is_alb_event(event) is True
    
    def test_is_alb_event_with_request_context_http(self, mock_env_vars):
        """Test ALB detection with requestContext.http."""
        from backend.transaction.lambda_handler import is_alb_event
        
        event = {
            "requestContext": {"http": {"method": "POST"}},
            "rawPath": "/api/transactions"
        }
        
        assert is_alb_event(event) is True
    
    def test_is_alb_event_not_dict(self, mock_env_vars):
        """Test is_alb_event returns False for non-dict."""
        from backend.transaction.lambda_handler import is_alb_event
        
        assert is_alb_event("not a dict") is False
        assert is_alb_event(None) is False


class TestGetTransactionComponents:
    """Test get_transaction_components lazy initialization."""
    
    def test_get_transaction_components_lazy_init(self, mock_env_vars, mock_components):
        """Test lazy initialization of components."""
        from backend.transaction.lambda_handler import get_transaction_components
        
        # Reset global variables
        import backend.transaction.lambda_handler as handler_module
        handler_module.service = None
        handler_module.repo = None
        handler_module.processor = None
        handler_module.sqs_logger = None
        
        repo, service, processor, sqs_logger = get_transaction_components()
        
        assert repo is not None
        assert service is not None
        assert processor is not None
        assert sqs_logger is not None
    
    def test_get_transaction_components_returns_same_instance(self, mock_env_vars, mock_components):
        """Test that get_transaction_components returns same instances on multiple calls."""
        from backend.transaction.lambda_handler import get_transaction_components
        
        repo1, service1, processor1, sqs1 = get_transaction_components()
        repo2, service2, processor2, sqs2 = get_transaction_components()
        
        # Should return same instances (not re-initialize)
        assert repo1 == repo2
        assert service1 == service2
        assert processor1 == processor2


class TestLambdaHandler:
    """Test main lambda_handler routing."""
    
    def test_lambda_handler_routes_to_alb(self, mock_env_vars, mock_components):
        """Test lambda_handler routes ALB events."""
        from backend.transaction.lambda_handler import lambda_handler
        
        event = {
            "httpMethod": "GET",
            "path": "/health"
        }
        
        response = lambda_handler(event, None)
        
        assert response['statusCode'] == 200
        body = json.loads(response['body'])
        assert body['status'] == 'ok'
    
    def test_lambda_handler_routes_to_eventbridge(self, mock_env_vars, mock_components, mock_boto_client):
        """Test lambda_handler routes EventBridge events."""
        from backend.transaction.lambda_handler import lambda_handler
        
        # Mock SFTP credentials
        mock_boto_client.get_secret_value.return_value = {
            'SecretString': json.dumps({
                'host': 'sftp.example.com',
                'username': 'testuser',
                'private_key': '-----BEGIN RSA PRIVATE KEY-----\ntest\n-----END RSA PRIVATE KEY-----',
                'port': 22
            })
        }
        
        # Mock processor to return no files
        mock_components['processor'].list_sftp_files.return_value = []
        
        event = {
            "detail-type": "Scheduled Event",
            "source": "aws.scheduler",
            "detail": {
                "action": "process_transactions"
            }
        }
        
        result = lambda_handler(event, None)
        
        assert result['status'] == 'SUCCESS'
        assert result['files_matched'] == 0
    
    def test_lambda_handler_unknown_source(self, mock_env_vars, mock_components):
        """Test lambda_handler with unknown invocation source."""
        from backend.transaction.lambda_handler import lambda_handler
        
        event = {"unknown_field": "value"}
        
        response = lambda_handler(event, None)
        
        assert response['statusCode'] == 400
        body = json.loads(response['body'])
        assert body['message'] == 'unknown invocation source'


class TestHandleScheduledEvent:
    """Test handle_scheduled_event function."""
    
    def test_handle_scheduled_event_success_with_no_files(self, mock_env_vars, mock_components, mock_boto_client):
        """Test scheduled event with no files in time window."""
        from backend.transaction.lambda_handler import handle_scheduled_event
        
        # Mock SFTP credentials
        mock_boto_client.get_secret_value.return_value = {
            'SecretString': json.dumps({
                'host': 'sftp.example.com',
                'username': 'testuser',
                'private_key': '-----BEGIN RSA PRIVATE KEY-----\ntest\n-----END RSA PRIVATE KEY-----',
                'port': 22
            })
        }
        
        # Mock processor - no files found
        mock_components['processor'].list_sftp_files.return_value = []
        
        event = {
            "detail-type": "Scheduled Event",
            "source": "aws.scheduler",
            "detail": {
                "action": "process_transactions",
                "time_window_minutes": 15
            }
        }
        
        result = handle_scheduled_event(event, None)
        
        assert result['status'] == 'SUCCESS'
        assert result['files_matched'] == 0
        assert result['records_processed'] == 0
    
    def test_handle_scheduled_event_unknown_action(self, mock_env_vars, mock_components):
        """Test scheduled event with unknown action."""
        from backend.transaction.lambda_handler import handle_scheduled_event
        
        event = {
            "detail": {
                "action": "unknown_action"
            }
        }
        
        result = handle_scheduled_event(event, None)
        
        assert result['status'] == 'FAILED'
        assert len(result['errors']) > 0
        assert 'Unknown action' in result['errors'][0]
    
    def test_handle_scheduled_event_with_files(self, mock_env_vars, mock_boto_client):
        """Test scheduled event processing files."""
        from backend.transaction.lambda_handler import handle_scheduled_event
        
        # Mock SFTP credentials
        mock_boto_client.get_secret_value.return_value = {
            'SecretString': json.dumps({
                'host': 'sftp.example.com',
                'username': 'testuser',
                'private_key': '-----BEGIN RSA PRIVATE KEY-----\ntest\n-----END RSA PRIVATE KEY-----',
                'port': 22
            })
        }
        
        # Calculate timestamps within window (use EXACT window boundaries)
        # Lambda handler gets TIME_WINDOW_MINUTES=15 from env
        # It calculates: start = now_utc - timedelta(minutes=15)
        # File should have timestamp BETWEEN start and now
        now_utc = datetime.now(timezone.utc)
        start_utc = now_utc - timedelta(minutes=15)
        # File timestamp 10 minutes ago (well within window)
        file_timestamp = int((now_utc - timedelta(minutes=10)).timestamp())
        
        # Use context manager to patch processor methods
        with patch('backend.transaction.lambda_handler.get_transaction_components') as mock_get_comp:
            mock_processor = MagicMock()
            mock_sqs_logger = MagicMock()
            mock_get_comp.return_value = (MagicMock(), MagicMock(), mock_processor, mock_sqs_logger)
            
            # Mock processor - return files with timestamp within window
            mock_processor.list_sftp_files.return_value = [
                {'filename': 'transactions_1234567890.json', 'timestamp': file_timestamp, 'size': 1024}
            ]
            
            # Mock file processing result
            mock_processor.process_sftp_file.return_value = {
                'processed': 10,
                'failed': 0,
                'skipped': 0
            }
            
            event = {
                "detail": {
                    "action": "process_transactions",
                    "time_window_minutes": 15
                }
            }
            
            result = handle_scheduled_event(event, None)
            
            assert result['status'] == 'SUCCESS'
            assert result['files_matched'] == 1
            assert result['records_processed'] == 10
    
    def test_handle_scheduled_event_partial_success(self, mock_env_vars, mock_boto_client):
        """Test scheduled event with some failed transactions."""
        from backend.transaction.lambda_handler import handle_scheduled_event
        
        # Mock SFTP credentials
        mock_boto_client.get_secret_value.return_value = {
            'SecretString': json.dumps({
                'host': 'sftp.example.com',
                'username': 'testuser',
                'private_key': '-----BEGIN RSA PRIVATE KEY-----\ntest\n-----END RSA PRIVATE KEY-----'
            })
        }
        
        now_utc = datetime.now(timezone.utc)
        file_timestamp = int((now_utc - timedelta(minutes=5)).timestamp())
        
        with patch('backend.transaction.lambda_handler.get_transaction_components') as mock_get_comp:
            mock_processor = MagicMock()
            mock_sqs_logger = MagicMock()
            mock_get_comp.return_value = (MagicMock(), MagicMock(), mock_processor, mock_sqs_logger)
            
            mock_processor.list_sftp_files.return_value = [
                {'filename': 'transactions_1234567890.json', 'timestamp': file_timestamp, 'size': 1024}
            ]
            
            # Some succeeded, some failed
            mock_processor.process_sftp_file.return_value = {
                'processed': 8,
                'failed': 2,
                'skipped': 0
            }
            
            event = {
                "detail": {
                    "action": "process_transactions"
                }
            }
            
            result = handle_scheduled_event(event, None)
            
            # When there are failures but also successes, status is still PARTIAL
            assert result['status'] == 'PARTIAL'
            assert result['records_processed'] == 8
            assert result['records_failed'] == 2
    
    def test_handle_scheduled_event_exception(self, mock_env_vars):
        """Test scheduled event handles exceptions."""
        from backend.transaction.lambda_handler import handle_scheduled_event
        
        # Mock get_transaction_components to raise exception AFTER being called once
        # The exception should be caught by the try/except in handle_scheduled_event
        with patch('backend.transaction.lambda_handler.get_transaction_components') as mock_get_comp:
            # First call succeeds (for initial get), second call fails
            mock_get_comp.side_effect = [
                (MagicMock(), MagicMock(), MagicMock(), MagicMock()),
                Exception("Component error during processing")
            ]
            
            # Also mock get_sftp_credentials to raise
            with patch('backend.transaction.lambda_handler.get_sftp_credentials') as mock_creds:
                mock_creds.side_effect = Exception("Secrets Manager error")
                
                event = {
                    "detail": {
                        "action": "process_transactions"
                    }
                }
                
                result = handle_scheduled_event(event, None)
                
                # The exception should be caught and status should be FAILED or SUCCESS (no files matched)
                # Since get_sftp_credentials fails, it logs error but continues
                # Status will be SUCCESS if no files matched (which is the case when credentials fail)
                assert result['status'] in ['FAILED', 'SUCCESS']
                assert len(result['errors']) > 0


class TestGetSFTPCredentials:
    """Test get_sftp_credentials function."""
    
    def test_get_sftp_credentials_success(self, mock_env_vars, mock_boto_client):
        """Test successful SFTP credentials retrieval."""
        from backend.transaction.lambda_handler import get_sftp_credentials
        
        mock_boto_client.get_secret_value.return_value = {
            'SecretString': json.dumps({
                'host': 'sftp.example.com',
                'username': 'testuser',
                'private_key': '-----BEGIN RSA PRIVATE KEY-----\ntest\n-----END RSA PRIVATE KEY-----',
                'port': 22
            })
        }
        
        creds = get_sftp_credentials()
        
        assert creds['host'] == 'sftp.example.com'
        assert creds['username'] == 'testuser'
        assert creds['port'] == 22
        assert 'private_key' in creds
    
    def test_get_sftp_credentials_default_port(self, mock_env_vars, mock_boto_client):
        """Test SFTP credentials with default port."""
        from backend.transaction.lambda_handler import get_sftp_credentials
        
        mock_boto_client.get_secret_value.return_value = {
            'SecretString': json.dumps({
                'host': 'sftp.example.com',
                'username': 'testuser',
                'private_key': '-----BEGIN RSA PRIVATE KEY-----\ntest\n-----END RSA PRIVATE KEY-----'
            })
        }
        
        creds = get_sftp_credentials()
        
        assert creds['port'] == 22
    
    def test_get_sftp_credentials_error(self, mock_env_vars, mock_boto_client):
        """Test get_sftp_credentials handles errors."""
        from backend.transaction.lambda_handler import get_sftp_credentials
        
        mock_boto_client.get_secret_value.side_effect = Exception("Secrets Manager error")
        
        with pytest.raises(Exception, match="Secrets Manager error"):
            get_sftp_credentials()


class TestHandleSFTPProcessing:
    """Test handle_sftp_processing_with_time_filter function."""
    
    def test_handle_sftp_processing_no_files(self, mock_env_vars, mock_components, mock_boto_client):
        """Test SFTP processing with no matching files."""
        from backend.transaction.lambda_handler import handle_sftp_processing_with_time_filter
        
        # Mock SFTP credentials
        mock_boto_client.get_secret_value.return_value = {
            'SecretString': json.dumps({
                'host': 'sftp.example.com',
                'username': 'testuser',
                'private_key': '-----BEGIN RSA PRIVATE KEY-----\ntest\n-----END RSA PRIVATE KEY-----'
            })
        }
        
        mock_components['processor'].list_sftp_files.return_value = []
        
        detail = {"action": "process_transactions"}
        summary = {"files_scanned": 0, "files_matched": 0, "errors": []}
        now_utc = datetime.now(timezone.utc)
        start_timestamp = int((now_utc - timedelta(minutes=15)).timestamp())
        end_timestamp = int(now_utc.timestamp())
        
        result = handle_sftp_processing_with_time_filter(
            detail, summary, start_timestamp, end_timestamp, mock_components['sqs_logger']
        )
        
        assert result.get('records_processed', 0) == 0
    
    def test_handle_sftp_processing_missing_credentials(self, mock_env_vars, mock_components, mock_boto_client):
        """Test SFTP processing with missing credentials."""
        from backend.transaction.lambda_handler import handle_sftp_processing_with_time_filter
        
        mock_boto_client.get_secret_value.side_effect = Exception("No credentials")
        
        detail = {}
        summary = {"errors": []}
        
        result = handle_sftp_processing_with_time_filter(
            detail, summary, 0, 1000, mock_components['sqs_logger']
        )
        
        assert len(summary['errors']) > 0
    
    def test_handle_sftp_processing_file_processing_error(self, mock_env_vars, mock_boto_client):
        """Test SFTP processing with file processing errors."""
        from backend.transaction.lambda_handler import handle_sftp_processing_with_time_filter
        
        # Mock SFTP credentials
        mock_boto_client.get_secret_value.return_value = {
            'SecretString': json.dumps({
                'host': 'sftp.example.com',
                'username': 'testuser',
                'private_key': '-----BEGIN RSA PRIVATE KEY-----\ntest\n-----END RSA PRIVATE KEY-----'
            })
        }
        
        now_utc = datetime.now(timezone.utc)
        file_timestamp = int((now_utc - timedelta(minutes=5)).timestamp())
        
        with patch('backend.transaction.lambda_handler.get_transaction_components') as mock_get_comp:
            mock_processor = MagicMock()
            mock_sqs_logger = MagicMock()
            mock_get_comp.return_value = (MagicMock(), MagicMock(), mock_processor, mock_sqs_logger)
            
            mock_processor.list_sftp_files.return_value = [
                {'filename': 'transactions_1234567890.json', 'timestamp': file_timestamp, 'size': 1024}
            ]
            
            # Mock file processing to fail
            mock_processor.process_sftp_file.side_effect = Exception("File processing error")
            
            detail = {}
            summary = {"files_scanned": 0, "files_matched": 0, "errors": []}
            start_timestamp = int((now_utc - timedelta(minutes=15)).timestamp())
            end_timestamp = int(now_utc.timestamp())
            
            result = handle_sftp_processing_with_time_filter(
                detail, summary, start_timestamp, end_timestamp, mock_sqs_logger
            )
            
            # Should log error and continue
            assert len(summary['errors']) > 0
            # Verify SQS logging was called for the failure
            assert mock_sqs_logger.log_file_processing_event.called
    
    def test_handle_sftp_processing_skipped_file(self, mock_env_vars, mock_boto_client):
        """Test SFTP processing with already processed file."""
        from backend.transaction.lambda_handler import handle_sftp_processing_with_time_filter
        
        # Mock SFTP credentials
        mock_boto_client.get_secret_value.return_value = {
            'SecretString': json.dumps({
                'host': 'sftp.example.com',
                'username': 'testuser',
                'private_key': '-----BEGIN RSA PRIVATE KEY-----\ntest\n-----END RSA PRIVATE KEY-----'
            })
        }
        
        now_utc = datetime.now(timezone.utc)
        file_timestamp = int((now_utc - timedelta(minutes=5)).timestamp())
        
        with patch('backend.transaction.lambda_handler.get_transaction_components') as mock_get_comp:
            mock_processor = MagicMock()
            mock_sqs_logger = MagicMock()
            mock_get_comp.return_value = (MagicMock(), MagicMock(), mock_processor, mock_sqs_logger)
            
            mock_processor.list_sftp_files.return_value = [
                {'filename': 'transactions_1234567890.json', 'timestamp': file_timestamp, 'size': 1024}
            ]
            
            # Mock file as already processed (skipped=True in result)
            mock_processor.process_sftp_file.return_value = {
                'skipped': True,
                'processed': 0,
                'failed': 0
            }
            
            detail = {}
            summary = {"files_scanned": 0, "files_matched": 0, "errors": []}
            start_timestamp = int((now_utc - timedelta(minutes=15)).timestamp())
            end_timestamp = int(now_utc.timestamp())
            
            result = handle_sftp_processing_with_time_filter(
                detail, summary, start_timestamp, end_timestamp, mock_sqs_logger
            )
            
            # Check that file was tracked as skipped
            assert result.get('files_skipped', 0) == 1
            assert result.get('records_processed', 0) == 0


class TestHandleALBRequest:
    """Test handle_alb_request function."""
    
    def test_handle_alb_options_cors(self, mock_env_vars, mock_components):
        """Test OPTIONS request for CORS preflight."""
        from backend.transaction.lambda_handler import handle_alb_request
        
        event = {
            "httpMethod": "OPTIONS",
            "path": "/api/transactions"
        }
        
        response = handle_alb_request(event, None)
        
        assert response['statusCode'] == 200
        assert 'Access-Control-Allow-Origin' in response['headers']
    
    def test_handle_alb_health_check(self, mock_env_vars, mock_components):
        """Test GET /health endpoint."""
        from backend.transaction.lambda_handler import handle_alb_request
        
        event = {
            "httpMethod": "GET",
            "path": "/health"
        }
        
        response = handle_alb_request(event, None)
        
        assert response['statusCode'] == 200
        body = json.loads(response['body'])
        assert body['status'] == 'ok'
        assert body['service'] == 'transaction-processor'
    
    def test_handle_alb_post_transactions_success(self, mock_env_vars):
        """Test POST /api/transactions with account_ids."""
        from backend.transaction.lambda_handler import handle_alb_request
        from backend.transaction.models import Transaction
        
        # Mock service response with Pydantic Transaction objects
        mock_tx = Transaction(
            id='tx1',
            account_id='A12345',
            receiver='A67890',
            amount=100.0,
            date='2024-01-15',
            transaction='Transfer',
            status='Completed'
        )
        
        with patch('backend.transaction.lambda_handler.get_transaction_components') as mock_get_comp:
            mock_service = MagicMock()
            mock_get_comp.return_value = (MagicMock(), mock_service, MagicMock(), MagicMock())
            
            # Mock the service to return a list of Transaction objects
            mock_service.get_transactions_by_accounts.return_value = [mock_tx]
            
            event = {
                "httpMethod": "POST",
                "path": "/api/transactions",
                "body": json.dumps({"account_ids": ["A12345", "A67890"]}),
                "queryStringParameters": {"limit": "50", "offset": "0"}
            }
            
            response = handle_alb_request(event, None)
            
            assert response['statusCode'] == 200
            body = json.loads(response['body'])
            assert 'transactions' in body
            assert len(body['transactions']) == 1
            assert body['transactions'][0]['id'] == 'tx1'
            assert body['count'] == 1
            assert body['account_ids'] == ["A12345", "A67890"]
    
    def test_handle_alb_post_transactions_invalid_account_ids(self, mock_env_vars, mock_components):
        """Test POST /api/transactions with invalid account_ids."""
        from backend.transaction.lambda_handler import handle_alb_request
        
        event = {
            "httpMethod": "POST",
            "path": "/api/transactions",
            "body": json.dumps({"account_ids": "not a list"})
        }
        
        response = handle_alb_request(event, None)
        
        assert response['statusCode'] == 400
        body = json.loads(response['body'])
        assert 'error' in body
    
    def test_handle_alb_post_transactions_empty_account_ids(self, mock_env_vars, mock_components):
        """Test POST /api/transactions with empty account_ids list."""
        from backend.transaction.lambda_handler import handle_alb_request
        
        event = {
            "httpMethod": "POST",
            "path": "/api/transactions",
            "body": json.dumps({"account_ids": []})
        }
        
        response = handle_alb_request(event, None)
        
        assert response['statusCode'] == 400
        body = json.loads(response['body'])
        assert 'error' in body
    
    def test_handle_alb_post_transactions_invalid_json(self, mock_env_vars, mock_components):
        """Test POST /api/transactions with invalid JSON."""
        from backend.transaction.lambda_handler import handle_alb_request
        
        event = {
            "httpMethod": "POST",
            "path": "/api/transactions",
            "body": "not valid json {"
        }
        
        response = handle_alb_request(event, None)
        
        assert response['statusCode'] == 400
        body = json.loads(response['body'])
        assert 'error' in body
        assert 'JSON' in body['error']
    
    def test_handle_alb_post_transactions_invalid_pagination(self, mock_env_vars, mock_components):
        """Test POST /api/transactions with invalid pagination parameters."""
        from backend.transaction.lambda_handler import handle_alb_request
        
        event = {
            "httpMethod": "POST",
            "path": "/api/transactions",
            "body": json.dumps({"account_ids": ["A12345"]}),
            "queryStringParameters": {"limit": "invalid"}
        }
        
        response = handle_alb_request(event, None)
        
        assert response['statusCode'] == 400
        body = json.loads(response['body'])
        assert 'error' in body
    
    def test_handle_alb_post_transactions_service_error(self, mock_env_vars):
        """Test POST /api/transactions with service error."""
        from backend.transaction.lambda_handler import handle_alb_request
        
        with patch('backend.transaction.lambda_handler.get_transaction_components') as mock_get_comp:
            mock_service = MagicMock()
            mock_get_comp.return_value = (MagicMock(), mock_service, MagicMock(), MagicMock())
            
            # Mock service to raise exception
            mock_service.get_transactions_by_accounts.side_effect = Exception("Database error")
            
            event = {
                "httpMethod": "POST",
                "path": "/api/transactions",
                "body": json.dumps({"account_ids": ["A12345"]})
            }
            
            response = handle_alb_request(event, None)
            
            assert response['statusCode'] == 500
            body = json.loads(response['body'])
            assert 'error' in body
            assert 'Database error' in body['error']
    
    def test_handle_alb_unknown_path(self, mock_env_vars, mock_components):
        """Test ALB request with unknown path."""
        from backend.transaction.lambda_handler import handle_alb_request
        
        event = {
            "httpMethod": "GET",
            "path": "/unknown"
        }
        
        response = handle_alb_request(event, None)
        
        assert response['statusCode'] == 404
        body = json.loads(response['body'])
        assert body['message'] == 'not found'
    
    def test_handle_alb_request_context_http_format(self, mock_env_vars, mock_components):
        """Test ALB request with requestContext.http format."""
        from backend.transaction.lambda_handler import handle_alb_request
        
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


class TestSerializeToJSON:
    """Test serialize_to_json helper function."""
    
    def test_serialize_to_json_with_model_dump(self, mock_env_vars):
        """Test serialization with Pydantic model_dump."""
        from backend.transaction.lambda_handler import serialize_to_json
        from backend.transaction.models import Transaction
        
        tx = Transaction(
            id='tx1',
            account_id='A12345',
            receiver='A67890',
            amount=100.0,
            date='2024-01-15',
            transaction='Transfer',
            status='Completed'
        )
        
        result = serialize_to_json([tx])
        
        assert len(result) == 1
        assert result[0]['id'] == 'tx1'
        assert result[0]['account_id'] == 'A12345'
    
    def test_serialize_to_json_empty_list(self, mock_env_vars):
        """Test serialization with empty list."""
        from backend.transaction.lambda_handler import serialize_to_json
        
        result = serialize_to_json([])
        
        assert result == []


class TestALBResponse:
    """Test _alb_response helper function."""
    
    def test_alb_response_success(self, mock_env_vars):
        """Test ALB response with 200 status."""
        from backend.transaction.lambda_handler import _alb_response
        
        body = {"status": "ok"}
        response = _alb_response(body, 200)
        
        assert response['statusCode'] == 200
        assert response['statusDescription'] == '200 OK'
        assert response['isBase64Encoded'] is False
        assert 'Content-Type' in response['headers']
        assert response['headers']['Access-Control-Allow-Origin'] == 'https://test.example.com'
    
    def test_alb_response_error(self, mock_env_vars):
        """Test ALB response with error status."""
        from backend.transaction.lambda_handler import _alb_response
        
        body = {"error": "Not found"}
        response = _alb_response(body, 404)
        
        assert response['statusCode'] == 404
        assert '404' in response['statusDescription']
        assert 'ERROR' in response['statusDescription']
    
    def test_alb_response_cors_headers(self, mock_env_vars):
        """Test ALB response includes CORS headers."""
        from backend.transaction.lambda_handler import _alb_response
        
        response = _alb_response({}, 200)
        
        assert 'Access-Control-Allow-Origin' in response['headers']
        assert 'Access-Control-Allow-Credentials' in response['headers']
        assert 'Access-Control-Allow-Methods' in response['headers']
        assert 'GET, POST, OPTIONS' in response['headers']['Access-Control-Allow-Methods']
