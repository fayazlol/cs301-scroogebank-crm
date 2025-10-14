class ClientNotFoundError(Exception):
    """Raised when a client is not found"""
    pass


class InvalidClientDataError(Exception):
    """Raised when client data is invalid"""
    pass


class DuplicateEmailError(Exception):
    """Raised when email already exists"""
    pass
