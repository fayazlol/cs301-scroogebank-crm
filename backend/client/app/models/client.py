"""
Client models following SOLID principles and design patterns.

Design Patterns Used:
- Strategy Pattern: Validation logic separated into strategy classes
- Registry Pattern: Centralized validator management
- Dependency Inversion: Models depend on validator abstractions
- Single Responsibility: Models handle data structure, validators handle validation logic
"""
from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, Field, validator, EmailStr
from app.models.enums import VerificationStatus, Gender
from app.validators.registry import validate


class ClientBase(BaseModel):
    """
    Base client model with common fields.
    
    Follows Single Responsibility Principle:
    - This class only defines data structure
    - Validation logic is delegated to validator strategies
    """
    agent_id: str = Field(..., min_length=1, max_length=50, description="Foreign key to users table")
    first_name: str = Field(..., min_length=2, max_length=50, description="Client's first name")
    last_name: str = Field(..., min_length=2, max_length=50, description="Client's last name")
    date_of_birth: date = Field(..., description="Client's date of birth")
    gender: Gender = Field(..., description="Client's gender")
    email: EmailStr = Field(..., description="Client's email for contact and communication")
    phone: str = Field(..., min_length=10, max_length=15, description="Client's contact number")
    address: str = Field(..., min_length=5, max_length=100, description="Client's residential address")
    city: str = Field(..., min_length=2, max_length=50, description="Client's city of residence")
    state: str = Field(..., min_length=2, max_length=50, description="Client's state of residence")
    country: str = Field(default="Singapore", min_length=2, max_length=50, description="Client's country of residence (Singapore)")
    postal_code: str = Field(..., min_length=4, max_length=10, description="Postal code of the client's address")
    
    # Validation using Strategy Pattern - delegates to validator registry
    # Using pre=True so validator runs before Pydantic's Field validation
    # This ensures our custom error messages are used instead of generic Pydantic messages
    @validator('first_name', pre=True)
    def validate_first_name(cls, v):
        """Validate first name"""
        return validate('first_name', v)
    
    @validator('last_name', pre=True)
    def validate_last_name(cls, v):
        """Validate last name"""
        return validate('last_name', v)
    
    @validator('date_of_birth')
    def validate_date_of_birth(cls, v):
        """Validate date of birth"""
        return validate('date_of_birth', v)
    
    @validator('phone')
    def validate_phone(cls, v):
        """Validate phone number"""
        return validate('phone', v)
    
    @validator('postal_code')
    def validate_postal_code(cls, v, values):
        """Validate postal code with country context"""
        context = {'country': values.get('country', '')}
        return validate('postal_code', v, context)
    
    @validator('country')
    def validate_country(cls, v):
        """Validate country"""
        return validate('country', v)
    
    @validator('gender', pre=True)
    def validate_gender(cls, v):
        """Validate gender enum - runs before Pydantic's enum validation to use custom exception"""
        return validate('gender', v)


class ClientCreate(ClientBase):
    """
    Request model for creating a client.
    
    Follows Open/Closed Principle:
    - Extends ClientBase without modifying it
    - Adds creation-specific fields
    """
    verification_status: VerificationStatus = Field(default=VerificationStatus.PENDING, description="Identity verification status")
    is_active: bool = Field(default=True, description="Soft delete support")


class ClientUpdate(BaseModel):
    """
    Request model for updating a client.
    
    Follows Single Responsibility Principle:
    - Only handles partial updates
    - Reuses validator strategies from registry
    """
    first_name: Optional[str] = Field(None, min_length=2, max_length=50)
    last_name: Optional[str] = Field(None, min_length=2, max_length=50)
    date_of_birth: Optional[date] = None
    gender: Optional[Gender] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(None, min_length=10, max_length=15)
    address: Optional[str] = Field(None, min_length=5, max_length=100)
    city: Optional[str] = Field(None, min_length=2, max_length=50)
    state: Optional[str] = Field(None, min_length=2, max_length=50)
    country: Optional[str] = Field(None, min_length=2, max_length=50)
    postal_code: Optional[str] = Field(None, min_length=4, max_length=10)
    verification_status: Optional[VerificationStatus] = None
    is_active: Optional[bool] = None
    
    # Validation using registry - handles optional fields
    # Using pre=True so validator runs before Pydantic's Field validation
    @validator('first_name', pre=True)
    def validate_first_name(cls, v):
        """Validate first name (optional)"""
        if v is None:
            return v
        return validate('first_name', v)
    
    @validator('last_name', pre=True)
    def validate_last_name(cls, v):
        """Validate last name (optional)"""
        if v is None:
            return v
        return validate('last_name', v)
    
    @validator('date_of_birth')
    def validate_date_of_birth(cls, v):
        """Validate date of birth (optional)"""
        if v is None:
            return v
        return validate('date_of_birth', v)
    
    @validator('phone')
    def validate_phone(cls, v):
        """Validate phone number (optional)"""
        if v is None:
            return v
        return validate('phone', v)
    
    @validator('postal_code')
    def validate_postal_code(cls, v, values):
        """Validate postal code with country context (optional)"""
        if v is None:
            return v
        # Get country, defaulting to empty string if None or missing
        country_value = values.get('country') or ''
        context = {'country': country_value}
        return validate('postal_code', v, context)
    
    @validator('country')
    def validate_country(cls, v):
        """Validate country (optional)"""
        if v is None:
            return v
        return validate('country', v)
    
    @validator('gender', pre=True)
    def validate_gender(cls, v):
        """Validate gender enum (optional) - runs before Pydantic's enum validation"""
        if v is None:
            return v
        return validate('gender', v)


class ClientResponse(ClientBase):
    """
    Response model for client.
    
    Follows Liskov Substitution Principle:
    - Can be used anywhere ClientBase is expected
    - Adds response-specific fields without breaking behavior
    - Used for both API responses and database operations
    """
    client_id: str = Field(..., description="Unique identifier for each client (auto-generated)")
    verification_status: VerificationStatus = Field(..., description="Identity verification status")
    created_at: datetime = Field(..., description="ISO 8601 format timestamp for audit trail")
    updated_at: datetime = Field(..., description="ISO 8601 format timestamp for change tracking")
    is_active: bool = Field(..., description="Soft delete support")
    
    class Config:
        from_attributes = True
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            date: lambda v: v.isoformat()
        }
