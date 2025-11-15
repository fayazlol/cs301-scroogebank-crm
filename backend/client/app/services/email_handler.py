"""
Client Email Handler - Reusable email notification logic following SOLID principles.

Design Patterns:
- Strategy Pattern: Encapsulates email notification strategy
- Single Responsibility: Handles only email concerns
- Dependency Inversion: Depends on EmailNotifier abstraction

This handler separates email logic from route handlers, making it:
- Reusable across different routes
- Testable independently
- Easy to maintain and extend
"""
from abc import ABC, abstractmethod
import logging
from typing import Optional, List
from flask import session
from .email_notifier import EmailNotifier

logger = logging.getLogger(__name__)


class IEmailHandler(ABC):
    """
    Interface for email handler operations.
    
    Follows Dependency Inversion Principle:
    - Defines abstraction that command handlers depend on
    - Concrete implementations can be swapped without changing command handlers
    """
    
    @abstractmethod
    def send_welcome_email(
        self,
        client_id: str,
        client_email: str,
        client_name: str,
        agent_id: Optional[str] = None
    ) -> bool:
        """Send welcome email to new client."""
        pass
    
    @abstractmethod
    def send_update_email(
        self,
        client_id: str,
        client_email: str,
        client_name: str,
        updated_fields: List[str],
        agent_id: Optional[str] = None
    ) -> bool:
        """Send update notification email to client."""
        pass
    
    @abstractmethod
    def send_deletion_email(
        self,
        client_id: str,
        client_email: str,
        client_name: str,
        agent_id: Optional[str] = None
    ) -> bool:
        """Send deletion notification email to client."""
        pass
    
    @abstractmethod
    def send_verification_email(
        self,
        client_id: str,
        client_email: str,
        client_name: str,
        agent_id: Optional[str] = None
    ) -> bool:
        """Send verification success email to client."""
        pass
    
    @abstractmethod
    def send_verification_rejected_email(
        self,
        client_id: str,
        client_email: str,
        client_name: str,
        agent_id: Optional[str] = None
    ) -> bool:
        """Send verification rejection email to client."""
        pass


