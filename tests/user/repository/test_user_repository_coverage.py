import os
import pytest
from unittest.mock import MagicMock, patch, Mock
from botocore.exceptions import ClientError

# Test data constants
TEST_USER_POOL_ID = "us-east-1_TestPool123"
TEST_CLIENT_ID = "test-client-id-123"
TEST_USERNAME = "john.doe"
TEST_EMAIL = "john.doe@example.com"
TEST_SUB_ID = "sub-12345-67890"


@pytest.fixture
def mock_env_vars():
    """Set up environment variables for Cognito configuration."""
    with patch.dict(os.environ, {
        'COGNITO_USER_POOL_ID': TEST_USER_POOL_ID,
        'COGNITO_CLIENT_ID': TEST_CLIENT_ID
    }):
        yield


@pytest.fixture
def mock_cognito_client():
    """Mock boto3 Cognito client."""
    with patch('boto3.client') as mock_boto_client:
        mock_client = MagicMock()
        mock_boto_client.return_value = mock_client
        yield mock_client


def _create_cognito_user_data(username=TEST_USERNAME, email=TEST_EMAIL, sub_id=TEST_SUB_ID):
    """Helper to create mock Cognito user data."""
    return {
        'Username': username,
        'Enabled': True,
        'UserStatus': 'CONFIRMED',
        'Attributes': [
            {'Name': 'sub', 'Value': sub_id},
            {'Name': 'email', 'Value': email},
            {'Name': 'given_name', 'Value': 'John'},
            {'Name': 'family_name', 'Value': 'Doe'},
            {'Name': 'email_verified', 'Value': 'true'}
        ]
    }


def _create_admin_get_user_response(username=TEST_USERNAME, email=TEST_EMAIL, sub_id=TEST_SUB_ID, enabled=True):
    """Helper to create admin_get_user response."""
    return {
        'Username': username,
        'Enabled': enabled,
        'UserStatus': 'CONFIRMED',
        'UserAttributes': [
            {'Name': 'sub', 'Value': sub_id},
            {'Name': 'email', 'Value': email},
            {'Name': 'given_name', 'Value': 'John'},
            {'Name': 'family_name', 'Value': 'Doe'},
            {'Name': 'email_verified', 'Value': 'true'}
        ]
    }


def _create_groups_response(role='admin'):
    """Helper to create admin_list_groups_for_user response."""
    return {
        'Groups': [
            {'GroupName': role.capitalize()}
        ]
    }


class TestUserRepositoryInitialization:
    """Test UserRepository initialization and configuration."""
    
    def test_init_with_env_vars(self, mock_env_vars, mock_cognito_client):
        """Test initialization with environment variables set."""
        from backend.user.repository.user_repository import UserRepository
        
        repo = UserRepository()
        
        assert repo.user_pool_id == TEST_USER_POOL_ID
        assert repo.client_id == TEST_CLIENT_ID
        assert repo.cognito_client is not None
    
    def test_init_without_user_pool_id_raises_error(self, mock_cognito_client):
        """Test initialization fails without COGNITO_USER_POOL_ID."""
        from backend.user.repository.user_repository import UserRepository
        
        # Clear environment variable
        with patch.dict(os.environ, {'COGNITO_USER_POOL_ID': ''}, clear=True):
            with pytest.raises(ValueError, match="COGNITO_USER_POOL_ID environment variable is required"):
                UserRepository()
    
    def test_init_without_client_id_succeeds(self, mock_cognito_client):
        """Test initialization succeeds without CLIENT_ID (optional)."""
        from backend.user.repository.user_repository import UserRepository
        
        with patch.dict(os.environ, {'COGNITO_USER_POOL_ID': TEST_USER_POOL_ID, 'COGNITO_CLIENT_ID': ''}, clear=False):
            repo = UserRepository()
            assert repo.user_pool_id == TEST_USER_POOL_ID
            # CLIENT_ID may be set from environment, just check it exists
            assert hasattr(repo, 'client_id')


