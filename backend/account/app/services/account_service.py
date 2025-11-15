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
    
    
    def get_accounts_by_agent(self, preferred_username: str) -> List[AccountDB]:
        """Get all accounts created by specific agent"""
        return self.repository.get_by_agent(preferred_username)
    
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
    
    def update_account_status(
        self, 
        account_id: str, 
        new_status: str,
        user_id: Optional[str] = None, 
        user_name: Optional[str] = None
    ) -> Optional[AccountDB]:
        """Update account status (e.g., from Pending to Active)"""
        result = self.repository.update_status(account_id, new_status)
        
        if result:
            account, old_status = result
            print(f"[SERVICE] Account status updated: {account_id} from {old_status} to {new_status}, logging to SQS...")
            
            # Log account status update
            self.logger.log_account_action(
                action="UPDATE_ACCOUNT",
                account_id=account_id,
                user_id=user_id,
                user_name=user_name,
                details={
                    "updated_fields": {
                        "account_status": {
                            "before": old_status,
                            "after": new_status
                        }
                    }
                }
            )
            print(f"[SERVICE] Account {account_id} status update logged successfully")
            return account
        
        return None