"""
Client Service Layer with Design Patterns and SOLID Principles.

Design Patterns Used:
- Dependency Inversion: Depends on repository abstraction
- Null Object Pattern: Placeholder logger satisfies interface
- Factory Pattern: Logger factory function

SOLID Principles:
- Single Responsibility: Service handles business logic only
- Liskov Substitution: Repository implementations are substitutable
- Interface Segregation: Logger interface is minimal and focused
- Dependency Inversion: Depends on abstractions (repository, logger, email_notifier)
"""
from typing import List, Optional, Dict
from sqlalchemy.orm import Session
from app.repositories.base_client_repository import BaseClientRepository
from app.repositories.client_repository import ClientRepository
from app.models.client import ClientCreate, ClientUpdate, ClientResponse
from app.models.enums import VerificationStatus
from app.exceptions.client_exceptions import ClientNotFoundError
from app.services.logger import ClientLogger, get_client_logger
from app.services.email_notifier import EmailNotifier


class ClientService:
    """
    Business logic service for client operations.
    
    Follows Single Responsibility Principle:
    - Coordinates business operations
    - Delegates data access to repository
    - Delegates logging to logger
    - Delegates email notifications to email notifier service
    """
    
    def __init__(
        self,
        session: Session,
        repository: Optional[BaseClientRepository] = None,
        logger: Optional[ClientLogger] = None,
        email_notifier: Optional[EmailNotifier] = None
    ):
        """
        Initialize client service with dependencies.
        
        Follows Dependency Inversion Principle:
        - Accepts abstractions (BaseClientRepository, ClientLogger, EmailNotifier)
        - Concrete implementations injected via dependency injection
        
        Args:
            session: SQLAlchemy database session
            repository: Client repository (defaults to ClientRepository)
            logger: Logger instance (defaults to placeholder logger)
            email_notifier: Email notifier instance (defaults to new EmailNotifier)
        """
        # Dependency Injection with defaults
        self.repository = repository or ClientRepository(session)
        self.logger = logger or get_client_logger()
        self.email_notifier = email_notifier or EmailNotifier()
        self.session = session
    
    def create_client(self, client_data: ClientCreate) -> ClientResponse:
        """
        Create a new client profile.
        
        Steps:
        a. Agent fills out onboarding form with client details
        b. System validates entered information (done by Pydantic)
        c. System assigns unique Client ID (done by repository)
        d. Client profile created and stored in database
        e. Welcome email sent to client
        f. Log entry created
        
        Args:
            client_data: ClientCreate model with client information
            
        Returns:
            ClientResponse: Created client with assigned ID
            
        Raises:
            DuplicateEmailError: If email already exists
            DuplicatePhoneError: If phone already exists
        """
        # Create client via repository
        client = self.repository.create(client_data)
        
        # Log action (Null Object Pattern - logger is no-op if not implemented)
        self.logger.log_client_action(
            action="CREATE_CLIENT",
            client_id=client.client_id,
            agent_id=client.agent_id,
            details={
                "first_name": client.first_name,
                "last_name": client.last_name,
                "email": client.email
            }
        )
        
        return client
    
    def get_client_by_id(self, client_id: str) -> Optional[ClientResponse]:
        """
        Get client profile by ID.
        
        Steps:
        a. System receives request to view client details
        b. System fetches client information from database
        c. System returns client information
        d. Log entry created
        
        Args:
            client_id: Unique client identifier
            
        Returns:
            ClientResponse: Client object if found, None otherwise
        """
        client = self.repository.get_by_id(client_id)
        
        if client:
            # Log action
            self.logger.log_client_action(
                action="VIEW_CLIENT",
                client_id=client_id,
                agent_id=client.agent_id,
                details={}
            )
        
        return client
    
    def get_clients_by_agent(self, agent_id: str) -> List[ClientResponse]:
        """
        Get all clients managed by a specific agent.
        
        Args:
            agent_id: Agent's unique identifier
            
        Returns:
            List[ClientResponse]: List of clients for the agent
        """
        return self.repository.get_by_agent_id(agent_id)
    
    # for internal purpose since agent can only view their own clients
    def get_all_clients(
        self,
        skip: int = 0,
        limit: int = 100,
        is_active: Optional[bool] = None
    ) -> List[ClientResponse]:
        """
        Get all clients with pagination.
        
        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return
            is_active: Optional filter for active/inactive clients
            
        Returns:
            List[ClientResponse]: List of clients
        """
        return self.repository.get_all(skip=skip, limit=limit, is_active=is_active)
    
    def update_client(
        self,
        client_id: str,
        client_data: ClientUpdate
    ) -> Optional[ClientResponse]:
        """
        Update client information.
        
        Steps:
        a. System receives request from client to update information
        b. System validates new information (done by Pydantic)
        c. System updates client profile with new details
        d. Update notification email sent to client
        e. Log entry created
        
        Args:
            client_id: Unique client identifier
            client_data: ClientUpdate model with fields to update
            
        Returns:
            ClientResponse: Updated client object, None if not found
            
        Raises:
            ClientNotFoundError: If client is not found
            DuplicateEmailError: If email update conflicts with existing client
            DuplicatePhoneError: If phone update conflicts with existing client
        """
        # Verify client exists
        existing_client = self.repository.get_by_id(client_id)
        if not existing_client:
            raise ClientNotFoundError(f"Client {client_id} not found")
        
        # Update client via repository
        updated_client = self.repository.update(client_id, client_data)
        
        if updated_client:
            # Log action
            self.logger.log_client_action(
                action="UPDATE_CLIENT",
                client_id=client_id,
                agent_id=updated_client.agent_id,
                details={
                    "updated_fields": client_data.dict(exclude_unset=True)
                }
            )
        
        return updated_client
    
    def update_verification_status(
        self,
        client_id: str,
        status: VerificationStatus
    ) -> Optional[ClientResponse]:
        """
        Update client verification status (simplified).
        
        Steps:
        a. System receives request to update verification status
        b. System validates client exists
        c. System updates verification status in client's profile
        d. Log entry created
        
        Args:
            client_id: Unique client identifier
            status: New verification status (Verified or Rejected)
            
        Returns:
            ClientResponse: Updated client with verification status, None if not found
            
        Raises:
            ClientNotFoundError: If client is not found
            ValueError: If status is invalid (must be Verified or Rejected)
        """
        # Validate status
        if status not in [VerificationStatus.VERIFIED, VerificationStatus.REJECTED]:
            raise ValueError(f"Status must be either Verified or Rejected, got {status}")
        
        # Verify client exists
        existing_client = self.repository.get_by_id(client_id)
        if not existing_client:
            raise ClientNotFoundError(f"Client {client_id} not found")
        
        # Update verification status
        updated_client = self.repository.update_verification_status(
            client_id,
            status
        )
        
        if updated_client:
            # Log action
            self.logger.log_client_action(
                action="UPDATE_VERIFICATION_STATUS",
                client_id=client_id,
                agent_id=updated_client.agent_id,
                details={
                    "verification_status": status.value
                }
            )
        
        return updated_client
    
    def delete_client(self, client_id: str) -> Optional[Dict[str, str]]:
        """
        Delete client profile (soft delete).
        
        Steps:
        a. System receives request to delete client profile
        b. System verifies the request
        c. System deletes client profile from database (soft delete)
        d. Log entry created
        
        Args:
            client_id: Unique client identifier
            
        Returns:
            Dict with client info for email notification if deletion successful, None if client not found
        """
        # Verify client exists and get their info before deletion
        existing_client = self.repository.get_by_id(client_id)
        if not existing_client:
            return None
        
        # Store client info for email notification (before deletion)
        client_info = {
            "client_id": client_id,
            "client_email": existing_client.email,
            "client_name": f"{existing_client.first_name} {existing_client.last_name}",
            "agent_id": existing_client.agent_id
        }
        
        # Delete client via repository (soft delete)
        success = self.repository.delete(client_id)
        
        if success:
            # Log action
            self.logger.log_client_action(
                action="DELETE_CLIENT",
                client_id=client_id,
                agent_id=client_info["agent_id"],
                details={}
            )
            # Return client info for email notification
            return client_info
        
        return None
    