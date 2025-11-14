"""Comprehensive coverage tests for user validators."""
import pytest
from backend.user.model import User, UserRole
from backend.user.service.validators import (
    NameValidator, EmailValidator, UsernameValidator, RoleValidator,
    ValidationChain, UserValidator, Validator
)
from backend.user.exceptions import InvalidUserDataError


class TestNameValidator:
    """Test NameValidator with both User objects and dicts."""
    
    def test_validate_user_with_valid_names(self):
        """Test validation of User object with valid names."""
        validator = NameValidator()
        user = User(
            username="test",
            email="test@example.com",
            given_name="John",
            family_name="Doe",
            role=UserRole.ADMIN
        )
        validator.validate(user)  # Should not raise
    
    def test_validate_dict_with_valid_names(self):
        """Test validation of dict with valid names."""
        validator = NameValidator()
        data = {'given_name': 'John', 'family_name': 'Doe'}
        validator.validate(data)  # Should not raise
    
    def test_validate_dict_with_given_name_only(self):
        """Test validation of dict with only given_name."""
        validator = NameValidator()
        data = {'given_name': 'John'}
        validator.validate(data)  # Should not raise
    
    def test_validate_dict_with_family_name_only(self):
        """Test validation of dict with only family_name."""
        validator = NameValidator()
        data = {'family_name': 'Doe'}
        validator.validate(data)  # Should not raise
    
    def test_validate_dict_with_empty_given_name(self):
        """Test validation fails for dict with empty given_name."""
        validator = NameValidator()
        data = {'given_name': ''}
        with pytest.raises(InvalidUserDataError, match="Given name is required"):
            validator.validate(data)
    
    def test_validate_dict_with_whitespace_family_name(self):
        """Test validation fails for dict with whitespace-only family_name."""
        validator = NameValidator()
        data = {'family_name': '  '}
        with pytest.raises(InvalidUserDataError, match="Family name is required"):
            validator.validate(data)
    
    def test_validate_dict_with_none_given_name(self):
        """Test validation fails for dict with None given_name."""
        validator = NameValidator()
        data = {'given_name': None}
        with pytest.raises(InvalidUserDataError, match="Given name is required"):
            validator.validate(data)


class TestEmailValidator:
    """Test EmailValidator with both User objects and dicts."""
    
    def test_validate_user_with_valid_email(self):
        """Test validation of User object with valid email."""
        validator = EmailValidator()
        user = User(
            username="test",
            email="test@example.com",
            given_name="John",
            family_name="Doe",
            role=UserRole.ADMIN
        )
        validator.validate(user)  # Should not raise
    
    def test_validate_dict_with_valid_email(self):
        """Test validation of dict with valid email."""
        validator = EmailValidator()
        data = {'email': 'user@domain.com'}
        validator.validate(data)  # Should not raise
    
    def test_validate_dict_with_invalid_email_empty(self):
        """Test validation fails for dict with empty email."""
        validator = EmailValidator()
        data = {'email': ''}
        with pytest.raises(InvalidUserDataError, match="Valid email address is required"):
            validator.validate(data)
    
    def test_validate_dict_with_invalid_email_no_at(self):
        """Test validation fails for dict with email missing @."""
        validator = EmailValidator()
        data = {'email': 'invalidemail'}
        with pytest.raises(InvalidUserDataError, match="Valid email address is required"):
            validator.validate(data)
    
    def test_validate_dict_with_none_email(self):
        """Test validation fails for dict with None email."""
        validator = EmailValidator()
        data = {'email': None}
        with pytest.raises(InvalidUserDataError, match="Valid email address is required"):
            validator.validate(data)
    
    def test_validate_dict_without_email(self):
        """Test validation passes for dict without email field."""
        validator = EmailValidator()
        data = {'username': 'test'}
        validator.validate(data)  # Should not raise (email field not present)


class TestUsernameValidator:
    """Test UsernameValidator with User objects."""
    
    def test_validate_user_with_valid_username(self):
        """Test validation of User object with valid username."""
        validator = UsernameValidator()
        user = User(
            username="john_doe123",
            email="test@example.com",
            given_name="John",
            family_name="Doe",
            role=UserRole.ADMIN
        )
        validator.validate(user)  # Should not raise
    
    def test_validate_user_with_valid_username_special_chars(self):
        """Test validation of User with username containing allowed special chars."""
        validator = UsernameValidator()
        user = User(
            username="user+=,.@-",
            email="test@example.com",
            given_name="John",
            family_name="Doe",
            role=UserRole.ADMIN
        )
        validator.validate(user)  # Should not raise
    
    def test_validate_user_with_invalid_username_with_space(self):
        """Test validation fails for dict with username containing space."""
        validator = UsernameValidator()
        # Create user first, then manually set invalid username for validation test
        user = User(
            username="validname",
            email="test@example.com",
            given_name="John",
            family_name="Doe",
            role=UserRole.ADMIN
        )
        # Manually set invalid username to bypass Pydantic
        object.__setattr__(user, 'username', 'john doe')
        with pytest.raises(InvalidUserDataError, match="Username may contain"):
            validator.validate(user)


