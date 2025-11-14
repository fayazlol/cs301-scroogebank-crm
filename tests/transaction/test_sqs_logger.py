"""Tests for backend/transaction/sqs_logger.py"""
import pytest
import json
from unittest.mock import Mock, patch, MagicMock
from botocore.exceptions import ClientError
from backend.transaction.sqs_logger import SQSLogger, initialize_sqs_logger


class TestSQSLoggerInit:
    """Test SQSLogger initialization."""
    
    def test_init_without_queue_url(self):
        """Test initialization when queue_url is not configured (lines 34-36)."""
        with patch.dict('os.environ', {}, clear=True):
            logger = SQSLogger()
            
            assert logger.enabled is False
            assert logger.queue_url is None
    
    def test_init_with_queue_url_success(self):
        """Test successful initialization with queue_url (lines 39-45)."""
        with patch.dict('os.environ', {'SQS_LOG_QUEUE_URL': 'https://sqs.test.com/queue'}):
            with patch('boto3.client') as mock_boto:
                logger = SQSLogger()
                
                assert logger.enabled is True
                assert logger.queue_url == 'https://sqs.test.com/queue'
                mock_boto.assert_called_once_with('sqs', region_name='ap-southeast-1')
    
    def test_init_with_dlq_url(self):
        """Test initialization with DLQ configured (lines 43-44)."""
        with patch.dict('os.environ', {
            'SQS_LOG_QUEUE_URL': 'https://sqs.test.com/queue',
            'SQS_LOG_DLQ_URL': 'https://sqs.test.com/dlq'
        }):
            with patch('boto3.client'):
                logger = SQSLogger()
                
                assert logger.dlq_url == 'https://sqs.test.com/dlq'
    
    def test_init_boto3_client_failure(self):
        """Test initialization when boto3 client creation fails (lines 45-46)."""
        with patch.dict('os.environ', {'SQS_LOG_QUEUE_URL': 'https://sqs.test.com/queue'}):
            with patch('boto3.client', side_effect=Exception("Boto3 error")):
                logger = SQSLogger()
                
                assert logger.enabled is False


class TestSQSLoggerLogEvent:
    """Test log_file_processing_event method."""
    
    def test_log_event_when_disabled(self):
        """Test that logging returns False when disabled (line 77)."""
        with patch.dict('os.environ', {}, clear=True):
            logger = SQSLogger()
            
            result = logger.log_file_processing_event(
                event_type='test_event',
                filename='test.csv'
            )
            
            assert result is False
    
    @patch('boto3.client')
    def test_log_event_success(self, mock_boto_client):
        """Test successful event logging."""
        with patch.dict('os.environ', {'SQS_LOG_QUEUE_URL': 'https://sqs.test.com/queue'}):
            mock_sqs = MagicMock()
            mock_sqs.send_message.return_value = {'MessageId': 'msg-123'}
            mock_boto_client.return_value = mock_sqs
            
            logger = SQSLogger()
            
            result = logger.log_file_processing_event(
                event_type='file_processed',
                filename='data.csv',
                records_processed=100,
                records_failed=5,
                message='Processing completed',
                metadata={'batch_id': '123'},
                level='INFO'
            )
            
            assert result is True
            mock_sqs.send_message.assert_called_once()
            call_args = mock_sqs.send_message.call_args
            
            # Verify message body
            body = json.loads(call_args[1]['MessageBody'])
            assert body['event_type'] == 'file_processed'
            assert body['filename'] == 'data.csv'
            assert body['records_processed'] == 100
            assert body['records_failed'] == 5
            assert body['message'] == 'Processing completed'
            assert body['level'] == 'INFO'


class TestSQSLoggerSendToSQS:
    """Test _send_to_sqs method."""
    
    @patch('boto3.client')
    def test_send_to_sqs_client_error(self, mock_boto_client):
        """Test ClientError handling in _send_to_sqs (lines 126-132)."""
        with patch.dict('os.environ', {'SQS_LOG_QUEUE_URL': 'https://sqs.test.com/queue'}):
            mock_sqs = MagicMock()
            error_response = {'Error': {'Code': 'InvalidMessageContents'}}
            mock_sqs.send_message.side_effect = ClientError(error_response, 'SendMessage')
            mock_boto_client.return_value = mock_sqs
            
            logger = SQSLogger()
            
            result = logger.log_file_processing_event(
                event_type='test_event',
                filename='test.csv'
            )
            
            assert result is False
    
    @patch('boto3.client')
    def test_send_to_sqs_client_error_with_dlq(self, mock_boto_client):
        """Test ClientError with DLQ fallback (lines 131-132)."""
        with patch.dict('os.environ', {
            'SQS_LOG_QUEUE_URL': 'https://sqs.test.com/queue',
            'SQS_LOG_DLQ_URL': 'https://sqs.test.com/dlq'
        }):
            mock_sqs = MagicMock()
            error_response = {'Error': {'Code': 'ServiceUnavailable'}}
            
            # First call (main queue) fails, second call (DLQ) succeeds
            mock_sqs.send_message.side_effect = [
                ClientError(error_response, 'SendMessage'),
                {'MessageId': 'dlq-msg-123'}
            ]
            mock_boto_client.return_value = mock_sqs
            
            logger = SQSLogger()
            
            result = logger.log_file_processing_event(
                event_type='test_event',
                filename='test.csv'
            )
            
            assert result is False
            # Verify DLQ was called
            assert mock_sqs.send_message.call_count == 2
    
    @patch('boto3.client')
    def test_send_to_sqs_unexpected_exception(self, mock_boto_client):
        """Test unexpected exception handling in _send_to_sqs (lines 134-142)."""
        with patch.dict('os.environ', {'SQS_LOG_QUEUE_URL': 'https://sqs.test.com/queue'}):
            mock_sqs = MagicMock()
            mock_sqs.send_message.side_effect = ValueError("Unexpected error")
            mock_boto_client.return_value = mock_sqs
            
            logger = SQSLogger()
            
            result = logger.log_file_processing_event(
                event_type='test_event',
                filename='test.csv'
            )
            
            assert result is False
    
    @patch('boto3.client')
    def test_send_to_sqs_exception_with_dlq(self, mock_boto_client):
        """Test unexpected exception with DLQ fallback (lines 139-140)."""
        with patch.dict('os.environ', {
            'SQS_LOG_QUEUE_URL': 'https://sqs.test.com/queue',
            'SQS_LOG_DLQ_URL': 'https://sqs.test.com/dlq'
        }):
            mock_sqs = MagicMock()
            
            # First call fails with unexpected error, second call (DLQ) succeeds
            mock_sqs.send_message.side_effect = [
                RuntimeError("Unexpected error"),
                {'MessageId': 'dlq-msg-456'}
            ]
            mock_boto_client.return_value = mock_sqs
            
            logger = SQSLogger()
            
            result = logger.log_file_processing_event(
                event_type='test_event',
                filename='test.csv'
            )
            
            assert result is False
            assert mock_sqs.send_message.call_count == 2


