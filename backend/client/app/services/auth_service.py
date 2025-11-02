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
                options={"verify_exp": True, "verify_aud": False}
            )

            aud_claim = payload.get('aud')
            client_id_claim = payload.get('client_id')

            if aud_claim and aud_claim != self.settings.COGNITO_CLIENT_ID:
                print("Token audience does not match configured client id")
                return None

            if not aud_claim and client_id_claim and client_id_claim != self.settings.COGNITO_CLIENT_ID:
                print("Token client_id does not match configured client id")
                return None
            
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