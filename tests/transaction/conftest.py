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


@pytest.fixture
def sample_transaction():
    """Returns a valid Transaction instance for testing."""
    return Transaction(
        id="tx123",
        account_id="acc456",
        client_id="client789",
        transaction_type=TransactionType.DEPOSIT,
        amount=Decimal("100.50"),
        currency="USD",
        transaction_date=datetime.now(timezone.utc),
        status=TransactionStatus.PENDING,
        reference="ref001",
    )


@pytest.fixture
def in_memory_repo():
    """Returns a fresh InMemoryTransactionRepository."""
    return InMemoryTransactionRepository()


@pytest.fixture
def transaction_service(in_memory_repo):
    """Returns a TransactionService backed by in-memory repo."""
    return TransactionService(in_memory_repo)