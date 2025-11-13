from typing import List, Optional
from sqlalchemy.orm import Session
from app.repositories.account_repository import AccountRepository
from app.models.account import AccountCreate, AccountDB
from app.api.decorators import TokenPayload
from app.services.logger import get_account_logger

class AccountService:
    """Account business logic service"""
    
    def __init__(self, session: Session):
        self.repository = AccountRepository(session)
        self.logger = get_account_logger()
    
    def create_account(self, account_data: AccountCreate, token_payload: TokenPayload) -> AccountDB:
        """Create new account"""
        account = self.repository.create(
            account_data=account_data,
            preferred_username=token_payload.preferred_username
        )
        
        print(f"[SERVICE] Account created: {account.account_id}, logging to SQS...")
        
        # Log account creation
        self.logger.log_account_action(
            action="CREATE_ACCOUNT",
            account_id=account.account_id,
            user_id=token_payload.user_id if hasattr(token_payload, 'user_id') else None,
            user_name=token_payload.preferred_username,
            details={
                "client_id": account.client_id,
                "account_type": account.account_type.value if hasattr(account.account_type, 'value') else str(account.account_type)
            }
        )
        
        print(f"[SERVICE] Account {account.account_id} logged successfully")
        
        return account
    
    def get_account_by_id(self, account_id: str) -> Optional[AccountDB]:
        """Get account by ID NOT IN USE"""
        account = self.repository.get_by_id(account_id)
        
        # Log account view (optional - only if you want to track reads)
        # if account:
        #     self.logger.log_account_action(
        #         action="VIEW_ACCOUNT",
        #         account_id=account_id
        #     )
        
        return account
    
    def get_account_by_client_id(self, client_id: str) -> Optional[AccountDB]:
        """Get account by client ID NOT IN USE"""
        return self.repository.get_by_client_id(client_id)
    
    def get_accounts_by_agent(self, preferred_username: str) -> List[AccountDB]:
        """Get all accounts created by specific agent"""
        return self.repository.get_by_agent(preferred_username)
    
    def get_all_accounts(self, skip: int = 0, limit: int = 100) -> List[AccountDB]:
        """Get all accounts (admin only) NOT IN USE"""
        return self.repository.get_all(skip=skip, limit=limit)
    
    def delete_account(self, account_id: str, user_id: Optional[str] = None, user_name: Optional[str] = None) -> bool:
        """Delete account (soft delete)"""
        success = self.repository.delete(account_id)
        
        # Log account deletion
        if success:
            print(f"[SERVICE] Account deleted: {account_id}, logging to SQS...")
            self.logger.log_account_action(
                action="DELETE_ACCOUNT",
                account_id=account_id,
                user_id=user_id,
                user_name=user_name
            )
            print(f"[SERVICE] Account {account_id} deletion logged successfully")
        
        return success