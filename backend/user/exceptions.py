class UserNotFoundError(Exception):
    """Raised when a user is not found"""
    pass


class InvalidUserDataError(Exception):
    """Raised when user data is invalid"""
    pass


class UserAlreadyExistsError(Exception):
    """Raised when trying to create a user that already exists"""
    pass


class CannotDeleteUserError(Exception):
    """Raised when trying to delete a user that cannot be deleted (e.g., Root admin)"""
    pass


class AuthenticationError(Exception):
    """Raised when authentication fails"""
    pass


class UnauthorizedOperationError(Exception):
    """Raised when a user attempts an operation they don't have permission for"""
    pass


class RootAdminProtectedError(Exception):
    """Raised when attempting to modify or delete the RootAdmin account"""
    pass


class DisabledUserOperationError(Exception):
    """Raised when attempting to perform operations on a disabled user account"""
    pass


class AdminRoleRestrictedError(Exception):
    """Raised when attempting to create or assign admin role to unauthorized users"""
    pass