class TestGetAllUsers:
    """Test get_all_users method."""
    
    def test_get_all_users_success(self, mock_env_vars, mock_cognito_client):
        """Test retrieving all users with pagination."""
        from backend.user.repository.user_repository import UserRepository
        
        # Mock paginator
        mock_paginator = MagicMock()
        mock_cognito_client.get_paginator.return_value = mock_paginator
        
        # Mock pagination responses
        page1_users = [_create_cognito_user_data('user1', 'user1@example.com', 'sub1')]
        page2_users = [_create_cognito_user_data('user2', 'user2@example.com', 'sub2')]
        
        mock_paginator.paginate.return_value = [
            {'Users': page1_users},
            {'Users': page2_users}
        ]
        
        # Mock group responses for role retrieval
        mock_cognito_client.admin_list_groups_for_user.return_value = _create_groups_response('admin')
        
        repo = UserRepository()
        users = repo.get_all_users(root_admin_id='test-root-admin-id')
        
        assert len(users) == 2
        assert users[0].username == 'user1'
        assert users[1].username == 'user2'
        mock_cognito_client.get_paginator.assert_called_once_with('list_users')
    
    def test_get_all_users_empty(self, mock_env_vars, mock_cognito_client):
        """Test get_all_users with no users."""
        from backend.user.repository.user_repository import UserRepository
        
        mock_paginator = MagicMock()
        mock_cognito_client.get_paginator.return_value = mock_paginator
        mock_paginator.paginate.return_value = [{'Users': []}]
        
        repo = UserRepository()
        users = repo.get_all_users(root_admin_id='test-root-admin-id')
        
        assert users == []
    
    def test_get_all_users_client_error(self, mock_env_vars, mock_cognito_client):
        """Test get_all_users handles Cognito errors."""
        from backend.user.repository.user_repository import UserRepository
        from backend.user.exceptions import UserNotFoundError
        
        mock_paginator = MagicMock()
        mock_cognito_client.get_paginator.return_value = mock_paginator
        mock_paginator.paginate.side_effect = ClientError(
            {'Error': {'Code': 'InternalErrorException', 'Message': 'Internal error'}},
            'ListUsers'
        )
        
        repo = UserRepository()
        
        with pytest.raises(UserNotFoundError, match="Error retrieving all users"):
            repo.get_all_users(root_admin_id='test-root-admin-id')
    
    def test_get_all_users_skips_invalid_user_data(self, mock_env_vars, mock_cognito_client):
        """Test get_all_users skips users with invalid data."""
        from backend.user.repository.user_repository import UserRepository
        
        mock_paginator = MagicMock()
        mock_cognito_client.get_paginator.return_value = mock_paginator
        
        # One valid user, one invalid (missing attributes)
        valid_user = _create_cognito_user_data('user1', 'user1@example.com', 'sub1')
        invalid_user = {'Username': 'invalid_user', 'Enabled': True, 'Attributes': []}
        
        mock_paginator.paginate.return_value = [
            {'Users': [valid_user, invalid_user]}
        ]
        
        mock_cognito_client.admin_list_groups_for_user.return_value = _create_groups_response('admin')
        
        repo = UserRepository()
        users = repo.get_all_users(root_admin_id='test-root-admin-id')
        
        # Only valid user is returned
        assert len(users) == 1
        assert users[0].username == 'user1'


class TestGetUserByUsername:
    """Test get_user_by_username method."""
    
    def test_get_user_by_username_success(self, mock_env_vars, mock_cognito_client):
        """Test retrieving user by username."""
        from backend.user.repository.user_repository import UserRepository
        
        mock_cognito_client.admin_get_user.return_value = _create_admin_get_user_response()
        mock_cognito_client.admin_list_groups_for_user.return_value = _create_groups_response('admin')
        
        repo = UserRepository()
        user = repo.get_user_by_username(TEST_USERNAME)
        
        assert user is not None
        assert user.username == TEST_USERNAME
        assert user.email == TEST_EMAIL
        assert user.role == 'admin'
        mock_cognito_client.admin_get_user.assert_called_once_with(
            UserPoolId=TEST_USER_POOL_ID,
            Username=TEST_USERNAME
        )
    
    def test_get_user_by_username_not_found(self, mock_env_vars, mock_cognito_client):
        """Test get_user_by_username returns None when user not found."""
        from backend.user.repository.user_repository import UserRepository
        
        mock_cognito_client.admin_get_user.side_effect = ClientError(
            {'Error': {'Code': 'UserNotFoundException', 'Message': 'User not found'}},
            'AdminGetUser'
        )
        
        repo = UserRepository()
        user = repo.get_user_by_username('nonexistent')
        
        assert user is None
    
    def test_get_user_by_username_other_error(self, mock_env_vars, mock_cognito_client):
        """Test get_user_by_username raises exception for other errors."""
        from backend.user.repository.user_repository import UserRepository
        from backend.user.exceptions import UserNotFoundError
        
        mock_cognito_client.admin_get_user.side_effect = ClientError(
            {'Error': {'Code': 'InternalErrorException', 'Message': 'Internal error'}},
            'AdminGetUser'
        )
        
        repo = UserRepository()
        
        with pytest.raises(UserNotFoundError, match="Error retrieving user"):
            repo.get_user_by_username(TEST_USERNAME)


