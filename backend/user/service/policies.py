from typing import Protocol
from ..model import User, UserRole
from ..exceptions import CannotDeleteUserError, InvalidUserDataError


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
    - RootAdmin account cannot be updated (security: prevents email/name changes that could enable account hijacking).
    - Disabled users cannot be updated (prevents modifications to inactive accounts).
    - RootAdmin (admin) cannot be disabled.
    """

    ROOT_ADMIN_USERNAME = "RootAdmin"

    def assert_can_create(self, user: User) -> None:
        if user.role == UserRole.ADMIN.value and user.username != self.ROOT_ADMIN_USERNAME:
            raise InvalidUserDataError("Only 'RootAdmin' account is permitted with admin role")

    def assert_can_update(self, user: User) -> None:
        if user.username == self.ROOT_ADMIN_USERNAME:
            raise InvalidUserDataError("RootAdmin account cannot be modified for security reasons")
        if not getattr(user, 'enabled', True):  # Default to True if enabled field doesn't exist (backward compatibility)
            raise InvalidUserDataError("Disabled users cannot be modified")

    def assert_can_disable(self, user: User) -> None:
        if user.role == UserRole.ADMIN.value and user.username == self.ROOT_ADMIN_USERNAME:
            raise CannotDeleteUserError("Cannot delete root admin user")


