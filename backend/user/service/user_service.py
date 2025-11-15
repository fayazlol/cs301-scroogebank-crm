from typing import Optional, List, Dict, Any

try:
    # Lambda-style
    from model import User, UserRole
    from repository import UserRepository
    from exceptions import (
        UserNotFoundError, InvalidUserDataError, UserAlreadyExistsError,
        UnauthorizedOperationError, RootAdminProtectedError, DisabledUserOperationError
    )
    from service.base_user_service import BaseUserService
    from service.policies import DefaultUserAccessPolicy, UserAccessPolicy
    from service.validators import UserValidator
    from service.strategies import UserQueryStrategyFactory
except ImportError:
    try:
        # Package-style
        from ..model import User, UserRole
        from ..repository import UserRepository
        from ..exceptions import (
            UserNotFoundError, InvalidUserDataError, UserAlreadyExistsError,
            UnauthorizedOperationError, RootAdminProtectedError, DisabledUserOperationError
        )
        from .base_user_service import BaseUserService
        from .policies import DefaultUserAccessPolicy, UserAccessPolicy
        from .validators import UserValidator
    except (ImportError, ValueError):
        # Test-style
        from backend.user.model import User, UserRole
        from backend.user.repository import UserRepository
        from backend.user.exceptions import (
            UserNotFoundError, InvalidUserDataError, UserAlreadyExistsError,
            UnauthorizedOperationError, RootAdminProtectedError, DisabledUserOperationError
        )
        from backend.user.service.base_user_service import BaseUserService
        from backend.user.service.policies import DefaultUserAccessPolicy, UserAccessPolicy
        from backend.user.service.validators import UserValidator
        from backend.user.service.strategies import UserQueryStrategyFactory

class UserService(BaseUserService):
    """Service layer for user management operations"""
    
    def __init__(self, user_repository: UserRepository, access_policy: Optional[UserAccessPolicy] = None, validator: Optional[UserValidator] = None):
        """
        Initialize the user service with a repository
        
        Args:
            user_repository: Repository implementation for user operations
            access_policy: Policy object encapsulating business rules (DI-friendly)
            validator: Validator for input validation (DI-friendly)
        """
        self.user_repository = user_repository
        self.access_policy = access_policy or DefaultUserAccessPolicy()
        self.validator = validator or UserValidator()




    """read methods"""

    def get_all_users(self) -> List[User]:
        """
        Get all users in the system, filtered based on current user's permissions.
        
        Uses Strategy Pattern:
        - Factory creates appropriate strategy based on policy's assert_can_read_all_users()
        - Strategy executes the appropriate repository query
        - Follows Open/Closed Principle - new strategies can be added without modifying service
        """
        try:
            # Factory creates appropriate strategy based on read permissions
            strategy = UserQueryStrategyFactory.create(self.access_policy)
            # Strategy executes query against repository
            return strategy.execute(self.user_repository, self.access_policy)
        except Exception as e:
            import traceback
            error_details = traceback.format_exc()
            print("=" * 80)
            print("ERROR in UserService.get_all_users:")
            print(f"Exception Type: {type(e).__name__}")
            print(f"Exception Message: {str(e)}")
            print("\nFull Traceback:")
            print(error_details)
            print("=" * 80)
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

    def create_user(self, user: User, current_username: str = None) -> User:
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
            self.validator.validate_user_data(user)
            
            # Create user via repository
            return self.user_repository.create_user(user)
            
        except (UserAlreadyExistsError, InvalidUserDataError, UnauthorizedOperationError):
            # Re-raise repository and policy exceptions
            raise
        except Exception as e:
            raise InvalidUserDataError(f"Failed to create user: {str(e)}")



    """update methods"""

    def update_user(self, username: str, user_data: Dict[str, Any], current_username: str = None) -> tuple[User, User]:
        """
        Update user information.
        
        Args:
            username: Username of the user to update
            user_data: Dictionary of fields to update
            current_username: Username of the current user performing the action (for authorization)
            
        Returns:
            tuple: (existing_user, updated_user) - both User objects
            
        Raises:
            UserNotFoundError: If user is not found
            UserAlreadyExistsError: If email update conflicts with existing user
            InvalidUserDataError: If update data is invalid
        """
        try:
            # Business validation: Check if user exists
            existing_user = self.user_repository.get_user_by_username(username)
            if not existing_user:
                raise UserNotFoundError(f"User with username '{username}' not found")
            
            # Business rules (check after fetching user to get enabled status)
            self.access_policy.assert_can_update(existing_user)
            
            # Business validation: Check if email is being changed and already exists
            if 'email' in user_data and user_data['email'] != existing_user.email:
                email_user = self.user_repository.get_user_by_email(user_data['email'])
                if email_user and email_user.username != username:
                    raise UserAlreadyExistsError(f"User with email '{user_data['email']}' already exists")
            
            # Validate update data
            self.validator.validate_update_data(user_data)
            
            # Update user via repository
            updated_user = self.user_repository.update_user(username, user_data)
            
            # Return both existing and updated users to avoid redundant calls
            return (existing_user, updated_user)
            
        except (UserNotFoundError, InvalidUserDataError, UserAlreadyExistsError, 
                UnauthorizedOperationError, RootAdminProtectedError, DisabledUserOperationError):
            # Re-raise repository and policy exceptions
            raise
        except Exception as e:
            raise InvalidUserDataError(f"Failed to update user: {str(e)}")



    """delete methods (soft delete)"""

    def disable_user(self, username: str, current_username: str = None) -> User:
        """
        Disable a user account (soft delete)
        
        Args:
            username: Username of the user to disable
            current_username: Username of the current user performing the action (for authorization)
        """
        try:
            # Check existence
            user = self.user_repository.get_user_by_username(username)
            if not user:
                raise UserNotFoundError(f"User with username {username} not found")
            
            # Business rules
            self.access_policy.assert_can_disable(user)
            
            # Disable user via repository
            return self.user_repository.disable_user(username)
            
        except (UserNotFoundError, UnauthorizedOperationError, RootAdminProtectedError):
            # Re-raise repository and policy exceptions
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
    
    # Commented out: Password reset is handled by Cognito Hosted UI
    # def reset_password(self, email: str) -> bool:
    #     """Initiate password reset process"""
    #     try:
    #         # Validate email
    #         if not email or '@' not in email:
    #             raise InvalidUserDataError("Valid email address is required")
    #         
    #         # Reset password via repository
    #         return self.user_repository.reset_password(email)
    #         
    #     except (UserNotFoundError, InvalidUserDataError):
    #         # Re-raise repository exceptions
    #         raise
    #     except Exception as e:
    #         raise InvalidUserDataError(f"Failed to reset password: {str(e)}")
    
    def reset_password(self, email: str) -> bool:
        """Password reset is handled by Cognito Hosted UI"""
        raise NotImplementedError("Password reset is handled by Cognito Hosted UI")



    """private helper methods"""
    
    def _username_exists(self, username: str) -> bool:
        return self.user_repository.get_user_by_username(username) is not None

    def _email_exists(self, email: str) -> bool:
        return self.user_repository.get_user_by_email(email) is not None
