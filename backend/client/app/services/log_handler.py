"""
Client Logging Handler - Reusable logging logic following SOLID principles.

Design Patterns:
- Strategy Pattern: Encapsulates logging strategy
- Single Responsibility: Handles only logging concerns
- Dependency Inversion: Depends on ClientLogger abstraction

This handler separates logging logic from route handlers, making it:
- Reusable across different routes
- Testable independently
- Easy to maintain and extend
"""
from abc import ABC, abstractmethod
import logging
from typing import Optional, Dict, Any, List
from flask import g, session
from .logger import ClientLogger, get_client_logger

logger = logging.getLogger(__name__)


class ILogHandler(ABC):
    """
    Interface for log handler operations.
    
    Follows Dependency Inversion Principle:
    - Defines abstraction that command handlers depend on
    - Concrete implementations can be swapped without changing command handlers
    """
    
    @abstractmethod
    def log_create_client(self, created_client: Any) -> None:
        """Log CREATE_CLIENT action."""
        pass
    
    @abstractmethod
    def log_view_client(self, client_id: str, user_id: Optional[str] = None) -> None:
        """Log VIEW_CLIENT action."""
        pass
    
    @abstractmethod
    def log_update_client(
        self,
        client_id: str,
        existing_client: Any,
        update_data: Any,
        updated_field_names: List[str],
        user_id: Optional[str] = None
    ) -> None:
        """Log UPDATE_CLIENT action with field change tracking."""
        pass
    
    @abstractmethod
    def log_update_verification_status(
        self,
        client_id: str,
        before_status: str,
        after_status: str,
        user_id: Optional[str] = None
    ) -> None:
        """Log UPDATE_VERIFICATION_STATUS action."""
        pass
    
    @abstractmethod
    def log_delete_client(self, client_id: str, user_id: Optional[str] = None) -> None:
        """Log DELETE_CLIENT action."""
        pass


