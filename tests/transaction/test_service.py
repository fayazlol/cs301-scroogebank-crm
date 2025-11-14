import pytest
from unittest.mock import Mock
from datetime import datetime, timezone

from backend.transaction import (
    Transaction,
    TransactionService,
    DuplicateTransactionError,
    DatabaseError,
)


def make_tx(tx_id="tx1", amount=100.00):
    return Transaction(
        id=tx_id,
        account_id="A123",
        receiver="A456",
        transaction="Deposit",
        amount=amount,
        date="2025-11-14T10:00:00Z",
        status="Completed"
    )


def test_create_transaction_success(transaction_service):
    """Test creating a new transaction successfully."""
    tx = make_tx("new1")
    
    # Mock repository methods
    transaction_service.repository.find_by_id = Mock(return_value=None)
    transaction_service.repository.save = Mock(return_value=tx)
    
    created = transaction_service.create_transaction(tx)
    assert created.id == "new1"
    transaction_service.repository.save.assert_called_once()


def test_create_transaction_assigns_id_if_missing(transaction_service):
    """Test that missing transaction ID is auto-generated."""
    tx = make_tx()
    tx.id = None
    
    # Mock the save to return transaction with generated ID
    saved_tx = make_tx("auto-gen-id")
    transaction_service.repository.find_by_id = Mock(return_value=None)
    transaction_service.repository.save = Mock(return_value=saved_tx)
    
    created = transaction_service.create_transaction(tx)
    assert created.id is not None


def test_create_transaction_assigns_date_if_missing(transaction_service):
    """Test that missing date is auto-assigned."""
    tx = make_tx()
    tx.date = None
    
    # Mock to return transaction with date
    saved_tx = make_tx()
    saved_tx.date = "2025-11-14T12:00:00Z"
    transaction_service.repository.find_by_id = Mock(return_value=None)
    transaction_service.repository.save = Mock(return_value=saved_tx)
    
    created = transaction_service.create_transaction(tx)
    assert created.date is not None


def test_create_transaction_duplicate_raises_error(transaction_service):
    """Test that creating a duplicate transaction raises DuplicateTransactionError."""
    tx = make_tx("duplicate-id")
    
    # First attempt - mock as if transaction already exists
    transaction_service.repository.find_by_id = Mock(return_value=tx)
    
    with pytest.raises(DuplicateTransactionError):
        transaction_service.create_transaction(tx)


def test_get_all_transactions(transaction_service):
    """Test listing all transactions."""
    tx_a = make_tx("a")
    tx_b = make_tx("b")
    
    transaction_service.repository.find_by_id = Mock(return_value=None)
    transaction_service.repository.save = Mock(side_effect=[tx_a, tx_b])
    transaction_service.repository.find_all = Mock(return_value=[tx_a, tx_b])
    
    transaction_service.create_transaction(tx_a)
    transaction_service.create_transaction(tx_b)
    all_txs = transaction_service.list_transactions()
    assert len(all_txs) == 2


def test_get_transaction_by_id(transaction_service):
    """Test getting transaction by ID."""
    tx = make_tx("get1")
    transaction_service.repository.find_by_id = Mock(return_value=tx)
    
    found = transaction_service.get_transaction("get1")
    assert found is not None
    assert found.id == "get1"


def test_get_transaction_by_id_not_found(transaction_service):
    """Test getting non-existent transaction returns None."""
    transaction_service.repository.find_by_id = Mock(return_value=None)
    assert transaction_service.get_transaction("notfound") is None


def test_get_transaction_by_accounts(transaction_service):
    """Test getting transactions by account IDs."""
    tx1 = make_tx("c1")
    tx1.account_id = "A111"
    tx2 = make_tx("c2")
    tx2.account_id = "A222"
    tx3 = make_tx("c3")
    tx3.account_id = "A111"
    
    # Mock repository to return transactions for A111
    transaction_service.repository.find_by_account_ids = Mock(return_value=[tx1, tx3])
    
    account_txs = transaction_service.get_transactions_by_accounts(["A111"], limit=10, offset=0)
    assert len(account_txs) == 2


def test_delete_transaction(transaction_service):
    """Test deleting a transaction."""
    tx = make_tx("del1")
    transaction_service.repository.delete = Mock(return_value=True)
    
    result = transaction_service.delete_transaction("del1")
    assert result is True
    transaction_service.repository.delete.assert_called_once_with("del1")


def test_delete_transaction_not_found(transaction_service):
    """Test deleting non-existent transaction."""
    transaction_service.repository.delete = Mock(return_value=False)
    
    result = transaction_service.delete_transaction("notfound")
    assert result is False
