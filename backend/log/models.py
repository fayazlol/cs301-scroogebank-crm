from dataclasses import dataclass
from datetime import datetime
import uuid


@dataclass
class LogEntry:
    action: str
    service: str
    data: dict
    timestamp: datetime = None
    log_id: str = None

    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.utcnow()
        if not self.log_id:
            self.log_id = str(uuid.uuid4())

    def to_dynamodb_item(self):
        return {
            'log_id': {'S': self.log_id},
            'timestamp': {'S': self.timestamp.isoformat()},
            'action': {'S': self.action},
            'service': {'S': self.service},
            # Convert dict to string for simplicity
            'data': {'S': str(self.data)}
        }
