"""
Client repository package.

This package contains the repository pattern implementation for client operations.
Following Repository Pattern and Dependency Inversion Principle for testability and flexibility.
"""
from .base_client_repository import BaseClientRepository
from .client_repository import ClientRepository

__all__ = ['BaseClientRepository', 'ClientRepository']
