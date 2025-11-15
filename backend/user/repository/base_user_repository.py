from abc import ABC, abstractmethod
from typing import Optional, List, Dict, Any

try:
    # Lambda-style
    from model.user import User
    from model.user_role import UserRole
except ImportError:
    try:
        # Package-style
        from ..model.user import User
        from ..model.user_role import UserRole
    except (ImportError, ValueError):
        # Test-style
        from backend.user.model.user import User
        from backend.user.model.user_role import UserRole

class BaseUserRepository(ABC):
    """Abstract base class for user repository operations"""



    """read methods"""
    @abstractmethod
    def get_all_users(self) -> List[User]:
        """
        Get all users in the system. Used to render/view all users in the system for admin to see.
        
        Returns:
            List[User]: List of all users
        """
        pass

    @abstractmethod
    def get_user_by_username(self, username: str) -> Optional[User]:
        """
        Retrieve user by their username. This is used to get details of a specific user by username.
        
        Args:
            username: User's username
            
        Returns:
            User: User object if found, None otherwise
            
        Raises:
            UserNotFoundError: If user is not found
        """
        pass
    
    @abstractmethod
    def get_user_by_email(self, email: str) -> Optional[User]:
        """
        Retrieve user by their email address. Used to check if email is already in use.
        
        Args:
            email: User's email address
            
        Returns:
            User: User object if found, None otherwise
            
        Raises:
            UserNotFoundError: If user is not found
        """
        pass



    """create methods"""

    @abstractmethod
    def create_user(self, user: User) -> User:
        """
        Create a new user in the system. Used to allow admin to create new user in user pool.
        
        Args:
            user: User object with required fields (given_name, family_name, email, username, role)
            
        Returns:
            User: Created user with assigned ID
            
        Raises:
            UserAlreadyExistsError: If user with email already exists
            InvalidUserDataError: If user data is invalid
        """
        pass
  


    """update methods"""

    @abstractmethod
    def update_user(self, username: str, user_data: Dict[str, Any]) -> User:
        """
        Update user information. Used to allow admin to update existing user in user pool.
        
        Args:
            username: User's username (NOTE: username is not updatable in Cognito)
            user_data: Dictionary containing fields to update
            
        Returns:
            User: Updated user object
            
        Raises:
            UserNotFoundError: If user is not found
            InvalidUserDataError: If update data is invalid
        """
        pass
    


    """delete methods (soft delete)"""

    @abstractmethod
    def disable_user(self, username: str) -> User:
        """
        Disable a user account (soft delete). Used to allow admin to disable user in user pool (for compliance reasons hard delete is not allowed).
        
        Args:
            username: User's username
            
        Returns:
            User: Updated user object with disabled status
            
        Raises:
            UserNotFoundError: If user is not found
        """
        pass
    


    """other methods"""

    # done in congnito hosted UI in ALB. Left in case need to revert to backend authentication.
    # @abstractmethod
    # def authenticate_user(self, username: str, password: str) -> Optional[User]:
    #     """
    #     Authenticate user credentials
        
    #     Args:
    #         username: User's username
    #         password: User's password
            
    #     Returns:
    #         User: User object if authentication successful, None otherwise
            
    #     Raises:
    #         AuthenticationError: If authentication fails
    #     """
    #     pass
    
    @abstractmethod
    def reset_password(self, email: str) -> bool:
        """
        Initiate password reset process
        
        Args:
            email: User's email address
            
        Returns:
            bool: True if reset process initiated successfully
            
        Raises:
            UserNotFoundError: If user is not found
        """
        pass
    