class ClientEmailHandler(IEmailHandler):
    """
    Handler for client email notifications.
    
    Follows Single Responsibility Principle:
    - Only handles email notification concerns
    - Extracts agent name from Flask session
    - Delegates actual email sending to EmailNotifier
    
    Follows Dependency Inversion Principle:
    - Depends on EmailNotifier, can be easily swapped
    """
    
    def __init__(self, email_notifier: Optional[EmailNotifier] = None):
        """
        Initialize email handler with email notifier dependency.
        
        Args:
            email_notifier: EmailNotifier instance (defaults to creating new instance)
        """
        self.email_notifier = email_notifier or EmailNotifier()
    
    def _get_agent_name_from_session(self, fallback_agent_id: Optional[str] = None) -> Optional[str]:
        """
        Extract agent name from Flask session.
        
        Args:
            fallback_agent_id: Unused parameter (kept for backward compatibility)
            
        Returns:
            Optional[str]: Agent's full name from session, or None if not available
        """
        user_data = session.get('user', {})
        agent_given_name = user_data.get('given_name', '')
        agent_family_name = user_data.get('family_name', '')
        agent_name = f"{agent_given_name} {agent_family_name}".strip()
        
        return agent_name if agent_name else None
    
    def _format_updated_fields(self, field_names: List[str]) -> List[str]:
        """
        Format field names from snake_case to readable format.
        
        Args:
            field_names: List of field names in snake_case
            
        Returns:
            List of formatted field names (e.g., "first_name" -> "First Name")
        """
        field_mapping = {
            'first_name': 'First Name',
            'last_name': 'Last Name',
            'date_of_birth': 'Date of Birth',
            'gender': 'Gender',
            'email': 'Email',
            'phone': 'Phone',
            'address': 'Address',
            'city': 'City',
            'state': 'State',
            'country': 'Country',
            'postal_code': 'Postal Code',
            'verification_status': 'Verification Status',
            'is_active': 'Account Status'
        }
        
        formatted = []
        for field in field_names:
            formatted.append(field_mapping.get(field, field.replace('_', ' ').title()))
        
        return formatted
    
    def send_welcome_email(
        self,
        client_id: str,
        client_email: str,
        client_name: str,
        agent_id: Optional[str] = None
    ) -> bool:
        """
        Send welcome email when client is created.
        
        Args:
            client_id: Client identifier
            client_email: Client email address
            client_name: Client full name
            agent_id: Agent identifier (optional, used to extract agent name)
            
        Returns:
            bool: True if email queued successfully
        """
        try:
            agent_name = self._get_agent_name_from_session(agent_id)
            return self.email_notifier.send_welcome_email(
                client_id=client_id,
                client_email=client_email,
                client_name=client_name,
                agent_name=agent_name
            )
        except Exception as e:
            logger.error(f"Failed to send welcome email for client '{client_id}': {str(e)}", exc_info=True)
            return False
    
    def send_update_email(
        self,
        client_id: str,
        client_email: str,
        client_name: str,
        updated_fields: List[str],
        agent_id: Optional[str] = None
    ) -> bool:
        """
        Send update email when client information is updated.
        
        Args:
            client_id: Client identifier
            client_email: Client email address
            client_name: Client full name
            updated_fields: List of field names that were updated (in snake_case)
            agent_id: Agent identifier (optional, used to extract agent name)
            
        Returns:
            bool: True if email queued successfully
        """
        try:
            agent_name = self._get_agent_name_from_session(agent_id)
            updated_attributes = self._format_updated_fields(updated_fields) if updated_fields else []
            
            return self.email_notifier.send_update_email(
                client_id=client_id,
                client_email=client_email,
                client_name=client_name,
                agent_name=agent_name,
                updated_attributes=updated_attributes
            )
        except Exception as e:
            logger.error(f"Failed to send update email for client '{client_id}': {str(e)}", exc_info=True)
            return False
    
    def send_deletion_email(
        self,
        client_id: str,
        client_email: str,
        client_name: str,
        agent_id: Optional[str] = None
    ) -> bool:
        """
        Send deletion email when client account is deactivated.
        
        Args:
            client_id: Client identifier
            client_email: Client email address
            client_name: Client full name
            agent_id: Agent identifier (optional, used to extract agent name)
            
        Returns:
            bool: True if email queued successfully
        """
        try:
            agent_name = self._get_agent_name_from_session(agent_id)
            return self.email_notifier.send_deletion_email(
                client_id=client_id,
                client_email=client_email,
                client_name=client_name,
                agent_name=agent_name
            )
        except Exception as e:
            logger.error(f"Failed to send deletion email for client '{client_id}': {str(e)}", exc_info=True)
            return False
    
    def send_verification_email(
        self,
        client_id: str,
        client_email: str,
        client_name: str,
        agent_id: Optional[str] = None
    ) -> bool:
        """
        Send verification email when client is verified.
        
        Args:
            client_id: Client identifier
            client_email: Client email address
            client_name: Client full name
            agent_id: Agent identifier (optional, used to extract agent name)
            
        Returns:
            bool: True if email queued successfully
        """
        try:
            agent_name = self._get_agent_name_from_session(agent_id)
            return self.email_notifier.send_verification_email(
                client_id=client_id,
                client_email=client_email,
                client_name=client_name,
                agent_name=agent_name
            )
        except Exception as e:
            logger.error(f"Failed to send verification email for client '{client_id}': {str(e)}", exc_info=True)
            return False
    
    def send_verification_rejected_email(
        self,
        client_id: str,
        client_email: str,
        client_name: str,
        agent_id: Optional[str] = None
    ) -> bool:
        """
        Send rejection email when client verification is rejected.
        
        Args:
            client_id: Client identifier
            client_email: Client email address
            client_name: Client full name
            agent_id: Agent identifier (optional, used to extract agent name)
            
        Returns:
            bool: True if email queued successfully
        """
        try:
            agent_name = self._get_agent_name_from_session(agent_id)
            return self.email_notifier.send_verification_rejected_email(
                client_id=client_id,
                client_email=client_email,
                client_name=client_name,
                agent_name=agent_name
            )
        except Exception as e:
            logger.error(f"Failed to send verification rejection email for client '{client_id}': {str(e)}", exc_info=True)
            return False


# Factory function for easy access
def get_client_email_handler() -> ClientEmailHandler:
    """
    Factory function to get client email handler instance.
    
    Returns:
        ClientEmailHandler: Handler instance with default email notifier
    """
    return ClientEmailHandler()