class TestRoleValidator:
    """Test RoleValidator with both User objects and dicts."""
    
    def test_validate_user_with_admin_role(self):
        """Test validation of User object with admin role."""
        validator = RoleValidator()
        user = User(
            username="test",
            email="test@example.com",
            given_name="John",
            family_name="Doe",
            role=UserRole.ADMIN
        )
        validator.validate(user)  # Should not raise
    
    def test_validate_user_with_agent_role(self):
        """Test validation of User object with agent role."""
        validator = RoleValidator()
        user = User(
            username="test",
            email="test@example.com",
            given_name="John",
            family_name="Doe",
            role=UserRole.AGENT
        )
        validator.validate(user)  # Should not raise
    
    def test_validate_dict_with_valid_role(self):
        """Test validation of dict with valid role."""
        validator = RoleValidator()
        data = {'role': 'admin'}
        validator.validate(data)  # Should not raise
    
    def test_validate_dict_with_invalid_role(self):
        """Test validation fails for dict with invalid role."""
        validator = RoleValidator()
        data = {'role': 'customer'}
        with pytest.raises(InvalidUserDataError, match="Role must be"):
            validator.validate(data)
    
    def test_validate_dict_with_empty_role(self):
        """Test validation fails for dict with empty role."""
        validator = RoleValidator()
        data = {'role': ''}
        with pytest.raises(InvalidUserDataError, match="Role must be"):
            validator.validate(data)
    
    def test_validate_dict_with_none_role(self):
        """Test validation fails for dict with None role."""
        validator = RoleValidator()
        data = {'role': None}
        with pytest.raises(InvalidUserDataError, match="Role must be"):
            validator.validate(data)
    
    def test_validate_dict_without_role(self):
        """Test validation passes for dict without role field."""
        validator = RoleValidator()
        data = {'username': 'test'}
        validator.validate(data)  # Should not raise (role field not present)


class TestValidationChain:
    """Test ValidationChain with multiple validators."""
    
    def test_chain_initialization_with_empty_list(self):
        """Test that chain raises error when initialized with empty list."""
        with pytest.raises(ValueError, match="At least one validator is required"):
            ValidationChain([])
    
    def test_chain_executes_all_validators(self):
        """Test that chain executes all validators in order."""
        validator1 = NameValidator()
        validator2 = EmailValidator()
        chain = ValidationChain([validator1, validator2])
        
        # Valid data should pass all validators
        user = User(
            username="test",
            email="test@example.com",
            given_name="John",
            family_name="Doe",
            role=UserRole.ADMIN
        )
        chain.validate(user)  # Should not raise
    
    def test_chain_stops_on_first_failure(self):
        """Test that chain stops when first validator fails."""
        validator1 = NameValidator()
        validator2 = EmailValidator()
        chain = ValidationChain([validator1, validator2])
        
        # Invalid given_name should fail at first validator
        data = {'given_name': '', 'email': 'test@example.com'}
        with pytest.raises(InvalidUserDataError, match="Given name is required"):
            chain.validate(data)
    
    def test_add_validator_to_chain(self):
        """Test adding a validator to existing chain."""
        validator1 = NameValidator()
        chain = ValidationChain([validator1])
        
        # Add email validator
        validator2 = EmailValidator()
        chain.add_validator(validator2)
        
        # Invalid email should now be caught
        data = {'given_name': 'John', 'email': 'invalid'}
        with pytest.raises(InvalidUserDataError, match="Valid email address is required"):
            chain.validate(data)
    
    def test_chain_with_three_validators(self):
        """Test chain with three validators."""
        validator1 = NameValidator()
        validator2 = EmailValidator()
        validator3 = RoleValidator()
        chain = ValidationChain([validator1, validator2, validator3])
        
        # Valid data should pass all three
        data = {
            'given_name': 'John',
            'family_name': 'Doe',
            'email': 'john@example.com',
            'role': 'admin'
        }
        chain.validate(data)  # Should not raise


class TestUserValidator:
    """Test UserValidator for user creation and updates."""
    
    def test_validate_user_data_with_valid_user(self):
        """Test validation of valid user for creation."""
        validator = UserValidator()
        user = User(
            username="john_doe",
            email="john@example.com",
            given_name="John",
            family_name="Doe",
            role=UserRole.ADMIN
        )
        validator.validate_user_data(user)  # Should not raise
    
    def test_validate_update_data_with_valid_dict(self):
        """Test validation of valid update data."""
        validator = UserValidator()
        data = {
            'given_name': 'Jane',
            'family_name': 'Smith',
            'email': 'jane@example.com',
            'role': 'agent'
        }
        validator.validate_update_data(data)  # Should not raise
    
    def test_validate_update_data_with_partial_dict(self):
        """Test validation of partial update data."""
        validator = UserValidator()
        data = {'email': 'newemail@example.com'}
        validator.validate_update_data(data)  # Should not raise
    
    def test_validate_update_data_fails_on_invalid_email(self):
        """Test that update validation fails on invalid email."""
        validator = UserValidator()
        data = {'email': 'invalidemail'}
        with pytest.raises(InvalidUserDataError, match="Valid email address is required"):
            validator.validate_update_data(data)
    
    def test_validate_update_data_fails_on_invalid_role(self):
        """Test that update validation fails on invalid role."""
        validator = UserValidator()
        data = {'role': 'invalid_role'}
        with pytest.raises(InvalidUserDataError, match="Role must be"):
            validator.validate_update_data(data)
    
    def test_register_create_validator(self):
        """Test registering a custom validator for creation chain."""
        validator = UserValidator()
        custom_validator = RoleValidator()
        validator.register_create_validator(custom_validator)
        # The custom validator should now be part of the chain
    
    def test_register_update_validator(self):
        """Test registering a custom validator for update chain."""
        validator = UserValidator()
        custom_validator = EmailValidator()
        validator.register_update_validator(custom_validator)
