# app/config/settings.py
import os
from functools import lru_cache
from typing import Optional
from urllib.parse import quote_plus


class Settings:
    """Application settings for Client Service"""
    
    COGNITO_REGION: Optional[str] = os.getenv('COGNITO_REGION')
    COGNITO_USER_POOL_ID: Optional[str] = os.getenv('COGNITO_USER_POOL_ID')
    COGNITO_CLIENT_ID: Optional[str] = os.getenv('COGNITO_CLIENT_ID')
    
    DB_HOST: Optional[str] = os.getenv('DB_HOST')
    DB_PORT: int = int(os.getenv('DB_PORT', '5432'))
    DB_NAME: Optional[str] = os.getenv('DB_NAME')
    DB_USER: Optional[str] = os.getenv('DB_USER')
    DB_PASSWORD: Optional[str] = os.getenv('DB_PASSWORD')
    
    APP_NAME: str = "Client Service"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = os.getenv('DEBUG', 'False').lower() == 'true'
    
    @property
    def database_url(self) -> str:
        """
        Get PostgreSQL database connection URL.
        Format: postgresql+psycopg2://user:password@host:port/dbname
        """
        if not all([self.DB_HOST, self.DB_NAME, self.DB_USER, self.DB_PASSWORD]):
            raise ValueError("Database configuration is incomplete. Ensure DB_HOST, DB_NAME, DB_USER, and DB_PASSWORD are set")
        
        # URL encode password to handle special characters
        encoded_password = quote_plus(self.DB_PASSWORD)
        
        return f"postgresql+psycopg2://{self.DB_USER}:{encoded_password}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
    
    @property
    def jwks_url(self) -> str:
        """Get JWKS URL for Cognito token verification"""
        if not self.COGNITO_REGION or not self.COGNITO_USER_POOL_ID:
            raise ValueError("COGNITO_REGION and COGNITO_USER_POOL_ID must be set")
        return f"https://cognito-idp.{self.COGNITO_REGION}.amazonaws.com/{self.COGNITO_USER_POOL_ID}/.well-known/jwks.json"
    
    @property
    def token_issuer(self) -> str:
        """Get Cognito token issuer URL"""
        if not self.COGNITO_REGION or not self.COGNITO_USER_POOL_ID:
            raise ValueError("COGNITO_REGION and COGNITO_USER_POOL_ID must be set")
        return f"https://cognito-idp.{self.COGNITO_REGION}.amazonaws.com/{self.COGNITO_USER_POOL_ID}"


@lru_cache()
def get_settings() -> Settings:
    """Get singleton instance of settings"""
    return Settings()

