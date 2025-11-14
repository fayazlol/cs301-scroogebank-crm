import pytest
from decimal import Decimal
from datetime import datetime, timezone

from backend.transaction import (
    Transaction,
    TransactionType,
    TransactionStatus,
    TransactionService,
    DuplicateTransactionError,
    DatabaseError,
)


def make_tx(tx_id="tx1", amount="10.00"):
    return Transaction(
        id=tx_id,
        account_id="acc1",
        client_id="client1",
        transaction_type=TransactionType.DEPOSIT,
        amount=Decimal(amount),
        currency="USD",
        transaction_date=datetime.now(timezone.utc),
        status=TransactionStatus.PENDING,
        reference="ref",
    )


def test_create_transaction_success(transaction_service):
    tx = make_tx("new1")
    created = transaction_service.create_transaction(tx)
    assert created.id == "new1"
    assert transaction_service.get_transaction("new1") is not None


def test_create_transaction_assigns_id_if_missing(transaction_service):
    tx = make_tx()
    tx.id = None
    created = transaction_service.create_transaction(tx)
    assert created.id is not None


def test_create_transaction_assigns_date_if_missing(transaction_service):
    tx = make_tx()
    tx.transaction_date = None
    created = transaction_service.create_transaction(tx)
    assert created.transaction_date is not None


def test_create_transaction_duplicate_raises_error(transaction_service):
    """Test that creating a duplicate transaction raises DuplicateTransactionError."""
    tx = make_tx("duplicate-id")
    transaction_service.create_transaction(tx)
    
    # Try to create the same transaction again
    with pytest.raises(DuplicateTransactionError):
        transaction_service.create_transaction(tx)


def test_get_all_transactions(transaction_service):
    transaction_service.create_transaction(make_tx("a"))
    transaction_service.create_transaction(make_tx("b"))
    all_txs = transaction_service.list_transactions()
    assert len(all_txs) == 2


def test_get_transaction_by_id(transaction_service):
    tx = make_tx("get1")
    transaction_service.create_transaction(tx)
    found = transaction_service.get_transaction("get1")
    assert found is not None
    assert found.id == "get1"


def test_get_transaction_by_id_not_found(transaction_service):
    assert transaction_service.get_transaction("notfound") is None


def test_get_transaction_by_client(transaction_service):
    tx1 = make_tx("c1")
    tx1.client_id = "clientA"
    tx2 = make_tx("c2")
    tx2.client_id = "clientB"
    tx3 = make_tx("c3")
    tx3.client_id = "clientA"
    transaction_service.create_transaction(tx1)
    transaction_service.create_transaction(tx2)
    transaction_service.create_transaction(tx3)
    clientA_txs = transaction_service.get_transaction_by_client("clientA")
    assert len(clientA_txs) == 2


def test_delete_transaction(transaction_service):
    tx = make_tx("del1")
    transaction_service.create_transaction(tx)
    result = transaction_service.delete_transaction("del1")
    assert result is True
    assert transaction_service.get_transaction("del1") is None


def test_delete_transaction_not_found(transaction_service):
    result = transaction_service.delete_transaction("notfound")
    assert result is False  # Returns False when not found, doesn't raise error