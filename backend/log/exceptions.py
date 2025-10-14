class DynamoDBError(Exception):
    """Raised when there's an error with DynamoDB operations"""
    pass


class MessageProcessingError(Exception):
    """Raised when there's an error processing a message"""
    pass
