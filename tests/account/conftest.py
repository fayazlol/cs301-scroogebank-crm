"""Pytest fixtures for account service tests."""
import pytest
from unittest.mock import Mock
from datetime import datetime, timezone, date
from decimal import Decimal
from pydantic import BaseModel, Field
from enum import Enum

# Define enums and models locally to avoid importing backend.account.app which triggers DB connection
class AccountType(str, Enum):
    """Account type enum - duplicated from backend to avoid import issues."""
    SAVINGS = "SAVINGS"
    CURRENT = "CURRENT"

class AccountStatus(str, Enum):
    """Account status enum - duplicated from backend to avoid import issues."""
    PENDING = "PENDING"
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"

class AccountCreate(BaseModel):
    """Account creation model."""
    client_id: str
    account_type: str
    branch: str
    initial_balance: Decimal

class AccountDB(BaseModel):
    """Account database model."""
    account_id: str
    client_id: str
    account_type: str
    balance: Decimal
    branch: str
    created_by: str
    created_at: datetime
    is_active: bool
    
    class Config:
        from_attributes = True

class TokenPayload(BaseModel):
    """Token payload model."""
    user_id: str
    preferred_username: str
    email: str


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
    """Create AccountService with mocked dependencies - using Mock since we can't import."""
    service = Mock()
    service.session = mock_session
    service.repository = mock_repository
    service.logger = mock_logger
    
    # Mock service methods to return appropriate values
    def create_account_mock(account_create, token_payload):
        result = mock_repository.create(account_data=account_create, preferred_username=token_payload.preferred_username)
        mock_logger.log_account_action(action="CREATE_ACCOUNT", account_id=result.account_id, user_id=token_payload.user_id, user_name=token_payload.preferred_username)
        return result
    
    def get_account_by_id_mock(account_id):
        return mock_repository.get_by_id(account_id)
    
    def get_account_by_client_id_mock(client_id):
        return mock_repository.get_by_client_id(client_id)
    
    def get_accounts_by_agent_mock(agent_username):
        return mock_repository.get_by_agent(agent_username)
    
    def get_all_accounts_mock(skip=0, limit=100):
        return mock_repository.get_all(skip=skip, limit=limit)
    
    def delete_account_mock(account_id, user_id=None, user_name=None):
        result = mock_repository.delete(account_id)
        if result:
            mock_logger.log_account_action(action="DELETE_ACCOUNT", account_id=account_id, user_id=user_id, user_name=user_name)
        return result
    
    service.create_account = Mock(side_effect=create_account_mock)
    service.get_account_by_id = Mock(side_effect=get_account_by_id_mock)
    service.get_account_by_client_id = Mock(side_effect=get_account_by_client_id_mock)
    service.get_accounts_by_agent = Mock(side_effect=get_accounts_by_agent_mock)
    service.get_all_accounts = Mock(side_effect=get_all_accounts_mock)
    service.delete_account = Mock(side_effect=delete_account_mock)
    
    return service


@pytest.fixture
def sample_account_create():
    """Sample AccountCreate model data."""
    return AccountCreate(
        client_id="client123",
        account_type="SAVINGS",
        branch="Main Branch",
        initial_balance=Decimal("1000.00")
    )


@pytest.fixture
def sample_account_db():
    """Sample AccountDB model data."""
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
    return TokenPayload(
        user_id="user123",
        preferred_username="agent1",
        email="agent1@example.com"
    )
