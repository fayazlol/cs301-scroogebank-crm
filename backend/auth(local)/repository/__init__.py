"""
User repository package for CRM User Management.

This package contains the repository pattern implementation for user operations
using Amazon Cognito as the backend service.
"""

from .base_user_repository import BaseUserRepository
from .user_repository import UserRepository

__all__ = ['BaseUserRepository', 'UserRepository']
