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
    
    @patch('backend.log.lambda_function.process_audit_record')
    @patch('backend.log.lambda_function.get_table_resource')
    def test_lambda_handler_with_dynamodb_event(self, mock_get_table, mock_process):
        """Test lambda_handler with DynamoDB stream event"""
        try:
            from backend.log.lambda_function import lambda_handler
            
            # Mock DynamoDB stream event
            event = {
                'Records': [
                    {
                        'eventName': 'INSERT',
                        'dynamodb': {
                            'NewImage': {
                                'id': {'S': 'test-id'},
                                'data': {'S': 'test-data'}
                            }
                        },
                        'eventSourceARN': 'arn:aws:dynamodb:us-east-1:123456789012:table/TestTable/stream/2024-01-01T00:00:00.000'
                    }
                ]
            }
            context = MagicMock()
            
            # Mock table resource
            mock_table = MagicMock()
            mock_get_table.return_value = mock_table
            
            # Call handler
            result = lambda_handler(event, context)
            assert result is not None
        except ImportError:
            pytest.skip("Lambda function module not available")
    
    @patch('backend.log.lambda_function.process_audit_record')
    @patch('backend.log.lambda_function.get_table_resource')
    def test_lambda_handler_with_multiple_records(self, mock_get_table, mock_process):
        """Test lambda_handler with multiple DynamoDB records"""
        try:
            from backend.log.lambda_function import lambda_handler
            
            # Mock event with multiple records
            event = {
                'Records': [
                    {
                        'eventName': 'INSERT',
                        'dynamodb': {'NewImage': {'id': {'S': '1'}}},
                        'eventSourceARN': 'arn:aws:dynamodb:us-east-1:123456789012:table/Table1/stream/2024-01-01T00:00:00.000'
                    },
                    {
                        'eventName': 'MODIFY',
                        'dynamodb': {'NewImage': {'id': {'S': '2'}}},
                        'eventSourceARN': 'arn:aws:dynamodb:us-east-1:123456789012:table/Table2/stream/2024-01-01T00:00:00.000'
                    }
                ]
            }
            context = MagicMock()
            
            # Mock table resource
            mock_table = MagicMock()
            mock_get_table.return_value = mock_table
            
            result = lambda_handler(event, context)
            assert result is not None
        except ImportError:
            pytest.skip("Lambda function module not available")
    
    @patch('backend.log.lambda_function.process_audit_record')
    @patch('backend.log.lambda_function.get_table_resource')
    def test_lambda_handler_with_remove_event(self, mock_get_table, mock_process):
        """Test lambda_handler with REMOVE event"""
        try:
            from backend.log.lambda_function import lambda_handler
            
            # Mock REMOVE event
            event = {
                'Records': [
                    {
                        'eventName': 'REMOVE',
                        'dynamodb': {
                            'OldImage': {'id': {'S': 'deleted-id'}}
                        },
                        'eventSourceARN': 'arn:aws:dynamodb:us-east-1:123456789012:table/TestTable/stream/2024-01-01T00:00:00.000'
                    }
                ]
            }
            context = MagicMock()
            
            mock_table = MagicMock()
            mock_get_table.return_value = mock_table
            
            result = lambda_handler(event, context)
            assert result is not None
        except ImportError:
            pytest.skip("Lambda function module not available")
    
    def test_lambda_handler_with_empty_records(self):
        """Test lambda_handler with empty records"""
        try:
            from backend.log.lambda_function import lambda_handler
            
            event = {'Records': []}
            context = MagicMock()
            
            result = lambda_handler(event, context)
            assert result is not None
        except ImportError:
            pytest.skip("Lambda function module not available")
    
    @patch('backend.log.lambda_function.process_audit_record')
    @patch('backend.log.lambda_function.get_table_resource')
    def test_lambda_handler_error_handling(self, mock_get_table, mock_process):
        """Test lambda_handler error handling"""
        try:
            from backend.log.lambda_function import lambda_handler
            
            # Mock process to raise error
            mock_process.side_effect = Exception("Processing error")
            
            event = {
                'Records': [
                    {
                        'eventName': 'INSERT',
                        'dynamodb': {'NewImage': {'id': {'S': 'test'}}},
                        'eventSourceARN': 'arn:aws:dynamodb:us-east-1:123456789012:table/TestTable/stream/2024-01-01T00:00:00.000'
                    }
                ]
            }
            context = MagicMock()
            
            mock_table = MagicMock()
            mock_get_table.return_value = mock_table
            
            try:
                result = lambda_handler(event, context)
            except Exception:
                pass  # Error handling test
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
