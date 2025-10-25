"""
AWS Lambda handler for user management operations.
Handles HTTP requests from API Gateway and processes them using UserProcessor.
"""
import json
import logging
import os
from typing import Dict, Any

from service import UserService
from repository import UserRepository
from processor import UserProcessor
from exceptions import UserNotFoundError, InvalidUserDataError, UserAlreadyExistsError, CannotDeleteUserError, AuthenticationError
# retrigger lamda.yml workflow to deploy changes.
# Configure logging
logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("user_management")

# Initialize service and processor
user_repository = UserRepository()
user_service = UserService(user_repository)
processor = UserProcessor(user_service)


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    AWS Lambda entrypoint for user management API.
    
    Expected event format from API Gateway (ALB):
    {
      "httpMethod": "POST",
      "path": "/api/users",
      "pathParameters": {"username": "john_doe"},
      "body": "{\"username\": \"john_doe\", \"email\": \"john@example.com\"}",
      "headers": {"Content-Type": "application/json"}
    }
    """
    try:
        logger.info(f"Processing request: {event.get('httpMethod')} {event.get('path')}")
        
        # Process the request
        response = processor.process_request(event)
        
        logger.info(f"Request processed successfully with status: {response['status_code']}")
        
        return {
            'statusCode': response['status_code'],
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Methods': 'GET, POST, PUT, DELETE, OPTIONS',
                'Access-Control-Allow-Headers': 'Content-Type, Authorization'
            },
            'body': json.dumps(response['body'])
        }
        
    except Exception as e:
        logger.error(f"Unexpected error processing request: {str(e)}", exc_info=True)
        
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({
                'error': 'Internal server error',
                'message': str(e)
            })
        }
