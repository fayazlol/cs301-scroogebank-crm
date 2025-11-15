import boto3
import os
from typing import Optional, List, Dict, Any
from botocore.exceptions import ClientError

try:
    # Lambda-style (module dir in sys.path)
    from model.user import User
    from model.user_role import UserRole
    from repository.base_user_repository import BaseUserRepository
    from exceptions import UserNotFoundError, InvalidUserDataError, UserAlreadyExistsError
except ImportError:
    try:
        # Package-style (imported as backend.user.repository.user_repository)
        from ..model.user import User
        from ..model.user_role import UserRole
        from .base_user_repository import BaseUserRepository
        from ..exceptions import UserNotFoundError, InvalidUserDataError, UserAlreadyExistsError
    except (ImportError, ValueError):
        # Test-style (full absolute imports)
        from backend.user.model.user import User
        from backend.user.model.user_role import UserRole
        from backend.user.repository.base_user_repository import BaseUserRepository
        from backend.user.exceptions import UserNotFoundError, InvalidUserDataError, UserAlreadyExistsError

class UserRepository(BaseUserRepository):

    """Cognito-based implementation of user repository"""
    
    def __init__(self):
        self.cognito_client = boto3.client('cognito-idp')
        self.user_pool_id = os.getenv('COGNITO_USER_POOL_ID')
        self.client_id = os.getenv('COGNITO_CLIENT_ID')
        
        if not self.user_pool_id:
            raise ValueError("COGNITO_USER_POOL_ID environment variable is required")



    """read methods"""

    def get_all_users(self, root_admin_id: str) -> List[User]:
        """
        Get all users from Cognito User Pool, excluding RootAdmin.
        
        Args:
            root_admin_id: Cognito sub (ID) of RootAdmin to exclude.
        
        Returns:
            List[User]: List of all users except RootAdmin
        """
        try:
            users = []
            paginator = self.cognito_client.get_paginator('list_users')
            
            for page in paginator.paginate(UserPoolId=self.user_pool_id):
                for user_data in page['Users']:
                    user = self._cognito_user_data_to_user(user_data)
                    if user and user.id != root_admin_id:
                        users.append(user)
            
            return users
            
        except ClientError as e:
            raise UserNotFoundError(f"Error retrieving all users: {str(e)}")
    
    def get_users_by_group(self, group_name: str) -> List[User]:
        """
        Get all users in a specific Cognito group.
        
        Args:
            group_name: Name of the Cognito group (e.g., "Agent", "Admin")
            
        Returns:
            List[User]: List of users in the specified group
        """
        try:
            users = []
            paginator = self.cognito_client.get_paginator('list_users_in_group')
            
            for page in paginator.paginate(
                UserPoolId=self.user_pool_id,
                GroupName=group_name
            ):
                for user_data in page['Users']:
                    user = self._cognito_user_data_to_user(user_data)
                    if user:
                        users.append(user)
            
            return users
            
        except ClientError as e:
            error_code = e.response.get('Error', {}).get('Code', 'Unknown')
            error_message = e.response.get('Error', {}).get('Message', str(e))
            # Print error details to console for debugging
            print("=" * 80)
            print(f"ERROR in UserRepository.get_users_by_group (group: '{group_name}'):")
            print(f"Cognito Error Code: {error_code}")
            print(f"Cognito Error Message: {error_message}")
            print(f"Full Error Response: {e.response}")
            print("=" * 80)
            raise UserNotFoundError(
                f"Error retrieving users in group '{group_name}': {error_code} - {error_message}"
            )
        except Exception as e:
            import traceback
            error_details = traceback.format_exc()
            # Print error details to console for debugging
            print("=" * 80)
            print(f"UNEXPECTED ERROR in UserRepository.get_users_by_group (group: '{group_name}'):")
            print(f"Exception Type: {type(e).__name__}")
            print(f"Exception Message: {str(e)}")
            print("\nFull Traceback:")
            print(error_details)
            print("=" * 80)
            raise UserNotFoundError(f"Unexpected error retrieving users in group '{group_name}': {str(e)}")
    
    def get_all_users_except_root_admin(self, root_admin_id: str) -> List[User]:
        """
        Get all users from Cognito User Pool, excluding RootAdmin by ID.
        
        Args:
            root_admin_id: The Cognito sub (ID) of the RootAdmin user to exclude
            
        Returns:
            List[User]: List of all users except RootAdmin
        """
        try:
            users = []
            paginator = self.cognito_client.get_paginator('list_users')
            
            for page in paginator.paginate(UserPoolId=self.user_pool_id):
                for user_data in page['Users']:
                    user = self._cognito_user_data_to_user(user_data)
                    if user and user.id != root_admin_id:
                        users.append(user)
            
            return users
            
        except ClientError as e:
            raise UserNotFoundError(f"Error retrieving users: {str(e)}")
    
    def get_user_by_username(self, username: str) -> Optional[User]:
        """Retrieve user by their username"""

        try:
            response = self.cognito_client.admin_get_user(
                UserPoolId=self.user_pool_id,
                Username=username
            )
            
            return self._cognito_response_to_user(response)
            
        except ClientError as e:
            if e.response['Error']['Code'] == 'UserNotFoundException':
                return None
            else:
                raise UserNotFoundError(f"Error retrieving user: {str(e)}")

    def get_user_by_email(self, email: str) -> Optional[User]:
        """Retrieve user by their email address"""

        try:
            # Use ListUsers with filter on email; AdminGetUser requires Username, not email
            response = self.cognito_client.list_users(
                UserPoolId=self.user_pool_id,
                Filter=f'email = "{email.lower()}"',
                Limit=1
            )
            users = response.get('Users', [])
            if not users:
                return None
            # Convert from list_users format
            return self._cognito_user_data_to_user(users[0])
            
        except ClientError as e:
            if e.response['Error']['Code'] == 'UserNotFoundException':
                return None
            else:
                raise UserNotFoundError(f"Error retrieving user: {str(e)}")
    


    """create methods"""

    def create_user(self, user: User) -> User:
        """
        Create a new user in Cognito User Pool with invite flow.
        
        Cognito will:
        - Generate a temporary password
        - Send welcome email with temporary password
        - Set user status to FORCE_CHANGE_PASSWORD (user must change password on first login)
        """
        
        try:
            # Create user in Cognito with invite email
            # If MessageAction isn't set, Cognito defaults to sending welcome message via email
            response = self.cognito_client.admin_create_user(
                UserPoolId=self.user_pool_id,
                Username=user.username,
                UserAttributes=[
                    {'Name': 'email', 'Value': user.email},
                    {'Name': 'given_name', 'Value': user.given_name},
                    {'Name': 'family_name', 'Value': user.family_name},
                    {'Name': 'email_verified', 'Value': 'true'}
                ],
                DesiredDeliveryMediums=['EMAIL']  # Send welcome message via email
                # MessageAction not specified = default behavior (sends welcome message with temp password)
            )
            
            # Get the created user's sub (ID) from attributes
            user_attributes = {attr['Name']: attr['Value'] for attr in response['User']['Attributes']}
            user_id = user_attributes.get('sub')
            
            # Add user to appropriate group based on role
            self._add_user_to_group(response['User']['Username'], user.role)
            
            # Return user with assigned ID
            return User(
                id=user_id,
                username=user.username,
                given_name=user.given_name,
                family_name=user.family_name,
                email=user.email,
                role=user.role,
            )
            
        except ClientError as e:
            if e.response['Error']['Code'] == 'UsernameExistsException':
                raise UserAlreadyExistsError(f"User with username {user.username} already exists")
            if e.response['Error']['Code'] == 'EmailExistsException':
                raise UserAlreadyExistsError(f"User with email {user.email} already exists")
            else:
                raise InvalidUserDataError(f"Failed to create user: {str(e)}")
    
    def update_user(self, username: str, user_data: Dict[str, Any]) -> User:
        """Update user information in Cognito"""
        """ NOTE: username is not updatable in Cognito """

        try:
            # Build user attributes for update
            user_attributes = []
            
            if 'given_name' in user_data:
                user_attributes.append({'Name': 'given_name', 'Value': user_data['given_name']})
            if 'family_name' in user_data:
                user_attributes.append({'Name': 'family_name', 'Value': user_data['family_name']})
            if 'email' in user_data:
                user_attributes.append({'Name': 'email', 'Value': user_data['email']})
            
            if user_attributes:
                self.cognito_client.admin_update_user_attributes(
                    UserPoolId=self.user_pool_id,
                    Username=username,
                    UserAttributes=user_attributes
                )
            
            # Update role if provided
            if 'role' in user_data:
                self._update_user_role(username, user_data['role'])
            
            # Return updated user
            return self.get_user_by_username(username)
            
        except ClientError as e:
            if e.response['Error']['Code'] == 'UserNotFoundException':
                raise UserNotFoundError(f"User {username} not found")
            else:
                raise InvalidUserDataError(f"Failed to update user: {str(e)}")
    
    def disable_user(self, username: str) -> User:
        """Disable a user account in Cognito"""

        try:
            self.cognito_client.admin_disable_user(
                UserPoolId=self.user_pool_id,
                Username=username
            )
            
            return self.get_user_by_username(username)
            
        except ClientError as e:
            if e.response['Error']['Code'] == 'UserNotFoundException':
                raise UserNotFoundError(f"User {username} not found")
            else:
                raise InvalidUserDataError(f"Failed to disable user: {str(e)}")
    
    # done in congnito hosted UI in ALB. Left in case need to revert to backend authentication.
    # def authenticate_user(self, username: str, password: str) -> Optional[User]:
    #     """Authenticate user credentials using Cognito"""
        
    #     try:
    #         response = self.cognito_client.admin_initiate_auth(
    #             UserPoolId=self.user_pool_id,
    #             ClientId=self.client_id,
    #             AuthFlow='ADMIN_NO_SRP_AUTH',
    #             AuthParameters={
    #                 'USERNAME': username,
    #                 'PASSWORD': password
    #             }
    #         )
            
    #         if response['AuthenticationResult']:
    #             # Get user info by username (which is now the Cognito Username)
    #             user = self.get_user_by_username(username)
    #             return user
            
    #         return None
            
    #     except ClientError as e:
    #         if e.response['Error']['Code'] in ['NotAuthorizedException', 'UserNotFoundException']:
    #             return None
    #         else:
    #             raise AuthenticationError(f"Authentication failed: {str(e)}")
    
    # Commented out: Password reset is handled by Cognito Hosted UI
    # def reset_password(self, email: str) -> bool:
    #     """Initiate password reset process in Cognito"""
    #
    #     try:
    #         self.cognito_client.forgot_password(
    #             ClientId=self.client_id,
    #             Username=email
    #         )
    #         return True
    #         
    #     except ClientError as e:
    #         if e.response['Error']['Code'] == 'UserNotFoundException':
    #             raise UserNotFoundError(f"User with email {email} not found")
    #         else:
    #             raise InvalidUserDataError(f"Failed to reset password: {str(e)}")
    
    def reset_password(self, email: str) -> bool:
        """Password reset is handled by Cognito Hosted UI"""
        raise NotImplementedError("Password reset is handled by Cognito Hosted UI")



    """private helper methods"""
    
    def _cognito_response_to_user(self, response: Dict) -> User:
        """Convert Cognito admin_get_user response to User object"""
        attributes = {attr['Name']: attr['Value'] for attr in response['UserAttributes']}
        
        # Get user's role from groups
        role = self._get_user_role(response['Username'])
        
        # Get enabled status from Cognito response
        enabled = response.get('Enabled', True)
        
        return User(
            id=attributes.get('sub', ''),
            username=response['Username'],
            given_name=attributes.get('given_name', ''),
            family_name=attributes.get('family_name', ''),
            email=attributes.get('email', ''),
            role=role,
            enabled=enabled,
        )
    
    def _cognito_user_data_to_user(self, user_data: Dict) -> Optional[User]:
        """Convert Cognito list_users user data to User object"""
        try:
            attributes = {attr['Name']: attr['Value'] for attr in user_data['Attributes']}
            
            # Get user's role from groups
            role = self._get_user_role(user_data['Username'])
            
            # Get enabled status from Cognito response
            enabled = user_data.get('Enabled', True)
            
            return User(
                id=attributes.get('sub', ''),
                username=user_data['Username'],
                given_name=attributes.get('given_name', ''),
                family_name=attributes.get('family_name', ''),
                email=attributes.get('email', ''),
                role=role,
                enabled=enabled,
            )
        except Exception:
            return None
    
    def _get_user_role(self, username: str) -> str:
        """Get user's role from Cognito groups"""
        try:
            response = self.cognito_client.admin_list_groups_for_user(
                UserPoolId=self.user_pool_id,
                Username=username
            )
            
            groups = [group['GroupName'] for group in response['Groups']]
            
            if not groups:
                raise InvalidUserDataError(f"User {username} has no role assigned")
            
            # Return the first group as role, convert to lowercase
            role = groups[0].lower()
            valid_roles = {UserRole.ADMIN.value, UserRole.AGENT.value}
            if role not in valid_roles:
                raise InvalidUserDataError(f"User {username} has invalid role: {role}")
            
            return role
            
        except ClientError as e:
            raise InvalidUserDataError(f"Failed to get user role: {str(e)}")
    
    def _add_user_to_group(self, username: str, role: str):
        """Add user to appropriate Cognito group"""
        try:
            # Validate role
            valid_roles = {UserRole.ADMIN.value, UserRole.AGENT.value}
            if role not in valid_roles:
                raise InvalidUserDataError(f"Invalid role: {role}. Must be '{UserRole.ADMIN.value}' or '{UserRole.AGENT.value}'")
            
            # Convert role to capitalized group name for Cognito
            group_name = role.capitalize()
            self.cognito_client.admin_add_user_to_group(
                UserPoolId=self.user_pool_id,
                Username=username,
                GroupName=group_name
            )
        except ClientError as e:
            if e.response['Error']['Code'] == 'ResourceNotFoundException':
                raise InvalidUserDataError(f"Group '{group_name}' does not exist. Only 'Admin' and 'Agent' groups are allowed.")
            else:
                raise InvalidUserDataError(f"Failed to add user to group: {str(e)}")
    
    def _update_user_role(self, username: str, new_role: str):
        """Update user's role by changing their group membership"""
        try:
            # Validate role
            valid_roles = {UserRole.ADMIN.value, UserRole.AGENT.value}
            if new_role not in valid_roles:
                raise InvalidUserDataError(f"Invalid role: {new_role}. Must be '{UserRole.ADMIN.value}' or '{UserRole.AGENT.value}'")
            
            # Get current groups
            response = self.cognito_client.admin_list_groups_for_user(
                UserPoolId=self.user_pool_id,
                Username=username
            )
            
            # Remove from current groups
            for group in response['Groups']:
                self.cognito_client.admin_remove_user_from_group(
                    UserPoolId=self.user_pool_id,
                    Username=username,
                    GroupName=group['GroupName']
                )
            
            # Add to new group
            self._add_user_to_group(username, new_role)
            
        except ClientError as e:
            raise InvalidUserDataError(f"Failed to update user role: {str(e)}")
    
