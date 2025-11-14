import pytest
from decimal import Decimal
from datetime import datetime, timezone
from unittest.mock import Mock, patch

from backend.transaction.models import Transaction, TransactionType, TransactionStatus


@pytest.fixture(autouse=True)
def mock_aws_secrets():
    """Mock AWS Secrets Manager to prevent real AWS calls."""
    with patch('backend.transaction.repository.boto3.client') as mock_client:
        mock_secrets = Mock()
        mock_secrets.get_secret_value.return_value = {
            'SecretString': '{"password": "test_password"}'
        }
        mock_client.return_value = mock_secrets
        yield mock_client


@pytest.fixture(autouse=True)
def mock_db_connection():
    """Mock database connection to prevent real DB calls."""
    with patch('backend.transaction.repository.psycopg2.connect') as mock_connect:
        mock_conn = Mock()
        mock_cursor = Mock()
        mock_conn.cursor.return_value = mock_cursor
        mock_connect.return_value = mock_conn
        yield mock_connect


@pytest.fixture
def sample_transaction():
    """Returns a valid Transaction instance for testing (new schema)."""
    return Transaction(
        id="tx123",
        account_id="A456",
        receiver="A789",
        transaction="Deposit",
        amount=100.50,
        date="2025-11-14T10:00:00Z",
        status="Completed"
    )


@pytest.fixture
def in_memory_repo():
    """Returns a mocked TransactionRepository."""
    mock_repo = Mock()
    mock_repo.save = Mock()
    mock_repo.find_by_id = Mock()
    mock_repo.find_all = Mock(return_value=[])
    mock_repo.find_by_account_ids = Mock(return_value=[])
    mock_repo.delete = Mock()
    mock_repo.count = Mock(return_value=0)
    return mock_repo


@pytest.fixture
def transaction_service(in_memory_repo):
    """Returns a TransactionService backed by mocked repo."""
    from backend.transaction.service import TransactionService
    return TransactionService(in_memory_repo)