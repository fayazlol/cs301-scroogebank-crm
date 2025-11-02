"""
AWS Lambda entrypoint for the existing Flask app using awsgi.

This allows running backend/user/auth/app.py on Lambda behind ALB
with proper multi-value header support for multiple Set-Cookie headers.
"""

import awsgi

# Import the Flask app instance from the existing module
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
