from .processor import VerificationProcessor


def handler(event, context):
    """
    Lambda handler for processing verification documents from S3
    Triggered by S3 put events
    """
    processor = VerificationProcessor(event)
    return processor.process()
