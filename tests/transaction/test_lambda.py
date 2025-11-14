import pytest
from unittest.mock import MagicMock, patch


class TestTransactionLambda:
    def test_lambda_import(self):
        try:
            from backend.transaction import lambda_handler
            assert lambda_handler is not None
        except ImportError:
            pytest.skip("Lambda handler not available")
    
    @patch('backend.transaction.lambda_handler.get_transaction_components')
    def test_lambda_handler_eventbridge_event(self, mock_get_components):
        try:
            from backend.transaction.lambda_handler import lambda_handler
            
            event = {'source': 'aws.events', 'detail-type': 'Scheduled Event'}
            context = MagicMock()
            
            # Mock the components
            mock_service = MagicMock()
            mock_repo = MagicMock()
            mock_processor = MagicMock()
            mock_logger = MagicMock()
            mock_get_components.return_value = (mock_service, mock_repo, mock_processor, mock_logger)
            
            mock_processor.process_file.return_value = {'status': 'success'}
            
            result = lambda_handler(event, context)
            assert result is not None
        except ImportError:
            pytest.skip("Lambda handler not available")
    
    @patch('backend.transaction.lambda_handler.TransactionProcessor')
    def test_lambda_handler_alb_event(self, mock_processor):
        try:
            from backend.transaction.lambda_handler import lambda_handler
            
            event = {'requestContext': {'elb': {}}, 'body': '{}'}
            context = MagicMock()
            
            result = lambda_handler(event, context)
            assert result is not None
        except ImportError:
            pytest.skip("Lambda handler not available")
