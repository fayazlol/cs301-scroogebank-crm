from functools import wraps
from flask import request, jsonify, g
from typing import List, Optional, Tuple
import jwt
import json
import base64
from app.services.auth_service import get_auth_service, TokenPayload
from app.models.enums import UserRole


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


def extract_token_and_role() -> Tuple[Optional[str], Optional[str], Optional[dict], Optional[int]]:
    """
    Extract token and role from ALB headers (preferred), cookie, or Authorization header.
    
    Priority:
    1. ALB-injected headers (x-amzn-oidc-data, x-amzn-oidc-accesstoken)
    2. Cookie token (legacy)
    3. Authorization header (API clients)

    Returns: (token, role, error_dict_or_None, status_code_or_None)
    """
    # Priority 1: ALB-injected headers (when using ALB Authenticate action)
    alb_data = request.headers.get('x-amzn-oidc-data')
    alb_access_token = request.headers.get('x-amzn-oidc-accesstoken')
    alb_identity = request.headers.get('x-amzn-oidc-identity')
    
    if alb_data or alb_access_token:
        # ALB provides identity - use access token if available, else use data header
        token = alb_access_token or alb_data
        if token:
            return token, None, None, None
    
    # Priority 2: Cookie token (legacy - cookie set by auth flow)
    cookie_token = request.cookies.get('cognito_access_token') or request.cookies.get('cognito_access_token_client')
    if cookie_token:
        return cookie_token, None, None, None

    # Priority 3: Authorization header (for API clients)
    auth_header = request.headers.get('Authorization')
    if not auth_header:
        return None, None, {'error': 'Missing authentication (no ALB headers, cookies, or Authorization header)'}, 401

    if not auth_header.startswith('Bearer '):
        return None, None, {'error': 'Invalid Authorization header format'}, 401

    return auth_header[7:], None, None, None

def require_auth(f):
    """Decorator to require valid JWT authentication"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        token, role, error, status_code = extract_token_and_role()

        if error:
            return jsonify(error), status_code

        # Check if this is an ALB-authenticated request
        alb_data = request.headers.get('x-amzn-oidc-data')
        alb_access_token = request.headers.get('x-amzn-oidc-accesstoken')
        
        if alb_data or alb_access_token:
            # ALB has already authenticated - decode without verification
            # Prefer access token (has cognito:groups), fall back to data header
            token_to_decode = alb_access_token or alb_data
            
            try:
                decoded = decode_alb_header(token_to_decode)
                
                if not decoded:
                    return jsonify({'error': 'Failed to decode ALB authentication headers'}), 401
                
                # Create TokenPayload from decoded ALB headers
                token_payload = TokenPayload(decoded)
            except Exception as e:
                return jsonify({'error': f'Error processing ALB authentication: {str(e)}'}), 500
        else:
            # Traditional flow - validate token with JWKS
            auth_service = get_auth_service()
            token_payload = auth_service.validate_jwt(token)

            if not token_payload:
                return jsonify({'error': 'Invalid or expired token'}), 401

        # Store validated token payload on the request context so handlers
        # can access user information without re-validating the token.
        g.current_user = token_payload
        
        # Also set request.claims for backward compatibility
        request.claims = {
            'sub': token_payload.sub,
            'username': token_payload.username,
            'email': token_payload.email,
            'groups': token_payload.groups,
            'preferred_username': token_payload.preferred_username
        }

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

            # Check if this is an ALB-authenticated request
            alb_data = request.headers.get('x-amzn-oidc-data')
            alb_access_token = request.headers.get('x-amzn-oidc-accesstoken')
            
            if alb_data or alb_access_token:
                # ALB has already authenticated - decode without verification
                token_to_decode = alb_access_token or alb_data
                
                try:
                    decoded = decode_alb_header(token_to_decode)
                    
                    if not decoded:
                        return jsonify({'error': 'Failed to decode ALB authentication headers'}), 401
                    
                    token_payload = TokenPayload(decoded)
                except Exception as e:
                    return jsonify({'error': f'Error processing ALB authentication: {str(e)}'}), 500
            else:
                # Traditional flow - validate token with JWKS
                auth_service = get_auth_service()
                token_payload = auth_service.validate_jwt(token)
                if not token_payload:
                    return jsonify({'error': 'Invalid or expired token'}), 401

            if not token_payload.has_any_role(required_roles):
                return jsonify({
                    'error': f'Requires one of these roles: {[r.value for r in required_roles]}'
                }), 403

            # Store validated token payload and derived role on the request context
            g.current_user = token_payload
            
            # Also set request.claims for backward compatibility
            request.claims = {
                'sub': token_payload.sub,
                'username': token_payload.username,
                'email': token_payload.email,
                'groups': token_payload.groups,
                'preferred_username': token_payload.preferred_username
            }
            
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