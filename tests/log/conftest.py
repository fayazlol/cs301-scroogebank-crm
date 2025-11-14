"""Pytest configuration for log service tests."""
import pytest
from unittest.mock import Mock, patch
import os


@pytest.fixture(scope="session", autouse=True)
def setup_log_test_env():
    """Set up environment variables before importing log modules."""
    os.environ['USER_ACTIVITY_TABLE'] = 'test-user-activity'
    os.environ['TRANSACTION_LOG_TABLE'] = 'test-transaction-log'
    os.environ['APPLICATION_LOG_TABLE'] = 'test-application-log'
    os.environ['LOG_LEVEL'] = 'INFO'


@pytest.fixture(scope="session", autouse=True)
def mock_dynamodb_tables():
    """Mock DynamoDB table initialization at module level."""
    with patch('backend.log.lambda_handler.dynamodb') as mock_dynamodb:
        # Create mock tables
        mock_user_table = Mock()
        mock_user_table.name = 'test-user-activity'
        
        mock_transaction_table = Mock()
        mock_transaction_table.name = 'test-transaction-log'
        
        mock_application_table = Mock()
        mock_application_table.name = 'test-application-log'
        
        # Configure dynamodb.Table to return appropriate mock
        def get_mock_table(table_name):
            if table_name == 'test-user-activity' or table_name is None:
                return mock_user_table
            elif table_name == 'test-transaction-log':
                return mock_transaction_table
            elif table_name == 'test-application-log':
                return mock_application_table
            return Mock()
        
        mock_dynamodb.Table.side_effect = get_mock_table
        
        yield mock_dynamodb
