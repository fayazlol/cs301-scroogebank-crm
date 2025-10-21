from typing import List, Optional, Dict

from models import Transaction


class InMemoryTransactionRepository:
    """In-memory repository for testing without database."""

    # to be changed to rds connection once rds is online
    
    def __init__(self):
        self.transactions: Dict[str, Transaction] = {}
    
    def save(self, transaction: Transaction) -> Transaction:
        """Save a transaction."""
        self.transactions[transaction.id] = transaction
        return transaction
    
    def find_by_id(self, transaction_id: str) -> Optional[Transaction]:
        """Find transaction by ID."""
        return self.transactions.get(transaction_id)
    
    def find_all(self) -> List[Transaction]:
        """Get all transactions."""
        return list(self.transactions.values())
    
    def find_by_client_id(self, client_id: str) -> List[Transaction]:
        """Find all transactions for a client."""
        return [
            t for t in self.transactions.values()
            if t.client_id == client_id
        ]
    
    def delete(self, transaction_id: str) -> bool:
        """Delete a transaction."""
        if transaction_id in self.transactions:
            del self.transactions[transaction_id]
            return True
        return False
    
    def count(self) -> int:
        """Count total transactions."""
        return len(self.transactions)
    