from typing import Dict, Any, Optional
from model import User, UserRole
from exceptions import InvalidUserDataError


class UserValidator:
    """
    Encapsulates validation rules for user data.
    Single responsibility: validate inputs for create/update operations.
    Open for extension: add more validation methods or override in tests.
    """

    def validate_user_data(self, user: User) -> None:
        self._validate_name(user.given_name, "Given name")
        self._validate_name(user.family_name, "Family name")
        self._validate_email(user.email)
        self._validate_username(user.username)
        self._validate_role(user.role)

    def validate_update_data(self, user_data: Dict[str, Any]) -> None:
        if 'given_name' in user_data:
            self._validate_name(user_data['given_name'], "Given name")
        if 'family_name' in user_data:
            self._validate_name(user_data['family_name'], "Family name")
        if 'email' in user_data:
            self._validate_email(user_data['email'])
        if 'role' in user_data:
            self._validate_role(user_data['role'])

    def _validate_name(self, name: Optional[str], field_name: str) -> None:
        if not name or not name.strip():
            raise InvalidUserDataError(f"{field_name} is required")

    def _validate_email(self, email: Optional[str]) -> None:
        if not email or '@' not in email:
            raise InvalidUserDataError("Valid email address is required")

    def _validate_username(self, username: Optional[str]) -> None:
        if not username or not username.strip():
            raise InvalidUserDataError("Username is required")

    def _validate_role(self, role: Optional[str]) -> None:
        valid_roles = {UserRole.ADMIN.value, UserRole.AGENT.value}
        if not role or role not in valid_roles:
            raise InvalidUserDataError(f"Role must be '{UserRole.ADMIN.value}' or '{UserRole.AGENT.value}'")


