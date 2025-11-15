"""Additional coverage for policies."""
import pytest
import os
from unittest.mock import Mock, patch
from backend.user.model import User, UserRole
from backend.user.service.policies import DefaultUserAccessPolicy
from backend.user.exceptions import InvalidUserDataError, RootAdminProtectedError, UnauthorizedOperationError


def test_policy_can_create_regular_agent():
    """Test that regular agents can be created."""
    with patch('backend.user.service.policies.g', None):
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
    with patch('backend.user.service.policies.g', None):
        policy = DefaultUserAccessPolicy()
        
        user = User(
            username="baduser",
            email="bad@example.com",
            given_name="Bad",
            family_name="User",
            role=UserRole.ADMIN
        )
        
        # Should raise
        with pytest.raises(UnauthorizedOperationError):
            policy.assert_can_create(user)


def test_policy_cannot_update_root_admin():
    """Test that RootAdmin cannot be updated."""
    with patch('backend.user.service.policies.g', None):
        policy = DefaultUserAccessPolicy()
        
        # Use the ROOT_ADMIN_ID from environment
        root_admin_id = os.getenv('ROOT_ADMIN_ID', 'test-root-admin-id-12345')
        
        user = User(
            id=root_admin_id,
            username="RootAdmin",
            email="root@example.com",
            given_name="Root",
            family_name="Admin",
            role=UserRole.ADMIN,
            enabled=True
        )
        
        # Should raise
        with pytest.raises(RootAdminProtectedError):
            policy.assert_can_update(user)


def test_policy_can_update_regular_user():
    """Test that regular users can be updated."""
    with patch('backend.user.service.policies.g', None):
        policy = DefaultUserAccessPolicy()
        
        user = User(
            id="different-user-id",
            username="agent1",
            email="agent@example.com",
            given_name="Agent",
            family_name="User",
            role=UserRole.AGENT,
            enabled=True
        )
        
        # Should not raise
        policy.assert_can_update(user)


def test_policy_cannot_disable_root_admin():
    """Test that RootAdmin cannot be disabled."""
    with patch('backend.user.service.policies.g', None):
        policy = DefaultUserAccessPolicy()
        
        # Use the ROOT_ADMIN_ID from environment
        root_admin_id = os.getenv('ROOT_ADMIN_ID', 'test-root-admin-id-12345')
        
        user = User(
            id=root_admin_id,
            username="RootAdmin",
            email="root@example.com",
            given_name="Root",
            family_name="Admin",
            role=UserRole.ADMIN
        )
        
        # Should raise
        with pytest.raises(RootAdminProtectedError):
            policy.assert_can_disable(user)


def test_policy_can_disable_agent():
    """Test that agents can be disabled."""
    with patch('backend.user.service.policies.g', None):
        policy = DefaultUserAccessPolicy()
        
        user = User(
            id="agent-user-id",
            username="agent1",
            email="agent@example.com",
            given_name="Agent",
            family_name="User",
            role=UserRole.AGENT
        )
        
        # Should not raise
        policy.assert_can_disable(user)
