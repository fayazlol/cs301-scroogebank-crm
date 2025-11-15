from typing import Protocol, Optional
import os

try:
    # Lambda-style
    from model import User, UserRole
    from exceptions import (
        CannotDeleteUserError,
        UnauthorizedOperationError,
        RootAdminProtectedError,
        DisabledUserOperationError,
        AdminRoleRestrictedError,
    )
except ImportError:
    try:
        # Package-style
        from ..model import User, UserRole
        from ..exceptions import (
            CannotDeleteUserError,
            UnauthorizedOperationError,
            RootAdminProtectedError,
            DisabledUserOperationError,
            AdminRoleRestrictedError,
        )
    except (ImportError, ValueError):
        # Test-style
        from backend.user.model import User, UserRole
        from backend.user.exceptions import (
            CannotDeleteUserError,
            UnauthorizedOperationError,
            RootAdminProtectedError,
            DisabledUserOperationError,
            AdminRoleRestrictedError,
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

    def assert_can_create(self) -> None:
        """Validate whether the current user can create users."""
        ...

    def assert_can_update(self, user: User) -> None:
        """Validate whether the given user can be updated."""
        ...

    def assert_can_disable(self, user: User) -> None:
        """Validate whether the given user can be disabled."""
        ...


class DefaultUserAccessPolicy:
    """
    Default business rules:
    - Only RootAdmin account can have role 'admin' at creation time.
    - Only RootAdmin can edit or disable admin users (except RootAdmin itself).
    - RootAdmin account cannot be updated (security: prevents email/name changes that could enable account hijacking).
    - Disabled users cannot be updated (prevents modifications to inactive accounts).
    - RootAdmin (admin) cannot be disabled.
    """

    def __init__(self):
        """
        Initialize policy with ROOT_ADMIN_SUB from environment variable.
        Falls back to default value if not set (for backward compatibility/testing).
        """
        self.ROOT_ADMIN_SUB = os.getenv(
            'ROOT_ADMIN_SUB',
        )
        if not self.ROOT_ADMIN_SUB:
            raise ValueError(
                "ROOT_ADMIN_SUB environment variable is required. "
                "Set it to the Cognito sub (User ID) of the Root Admin user."
            )

    def _get_current_sub(self) -> Optional[str]:
        """
        Extract current user's Cognito sub from Flask session context.
        Returns None if not in Flask context or user not available.
        """
        if g is not None and hasattr(g, 'current_user') and g.current_user:
            return getattr(g.current_user, 'sub', None)
        return None

    def assert_can_create(self) -> None:
        # Only RootAdmin can create users (check current user from session)
        current_sub = self._get_current_sub()
        if current_sub != self.ROOT_ADMIN_SUB:
            raise UnauthorizedOperationError("Only Root Admin can create users")

    def assert_can_update(self, user: User) -> None:
        # RootAdmin cannot be updated at all
        if user.id == self.ROOT_ADMIN_SUB:
            raise RootAdminProtectedError("Root Admin account cannot be modified for security reasons")
        
        # Disabled users cannot be updated at all
        if not getattr(user, 'enabled'):
            raise DisabledUserOperationError("Disabled users cannot be modified")
        
        # If admin user is being updated, only RootAdmin can do it
        current_sub = self._get_current_sub()
        if user.role == UserRole.ADMIN.value and current_sub != self.ROOT_ADMIN_SUB:
            raise UnauthorizedOperationError("Only Root Admin can edit admin users")

    def assert_can_disable(self, user: User) -> None:
        # RootAdmin cannot be disabled at all
        if user.id == self.ROOT_ADMIN_SUB:
            raise RootAdminProtectedError("Cannot delete Root Admin")
        
        # If admin user is being disabled, only RootAdmin can do it
        current_sub = self._get_current_sub()
        if user.role == UserRole.ADMIN.value and current_sub != self.ROOT_ADMIN_SUB:
            raise UnauthorizedOperationError("Only Root Admin can disable admin users")


