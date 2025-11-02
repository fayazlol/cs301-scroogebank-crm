from functools import wraps
from flask import request, jsonify, g
from typing import List
from app.services.auth_service import get_auth_service, TokenPayload
from app.models.enums import UserRole

def extract_token():
    """
    Extract JWT token from request headers.
    
    Zero Trust: Supports multiple token sources for flexibility:
    1. X-Amzn-Oidc-Data (when ALB authenticates with Cognito)
    2. Authorization: Bearer (when frontend sends token directly)
    
    Always verifies token signature regardless of source (Zero Trust principle).
    """
    # Try ALB header first (if ALB is configured with Cognito auth)
    alb_token = request.headers.get('X-Amzn-Oidc-Data')
    if alb_token:
        return alb_token, None, None
    
    # Fallback to Authorization header (for direct client requests)
    auth_header = request.headers.get('Authorization')
    
    if not auth_header:
        return None, {'error': 'Missing Authorization header'}, 401
    
    if not auth_header.startswith('Bearer '):
        return None, {'error': 'Invalid Authorization header format'}, 401
    
    return auth_header[7:], None, None  # Remove 'Bearer ' prefix

def require_auth(f):
    """Decorator to require valid JWT authentication"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        token, error, status_code = extract_token()
        
        if error:
            return jsonify(error), status_code
        
        # Validate token
        auth_service = get_auth_service()
        token_payload = auth_service.validate_jwt(token)
        
        if not token_payload:
            return jsonify({'error': 'Invalid or expired token'}), 401
        
        # Store in Flask's g object for use in view
        g.current_user = token_payload
        
        return f(*args, **kwargs)
    
    return decorated_function

def require_roles(required_roles: List[UserRole]):
    """Decorator factory for role-based access control"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # First check authentication
            token, error, status_code = extract_token()
            
            if error:
                return jsonify(error), status_code
            
            # Validate token
            auth_service = get_auth_service()
            token_payload = auth_service.validate_jwt(token)
            
            if not token_payload:
                return jsonify({'error': 'Invalid or expired token'}), 401
            
            # Check roles
            if not auth_service.validate_role(token_payload, required_roles):
                return jsonify({
                    'error': f'Requires one of these roles: {[r.value for r in required_roles]}'
                }), 403
            
            # Store in Flask's g object
            g.current_user = token_payload
            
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