##frontend int test

from flask import Flask, redirect, url_for, session, render_template_string, request, jsonify
from flask_cors import CORS
from authlib.integrations.flask_client import OAuth
from auth_config import AuthConfig
from model import User
import logging
import os
from typing import Optional
import requests


app = Flask(__name__)
app.secret_key = AuthConfig.SECRET_KEY
CORS(app, origins=['https://crm.itsag1t3.com'], supports_credentials=True)

oauth = OAuth(app)
oauth.register(**AuthConfig.get_oauth_config())
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

COOKIE_SECURE = True  
COOKIE_DOMAIN = 'crm.itsag1t3.com'  
COOKIE_SAMESITE = 'None'  
REFRESH_TOKEN_MAX_AGE = 60 * 60 * 24 * 30 

# Ensure Flask session cookie settings follow the same policy as our auth cookies
app.config['SESSION_COOKIE_SECURE'] = COOKIE_SECURE
app.config['SESSION_COOKIE_DOMAIN'] = COOKIE_DOMAIN
app.config['SESSION_COOKIE_SAMESITE'] = COOKIE_SAMESITE
app.config['SESSION_COOKIE_HTTPONLY'] = True

def set_cookie(response, name: str, value: str, max_age: Optional[int], http_only: bool = True):
    cookie_kwargs = {
        'secure': COOKIE_SECURE,
        'httponly': http_only,
        'samesite': COOKIE_SAMESITE,
        'path': '/',
    }
    if COOKIE_DOMAIN:
        cookie_kwargs['domain'] = COOKIE_DOMAIN
    if max_age is not None:
        cookie_kwargs['max_age'] = int(max_age)
    response.set_cookie(name, value, **cookie_kwargs)



def clear_auth_cookies(response):
    # Clear ALL ALB session cookies (they start with AWSELBAuthSessionCookie)
    # ALB can create multiple session cookies numbered 0-9
    # Set both Expires to past date and Max-Age to 0 for maximum compatibility
    past_date = 'Thu, 01 Jan 1970 00:00:00 GMT'
    
    for i in range(10):
        cookie_name = f'AWSELBAuthSessionCookie-{i}'
        
        # Try clearing with domain (if set)
        if COOKIE_DOMAIN:
            cookie_header = f'{cookie_name}=; Expires={past_date}; Max-Age=0; Path=/; Domain={COOKIE_DOMAIN}; Secure; HttpOnly'
            response.headers.add('Set-Cookie', cookie_header)
            # Also try with dot-prefixed domain (subdomain support)
            cookie_header_dot = f'{cookie_name}=; Expires={past_date}; Max-Age=0; Path=/; Domain=.{COOKIE_DOMAIN}; Secure; HttpOnly'
            response.headers.add('Set-Cookie', cookie_header_dot)
        
        # Also try without domain (for exact host match)
        cookie_header_no_domain = f'{cookie_name}=; Expires={past_date}; Max-Age=0; Path=/; Secure; HttpOnly'
        response.headers.add('Set-Cookie', cookie_header_no_domain)


##routes
@app.route('/login')
def login():
    try:
        # Clear any existing session
        session.clear()
        
        redirect_uri = AuthConfig.REDIRECT_URI
        
        # Force re-authentication by adding prompt=login
        # This prevents Cognito from using cached sessions and ensures fresh tokens
        response = oauth.oidc.authorize_redirect(
            redirect_uri,
            prompt='login'  # Force user to re-authenticate every time
        )
        
        # Add cache-control headers to prevent caching of the login redirect
        response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
        response.headers['Pragma'] = 'no-cache'
        response.headers['Expires'] = '0'
        
        return response
    except Exception as e:
        logger.error(f"Error in login route: {str(e)}")
        return f"Login Error: {str(e)}", 500

@app.route('/authorize')
def authorize():
    try:
        print("authorize debug")
        print(f"Request args: {request.args}")
        print(f"Request form: {request.form}")
        token = oauth.oidc.authorize_access_token()
        # Do NOT log tokens themselves in production. Log safe diagnostics (keys/presence) to troubleshoot.
        try:
            token_keys = list(token.keys()) if token else None
        except Exception:
            token_keys = None
        # Print diagnostics so they appear immediately in stdout / CloudWatch for
        # quick debugging during deployment tests. These are temporary.
        print(f"authorize: token keys={token_keys}")
        print(
            f"authorize: has_access_token={bool(token.get('access_token')) if token else False} "
            f"has_id_token={bool(token.get('id_token')) if token else False} "
            f"has_refresh_token={bool(token.get('refresh_token')) if token else False}"
        )
        print(f"Token received: {token}")   
        userinfo = token.get('userinfo', {})
        print(f"Userinfo: {userinfo}")
        user = User.from_cognito_userinfo(userinfo)
        print(f"User created: {user.to_dict()}")
        
        # session['user'] = user.to_dict()

        # Temporary fix to add 'group' key for frontend compatibility (frontend expects 'group' key)
        user_dict = user.to_dict()
        user_dict['group'] = user.role  # Add this line
        session['user'] = user_dict
        
        logger.info(f"User authenticated successfully: {user.email}")
        
        redirect_url = 'https://crm.itsag1t3.com/'

        response = redirect(redirect_url)
        print(f"About to set auth cookies, token has access_token: {bool(token.get('access_token'))}")
        response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
        response.headers['Pragma'] = 'no-cache'
        response.headers['Expires'] = '0'
        return response

    except Exception as e:
        logger.error(f"Error in authorize route: {str(e)}")
        import traceback
        traceback.print_exc()
        return f"Authorization Error: {str(e)}<br><br>Debug info:<br>Request args: {request.args}<br>Request form: {request.form}", 500

@app.route('/logout')
def logout():
    try:
        # Clear server-side session first
        session.clear()      
        logger.info("User logged out successfully")
        
        # Add a timestamp to the logout_uri to force a fresh redirect
        # This prevents browser caching and ensures ALB creates a new session
        import time
        import urllib.parse
        timestamp = int(time.time())
        logout_uri_with_param = f"{AuthConfig.LOGOUT_URI}?t={timestamp}"
        
        # Build the Cognito logout URL
        cognito_logout_url = (
            f"{AuthConfig.COGNITO_BASE_URL}/logout?"
            f"client_id={AuthConfig.COGNITO_CLIENT_ID}&"
            f"logout_uri={urllib.parse.quote(logout_uri_with_param, safe='')}"
        )
        
        logger.info(f"Redirecting to: {cognito_logout_url}")
        
        # Create redirect response
        response = redirect(cognito_logout_url)
        
        # Clear all auth cookies
        clear_auth_cookies(response)
        
        # Add cache-control headers to prevent caching
        response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate, private'
        response.headers['Pragma'] = 'no-cache'
        response.headers['Expires'] = '0'
        
        return response
    except Exception as e:
        logger.error(f"Error in logout route: {str(e)}")
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/health')
def health_check():
    return {'status': 'healthy', 'service': 'user-auth'}

@app.route('/api/auth/status')
def auth_status():
    user_data = session.get('user')
    if user_data:
        return jsonify({
            'authenticated': True,
            'user': user_data
        }), 200
    else:
        return jsonify({
            'authenticated': False,
            'user': None
        }), 400

if __name__ == '__main__':
    print("Starting User Authentication Service...")
    print(f"Cognito User Pool: {AuthConfig.COGNITO_USER_POOL_ID}")
    print(f"Cognito Client ID: {AuthConfig.COGNITO_CLIENT_ID}")
    app.run(host='0.0.0.0', port=5234, debug=True)