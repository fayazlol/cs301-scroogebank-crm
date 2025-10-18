from datetime import datetime, timezone
from typing import List, Optional
from uuid import uuid4
from decimal import Decimal

from .models import Transaction, TransactionType, TransactionStatus
from .repository import TransactionRepository
from .exceptions import NotFoundError, ValidationError

class TransactionService:
    def __init__(self, repo: TransactionRepository):
        self.repo = repo

    def get_all_transactions(self) -> List[Transaction]:
        return self.repo.list()

    def get_transaction_by_id(self, transaction_id: str) -> Optional[Transaction]:
        transaction = self.repo.get(transaction_id)
        if not transaction:
            return None
        return transaction

    def get_transaction_by_client(self, client_id: str) -> List[Transaction]:
        all_transactions = self.repo.list()
        return [transaction for transaction in all_transactions if transaction.client_id == client_id]

    def create_transaction(self, transaction: Transaction) -> Transaction:
        if not getattr(transaction, "id", None):
            transaction.id = str(uuid4())

        if not getattr(transaction, "transaction_date", None):
            transaction.transaction_date = datetime.now(timezone.utc)

        if isinstance(transaction.transaction_type, str):
            try:
                transaction.transaction_type = TransactionType(transaction.transaction_type.lower())
            except Exception as exc:
                raise ValidationError(f"Invalid transaction_type: {transaction.transaction_type}") from exc

        if isinstance(transaction.status, str):
            try:
                transaction.status = TransactionStatus(transaction.status.lower())
            except Exception:
                transaction.status = TransactionStatus.PENDING

        if not isinstance(transaction.amount, Decimal):
            try:
                transaction.amount = Decimal(str(transaction.amount))
            except Exception as exc:
                raise ValidationError(f"Invalid amount: {transaction.amount}") from exc
            
        if transaction.amount <= Decimal("0"):
            raise ValidationError("Invalid amount: Amount must be positive")

        return self.repo.save(transaction)

    def update_transaction(self, transaction_id: str, updated_transaction: Transaction) -> Transaction:
        existing_transaction = self.repo.get(transaction_id)
        if not existing_transaction:
            raise NotFoundError("Transaction not found with ID: " + transaction_id)

        existing_transaction.amount = updated_transaction.amount
        existing_transaction.currency = updated_transaction.currency
        existing_transaction.transaction_date = updated_transaction.transaction_date
        existing_transaction.status = updated_transaction.status
        existing_transaction.reference = updated_transaction.reference

        return self.repo.update(existing_transaction)

    def delete_transaction(self, transaction_id: str) -> None:
        existing_transaction = self.repo.get(transaction_id)
        if not existing_transaction:
            raise NotFoundError("Transaction not found with ID: " + transaction_id)
        
        self.repo.delete(transaction_id)