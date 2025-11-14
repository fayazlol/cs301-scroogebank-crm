import pytest
from backend.user.service.policies import DefaultUserAccessPolicy
from backend.user.model.user import User
from backend.user.exceptions import InvalidUserDataError, CannotDeleteUserError


def test_assert_can_update_disabled_user():
    """Test assert_can_update with disabled user to cover policies.py line 44"""
    policy = DefaultUserAccessPolicy()
    
    # Create a disabled user with all required fields
    disabled_user = User(
        username='testuser',
        email='test@example.com',
        given_name='Test',
        family_name='User',
        role='agent',
        enabled=False  # This should trigger the error on line 44
    )
    
    # Should raise error when trying to update disabled user
    with pytest.raises(InvalidUserDataError, match="Disabled users cannot be modified"):
        policy.assert_can_update(disabled_user)


def test_default_policy_basic():
    """Test DefaultUserAccessPolicy initialization"""
    policy = DefaultUserAccessPolicy()
    assert policy is not None
    assert policy.ROOT_ADMIN_USERNAME == "RootAdmin"
