from processor import LogProcessor


def handler(event, context):
    """
    Lambda handler for processing log messages from SQS
    Stores them in DynamoDB
    """
    processor = LogProcessor(event)
    return processor.process()