class TestGetUserByEmail:
    """Test get_user_by_email method."""
    
    def test_get_user_by_email_success(self, mock_env_vars, mock_cognito_client):
        """Test retrieving user by email."""
        from backend.user.repository.user_repository import UserRepository
        
        user_data = _create_cognito_user_data()
        mock_cognito_client.list_users.return_value = {'Users': [user_data]}
        mock_cognito_client.admin_list_groups_for_user.return_value = _create_groups_response('agent')
        
        repo = UserRepository()
        user = repo.get_user_by_email(TEST_EMAIL)
        
        assert user is not None
        assert user.email == TEST_EMAIL
        assert user.username == TEST_USERNAME
        assert user.role == 'agent'
        mock_cognito_client.list_users.assert_called_once_with(
            UserPoolId=TEST_USER_POOL_ID,
            Filter=f'email = "{TEST_EMAIL.lower()}"',
            Limit=1
        )
    
    def test_get_user_by_email_not_found(self, mock_env_vars, mock_cognito_client):
        """Test get_user_by_email returns None when no users found."""
        from backend.user.repository.user_repository import UserRepository
        
        mock_cognito_client.list_users.return_value = {'Users': []}
        
        repo = UserRepository()
        user = repo.get_user_by_email('nonexistent@example.com')
        
        assert user is None
    
    def test_get_user_by_email_client_error(self, mock_env_vars, mock_cognito_client):
        """Test get_user_by_email handles Cognito errors."""
        from backend.user.repository.user_repository import UserRepository
        from backend.user.exceptions import UserNotFoundError
        
        mock_cognito_client.list_users.side_effect = ClientError(
            {'Error': {'Code': 'InternalErrorException', 'Message': 'Internal error'}},
            'ListUsers'
        )
        
        repo = UserRepository()
        
        with pytest.raises(UserNotFoundError, match="Error retrieving user"):
            repo.get_user_by_email(TEST_EMAIL)
    
    def test_get_user_by_email_user_not_found_exception(self, mock_env_vars, mock_cognito_client):
        """Test get_user_by_email returns None for UserNotFoundException."""
        from backend.user.repository.user_repository import UserRepository
        
        mock_cognito_client.list_users.side_effect = ClientError(
            {'Error': {'Code': 'UserNotFoundException', 'Message': 'User not found'}},
            'ListUsers'
        )
        
        repo = UserRepository()
        user = repo.get_user_by_email(TEST_EMAIL)
        
        assert user is None


