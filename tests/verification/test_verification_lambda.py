"""Unit tests for Verification Lambda."""
import pytest
from unittest.mock import Mock, patch


class TestVerificationLambda:
    """Test verification document processor Lambda."""
    
    @patch('backend.verification.processor.VerificationProcessor')
    def test_handler_success(self, mock_processor_class):
        """Test successful document verification."""
        from backend.verification.handler import handler
        
        # Arrange
        mock_processor = Mock()
        mock_processor.process.return_value = {
            'statusCode': 200,
            'body': 'Verification processed successfully'
        }
        mock_processor_class.return_value = mock_processor
        
        event = {
            'Records': [{
                's3': {
                    'bucket': {'name': 'test-bucket'},
                    'object': {'key': 'documents/client123/id.pdf'}
                }
            }]
        }
        
        # Act
        response = handler(event, None)
        
        # Assert
        assert response['statusCode'] == 200
        mock_processor_class.assert_called_once_with(event)
        mock_processor.process.assert_called_once()
    
    @patch('backend.verification.processor.VerificationProcessor')
    def test_handler_processing_error(self, mock_processor_class):
        """Test handling processing errors."""
        from backend.verification.handler import handler
        
        # Arrange
        mock_processor = Mock()
        mock_processor.process.side_effect = Exception("Processing failed")
        mock_processor_class.return_value = mock_processor
        
        event = {
            'Records': [{
                's3': {
                    'bucket': {'name': 'test-bucket'},
                    'object': {'key': 'invalid.pdf'}
                }
            }]
        }
        
        # Act & Assert
        with pytest.raises(Exception):
            handler(event, None)


class TestVerificationProcessor:
    """Test verification processor logic."""
    
    @patch('backend.verification.processor.boto3')
    def test_processor_initialization(self, mock_boto3):
        """Test processor initializes with event."""
        from backend.verification.processor import VerificationProcessor
        
        # Arrange
        event = {
            'Records': [{
                's3': {
                    'bucket': {'name': 'test-bucket'},
                    'object': {'key': 'documents/client123/id.pdf'}
                }
            }]
        }
        
        # Act
        processor = VerificationProcessor(event)
        
        # Assert
        assert processor is not None
    
    @patch('backend.verification.processor.boto3.client')
    def test_process_s3_document(self, mock_boto3_client):
        """Test processing S3 document."""
        from backend.verification.processor import VerificationProcessor
        
        # Arrange
        mock_s3 = Mock()
        mock_s3.get_object.return_value = {
            'Body': Mock()
        }
        mock_boto3_client.return_value = mock_s3
        
        event = {
            'Records': [{
                's3': {
                    'bucket': {'name': 'test-bucket'},
                    'object': {'key': 'documents/client123/passport.pdf'}
                }
            }]
        }
        
        processor = VerificationProcessor(event)
        
        # Act
        result = processor.process()
        
        # Assert
        assert result is not None
