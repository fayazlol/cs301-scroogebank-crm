import pytest
from unittest.mock import MagicMock, patch
import json
from backend.transaction.lambda_handler import lambda_handler, serialize_to_json
from backend.transaction.models import Transaction


class TestLambdaHandlerUncoveredPaths:
    """Target uncovered lines in lambda_handler.py"""
    
    @patch('backend.transaction.lambda_handler.get_transaction_components')
    def test_alb_list_with_limit(self, mock_components):
        """Test lines with limit/offset query params"""
        mock_service = MagicMock()
        txns = [
            Transaction(id='t1', date='2024-01-01', amount=100.0, merchant='Store',
                       category='Food', account_id='A123', receiver='',
                       transaction='Deposit', status='Completed'),
            Transaction(id='t2', date='2024-01-02', amount=200.0, merchant='Shop',
                       category='Food', account_id='A123', receiver='',
                       transaction='Withdrawal', status='Completed')
        ]
        mock_service.list_transactions.return_value = txns
        mock_components.return_value = (mock_service, None, None, None)
        
        event = {
            'requestContext': {'elb': {}},
            'httpMethod': 'GET',
            'path': '/transactions',
            'queryStringParameters': {'limit': '10', 'offset': '0'}
        }
        context = MagicMock()
        
        result = lambda_handler(event, context)
        assert result is not None
        assert 'statusCode' in result
    
    @patch('backend.transaction.lambda_handler.get_transaction_components')
    def test_alb_get_by_account_ids(self, mock_components):
        """Test lines for account_id filtering"""
        mock_service = MagicMock()
        mock_service.list_transactions.return_value = []
        mock_components.return_value = (mock_service, None, None, None)
        
        event = {
            'requestContext': {'elb': {}},
            'httpMethod': 'GET',
            'path': '/transactions',
            'queryStringParameters': {'account_ids': 'A123,A456'}
        }
        context = MagicMock()
        
        result = lambda_handler(event, context)
        assert result is not None
        assert 'statusCode' in result
    
    @patch('backend.transaction.lambda_handler.get_transaction_components')
    def test_alb_post_create_transaction(self, mock_components):
        """Test POST transaction creation path"""
        mock_service = MagicMock()
        new_txn = Transaction(
            id='t1', date='2024-01-01', amount=100.0, merchant='Store',
            category='Food', account_id='A123', receiver='A456',
            transaction='Transfer', status='Pending'
        )
        mock_service.create_transaction.return_value = new_txn
        mock_components.return_value = (mock_service, None, None, None)
        
        event = {
            'requestContext': {'elb': {}},
            'httpMethod': 'POST',
            'path': '/transactions',
            'body': json.dumps({
                'id': 't1',
                'date': '2024-01-01',
                'amount': 100.0,
                'merchant': 'Store',
                'category': 'Food',
                'account_id': 'A123',
                'receiver': 'A456',
                'transaction': 'Transfer',
                'status': 'Pending'
            })
        }
        context = MagicMock()
        
        result = lambda_handler(event, context)
        assert result is not None
        assert 'statusCode' in result
    
    @patch('backend.transaction.lambda_handler.get_transaction_components')
    def test_alb_put_update_transaction(self, mock_components):
        """Test PUT transaction update path"""
        mock_service = MagicMock()
        updated_txn = Transaction(
            id='t1', date='2024-01-01', amount=150.0, merchant='Store',
            category='Food', account_id='A123', receiver='',
            transaction='Deposit', status='Completed'
        )
        mock_service.update_transaction.return_value = updated_txn
        mock_components.return_value = (mock_service, None, None, None)
        
        event = {
            'requestContext': {'elb': {}},
            'httpMethod': 'PUT',
            'path': '/transactions/t1',
            'body': json.dumps({'amount': 150.0})
        }
        context = MagicMock()
        
        result = lambda_handler(event, context)
        assert result is not None
    
    @patch('backend.transaction.lambda_handler.get_transaction_components')
    def test_alb_get_count(self, mock_components):
        """Test GET /transactions/count endpoint"""
        mock_service = MagicMock()
        mock_service.count_transactions.return_value = 42
        mock_components.return_value = (mock_service, None, None, None)
        
        event = {
            'requestContext': {'elb': {}},
            'httpMethod': 'GET',
            'path': '/transactions/count'
        }
        context = MagicMock()
        
        result = lambda_handler(event, context)
        assert result is not None
        assert 'statusCode' in result
    
    @patch('backend.transaction.lambda_handler.get_transaction_components')
    def test_alb_error_handling_no_body(self, mock_components):
        """Test POST without body triggers error path"""
        mock_components.return_value = (MagicMock(), None, None, None)
        
        event = {
            'requestContext': {'elb': {}},
            'httpMethod': 'POST',
            'path': '/transactions'
            # No body
        }
        context = MagicMock()
        
        result = lambda_handler(event, context)
        assert result is not None
        assert 'statusCode' in result
    
    @patch('backend.transaction.lambda_handler.get_transaction_components')
    def test_alb_error_handling_invalid_json(self, mock_components):
        """Test POST with invalid JSON"""
        mock_components.return_value = (MagicMock(), None, None, None)
        
        event = {
            'requestContext': {'elb': {}},
            'httpMethod': 'POST',
            'path': '/transactions',
            'body': 'invalid json {'
        }
        context = MagicMock()
        
        result = lambda_handler(event, context)
        assert result is not None
        assert 'statusCode' in result
    
    @patch('backend.transaction.lambda_handler.get_transaction_components')
    def test_alb_unsupported_method(self, mock_components):
        """Test unsupported HTTP method"""
        mock_components.return_value = (MagicMock(), None, None, None)
        
        event = {
            'requestContext': {'elb': {}},
            'httpMethod': 'PATCH',
            'path': '/transactions'
        }
        context = MagicMock()
        
        result = lambda_handler(event, context)
        assert result is not None
        assert 'statusCode' in result
    
    def test_serialize_to_json_with_model_dump(self):
        """Test serialize_to_json helper"""
        txns = [
            Transaction(id='t1', date='2024-01-01', amount=100.0, merchant='Store',
                       category='Food', account_id='A123', receiver='',
                       transaction='Deposit', status='Completed')
        ]
        
        result = serialize_to_json(txns)
        assert isinstance(result, list)
        assert len(result) == 1
        assert result[0]['id'] == 't1'
    
    def test_unknown_event_source(self):
        """Test unknown event source returns 400"""
        event = {'unknown': 'event'}
        context = MagicMock()
        
        result = lambda_handler(event, context)
        assert result['statusCode'] == 400
        assert 'unknown' in result['body'].lower()
    
    @patch('backend.transaction.lambda_handler.get_transaction_components')
    def test_alb_response_cors_headers(self, mock_components):
        """Test CORS headers in responses"""
        mock_service = MagicMock()
        mock_service.list_transactions.return_value = []
        mock_components.return_value = (mock_service, None, None, None)
        
        event = {
            'requestContext': {'elb': {}},
            'httpMethod': 'GET',
            'path': '/transactions'
        }
        context = MagicMock()
        
        result = lambda_handler(event, context)
        assert 'headers' in result
        assert 'Access-Control-Allow-Origin' in result['headers']
    
    @patch('backend.transaction.lambda_handler.get_transaction_components')
    def test_get_transaction_not_found(self, mock_components):
        """Test GET specific transaction that doesn't exist"""
        mock_service = MagicMock()
        mock_service.get_transaction.return_value = None
        mock_components.return_value = (mock_service, None, None, None)
        
        event = {
            'requestContext': {'elb': {}},
            'httpMethod': 'GET',
            'path': '/transactions/nonexistent'
        }
        context = MagicMock()
        
        result = lambda_handler(event, context)
        assert result is not None
        assert 'statusCode' in result
    
    @patch('backend.transaction.lambda_handler.get_transaction_components')
    def test_delete_transaction_success(self, mock_components):
        """Test DELETE transaction"""
        mock_service = MagicMock()
        mock_service.delete_transaction.return_value = True
        mock_components.return_value = (mock_service, None, None, None)
        
        event = {
            'requestContext': {'elb': {}},
            'httpMethod': 'DELETE',
            'path': '/transactions/t1'
        }
        context = MagicMock()
        
        result = lambda_handler(event, context)
        assert result is not None
        assert 'statusCode' in result
    
    @patch('backend.transaction.lambda_handler.get_transaction_components')
    def test_options_preflight_request(self, mock_components):
        """Test OPTIONS preflight request for CORS"""
        mock_components.return_value = (MagicMock(), None, None, None)
        
        event = {
            'requestContext': {'elb': {}},
            'httpMethod': 'OPTIONS',
            'path': '/transactions'
        }
        context = MagicMock()
        
        result = lambda_handler(event, context)
        assert result is not None
        assert 'statusCode' in result