class TestSQSLoggerSendToDLQ:
    """Test _send_to_dlq method."""
    
    @patch('boto3.client')
    def test_send_to_dlq_without_dlq_url(self, mock_boto_client):
        """Test _send_to_dlq when DLQ URL not configured (lines 155-157)."""
        with patch.dict('os.environ', {'SQS_LOG_QUEUE_URL': 'https://sqs.test.com/queue'}):
            mock_sqs = MagicMock()
            mock_sqs.send_message.side_effect = Exception("Send failed")
            mock_boto_client.return_value = mock_sqs
            
            logger = SQSLogger()
            
            # This will trigger _send_to_dlq but dlq_url is None
            result = logger.log_file_processing_event(
                event_type='test_event',
                filename='test.csv'
            )
            
            assert result is False
            # Only one call (main queue), no DLQ call
            assert mock_sqs.send_message.call_count == 1
    
    @patch('boto3.client')
    def test_send_to_dlq_success(self, mock_boto_client):
        """Test successful send to DLQ (lines 159-169)."""
        with patch.dict('os.environ', {
            'SQS_LOG_QUEUE_URL': 'https://sqs.test.com/queue',
            'SQS_LOG_DLQ_URL': 'https://sqs.test.com/dlq'
        }):
            mock_sqs = MagicMock()
            
            # Main queue fails, DLQ succeeds
            mock_sqs.send_message.side_effect = [
                Exception("Main queue failed"),
                {'MessageId': 'dlq-msg-789'}
            ]
            mock_boto_client.return_value = mock_sqs
            
            logger = SQSLogger()
            
            result = logger.log_file_processing_event(
                event_type='file_failed',
                filename='error.csv',
                message='Processing failed'
            )
            
            assert result is False  # Main queue failed
            assert mock_sqs.send_message.call_count == 2
            
            # Verify DLQ message structure
            dlq_call = mock_sqs.send_message.call_args_list[1]
            dlq_body = json.loads(dlq_call[1]['MessageBody'])
            
            assert dlq_body['dlq_reason'] == 'SQS_SEND_FAILED'
            assert 'dlq_error' in dlq_body
            assert 'dlq_timestamp' in dlq_body
            assert dlq_body['event_type'] == 'file_failed'
    
    @patch('boto3.client')
    def test_send_to_dlq_failure(self, mock_boto_client):
        """Test when DLQ send also fails (lines 192-197)."""
        with patch.dict('os.environ', {
            'SQS_LOG_QUEUE_URL': 'https://sqs.test.com/queue',
            'SQS_LOG_DLQ_URL': 'https://sqs.test.com/dlq'
        }):
            mock_sqs = MagicMock()
            
            # Both main queue and DLQ fail
            mock_sqs.send_message.side_effect = [
                Exception("Main queue failed"),
                Exception("DLQ also failed")
            ]
            mock_boto_client.return_value = mock_sqs
            
            logger = SQSLogger()
            
            result = logger.log_file_processing_event(
                event_type='test_event',
                filename='test.csv'
            )
            
            assert result is False
            assert mock_sqs.send_message.call_count == 2


class TestInitializeSQSLogger:
    """Test initialize_sqs_logger function."""
    
    def test_initialize_sqs_logger(self):
        """Test global SQS logger initialization (lines 206-208)."""
        with patch.dict('os.environ', {'SQS_LOG_QUEUE_URL': 'https://sqs.test.com/queue'}):
            with patch('boto3.client'):
                # Reset global variable
                import backend.transaction.sqs_logger as sqs_module
                sqs_module.sqs_logger = None
                
                logger = initialize_sqs_logger()
                
                assert logger is not None
                assert logger.enabled is True
                
                # Calling again should return same instance
                logger2 = initialize_sqs_logger()
                assert logger2 is logger
