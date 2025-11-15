class UserNotFoundError(Exception):
    """Raised when a user is not found"""
    pass


class InvalidUserDataError(Exception):
    """Raised when user data is invalid"""
    pass


class UserAlreadyExistsError(Exception):
    """Raised when trying to create a user that already exists"""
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