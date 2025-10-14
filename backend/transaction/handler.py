from processor import TransactionProcessor


def handler(event, context):
    """
    Lambda handler for processing transaction files from SFTP
    Triggered by EventBridge every 15 minutes
    """
    processor = TransactionProcessor(event)
    return processor.process()
