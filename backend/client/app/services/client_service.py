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


class ClientService:
    """
    Business logic service for client operations.
    
    Follows Single Responsibility Principle:
    - Coordinates business operations
    - Delegates data access to repository
    - Delegates logging to logger
    - Delegates verification to strategy
    """
    
    def __init__(
        self,
        session: Session,
        repository: Optional[BaseClientRepository] = None,
        logger: Optional[ClientLogger] = None,
        verification_strategy: Optional[VerificationStrategy] = None
    ):
        """
        Initialize client service with dependencies.
        
        Follows Dependency Inversion Principle:
        - Accepts abstractions (BaseClientRepository, ClientLogger, VerificationStrategy)
        - Concrete implementations injected via dependency injection
        
        Args:
            session: SQLAlchemy database session
            repository: Client repository (defaults to ClientRepository)
            logger: Logger instance (defaults to placeholder logger)
            verification_strategy: Verification strategy (defaults to default strategy)
        """
        # Dependency Injection with defaults
        self.repository = repository or ClientRepository(session)
        self.logger = logger or get_client_logger()
        self.verification_strategy = verification_strategy or DefaultVerificationStrategy()
        self.session = session
    
    def create_client(self, client_data: ClientCreate) -> ClientResponse:
        """
        Create a new client profile.
        
        Steps:
        a. Agent fills out onboarding form with client details
        b. System validates entered information (done by Pydantic)
        c. System assigns unique Client ID (done by repository)
        d. Client profile created and stored in database
        e. Log entry created
        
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
        d. Log entry created
        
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
                details={"updated_fields": client_data.dict(exclude_unset=True)}
            )
        
        return updated_client
    
    def verify_client_identity(
        self,
        client_id: str,
        verification_data: Optional[dict] = None
    ) -> Optional[ClientResponse]:
        """
        Verify client identity using Template Method Pattern.
        
        Steps (Template Method - fixed algorithm, variable implementation):
        a. System sends verification request to client
        b. Client provides necessary identification documents (NRIC)
        c. System validates documents against provided information
        d. Verification status updated in client's profile
        e. Log entry created
        
        Follows Template Method Pattern:
        - Algorithm structure is fixed
        - Each step delegated to strategy (can vary)
        
        Args:
            client_id: Unique client identifier
            verification_data: Optional verification data (documents, etc.)
            
        Returns:
            ClientResponse: Updated client with verification status, None if not found
            
        Raises:
            ClientNotFoundError: If client is not found
        """
        # Verify client exists
        existing_client = self.repository.get_by_id(client_id)
        if not existing_client:
            raise ClientNotFoundError(f"Client {client_id} not found")
        
        # Template Method Pattern: Fixed algorithm with variable steps
        # Step a: Send verification request (Strategy Pattern)
        self.verification_strategy.send_verification_request(client_id)
        
        # Step b: Process documents (Strategy Pattern)
        documents = verification_data.get('documents') if verification_data else None
        if documents:
            self.verification_strategy.process_documents(client_id, documents)
        
        # Step c: Validate documents (Strategy Pattern)
        verification_status = self.verification_strategy.validate_documents(
            client_id=client_id,
            client_info=existing_client,
            documents=documents
        )
        
        # Step d: Update verification status
        updated_client = self.repository.update_verification_status(
            client_id,
            verification_status
        )
        
        # Step e: Log action
        if updated_client:
            self.logger.log_client_action(
                action="VERIFY_CLIENT",
                client_id=client_id,
                agent_id=updated_client.agent_id,
                details={
                    "verification_status": verification_status.value,
                    "verification_data": verification_data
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
        d. Log entry created
        
        Args:
            client_id: Unique client identifier
            
        Returns:
            bool: True if deletion successful, False if client not found
        """
        # Verify client exists
        existing_client = self.repository.get_by_id(client_id)
        if not existing_client:
            return False
        
        # Delete client via repository (soft delete)
        success = self.repository.delete(client_id)
        
        if success:
            # Log action
            self.logger.log_client_action(
                action="DELETE_CLIENT",
                client_id=client_id,
                agent_id=existing_client.agent_id,
                details={}
            )
        
        return success
    