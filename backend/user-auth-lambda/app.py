##frontend int test

from flask import Flask, redirect, url_for, session, render_template_string, request, jsonify
from flask_cors import CORS
from authlib.integrations.flask_client import OAuth
from auth_config import AuthConfig
from model import User
import logging
import os
from typing import Optional


app = Flask(__name__)
app.secret_key = AuthConfig.SECRET_KEY
CORS(app, origins=['https://crm.itsag1t3.com'], supports_credentials=True)

oauth = OAuth(app)
oauth.register(**AuthConfig.get_oauth_config())
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

COOKIE_SECURE = os.getenv('AUTH_COOKIE_SECURE', 'false').lower() == 'true'
COOKIE_DOMAIN: Optional[str] = os.getenv('AUTH_COOKIE_DOMAIN')
COOKIE_SAMESITE = os.getenv('AUTH_COOKIE_SAMESITE', 'Lax')
REFRESH_TOKEN_MAX_AGE = int(os.getenv('AUTH_REFRESH_TOKEN_MAX_AGE', 60 * 60 * 24 * 30))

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


def set_auth_cookies(response, token: dict):
    access_token = token.get('access_token')
    id_token = token.get('id_token')
    refresh_token = token.get('refresh_token')
    expires_in = token.get('expires_in')
    expires_at = token.get('expires_at')
    # userinfo may be present inside the token payload
    userinfo = token.get('userinfo') or {}

    if access_token:
        set_cookie(response, 'cognito_access_token', access_token, expires_in)
        set_cookie(response, 'cognito_access_token_client', access_token, expires_in, http_only=True)

    if id_token:
        set_cookie(response, 'cognito_id_token', id_token, expires_in)

    if refresh_token:
        set_cookie(response, 'cognito_refresh_token', refresh_token, REFRESH_TOKEN_MAX_AGE)

    if expires_at:
        set_cookie(response, 'cognito_access_expires_at', str(expires_at), expires_in, http_only=False)

    # set convenient user info cookies for username, role(s) and email
    # keep these non-HttpOnly so they can be read by client-side code or by edge/proxy functions
    # username
    username = userinfo.get('cognito:username') or userinfo.get('username')
    if username:
        set_cookie(response, 'username', username, expires_in, http_only=False)

    # roles/groups - store as a comma-separated string if present
    groups = userinfo.get('cognito:groups') or userinfo.get('cognito:roles')
    if groups:
        if isinstance(groups, (list, tuple)):
            role_value = ','.join(groups)
        else:
            role_value = str(groups)
        set_cookie(response, 'role', role_value, expires_in, http_only=False)

    # email
    email = userinfo.get('email')
    if email:
        set_cookie(response, 'email', email, expires_in, http_only=False)


def clear_auth_cookies(response):
    cookie_kwargs = {'path': '/'}
    if COOKIE_DOMAIN:
        cookie_kwargs['domain'] = COOKIE_DOMAIN

    for name in [
        'cognito_access_token',
        'cognito_access_token_client',
        'cognito_id_token',
        'cognito_refresh_token',
        'cognito_access_expires_at',
        # also clear the user info cookies we set
        'username',
        'role',
        'email',
    ]:
        response.delete_cookie(name, **cookie_kwargs)


        
@app.route('/')
##Not in use anymore, used for initial testing before frontend integration
def index():
    """Home page with login/logout links"""
    try:
        user_data = session.get('user')
        user = User.from_session(user_data) if user_data else None
        
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>User Authentication</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 40px; }}
                .container {{ max-width: 600px; margin: 0 auto; }}
                .user-info {{ background: #f0f0f0; padding: 20px; border-radius: 5px; margin: 20px 0; }}
                .btn {{ display: inline-block; padding: 10px 20px; background: #007bff; color: white; text-decoration: none; border-radius: 5px; }}
                .btn:hover {{ background: #0056b3; }}
                .logout-btn {{ background: #dc3545; }}
                .logout-btn:hover {{ background: #c82333; }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1>User Authentication Service</h1>
                {"<div class='user-info'><h2>Welcome, " + (user.given_name or user.email) + "!</h2><p><strong>Email:</strong> " + user.email + "</p><p><strong>Full Name:</strong> " + (user.given_name or '') + " " + (user.family_name or '') + "</p><p><strong>Preferred Username:</strong> " + (user.preferred_username or 'Not set') + "</p><p><strong>Group:</strong> " + (user.group or 'Not assigned') + "</p><p><strong>User ID:</strong> " + user.sub + "</p><a href='/logout' class='btn logout-btn'>Logout</a></div>" if user
                else "<div class='user-info'><h2>Welcome!</h2><p>Please log in to access your account.</p><a href='/login' class='btn'>Login with Cognito</a></div>"}
            </div>
        </body>
        </html>
        """
        return html
    except Exception as e:
        logger.error(f"Error in index route: {str(e)}")
        return f"Error: {str(e)}", 500





##routes
@app.route('/login')
def login():
    try:
        session.clear()        
        redirect_uri = AuthConfig.REDIRECT_URI
        return oauth.oidc.authorize_redirect(redirect_uri)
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
        
        if user.role == 'admin':
            redirect_url = 'https://crm.itsag1t3.com/'
        elif user.role == 'agent':
            redirect_url = 'https://crm.itsag1t3.com/'
        else:
            redirect_url = 'https://crm.itsag1t3.com/'

        response = redirect(redirect_url)
        set_auth_cookies(response, token)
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
        logger.info("User logged out successfully")
    
        cognito_logout_url = (
            f"{AuthConfig.COGNITO_BASE_URL}/logout?"
            f"client_id={AuthConfig.COGNITO_CLIENT_ID}&"
            f"logout_uri={AuthConfig.LOGOUT_URI}"
        )
        response = redirect(cognito_logout_url)
        clear_auth_cookies(response)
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