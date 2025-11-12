"""
Client repository implementation using SQLAlchemy ORM.
Concrete implementation of BaseClientRepository interface.
Includes Redis caching for improved performance.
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
from app.repositories.base_client_repository import BaseClientRepository
from app.cache import get_cache_manager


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
        self.cache = get_cache_manager()
        self.cache_ttl = 3600  # 1 hour default TTL
    
    # ========== Read Methods ==========
    
    def get_by_id(self, client_id: str) -> Optional[ClientResponse]:
        """Get client by ID with caching"""
        cache_key = f"client:id:{client_id}"
        
        # Try cache first
        if self.cache.enabled:
            cached = self.cache.get(cache_key)
            if cached is not None:
                # Deserialize from cache
                return ClientResponse(**cached) if isinstance(cached, dict) else None
        
        # Cache miss - query database
        client = self.session.query(ClientORM).filter(
            and_(
                ClientORM.client_id == client_id,
                ClientORM.is_active == True
            )
        ).first()
        
        result = self._to_model(client) if client else None
        
        # Cache the result (even None to prevent repeated DB queries)
        if self.cache.enabled and result:
            self.cache.set(cache_key, result.model_dump(mode='json'), self.cache_ttl)
        
        return result
    
    def get_by_agent_id(self, agent_id: str) -> List[ClientResponse]:
        """Get all clients managed by a specific agent with caching"""
        cache_key = f"client:agent:{agent_id}:list"
        
        # Try cache first
        if self.cache.enabled:
            cached = self.cache.get(cache_key)
            if cached is not None:
                return [ClientResponse(**item) for item in cached]
        
        # Cache miss - query database
        clients = self.session.query(ClientORM).filter(
            and_(
                ClientORM.agent_id == agent_id,
                ClientORM.is_active == True
            )
        ).all()
        
        result = [self._to_model(client) for client in clients]
        
        # Cache the result
        if self.cache.enabled:
            self.cache.set(cache_key, [client.model_dump(mode='json') for client in result], self.cache_ttl)
        
        return result
    
    def get_by_email(self, email: str) -> Optional[ClientResponse]:
        """Get client by email address with caching"""
        # Use normalized email as cache key
        cache_key = f"client:email:{email.lower()}"
        
        # Try cache first
        if self.cache.enabled:
            cached = self.cache.get(cache_key)
            if cached is not None:
                # If cached value is a client_id, fetch the full client
                if isinstance(cached, str) and cached.startswith("CLI-"):
                    return self.get_by_id(cached)
                elif isinstance(cached, dict):
                    return ClientResponse(**cached)
                return None
        
        # Cache miss - query database
        client = self.session.query(ClientORM).filter(
            and_(
                ClientORM.email == email,
                ClientORM.is_active == True
            )
        ).first()
        
        result = self._to_model(client) if client else None
        
        # Cache the result
        if self.cache.enabled:
            if result:
                # Cache both email lookup and full client data
                result_dict = result.model_dump(mode='json')
                self.cache.set(cache_key, result_dict, self.cache_ttl)
                # Also ensure the ID-based cache is set
                self.cache.set(f"client:id:{result.client_id}", result_dict, self.cache_ttl)
            else:
                # Cache None to prevent repeated queries for non-existent emails
                self.cache.set(cache_key, None, 300)  # Shorter TTL for negative cache
        
        return result
    
    def get_by_phone(self, phone: str) -> Optional[ClientResponse]:
        """Get client by phone number with caching"""
        cache_key = f"client:phone:{phone}"
        
        # Try cache first
        if self.cache.enabled:
            cached = self.cache.get(cache_key)
            if cached is not None:
                # If cached value is a client_id, fetch the full client
                if isinstance(cached, str) and cached.startswith("CLI-"):
                    return self.get_by_id(cached)
                elif isinstance(cached, dict):
                    return ClientResponse(**cached)
                return None
        
        # Cache miss - query database
        client = self.session.query(ClientORM).filter(
            and_(
                ClientORM.phone == phone,
                ClientORM.is_active == True
            )
        ).first()
        
        result = self._to_model(client) if client else None
        
        # Cache the result
        if self.cache.enabled:
            if result:
                # Cache both phone lookup and full client data
                result_dict = result.model_dump(mode='json')
                self.cache.set(cache_key, result_dict, self.cache_ttl)
                # Also ensure the ID-based cache is set
                self.cache.set(f"client:id:{result.client_id}", result_dict, self.cache_ttl)
            else:
                # Cache None to prevent repeated queries for non-existent phones
                self.cache.set(cache_key, None, 300)  # Shorter TTL for negative cache
        
        return result
    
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
        # Check for duplicate email (active users)
        existing_email = self.get_by_email(client_data.email)
        if existing_email:
            raise DuplicateEmailError(f"Email {client_data.email} already exists")
        
        # Check for duplicate phone (active users)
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
        
        result = self._to_model(client)
        
        # Invalidate caches and cache the new client
        if self.cache.enabled:
            # Clear agent's client list cache
            self.cache.clear_agent_cache(client_data.agent_id)
            # Cache the new client
            result_dict = result.model_dump(mode='json')
            self.cache.set(f"client:id:{result.client_id}", result_dict, self.cache_ttl)
            # Only cache email/phone if they exist
            if result.email:
                self.cache.set(f"client:email:{result.email.lower()}", result_dict, self.cache_ttl)
            if result.phone:
                self.cache.set(f"client:phone:{result.phone}", result_dict, self.cache_ttl)
        
        return result
    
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
        
        # Prepare update data (exclude unset fields and None values)
        # exclude_unset=True excludes fields that weren't provided in the request
        # But if frontend sends email: null, it's still "set" to None, so we filter those out
        update_data = {k: v for k, v in client_data.dict(exclude_unset=True).items() if v is not None}
        
        if not update_data:
            return existing_client
        
        # Check for duplicate email if email is being updated (active users)
        if 'email' in update_data:
            email_client = self.get_by_email(update_data['email'])
            if email_client and email_client.client_id != client_id:
                raise DuplicateEmailError(f"Email {update_data['email']} already exists")
        
        # Check for duplicate phone if phone is being updated (active users)
        if 'phone' in update_data:
            phone_client = self.get_by_phone(update_data['phone'])
            if phone_client and phone_client.client_id != client_id:
                raise DuplicatePhoneError(f"Phone {update_data['phone']} already exists")
        
        # Update ORM object
        self.session.query(ClientORM).filter(
            ClientORM.client_id == client_id
        ).update(update_data)
        
        self.session.flush()
        
        # Invalidate caches before fetching updated client
        if self.cache.enabled:
            # Get old client data for cache invalidation
            old_client = existing_client
            # Clear old email/phone caches if they exist
            if old_client:
                if 'email' in update_data and old_client.email:
                    # Only call lower() if email is not None
                    self.cache.delete(f"client:email:{old_client.email.lower()}")
                if 'phone' in update_data and old_client.phone:
                    # Phone doesn't need lower(), but check it's not None
                    self.cache.delete(f"client:phone:{old_client.phone}")
                # Always clear agent cache because client data in the list has changed
                # This ensures the agent's client list shows updated information
                if old_client.agent_id:
                    self.cache.clear_agent_cache(old_client.agent_id)
                # If agent_id changed, also clear cache for the new agent
                if 'agent_id' in update_data and update_data['agent_id'] != old_client.agent_id:
                    self.cache.clear_agent_cache(update_data['agent_id'])
            # Clear client ID cache
            self.cache.delete(f"client:id:{client_id}")
        
        # Return updated client (will be cached by get_by_id)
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
        
        # Invalidate caches before fetching updated client
        if self.cache.enabled:
            # Clear client ID cache
            self.cache.delete(f"client:id:{client_id}")
            # Clear agent cache because client data in the list has changed
            if client.agent_id:
                self.cache.clear_agent_cache(client.agent_id)
        
        return self.get_by_id(client_id)
    
    # ========== Delete Methods ==========
    
    def delete(self, client_id: str) -> bool:
        """Soft delete client (set is_active to False)"""
        # Get client before deletion to get agent_id for cache invalidation
        client_orm = self.session.query(ClientORM).filter(
            ClientORM.client_id == client_id
        ).first()
        
        if not client_orm:
            return False
        
        client = self._to_model(client_orm)
        agent_id = client.agent_id
        
        result = self.session.query(ClientORM).filter(
            ClientORM.client_id == client_id
        ).update({'is_active': False})
        
        self.session.flush()
        
        # Invalidate all caches for this client
        if self.cache.enabled:
            # Clear specific caches
            self.cache.delete(f"client:id:{client_id}")
            # Only clear email/phone caches if they exist
            if client.email:
                self.cache.delete(f"client:email:{client.email.lower()}")
            if client.phone:
                self.cache.delete(f"client:phone:{client.phone}")
            # Clear agent cache
            if agent_id:
                self.cache.clear_agent_cache(agent_id)
        
        return result > 0
    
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
