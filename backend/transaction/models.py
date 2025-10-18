from pydantic import BaseModel, validator, Field
from datetime import datetime, timezone
from typing import Optional
from decimal import Decimal, InvalidOperation
from enum import Enum
import uuid

class TransactionType(str, Enum):
    DEPOSIT = "deposit"
    WITHDRAWAL = "withdrawal"
    TRANSFER = "transfer"

class TransactionStatus(str, Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"

class Transaction(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    account_id: str
    client_id: str
    transaction_type: TransactionType
    amount: Decimal
    currency: str
    transaction_date: datetime
    status: TransactionStatus = TransactionStatus.PENDING
    reference: Optional[str] = None

    @validator('transaction_date', pre=True)
    def ensure_datetime(cls, v):
        if isinstance(v, str):
            try:
                dt = datetime.fromisoformat(v)
            except Exception:
                dt = datetime.strptime(v, '%Y-%m-%d %H:%M:%S')
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt
        return v

    @validator('amount', pre=True)
    def to_decimal(cls, v):
        try:
            return Decimal(str(v))
        except InvalidOperation:
            raise ValueError("amount must be a valid decimal")

    def to_dict(self):
        d = self.dict()
        d['transaction_type'] = self.transaction_type.value
        d['status'] = self.status.value
        d['amount'] = str(self.amount)
        d['transaction_date'] = self.transaction_date.isoformat()
        return d

    @classmethod
    def from_file_line(cls, line: str):
        """Parse a line from transaction file into Transaction object"""
        fields = line.strip().split(',')
        
        # Parse enum fields
        tx_type = TransactionType(fields[3].strip().lower())
        status_str = fields[8].strip().lower() if len(fields) > 8 and fields[8].strip() else "pending"
        status = TransactionStatus(status_str)
        
        # Parse amount
        try:
            amount = Decimal(fields[4])
        except (InvalidOperation, IndexError):
            amount = Decimal("0")
        
        # Parse datetime
        tx_date = datetime.strptime(fields[6].strip(), '%Y-%m-%d %H:%M:%S')
        if tx_date.tzinfo is None:
            tx_date = tx_date.replace(tzinfo=timezone.utc)
        
        payload = {
            'id': fields[0].strip(),
            'account_id': fields[1].strip(),
            'client_id': fields[2].strip(),
            'transaction_type': tx_type,
            'amount': amount,
            'currency': fields[5].strip(),
            'transaction_date': tx_date,
            'status': status,
            'reference': fields[7].strip() if len(fields) > 7 and fields[7].strip() else None
        }
        
        return cls(**payload)
