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