from pydantic import BaseModel, Field, field_validator
from typing import Optional
from datetime import datetime
from enum import Enum
import uuid


class TransactionType(str, Enum):
    """Transaction type enumeration."""
    DEPOSIT = "Deposit"
    WITHDRAWAL = "Withdrawal"
    TRANSFER = "Transfer"


class TransactionStatus(str, Enum):
    """Transaction status enumeration."""
    COMPLETED = "Completed"
    PENDING = "Pending"


class Transaction(BaseModel):
    """Transaction model matching SFTP JSON format."""
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    account_id: str
    receiver: str
    transaction: str
    amount: float
    date: str
    status: str

    @field_validator('account_id')
    @classmethod
    def validate_account_id(cls, v: str) -> str:
        if not v.startswith('A'):
            raise ValueError('account_id must start with "A"')
        return v

    @field_validator('receiver')
    @classmethod
    def validate_receiver(cls, v: str) -> str:
        # Allow empty string for non-Transfer transactions
        if v and not v.startswith('A'):
            raise ValueError('receiver must start with "A" or be empty')
        return v
    
    @field_validator('transaction')
    @classmethod
    def validate_transaction_type(cls, v: str) -> str:
        if v not in ["Deposit", "Withdrawal", "Transfer"]:
            raise ValueError('transaction must be "Deposit", "Withdrawal", or "Transfer"')
        return v
    
    @field_validator('status')
    @classmethod
    def validate_status(cls, v: str) -> str:
        if v not in ["Completed", "Pending"]:
            raise ValueError('status must be "Completed" or "Pending"')
        return v
    
    @field_validator('date')
    @classmethod
    def validate_date(cls, v: str) -> str:
        try:
            datetime.fromisoformat(v.replace('Z', '+00:00'))
        except ValueError:
            raise ValueError('date must be in ISO 8601 format')
        return v
