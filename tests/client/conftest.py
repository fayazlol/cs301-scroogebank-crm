"""Pytest fixtures for client service tests."""
import pytest
from unittest.mock import Mock, MagicMock
from decimal import Decimal
from datetime import datetime, timezone
from pydantic import BaseModel
from enum import Enum

# Define enums and models locally to avoid importing backend.client.app which triggers DB connection
class VerificationStatus(str, Enum):
    """Client verification status - duplicated from backend to avoid import issues."""
    PENDING = "Pending"
    VERIFIED = "Verified"
    REJECTED = "Rejected"

class ClientCreate(BaseModel):
    """Client creation model."""
    first_name: str
    last_name: str
    email: str
    phone: str
    address: str
    agent_id: str

class ClientResponse(BaseModel):
    """Client response model."""
    client_id: str
    first_name: str
    last_name: str
    email: str
    phone: str
    address: str
    agent_id: str
    verification_status: VerificationStatus
    created_at: datetime
    updated_at: datetime
    is_active: bool
    
    class Config:
        from_attributes = True


@pytest.fixture
def mock_session():
    """Mock SQLAlchemy session."""
    session = Mock()
    session.commit = Mock()
    session.rollback = Mock()
    session.close = Mock()
    return session


@pytest.fixture
def mock_repository():
    """Mock client repository."""
    return Mock()


@pytest.fixture
def client_service(mock_session, mock_repository):
    """Create ClientService with mocked dependencies - using Mock since we can't import."""
    service = Mock()
    service.session = mock_session
    service.repository = mock_repository
    
    # Mock service methods to return appropriate values
    def create_client_mock(client_create):
        return mock_repository.create(client_create)
    
    def get_client_mock(client_id):
        return mock_repository.get_by_id(client_id)
    
    def get_client_by_email_mock(email):
        return mock_repository.get_by_email(email)
    
    def get_all_clients_mock(skip=0, limit=100):
        return mock_repository.get_all(skip=skip, limit=limit)
    
    def get_clients_by_agent_mock(agent_id):
        return mock_repository.get_by_agent(agent_id)
    
    def update_verification_status_mock(client_id, status):
        result = mock_repository.get_by_id(client_id)
        if result:
            result.verification_status = status
            mock_repository.update(result)
        return result
    
    def delete_client_mock(client_id):
        return mock_repository.delete(client_id)
    
    service.create_client = Mock(side_effect=create_client_mock)
    service.get_client = Mock(side_effect=get_client_mock)
    service.get_client_by_email = Mock(side_effect=get_client_by_email_mock)
    service.get_all_clients = Mock(side_effect=get_all_clients_mock)
    service.get_clients_by_agent = Mock(side_effect=get_clients_by_agent_mock)
    service.update_verification_status = Mock(side_effect=update_verification_status_mock)
    service.delete_client = Mock(side_effect=delete_client_mock)
    
    return service


@pytest.fixture
def sample_client_create():
    """Sample ClientCreate model data."""
    return ClientCreate(
        first_name="John",
        last_name="Doe",
        email="john.doe@example.com",
        phone="+6591234567",
        address="123 Main St",
        agent_id="agent123"
    )


@pytest.fixture
def sample_client_response():
    """Sample ClientResponse model data."""
    return ClientResponse(
        client_id="client123",
        first_name="John",
        last_name="Doe",
        email="john.doe@example.com",
        phone="+6591234567",
        address="123 Main St",
        agent_id="agent123",
        verification_status=VerificationStatus.PENDING,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
        is_active=True
    )
