"""
Command Pattern for Route Handlers.
Eliminates repetitive session management and error handling code.

Follows Command Pattern and Template Method Pattern:
- Each route becomes a command
- Common transaction handling in base class
- Routes focus on business logic only
"""
from abc import ABC, abstractmethod
from typing import Any, Optional, Dict
import logging
from flask import request, g
from sqlalchemy.orm import Session
from pydantic import ValidationError
from app.database.connection import ISessionProvider, get_default_session_provider
from app.services.client_service import IClientService, get_client_service
from app.services.log_handler import ILogHandler, get_client_log_handler
from app.services.email_handler import IEmailHandler, get_client_email_handler
from app.services.error_handler import IErrorHandler, get_client_error_handler
from app.models.client import ClientCreate, ClientUpdate
from app.models.enums import VerificationStatus
from app.utils.date_parser import DateParser
from app.utils.field_comparator import FieldComparator
from app.utils.validation_error_handler import extract_validation_error_message
from app.exceptions.client_exceptions import ClientNotFoundError


class RouteCommand(ABC):
    """
    Abstract base command for route handlers.
    
    Template Method Pattern:
    - Defines algorithm structure (session management, error handling)
    - Subclasses implement business logic
    
    Follows Dependency Inversion Principle:
    - Depends on abstractions (ISessionProvider, IClientService, etc.)
    - Concrete implementations injected via constructor
    """
    
    def __init__(
        self,
        session_provider: Optional[ISessionProvider] = None,
        log_handler: Optional[ILogHandler] = None,
        email_handler: Optional[IEmailHandler] = None,
        error_handler: Optional[IErrorHandler] = None
    ):
        """
        Initialize command with dependencies.
        
        Follows Dependency Inversion Principle:
        - Accepts abstractions, not concrete implementations
        - Uses factory functions as defaults for convenience
        
        Args:
            session_provider: Database session provider (defaults to default provider)
            log_handler: Log handler (defaults to client log handler)
            email_handler: Email handler (defaults to client email handler)
            error_handler: Error handler (defaults to client error handler)
        """
        self._session_provider = session_provider or get_default_session_provider()
        self._log_handler = log_handler or get_client_log_handler()
        self._email_handler = email_handler or get_client_email_handler()
        self._error_handler = error_handler or get_client_error_handler()
        
        self.session: Optional[Session] = None
        self.service: Optional[IClientService] = None
    
    def _get_user_id_from_session(self) -> Optional[str]:
        """
        Extract user ID from Flask session/context.
        
        Returns:
            str: User ID (sub) from session, or None if not available
        """
        if hasattr(g, 'current_user') and g.current_user:
            return getattr(g.current_user, 'sub', None)
        return None
    
    
    def execute(self) -> tuple[Any, int]:
        """
        Template method that handles common concerns.
        
        Returns:
            tuple: (response_data, status_code)
        """
        self.session = self._session_provider.get_session()
        self.service = get_client_service(self.session)
        
        try:
            # Execute business logic (implemented by subclasses)
            result = self._execute_business_logic()
            self.session.commit()
            
            # Log action after successful commit (best effort - don't fail request if logging fails)
            logger = logging.getLogger(__name__)
            try:
                self._log_after_commit(result)
            except Exception as log_error:
                # Log logging failure but don't fail the request since DB transaction already committed
                logger.error(f"=== COMMAND_HANDLER: Failed to log after commit: {str(log_error)} ===", exc_info=True)
            
            # Send emails after successful commit (best effort - don't fail request if email fails)
            logger.info("=== COMMAND_HANDLER: Database commit successful, attempting to send emails ===")
            try:
                logger.info("=== COMMAND_HANDLER: Calling _send_emails_after_commit ===")
                self._send_emails_after_commit(result)
                logger.info("=== COMMAND_HANDLER: _send_emails_after_commit completed ===")
            except Exception as email_error:
                # Log email failure but don't fail the request since DB transaction already committed
                logger.error(f"=== COMMAND_HANDLER: Failed to send email after commit: {str(email_error)} ===", exc_info=True)
            return result
        except Exception as e:
            self.session.rollback()
            return self._handle_error(e)
        finally:
            self.session.close()
    
    def _log_after_commit(self, result: tuple[Any, int]) -> None:
        """
        Hook method for logging actions after successful commit.
        Override in subclasses to log actions.
        
        Args:
            result: The result tuple from _execute_business_logic
        """
        pass
    
    def _send_emails_after_commit(self, result: tuple[Any, int]) -> None:
        """
        Hook method for sending emails after successful commit.
        Override in subclasses to send emails.
        
        Args:
            result: The result tuple from _execute_business_logic
        """
        pass
    
    @abstractmethod
    def _execute_business_logic(self) -> tuple[Any, int]:
        """
        Execute the specific business logic for this route.
        
        Returns:
            tuple: (response_data, status_code)
        """
        pass
    
    def _handle_error(self, error: Exception) -> tuple[Dict[str, str], int]:
        """
        Handle errors with appropriate HTTP status codes.
        Delegates to ErrorHandler for extensible error handling.
        
        Follows Open/Closed Principle:
        - Can extend error handling by registering new exceptions in ErrorHandler
        - Base class doesn't need modification for new exception types
        
        Args:
            error: Exception that occurred
            
        Returns:
            tuple: (error_response, status_code)
        """
        return self._error_handler.handle_error(error)


