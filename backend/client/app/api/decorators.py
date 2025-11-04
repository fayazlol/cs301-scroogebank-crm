from functools import wraps
from flask import request, jsonify, g
from typing import List, Optional, Tuple
import jwt
import json
import base64
import logging
from app.services.auth_service import get_auth_service, TokenPayload
from app.models.enums import UserRole

logger = logging.getLogger(__name__)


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
    # Debug logging
    logger.info(f"[AUTH] Request headers: {dict(request.headers)}")
    logger.info(f"[AUTH] Request cookies: {dict(request.cookies)}")
    
    # Priority 1: ALB-injected headers (when using ALB Authenticate action)
    alb_data = request.headers.get('x-amzn-oidc-data')
    alb_access_token = request.headers.get('x-amzn-oidc-accesstoken')
    alb_identity = request.headers.get('x-amzn-oidc-identity')
    
    logger.info(f"[AUTH] ALB headers - data: {bool(alb_data)}, access_token: {bool(alb_access_token)}, identity: {bool(alb_identity)}")
    
    if alb_data or alb_access_token:
        # ALB provides identity - use access token if available, else use data header
        token = alb_access_token or alb_data
        if token:
            logger.info(f"[AUTH] Using ALB token")
            return token, None, None, None
    
    # Priority 2: Cookie token (legacy - cookie set by auth flow)
    cookie_token = request.cookies.get('cognito_access_token') or request.cookies.get('cognito_access_token_client')
    if cookie_token:
        logger.info(f"[AUTH] Using cookie token")
        return cookie_token, None, None, None

    # Priority 3: Authorization header (for API clients)
    auth_header = request.headers.get('Authorization')
    if not auth_header:
        logger.warning(f"[AUTH] No authentication found - no ALB headers, cookies, or Authorization header")
        return None, None, {'error': 'Missing authentication (no ALB headers, cookies, or Authorization header)'}, 401

    if not auth_header.startswith('Bearer '):
        logger.warning(f"[AUTH] Invalid Authorization header format")
        return None, None, {'error': 'Invalid Authorization header format'}, 401

    logger.info(f"[AUTH] Using Authorization Bearer token")
    return auth_header[7:], None, None, None

def require_auth(f):
    """Decorator to require valid JWT authentication"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        logger.info(f"[AUTH] Authenticating request to {request.path}")
        token, role, error, status_code = extract_token_and_role()

        if error:
            logger.error(f"[AUTH] Authentication failed: {error}")
            return jsonify(error), status_code

        # Check if this is an ALB-authenticated request
        alb_data = request.headers.get('x-amzn-oidc-data')
        alb_access_token = request.headers.get('x-amzn-oidc-accesstoken')
        
        if alb_data or alb_access_token:
            # ALB has already authenticated - decode without verification
            # Prefer access token (has cognito:groups), fall back to data header
            token_to_decode = alb_access_token or alb_data
            logger.info(f"[AUTH] Decoding ALB headers")
            
            try:
                decoded = decode_alb_header(token_to_decode)
                
                if not decoded:
                    logger.error(f"[AUTH] Failed to decode ALB authentication headers")
                    return jsonify({'error': 'Failed to decode ALB authentication headers'}), 401
                
                logger.info(f"[AUTH] Successfully decoded ALB headers: {decoded}")
                logger.info(f"[AUTH] Creating TokenPayload from decoded data")
                
                # Create TokenPayload from decoded ALB headers
                token_payload = TokenPayload(decoded)
                logger.info(f"[AUTH] TokenPayload created - sub: {token_payload.sub}, groups: {token_payload.cognito_groups}")
            except Exception as e:
                logger.exception(f"[AUTH] Error processing ALB headers: {str(e)}")
                return jsonify({'error': f'Error processing ALB authentication: {str(e)}'}), 500
        else:
            # Traditional flow - validate token with JWKS
            logger.info(f"[AUTH] Validating token with JWKS")
            auth_service = get_auth_service()
            token_payload = auth_service.validate_jwt(token)

            if not token_payload:
                logger.error(f"[AUTH] Invalid or expired token")
                return jsonify({'error': 'Invalid or expired token'}), 401
            
            logger.info(f"[AUTH] Token validated successfully")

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
        
        logger.info(f"[AUTH] Authentication successful - user: {token_payload.sub}, role: {derived_role}")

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
                decoded = decode_alb_header(token_to_decode)
                
                if not decoded:
                    return jsonify({'error': 'Failed to decode ALB authentication headers'}), 401
                
                token_payload = TokenPayload(decoded)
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