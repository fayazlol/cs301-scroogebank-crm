import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class AuthConfig:
    """Configuration for OAuth authentication with Amazon Cognito"""
    
    # Cognito User Pool Configuration
    COGNITO_USER_POOL_ID = os.getenv('COGNITO_USER_POOL_ID')
    COGNITO_CLIENT_ID = os.getenv('COGNITO_CLIENT_ID')
    
    # OAuth Configuration
    COGNITO_BASE_URL = os.getenv('COGNITO_BASE_URL', 'https://scrooge-crm-dev-auth.auth.ap-southeast-1.amazoncognito.com')
    AUTHORITY = f'https://cognito-idp.ap-southeast-1.amazonaws.com/{COGNITO_USER_POOL_ID}'
    SERVER_METADATA_URL = f'https://cognito-idp.ap-southeast-1.amazonaws.com/{COGNITO_USER_POOL_ID}/.well-known/openid-configuration'
    
    # Scopes to request
    OAUTH_SCOPES = os.getenv('OAUTH_SCOPES', 'openid profile')
    
    # Redirect URLs 
    REDIRECT_URI = os.getenv('OAUTH_REDIRECT_URI', 'https://crm.itsag1t3.com/authorize')
    # After logout, redirect to Cognito login page directly to ensure fresh authentication
    # This ensures ALB creates new session cookies for each login
    LOGOUT_URI = os.getenv('OAUTH_LOGOUT_URI', 
        f'{COGNITO_BASE_URL}/login?'
        f'response_type=code&'
        f'client_id={COGNITO_CLIENT_ID}&'
        f'redirect_uri=https%3A%2F%2Fcrm.itsag1t3.com%2Fauthorize&'
        f'scope=openid+profile&'
        f'prompt=login'
    )  
    
    # Cognito Domain
    COGNITO_DOMAIN = COGNITO_BASE_URL
    
    SECRET_KEY = os.getenv('FLASK_SECRET_KEY')
    if not SECRET_KEY:
        raise ValueError("FLASK_SECRET_KEY environment variable must be set for Lambda deployment")
    
    @classmethod
    def get_oauth_config(cls):
        """Get OAuth configuration dictionary"""
        return {
            'name': 'oidc',
            'authority': cls.AUTHORITY,
            'client_id': cls.COGNITO_CLIENT_ID,
            'client_secret': os.getenv('COGNITO_CLIENT_SECRET'),
            'server_metadata_url': cls.SERVER_METADATA_URL,
            'client_kwargs': {
                'scope': cls.OAUTH_SCOPES,
                'response_type': 'code',
                'redirect_uri': cls.REDIRECT_URI
            }
        }
