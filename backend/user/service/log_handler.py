"""
User Logging Handler - Reusable logging logic following SOLID principles.

Design Patterns:
- Strategy Pattern: Encapsulates logging strategy
- Single Responsibility: Handles only logging concerns
- Dependency Inversion: Depends on UserLogger abstraction

This handler separates logging logic from route handlers, making it:
- Reusable across different routes
- Testable independently
- Easy to maintain and extend
"""
import logging
from typing import Optional, Dict, Any
from flask import g, session
from .logger import UserLogger, get_user_logger

logger = logging.getLogger(__name__)


class UserLogHandler:
    """
    Handler for user action logging.
    
    Follows Single Responsibility Principle:
    - Only handles logging concerns
    - Extracts user context from Flask
    - Delegates actual logging to UserLogger
    
    Follows Dependency Inversion Principle:
    - Depends on UserLogger abstraction, not concrete implementation
    """
    
    def __init__(self, user_logger: Optional[UserLogger] = None):
        """
        Initialize log handler with logger dependency.
        
        Args:
            user_logger: UserLogger instance (defaults to get_user_logger())
        """
        self.user_logger = user_logger or get_user_logger()
    
    def _get_user_id_from_context(self) -> Optional[str]:
        """
        Extract user ID from Flask context.
        
        Returns:
            Optional[str]: User ID (sub) from g.current_user, or None if not available
        """
        if hasattr(g, 'current_user') and g.current_user:
            return getattr(g.current_user, 'sub', None)
        return None
    
    def _get_user_name_from_context(self) -> Optional[str]:
        """
        Extract user name from Flask context.
        
        For compliance logging, returns None if name is not available rather than
        creating fake/placeholder data that would corrupt the audit trail.
        
        Returns:
            Optional[str]: User's preferred_username from context, or None if not available
        """
        if hasattr(g, 'current_user') and g.current_user:
            return getattr(g.current_user, 'preferred_username', None)
        
        # Fallback to session if g.current_user not available
        user_data = session.get('user', {})
        username = user_data.get('username') or user_data.get('preferred_username')
        return username if username else None
    
    def log_action(
        self,
        action: str,
        target_user_id: Optional[str] = None,
        target_username: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Log a user action with automatic context extraction.
        
        This method encapsulates all logging logic:
        - Extracts user context
        - Handles errors gracefully
        - Delegates to UserLogger
        
        Args:
            action: Action type (CREATE_USER, UPDATE_USER, etc.)
            target_user_id: Target user's ID (optional, Cognito sub)
            target_username: Target user's username (optional)
            details: Additional details to log (optional)
        """
        try:
            user_id = self._get_user_id_from_context()
            user_name = self._get_user_name_from_context()
            
            self.user_logger.log_user_action(
                action=action,
                target_user_id=target_user_id,
                target_username=target_username,
                user_id=user_id,
                user_name=user_name,
                details=details or {}
            )
        except Exception as e:
            # Log the error but don't fail the request
            target_id_str = target_user_id or "unknown"
            logger.error(f"Failed to log user action '{action}' for user '{target_id_str}': {str(e)}", exc_info=True)
    
    def log_create_user(self, created_user: Any) -> None:
        """
        Log CREATE_USER action.
        
        Args:
            created_user: User object of the created user (must have id and username attributes)
        """
        target_user_id = getattr(created_user, 'id', None) if created_user else None
        target_username = getattr(created_user, 'username', None) if created_user else None
        self.log_action("CREATE_USER", target_user_id, target_username)
    
    def _build_updated_fields(
        self,
        existing_user: Any,
        update_data: Dict[str, Any]
    ) -> Dict[str, Dict[str, Any]]:
        """
        Build updated_fields dictionary by comparing existing user with update data.
        
        Follows Single Responsibility Principle:
        - Only handles field comparison logic for logging
        - Makes change tracking testable independently
        
        Args:
            existing_user: User model instance before update
            update_data: Dictionary of fields being updated
            
        Returns:
            Dictionary of changed fields with before/after values
        """
        updated_fields = {}
        
        # Trackable fields that should be logged when changed
        trackable_fields = ['given_name', 'family_name', 'email', 'role', 'enabled']
        
        for field_name in trackable_fields:
            if field_name in update_data:
                old_value = getattr(existing_user, field_name, None)
                new_value = update_data[field_name]
                
                # Only track if value actually changed
                if old_value != new_value:
                    updated_fields[field_name] = {
                        "before": old_value,
                        "after": new_value
                    }
        
        return updated_fields
    
    def log_update_user(
        self,
        target_username: str,
        existing_user: Any,
        update_data: Dict[str, Any]
    ) -> None:
        """
        Log UPDATE_USER action with automatic field change tracking.
        
        This method encapsulates all update logging logic:
        - Builds updated_fields by comparing existing user with update data
        - Extracts user context and target user ID/username
        - Handles errors gracefully
        
        Args:
            target_username: Username of the updated user (for error messages and logging)
            existing_user: User model instance before update
            update_data: Dictionary of fields being updated
        """
        try:
            # Extract target_user_id and target_username from existing user
            target_user_id = getattr(existing_user, 'id', None) if existing_user else None
            # Use existing_user.username if available, otherwise fall back to target_username parameter
            target_username_value = getattr(existing_user, 'username', None) if existing_user else target_username
            
            # Build updated_fields with before/after values
            updated_fields = self._build_updated_fields(existing_user, update_data)
            
            # Log with updated fields
            details = {"updated_fields": updated_fields} if updated_fields else {}
            self.log_action("UPDATE_USER", target_user_id, target_username_value, details)
        except Exception as e:
            # Log the error but don't fail the request
            logger.error(f"Failed to build updated_fields for '{target_username}': {str(e)}", exc_info=True)
            # Still try to log without field details
            target_user_id = getattr(existing_user, 'id', None) if existing_user else None
            target_username_value = getattr(existing_user, 'username', None) if existing_user else target_username
            self.log_action("UPDATE_USER", target_user_id, target_username_value, {})
    
    def log_disable_user(self, disabled_user: Any) -> None:
        """
        Log DISABLE_USER action.
        
        Args:
            disabled_user: User object of the disabled user (must have id and username attributes)
        """
        target_user_id = getattr(disabled_user, 'id', None) if disabled_user else None
        target_username = getattr(disabled_user, 'username', None) if disabled_user else None
        self.log_action("DISABLE_USER", target_user_id, target_username)
    
    def log_view_user(self, target_user: Any) -> None:
        """
        Log VIEW_USER action.
        
        Args:
            target_user: User object of the viewed user (must have id and username attributes)
        """
        target_user_id = getattr(target_user, 'id', None) if target_user else None
        target_username = getattr(target_user, 'username', None) if target_user else None
        self.log_action("VIEW_USER", target_user_id, target_username)
    
    def log_get_all_users(self) -> None:
        """
        Log GET_ALL_USERS action.
        """
        self.log_action("GET_ALL_USERS", None, None)  # No target user for list operations


# Factory function for easy access
def get_user_log_handler() -> UserLogHandler:
    """
    Factory function to get user log handler instance.
    
    Returns:
        UserLogHandler: Handler instance with default logger
    """
    return UserLogHandler()

