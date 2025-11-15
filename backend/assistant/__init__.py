"""
AI Assistant Lambda package for Scrooge Global Bank CRM System.
"""

__version__ = "1.0.0"

from . import assistant_service
from . import lambda_handler

__all__ = ['assistant_service', 'lambda_handler']
