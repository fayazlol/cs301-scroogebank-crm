import pytest
from decimal import Decimal
from datetime import datetime, timezone

from backend.transaction import (
    Transaction,
    TransactionType,
    TransactionStatus,
    TransactionService,
    NotFoundError,
    ValidationError,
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


def test_create_transaction(transaction_service):
    tx = make_tx("new1")
    created = transaction_service.create_transaction(tx)
    assert created.id == "new1"
    assert transaction_service.get_transaction_by_id("new1") is not None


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


def test_create_transaction_validates_amount_positive(transaction_service):
    tx = make_tx(amount="-5.00")
    with pytest.raises(ValidationError):
        transaction_service.create_transaction(tx)


def test_get_all_transactions(transaction_service):
    transaction_service.create_transaction(make_tx("a"))
    transaction_service.create_transaction(make_tx("b"))
    all_txs = transaction_service.get_all_transactions()
    assert len(all_txs) == 2


def test_get_transaction_by_id(transaction_service):
    tx = make_tx("get1")
    transaction_service.create_transaction(tx)
    found = transaction_service.get_transaction_by_id("get1")
    assert found is not None
    assert found.id == "get1"


def test_get_transaction_by_id_not_found(transaction_service):
    assert transaction_service.get_transaction_by_id("notfound") is None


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


def test_update_transaction(transaction_service):
    tx = make_tx("upd1", amount="10.00")
    transaction_service.create_transaction(tx)
    tx.amount = Decimal("20.00")
    updated = transaction_service.update_transaction("upd1", tx)
    assert updated.amount == Decimal("20.00")


def test_update_transaction_not_found(transaction_service):
    tx = make_tx("notfound")
    with pytest.raises(NotFoundError):
        transaction_service.update_transaction("notfound", tx)


def test_delete_transaction(transaction_service):
    tx = make_tx("del1")
    transaction_service.create_transaction(tx)
    transaction_service.delete_transaction("del1")
    assert transaction_service.get_transaction_by_id("del1") is None


def test_delete_transaction_not_found(transaction_service):
    with pytest.raises(NotFoundError):
        transaction_service.delete_transaction("notfound")