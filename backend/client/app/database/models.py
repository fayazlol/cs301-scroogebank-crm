"""
Database ORM models for Client Service.
SQLAlchemy models that map to database tables.
"""
from sqlalchemy import Column, String, Date, Enum as SQLEnum, Boolean, TIMESTAMP
from sqlalchemy.sql import func
from app.database.connection import Base
from app.models.enums import VerificationStatus, Gender


def enum_values(enum_cls):
    """Return enum values for SQLAlchemy Enum to match existing DB data."""
    return [member.value for member in enum_cls]


class ClientORM(Base):
    """
    SQLAlchemy ORM model for clients table.
    Maps to Aurora PostgreSQL database.
    """
    __tablename__ = "clients"
    
    client_id = Column(String(50), primary_key=True)
    agent_id = Column(String(50), nullable=False, index=True)  # Foreign key to users table
    first_name = Column(String(50), nullable=False)
    last_name = Column(String(50), nullable=False)
    date_of_birth = Column(Date, nullable=False)
    gender = Column(
        SQLEnum(
            Gender,
            values_callable=enum_values,
            native_enum=False,
            validate_strings=True,
        ),
        nullable=False,
    )
    email = Column(String(120), nullable=False, index=True)  # Unique constraint removed - handled by backend API
    phone = Column(String(15), nullable=False, index=True)  # Unique constraint removed - handled by backend API
    address = Column(String(100), nullable=False)
    city = Column(String(50), nullable=False)
    state = Column(String(50), nullable=False)
    country = Column(String(50), nullable=False, default='Singapore')
    postal_code = Column(String(10), nullable=False)
    verification_status = Column(
        SQLEnum(
            VerificationStatus,
            values_callable=enum_values,
            native_enum=False,
            validate_strings=True,
        ),
        nullable=False,
        default=VerificationStatus.PENDING,
    )
    created_at = Column(TIMESTAMP, server_default=func.now(), nullable=False)
    updated_at = Column(
        TIMESTAMP, 
        server_default=func.now(), 
        onupdate=func.now(), 
        nullable=False
    )
    is_active = Column(Boolean, nullable=False, default=True, index=True)

