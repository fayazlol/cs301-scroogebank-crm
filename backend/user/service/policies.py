from typing import Protocol
from model import User
from exceptions import CannotDeleteUserError, InvalidUserDataError


class UserAccessPolicy(Protocol):
    """
    Defines business rules for user operations.
    Open for extension: add new policies or override behaviors without changing service code.
    """

    def assert_can_create(self, user: User) -> None:
        """Validate whether a user with the given attributes can be created."""
        ...

    def assert_can_disable(self, user: User) -> None:
        """Validate whether the given user can be disabled."""
        ...


class DefaultUserAccessPolicy:
    """
    Default business rules:
    - Only RootAdmin account can have role 'admin' at creation time.
    - RootAdmin (admin) cannot be disabled.
    """

    ROOT_ADMIN_USERNAME = "RootAdmin"
    ADMIN_ROLE = "admin"

    def assert_can_create(self, user: User) -> None:
        if user.role == self.ADMIN_ROLE and user.username != self.ROOT_ADMIN_USERNAME:
            raise InvalidUserDataError("Only 'RootAdmin' account is permitted with admin role")

    def assert_can_disable(self, user: User) -> None:
        if user.role == self.ADMIN_ROLE and user.username == self.ROOT_ADMIN_USERNAME:
            raise CannotDeleteUserError("Cannot delete root admin user")


