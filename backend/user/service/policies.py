from typing import Protocol, Optional, List
import os

try:
    # Lambda-style
    from model import User, UserRole
    from exceptions import (
        UnauthorizedOperationError,
        RootAdminProtectedError,
        DisabledUserOperationError,
    )
except ImportError:
    try:
        # Package-style
        from ..model import User, UserRole
        from ..exceptions import (
            UnauthorizedOperationError,
            RootAdminProtectedError,
            DisabledUserOperationError,
        )
    except (ImportError, ValueError):
        # Test-style
        from backend.user.model import User, UserRole
        from backend.user.exceptions import (
            UnauthorizedOperationError,
            RootAdminProtectedError,
            DisabledUserOperationError,
        )

# Import Flask's g for accessing current user from session
try:
    from flask import g
except ImportError:
    # For testing or non-Flask contexts, g will be None
    g = None


class UserAccessPolicy(Protocol):
    """
    Defines business rules for user operations.
    Open for extension: add new policies or override behaviors without changing service code.
    """

    def assert_can_create(self, user: User) -> None:
        """Validate whether the current user can create the given user."""
        ...

    def assert_can_update(self, user: User) -> None:
        """Validate whether the given user can be updated."""
        ...

    def assert_can_disable(self, user: User) -> None:
        """Validate whether the given user can be disabled."""
        ...
    
    def assert_can_read_all_users(self) -> bool:
        """
        Check if the current user can read all users (RootAdmin permission).
        
        Returns:
            bool: True if RootAdmin (can read all users), False if regular admin (can only read agents)
        """
        ...


class DefaultUserAccessPolicy:
    """
    Default business rules for user access control:
    
    View:
    - RootAdmin: Can view all users except RootAdmin itself.
    - Regular admins: Can only view Agent users.
    - Uses query-based filtering for efficiency.
    
    Create:
    - If creating an admin user, only RootAdmin can do it.
    - Agent users can be created by any admin (enforced by route decorator).
    
    Update:
    - RootAdmin account cannot be updated at all (security: prevents email/name changes).
    - Disabled users cannot be updated at all (prevents modifications to inactive accounts).
    - If updating an admin user, only RootAdmin can do it.
    
    Disable:
    - RootAdmin account cannot be disabled at all.
    - If disabling an admin user, only RootAdmin can do it.
    """

    def __init__(self):
        """
        Initialize policy with ROOT_ADMIN_ID from environment variable.
        
        Raises:
            ValueError: If ROOT_ADMIN_ID environment variable is not set.
        """
        self.ROOT_ADMIN_ID = os.getenv(
            'ROOT_ADMIN_ID',
        )
        if not self.ROOT_ADMIN_ID:
            raise ValueError(
                "ROOT_ADMIN_ID environment variable is required. "
                "Set it to the Cognito sub (User ID) of the Root Admin user."
            )

    def _get_current_id(self) -> Optional[str]:
        """
        Extract current user's Cognito sub from Flask session context.
        Returns None if not in Flask context or user not available.
        """
        if g is not None and hasattr(g, 'current_user') and g.current_user:
            return getattr(g.current_user, 'sub', None)
        return None
    
    def _is_root_admin(self) -> bool:
        """
        Check if the current user is RootAdmin.
        Uses only the immutable Cognito sub (ID) for security.
        """
        current_id = self._get_current_id()
        return current_id == self.ROOT_ADMIN_ID

    def assert_can_create(self, user: User) -> None:
        """
        Validate whether the current user can create the given user.
        
        Rules:
        - If creating an admin user, only RootAdmin can do it.
        - Agent users can be created by any admin (enforced by route decorator).
        
        Args:
            user: The user object to be created.
            
        Raises:
            UnauthorizedOperationError: If non-RootAdmin tries to create an admin user.
        """
        # If admin user is being created, only RootAdmin can do it
        if user.role == UserRole.ADMIN.value and not self._is_root_admin():
            raise UnauthorizedOperationError("Only Root Admin can create admin users")

    def assert_can_update(self, user: User) -> None:
        """
        Validate whether the given user can be updated.
        
        Rules:
        - RootAdmin cannot be updated at all (security: prevents email/name changes).
        - Disabled users cannot be updated at all (prevents modifications to inactive accounts).
        - If updating an admin user, only RootAdmin can do it.
        
        Args:
            user: The user object to be updated.
            
        Raises:
            RootAdminProtectedError: If trying to update RootAdmin account.
            DisabledUserOperationError: If trying to update a disabled user.
            UnauthorizedOperationError: If non-RootAdmin tries to update an admin user.
        """
        # RootAdmin cannot be updated at all
        if user.id == self.ROOT_ADMIN_ID:
            raise RootAdminProtectedError("Root Admin account cannot be modified for security reasons")
        
        # Disabled users cannot be updated at all
        if not getattr(user, 'enabled'):
            raise DisabledUserOperationError("Disabled users cannot be modified")
        
        # If admin user is being updated, only RootAdmin can do it
        if user.role == UserRole.ADMIN.value and not self._is_root_admin():
            raise UnauthorizedOperationError("Only Root Admin can edit admin users")

    def assert_can_disable(self, user: User) -> None:
        """
        Validate whether the given user can be disabled.
        
        Rules:
        - RootAdmin cannot be disabled at all.
        - If disabling an admin user, only RootAdmin can do it.
        
        Args:
            user: The user object to be disabled.
            
        Raises:
            RootAdminProtectedError: If trying to disable RootAdmin account.
            UnauthorizedOperationError: If non-RootAdmin tries to disable an admin user.
        """
        # RootAdmin cannot be disabled at all
        if user.id == self.ROOT_ADMIN_ID:
            raise RootAdminProtectedError("Cannot delete Root Admin")
        
        # If admin user is being disabled, only RootAdmin can do it
        if user.role == UserRole.ADMIN.value and not self._is_root_admin():
            raise UnauthorizedOperationError("Only Root Admin can disable admin users")
    
    def assert_can_read_all_users(self) -> bool:
        """
        Check if the current user can read all users (RootAdmin permission).
        
        Rules:
        - RootAdmin: Returns True (can read all users except RootAdmin itself).
        - Regular admins: Returns False (can only read Agent users).
        
        Returns:
            bool: True if RootAdmin, False if regular admin
        """
        return self._is_root_admin()


