
import jwt
from jwt import PyJWKClient
from functools import wraps
from typing import List, Optional, Dict, Callable, TypeVar, Any, ParamSpec, Tuple, Union
from flask import request, jsonify, Response
from pydantic import BaseModel, Field, field_validator, ConfigDict
from app.models.enums import UserGroup
from app.config.settings import get_settings

"""
The following is the preserve typing for the decorator.
P: Parameter specification for the decorator
R: Return type for the decorator
"""
P = ParamSpec('P')
R = TypeVar('R')


class TokenPayload(BaseModel):
    """
    Pydantic model for JWT token claims with validation.
    Encapsulates Cognito token claims for type safety and validation.
    """
    model_config = ConfigDict(
        populate_by_name=True,  # Allow both 'cognito:groups' and 'cognito_groups'
        arbitrary_types_allowed=True
    )
    
    sub: Optional[str] = Field(None, description="User ID (subject)")
    email: Optional[str] = Field(None, description="User email address")
    cognito_groups: List[str] = Field(default_factory=list, alias="cognito:groups", description="User groups/roles")
    
    @field_validator('cognito_groups', mode='before')
    @classmethod
    def parse_groups(cls, v: Any) -> List[str]:
        """Ensure groups is always a list."""
        if v is None:
            return []
        if isinstance(v, str):
            return [v]
        if isinstance(v, list):
            return v
        return []
    
    @property
    def user_id(self) -> Optional[str]:
        """Convenience property for user ID."""
        return self.sub
    
    @property
    def groups(self) -> List[str]:
        """Convenience property for user groups."""
        return self.cognito_groups
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for backward compatibility."""
        return {
            'sub': self.sub,
            'email': self.email,
            'cognito:groups': self.cognito_groups
        }


class AuthService:
    """
    Cognito/ALB-auth aware authentication service with JWKS signature verification.
    - Extracts token from ALB header
    - Verifies token signature using JWKS (defense-in-depth)
    - Validates token structure and claims
    - Performs role/group checks
    """
    
    def __init__(self):
        self.settings = get_settings()
        self._jwks_client: Optional[PyJWKClient] = None
    
    @property
    def jwks_client(self) -> PyJWKClient:
        """Lazy initialization of JWKS client with caching"""
        if self._jwks_client is None:
            self._jwks_client = PyJWKClient(self.settings.jwks_url, cache_keys=True)
        return self._jwks_client

    def extract_token_from_alb(self) -> Optional[str]:
        """Extract the token from the ALB header"""
        return request.headers.get('X-Amzn-Oidc-Data')

    def decode_token(self, raw_token: str) -> Optional[TokenPayload]:
        """
        Decode and verify JWT token using JWKS signature verification.
        
        Zero Trust Principle: Verify explicitly - independently validate every token
        regardless of ALB authentication. Never trust, always verify.
        
        Args:
            raw_token: Raw JWT token string from ALB header
            
        Returns:
            TokenPayload if valid, None otherwise
        """
        try:
            # Get signing key from JWKS endpoint
            signing_key = self.jwks_client.get_signing_key_from_jwt(raw_token)
            
            # Decode and verify token signature, issuer, expiration
            # Note: verify_aud=False because we validate audience manually below
            decoded: Dict[str, Any] = jwt.decode(
                raw_token,
                signing_key.key,
                algorithms=["RS256"],
                issuer=self.settings.token_issuer,
                options={"verify_exp": True, "verify_aud": False}
            )
            
            # Zero Trust: Always validate audience/client_id (mandatory validation)
            if not self.settings.COGNITO_CLIENT_ID:
                print("Security warning: COGNITO_CLIENT_ID not configured - audience validation disabled")
                return None
            
            aud_claim = decoded.get('aud')
            client_id_claim = decoded.get('client_id')
            
            # Verify audience matches configured client ID
            if aud_claim and aud_claim != self.settings.COGNITO_CLIENT_ID:
                print(f"Security violation: Token audience '{aud_claim}' does not match configured client id")
                return None
            
            if not aud_claim and client_id_claim and client_id_claim != self.settings.COGNITO_CLIENT_ID:
                print(f"Security violation: Token client_id '{client_id_claim}' does not match configured client id")
                return None
            
            # Use Pydantic model for validation and type safety
            return TokenPayload.model_validate(decoded)
            
        except jwt.ExpiredSignatureError:
            print("Security violation: Token has expired")
            return None
        except jwt.InvalidTokenError as e:
            print(f"Security violation: Invalid token - {e}")
            return None
        except Exception as e:
            # Log all errors for security monitoring
            print(f"Token validation error: {e}")
            return None

    def is_authorized_for_groups(self, token: TokenPayload, allowed_groups: List[str]) -> bool:
        """Check if the user is authorized for the given groups"""
        if not allowed_groups:
            return True
        user_groups = set(token.groups)
        return any(group in user_groups for group in allowed_groups)


"""
The following is the singleton instance of the AuthService.
"""
_auth_service: Optional[AuthService] = None


def get_auth_service() -> AuthService:
    """Get the singleton AuthService instance"""
    global _auth_service
    if _auth_service is None:
        _auth_service = AuthService()
    return _auth_service


# Type alias for decorator return: either the original function's return type R, 
# or error tuples (Response, int) when authentication fails
RouteReturn = Union[R, Tuple[Response, int]]


def require_roles(allowed_groups: List[str]) -> Callable[[Callable[P, R]], Callable[P, RouteReturn]]:
    """
    Decorator factory to enforce presence of a valid token and required groups.
    
    The decorated function can return either:
    - The original return type R (from the wrapped function)
    - A tuple (Response, int) for error responses
    
    Args:
        allowed_groups: List of Cognito groups that are allowed to access the route
        
    Returns:
        Decorator function that validates authentication and authorization
        
    Example:
        @require_roles(['Admin', 'Agent'])
        def my_route():
            ...
    """
    def decorator(f: Callable[P, R]) -> Callable[P, RouteReturn]:
        @wraps(f)
        def decorated_function(*args: P.args, **kwargs: P.kwargs) -> RouteReturn:
            service: AuthService = get_auth_service()
            raw_token: Optional[str] = service.extract_token_from_alb()

            if not raw_token:
                return jsonify({'error': 'No authentication token'}), 401

            payload: Optional[TokenPayload] = service.decode_token(raw_token)
            if not payload:
                return jsonify({'error': 'Invalid token'}), 401

            if not service.is_authorized_for_groups(payload, allowed_groups):
                return jsonify({'error': 'Insufficient permissions'}), 403

            # Attach validated token data to request object
            request.claims = payload.to_dict()
            request.user_groups = payload.groups
            request.user_id = payload.user_id
            request.user_email = payload.email

            return f(*args, **kwargs)
        return decorated_function
    return decorator


def verify_cognito_token(f: Callable[P, R]) -> Callable[P, RouteReturn]:
    """
    Backward-compatible decorator that enforces Admin/Agent groups.
    
    Args:
        f: Route handler function
        
    Returns:
        Decorated function with authentication/authorization checks
    """
    return require_roles([UserGroup.ADMIN.value, UserGroup.AGENT.value])(f)


require_jwt = require_roles([UserGroup.ADMIN.value, UserGroup.AGENT.value])