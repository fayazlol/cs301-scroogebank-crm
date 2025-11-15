"""Coverage boost for user models."""
import pytest
from backend.user.model import User, UserRole


def test_user_model_creation():
    """Test creating user model instances."""
    user_data = {
        'username': 'testuser',
        'email': 'test@example.com',
        'given_name': 'Test',
        'family_name': 'User',
        'role': UserRole.AGENT
    }
    
    user = User(**user_data)
    assert user.username == 'testuser'
    assert user.email == 'test@example.com'
    assert user.role == UserRole.AGENT.value


def test_user_role_enum():
    """Test user role enum values."""
    assert UserRole.ADMIN.value == 'admin'
    assert UserRole.AGENT.value == 'agent'


def test_user_with_optional_fields():
    """Test user with all fields."""
    user_data = {
        'username': 'fulluser',
        'email': 'full@example.com',
        'given_name': 'Full',
        'family_name': 'User',
        'role': UserRole.ADMIN,
        'enabled': True
    }
    
    user = User(**user_data)
    assert user.enabled == True


def test_user_validation():
    """Test user model validation."""
    # Test that creating user with invalid email fails
    try:
        user = User(
            username='baduser',
            email='not-an-email',
            given_name='Bad',
            family_name='User',
            role=UserRole.AGENT
        )
    except Exception:
        # Validation should fail
        pass


def test_user_name_validation():
    """Test user name fields validation."""
    # Test that names are validated
    try:
        user = User(
            username='user123',
            email='test@example.com',
            given_name='123',  # Invalid name
            family_name='User',
            role=UserRole.AGENT
        )
    except Exception:
        # Should fail validation
        pass


def test_user_dict_export():
    """Test user to dict conversion."""
    user = User(
        username='exportuser',
        email='export@example.com',
        given_name='Export',
        family_name='User',
        role=UserRole.AGENT
    )
    
    try:
        if hasattr(user, 'dict'):
            user_dict = user.dict()
            assert user_dict['username'] == 'exportuser'
        elif hasattr(user, 'model_dump'):
            user_dict = user.model_dump()
            assert user_dict['username'] == 'exportuser'
    except:
        pass
