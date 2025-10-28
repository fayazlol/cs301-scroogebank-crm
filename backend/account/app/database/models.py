from sqlalchemy import Column, String, Date, DECIMAL, Enum as SQLEnum, Boolean, TIMESTAMP, text
from sqlalchemy.sql import func
from app.database.connection import Base
from app.models.enums import AccountType, AccountStatus

class AccountORM(Base):
    __tablename__ = "accounts"
    
    account_id = Column(String(50), primary_key=True)
    preferred_username = Column(String(100), nullable=False, unique=True)
    client_id = Column(String(50), nullable=False)
    account_type = Column(SQLEnum(AccountType), nullable=False)
    account_status = Column(SQLEnum(AccountStatus), nullable=False, default=AccountStatus.PENDING)
    opening_date = Column(Date, nullable=False)
    initial_deposit = Column(DECIMAL(15, 2), nullable=False)
    currency = Column(String(3), nullable=False, default='SGD')
    branch_id = Column(String(20), nullable=False)
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())
    is_active = Column(Boolean, default=True)