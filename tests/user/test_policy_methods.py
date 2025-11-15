"""Additional coverage for policies."""
import pytest
from backend.user.model import User, UserRole
from backend.user.service.policies import DefaultUserAccessPolicy
from backend.user.exceptions import InvalidUserDataError, CannotDeleteUserError


def test_policy_can_create_regular_agent():
    """Test that regular agents can be created."""
    policy = DefaultUserAccessPolicy()
    
    user = User(
        username="agent1",
        email="agent@example.com",
        given_name="Agent",
        family_name="User",
        role=UserRole.AGENT
    )
    
    # Should not raise
    policy.assert_can_create(user)


def test_policy_cannot_create_admin():
    """Test that only RootAdmin can have admin role."""
    policy = DefaultUserAccessPolicy()
    
    user = User(
        username="baduser",
        email="bad@example.com",
        given_name="Bad",
        family_name="User",
        role=UserRole.ADMIN
    )
    
    # Should raise
    with pytest.raises(InvalidUserDataError):
        policy.assert_can_create(user)


def test_policy_cannot_update_root_admin():
    """Test that RootAdmin cannot be updated."""
    policy = DefaultUserAccessPolicy()
    
    user = User(
        username="RootAdmin",
        email="root@example.com",
        given_name="Root",
        family_name="Admin",
        role=UserRole.ADMIN
    )
    
    # Should raise
    with pytest.raises(InvalidUserDataError):
        policy.assert_can_update(user)


def test_policy_can_update_regular_user():
    """Test that regular users can be updated."""
    policy = DefaultUserAccessPolicy()
    
    user = User(
        username="agent1",
        email="agent@example.com",
        given_name="Agent",
        family_name="User",
        role=UserRole.AGENT
    )
    
    # Should not raise
    policy.assert_can_update(user)


def test_policy_cannot_disable_root_admin():
    """Test that RootAdmin cannot be disabled."""
    policy = DefaultUserAccessPolicy()
    
    user = User(
        username="RootAdmin",
        email="root@example.com",
        given_name="Root",
        family_name="Admin",
        role=UserRole.ADMIN
    )
    
    # Should raise
    with pytest.raises(CannotDeleteUserError):
        policy.assert_can_disable(user)


def test_policy_can_disable_agent():
    """Test that agents can be disabled."""
    policy = DefaultUserAccessPolicy()
    
    user = User(
        username="agent1",
        email="agent@example.com",
        given_name="Agent",
        family_name="User",
        role=UserRole.AGENT
    )
    
    # Should not raise
    policy.assert_can_disable(user)
