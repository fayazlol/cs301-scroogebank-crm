"""
Client repository implementation using SQLAlchemy ORM.
Concrete implementation of BaseClientRepository interface.
"""
from typing import List, Optional
from uuid import uuid4
from sqlalchemy.orm import Session
from sqlalchemy import and_
from app.database.models import ClientORM
from app.models.client import ClientCreate, ClientUpdate, ClientResponse
from app.models.enums import VerificationStatus
from app.exceptions.client_exceptions import (
    ClientNotFoundError,
    DuplicateEmailError,
    DuplicatePhoneError
)
from .base_client_repository import BaseClientRepository


class ClientRepository(BaseClientRepository):
    """
    Repository for client data access operations.
    
    Implements BaseClientRepository interface using SQLAlchemy ORM.
    Handles conversion between ORM models and Pydantic models.
    """
    
    def __init__(self, session: Session):
        """
        Initialize repository with database session.
        
        Args:
            session: SQLAlchemy database session
        """
        self.session = session
    
    # ========== Read Methods ==========
    
    def get_by_id(self, client_id: str) -> Optional[ClientResponse]:
        """Get client by ID"""
        client = self.session.query(ClientORM).filter(
            and_(
                ClientORM.client_id == client_id,
                ClientORM.is_active == True
            )
        ).first()
        
        return self._to_model(client) if client else None
    
    def get_by_agent_id(self, agent_id: str) -> List[ClientResponse]:
        """Get all clients managed by a specific agent"""
        clients = self.session.query(ClientORM).filter(
            and_(
                ClientORM.agent_id == agent_id,
                ClientORM.is_active == True
            )
        ).all()
        
        return [self._to_model(client) for client in clients]
    
    def get_by_email(self, email: str) -> Optional[ClientResponse]:
        """Get client by email address"""
        client = self.session.query(ClientORM).filter(
            and_(
                ClientORM.email == email,
                ClientORM.is_active == True
            )
        ).first()
        
        return self._to_model(client) if client else None
    
    def get_by_phone(self, phone: str) -> Optional[ClientResponse]:
        """Get client by phone number"""
        client = self.session.query(ClientORM).filter(
            and_(
                ClientORM.phone == phone,
                ClientORM.is_active == True
            )
        ).first()
        
        return self._to_model(client) if client else None
    
    def get_all(
        self, 
        skip: int = 0, 
        limit: int = 100, 
        is_active: Optional[bool] = None
    ) -> List[ClientResponse]:
        """
        Get all clients with pagination and optional filtering.
        
        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return
            is_active: Optional filter for active/inactive clients
        """
        query = self.session.query(ClientORM)
        
        # Apply is_active filter if provided
        if is_active is not None:
            query = query.filter(ClientORM.is_active == is_active)
        else:
            # Default: only return active clients
            query = query.filter(ClientORM.is_active == True)
        
        clients = query.offset(skip).limit(limit).all()
        
        return [self._to_model(client) for client in clients]
    
    # ========== Create Methods ==========
    
    def create(self, client_data: ClientCreate) -> ClientResponse:
        """
        Create new client.
        
        Raises:
            DuplicateEmailError: If email already exists
            DuplicatePhoneError: If phone already exists
        """
        # Check for duplicate email
        existing_email = self.get_by_email(client_data.email)
        if existing_email:
            raise DuplicateEmailError(f"Email {client_data.email} already exists")
        
        # Check for duplicate phone
        existing_phone = self.get_by_phone(client_data.phone)
        if existing_phone:
            raise DuplicatePhoneError(f"Phone {client_data.phone} already exists")
        
        # Generate unique client ID
        client_id = f"CLI-{uuid4().hex[:12].upper()}"
        
        # Create ORM object
        client = ClientORM(
            client_id=client_id,
            agent_id=client_data.agent_id,
            first_name=client_data.first_name,
            last_name=client_data.last_name,
            date_of_birth=client_data.date_of_birth,
            gender=client_data.gender,
            email=client_data.email,
            phone=client_data.phone,
            address=client_data.address,
            city=client_data.city,
            state=client_data.state,
            country=client_data.country,
            postal_code=client_data.postal_code,
            verification_status=client_data.verification_status,
            is_active=client_data.is_active
        )
        
        self.session.add(client)
        self.session.flush()
        self.session.refresh(client)
        
        return self._to_model(client)
    
    # ========== Update Methods ==========
    
    def update(self, client_id: str, client_data: ClientUpdate) -> Optional[ClientResponse]:
        """
        Update existing client.
        
        Raises:
            ClientNotFoundError: If client not found
            DuplicateEmailError: If email update conflicts with existing client
            DuplicatePhoneError: If phone update conflicts with existing client
        """
        # Get existing client
        existing_client = self.get_by_id(client_id)
        if not existing_client:
            raise ClientNotFoundError(f"Client {client_id} not found")
        
        # Prepare update data (exclude None values)
        update_data = client_data.dict(exclude_unset=True)
        
        if not update_data:
            return existing_client
        
        # Check for duplicate email if email is being updated
        if 'email' in update_data:
            email_client = self.get_by_email(update_data['email'])
            if email_client and email_client.client_id != client_id:
                raise DuplicateEmailError(f"Email {update_data['email']} already exists")
        
        # Check for duplicate phone if phone is being updated
        if 'phone' in update_data:
            phone_client = self.get_by_phone(update_data['phone'])
            if phone_client and phone_client.client_id != client_id:
                raise DuplicatePhoneError(f"Phone {update_data['phone']} already exists")
        
        # Update ORM object
        self.session.query(ClientORM).filter(
            ClientORM.client_id == client_id
        ).update(update_data)
        
        self.session.flush()
        
        # Return updated client
        return self.get_by_id(client_id)
    
    def update_verification_status(
        self, 
        client_id: str, 
        status: VerificationStatus
    ) -> Optional[ClientResponse]:
        """Update client verification status"""
        client = self.get_by_id(client_id)
        if not client:
            raise ClientNotFoundError(f"Client {client_id} not found")
        
        self.session.query(ClientORM).filter(
            ClientORM.client_id == client_id
        ).update({'verification_status': status})
        
        self.session.flush()
        
        return self.get_by_id(client_id)
    
    # ========== Delete Methods ==========
    
    def delete(self, client_id: str) -> bool:
        """Soft delete client (set is_active to False)"""
        client = self.get_by_id(client_id)
        if not client:
            return False
        
        result = self.session.query(ClientORM).filter(
            ClientORM.client_id == client_id
        ).update({'is_active': False})
        
        self.session.flush()
        
        return result > 0
    
    def hard_delete(self, client_id: str) -> bool:
        """
        Permanently delete client from database.
        Use with caution - typically only for compliance/GDPR requests.
        """
        client = self.get_by_id(client_id)
        if not client:
            return False
        
        self.session.query(ClientORM).filter(
            ClientORM.client_id == client_id
        ).delete()
        
        self.session.flush()
        
        return True
    
    # ========== Helper Methods ==========
    
    def _to_model(self, orm_obj: ClientORM) -> Optional[ClientResponse]:
        """
        Convert ORM object to Pydantic model.
        
        Args:
            orm_obj: SQLAlchemy ORM object
            
        Returns:
            ClientResponse: Pydantic model, None if orm_obj is None
        """
        if orm_obj is None:
            return None
        
        return ClientResponse(
            client_id=orm_obj.client_id,
            agent_id=orm_obj.agent_id,
            first_name=orm_obj.first_name,
            last_name=orm_obj.last_name,
            date_of_birth=orm_obj.date_of_birth,
            gender=orm_obj.gender,
            email=orm_obj.email,
            phone=orm_obj.phone,
            address=orm_obj.address,
            city=orm_obj.city,
            state=orm_obj.state,
            country=orm_obj.country,
            postal_code=orm_obj.postal_code,
            verification_status=orm_obj.verification_status,
            created_at=orm_obj.created_at,
            updated_at=orm_obj.updated_at,
            is_active=orm_obj.is_active
        )
