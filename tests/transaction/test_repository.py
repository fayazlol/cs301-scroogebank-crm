import pytest
from decimal import Decimal
from datetime import datetime, timezone

from backend.transaction import (
    Transaction,
    TransactionType,
    TransactionStatus,
    InMemoryTransactionRepository,
)


def make_tx(tx_id, amount="10.00"):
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


def test_save_and_get(in_memory_repo):
    tx = make_tx("t1")
    saved = in_memory_repo.save(tx)
    assert saved.id == "t1"
    got = in_memory_repo.get("t1")
    assert got is not None
    assert got.id == "t1"


def test_get_nonexistent(in_memory_repo):
    assert in_memory_repo.get("notfound") is None


def test_list(in_memory_repo):
    in_memory_repo.save(make_tx("a"))
    in_memory_repo.save(make_tx("b"))
    in_memory_repo.save(make_tx("c"))
    all_items = in_memory_repo.list()
    assert len(all_items) == 3


def test_list_with_limit(in_memory_repo):
    in_memory_repo.save(make_tx("a"))
    in_memory_repo.save(make_tx("b"))
    in_memory_repo.save(make_tx("c"))
    limited = in_memory_repo.list(limit=2)
    assert len(limited) == 2


def test_update(in_memory_repo):
    tx = make_tx("u1", amount="5.00")
    in_memory_repo.save(tx)
    tx.amount = Decimal("7.50")
    updated = in_memory_repo.update(tx)
    assert updated.amount == Decimal("7.50")
    assert in_memory_repo.get("u1").amount == Decimal("7.50")


def test_update_nonexistent_raises(in_memory_repo):
    tx = make_tx("noexist")
    with pytest.raises(KeyError):
        in_memory_repo.update(tx)


def test_delete(in_memory_repo):
    tx = make_tx("d1")
    in_memory_repo.save(tx)
    in_memory_repo.delete("d1")
    assert in_memory_repo.get("d1") is None


def test_delete_nonexistent_raises(in_memory_repo):
    with pytest.raises(KeyError):
        in_memory_repo.delete("noexist")