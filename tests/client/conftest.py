"""Pytest fixtures for client service tests."""
import pytest
from unittest.mock import Mock, MagicMock
from decimal import Decimal
from datetime import datetime, timezone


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
    """Create ClientService with mocked dependencies."""
    from backend.client.app.services.client_service import ClientService
    return ClientService(session=mock_session, repository=mock_repository)


@pytest.fixture
def sample_client_create():
    """Sample ClientCreate model data."""
    from backend.client.app.models.client import ClientCreate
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
    from backend.client.app.models.client import ClientResponse
    from backend.client.app.models.enums import VerificationStatus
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