class ClientLogHandler(ILogHandler):
    """
    Handler for client action logging.
    
    Follows Single Responsibility Principle:
    - Only handles logging concerns
    - Extracts user context from Flask
    - Delegates actual logging to ClientLogger
    
    Follows Dependency Inversion Principle:
    - Depends on ClientLogger abstraction, not concrete implementation
    """
    
    def __init__(self, client_logger: Optional[ClientLogger] = None):
        """
        Initialize log handler with logger dependency.
        
        Args:
            client_logger: ClientLogger instance (defaults to get_client_logger())
        """
        self.client_logger = client_logger or get_client_logger()
    
    def _get_user_id_from_context(self) -> Optional[str]:
        """
        Extract user ID from Flask context.
        
        Returns:
            Optional[str]: User ID (sub) from g.current_user, or None if not available
        """
        if hasattr(g, 'current_user') and g.current_user:
            return getattr(g.current_user, 'sub', None)
        return None
    
    def _get_user_name_from_context(self, fallback_user_id: Optional[str] = None) -> Optional[str]:
        """
        Extract user name from Flask session.
        
        For compliance logging, returns None if name is not available rather than
        creating fake/placeholder data that would corrupt the audit trail.
        
        Args:
            fallback_user_id: Unused parameter (kept for backward compatibility)
            
        Returns:
            Optional[str]: User's full name from session, or None if not available
        """
        user_data = session.get('user', {})
        user_given_name = user_data.get('given_name', '')
        user_family_name = user_data.get('family_name', '')
        user_name = f"{user_given_name} {user_family_name}".strip()
        
        # Return None if name is not available (logger handles None/empty with user_name or "")
        # This ensures audit trail integrity - no fake data in compliance logs
        return user_name if user_name else None
    
    def log_action(
        self,
        action: str,
        client_id: str,
        user_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Log a client action with automatic context extraction.
        
        This method encapsulates all logging logic:
        - Extracts user context
        - Handles errors gracefully
        - Delegates to ClientLogger
        
        Args:
            action: Action type (CREATE_CLIENT, UPDATE_CLIENT, etc.)
            client_id: Client identifier
            user_id: User identifier (optional, will extract from context if not provided)
            details: Additional details to log (optional)
        """
        try:
            # Use provided user_id or extract from context
            user_id = user_id or self._get_user_id_from_context()
            user_name = self._get_user_name_from_context(user_id)
            
            self.client_logger.log_client_action(
                action=action,
                client_id=client_id,
                user_id=user_id,
                user_name=user_name,
                details=details or {}
            )
        except Exception as e:
            # Log the error but don't fail the request
            logger.error(f"Failed to log client action '{action}' for client '{client_id}': {str(e)}", exc_info=True)
    
    def log_create_client(self, created_client: Any) -> None:
        """
        Log CREATE_CLIENT action.
        
        Args:
            created_client: Client object of the created client (must have client_id and agent_id attributes)
        """
        if not created_client:
            return
        
        client_id = getattr(created_client, 'client_id', None)
        # Extract user_id from agent_id field (domain model uses agent_id)
        user_id = getattr(created_client, 'agent_id', None)
        
        if not client_id:
            logger.warning("Cannot log CREATE_CLIENT: client_id is missing")
            return
        
        self.log_action("CREATE_CLIENT", client_id, user_id)
    
    def log_view_client(self, client_id: str, user_id: Optional[str] = None) -> None:
        """
        Log VIEW_CLIENT action.
        
        Args:
            client_id: Client identifier
            user_id: User identifier (optional, will extract from context if not provided)
        """
        self.log_action("VIEW_CLIENT", client_id, user_id)
    
    def log_update_client(
        self,
        client_id: str,
        existing_client: Any,
        update_data: Any,
        updated_field_names: List[str],
        user_id: Optional[str] = None
    ) -> None:
        """
        Log UPDATE_CLIENT action with field change tracking.
        
        Builds before/after mapping for changed fields internally.
        This follows Single Responsibility Principle by keeping
        logging formatting logic in the handler, not the command.
        
        Args:
            client_id: Client identifier
            existing_client: Existing client object (to get before values)
            update_data: Update data object (ClientUpdate) or dict with after values
            updated_field_names: List of field names that were changed
            user_id: User identifier (optional, will extract from context if not provided)
        """
        try:
            # Get the actual changed field values
            if hasattr(update_data, 'dict'):
                # Pydantic model
                changed_fields_dict = update_data.dict(exclude_unset=True)
            elif isinstance(update_data, dict):
                # Already a dict
                changed_fields_dict = update_data
            else:
                logger.warning(f"Cannot build updated_fields for client '{client_id}': update_data is not a dict or Pydantic model")
                changed_fields_dict = {}
            
            # Build before/after mapping for each changed field
            updated_fields_with_before_after = {}
            for field_name in updated_field_names:
                if field_name in changed_fields_dict:
                    # Get before value from existing client
                    before_value = getattr(existing_client, field_name, None)
                    after_value = changed_fields_dict[field_name]
                    updated_fields_with_before_after[field_name] = {
                        "before": before_value,
                        "after": after_value
                    }
            
            details = {"updated_fields": updated_fields_with_before_after} if updated_fields_with_before_after else {}
            self.log_action("UPDATE_CLIENT", client_id, user_id, details)
        except Exception as e:
            logger.error(f"Failed to build updated_fields for client '{client_id}': {str(e)}", exc_info=True)
            # Log without details if building fails
            self.log_action("UPDATE_CLIENT", client_id, user_id, {})
    
    def log_update_verification_status(
        self,
        client_id: str,
        before_status: str,
        after_status: str,
        user_id: Optional[str] = None
    ) -> None:
        """
        Log UPDATE_VERIFICATION_STATUS action.
        
        Args:
            client_id: Client identifier
            before_status: Verification status before update
            after_status: Verification status after update
            user_id: User identifier (optional, will extract from context if not provided)
        """
        details = {
            "verification_status": {
                "before": before_status,
                "after": after_status
            }
        }
        self.log_action("UPDATE_VERIFICATION_STATUS", client_id, user_id, details)
    
    def log_delete_client(self, client_id: str, user_id: Optional[str] = None) -> None:
        """
        Log DELETE_CLIENT action.
        
        Args:
            client_id: Client identifier
            user_id: User identifier (optional, will extract from context if not provided)
        """
        self.log_action("DELETE_CLIENT", client_id, user_id)


# Factory function for easy access
def get_client_log_handler() -> ClientLogHandler:
    """
    Factory function to get client log handler instance.
    
    Returns:
        ClientLogHandler: Handler instance with default logger
    """
    return ClientLogHandler()

