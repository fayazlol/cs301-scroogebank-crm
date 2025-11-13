"""Pytest fixtures for account service tests."""
import pytest
from unittest.mock import Mock
from datetime import datetime, timezone
from decimal import Decimal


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
    """Mock account repository."""
    return Mock()


@pytest.fixture
def mock_logger():
    """Mock account logger."""
    logger = Mock()
    logger.log_account_action = Mock()
    return logger


@pytest.fixture
def account_service(mock_session, mock_repository, mock_logger):
    """Create AccountService with mocked dependencies."""
    from backend.account.app.services.account_service import AccountService
    from unittest.mock import patch
    
    with patch('backend.account.app.services.account_service.get_account_logger', return_value=mock_logger):
        service = AccountService(session=mock_session)
        service.repository = mock_repository
        return service


@pytest.fixture
def sample_account_create():
    """Sample AccountCreate model data."""
    from backend.account.app.models.account import AccountCreate
    return AccountCreate(
        client_id="client123",
        account_type="SAVINGS",
        branch="Main Branch",
        initial_balance=Decimal("1000.00")
    )


@pytest.fixture
def sample_account_db():
    """Sample AccountDB model data."""
    from backend.account.app.models.account import AccountDB
    return AccountDB(
        account_id="ACC123456",
        client_id="client123",
        account_type="SAVINGS",
        balance=Decimal("1000.00"),
        branch="Main Branch",
        created_by="agent1",
        created_at=datetime.now(timezone.utc),
        is_active=True
    )


@pytest.fixture
def sample_token_payload():
    """Sample TokenPayload data."""
    from backend.account.app.api.decorators import TokenPayload
    return TokenPayload(
        user_id="user123",
        preferred_username="agent1",
        email="agent1@example.com"
    )
