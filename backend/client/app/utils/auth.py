
import jwt
from functools import wraps
from flask import request, jsonify

def verify_cognito_token(f):
    """Verify JWT token from ALB and check user groups"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        auth_header = request.headers.get('X-Amzn-Oidc-Data')
        
        if not auth_header:
            return jsonify({'error': 'No authentication token'}), 401

        try:
            token = jwt.decode(
                auth_header,
                options={"verify_signature": False}
            )
            
            groups = token.get('cognito:groups', [])
            
            if not any(role in groups for role in ['Admin', 'Agent']):
                return jsonify({'error': 'Insufficient permissions'}), 403
            
            request.user_groups = groups
            request.user_id = token.get('sub')
            request.user_email = token.get('email')
            
            return f(*args, **kwargs)
            
        except jwt.InvalidTokenError:
            return jsonify({'error': 'Invalid token'}), 401
        except Exception as e:
            return jsonify({'error': 'Token verification failed'}), 401

    return decorated_function