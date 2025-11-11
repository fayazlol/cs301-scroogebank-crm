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
    DB_USER: Optional[str] = os.getenv('DB_USER', 'postgres')
    DB_PASSWORD: Optional[str] = os.getenv('DB_PASSWORD')
    DB_ENGINE: str = os.getenv('DB_ENGINE', 'postgresql')
    
    # AWS Configuration
    AWS_REGION: str = os.getenv('AWS_REGION', 'ap-southeast-1')
    USE_IAM_AUTH: bool = os.getenv('USE_IAM_AUTH', 'False').lower() == 'true'
    DB_SECRET_ARN: Optional[str] = os.getenv('DB_SECRET_ARN')
    
    # Redis Cache Configuration
    REDIS_HOST: Optional[str] = os.getenv('REDIS_HOST')
    REDIS_PORT: int = int(os.getenv('REDIS_PORT', '6379'))
    
    APP_NAME: str = "Client Service"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = os.getenv('DEBUG', 'False').lower() == 'true'
    
    @property
    def database_url(self) -> str:
        """
        Construct database URL. Password will be fetched dynamically for IAM auth.
        For Secrets Manager, password is fetched at connection time.
        """
        # Choose driver based on engine
        if self.DB_ENGINE == 'postgresql':
            driver = 'postgresql+psycopg2'
        else:
            driver = 'mysql+pymysql'
        
        if self.DB_PASSWORD:
            # URL encode password to handle special characters
            encoded_password = quote_plus(self.DB_PASSWORD)
            return f"{driver}://{self.DB_USER}:{encoded_password}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
        else:
            # IAM auth - password injected at connection time
            return f"{driver}://{self.DB_USER}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
    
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

