# app/models/account.py
from datetime import date, datetime
from decimal import Decimal
from typing import Optional
from pydantic import BaseModel, Field, validator
from .enums import AccountType, AccountStatus

class AccountBase(BaseModel):
    """Base account model with common fields"""
    client_id: str = Field(..., min_length=1, max_length=50)
    account_type: AccountType
    opening_date: date
    initial_deposit: Decimal = Field(..., gt=0, decimal_places=2)
    currency: str = Field(default="SGD", min_length=3, max_length=3)
    branch_id: str = Field(..., min_length=1, max_length=20)
    
    @validator('currency')
    def validate_currency(cls, v):
        if v.upper() not in ['SGD', 'USD', 'EUR', 'GBP', 'JPY']:
            raise ValueError('Invalid currency code')
        return v.upper()

class AccountCreate(AccountBase):
    """Request model for creating account"""
    account_status: AccountStatus = AccountStatus.PENDING

class AccountUpdate(BaseModel):
    """Request model for updating account"""
    account_type: Optional[AccountType] = None
    account_status: Optional[AccountStatus] = None
    branch_id: Optional[str] = None

class AccountResponse(AccountBase):
    """Response model for account"""
    account_id: str
    preferred_username: str
    account_status: AccountStatus
    created_at: datetime
    updated_at: Optional[datetime]
    is_active: bool
    
    class Config:
        from_attributes = True
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            date: lambda v: v.isoformat(),
            Decimal: lambda v: str(v)
        }

class AccountDB(AccountResponse):
    """Database model representation"""
    pass