class CreateClientCommand(RouteCommand):
    """Command for creating a client"""
    
    def __init__(self):
        super().__init__()
        self.created_client = None
    
    def _execute_business_logic(self) -> tuple[Any, int]:
        try:
            payload = request.get_json() or {}
            # Use g.current_user.sub which is set by the decorator
            agent_id = getattr(g.current_user, 'sub', None)
            if not agent_id:
                return {'error': 'User identity is missing'}, 400
            
            # Parse and normalize date_of_birth if present
            if 'date_of_birth' in payload and payload.get('date_of_birth'):
                try:
                    payload['date_of_birth'] = DateParser.parse_date(payload['date_of_birth'])
                except ValueError as e:
                    return {'error': str(e)}, 400
            
            client_data = ClientCreate(
                agent_id=agent_id,
                first_name=payload.get('first_name'),
                last_name=payload.get('last_name'),
                date_of_birth=payload.get('date_of_birth'),
                gender=payload.get('gender'),
                email=payload.get('email'),
                phone=payload.get('phone'),
                address=payload.get('address'),
                city=payload.get('city'),
                state=payload.get('state'),
                country=payload.get('country'),
                postal_code=payload.get('postal_code')
            )
            
            client = self.service.create_client(client_data)
            # Store client for email sending after commit
            self.created_client = client
            # Use model_dump with mode='json' to ensure dates are serialized as YYYY-MM-DD strings
            return client.model_dump(mode='json'), 201
            
        except ValidationError as e:
            error_message = extract_validation_error_message(e)
            return {'error': error_message}, 400
    
    def _log_after_commit(self, result: tuple[Any, int]) -> None:
        """Log CREATE_CLIENT action after successful commit"""
        if self.created_client:
            self._log_handler.log_create_client(self.created_client)
    
    def _send_emails_after_commit(self, result: tuple[Any, int]) -> None:
        """Send welcome email after successful commit"""
        if self.created_client:
            client_full_name = f"{self.created_client.first_name} {self.created_client.last_name}"
            self._email_handler.send_welcome_email(
                client_id=self.created_client.client_id,
                client_email=self.created_client.email,
                client_name=client_full_name,
                agent_id=self.created_client.agent_id
            )


class GetClientCommand(RouteCommand):
    """Command for getting a client by ID"""
    
    def __init__(self, client_id: str):
        super().__init__()
        self.client_id = client_id
        self.viewed_client = None
    
    def _execute_business_logic(self) -> tuple[Any, int]:
        client = self.service.get_client_by_id(self.client_id)
        if not client:
            return {'error': 'Client not found'}, 404
        
        # Store client for logging after commit
        self.viewed_client = client
        
        # Use model_dump with mode='json' to ensure dates are serialized as YYYY-MM-DD strings
        return client.model_dump(mode='json'), 200
    
    def _log_after_commit(self, result: tuple[Any, int]) -> None:
        """Log VIEW_CLIENT action after successful commit"""
        if self.viewed_client:
            # Get user info from session (the user viewing the client, not the client's agent)
            user_id = self._get_user_id_from_session()
            self._log_handler.log_view_client(self.client_id, user_id)


class GetAgentClientsCommand(RouteCommand):
    """Command for getting all clients by agent"""
    
    def _execute_business_logic(self) -> tuple[Any, int]:
        # Use g.current_user.sub which is set by the decorator
        agent_id = getattr(g.current_user, 'sub', None)
        if not agent_id:
            return {'error': 'User identity is missing'}, 400
        
        clients = self.service.get_clients_by_agent(agent_id)
        # Use model_dump with mode='json' to ensure dates are serialized as YYYY-MM-DD strings
        return [c.model_dump(mode='json') for c in clients], 200


