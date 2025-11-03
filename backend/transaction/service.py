from typing import List, Optional

from models import Transaction
from repository import TransactionRepository
from exceptions import DuplicateTransactionError


class TransactionService:
    """Service layer for transaction business logic."""
    
    def __init__(self, repository: TransactionRepository = None):
        self.repository = repository or TransactionRepository()
    
    def create_transaction(self, transaction: Transaction) -> Transaction:
        """Create a new transaction."""
        existing = self.repository.find_by_id(transaction.id)
        if existing:
            raise DuplicateTransactionError(f"Transaction {transaction.id} already exists")
        
        return self.repository.save(transaction)
    
    def get_transaction(self, transaction_id: str) -> Optional[Transaction]:
        """Get transaction by ID."""
        return self.repository.find_by_id(transaction_id)
    
    def list_transactions(self) -> List[Transaction]:
        """List all transactions."""
        return self.repository.find_all()
    
    def get_transactions_by_client(self, client_id: str) -> List[Transaction]:
        """Get all transactions for a specific client."""
        return self.repository.find_by_client_id(client_id)
    
    def get_transactions_by_account(self, account_id: str, limit: int, offset: int) -> List[Transaction]:
        """Get all transactions for a specific account."""
        return self.repository.find_by_account_id(account_id)
    
    def get_transactions_by_date_range(self, start_date: str, end_date: str) -> List[Transaction]:
        """Get transactions within a date range."""
        all_transactions = self.repository.find_all()
        
        return [
            t for t in all_transactions
            if start_date <= t.date <= end_date
        ]
    
    def delete_transaction(self, transaction_id: str) -> bool:
        """Delete a transaction."""
        return self.repository.delete(transaction_id)
    
    def count_transactions(self) -> int:
        """Get total transaction count."""
        return self.repository.count()