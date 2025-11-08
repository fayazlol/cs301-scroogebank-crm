"""
Authentication decorators for ALB-authenticated requests.

All requests go through AWS Application Load Balancer (ALB) with Cognito authentication.
ALB injects authentication headers (x-amzn-oidc-*) after verifying the JWT.
This module decodes those headers without re-verification since ALB already validated them.

No direct JWT validation or JWKS client needed - ALB handles all authentication.
"""
from functools import wraps
from flask import request, jsonify, g
from typing import List, Optional, Tuple
import jwt
import json
import base64
from app.models.enums import UserRole


class TokenPayload:
    """Decoded token payload from ALB authentication"""
    def __init__(self, payload: dict):
        self.sub: str = payload.get('sub')
        self.email: str = payload.get('email')
        username_candidates = [
            payload.get('preferred_username'),
            payload.get('cognito:username'),
            payload.get('username'),
            payload.get('sub'),
        ]
        self.preferred_username: Optional[str] = next((value for value in username_candidates if value), None)
        raw_groups = payload.get('cognito:groups', [])
        if isinstance(raw_groups, str):
            raw_groups = [raw_groups]

        cognito_roles = payload.get('cognito:roles', [])
        if isinstance(cognito_roles, str):
            cognito_roles = [cognito_roles]

        preferred_role = payload.get('cognito:preferred_role')
        extra_roles = [preferred_role] if preferred_role else []

        self.groups: List[str] = [group for group in (raw_groups + extra_roles + cognito_roles) if group]
        self.token_use: str = payload.get('token_use')
    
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


def decode_alb_header(header_value: str) -> Optional[dict]:
    """
    Decode ALB-provided header value.
    ALB can provide headers as JWT or base64-encoded JSON.
    """
    if not header_value:
        return None
    
    # If it looks like a JWT (has two dots), try decoding as JWT
    if header_value.count('.') == 2:
        try:
            # Decode without verification (ALB already verified)
            # For production, you may want to verify signature using Cognito JWKS
            decoded = jwt.decode(header_value, options={"verify_signature": False})
            return decoded
        except Exception:
            pass
    
    # Try base64-url decoding
    try:
        # Add padding if needed
        padding = '=' * (-len(header_value) % 4)
        decoded_bytes = base64.urlsafe_b64decode(header_value + padding)
        return json.loads(decoded_bytes)
    except Exception:
        return None


def extract_alb_token() -> Tuple[Optional[str], Optional[dict], Optional[int]]:
    """
    Extract token from ALB headers.
    All requests must come through ALB with authentication.
    
    Returns: (token, error_dict_or_None, status_code_or_None)
    """
    alb_data = request.headers.get('x-amzn-oidc-data')
    alb_access_token = request.headers.get('x-amzn-oidc-accesstoken')
    
    if alb_data or alb_access_token:
        # ALB provides identity - use access token if available, else use data header
        token = alb_access_token or alb_data
        if token:
            return token, None, None
    
    # No ALB headers found - request must go through ALB
    return None, {'error': 'Missing ALB authentication headers. All requests must go through ALB.'}, 401

def require_auth(f):
    """Decorator to require valid ALB authentication"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        token, error, status_code = extract_alb_token()

        if error:
            return jsonify(error), status_code

        # ALB has already authenticated - just decode without verification
        decoded = decode_alb_header(token)
        
        if not decoded:
            return jsonify({'error': 'Failed to decode ALB authentication headers'}), 401
        
        # Create TokenPayload from decoded ALB headers
        token_payload = TokenPayload(decoded)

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
    """Decorator factory for role-based access control with ALB authentication"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            token, error, status_code = extract_alb_token()

            if error:
                return jsonify(error), status_code

            # ALB has already authenticated - just decode without verification
            decoded = decode_alb_header(token)
            
            if not decoded:
                return jsonify({'error': 'Failed to decode ALB authentication headers'}), 401
            
            token_payload = TokenPayload(decoded)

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

def require_agent_or_admin(f):
    """Require agent or admin role"""
    return require_roles([UserRole.AGENT, UserRole.ADMIN])(f)