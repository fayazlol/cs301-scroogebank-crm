##frontend int test

from flask import Flask, redirect, url_for, session, render_template_string, request, jsonify
from flask_cors import CORS
from authlib.integrations.flask_client import OAuth
from auth_config import AuthConfig
from model import User
import logging
import os
from typing import Optional
from urllib.parse import quote, quote_plus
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
# set cookie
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
    past_date = 'Thu, 01 Jan 1970 00:00:00 GMT'
    
    for i in range(10):
        cookie_name = f'AWSELBAuthSessionCookie-{i}'
        
        # Try clearing with domain 
        if COOKIE_DOMAIN:
            cookie_header = f'{cookie_name}=; Expires={past_date}; Max-Age=0; Path=/; Domain={COOKIE_DOMAIN}; Secure; HttpOnly'
            response.headers.add('Set-Cookie', cookie_header)
            # Also try with dot-prefixed domain
            cookie_header_dot = f'{cookie_name}=; Expires={past_date}; Max-Age=0; Path=/; Domain=.{COOKIE_DOMAIN}; Secure; HttpOnly'
            response.headers.add('Set-Cookie', cookie_header_dot)        
        # Also try without domain 
        cookie_header_no_domain = f'{cookie_name}=; Expires={past_date}; Max-Age=0; Path=/; Secure; HttpOnly'
        response.headers.add('Set-Cookie', cookie_header_no_domain)


##routes
@app.route('/login')
def login():
    try:
        session.clear()
        
        # Debug: Log the original request
        print("=" * 80)
        print("LOGIN ROUTE - DEBUG START")
        print(f"LOGIN ROUTE - Original request URL: {request.url}")
        print(f"LOGIN ROUTE - Request path: {request.path}")
        print(f"LOGIN ROUTE - Request full_path: {request.full_path}")
        print(f"LOGIN ROUTE - Request referrer: {request.referrer}")
        print(f"LOGIN ROUTE - Request headers: {dict(request.headers)}")
        logger.info(f"LOGIN ROUTE - Original request URL: {request.url}")
        logger.info(f"LOGIN ROUTE - Request path: {request.path}")
        logger.info(f"LOGIN ROUTE - Request full_path: {request.full_path}")
        logger.info(f"LOGIN ROUTE - Request referrer: {request.referrer}")
        logger.info(f"LOGIN ROUTE - Request headers: {dict(request.headers)}")
        print(f"DEBUG LOGIN - URL: {request.url}, Path: {request.path}, Referrer: {request.referrer}")
        
        redirect_uri = AuthConfig.REDIRECT_URI
        logger.info(f"LOGIN ROUTE - Using redirect_uri: {redirect_uri}")
        response = oauth.oidc.authorize_redirect(
            redirect_uri,
            prompt='login'  
        )
        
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
        # Debug: Log the original request
        print("=" * 80)
        print("AUTHORIZE ROUTE - DEBUG START")
        print(f"AUTHORIZE ROUTE - Original request URL: {request.url}")
        print(f"AUTHORIZE ROUTE - Request path: {request.path}")
        print(f"AUTHORIZE ROUTE - Request referrer: {request.referrer}")
        print(f"AUTHORIZE ROUTE - Request headers: {dict(request.headers)}")
        logger.info(f"AUTHORIZE ROUTE - Original request URL: {request.url}")
        logger.info(f"AUTHORIZE ROUTE - Request path: {request.path}")
        logger.info(f"AUTHORIZE ROUTE - Request referrer: {request.referrer}")
        logger.info(f"AUTHORIZE ROUTE - Request headers: {dict(request.headers)}")
        print("authorize debug")
        print(f"Request URL: {request.url}")
        print(f"Request path: {request.path}")
        print(f"Request referrer: {request.referrer}")
        print(f"Request args: {request.args}")
        print(f"Request form: {request.form}")
        token = oauth.oidc.authorize_access_token()
        # remove once all set
        try:
            token_keys = list(token.keys()) if token else None
        except Exception:
            token_keys = None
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
        session.clear()      
        
        cognito_logout_url = (
            f"{AuthConfig.COGNITO_BASE_URL}/logout?"
            f"client_id={AuthConfig.COGNITO_CLIENT_ID}&"
            f"redirect_uri={AuthConfig.LOGOUT_URI}&"
            f"response_type=code&"
            f"scope=openid+profile"
        )     
        # Create redirect response
        response = redirect(cognito_logout_url)
        clear_auth_cookies(response)
        response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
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

# Catch-all route to see ALL unmatched requests (for debugging)
@app.route('/<path:any_path>')
def catch_all(any_path):
    """Catch-all route to see all unmatched paths - TEMPORARY FOR DEBUGGING"""
    print("=" * 80)
    print("CATCH-ALL ROUTE - UNMATCHED PATH DETECTED")
    print(f"CATCH-ALL - Path: /{any_path}")
    print(f"CATCH-ALL - Request URL: {request.url}")
    print(f"CATCH-ALL - Request path: {request.path}")
    print(f"CATCH-ALL - Request full_path: {request.full_path}")
    print(f"CATCH-ALL - Request referrer: {request.referrer}")
    print(f"CATCH-ALL - Request method: {request.method}")
    print(f"CATCH-ALL - Request headers: {dict(request.headers)}")
    print(f"CATCH-ALL - Request args: {dict(request.args)}")
    logger.error(f"CATCH-ALL - Unmatched path: /{any_path}, URL: {request.url}")
    return jsonify({
        'error': 'Path not found',
        'path': f'/{any_path}',
        'url': request.url,
        'referrer': request.referrer
    }), 404

if __name__ == '__main__':
    print("Starting User Authentication Service...")
    print(f"Cognito User Pool: {AuthConfig.COGNITO_USER_POOL_ID}")
    print(f"Cognito Client ID: {AuthConfig.COGNITO_CLIENT_ID}")
    app.run(host='0.0.0.0', port=5234, debug=True)