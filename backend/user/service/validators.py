from typing import Dict, Any, Optional, List
from abc import ABC, abstractmethod

try:
    # Lambda-style
    from model import User, UserRole
    from exceptions import InvalidUserDataError
except ImportError:
    try:
        # Package-style
        from ..model import User, UserRole
        from ..exceptions import InvalidUserDataError
    except (ImportError, ValueError):
        # Test-style
        from backend.user.model import User, UserRole
        from backend.user.exceptions import InvalidUserDataError


class Validator(ABC):
    """Base class for validators in the Chain-of-Responsibility pattern"""
    
    def __init__(self, next_validator: Optional['Validator'] = None):
        self._next = next_validator
    
    def validate(self, data: Any) -> None:
        """Execute validation and pass to next validator in chain"""
        self._do_validate(data)
        if self._next:
            self._next.validate(data)
    
    @abstractmethod
    def _do_validate(self, data: Any) -> None:
        """Perform the actual validation logic"""
        pass


class NameValidator(Validator):
    """Validates name fields (given_name, family_name)"""
    
    def _do_validate(self, data: Any) -> None:
        if isinstance(data, User):
            self._validate_name(data.given_name, "Given name")
            self._validate_name(data.family_name, "Family name")
        elif isinstance(data, dict):
            if 'given_name' in data:
                self._validate_name(data['given_name'], "Given name")
            if 'family_name' in data:
                self._validate_name(data['family_name'], "Family name")
    
    def _validate_name(self, name: Optional[str], field_name: str) -> None:
        if not name or not name.strip():
            raise InvalidUserDataError(f"{field_name} is required")


class EmailValidator(Validator):
    """Validates email field"""
    
    def _do_validate(self, data: Any) -> None:
        if isinstance(data, User):
            self._validate_email(data.email)
        elif isinstance(data, dict) and 'email' in data:
            self._validate_email(data['email'])
    
    def _validate_email(self, email: Optional[str]) -> None:
        if not email or '@' not in email:
            raise InvalidUserDataError("Valid email address is required")


class UsernameValidator(Validator):
    """Validates username field (only for User creation)"""
    
    def _do_validate(self, data: Any) -> None:
        if isinstance(data, User):
            self._validate_username(data.username)
        # Username is not updatable, so skip for dict updates
    
    def _validate_username(self, username: Optional[str]) -> None:
        if not username or not username.strip():
            raise InvalidUserDataError("Username is required")
        # Enforce Cognito username rules: 1-128 chars, allowed: letters, numbers, plus, equals, comma, period, at, hyphen, underscore
        # Reference pattern in AWS docs: [\\w+=,.@-]+
        import re
        pattern = re.compile(r'^[A-Za-z0-9_+=,.@-]{1,128}$')
        if not pattern.match(username):
            raise InvalidUserDataError("Username may contain letters, numbers, _ + = , . @ - and be 1-128 characters, with no spaces")


class RoleValidator(Validator):
    """Validates role field"""
    
    def _do_validate(self, data: Any) -> None:
        if isinstance(data, User):
            self._validate_role(data.role)
        elif isinstance(data, dict) and 'role' in data:
            self._validate_role(data['role'])
    
    def _validate_role(self, role: Optional[str]) -> None:
        valid_roles = {UserRole.ADMIN.value, UserRole.AGENT.value}
        if not role or role not in valid_roles:
            raise InvalidUserDataError(f"Role must be '{UserRole.ADMIN.value}' or '{UserRole.AGENT.value}'")


class ValidationChain:
    """Manages a chain of validators using Chain-of-Responsibility pattern"""
    
    def __init__(self, validators: List[Validator]):
        """
        Initialize chain with validators in order.
        Each validator will call the next one automatically.
        """
        if not validators:
            raise ValueError("At least one validator is required")
        
        # Build chain: each validator points to the next
        for i in range(len(validators) - 1):
            validators[i]._next = validators[i + 1]
        
        self._head = validators[0]
    
    def validate(self, data: Any) -> None:
        """Execute the entire validation chain"""
        self._head.validate(data)
    
    def add_validator(self, validator: Validator) -> None:
        """Add a new validator to the end of the chain"""
        # Find the last validator in chain
        current = self._head
        while current._next:
            current = current._next
        current._next = validator


class UserValidator:
    """Main validator for user data using Chain-of-Responsibility pattern"""
    
    def __init__(self):
        # Create validation chains
        self._create_chain = ValidationChain([
            NameValidator(),
            EmailValidator(),
            UsernameValidator(),
            RoleValidator(),
        ])
        
        self._update_chain = ValidationChain([
            NameValidator(),
            EmailValidator(),
            RoleValidator(),
        ])
    
    def validate_user_data(self, user: User) -> None:
        """Validate user data for creation"""
        self._create_chain.validate(user)
    
    def validate_update_data(self, user_data: Dict[str, Any]) -> None:
        """Validate user data for updates"""
        self._update_chain.validate(user_data)
    
    def register_create_validator(self, validator: Validator) -> None:
        """Add a custom validator to the creation chain"""
        self._create_chain.add_validator(validator)
    
    def register_update_validator(self, validator: Validator) -> None:
        """Add a custom validator to the update chain"""
        self._update_chain.add_validator(validator)
