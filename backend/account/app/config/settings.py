# app/config/settings.py
import os
from functools import lru_cache
from typing import Optional

class Settings:
    
    # Cognito Configuration - Not used by account service (ALB handles auth)
    # Kept for compatibility with auth_service.py if needed
    COGNITO_REGION: str = os.getenv('COGNITO_REGION', 'ap-southeast-1')
    COGNITO_USER_POOL_ID: str = os.getenv('COGNITO_USER_POOL_ID', '')
    COGNITO_CLIENT_ID: str = os.getenv('COGNITO_CLIENT_ID', '')
    
    # Database Configuration - Values from ECS environment
    DB_HOST: str = os.getenv('DB_HOST')  # From ECS env
    DB_PORT: int = int(os.getenv('DB_PORT', 5432))  # From ECS env
    DB_NAME: str = os.getenv('DB_NAME', 'userservicedb')  # From ECS env
    DB_USER: str = os.getenv('DB_USER', 'postgres')  # From ECS env
    DB_PASSWORD: Optional[str] = os.getenv('DB_PASSWORD')  # ECS fetches from Secrets Manager via valueFrom
    DB_ENGINE: str = os.getenv('DB_ENGINE', 'postgresql')
    
    # AWS Configuration
    AWS_REGION: str = os.getenv('AWS_REGION', 'ap-southeast-1')
    USE_IAM_AUTH: bool = os.getenv('USE_IAM_AUTH', 'False').lower() == 'true'
    DB_SECRET_ARN: Optional[str] = os.getenv('DB_SECRET_ARN')  # Not used - ECS handles secret fetch
    
    # Redis Configuration - From ECS environment
    REDIS_HOST: str = os.getenv('REDIS_HOST', 'scrooge-crm-user-redis-dev.zbyxus.0001.apse1.cache.amazonaws.com')
    REDIS_PORT: int = int(os.getenv('REDIS_PORT', 6379))
    
    # CORS Configuration
    CORS_ORIGINS: str = os.getenv('CORS_ORIGINS', 'https://crm.itsag1t3.com')
    
    APP_NAME: str = "Accounts Service"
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
            return f"{driver}://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
        else:
            # IAM auth - password injected at connection time
            return f"{driver}://{self.DB_USER}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
    
    @property
    def jwks_url(self) -> str:
        return f"https://cognito-idp.{self.COGNITO_REGION}.amazonaws.com/{self.COGNITO_USER_POOL_ID}/.well-known/jwks.json"
    
    @property
    def token_issuer(self) -> str:
        return f"https://cognito-idp.{self.COGNITO_REGION}.amazonaws.com/{self.COGNITO_USER_POOL_ID}"

@lru_cache()
def get_settings() -> Settings:
    return Settings()