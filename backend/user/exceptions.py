class UserNotFoundError(Exception):
    """Raised when a user is not found"""
    pass


class InvalidUserDataError(Exception):
    """Raised when user data is invalid"""
    pass
