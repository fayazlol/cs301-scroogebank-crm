"""
AWS Lambda entrypoint for the existing Flask app using awsgi.

This allows running backend/user/auth/app.py on Lambda behind API Gateway
without modifying the application code.
"""

import awsgi

# Import the Flask app instance from the existing module
from app import app


def lambda_handler(event, context):
    """Lambda handler function expected by API Gateway (proxy integration)."""
    return awsgi.response(app, event, context)
