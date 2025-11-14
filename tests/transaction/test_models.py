import pytest
from backend.transaction.models import Transaction, TransactionType, TransactionStatus


def test_transaction_creation():
    """Test creating a transaction with the new schema."""
    tx = Transaction(
        id="t1",
        account_id="A123",
        receiver="A456",
        transaction="Deposit",
        amount=50.00,
        date="2025-11-14T10:00:00Z",
        status="Completed"
    )
    assert tx.id == "t1"
    assert tx.amount == 50.00
    assert tx.transaction == "Deposit"
    assert tx.account_id == "A123"


def test_transaction_to_dict():
    """Test converting transaction to dictionary."""
    tx = Transaction(
        id="t2",
        account_id="A789",
        receiver="A456",
        transaction="Withdrawal",
        amount=25.75,
        date="2025-01-01T12:00:00Z",
        status="Completed"
    )
    d = tx.model_dump()
    assert d["id"] == "t2"
    assert d["transaction"] == "Withdrawal"
    assert d["status"] == "Completed"
    assert d["amount"] == 25.75


def test_transaction_validation_account_id():
    """Test account_id must start with 'A'."""
    with pytest.raises(ValueError, match='account_id must start with "A"'):
        Transaction(
            id="t3",
            account_id="123",  # Invalid - doesn't start with A
            receiver="A456",
            transaction="Deposit",
            amount=100.00,
            date="2025-11-14T10:00:00Z",
            status="Completed"
        )


def test_transaction_validation_transaction_type():
    """Test transaction type must be valid."""
    with pytest.raises(ValueError, match='transaction must be'):
        Transaction(
            id="t4",
            account_id="A123",
            receiver="A456",
            transaction="Invalid",  # Invalid type
            amount=100.00,
            date="2025-11-14T10:00:00Z",
            status="Completed"
        )