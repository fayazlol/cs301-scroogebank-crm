"""Pytest configuration for log service tests."""
import pytest
from unittest.mock import Mock, patch, MagicMock
import os
import sys


# Set environment variables BEFORE any imports
os.environ['USER_ACTIVITY_TABLE'] = 'test-user-activity'
os.environ['TRANSACTION_LOG_TABLE'] = 'test-transaction-log'
os.environ['APPLICATION_LOG_TABLE'] = 'test-application-log'
os.environ['LOG_LEVEL'] = 'INFO'


@pytest.fixture(scope="session", autouse=True)
def mock_boto3():
    """Mock boto3 at the module level before backend.log imports."""
    with patch('boto3.resource') as mock_resource:
        # Create mock DynamoDB resource
        mock_dynamodb = Mock()
        
        # Create mock tables
        def create_mock_table(table_name):
            mock_table = MagicMock()
            mock_table.name = table_name
            mock_table.table_name = table_name
            return mock_table
        
        # Configure Table() to return mocks
        mock_dynamodb.Table.side_effect = create_mock_table
        mock_resource.return_value = mock_dynamodb
        
        yield mock_resource
