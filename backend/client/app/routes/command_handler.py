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
from flask import request, jsonify, g, session
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError, OperationalError, DatabaseError
from app.database.connection import get_db_session
from app.services import ClientService
from app.exceptions.client_exceptions import (
    ClientNotFoundError,
    DuplicateEmailError,
    DuplicatePhoneError,
    InvalidClientDataError,
    InvalidDateOfBirthError,
    InvalidPhoneFormatError,
    InvalidNameError,
    InvalidPostalCodeError,
    InvalidCountryError,
    InvalidGenderError
)


class RouteCommand(ABC):
    """
    Abstract base command for route handlers.
    
    Template Method Pattern:
    - Defines algorithm structure (session management, error handling)
    - Subclasses implement business logic
    """
    
    def __init__(self):
        self.session: Optional[Session] = None
        self.service: Optional[ClientService] = None
    
    def _get_agent_name_from_session(self, fallback_agent_id: Optional[str] = None) -> str:
        """
        Extract agent name from Flask session.
        
        Args:
            fallback_agent_id: Optional agent ID to use if name is not available in session
            
        Returns:
            str: Agent's full name, or fallback string if not available
        """
        user_data = session.get('user', {})
        agent_given_name = user_data.get('given_name', '')
        agent_family_name = user_data.get('family_name', '')
        agent_name = f"{agent_given_name} {agent_family_name}".strip()
        
        # Fallback to agent_id if name is not available
        if not agent_name:
            if fallback_agent_id:
                agent_name = f"Agent {fallback_agent_id}"
            else:
                agent_name = "Your Agent"
        
        return agent_name
    
    def _format_updated_fields(self, field_names: list) -> list:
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
    
    def execute(self) -> tuple[Any, int]:
        """
        Template method that handles common concerns.
        
        Returns:
            tuple: (response_data, status_code)
        """
        self.session = get_db_session()
        self.service = ClientService(self.session)
        
        try:
            # Execute business logic (implemented by subclasses)
            result = self._execute_business_logic()
            self.session.commit()
            
            # Log action after successful commit (best effort - don't fail request if logging fails)
            import logging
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
        All validation errors are returned to the frontend with clear messages.
        
        Args:
            error: Exception that occurred
            
        Returns:
            tuple: (error_response, status_code)
        """
        # 404 - Not Found errors
        if isinstance(error, ClientNotFoundError):
            return {'error': str(error)}, 404
        
        # 409 - Conflict errors (duplicates)
        elif isinstance(error, (DuplicateEmailError, DuplicatePhoneError)):
            return {'error': str(error)}, 409
        
        # 400 - Bad Request errors (validation failures)
        elif isinstance(error, (
            InvalidClientDataError,
            InvalidDateOfBirthError,
            InvalidPhoneFormatError,
            InvalidNameError,
            InvalidPostalCodeError,
            InvalidCountryError,
            InvalidGenderError,
            ValueError
        )):
            return {'error': str(error)}, 400
        
        # 500 - Database errors
        elif isinstance(error, (IntegrityError, OperationalError, DatabaseError)):
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Database error: {type(error).__name__}: {str(error)}", exc_info=True)
            # Extract meaningful error message from database error
            error_message = str(error.orig) if hasattr(error, 'orig') else str(error)
            return {'error': f"Database error: {error_message}"}, 500
        
        else:
            # Log unexpected errors for debugging
            import traceback
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Unexpected error: {type(error).__name__}: {str(error)}")
            logger.error(traceback.format_exc())
            
            # Return actual error message for better debugging
            # In production, you might want to hide details, but for now show the error
            error_message = str(error) if str(error) else 'Internal server error'
            
            # Provide context based on error type
            error_type_name = type(error).__name__
            if 'AttributeError' in error_type_name or 'TypeError' in error_type_name:
                error_message = f"Application error: {error_message}"
            
            return {'error': error_message}, 500


class CreateClientCommand(RouteCommand):
    """Command for creating a client"""
    
    def __init__(self):
        super().__init__()
        self.created_client = None
    
    def _execute_business_logic(self) -> tuple[Any, int]:
        from app.models.client import ClientCreate
        from pydantic import ValidationError
        from datetime import datetime
        
        try:
            payload = request.get_json() or {}
            # Use g.current_user.sub which is set by the decorator
            agent_id = getattr(g.current_user, 'sub', None)
            if not agent_id:
                return {'error': 'User identity is missing'}, 400
            
            # Parse and normalize date_of_birth if present
            from app.utils.date_parser import DateParser
            if 'date_of_birth' in payload and payload.get('date_of_birth'):
                try:
                    payload['date_of_birth'] = DateParser.parse_date(payload['date_of_birth'])
                except ValueError as e:
                    return {'error': str(e)}, 400
            
            client_data = ClientCreate(
                agent_id=agent_id,
                first_name=payload.get('first_name'),
                last_name=payload.get('last_name'),
                date_of_birth=date_of_birth,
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
            # Extract meaningful error messages from Pydantic ValidationError
            # Pydantic wraps custom exceptions, so we need to extract the message from error details
            error_messages = []
            
            for error in e.errors():
                # Pydantic stores custom exception messages in the 'msg' field
                # The message format is usually the exception message itself
                if 'msg' in error:
                    msg = error['msg']
                    # Check if this looks like one of our custom error messages
                    # Custom exceptions have descriptive messages like:
                    # "Phone number must be in format +1234567890 with 10-15 digits after +"
                    error_messages.append(msg)
                elif 'type' in error:
                    # Fallback to error type if message not available
                    error_messages.append(f"Validation error: {error.get('type', 'unknown')}")
                else:
                    error_messages.append(str(error))
            
            # Return the first error message (most relevant)
            # This will be the actual validation error message from our custom exceptions
            error_message = error_messages[0] if error_messages else 'Validation error'
            return {'error': error_message}, 400
    
    def _log_after_commit(self, result: tuple[Any, int]) -> None:
        """Log CREATE_CLIENT action after successful commit"""
        if self.created_client:
            from app.services.logger import get_client_logger
            agent_name = self._get_agent_name_from_session(self.created_client.agent_id)
            logger = get_client_logger()
            logger.log_client_action(
                action="CREATE_CLIENT",
                client_id=self.created_client.client_id,
                user_id=self.created_client.agent_id,
                user_name=agent_name,
                details={}
            )
    
    def _send_emails_after_commit(self, result: tuple[Any, int]) -> None:
        """Send welcome email after successful commit"""
        import logging
        logger = logging.getLogger(__name__)
        logger.info("=== CREATE_CLIENT_EMAIL: Starting email send after commit ===")
        logger.info(f"=== CREATE_CLIENT_EMAIL: self.created_client = {self.created_client} ===")
        
        if self.created_client:
            logger.info(f"=== CREATE_CLIENT_EMAIL: Client exists - ID: {self.created_client.client_id}, Email: {self.created_client.email} ===")
            try:
                from app.services.email_notifier import EmailNotifier
                logger.info("=== CREATE_CLIENT_EMAIL: Importing EmailNotifier ===")
                email_notifier = EmailNotifier()
                logger.info(f"=== CREATE_CLIENT_EMAIL: EmailNotifier created, email_queue_url = {email_notifier.email_queue_url} ===")
                client_full_name = f"{self.created_client.first_name} {self.created_client.last_name}"
                agent_name = self._get_agent_name_from_session(self.created_client.agent_id)
                logger.info(f"=== CREATE_CLIENT_EMAIL: Agent name extracted: {agent_name} ===")
                logger.info(f"=== CREATE_CLIENT_EMAIL: Attempting to send welcome email to {self.created_client.email}, Name: {client_full_name} ===")
                success = email_notifier.send_welcome_email(
                    client_id=self.created_client.client_id,
                    client_email=self.created_client.email,
                    client_name=client_full_name,
                    agent_name=agent_name
                )
                logger.info(f"=== CREATE_CLIENT_EMAIL: Welcome email send result: {success} ===")
            except Exception as e:
                logger.error(f"=== CREATE_CLIENT_EMAIL: Exception during email send: {str(e)} ===", exc_info=True)
                raise
        else:
            logger.warning("=== CREATE_CLIENT_EMAIL: No client created (self.created_client is None), skipping email ===")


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
            from app.services.logger import get_client_logger
            agent_name = self._get_agent_name_from_session(self.viewed_client.agent_id)
            logger = get_client_logger()
            logger.log_client_action(
                action="VIEW_CLIENT",
                client_id=self.client_id,
                user_id=self.viewed_client.agent_id,
                user_name=agent_name,
                details={}
            )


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
        """
        from app.utils.date_parser import DateParser
        
        if 'date_of_birth' in payload and payload.get('date_of_birth'):
            try:
                payload['date_of_birth'] = DateParser.parse_date(payload['date_of_birth'])
            except ValueError as e:
                # Return error will be handled by ValidationError catch
                raise ValueError(str(e))
        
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
        from app.utils.field_comparator import FieldComparator
        
        all_update_data = update_data.dict(exclude_unset=True)
        comparator = FieldComparator()
        return comparator.find_changed_fields(all_update_data, existing_client)
    
    def _execute_business_logic(self) -> tuple[Any, int]:
        from app.models.client import ClientUpdate
        from pydantic import ValidationError
        
        try:
            payload = request.get_json() or {}
            
            # Get existing client first for comparison
            existing_client = self.service.get_client_by_id(self.client_id)
            if not existing_client:
                raise ClientNotFoundError(f"Client {self.client_id} not found")
            
            # Parse and normalize date_of_birth if present
            try:
                payload = self._normalize_payload_dates(payload)
            except ValueError as e:
                return {'error': str(e)}, 400
            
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
            # Extract meaningful error messages from Pydantic ValidationError (same as create)
            # Pydantic wraps custom exceptions, so we need to extract the message from error details
            error_messages = []
            
            for error in e.errors():
                # Pydantic stores custom exception messages in the 'msg' field
                # The message format is usually the exception message itself
                if 'msg' in error:
                    msg = error['msg']
                    # Check if this looks like one of our custom error messages
                    # Custom exceptions have descriptive messages like:
                    # "Phone number must be in format +1234567890 with 10-15 digits after +"
                    error_messages.append(msg)
                elif 'type' in error:
                    # Fallback to error type if message not available
                    error_messages.append(f"Validation error: {error.get('type', 'unknown')}")
                else:
                    error_messages.append(str(error))
            
            # Return the first error message (most relevant)
            # This will be the actual validation error message from our custom exceptions
            error_message = error_messages[0] if error_messages else 'Validation error'
            return {'error': error_message}, 400
    
    def _log_after_commit(self, result: tuple[Any, int]) -> None:
        """Log UPDATE_CLIENT action after successful commit"""
        if self.updated_client and self.update_data and self.existing_client:
            from app.services.logger import get_client_logger
            agent_name = self._get_agent_name_from_session(self.updated_client.agent_id)
            
            # Get the actual changed field values (already filtered to only changed fields)
            changed_fields_dict = self.update_data.dict(exclude_unset=True)
            
            # Build before/after mapping for each changed field
            # Only log fields that actually changed (self.updated_fields contains the changed field names)
            updated_fields_with_before_after = {}
            for field_name in self.updated_fields:
                if field_name in changed_fields_dict:
                    # Get before value from existing client
                    before_value = getattr(self.existing_client, field_name, None)
                    after_value = changed_fields_dict[field_name]
                    updated_fields_with_before_after[field_name] = {
                        "before": before_value,
                        "after": after_value
                    }
            
            logger = get_client_logger()
            logger.log_client_action(
                action="UPDATE_CLIENT",
                client_id=self.client_id,
                user_id=self.updated_client.agent_id,
                user_name=agent_name,
                details={
                    "updated_fields": updated_fields_with_before_after
                }
            )
    
    def _send_emails_after_commit(self, result: tuple[Any, int]) -> None:
        """Send update email after successful commit"""
        import logging
        logger = logging.getLogger(__name__)
        logger.info("=== UPDATE_CLIENT_EMAIL: Starting email send after commit ===")
        logger.info(f"=== UPDATE_CLIENT_EMAIL: self.updated_client = {self.updated_client} ===")
        
        if self.updated_client:
            logger.info(f"=== UPDATE_CLIENT_EMAIL: Client exists - ID: {self.updated_client.client_id}, Email: {self.updated_client.email} ===")
            try:
                from app.services.email_notifier import EmailNotifier
                logger.info("=== UPDATE_CLIENT_EMAIL: Importing EmailNotifier ===")
                email_notifier = EmailNotifier()
                logger.info(f"=== UPDATE_CLIENT_EMAIL: EmailNotifier created, email_queue_url = {email_notifier.email_queue_url} ===")
                client_full_name = f"{self.updated_client.first_name} {self.updated_client.last_name}"
                
                # Extract agent name from session
                agent_name = self._get_agent_name_from_session(self.updated_client.agent_id)
                logger.info(f"=== UPDATE_CLIENT_EMAIL: Agent name extracted: {agent_name} ===")
                
                # Format updated fields for display
                updated_attributes = self._format_updated_fields(self.updated_fields) if self.updated_fields else []
                logger.info(f"=== UPDATE_CLIENT_EMAIL: Updated fields: {self.updated_fields}, Formatted: {updated_attributes} ===")
                
                logger.info(f"=== UPDATE_CLIENT_EMAIL: Attempting to send update email to {self.updated_client.email}, Name: {client_full_name} ===")
                success = email_notifier.send_update_email(
                    client_id=self.updated_client.client_id,
                    client_email=self.updated_client.email,
                    client_name=client_full_name,
                    agent_name=agent_name,
                    updated_attributes=updated_attributes
                )
                logger.info(f"=== UPDATE_CLIENT_EMAIL: Update email send result: {success} ===")
            except Exception as e:
                logger.error(f"=== UPDATE_CLIENT_EMAIL: Exception during email send: {str(e)} ===", exc_info=True)
                raise
        else:
            logger.warning("=== UPDATE_CLIENT_EMAIL: No client updated (self.updated_client is None), skipping email ===")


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
        from app.models.enums import VerificationStatus
        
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
        from app.models.enums import VerificationStatus
        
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
            from app.services.logger import get_client_logger
            agent_name = self._get_agent_name_from_session(self.verified_client.agent_id)
            
            # Get before value from existing client
            before_status = self.existing_client.verification_status.value if self.existing_client.verification_status else ""
            
            logger = get_client_logger()
            logger.log_client_action(
                action="UPDATE_VERIFICATION_STATUS",
                client_id=self.client_id,
                user_id=self.verified_client.agent_id,
                user_name=agent_name,
                details={
                    "verification_status": {
                        "before": before_status,
                        "after": "Verified"
                    }
                }
            )
    
    def _send_emails_after_commit(self, result: tuple[Any, int]) -> None:
        """Send verification success email after successful commit"""
        if self.verified_client:
            from app.services.email_notifier import EmailNotifier
            email_notifier = EmailNotifier()
            client_full_name = f"{self.verified_client.first_name} {self.verified_client.last_name}"
            agent_name = self._get_agent_name_from_session(self.verified_client.agent_id)
            
            email_notifier.send_verification_email(
                client_id=self.verified_client.client_id,
                client_email=self.verified_client.email,
                client_name=client_full_name,
                agent_name=agent_name
            )


