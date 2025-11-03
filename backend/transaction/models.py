from pydantic import BaseModel, Field, field_validator
from typing import Optional
from datetime import datetime
from enum import Enum
import uuid


class TransactionType(str, Enum):
    """Transaction type enumeration."""
    DEPOSIT = "Deposit"
    WITHDRAWAL = "Withdrawal"


class TransactionStatus(str, Enum):
    """Transaction status enumeration."""
    COMPLETED = "Completed"
    PENDING = "Pending"
    FAILED = "Failed"


class Transaction(BaseModel):
    """Transaction model matching SFTP JSON format."""
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    client_id: str
    account_id: str
    transaction: str
    amount: float
    date: str
    status: str

    @field_validator('client_id')
    @classmethod
    def validate_client_id(cls, v: str) -> str:
        if not v.startswith('C'):
            raise ValueError('client_id must start with "C"')
        return v

    @field_validator('account_id')
    @classmethod
    def validate_account_id(cls, v: str) -> str:
        if not v.startswith('A'):
            raise ValueError('account_id must start with "A"')
        return v
    
    @field_validator('transaction')
    @classmethod
    def validate_transaction_type(cls, v: str) -> str:
        if v not in ["Deposit", "Withdrawal"]:
            raise ValueError('transaction must be "Deposit" or "Withdrawal"')
        return v
    
    @field_validator('status')
    @classmethod
    def validate_status(cls, v: str) -> str:
        if v not in ["Completed", "Pending", "Failed"]:
            raise ValueError('status must be "Completed", "Pending", or "Failed"')
        return v
    
    @field_validator('date')
    @classmethod
    def validate_date(cls, v: str) -> str:
        try:
            datetime.fromisoformat(v.replace('Z', '+00:00'))
        except ValueError:
            raise ValueError('date must be in ISO 8601 format')
        return v
