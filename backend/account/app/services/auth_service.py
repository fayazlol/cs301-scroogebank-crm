import jwt
from jwt import PyJWKClient
from typing import Optional, List
from functools import lru_cache
from app.config.settings import get_settings
from app.models.enums import UserRole

class TokenPayload:
    """Decoded token payload"""
    def __init__(self, payload: dict):
        self.sub: str = payload.get('sub')
        self.email: str = payload.get('email')
        self.preferred_username: str = payload.get('preferred_username')
        self.groups: List[str] = payload.get('cognito:groups', [])
        self.token_use: str = payload.get('token_use')
    
    def has_role(self, role: UserRole) -> bool:
        """Check if user has specific role"""
        return role.value in self.groups
    
    def has_any_role(self, roles: List[UserRole]) -> bool:
        """Check if user has any of the specified roles"""
        return any(role.value in self.groups for role in roles)

class AuthService:
    """Authentication service - Singleton via dependency injection"""
    
    def __init__(self):
        self.settings = get_settings()
        self._jwks_client = None
    
    @property
    def jwks_client(self) -> PyJWKClient:
        """Lazy initialization of JWKS client"""
        if self._jwks_client is None:
            self._jwks_client = PyJWKClient(self.settings.jwks_url, cache_keys=True)
        return self._jwks_client
    
    def validate_jwt(self, token: str) -> Optional[TokenPayload]:
        """
        Validate JWT token from Cognito
        Returns TokenPayload if valid, None otherwise
        """
        try:
            # Get signing key from JWKS
            signing_key = self.jwks_client.get_signing_key_from_jwt(token)
            
            # Decode and verify token
            payload = jwt.decode(
                token,
                signing_key.key,
                algorithms=["RS256"],
                audience=self.settings.COGNITO_CLIENT_ID,
                issuer=self.settings.token_issuer,
                options={"verify_exp": True}
            )
            
            return TokenPayload(payload)
            
        except jwt.ExpiredSignatureError:
            print("Token has expired")
            return None
        except jwt.InvalidTokenError as e:
            print(f"Invalid token: {e}")
            return None
        except Exception as e:
            print(f"Token validation error: {e}")
            return None
    
    def validate_role(self, token_payload: TokenPayload, required_roles: List[UserRole]) -> bool:
        """
        Validate if user has required role
        Returns True if user has any of the required roles
        """
        return token_payload.has_any_role(required_roles)

@lru_cache()
def get_auth_service() -> AuthService:
    """Get singleton instance of auth service"""
    return AuthService()