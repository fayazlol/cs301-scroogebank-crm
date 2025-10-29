"""
Abstract base repository interface for Client operations.
Follows Repository Pattern and Dependency Inversion Principle.
"""
from abc import ABC, abstractmethod
from typing import Optional, List
from app.models.client import ClientCreate, ClientUpdate, ClientResponse
from app.models.enums import VerificationStatus


class BaseClientRepository(ABC):
    """
    Abstract base class for client repository operations.
    
    Defines the contract that all client repository implementations must follow.
    This allows for easy swapping of implementations (e.g., database, in-memory, mock).
    """
    
    # ========== Read Methods ==========
    
    @abstractmethod
    def get_by_id(self, client_id: str) -> Optional[ClientResponse]:
        """
        Retrieve client by ID.
        
        Args:
            client_id: Unique client identifier
            
        Returns:
            ClientResponse: Client object if found, None otherwise
        """
        pass
    
    @abstractmethod
    def get_by_agent_id(self, agent_id: str) -> List[ClientResponse]:
        """
        Retrieve all clients managed by a specific agent.
        
        Args:
            agent_id: Agent's unique identifier
            
        Returns:
            List[ClientResponse]: List of clients for the agent
        """
        pass
    
    @abstractmethod
    def get_by_email(self, email: str) -> Optional[ClientResponse]:
        """
        Retrieve client by email address.
        Used for uniqueness validation and lookup.
        
        Args:
            email: Client's email address
            
        Returns:
            ClientResponse: Client object if found, None otherwise
        """
        pass
    
    @abstractmethod
    def get_by_phone(self, phone: str) -> Optional[ClientResponse]:
        """
        Retrieve client by phone number.
        Used for uniqueness validation and lookup.
        
        Args:
            phone: Client's phone number
            
        Returns:
            ClientResponse: Client object if found, None otherwise
        """
        pass
    
    @abstractmethod
    def get_all(self, skip: int = 0, limit: int = 100, is_active: Optional[bool] = None) -> List[ClientResponse]:
        """
        Retrieve all clients with pagination and optional filtering.
        
        Args:
            skip: Number of records to skip (for pagination)
            limit: Maximum number of records to return
            is_active: Optional filter for active/inactive clients
            
        Returns:
            List[ClientResponse]: List of clients
        """
        pass
    
    # ========== Create Methods ==========
    
    @abstractmethod
    def create(self, client_data: ClientCreate) -> ClientResponse:
        """
        Create a new client in the system.
        
        Args:
            client_data: ClientCreate model with client information
            
        Returns:
            ClientResponse: Created client with assigned ID and timestamps
            
        Raises:
            DuplicateEmailError: If email already exists
            DuplicatePhoneError: If phone already exists
        """
        pass
    
    # ========== Update Methods ==========
    
    @abstractmethod
    def update(self, client_id: str, client_data: ClientUpdate) -> Optional[ClientResponse]:
        """
        Update existing client information.
        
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
        pass
    
    @abstractmethod
    def update_verification_status(
        self, 
        client_id: str, 
        status: VerificationStatus
    ) -> Optional[ClientResponse]:
        """
        Update client verification status.
        
        Args:
            client_id: Unique client identifier
            status: New verification status
            
        Returns:
            ClientResponse: Updated client object, None if not found
            
        Raises:
            ClientNotFoundError: If client is not found
        """
        pass
    
    # ========== Delete Methods ==========
    
    @abstractmethod
    def delete(self, client_id: str) -> bool:
        """
        Soft delete a client (set is_active to False).
        
        Args:
            client_id: Unique client identifier
            
        Returns:
            bool: True if deletion successful, False if client not found
            
        Raises:
            ClientNotFoundError: If client is not found
        """
        pass
    
    @abstractmethod
    def hard_delete(self, client_id: str) -> bool:
        """
        Permanently delete a client from the database.
        Use with caution - typically only for compliance/GDPR requests.
        
        Args:
            client_id: Unique client identifier
            
        Returns:
            bool: True if deletion successful, False if client not found
            
        Raises:
            ClientNotFoundError: If client is not found
        """
        pass

