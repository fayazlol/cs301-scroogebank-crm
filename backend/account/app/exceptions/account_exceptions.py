class AccountNotFoundError(Exception):
    """Raised when an account is not found"""
    pass


class InsufficientBalanceError(Exception):
    """Raised when account has insufficient balance"""
    pass


class InvalidAccountDataError(Exception):
    """Raised when account data is invalid"""
    pass
