# app/config/settings.py
import os
from functools import lru_cache

class Settings:
    
    COGNITO_REGION: str = os.getenv('COGNITO_REGION')
    COGNITO_USER_POOL_ID: str = os.getenv('COGNITO_USER_POOL_ID')
    COGNITO_CLIENT_ID: str = os.getenv('COGNITO_CLIENT_ID')
    
    DB_HOST: str = os.getenv('DB_HOST')
    DB_PORT: int = int(os.getenv('DB_PORT', 3306))
    DB_NAME: str = os.getenv('DB_NAME', 'banking')
    DB_USER: str = os.getenv('DB_USER')
    DB_PASSWORD: str = os.getenv('DB_PASSWORD')
    
    APP_NAME: str = "Accounts Service"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = os.getenv('DEBUG', 'False').lower() == 'true'
    
    @property
    def database_url(self) -> str:
        return f"mysql+pymysql://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
    
    @property
    def jwks_url(self) -> str:
        return f"https://cognito-idp.{self.COGNITO_REGION}.amazonaws.com/{self.COGNITO_USER_POOL_ID}/.well-known/jwks.json"
    
    @property
    def token_issuer(self) -> str:
        return f"https://cognito-idp.{self.COGNITO_REGION}.amazonaws.com/{self.COGNITO_USER_POOL_ID}"

@lru_cache()
def get_settings() -> Settings:
    return Settings()