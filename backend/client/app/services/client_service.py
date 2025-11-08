"""
Client Service Layer with Design Patterns and SOLID Principles.

Design Patterns Used:
- Dependency Inversion: Depends on repository abstraction
- Strategy Pattern: Verification strategies are interchangeable
- Template Method Pattern: Verification workflow has fixed steps
- Null Object Pattern: Placeholder logger satisfies interface
- Factory Pattern: Logger factory function

SOLID Principles:
- Single Responsibility: Service handles business logic only
- Open/Closed: New verification strategies can be added without modification
- Liskov Substitution: Repository implementations are substitutable
- Interface Segregation: Logger interface is minimal and focused
- Dependency Inversion: Depends on abstractions (repository, logger, strategy)
"""
from typing import List, Optional
from sqlalchemy.orm import Session
from app.repositories.base_client_repository import BaseClientRepository
from app.repositories.client_repository import ClientRepository
from app.models.client import ClientCreate, ClientUpdate, ClientResponse
from app.models.enums import VerificationStatus
from app.exceptions.client_exceptions import ClientNotFoundError
from app.services.logger import ClientLogger, get_client_logger
from app.services.verification_strategy import VerificationStrategy, DefaultVerificationStrategy
from app.services.email_notifier import EmailNotifier


class ClientService:
    """
    Business logic service for client operations.
    
    Follows Single Responsibility Principle:
    - Coordinates business operations
    - Delegates data access to repository
    - Delegates logging to logger
    - Delegates verification to strategy
    - Delegates email notifications to email notifier service
    """
    
    def __init__(
        self,
        session: Session,
        repository: Optional[BaseClientRepository] = None,
        logger: Optional[ClientLogger] = None,
        verification_strategy: Optional[VerificationStrategy] = None,
        email_notifier: Optional[EmailNotifier] = None
    ):
        """
        Initialize client service with dependencies.
        
        Follows Dependency Inversion Principle:
        - Accepts abstractions (BaseClientRepository, ClientLogger, VerificationStrategy, EmailNotifier)
        - Concrete implementations injected via dependency injection
        
        Args:
            session: SQLAlchemy database session
            repository: Client repository (defaults to ClientRepository)
            logger: Logger instance (defaults to placeholder logger)
            verification_strategy: Verification strategy (defaults to default strategy)
            email_notifier: Email notifier instance (defaults to new EmailNotifier)
        """
        # Dependency Injection with defaults
        self.repository = repository or ClientRepository(session)
        self.logger = logger or get_client_logger()
        self.verification_strategy = verification_strategy or DefaultVerificationStrategy()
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
        
        # Send welcome email
        client_full_name = f"{client.first_name} {client.last_name}"
        self.email_notifier.send_welcome_email(
            client_id=client.client_id,
            client_email=client.email,
            client_name=client_full_name
        )
        
        # Log action (Null Object Pattern - logger is no-op if not implemented)
        self.logger.log_client_action(
            action="CREATE_CLIENT",
            client_id=client.client_id,
            agent_id=client.agent_id,
            details={
                "first_name": client.first_name,
                "last_name": client.last_name,
                "email": client.email,
                "welcome_email_sent": True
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
            # Send update notification email
            client_full_name = f"{updated_client.first_name} {updated_client.last_name}"
            self.email_notifier.send_update_email(
                client_id=updated_client.client_id,
                client_email=updated_client.email,
                client_name=client_full_name,
                agent_id=updated_client.agent_id
            )
            
            # Log action
            self.logger.log_client_action(
                action="UPDATE_CLIENT",
                client_id=client_id,
                agent_id=updated_client.agent_id,
                details={
                    "updated_fields": client_data.dict(exclude_unset=True),
                    "update_email_sent": True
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
        
        # Send verification email notification
        if updated_client:
            client_full_name = f"{updated_client.first_name} {updated_client.last_name}"
            self.email_notifier.send_verification_email(
                client_id=updated_client.client_id,
                client_email=updated_client.email,
                client_name=client_full_name
            )
            
            # Step f: Log action
            self.logger.log_client_action(
                action="UPDATE_VERIFICATION_STATUS",
                client_id=client_id,
                agent_id=updated_client.agent_id,
                details={
                    "verification_status": status.value
                }
            )
        
        return updated_client
    
    def delete_client(self, client_id: str) -> bool:
        """
        Delete client profile (soft delete).
        
        Steps:
        a. System receives request to delete client profile
        b. System verifies the request
        c. System deletes client profile from database (soft delete)
        d. Deletion notification email sent to client
        e. Log entry created
        
        Args:
            client_id: Unique client identifier
            
        Returns:
            bool: True if deletion successful, False if client not found
        """
        # Verify client exists and get their info before deletion
        existing_client = self.repository.get_by_id(client_id)
        if not existing_client:
            return False
        
        # Store client info for email notification
        client_full_name = f"{existing_client.first_name} {existing_client.last_name}"
        client_email = existing_client.email
        agent_id = existing_client.agent_id
        
        # Delete client via repository (soft delete)
        success = self.repository.delete(client_id)
        
        if success:
            # Send deletion notification email
            self.email_notifier.send_deletion_email(
                client_id=client_id,
                client_email=client_email,
                client_name=client_full_name
            )
            
            # Log action
            self.logger.log_client_action(
                action="DELETE_CLIENT",
                client_id=client_id,
                agent_id=agent_id,
                details={"deletion_email_sent": True}
            )
        
        return success
    