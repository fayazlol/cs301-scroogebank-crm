from pydantic import BaseModel, Field, EmailStr, validator
from typing import Optional
from datetime import datetime

try:
    # Lambda-style
    from user_role import UserRole, UserRoleType
except ImportError:
    try:
        # Package-style
        from .user_role import UserRole, UserRoleType
    except (ImportError, ValueError):
        # Test-style
        from backend.user.model.user_role import UserRole, UserRoleType

class User(BaseModel):
    """User model with Pydantic validation and type safety"""

    # Optional fields
    id: Optional[str] = Field(None, description="Cognito user ID (sub)")
    enabled: Optional[bool] = Field(True, description="Whether the user account is enabled")
    
    # Required fields
    username: str = Field(None, max_length=128, description="User's username")
    given_name: str = Field(..., min_length=1, max_length=50, description="User's first name")
    family_name: str = Field(..., min_length=1, max_length=50, description="User's last name")
    email: EmailStr = Field(..., description="User's email address")
    role: UserRoleType = Field(..., description="User role (admin or agent) AKA group in Cognito")
    
    class Config:
        # Allow enum values to be used directly
        use_enum_values = True
        # Validate assignment
        validate_assignment = True
        # Example for JSON schema
        schema_extra = {
            "example": {
                "id": "cognito-sub-id",
                "username": "johndoe",
                "given_name": "John",
                "family_name": "Doe", 
                "email": "john.doe@example.com",
                "role": "admin",
            }
        }
    
    @validator('given_name', 'family_name')
    def validate_names(cls, v):
        """Validate name fields. Ensures not empty""" 
        if not v or not v.strip():
            raise ValueError("Name cannot be empty")
        return v.strip()
    
    def to_dict(self) -> dict:
        """Convert to dictionary"""
        return self.dict()

    @validator('email', pre=True)
    def validate_email(cls, v):
        """Validate and normalize email input. Ensures proper email format and converts to lowercase"""
        if not v:
            raise ValueError("Email cannot be empty")
        
        email_str = str(v).strip().lower()
        
        # Basic email format validation (EmailStr will do more comprehensive validation)
        if '@' not in email_str or '.' not in email_str.split('@')[1]:
            raise ValueError(f"Invalid email format: {v}")
        
        # Check for common email issues
        if email_str.startswith('@') or email_str.endswith('@'):
            raise ValueError(f"Invalid email format: {v}")
        
        return email_str
    
    @validator('role', pre=True)
    def validate_role(cls, v):
        """Validate and normalize role input. Ensures only enum roles: admin or agent"""
        if isinstance(v, UserRole):
            return v.value
        elif isinstance(v, str):
            role_lower = v.lower()
            if role_lower in ['admin', 'agent']:
                return role_lower
            else:
                raise ValueError(f"Invalid role: {v}. Must be 'admin' or 'agent'")
        else:
            raise ValueError(f"Invalid role type: {type(v)}")
    
    @classmethod
    def from_cognito_userinfo(cls, userinfo: dict) -> 'User':
        """Create User instance from Cognito userinfo data"""
        groups = userinfo.get('cognito:groups', [])
        role = groups[0].lower() if groups else 'agent'
        
        return cls(
            id=userinfo.get('sub'),
            username=userinfo.get('preferred_username', ''),
            given_name=userinfo.get('given_name', ''),
            family_name=userinfo.get('family_name', ''),
            email=userinfo.get('email'),
            role=role,
        )
    
    @classmethod
    def from_session(cls, session_data: dict) -> 'User':
        """Create User instance from session data"""
        return cls(
            id=session_data.get('id'),
            username=session_data.get('username', ''),
            given_name=session_data.get('given_name', ''),
            family_name=session_data.get('family_name', ''),
            email=session_data.get('email'),
            role=session_data.get('role', 'agent'),
        )
