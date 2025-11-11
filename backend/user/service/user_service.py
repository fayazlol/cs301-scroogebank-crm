from typing import Optional, List, Dict, Any
from model import User, UserRole
from repository import UserRepository
from exceptions import UserNotFoundError, InvalidUserDataError, UserAlreadyExistsError, CannotDeleteUserError, AuthenticationError
from service.base_user_service import BaseUserService
from service.policies import DefaultUserAccessPolicy, UserAccessPolicy

class UserService(BaseUserService):
    """Service layer for user management operations"""
    
    def __init__(self, user_repository: UserRepository, access_policy: Optional[UserAccessPolicy] = None):
        """
        Initialize the user service with a repository
        
        Args:
            user_repository: Repository implementation for user operations
            access_policy: Policy object encapsulating business rules (DI-friendly)
        """
        self.user_repository = user_repository
        self.access_policy = access_policy or DefaultUserAccessPolicy()




    """read methods"""

    def get_all_users(self) -> List[User]:
        """Get all users in the system"""
        try:
            return self.user_repository.get_all_users()
        except Exception as e:
            raise InvalidUserDataError(f"Failed to retrieve users: {str(e)}")

    def get_user_by_username(self, username: str) -> Optional[User]:
        """Retrieve user by their username"""
        try:
            return self.user_repository.get_user_by_username(username)
        except Exception as e:
            raise UserNotFoundError(f"Failed to retrieve user: {str(e)}")
    
    def get_user_by_email(self, email: str) -> Optional[User]:
        """Retrieve user by their email address"""
        try:
            return self.user_repository.get_user_by_email(email)
        except Exception as e:
            raise UserNotFoundError(f"Failed to retrieve user: {str(e)}")



    """create methods"""

    def create_user(self, user: User) -> User:
        """Create a new user in the system"""
        try:
            # Business rules
            self.access_policy.assert_can_create(user)
            
            # Business validation: Check if user already exists
            if self._username_exists(user.username):
                raise UserAlreadyExistsError(f"User with username '{user.username}' already exists")
            
            # Business validation: Check if email already exists
            if self._email_exists(user.email):
                raise UserAlreadyExistsError(f"User with email '{user.email}' already exists")
            
            # Validate user data
            self._validate_user_data(user)
            
            # Create user via repository
            return self.user_repository.create_user(user)
            
        except (UserAlreadyExistsError, InvalidUserDataError):
            # Re-raise repository exceptions (including Cognito API errors)
            raise
        except Exception as e:
            raise InvalidUserDataError(f"Failed to create user: {str(e)}")



    """update methods"""

    def update_user(self, username: str, user_data: Dict[str, Any]) -> User:
        """Update user information"""
        try:
            # Business validation: Check if user exists
            existing_user = self.user_repository.get_user_by_username(username)
            if not existing_user:
                raise UserNotFoundError(f"User with username '{username}' not found")
            
            # Business validation: Check if email is being changed and already exists
            if 'email' in user_data and user_data['email'] != existing_user.email:
                email_user = self.user_repository.get_user_by_email(user_data['email'])
                if email_user and email_user.username != username:
                    raise UserAlreadyExistsError(f"User with email '{user_data['email']}' already exists")
            
            # Validate update data
            self._validate_update_data(user_data)
            
            # Update user via repository
            return self.user_repository.update_user(username, user_data)
            
        except (UserNotFoundError, InvalidUserDataError, UserAlreadyExistsError):
            # Re-raise repository exceptions 
            raise
        except Exception as e:
            raise InvalidUserDataError(f"Failed to update user: {str(e)}")



    """delete methods (soft delete)"""

    def disable_user(self, username: str) -> User:
        """Disable a user account (soft delete)"""
        try:
            # Check existence
            user = self.user_repository.get_user_by_username(username)
            if not user:
                raise UserNotFoundError(f"User with username {username} not found")
            
            # Business rules
            self.access_policy.assert_can_disable(user)
            
            # Disable user via repository
            return self.user_repository.disable_user(username)
            
        except (UserNotFoundError, CannotDeleteUserError):
            # Re-raise repository exceptions
            raise
        except Exception as e:
            raise InvalidUserDataError(f"Failed to disable user: {str(e)}")



    """other methods"""

    # done in congnito hosted UI in ALB. Left in case need to revert to backend authentication.
    # def authenticate_user(self, username: str, password: str) -> Optional[User]:
    #     """Authenticate user credentials"""
    #     try:
    #         # Validate input
    #         if not username or not password:
    #             raise AuthenticationError("Username and password are required")
            
    #         # Authenticate via repository
    #         return self.user_repository.authenticate_user(username, password)
            
    #     except AuthenticationError:
    #         # Re-raise authentication exceptions
    #         raise
    #     except Exception as e:
    #         raise AuthenticationError(f"Authentication failed: {str(e)}")
    
    def reset_password(self, email: str) -> bool:
        """Initiate password reset process"""
        try:
            # Validate email
            if not email or '@' not in email:
                raise InvalidUserDataError("Valid email address is required")
            
            # Reset password via repository
            return self.user_repository.reset_password(email)
            
        except (UserNotFoundError, InvalidUserDataError):
            # Re-raise repository exceptions
            raise
        except Exception as e:
            raise InvalidUserDataError(f"Failed to reset password: {str(e)}")



    """private helper methods"""
    
    def _validate_user_data(self, user: User) -> None:
        """Validate user data before creation"""
        if not user.given_name or not user.given_name.strip():
            raise InvalidUserDataError("Given name is required")
        
        if not user.family_name or not user.family_name.strip():
            raise InvalidUserDataError("Family name is required")
        
        if not user.email or '@' not in user.email:
            raise InvalidUserDataError("Valid email address is required")
        
        if not user.username or not user.username.strip():
            raise InvalidUserDataError("Username is required")
        
        if not user.role or user.role not in ['admin', 'agent']:
            raise InvalidUserDataError("Role must be 'admin' or 'agent'")

    def _validate_update_data(self, user_data: Dict[str, Any]) -> None:
        """Validate update data"""
        if 'given_name' in user_data and (not user_data['given_name'] or not user_data['given_name'].strip()):
            raise InvalidUserDataError("Given name cannot be empty")
        
        if 'family_name' in user_data and (not user_data['family_name'] or not user_data['family_name'].strip()):
            raise InvalidUserDataError("Family name cannot be empty")
        
        if 'email' in user_data and (not user_data['email'] or '@' not in user_data['email']):
            raise InvalidUserDataError("Valid email address is required")
        
        if 'role' in user_data and user_data['role'] not in ['admin', 'agent']:
            raise InvalidUserDataError("Role must be 'admin' or 'agent'")

    def _username_exists(self, username: str) -> bool:
        return self.user_repository.get_user_by_username(username) is not None

    def _email_exists(self, email: str) -> bool:
        return self.user_repository.get_user_by_email(email) is not None
