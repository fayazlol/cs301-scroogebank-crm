class DocumentProcessingError(Exception):
    """Raised when there's an error processing a document"""
    pass


class DatabaseError(Exception):
    """Raised when there's an error with database operations"""
    pass


class S3Error(Exception):
    """Raised when there's an error with S3 operations""" 
    pass