class UpdateClientCommand(RouteCommand):
    """Command for updating a client"""
    
    def __init__(self, client_id: str):
        super().__init__()
        self.client_id = client_id
        self.updated_client = None
        self.existing_client = None  # Store existing client for before values
        self.updated_fields = None
        self.update_data = None  # Store the actual update data for logging
    
    def _normalize_payload_dates(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Normalize date fields in payload.
        
        Follows Single Responsibility Principle:
        - Only handles date normalization
        
        Args:
            payload: Request payload dictionary
            
        Returns:
            Payload with normalized dates
            
        Raises:
            ValueError: If date cannot be parsed
        """
        if 'date_of_birth' in payload and payload.get('date_of_birth'):
            payload['date_of_birth'] = DateParser.parse_date(payload['date_of_birth'])
        
        return payload
    
    def _find_changed_fields(
        self, 
        update_data: 'ClientUpdate', 
        existing_client: Any
    ) -> Dict[str, Any]:
        """
        Find fields that have actually changed.
        
        Follows Single Responsibility Principle:
        - Only handles field comparison logic
        
        Args:
            update_data: Validated update data
            existing_client: Existing client object
            
        Returns:
            Dictionary of only changed fields
        """
        all_update_data = update_data.dict(exclude_unset=True)
        return FieldComparator().find_changed_fields(all_update_data, existing_client)
    
    def _execute_business_logic(self) -> tuple[Any, int]:
        try:
            payload = request.get_json() or {}
            
            # Get existing client first for comparison
            existing_client = self.service.get_client_by_id(self.client_id)
            if not existing_client:
                raise ClientNotFoundError(f"Client {self.client_id} not found")
            
            # Parse and normalize date_of_birth if present
            payload = self._normalize_payload_dates(payload)
            
            # Validate the update data (all fields are provided, validation can use full context)
            update_data = ClientUpdate(**payload)
            
            # Compare with existing client to determine what actually changed
            changed_fields = self._find_changed_fields(update_data, existing_client)
            
            # If nothing changed, return existing client
            if not changed_fields:
                return existing_client.model_dump(mode='json'), 200
            
            # Create a new ClientUpdate with only changed fields for the actual update
            changed_update_data = ClientUpdate(**changed_fields)
            
            # Store changed fields for email notification and logging
            self.updated_fields = list(changed_fields.keys())
            self.update_data = changed_update_data  # Store for logging
            
            # Update client - service returns both existing and updated client
            existing_from_service, updated_client = self.service.update_client(self.client_id, changed_update_data)
            
            # Store clients for email sending and logging after commit
            # Use existing_client we already fetched (to avoid duplicate query)
            self.existing_client = existing_client
            self.updated_client = updated_client
            # Use model_dump with mode='json' to ensure dates are serialized as YYYY-MM-DD strings
            return updated_client.model_dump(mode='json'), 200
            
        except ValidationError as e:
            error_message = extract_validation_error_message(e)
            return {'error': error_message}, 400
    
    def _log_after_commit(self, result: tuple[Any, int]) -> None:
        """Log UPDATE_CLIENT action after successful commit"""
        if self.updated_client and self.update_data and self.existing_client and self.updated_fields:
            self._log_handler.log_update_client(
                client_id=self.client_id,
                existing_client=self.existing_client,
                update_data=self.update_data,
                updated_field_names=self.updated_fields,
                agent_id=self.updated_client.agent_id
            )
    
    def _send_emails_after_commit(self, result: tuple[Any, int]) -> None:
        """Send update email after successful commit"""
        if self.updated_client:
            client_full_name = f"{self.updated_client.first_name} {self.updated_client.last_name}"
            self._email_handler.send_update_email(
                client_id=self.updated_client.client_id,
                client_email=self.updated_client.email,
                client_name=client_full_name,
                updated_fields=self.updated_fields,
                agent_id=self.updated_client.agent_id
            )


class VerificationCommandFactory:
    """
    Factory for creating verification command instances.
    
    Follows Factory Pattern to create appropriate command based on verification status.
    Maintains Single Responsibility Principle by separating command creation logic.
    """
    
    @staticmethod
    def create(client_id: str, status: str) -> RouteCommand:
        """
        Create appropriate verification command based on status.
        
        Args:
            client_id: Client identifier
            status: Verification status ("Verified" or "Rejected")
            
        Returns:
            RouteCommand: Appropriate command instance
            
        Raises:
            ValueError: If status is invalid
        """
        
        try:
            verification_status = VerificationStatus(status)
        except ValueError:
            raise ValueError(f'Invalid status: {status}. Must be "Verified" or "Rejected"')
        
        if verification_status == VerificationStatus.VERIFIED:
            return VerifyClientCommand(client_id)
        elif verification_status == VerificationStatus.REJECTED:
            return RejectClientVerificationCommand(client_id)
        else:
            raise ValueError(f'Unsupported verification status: {status}')


class VerifyClientCommand(RouteCommand):
    """Command for verifying client identity (Verified status)"""
    
    def __init__(self, client_id: str):
        super().__init__()
        self.client_id = client_id
        self.verified_client = None
        self.existing_client = None  # Store existing client for before value
    
    def _execute_business_logic(self) -> tuple[Any, int]:
        
        try:
            # Update verification status - service returns both existing and updated client
            # Service raises ClientNotFoundError if client doesn't exist
            existing_client, updated_client = self.service.update_verification_status(
                self.client_id, VerificationStatus.VERIFIED
            )
            
            # Store clients for email sending and logging after commit
            self.existing_client = existing_client
            self.verified_client = updated_client
            # Use model_dump with mode='json' to ensure dates are serialized as YYYY-MM-DD strings
            return updated_client.model_dump(mode='json'), 200
            
        except ValueError as e:
            return {'error': str(e)}, 400
    
    def _log_after_commit(self, result: tuple[Any, int]) -> None:
        """Log UPDATE_VERIFICATION_STATUS action after successful commit"""
        if self.verified_client and self.existing_client:
            # Get before value from existing client
            before_status = self.existing_client.verification_status.value if self.existing_client.verification_status else ""
            
            log_handler = get_client_log_handler()
            log_handler.log_update_verification_status(
                client_id=self.client_id,
                before_status=before_status,
                after_status="Verified",
                agent_id=self.verified_client.agent_id
            )
    
    def _send_emails_after_commit(self, result: tuple[Any, int]) -> None:
        """Send verification success email after successful commit"""
        if self.verified_client:
            client_full_name = f"{self.verified_client.first_name} {self.verified_client.last_name}"
            self._email_handler.send_verification_email(
                client_id=self.verified_client.client_id,
                client_email=self.verified_client.email,
                client_name=client_full_name,
                agent_id=self.verified_client.agent_id
            )


class RejectClientVerificationCommand(RouteCommand):
    """Command for rejecting client verification (Rejected status)"""
    
    def __init__(self, client_id: str):
        super().__init__()
        self.client_id = client_id
        self.rejected_client = None
        self.existing_client = None  # Store existing client for before value
    
    def _execute_business_logic(self) -> tuple[Any, int]:
        
        try:
            # Update verification status - service returns both existing and updated client
            # Service raises ClientNotFoundError if client doesn't exist
            existing_client, updated_client = self.service.update_verification_status(
                self.client_id, VerificationStatus.REJECTED
            )
            
            # Store clients for email sending and logging after commit
            self.existing_client = existing_client
            self.rejected_client = updated_client
            # Use model_dump with mode='json' to ensure dates are serialized as YYYY-MM-DD strings
            return updated_client.model_dump(mode='json'), 200
            
        except ValueError as e:
            return {'error': str(e)}, 400
    
    def _log_after_commit(self, result: tuple[Any, int]) -> None:
        """Log UPDATE_VERIFICATION_STATUS action after successful commit"""
        if self.rejected_client and self.existing_client:
            # Get before value from existing client
            before_status = self.existing_client.verification_status.value if self.existing_client.verification_status else ""
            
            self._log_handler.log_update_verification_status(
                client_id=self.client_id,
                before_status=before_status,
                after_status="Rejected",
                agent_id=self.rejected_client.agent_id
            )
    
    def _send_emails_after_commit(self, result: tuple[Any, int]) -> None:
        """Send verification rejection email after successful commit"""
        if self.rejected_client:
            client_full_name = f"{self.rejected_client.first_name} {self.rejected_client.last_name}"
            self._email_handler.send_verification_rejected_email(
                client_id=self.rejected_client.client_id,
                client_email=self.rejected_client.email,
                client_name=client_full_name,
                agent_id=self.rejected_client.agent_id
            )


class DeleteClientCommand(RouteCommand):
    """Command for deleting a client"""
    
    def __init__(self, client_id: str):
        super().__init__()
        self.client_id = client_id
        self.deleted_client_info = None
    
    def _execute_business_logic(self) -> tuple[Any, int]:
        client_info = self.service.delete_client(self.client_id)
        if not client_info:
            return {'error': 'Client not found'}, 404
        # Store client info for email sending after commit
        self.deleted_client_info = client_info
        return '', 204
    
    def _log_after_commit(self, result: tuple[Any, int]) -> None:
        """Log DELETE_CLIENT action after successful commit"""
        if self.deleted_client_info:
            agent_id = self.deleted_client_info.get("agent_id")
            self._log_handler.log_delete_client(self.client_id, agent_id)
    
    def _send_emails_after_commit(self, result: tuple[Any, int]) -> None:
        """Send deletion email after successful commit"""
        if self.deleted_client_info:
            agent_id = self.deleted_client_info.get("agent_id")
            self._email_handler.send_deletion_email(
                client_id=self.deleted_client_info["client_id"],
                client_email=self.deleted_client_info["client_email"],
                client_name=self.deleted_client_info["client_name"],
                agent_id=agent_id
            )
