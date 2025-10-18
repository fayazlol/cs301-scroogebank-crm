import os

class AuthConfig:
    """Configuration for OAuth authentication with Amazon Cognito"""
    
    # Cognito User Pool Configuration
    COGNITO_USER_POOL_ID = os.getenv('COGNITO_USER_POOL_ID')
    COGNITO_CLIENT_ID = os.getenv('COGNITO_CLIENT_ID')
    COGNITO_CLIENT_SECRET = os.getenv('COGNITO_CLIENT_SECRET')
    
    # OAuth Configuration
    AUTHORITY = f'https://cognito-idp.us-east-1.amazonaws.com/{COGNITO_USER_POOL_ID}'
    SERVER_METADATA_URL = f'{AUTHORITY}/.well-known/openid-configuration'
    
    # Scopes to request
    OAUTH_SCOPES = 'openid profile'
    
    # Redirect URLs
    REDIRECT_URI = os.getenv('OAUTH_REDIRECT_URI', 'http://localhost:5234/authorize')
    
    # Flask Configuration
    SECRET_KEY = os.getenv('FLASK_SECRET_KEY', os.urandom(24))
    
    @classmethod
    def get_oauth_config(cls):
        """Get OAuth configuration dictionary"""
        return {
            'name': 'oidc',
            'authority': cls.AUTHORITY,
            'client_id': cls.COGNITO_CLIENT_ID,
            'client_secret': cls.COGNITO_CLIENT_SECRET,
            'server_metadata_url': cls.SERVER_METADATA_URL,
            'client_kwargs': {'scope': cls.OAUTH_SCOPES}
        }
