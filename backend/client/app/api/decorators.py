from functools import wraps
from flask import request, jsonify, g, session
from typing import List, Optional, Tuple
import json
import base64
import zlib
from app.models.enums import UserRole 

# for zero trust
class TokenPayload:
    """User data extracted from Flask session""" 
    def __init__(self, user_data: dict):
        self.sub: str = user_data.get('id')  
        self.email: str = user_data.get('email')
        self.preferred_username: Optional[str] = user_data.get('username')
        
        # Extract role from session
        role = user_data.get('role')
        group = user_data.get('group')
        
        # Use whichever is available
        self.groups: List[str] = [role] if role else ([group] if group else [])
        self.token_use: str = 'id_token'  # We're using session data, not tokens
    
    def has_role(self, role: UserRole) -> bool:
        """Check if user has specific role"""
        normalized_role = role.value.lower()

        for group in self.groups:
            if self._group_matches_role(group, normalized_role):
                return True

        return False
    
    def has_any_role(self, roles: List[UserRole]) -> bool:
        """Check if user has any of the specified roles"""
        return any(self.has_role(role) for role in roles)

    @staticmethod
    def _group_matches_role(group: str, normalized_role: str) -> bool:
        if not group:
            return False

        value = group.lower()

        for separator in ("/", ":"):
            if separator in value:
                value = value.rsplit(separator, 1)[-1]

        if value == normalized_role:
            return True

        tokens = value.replace('-', ' ').replace('_', ' ').split()
        return normalized_role in tokens


def extract_flask_session_user() -> Tuple[Optional[dict], Optional[dict], Optional[int]]:
    user_data = session.get('user')
    
    if not user_data:
        return None, {'error': 'Not authenticated. User session not found.'}, 401
    
    return user_data, None, None

def require_auth(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        user_data, error, status_code = extract_flask_session_user()

        if error:
            return jsonify(error), status_code

        # Create TokenPayload from session data
        token_payload = TokenPayload(user_data)

        # Store validated token payload on the request context so handlers
        # can access user information without re-validating the token.
        g.current_user = token_payload

        # Derive role from token claims
        derived_role = None
        for r in UserRole:
            if token_payload.has_role(r):
                derived_role = r.value
                break
        g.current_role = derived_role

        return f(*args, **kwargs)
    
    return decorated_function

def require_roles(required_roles: List[UserRole]):
    """Decorator factory for role-based access control using Flask session authentication"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            user_data, error, status_code = extract_flask_session_user()

            if error:
                return jsonify(error), status_code

            token_payload = TokenPayload(user_data)

            if not token_payload.has_any_role(required_roles):
                return jsonify({
                    'error': f'Requires one of these roles: {[r.value for r in required_roles]}'
                }), 403

            # Store validated token payload and derived role on the request context
            g.current_user = token_payload
            derived_role = None
            for r in UserRole:
                if token_payload.has_role(r):
                    derived_role = r.value
                    break
            g.current_role = derived_role
            return f(*args, **kwargs)
        
        return decorated_function
    return decorator

# Pre-defined role decorators
def require_admin(f):
    """Require admin role"""
    return require_roles([UserRole.ADMIN])(f)

def require_agent(f):
    """Require agent role"""
    return require_roles([UserRole.AGENT])(f)

def require_agent_or_admin(f):
    """Require agent or admin role"""
    return require_roles([UserRole.AGENT, UserRole.ADMIN])(f)