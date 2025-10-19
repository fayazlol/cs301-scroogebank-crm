import pytest
from decimal import Decimal
from datetime import datetime, timezone

from backend.transaction import Transaction, TransactionType, TransactionStatus


def test_transaction_creation():
    tx = Transaction(
        id="t1",
        account_id="a1",
        client_id="c1",
        transaction_type=TransactionType.DEPOSIT,
        amount=Decimal("50.00"),
        currency="USD",
        transaction_date=datetime.now(timezone.utc),
        status=TransactionStatus.PENDING,
        reference="ref",
    )
    assert tx.id == "t1"
    assert tx.amount == Decimal("50.00")
    assert tx.transaction_type == TransactionType.DEPOSIT


def test_transaction_to_dict():
    tx = Transaction(
        id="t2",
        account_id="a2",
        client_id="c2",
        transaction_type=TransactionType.WITHDRAWAL,
        amount=Decimal("25.75"),
        currency="EUR",
        transaction_date=datetime(2025, 1, 1, 12, 0, 0, tzinfo=timezone.utc),
        status=TransactionStatus.COMPLETED,
        reference=None,
    )
    d = tx.to_dict()
    assert d["id"] == "t2"
    assert d["transaction_type"] == "withdrawal"
    assert d["status"] == "completed"
    assert d["amount"] == "25.75"
    assert "2025-01-01" in d["transaction_date"]


def test_transaction_from_file_line():
    line = "tx999,acc100,client200,deposit,123.45,USD,2025-10-18 10:00:00,ref123,pending"
    tx = Transaction.from_file_line(line)
    assert tx.id == "tx999"
    assert tx.account_id == "acc100"
    assert tx.client_id == "client200"
    assert tx.transaction_type == TransactionType.DEPOSIT
    assert tx.amount == Decimal("123.45")
    assert tx.currency == "USD"
    assert tx.status == TransactionStatus.PENDING
    assert tx.reference == "ref123"


def test_transaction_from_file_line_missing_fields():
    line = "txshort,acc1,client1,deposit,10.00,USD"
    with pytest.raises(Exception):  # adjust to your actual validation error
        Transaction.from_file_line(line)