class RejectClientVerificationCommand(RouteCommand):
    """Command for rejecting client verification (Rejected status)"""
    
    def __init__(self, client_id: str):
        super().__init__()
        self.client_id = client_id
        self.rejected_client = None
        self.existing_client = None  # Store existing client for before value
    
    def _execute_business_logic(self) -> tuple[Any, int]:
        from app.models.enums import VerificationStatus
        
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
            from app.services.logger import get_client_logger
            agent_name = self._get_agent_name_from_session(self.rejected_client.agent_id)
            
            # Get before value from existing client
            before_status = self.existing_client.verification_status.value if self.existing_client.verification_status else ""
            
            logger = get_client_logger()
            logger.log_client_action(
                action="UPDATE_VERIFICATION_STATUS",
                client_id=self.client_id,
                user_id=self.rejected_client.agent_id,
                user_name=agent_name,
                details={
                    "verification_status": {
                        "before": before_status,
                        "after": "Rejected"
                    }
                }
            )
    
    def _send_emails_after_commit(self, result: tuple[Any, int]) -> None:
        """Send verification rejection email after successful commit"""
        if self.rejected_client:
            from app.services.email_notifier import EmailNotifier
            email_notifier = EmailNotifier()
            client_full_name = f"{self.rejected_client.first_name} {self.rejected_client.last_name}"
            agent_name = self._get_agent_name_from_session(self.rejected_client.agent_id)
            
            email_notifier.send_verification_rejected_email(
                client_id=self.rejected_client.client_id,
                client_email=self.rejected_client.email,
                client_name=client_full_name,
                agent_name=agent_name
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
            from app.services.logger import get_client_logger
            agent_name = self._get_agent_name_from_session(self.deleted_client_info.get("agent_id"))
            logger = get_client_logger()
            logger.log_client_action(
                action="DELETE_CLIENT",
                client_id=self.client_id,
                user_id=self.deleted_client_info.get("agent_id"),
                user_name=agent_name,
                details={}
            )
    
    def _send_emails_after_commit(self, result: tuple[Any, int]) -> None:
        """Send deletion email after successful commit"""
        if self.deleted_client_info:
            from app.services.email_notifier import EmailNotifier
            email_notifier = EmailNotifier()
            agent_name = self._get_agent_name_from_session(self.deleted_client_info.get("agent_id"))
            email_notifier.send_deletion_email(
                client_id=self.deleted_client_info["client_id"],
                client_email=self.deleted_client_info["client_email"],
                client_name=self.deleted_client_info["client_name"],
                agent_name=agent_name
            )
