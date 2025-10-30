from functools import wraps
from flask import request, jsonify, g
from typing import List, Optional, Tuple
from app.services.auth_service import get_auth_service, TokenPayload
from app.models.enums import UserRole


def extract_token_and_role() -> Tuple[Optional[str], Optional[str], Optional[dict], Optional[int]]:
    """Extract token and role from cookie (preferred) or Authorization header.

    Returns: (token, role, error_dict_or_None, status_code_or_None)
    """
    # Prefer cookies for both token and role (cookie-based auth is primary)
    cookie_token = request.cookies.get('cognito_access_token') or request.cookies.get('cognito_access_token_client')
    cookie_role = request.cookies.get('cognito_user_role') or request.cookies.get('role')

    if cookie_token:
        return cookie_token, cookie_role, None, None

    # Fallback to Authorization header
    auth_header = request.headers.get('Authorization')
    if not auth_header:
        return None, None, {'error': 'Missing Authorization header'}, 401

    if not auth_header.startswith('Bearer '):
        return None, None, {'error': 'Invalid Authorization header format'}, 401

    return auth_header[7:], None, None  # token from header, no role available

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

        # Store in Flask's g object for use in view
        g.current_user = token_payload
        # Expose role from cookie if present (may be None)
        g.current_role = role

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

            # If role is provided via cookie, use it as the primary role check
            if role:
                # Normalize comparison
                role_lower = role.lower()
                allowed_values = [r.value.lower() for r in required_roles]
                if role_lower not in allowed_values:
                    return jsonify({
                        'error': f'Requires one of these roles: {[r.value for r in required_roles]}'
                    }), 403

                # Role from cookie passed; still validate token to ensure authenticity
                token_payload = auth_service.validate_jwt(token)
                if not token_payload:
                    return jsonify({'error': 'Invalid or expired token'}), 401

                g.current_user = token_payload
                g.current_role = role
                return f(*args, **kwargs)

            # No role cookie: fall back to token-based role validation
            token_payload = auth_service.validate_jwt(token)
            if not token_payload:
                return jsonify({'error': 'Invalid or expired token'}), 401

            if not auth_service.validate_role(token_payload, required_roles):
                return jsonify({
                    'error': f'Requires one of these roles: {[r.value for r in required_roles]}'
                }), 403

            # Store in Flask's g object
            g.current_user = token_payload
            g.current_role = None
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