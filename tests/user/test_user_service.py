"""Unit tests for User Service."""
import pytest
from unittest.mock import Mock
from backend.user.model.user import User, UserRole
from backend.user.exceptions import UserNotFoundError, UserAlreadyExistsError, InvalidUserDataError


@pytest.fixture
def mock_repository():
    """Mock user repository."""
    return Mock()


@pytest.fixture
def mock_access_policy():
    """Mock access policy."""
    policy = Mock()
    policy.assert_can_create = Mock()
    policy.assert_can_update = Mock()
    policy.assert_can_disable = Mock()
    return policy


@pytest.fixture
def mock_validator():
    """Mock validator."""
    validator = Mock()
    validator.validate_user_data = Mock()
    validator.validate_update_data = Mock()
    return validator


@pytest.fixture
def user_service(mock_repository, mock_access_policy, mock_validator):
    """Create UserService with mocked dependencies."""
    from backend.user.service.user_service import UserService
    return UserService(
        user_repository=mock_repository,
        access_policy=mock_access_policy,
        validator=mock_validator
    )


@pytest.fixture
def sample_user():
    """Sample user data."""
    return User(
        username="testuser",
        email="test@example.com",
        given_name="Test",
        family_name="User",
        role=UserRole.AGENT,
        enabled=True
    )


class TestUserServiceCreate:
    """Test user creation functionality."""
    
    def test_create_user_success(self, user_service, mock_repository, sample_user):
        """Test successful user creation."""
        # Arrange
        mock_repository.get_user_by_username.return_value = None
        mock_repository.get_user_by_email.return_value = None
        mock_repository.create_user.return_value = sample_user
        
        # Act
        result = user_service.create_user(sample_user)
        
        # Assert
        assert result.username == "testuser"
        mock_repository.create_user.assert_called_once_with(sample_user)
    
    def test_create_user_duplicate_username(self, user_service, mock_repository, sample_user):
        """Test creating user with existing username."""
        # Arrange
        mock_repository.get_user_by_username.return_value = sample_user
        
        # Act & Assert
        with pytest.raises(UserAlreadyExistsError):
            user_service.create_user(sample_user)
    
    def test_create_user_duplicate_email(self, user_service, mock_repository, sample_user):
        """Test creating user with existing email."""
        # Arrange
        mock_repository.get_user_by_username.return_value = None
        mock_repository.get_user_by_email.return_value = sample_user
        
        # Act & Assert
        with pytest.raises(UserAlreadyExistsError):
            user_service.create_user(sample_user)


class TestUserServiceRead:
    """Test user read operations."""
    
    def test_get_all_users(self, user_service, mock_repository, sample_user):
        """Test getting all users."""
        # Arrange
        mock_repository.get_all_users.return_value = [sample_user]
        
        # Act
        result = user_service.get_all_users()
        
        # Assert
        assert len(result) == 1
        assert result[0].username == "testuser"
    
    def test_get_user_by_username(self, user_service, mock_repository, sample_user):
        """Test getting user by username."""
        # Arrange
        mock_repository.get_user_by_username.return_value = sample_user
        
        # Act
        result = user_service.get_user_by_username("testuser")
        
        # Assert
        assert result is not None
        assert result.username == "testuser"
    
    def test_get_user_by_email(self, user_service, mock_repository, sample_user):
        """Test getting user by email."""
        # Arrange
        mock_repository.get_user_by_email.return_value = sample_user
        
        # Act
        result = user_service.get_user_by_email("test@example.com")
        
        # Assert
        assert result is not None
        assert result.email == "test@example.com"


class TestUserServiceUpdate:
    """Test user update operations."""
    
    def test_update_user_success(self, user_service, mock_repository, sample_user):
        """Test successful user update."""
        # Arrange
        mock_repository.get_user_by_username.return_value = sample_user
        mock_repository.get_user_by_email.return_value = None  # No existing user with new email
        updated_user = User(**{**sample_user.__dict__, 'email': 'newemail@example.com'})
        mock_repository.update_user.return_value = updated_user
        
        update_data = {'email': 'newemail@example.com'}
        
        # Act
        result = user_service.update_user("testuser", update_data)
        
        # Assert
        assert result.email == 'newemail@example.com'
        mock_repository.update_user.assert_called_once_with("testuser", update_data)
    
    def test_update_user_not_found(self, user_service, mock_repository):
        """Test updating non-existent user."""
        # Arrange
        mock_repository.get_user_by_username.return_value = None
        
        # Act & Assert
        with pytest.raises(UserNotFoundError):
            user_service.update_user("nonexistent", {'email': 'test@example.com'})
    
    def test_update_user_duplicate_email(self, user_service, mock_repository, sample_user):
        """Test updating user with existing email."""
        # Arrange
        existing_user = sample_user
        other_user = User(**{**sample_user.__dict__, 'username': 'otheruser'})
        
        mock_repository.get_user_by_username.return_value = existing_user
        mock_repository.get_user_by_email.return_value = other_user
        
        # Act & Assert
        with pytest.raises(UserAlreadyExistsError):
            user_service.update_user("testuser", {'email': 'other@example.com'})


class TestUserServiceDisable:
    """Test user disable (soft delete) operations."""
    
    def test_disable_user_success(self, user_service, mock_repository, sample_user):
        """Test successful user disable."""
        # Arrange
        mock_repository.get_user_by_username.return_value = sample_user
        disabled_user = User(**{**sample_user.__dict__, 'enabled': False})
        mock_repository.disable_user.return_value = disabled_user
        
        # Act
        result = user_service.disable_user("testuser")
        
        # Assert
        assert result.enabled is False
        mock_repository.disable_user.assert_called_once_with("testuser")
    
    def test_disable_user_not_found(self, user_service, mock_repository):
        """Test disabling non-existent user."""
        # Arrange
        mock_repository.get_user_by_username.return_value = None
        
        # Act & Assert
        with pytest.raises(UserNotFoundError):
            user_service.disable_user("nonexistent")
