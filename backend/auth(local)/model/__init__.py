"""
User model package for CRM User Management.

This package contains the User model and related enums for type safety
and validation using Pydantic.
"""

from .user import User
from .user_role import UserRole, UserRoleType

__all__ = ['User', 'UserRole', 'UserRoleType']
