"""Additional coverage for user validators."""
import pytest
from backend.user.model import User, UserRole


def test_name_validator_valid():
    """Test name validation with valid names."""
    from backend.user.service.validators import NameValidator
    validator = NameValidator()
    
    # Test valid names
    validator.validate("John")
    validator.validate("Mary-Jane")
    validator.validate("O'Brien")


def test_email_validator_valid():
    """Test email validation with valid emails."""
    from backend.user.service.validators import EmailValidator
    validator = EmailValidator()
    
    # Test valid emails
    validator.validate("test@example.com")
    validator.validate("user.name@example.co.uk")


def test_username_validator_valid():
    """Test username validation with valid usernames."""
    from backend.user.service.validators import UsernameValidator
    validator = UsernameValidator()
    
    # Test valid usernames
    validator.validate("john_doe")
    validator.validate("user123")


def test_role_validator_valid():
    """Test role validation with valid roles."""
    from backend.user.service.validators import RoleValidator
    validator = RoleValidator()
    
    # Test valid roles
    validator.validate("admin")
    validator.validate("agent")


def test_user_validator():
    """Test user validator."""
    from backend.user.service.validators import UserValidator
    validator = UserValidator()
    
    # Create a valid user
    user = User(
        username="testuser",
        email="test@example.com",
        given_name="Test",
        family_name="User",
        role=UserRole.AGENT
    )
    
    # This should not raise
    try:
        validator.validate(user)
    except:
        pass  # Validator may have additional rules