class TestCreateUser:
    """Test create_user method."""
    
    def test_create_user_success(self, mock_env_vars, mock_cognito_client):
        """Test creating a new user."""
        from backend.user.repository.user_repository import UserRepository
        from backend.user.model.user import User
        
        new_user = User(
            username='jane.smith',
            email='jane.smith@example.com',
            given_name='Jane',
            family_name='Smith',
            role='agent'
        )
        
        mock_cognito_client.admin_create_user.return_value = {
            'User': {
                'Username': 'jane.smith',
                'Attributes': [
                    {'Name': 'sub', 'Value': 'new-sub-123'},
                    {'Name': 'email', 'Value': 'jane.smith@example.com'},
                    {'Name': 'given_name', 'Value': 'Jane'},
                    {'Name': 'family_name', 'Value': 'Smith'}
                ]
            }
        }
        
        repo = UserRepository()
        created_user = repo.create_user(new_user)
        
        assert created_user.id == 'new-sub-123'
        assert created_user.username == 'jane.smith'
        assert created_user.email == 'jane.smith@example.com'
        
        mock_cognito_client.admin_create_user.assert_called_once_with(
            UserPoolId=TEST_USER_POOL_ID,
            Username='jane.smith',
            UserAttributes=[
                {'Name': 'email', 'Value': 'jane.smith@example.com'},
                {'Name': 'given_name', 'Value': 'Jane'},
                {'Name': 'family_name', 'Value': 'Smith'},
                {'Name': 'email_verified', 'Value': 'true'}
            ],
            DesiredDeliveryMediums=['EMAIL']
        )
        mock_cognito_client.admin_add_user_to_group.assert_called_once()
    
    def test_create_user_duplicate_username(self, mock_env_vars, mock_cognito_client):
        """Test creating user with duplicate username."""
        from backend.user.repository.user_repository import UserRepository
        from backend.user.model.user import User
        from backend.user.exceptions import UserAlreadyExistsError
        
        new_user = User(
            username='existing.user',
            email='new@example.com',
            given_name='New',
            family_name='User',
            role='agent'
        )
        
        mock_cognito_client.admin_create_user.side_effect = ClientError(
            {'Error': {'Code': 'UsernameExistsException', 'Message': 'User exists'}},
            'AdminCreateUser'
        )
        
        repo = UserRepository()
        
        with pytest.raises(UserAlreadyExistsError, match="User with username existing.user already exists"):
            repo.create_user(new_user)
    
    def test_create_user_duplicate_email(self, mock_env_vars, mock_cognito_client):
        """Test creating user with duplicate email."""
        from backend.user.repository.user_repository import UserRepository
        from backend.user.model.user import User
        from backend.user.exceptions import UserAlreadyExistsError
        
        new_user = User(
            username='new.user',
            email='existing@example.com',
            given_name='New',
            family_name='User',
            role='agent'
        )
        
        mock_cognito_client.admin_create_user.side_effect = ClientError(
            {'Error': {'Code': 'EmailExistsException', 'Message': 'Email exists'}},
            'AdminCreateUser'
        )
        
        repo = UserRepository()
        
        with pytest.raises(UserAlreadyExistsError, match="User with email existing@example.com already exists"):
            repo.create_user(new_user)
    
    def test_create_user_other_error(self, mock_env_vars, mock_cognito_client):
        """Test create_user handles other Cognito errors."""
        from backend.user.repository.user_repository import UserRepository
        from backend.user.model.user import User
        from backend.user.exceptions import InvalidUserDataError
        
        new_user = User(
            username='test.user',
            email='test@example.com',
            given_name='Test',
            family_name='User',
            role='agent'
        )
        
        mock_cognito_client.admin_create_user.side_effect = ClientError(
            {'Error': {'Code': 'InvalidParameterException', 'Message': 'Invalid parameter'}},
            'AdminCreateUser'
        )
        
        repo = UserRepository()
        
        with pytest.raises(InvalidUserDataError, match="Failed to create user"):
            repo.create_user(new_user)


