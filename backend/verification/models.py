from dataclasses import dataclass
from datetime import datetime


@dataclass
class Document:
    client_id: int
    document_type: str
    file_path: str
    status: str = 'pending'
    verified_at: datetime = None

    def to_dict(self):
        return {
            'client_id': self.client_id,
            'document_type': self.document_type,
            'file_path': self.file_path,
            'status': self.status,
            'verified_at': self.verified_at.isoformat() if self.verified_at else None
        }
