from typing import Protocol, Optional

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

    def assert_can_create(self, user: User) -> None:
        """Validate whether a user with the given attributes can be created."""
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

    ROOT_ADMIN_SUB = "99ca45ac-9091-7055-83bf-95262ac22de6"

    def _get_current_sub(self) -> Optional[str]:
        """
        Extract current user's Cognito sub from Flask session context.
        Returns None if not in Flask context or user not available.
        """
        if g is not None and hasattr(g, 'current_user') and g.current_user:
            return getattr(g.current_user, 'sub', None)
        return None

    def assert_can_create(self, user: User) -> None:
        if user.role == UserRole.ADMIN.value and user.id != self.ROOT_ADMIN_SUB:
            raise AdminRoleRestrictedError("Only Root Admin is permitted with creating admin role")

    def assert_can_update(self, user: User) -> None:
        if user.id == self.ROOT_ADMIN_SUB:
            raise RootAdminProtectedError("Root Admin account cannot be modified for security reasons")
        if not getattr(user, 'enabled', True):  # Default to True if enabled field doesn't exist (backward compatibility)
            raise DisabledUserOperationError("Disabled users cannot be modified")
        # Only RootAdmin can edit admin users
        current_sub = self._get_current_sub()
        if user.role == UserRole.ADMIN.value and current_sub != self.ROOT_ADMIN_SUB:
            raise UnauthorizedOperationError("Only Root Admin can edit admin users")

    def assert_can_disable(self, user: User) -> None:
        if user.role == UserRole.ADMIN.value and user.id == self.ROOT_ADMIN_SUB:
            raise RootAdminProtectedError("Cannot delete Root Admin")
        # Only RootAdmin can disable admin users
        current_sub = self._get_current_sub()
        if user.role == UserRole.ADMIN.value and current_sub != self.ROOT_ADMIN_SUB:
            raise UnauthorizedOperationError("Only Root Admin can edit admin users")


