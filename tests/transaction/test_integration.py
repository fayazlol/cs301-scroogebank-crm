import pytest
from decimal import Decimal
from datetime import datetime, timezone

from backend.transaction import (
    Transaction,
    TransactionType,
    TransactionStatus,
    InMemoryTransactionRepository,
    TransactionService,
)


def test_full_transaction_lifecycle():
    repo = InMemoryTransactionRepository()
    service = TransactionService(repo)

    # create
    tx = Transaction(
        id="int1",
        account_id="acc1",
        client_id="client1",
        transaction_type=TransactionType.DEPOSIT,
        amount=Decimal("100.00"),
        currency="USD",
        transaction_date=datetime.now(timezone.utc),
        status=TransactionStatus.PENDING,
        reference="ref001",
    )
    created = service.create_transaction(tx)
    assert created.id == "int1"

    # read
    found = service.get_transaction_by_id("int1")
    assert found is not None
    assert found.amount == Decimal("100.00")

    # update
    found.amount = Decimal("150.00")
    updated = service.update_transaction("int1", found)
    assert updated.amount == Decimal("150.00")

    # list
    all_txs = service.get_all_transactions()
    assert len(all_txs) == 1

    # delete
    service.delete_transaction("int1")
    assert service.get_transaction_by_id("int1") is None