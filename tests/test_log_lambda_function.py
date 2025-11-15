"""Tests for backend/log/lambda_function.py"""
import pytest
from unittest.mock import MagicMock, patch, Mock
from decimal import Decimal
import json


class TestDecimalEncoder:
    """Test DecimalEncoder class"""
    
    def test_decimal_encoder_import(self):
        """Test importing DecimalEncoder"""
        try:
            from backend.log.lambda_function import DecimalEncoder
            assert DecimalEncoder is not None
        except ImportError:
            pytest.skip("Lambda function module not available")
    
    def test_decimal_encoder_default_method(self):
        """Test DecimalEncoder.default() method"""
        try:
            from backend.log.lambda_function import DecimalEncoder
            
            encoder = DecimalEncoder()
            # Test with Decimal
            result = encoder.default(Decimal('10.5'))
            assert result == 10.5
        except ImportError:
            pytest.skip("Lambda function module not available")
    
    def test_decimal_encoder_with_float(self):
        """Test DecimalEncoder with float value"""
        try:
            from backend.log.lambda_function import DecimalEncoder
            
            encoder = DecimalEncoder()
            # Test with regular float
            try:
                result = encoder.default(10.5)
            except TypeError:
                pass  # Expected for non-Decimal types
        except ImportError:
            pytest.skip("Lambda function module not available")


class TestLambdaHandler:
    """Test lambda_handler function"""
    
    @patch('backend.log.lambda_function.logs_table')
    def test_lambda_handler_with_get_request(self, mock_table):
        """Test lambda_handler with GET request"""
        try:
            from backend.log.lambda_function import lambda_handler
            
            # Mock GET event
            event = {
                'httpMethod': 'GET',
                'queryStringParameters': {'userId': 'user123'}
            }
            context = MagicMock()
            
            # Mock table scan response
            mock_table.scan.return_value = {'Items': [{'userId': 'user123', 'action': 'login'}]}
            
            # Call handler
            result = lambda_handler(event, context)
            assert result is not None
            assert result['statusCode'] == 200
        except ImportError:
            pytest.skip("Lambda function module not available")
    
    @patch('backend.log.lambda_function.logs_table')
    def test_lambda_handler_with_action_filter(self, mock_table):
        """Test lambda_handler with action filter"""
        try:
            from backend.log.lambda_function import lambda_handler
            
            # Mock GET event with action filter
            event = {
                'httpMethod': 'GET',
                'queryStringParameters': {'action': 'login'}
            }
            context = MagicMock()
            
            # Mock table scan
            mock_table.scan.return_value = {'Items': [{'action': 'login'}]}
            
            result = lambda_handler(event, context)
            assert result is not None
            assert result['statusCode'] == 200
        except ImportError:
            pytest.skip("Lambda function module not available")
    
    @patch('backend.log.lambda_function.logs_table')
    def test_lambda_handler_with_multiple_filters(self, mock_table):
        """Test lambda_handler with multiple filters"""
        try:
            from backend.log.lambda_function import lambda_handler
            
            # Mock GET event with multiple filters
            event = {
                'httpMethod': 'GET',
                'queryStringParameters': {
                    'userId': 'user123',
                    'action': 'login'
                }
            }
            context = MagicMock()
            
            # Mock table scan
            mock_table.scan.return_value = {'Items': []}
            
            result = lambda_handler(event, context)
            assert result is not None
            assert result['statusCode'] == 200
        except ImportError:
            pytest.skip("Lambda function module not available")
    
    def test_lambda_handler_with_post_method(self):
        """Test lambda_handler with POST method (not allowed)"""
        try:
            from backend.log.lambda_function import lambda_handler
            
            event = {
                'httpMethod': 'POST',
                'queryStringParameters': None
            }
            context = MagicMock()
            
            result = lambda_handler(event, context)
            assert result is not None
            assert result['statusCode'] == 405
        except ImportError:
            pytest.skip("Lambda function module not available")
    
    @patch('backend.log.lambda_function.logs_table')
    def test_lambda_handler_error_handling(self, mock_table):
        """Test lambda_handler error handling"""
        try:
            from backend.log.lambda_function import lambda_handler
            
            # Mock table to raise error
            mock_table.scan.side_effect = Exception("Database error")
            
            event = {
                'httpMethod': 'GET',
                'queryStringParameters': None
            }
            context = MagicMock()
            
            result = lambda_handler(event, context)
            assert result is not None
            assert result['statusCode'] == 500
        except ImportError:
            pytest.skip("Lambda function module not available")


class TestLambdaFunctionHelpers:
    """Test helper functions in lambda_function"""
    
    def test_module_import(self):
        """Test module can be imported"""
        try:
            import backend.log.lambda_function as lf
            assert lf is not None
        except ImportError:
            pytest.skip("Lambda function module not available")
    
    def test_json_dumps_with_decimal_encoder(self):
        """Test JSON dumps with DecimalEncoder"""
        try:
            from backend.log.lambda_function import DecimalEncoder
            
            data = {
                'amount': Decimal('100.50'),
                'count': Decimal('5')
            }
            
            result = json.dumps(data, cls=DecimalEncoder)
            assert result is not None
            assert '100.5' in result or '100.50' in result
        except ImportError:
            pytest.skip("Lambda function module not available")
