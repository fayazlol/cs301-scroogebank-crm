class SFTPConnectionError(Exception):
    """Raised when SFTP connection or operations fail."""
    pass


class DatabaseError(Exception):
    """Raised for database-related errors (connection, queries, schema)."""
    pass


class DuplicateTransactionError(Exception):
    """Raised when attempting to create a duplicate transaction (conflict)."""
    pass
 

