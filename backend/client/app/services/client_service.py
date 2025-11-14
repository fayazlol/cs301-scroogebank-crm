"""
Client Service Layer with Design Patterns and SOLID Principles.

Design Patterns Used:
- Dependency Inversion: Depends on repository abstraction

SOLID Principles:
- Single Responsibility: Service handles business logic only
- Liskov Substitution: Repository implementations are substitutable
- Dependency Inversion: Depends on abstractions (repository)
"""
from abc import ABC, abstractmethod
from typing import List, Optional, Dict
from sqlalchemy.orm import Session
from app.repositories.base_client_repository import BaseClientRepository
from app.repositories.client_repository import ClientRepository
from app.models.client import ClientCreate, ClientUpdate, ClientResponse
from app.models.enums import VerificationStatus
from app.exceptions.client_exceptions import ClientNotFoundError


class IClientService(ABC):
    """
    Interface for client service operations.
    
    Follows Dependency Inversion Principle:
    - Defines abstraction that command handlers depend on
    - Concrete implementations can be swapped without changing command handlers
    """
    
    @abstractmethod
    def create_client(self, client_data: ClientCreate) -> ClientResponse:
        """Create a new client profile."""
        pass
    
    @abstractmethod
    def get_client_by_id(self, client_id: str) -> Optional[ClientResponse]:
        """Get client profile by ID."""
        pass
    
    @abstractmethod
    def get_clients_by_agent(self, agent_id: str) -> List[ClientResponse]:
        """Get all clients managed by a specific agent."""
        pass
    
    @abstractmethod
    def get_all_clients(
        self,
        skip: int = 0,
        limit: int = 100,
        is_active: Optional[bool] = None
    ) -> List[ClientResponse]:
        """Get all clients with pagination."""
        pass
    
    @abstractmethod
    def update_client(
        self,
        client_id: str,
        client_data: ClientUpdate
    ) -> tuple[Optional[ClientResponse], Optional[ClientResponse]]:
        """Update client information."""
        pass
    
    @abstractmethod
    def update_verification_status(
        self,
        client_id: str,
        status: VerificationStatus
    ) -> tuple[Optional[ClientResponse], Optional[ClientResponse]]:
        """Update client verification status."""
        pass
    
    @abstractmethod
    def delete_client(self, client_id: str) -> Optional[Dict[str, str]]:
        """Delete client profile (soft delete)."""
        pass


class ClientService(IClientService):
    """
    Business logic service for client operations.
    
    Follows Single Responsibility Principle:
    - Coordinates business operations
    - Delegates data access to repository
    """
    
    def __init__(
        self,
        session: Session,
        repository: BaseClientRepository
    ):
        """
        Initialize client service with dependencies.
        
        Follows Dependency Inversion Principle:
        - Accepts abstractions (BaseClientRepository)
        - Concrete implementations must be injected (no default instantiation)
        - Use get_client_service() factory function for default repository
        
        Args:
            session: SQLAlchemy database session
            repository: Client repository (required, no default)
        """
        self.repository = repository
        self.session = session
    
    def create_client(self, client_data: ClientCreate) -> ClientResponse:
        """
        Create a new client profile.
        
        Steps:
        a. Agent fills out onboarding form with client details
        b. System validates entered information (done by Pydantic)
        c. System assigns unique Client ID (done by repository)
        d. Client profile created and stored in database
        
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
        
        return client
    
    def get_client_by_id(self, client_id: str) -> Optional[ClientResponse]:
        """
        Get client profile by ID.
        
        Steps:
        a. System receives request to view client details
        b. System fetches client information from database
        c. System returns client information
        
        Args:
            client_id: Unique client identifier
            
        Returns:
            ClientResponse: Client object if found, None otherwise
        """
        client = self.repository.get_by_id(client_id)
        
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
    ) -> tuple[Optional[ClientResponse], Optional[ClientResponse]]:
        """
        Update client information.
        
        Steps:
        a. System receives request from client to update information
        b. System validates new information (done by Pydantic)
        c. System updates client profile with new details
        
        Args:
            client_id: Unique client identifier
            client_data: ClientUpdate model with fields to update
            
        Returns:
            tuple: (existing_client, updated_client) - both None if client not found
            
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
        
        return (existing_client, updated_client)
    
    def update_verification_status(
        self,
        client_id: str,
        status: VerificationStatus
    ) -> tuple[Optional[ClientResponse], Optional[ClientResponse]]:
        """
        Update client verification status (simplified).
        
        Steps:
        a. System receives request to update verification status
        b. System validates client exists
        c. System updates verification status in client's profile
        
        Args:
            client_id: Unique client identifier
            status: New verification status (Verified or Rejected)
            
        Returns:
            tuple: (existing_client, updated_client) - both None if client not found
            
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
        
        return (existing_client, updated_client)
    
    def delete_client(self, client_id: str) -> Optional[Dict[str, str]]:
        """
        Delete client profile (soft delete).
        
        Steps:
        a. System receives request to delete client profile
        b. System verifies the request
        c. System deletes client profile from database (soft delete)
        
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
            # Return client info for email notification
            return client_info
        
        return None


def get_client_service(session: Session, repository: Optional[BaseClientRepository] = None) -> IClientService:
    """
    Factory function to create ClientService with default repository.
    
    Follows Dependency Inversion Principle:
    - Centralizes concrete dependency creation in factory
    - Service class depends only on abstraction
    - Allows easy swapping of repository implementations
    
    Args:
        session: SQLAlchemy database session
        repository: Optional repository instance (defaults to ClientRepository)
        
    Returns:
        IClientService: ClientService instance with default repository
    """
    if repository is None:
        repository = ClientRepository(session)
    return ClientService(session, repository)
    