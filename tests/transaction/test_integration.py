import pytest
from unittest.mock import Mock, MagicMock

from backend.transaction import (
    Transaction,
    TransactionService,
)


def test_full_transaction_lifecycle():
    """Test full lifecycle with mocked repository."""
    # Create mock repository
    mock_repo = Mock()
    service = TransactionService(mock_repo)

    # Create transaction
    tx = Transaction(
        id="int1",
        account_id="A123",
        receiver="A456",
        transaction="Deposit",
        amount=100.00,
        date="2025-11-14T10:00:00Z",
        status="Completed"
    )
    
    # Mock create
    mock_repo.find_by_id.return_value = None
    mock_repo.save.return_value = tx
    created = service.create_transaction(tx)
    assert created.id == "int1"

    # Mock read
    mock_repo.find_by_id.return_value = tx
    found = service.get_transaction("int1")
    assert found is not None
    assert found.amount == 100.00

    # Mock list
    mock_repo.find_all.return_value = [tx]
    all_txs = service.list_transactions()
    assert len(all_txs) == 1

    # Mock delete
    mock_repo.delete.return_value = True
    result = service.delete_transaction("int1")
    assert result is True