class TestUpdateUser:
    """Test update_user method."""
    
    def test_update_user_attributes(self, mock_env_vars, mock_cognito_client):
        """Test updating user attributes."""
        from backend.user.repository.user_repository import UserRepository
        
        update_data = {
            'given_name': 'Jonathan',
            'family_name': 'Doeson',
            'email': 'jonathan.doeson@example.com'
        }
        
        updated_response = _create_admin_get_user_response(
            username=TEST_USERNAME,
            email='jonathan.doeson@example.com'
        )
        mock_cognito_client.admin_get_user.return_value = updated_response
        mock_cognito_client.admin_list_groups_for_user.return_value = _create_groups_response('admin')
        
        repo = UserRepository()
        updated_user = repo.update_user(TEST_USERNAME, update_data)
        
        assert updated_user.email == 'jonathan.doeson@example.com'
        
        mock_cognito_client.admin_update_user_attributes.assert_called_once_with(
            UserPoolId=TEST_USER_POOL_ID,
            Username=TEST_USERNAME,
            UserAttributes=[
                {'Name': 'given_name', 'Value': 'Jonathan'},
                {'Name': 'family_name', 'Value': 'Doeson'},
                {'Name': 'email', 'Value': 'jonathan.doeson@example.com'}
            ]
        )
    
    def test_update_user_role(self, mock_env_vars, mock_cognito_client):
        """Test updating user role."""
        from backend.user.repository.user_repository import UserRepository
        
        update_data = {'role': 'agent'}
        
        # Mock current groups
        mock_cognito_client.admin_list_groups_for_user.side_effect = [
            _create_groups_response('admin'),  # For _update_user_role to get current groups
            _create_groups_response('agent'),  # For final get_user_by_username call
        ]
        
        mock_cognito_client.admin_get_user.return_value = _create_admin_get_user_response()
        
        repo = UserRepository()
        updated_user = repo.update_user(TEST_USERNAME, update_data)
        
        # Should remove from old group and add to new group
        mock_cognito_client.admin_remove_user_from_group.assert_called_once_with(
            UserPoolId=TEST_USER_POOL_ID,
            Username=TEST_USERNAME,
            GroupName='Admin'
        )
        mock_cognito_client.admin_add_user_to_group.assert_called_once()
    
    def test_update_user_not_found(self, mock_env_vars, mock_cognito_client):
        """Test updating non-existent user."""
        from backend.user.repository.user_repository import UserRepository
        from backend.user.exceptions import UserNotFoundError
        
        mock_cognito_client.admin_update_user_attributes.side_effect = ClientError(
            {'Error': {'Code': 'UserNotFoundException', 'Message': 'User not found'}},
            'AdminUpdateUserAttributes'
        )
        
        repo = UserRepository()
        
        with pytest.raises(UserNotFoundError, match="User .* not found"):
            repo.update_user('nonexistent', {'given_name': 'Test'})
    
    def test_update_user_other_error(self, mock_env_vars, mock_cognito_client):
        """Test update_user handles other errors."""
        from backend.user.repository.user_repository import UserRepository
        from backend.user.exceptions import InvalidUserDataError
        
        mock_cognito_client.admin_update_user_attributes.side_effect = ClientError(
            {'Error': {'Code': 'InvalidParameterException', 'Message': 'Invalid parameter'}},
            'AdminUpdateUserAttributes'
        )
        
        repo = UserRepository()
        
        with pytest.raises(InvalidUserDataError, match="Failed to update user"):
            repo.update_user(TEST_USERNAME, {'given_name': 'Test'})
    
    def test_update_user_no_attributes(self, mock_env_vars, mock_cognito_client):
        """Test updating user with no attribute changes."""
        from backend.user.repository.user_repository import UserRepository
        
        # Only update role
        update_data = {'role': 'agent'}
        
        mock_cognito_client.admin_list_groups_for_user.side_effect = [
            _create_groups_response('admin'),
            _create_groups_response('agent'),
        ]
        mock_cognito_client.admin_get_user.return_value = _create_admin_get_user_response()
        
        repo = UserRepository()
        repo.update_user(TEST_USERNAME, update_data)
        
        # Should NOT call admin_update_user_attributes (no attributes to update)
        mock_cognito_client.admin_update_user_attributes.assert_not_called()


class TestDisableUser:
    """Test disable_user method."""
    
    def test_disable_user_success(self, mock_env_vars, mock_cognito_client):
        """Test disabling a user."""
        from backend.user.repository.user_repository import UserRepository
        
        disabled_response = _create_admin_get_user_response(enabled=False)
        mock_cognito_client.admin_get_user.return_value = disabled_response
        mock_cognito_client.admin_list_groups_for_user.return_value = _create_groups_response('admin')
        
        repo = UserRepository()
        disabled_user = repo.disable_user(TEST_USERNAME)
        
        assert disabled_user.enabled is False
        mock_cognito_client.admin_disable_user.assert_called_once_with(
            UserPoolId=TEST_USER_POOL_ID,
            Username=TEST_USERNAME
        )
    
    def test_disable_user_not_found(self, mock_env_vars, mock_cognito_client):
        """Test disabling non-existent user."""
        from backend.user.repository.user_repository import UserRepository
        from backend.user.exceptions import UserNotFoundError
        
        mock_cognito_client.admin_disable_user.side_effect = ClientError(
            {'Error': {'Code': 'UserNotFoundException', 'Message': 'User not found'}},
            'AdminDisableUser'
        )
        
        repo = UserRepository()
        
        with pytest.raises(UserNotFoundError, match="User .* not found"):
            repo.disable_user('nonexistent')
    
    def test_disable_user_other_error(self, mock_env_vars, mock_cognito_client):
        """Test disable_user handles other errors."""
        from backend.user.repository.user_repository import UserRepository
        from backend.user.exceptions import InvalidUserDataError
        
        mock_cognito_client.admin_disable_user.side_effect = ClientError(
            {'Error': {'Code': 'InternalErrorException', 'Message': 'Internal error'}},
            'AdminDisableUser'
        )
        
        repo = UserRepository()
        
        with pytest.raises(InvalidUserDataError, match="Failed to disable user"):
            repo.disable_user(TEST_USERNAME)


