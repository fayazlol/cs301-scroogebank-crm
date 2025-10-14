from processor import UserProcessor


def handler(event, context):
    """
    Lambda handler for user management operations
    """
    processor = UserProcessor(event)
    return processor.process()
