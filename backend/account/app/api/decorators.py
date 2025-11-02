from functools import wraps
from flask import request, jsonify, g
from typing import List, Optional, Tuple
from app.services.auth_service import get_auth_service, TokenPayload
from app.models.enums import UserRole


def extract_token_and_role() -> Tuple[Optional[str], Optional[str], Optional[dict], Optional[int]]:
    """Extract token and role from cookie (preferred) or Authorization header.

    Returns: (token, role, error_dict_or_None, status_code_or_None)
    """
    # Prefer cookie token if present (cookie set by auth flow). We do NOT
    # rely on a client-provided role cookie — roles will be derived from the
    # validated token payload (token-first).
    cookie_token = request.cookies.get('cognito_access_token') or request.cookies.get('cognito_access_token_client')

    if cookie_token:
        return cookie_token, None, None, None

    # Fallback to Authorization header
    auth_header = request.headers.get('Authorization')
    if not auth_header:
        return None, None, {'error': 'Missing Authorization header'}, 401

    if not auth_header.startswith('Bearer '):
        return None, None, {'error': 'Invalid Authorization header format'}, 401

    return auth_header[7:], None, None, None  # token from header, role will be derived later

def require_auth(f):
    """Decorator to require valid JWT authentication"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        token, role, error, status_code = extract_token_and_role()

        if error:
            return jsonify(error), status_code

        # Validate token
        auth_service = get_auth_service()
        token_payload = auth_service.validate_jwt(token)

        if not token_payload:
            return jsonify({'error': 'Invalid or expired token'}), 401

        # Store validated token payload on the request context so handlers
        # can access user information without re-validating the token.
        g.current_user = token_payload

        # Derive role from token claims (token-first). We pick the first
        # matching UserRole found in the token's groups. If none match,
        # g.current_role will be None.
        derived_role = None
        for r in UserRole:
            if token_payload.has_role(r):
                derived_role = r.value
                break
        g.current_role = derived_role

        return f(*args, **kwargs)
    
    return decorated_function

def require_roles(required_roles: List[UserRole]):
    """Decorator factory for role-based access control"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # Extract token and optional role from cookie/header
            token, role, error, status_code = extract_token_and_role()

            if error:
                return jsonify(error), status_code

            auth_service = get_auth_service()

            # Token-first: validate token and derive role(s) from token claims.
            token_payload = auth_service.validate_jwt(token)
            if not token_payload:
                return jsonify({'error': 'Invalid or expired token'}), 401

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