"""
AWS Lambda entrypoint for the User Flask app using awsgi.
This aligns the user service with the user-auth service hosting style.
"""
import awsgi

from app import app


def lambda_handler(event, context):
    """
    Lambda handler function for ALB integration with multi-value header support.
    """
    if 'queryStringParameters' not in event:
        event['queryStringParameters'] = None

    if 'headers' not in event:
        event['headers'] = {}

    return awsgi.response(app, event, context, base64_content_types=set())

