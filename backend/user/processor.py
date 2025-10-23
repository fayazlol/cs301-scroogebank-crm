"""
User management processor for Lambda function.
Handles HTTP requests from API Gateway and delegates to UserService.
"""
import json
import logging
from typing import Dict, Any, Optional

from service import UserService
from model import User, UserRole
from exceptions import UserNotFoundError, InvalidUserDataError, UserAlreadyExistsError, CannotDeleteUserError, AuthenticationError

logger = logging.getLogger(__name__)


class UserProcessor:
    """Processes HTTP requests for user management operations."""
    
    def __init__(self, user_service: UserService):
        """
        Initialize the processor with a user service.
        
        Args:
            user_service: UserService instance for business logic
        """
        self.user_service = user_service
    
    def process_request(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process incoming API Gateway event and return response.
        
        Args:
            event: API Gateway event containing HTTP method, path, body, etc.
            
        Returns:
            Dict with 'status_code' and 'body' keys
        """
        try:
            method = event.get('httpMethod', '')
            path = event.get('path', '')
            
            logger.info(f"Processing {method} {path}")
            
            # Handle CORS preflight requests
            if method == 'OPTIONS':
                return {'status_code': 200, 'body': {}}
            
            # Route requests based on method and path
            
            # PASS
            if method == 'POST' and path == '/api/users':
                return self._create_user(event)
            # PASS
            elif method == 'PUT' and path.startswith('/api/users/'):
                return self._update_user(event)
            # PASS
            elif method == 'DELETE' and path.startswith('/api/users/'):
                return self._disable_user(event)
            
            # handled by cognito hosted UI in ALB.
            # elif method == 'POST' and path == '/api/users/authenticate':
            #     return self._authenticate_user(event)

            # handled by cognito hosted UI in ALB.
            # elif method == 'POST' and path == '/api/users/reset-password':
            #     return self._reset_password(event)

            # PASS
            elif method == 'GET' and path == '/api/users':
                return self._get_all_users(event)
            # PASS
            elif method == 'GET' and path.startswith('/api/users/'):
                return self._get_user_by_username(event)
            else:
                return {'status_code': 404, 'body': {'error': 'Not found'}}
                
        except Exception as e:
            logger.error(f"Error processing request: {str(e)}", exc_info=True)
            return {'status_code': 500, 'body': {'error': 'Internal server error'}}
    
    def _create_user(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """Handle user creation request."""
        try:
            body = self._parse_body(event)
            user = User(**body)
            created_user = self.user_service.create_user(user)
            
            return {
                'status_code': 201,
                'body': created_user.dict()
            }
            
        except UserAlreadyExistsError as e:
            return {'status_code': 409, 'body': {'error': str(e)}}
        except InvalidUserDataError as e:
            return {'status_code': 400, 'body': {'error': str(e)}}
        except Exception as e:
            logger.error(f"Error creating user: {str(e)}")
            return {'status_code': 500, 'body': {'error': 'Failed to create user'}}
    
    def _update_user(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """Handle user update request."""
        try:
            username = self._extract_username(event)
            body = self._parse_body(event)
            updated_user = self.user_service.update_user(username, body)
            
            return {
                'status_code': 200,
                'body': updated_user.dict()
            }
            
        except UserNotFoundError as e:
            return {'status_code': 404, 'body': {'error': str(e)}}
        except InvalidUserDataError as e:
            return {'status_code': 400, 'body': {'error': str(e)}}
        except Exception as e:
            logger.error(f"Error updating user: {str(e)}")
            return {'status_code': 500, 'body': {'error': 'Failed to update user'}}
    
    def _disable_user(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """Handle user disable request."""
        try:
            username = self._extract_username(event)
            disabled_user = self.user_service.disable_user(username)
            
            return {
                'status_code': 200,
                'body': disabled_user.dict()
            }
            
        except UserNotFoundError as e:
            return {'status_code': 404, 'body': {'error': str(e)}}
        except CannotDeleteUserError as e:
            return {'status_code': 403, 'body': {'error': str(e)}}
        except Exception as e:
            logger.error(f"Error disabling user: {str(e)}")
            return {'status_code': 500, 'body': {'error': 'Failed to disable user'}}
            
    # done in congnito hosted UI in ALB. Left in case need to revert to backend authentication.
    # def _authenticate_user(self, event: Dict[str, Any]) -> Dict[str, Any]:
    #     """Handle user authentication request."""
    #     try:
    #         body = self._parse_body(event)
    #         username = body.get('username')
    #         password = body.get('password')
            
    #         if not username or not password:
    #             return {'status_code': 400, 'body': {'error': 'Username and password are required'}}
            
    #         user = self.user_service.authenticate_user(username, password)
            
    #         if user:
    #             return {
    #                 'status_code': 200,
    #                 'body': user.dict()
    #             }
    #         else:
    #             return {'status_code': 401, 'body': {'error': 'Invalid credentials'}}
                
    #     except AuthenticationError as e:
    #         return {'status_code': 401, 'body': {'error': str(e)}}
    #     except Exception as e:
    #         logger.error(f"Error authenticating user: {str(e)}")
    #         return {'status_code': 500, 'body': {'error': 'Authentication failed'}}
    
    def _reset_password(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """Handle password reset request."""
        try:
            body = self._parse_body(event)
            email = body.get('email')
            
            if not email:
                return {'status_code': 400, 'body': {'error': 'Email is required'}}
            
            success = self.user_service.reset_password(email)
            
            return {
                'status_code': 200,
                'body': {'message': 'Password reset initiated'}
            }
            
        except UserNotFoundError as e:
            return {'status_code': 404, 'body': {'error': str(e)}}
        except Exception as e:
            logger.error(f"Error resetting password: {str(e)}")
            return {'status_code': 500, 'body': {'error': 'Failed to reset password'}}
    
    def _get_all_users(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """Handle get all users request."""
        try:
            users = self.user_service.get_all_users()
            
            return {
                'status_code': 200,
                'body': [user.dict() for user in users]
            }
            
        except Exception as e:
            logger.error(f"Error getting all users: {str(e)}")
            return {'status_code': 500, 'body': {'error': 'Failed to retrieve users'}}
    
    def _get_user_by_username(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """Handle get user by username request."""
        try:
            username = self._extract_username(event)
            user = self.user_service.get_user_by_username(username)
            
            if user:
                return {
                    'status_code': 200,
                    'body': user.dict()
                }
            else:
                return {'status_code': 404, 'body': {'error': 'User not found'}}
                
        except Exception as e:
            logger.error(f"Error getting user by username: {str(e)}")
            return {'status_code': 500, 'body': {'error': 'Failed to retrieve user'}}
    
    def _parse_body(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """Parse JSON body from event."""
        try:
            body = event.get('body', '{}')
            if isinstance(body, str):
                return json.loads(body)
            return body
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in request body: {str(e)}")
            raise InvalidUserDataError("Invalid JSON in request body")
    
    def _extract_username(self, event: Dict[str, Any]) -> str:
        """Extract username from path parameters."""
        path_params = event.get('pathParameters', {})
        username = path_params.get('username')
        
        if not username:
            raise InvalidUserDataError("Username is required in path")
        
        return username
