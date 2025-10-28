from typing import List, Optional
from sqlalchemy.orm import Session
from app.repositories.account_repository import AccountRepository
from app.models.account import AccountCreate, AccountUpdate, AccountDB
from app.services.auth_service import TokenPayload

class AccountService:
    """Account business logic service"""
    
    def __init__(self, session: Session):
        self.repository = AccountRepository(session)
    
    def create_account(self, account_data: AccountCreate, token_payload: TokenPayload) -> AccountDB:
        """Create new account"""
        return self.repository.create(
            account_data=account_data,
            preferred_username=token_payload.preferred_username
        )
    
    def get_account_by_id(self, account_id: str) -> Optional[AccountDB]:
        """Get account by ID"""
        return self.repository.get_by_id(account_id)
    
    def get_account_by_client_id(self, client_id: str) -> Optional[AccountDB]:
        """Get account by client ID"""
        return self.repository.get_by_client_id(client_id)
    
    def get_accounts_by_agent(self, preferred_username: str) -> List[AccountDB]:
        """Get all accounts created by specific agent"""
        return self.repository.get_by_agent(preferred_username)
    
    def get_all_accounts(self, skip: int = 0, limit: int = 100) -> List[AccountDB]:
        """Get all accounts (admin only)"""
        return self.repository.get_all(skip=skip, limit=limit)
    
    def update_account(self, account_id: str, account_data: AccountUpdate) -> Optional[AccountDB]:
        """Update account"""
        return self.repository.update(account_id, account_data)
    
    def delete_account(self, account_id: str) -> bool:
        """Delete account (soft delete)"""
        return self.repository.delete(account_id)