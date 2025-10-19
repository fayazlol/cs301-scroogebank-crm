class ValidationError(Exception):
    """Raised when there's an error validating transaction data"""
    pass


class NotFoundError(Exception):
    """Raised when a transaction is not found"""
    pass


class TransactionFileError(Exception):
    """Raised when there's an error processing transaction files"""
    pass


class DatabaseError(Exception):
    """Raised when there's an error with database operations"""
    pass


class SFTPConnectionError(Exception):
    """Raised when there's an error connecting to SFTP server"""
    pass

class TransactionNotFoundError(Exception):
    """Raised when a specific transaction is not found"""
    pass

class DuplicateTransactionError(Exception):
    """Raised when attempting to create a duplicate transaction"""
    pass