"""
User Query Strategies following Strategy Pattern.

Strategies encapsulate different ways to query users based on access permissions.
This follows Open/Closed Principle - new strategies can be added without modifying service.
"""
from abc import ABC, abstractmethod
from typing import List

try:
    # Lambda-style
    from model import User
    from model.user_role import UserRole
    from service.policies import UserAccessPolicy
    from repository import UserRepository
except ImportError:
    try:
        # Package-style
        from ..model import User
        from ..model.user_role import UserRole
        from .policies import UserAccessPolicy
        from ..repository import UserRepository
    except (ImportError, ValueError):
        # Test-style
        from backend.user.model import User
        from backend.user.model.user_role import UserRole
        from backend.user.service.policies import UserAccessPolicy
        from backend.user.repository import UserRepository


class UserQueryStrategy(ABC):
    """
    Abstract base class for user query strategies.
    
    Each strategy encapsulates a specific way to query users based on access permissions.
    """
    
    @abstractmethod
    def execute(self, repository: UserRepository, policy: UserAccessPolicy) -> List[User]:
        """
        Execute this query strategy against the repository.
        
        Args:
            repository: Repository instance to query from
            policy: Access policy instance (for accessing ROOT_ADMIN_ID if needed)
            
        Returns:
            List[User]: List of users matching the strategy's query
        """
        pass


class RootAdminQueryStrategy(UserQueryStrategy):
    """
    Strategy for RootAdmin: Query all users except RootAdmin itself.
    """
    
    def execute(self, repository: UserRepository, policy: UserAccessPolicy) -> List[User]:
        """Execute query for all users except RootAdmin"""
        return repository.get_all_users(policy.ROOT_ADMIN_ID)


class RegularAdminQueryStrategy(UserQueryStrategy):
    """
    Strategy for regular admins: Query only Agent group users.
    """
    
    def execute(self, repository: UserRepository, policy: UserAccessPolicy) -> List[User]:
        """Execute query for Agent group users only"""
        return repository.get_users_by_group(UserRole.AGENT.value.capitalize())


class UserQueryStrategyFactory:
    """
    Factory for creating appropriate user query strategies based on access policy.
    
    Uses policy's assert_can_read methods to determine which strategy to use.
    """
    
    @staticmethod
    def create(policy: UserAccessPolicy) -> UserQueryStrategy:
        """
        Create the appropriate query strategy based on current user's read permissions.
        
        Uses policy's assert_can_read_all_users() to determine which strategy to use.
        
        Args:
            policy: Access policy instance to check permissions
            
        Returns:
            UserQueryStrategy: Appropriate strategy for current user
        """
        if policy.assert_can_read_all_users():
            return RootAdminQueryStrategy()
        else:
            return RegularAdminQueryStrategy()

