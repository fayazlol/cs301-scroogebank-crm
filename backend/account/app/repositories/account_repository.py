from typing import List, Optional
from sqlalchemy import and_
from sqlalchemy.orm import Session
from uuid import uuid4
import random
from app.database.models import AccountORM
from app.models.account import AccountCreate, AccountDB
from app.cache.cache_decorators import cache_result, invalidate_cache

class AccountRepository:
    """Repository for account data access"""
    
    def __init__(self, session: Session):
        self.session = session
    
    def _generate_unique_account_id(self) -> str:
        """Generate a unique 4-digit account ID"""
        max_attempts = 10000      
        for _ in range(max_attempts):
            digits = f"{random.randint(0, 9999):04d}"
            account_id = f"ACCT-{digits}"           
            exists = self.session.query(AccountORM).filter(
                AccountORM.account_id == account_id
            ).first()
            
            if not exists:
                return account_id      
        # If no more IDs can be generated :(
        raise ValueError("Unable to generate unique account ID - all combinations may be exhausted")
    
    @invalidate_cache("accounts:by_id:*", "accounts:by_client:*", "accounts:agent:*")
    def create(self, account_data: AccountCreate, preferred_username: str) -> AccountDB:
        """Create new account"""
        account_id = self._generate_unique_account_id()
        
        account = AccountORM(
            account_id=account_id,
            preferred_username=preferred_username,
            client_id=account_data.client_id,
            account_type=account_data.account_type,
            account_status=account_data.account_status,
            opening_date=account_data.opening_date,
            initial_deposit=account_data.initial_deposit,
            currency=account_data.currency,
            branch_id=account_data.branch_id
        )
        
        self.session.add(account)
        self.session.flush()
        self.session.refresh(account)
        
        return self._to_model(account)
    
    @cache_result("accounts:by_id", ttl=300)
    def get_by_id(self, account_id: str) -> Optional[AccountDB]:
        """Get account by ID"""
        account = self.session.query(AccountORM).filter(
            and_(
                AccountORM.account_id == account_id,
                AccountORM.is_active == True
            )
        ).first()
        
        return self._to_model(account) if account else None
    
    @cache_result("accounts:by_client", ttl=300)
    def get_by_client_id(self, client_id: str) -> Optional[AccountDB]:
        """Get account by client ID"""
        account = self.session.query(AccountORM).filter(
            and_(
                AccountORM.client_id == client_id,
                AccountORM.is_active == True
            )
        ).first()
        
        return self._to_model(account) if account else None
    
    @cache_result("accounts:agent", ttl=180)
    def get_by_agent(self, preferred_username: str) -> List[AccountDB]:
        """Get all accounts created by specific agent"""
        accounts = self.session.query(AccountORM).filter(
            and_(
                AccountORM.preferred_username == preferred_username,
                AccountORM.is_active == True
            )
        ).all()
        
        return [self._to_model(acc) for acc in accounts]
    
    def get_all(self, skip: int = 0, limit: int = 100) -> List[AccountDB]:
        """Get all active accounts with pagination"""
        accounts = self.session.query(AccountORM).filter(
            AccountORM.is_active == True
        ).offset(skip).limit(limit).all()
        
        return [self._to_model(acc) for acc in accounts]
    
    @invalidate_cache("accounts:by_id:*", "accounts:by_client:*", "accounts:agent:*")
    def delete(self, account_id: str) -> bool:
        """Soft delete account"""
        result = self.session.query(AccountORM).filter(
            AccountORM.account_id == account_id
        ).update({'is_active': False})
        
        self.session.flush()
        
        return result > 0
    
    @invalidate_cache("accounts:by_id:*", "accounts:by_client:*", "accounts:agent:*")
    def update_status(self, account_id: str, new_status: str) -> Optional[AccountDB]:
        """Update account status"""
        account = self.session.query(AccountORM).filter(
            and_(
                AccountORM.account_id == account_id,
                AccountORM.is_active == True
            )
        ).first()
        
        if not account:
            return None
        
        # Store old status for logging
        old_status = account.account_status
        
        # Update status
        account.account_status = new_status
        self.session.flush()
        self.session.refresh(account)
        
        return self._to_model(account), old_status
    
    def _to_model(self, orm_obj: AccountORM) -> AccountDB:
        """Convert ORM object to Pydantic model"""
        if orm_obj is None:
            return None
        
        return AccountDB(
            account_id=orm_obj.account_id,
            preferred_username=orm_obj.preferred_username,
            client_id=orm_obj.client_id,
            account_type=orm_obj.account_type,
            account_status=orm_obj.account_status,
            opening_date=orm_obj.opening_date,
            initial_deposit=orm_obj.initial_deposit,
            currency=orm_obj.currency,
            branch_id=orm_obj.branch_id,
            created_at=orm_obj.created_at,
            updated_at=orm_obj.updated_at,
            is_active=orm_obj.is_active
        )