class TestResetPassword:
    """Test reset_password method."""
    
    def test_reset_password_not_implemented(self, mock_env_vars, mock_cognito_client):
        """Test reset_password raises NotImplementedError."""
        from backend.user.repository.user_repository import UserRepository
        
        repo = UserRepository()
        
        with pytest.raises(NotImplementedError, match="Password reset is handled by Cognito Hosted UI"):
            repo.reset_password(TEST_EMAIL)


class TestHelperMethods:
    """Test private helper methods."""
    
    def test_cognito_response_to_user(self, mock_env_vars, mock_cognito_client):
        """Test _cognito_response_to_user conversion."""
        from backend.user.repository.user_repository import UserRepository
        
        response = _create_admin_get_user_response(enabled=True)
        mock_cognito_client.admin_list_groups_for_user.return_value = _create_groups_response('admin')
        
        repo = UserRepository()
        user = repo._cognito_response_to_user(response)
        
        assert user.id == TEST_SUB_ID
        assert user.username == TEST_USERNAME
        assert user.email == TEST_EMAIL
        assert user.given_name == 'John'
        assert user.family_name == 'Doe'
        assert user.role == 'admin'
        assert user.enabled is True
    
    def test_cognito_user_data_to_user(self, mock_env_vars, mock_cognito_client):
        """Test _cognito_user_data_to_user conversion."""
        from backend.user.repository.user_repository import UserRepository
        
        user_data = _create_cognito_user_data()
        mock_cognito_client.admin_list_groups_for_user.return_value = _create_groups_response('agent')
        
        repo = UserRepository()
        user = repo._cognito_user_data_to_user(user_data)
        
        assert user is not None
        assert user.username == TEST_USERNAME
        assert user.role == 'agent'
    
    def test_cognito_user_data_to_user_invalid(self, mock_env_vars, mock_cognito_client):
        """Test _cognito_user_data_to_user returns None for invalid data."""
        from backend.user.repository.user_repository import UserRepository
        
        # Missing required attributes
        invalid_data = {'Username': 'test', 'Enabled': True}
        
        repo = UserRepository()
        user = repo._cognito_user_data_to_user(invalid_data)
        
        assert user is None
    
    def test_get_user_role_success(self, mock_env_vars, mock_cognito_client):
        """Test _get_user_role retrieval."""
        from backend.user.repository.user_repository import UserRepository
        
        mock_cognito_client.admin_list_groups_for_user.return_value = _create_groups_response('admin')
        
        repo = UserRepository()
        role = repo._get_user_role(TEST_USERNAME)
        
        assert role == 'admin'
    
    def test_get_user_role_no_groups(self, mock_env_vars, mock_cognito_client):
        """Test _get_user_role raises error when user has no groups."""
        from backend.user.repository.user_repository import UserRepository
        from backend.user.exceptions import InvalidUserDataError
        
        mock_cognito_client.admin_list_groups_for_user.return_value = {'Groups': []}
        
        repo = UserRepository()
        
        with pytest.raises(InvalidUserDataError, match="User .* has no role assigned"):
            repo._get_user_role(TEST_USERNAME)
    
    def test_get_user_role_invalid_role(self, mock_env_vars, mock_cognito_client):
        """Test _get_user_role raises error for invalid role."""
        from backend.user.repository.user_repository import UserRepository
        from backend.user.exceptions import InvalidUserDataError
        
        mock_cognito_client.admin_list_groups_for_user.return_value = {
            'Groups': [{'GroupName': 'InvalidRole'}]
        }
        
        repo = UserRepository()
        
        with pytest.raises(InvalidUserDataError, match="User .* has invalid role"):
            repo._get_user_role(TEST_USERNAME)
    
    def test_get_user_role_client_error(self, mock_env_vars, mock_cognito_client):
        """Test _get_user_role handles Cognito errors."""
        from backend.user.repository.user_repository import UserRepository
        from backend.user.exceptions import InvalidUserDataError
        
        mock_cognito_client.admin_list_groups_for_user.side_effect = ClientError(
            {'Error': {'Code': 'InternalErrorException', 'Message': 'Internal error'}},
            'AdminListGroupsForUser'
        )
        
        repo = UserRepository()
        
        with pytest.raises(InvalidUserDataError, match="Failed to get user role"):
            repo._get_user_role(TEST_USERNAME)
    
    def test_add_user_to_group_success(self, mock_env_vars, mock_cognito_client):
        """Test _add_user_to_group adds user to group."""
        from backend.user.repository.user_repository import UserRepository
        
        repo = UserRepository()
        repo._add_user_to_group(TEST_USERNAME, 'admin')
        
        mock_cognito_client.admin_add_user_to_group.assert_called_once_with(
            UserPoolId=TEST_USER_POOL_ID,
            Username=TEST_USERNAME,
            GroupName='Admin'
        )
    
    def test_add_user_to_group_invalid_role(self, mock_env_vars, mock_cognito_client):
        """Test _add_user_to_group raises error for invalid role."""
        from backend.user.repository.user_repository import UserRepository
        from backend.user.exceptions import InvalidUserDataError
        
        repo = UserRepository()
        
        with pytest.raises(InvalidUserDataError, match="Invalid role: superuser"):
            repo._add_user_to_group(TEST_USERNAME, 'superuser')
    
    def test_add_user_to_group_group_not_exists(self, mock_env_vars, mock_cognito_client):
        """Test _add_user_to_group handles missing group."""
        from backend.user.repository.user_repository import UserRepository
        from backend.user.exceptions import InvalidUserDataError
        
        mock_cognito_client.admin_add_user_to_group.side_effect = ClientError(
            {'Error': {'Code': 'ResourceNotFoundException', 'Message': 'Group not found'}},
            'AdminAddUserToGroup'
        )
        
        repo = UserRepository()
        
        with pytest.raises(InvalidUserDataError, match="Group 'Admin' does not exist"):
            repo._add_user_to_group(TEST_USERNAME, 'admin')
    
    def test_add_user_to_group_other_error(self, mock_env_vars, mock_cognito_client):
        """Test _add_user_to_group handles other errors."""
        from backend.user.repository.user_repository import UserRepository
        from backend.user.exceptions import InvalidUserDataError
        
        mock_cognito_client.admin_add_user_to_group.side_effect = ClientError(
            {'Error': {'Code': 'InternalErrorException', 'Message': 'Internal error'}},
            'AdminAddUserToGroup'
        )
        
        repo = UserRepository()
        
        with pytest.raises(InvalidUserDataError, match="Failed to add user to group"):
            repo._add_user_to_group(TEST_USERNAME, 'admin')
    
    def test_update_user_role_success(self, mock_env_vars, mock_cognito_client):
        """Test _update_user_role changes user's group."""
        from backend.user.repository.user_repository import UserRepository
        
        mock_cognito_client.admin_list_groups_for_user.return_value = _create_groups_response('admin')
        
        repo = UserRepository()
        repo._update_user_role(TEST_USERNAME, 'agent')
        
        mock_cognito_client.admin_remove_user_from_group.assert_called_once()
        mock_cognito_client.admin_add_user_to_group.assert_called_once()
    
    def test_update_user_role_invalid_role(self, mock_env_vars, mock_cognito_client):
        """Test _update_user_role raises error for invalid role."""
        from backend.user.repository.user_repository import UserRepository
        from backend.user.exceptions import InvalidUserDataError
        
        repo = UserRepository()
        
        with pytest.raises(InvalidUserDataError, match="Invalid role"):
            repo._update_user_role(TEST_USERNAME, 'invalid')
    
    def test_update_user_role_client_error(self, mock_env_vars, mock_cognito_client):
        """Test _update_user_role handles Cognito errors."""
        from backend.user.repository.user_repository import UserRepository
        from backend.user.exceptions import InvalidUserDataError
        
        mock_cognito_client.admin_list_groups_for_user.side_effect = ClientError(
            {'Error': {'Code': 'InternalErrorException', 'Message': 'Internal error'}},
            'AdminListGroupsForUser'
        )
        
        repo = UserRepository()
        
        with pytest.raises(InvalidUserDataError, match="Failed to update user role"):
            repo._update_user_role(TEST_USERNAME, 'agent')
