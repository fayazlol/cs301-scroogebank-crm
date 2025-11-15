from typing import Protocol

try:
    # Lambda-style
    from model import User, UserRole
    from exceptions import CannotDeleteUserError, InvalidUserDataError
except ImportError:
    try:
        # Package-style
        from ..model import User, UserRole
        from ..exceptions import CannotDeleteUserError, InvalidUserDataError
    except (ImportError, ValueError):
        # Test-style
        from backend.user.model import User, UserRole
        from backend.user.exceptions import CannotDeleteUserError, InvalidUserDataError


class UserAccessPolicy(Protocol):
    """
    Defines business rules for user operations.
    Open for extension: add new policies or override behaviors without changing service code.
    """

    def assert_can_create(self, user: User, current_username: str = None) -> None:
        """Validate whether a user with the given attributes can be created."""
        ...

    def assert_can_update(self, user: User, current_username: str = None) -> None:
        """Validate whether the given user can be updated."""
        ...

    def assert_can_disable(self, user: User, current_username: str = None) -> None:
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

    ROOT_ADMIN_USERNAME = "RootAdmin"

    def assert_can_create(self, user: User, current_username: str = None) -> None:
        if user.role == UserRole.ADMIN.value and user.username != self.ROOT_ADMIN_USERNAME:
            raise InvalidUserDataError("Only 'RootAdmin' account is permitted with admin role")

    def assert_can_update(self, user: User, current_username: str = None) -> None:
        if user.username == self.ROOT_ADMIN_USERNAME:
            raise InvalidUserDataError("RootAdmin account cannot be modified for security reasons")
        if not getattr(user, 'enabled', True):  # Default to True if enabled field doesn't exist (backward compatibility)
            raise InvalidUserDataError("Disabled users cannot be modified")
        # Only RootAdmin can edit admin users
        if user.role == UserRole.ADMIN.value and current_username != self.ROOT_ADMIN_USERNAME:
            raise InvalidUserDataError("Only RootAdmin can edit administrator users")

    def assert_can_disable(self, user: User, current_username: str = None) -> None:
        if user.role == UserRole.ADMIN.value and user.username == self.ROOT_ADMIN_USERNAME:
            raise CannotDeleteUserError("Cannot delete root admin user")
        # Only RootAdmin can disable admin users
        if user.role == UserRole.ADMIN.value and current_username != self.ROOT_ADMIN_USERNAME:
            raise CannotDeleteUserError("Only RootAdmin can disable administrator users")


