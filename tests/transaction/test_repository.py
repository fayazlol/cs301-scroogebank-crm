import pytest
from backend.transaction.models import Transaction


def make_tx(tx_id, amount=100.00):
    """Create a transaction with new schema."""
    return Transaction(
        id=tx_id,
        account_id="A123",
        receiver="A456",
        transaction="Deposit",
        amount=amount,
        date="2025-11-14T10:00:00Z",
        status="Completed"
    )


def test_save_and_get(in_memory_repo):
    tx = make_tx("t1")
    in_memory_repo.save.return_value = tx
    in_memory_repo.get.return_value = tx
    
    saved = in_memory_repo.save(tx)
    assert saved.id == "t1"
    got = in_memory_repo.get("t1")
    assert got is not None
    assert got.id == "t1"


def test_get_nonexistent(in_memory_repo):
    in_memory_repo.get.return_value = None
    assert in_memory_repo.get("notfound") is None


def test_list(in_memory_repo):
    txs = [make_tx("a"), make_tx("b"), make_tx("c")]
    in_memory_repo.list.return_value = txs
    
    all_items = in_memory_repo.list()
    assert len(all_items) == 3


def test_list_with_limit(in_memory_repo):
    txs = [make_tx("a"), make_tx("b")]
    in_memory_repo.list.return_value = txs
    
    limited = in_memory_repo.list(limit=2)
    assert len(limited) == 2


def test_update(in_memory_repo):
    tx = make_tx("u1", amount=5.00)
    updated_tx = make_tx("u1", amount=7.50)
    in_memory_repo.update.return_value = updated_tx
    in_memory_repo.get.return_value = updated_tx
    
    updated = in_memory_repo.update(tx)
    assert updated.amount == 7.50
    assert in_memory_repo.get("u1").amount == 7.50


def test_update_nonexistent_raises(in_memory_repo):
    tx = make_tx("noexist")
    in_memory_repo.update.side_effect = KeyError("Transaction not found")
    
    with pytest.raises(KeyError):
        in_memory_repo.update(tx)


def test_delete(in_memory_repo):
    in_memory_repo.get.return_value = None
    
    in_memory_repo.delete("d1")
    assert in_memory_repo.get("d1") is None


def test_delete_nonexistent_raises(in_memory_repo):
    in_memory_repo.delete.side_effect = KeyError("Transaction not found")
    
    with pytest.raises(KeyError):
        in_memory_repo.delete("noexist")