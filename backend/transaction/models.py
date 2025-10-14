from dataclasses import dataclass
from datetime import datetime


@dataclass
class Transaction:
    account_id: int
    transaction_type: str
    amount: float
    timestamp: datetime
    reference: str
    status: str = 'pending'

    def to_dict(self):
        return {
            'account_id': self.account_id,
            'transaction_type': self.transaction_type,
            'amount': self.amount,
            'timestamp': self.timestamp.isoformat(),
            'reference': self.reference,
            'status': self.status
        }

    @classmethod
    def from_file_line(cls, line: str):
        """Parse a line from transaction file into Transaction object"""
        fields = line.strip().split(',')
        return cls(
            account_id=int(fields[0]),
            transaction_type=fields[1],
            amount=float(fields[2]),
            timestamp=datetime.strptime(fields[3], '%Y-%m-%d %H:%M:%S'),
            reference=fields[4]
        )
