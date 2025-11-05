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

# Set cookie attributes directly in the code
COOKIE_SECURE = True  # Ensure HTTPS is used
COOKIE_DOMAIN = 'crm.itsag1t3.com'  # Must match CloudFront domain
COOKIE_SAMESITE = 'None'  # Required for cross-site cookies through CloudFront
REFRESH_TOKEN_MAX_AGE = 60 * 60 * 24 * 30  # 30 days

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


def set_auth_cookies(response, token: dict):
    access_token = token.get('access_token')
    id_token = token.get('id_token')
    refresh_token = token.get('refresh_token')
    expires_in = token.get('expires_in')
    expires_at = token.get('expires_at')
    # userinfo may be present inside the token payload
    # userinfo = token.get('userinfo') or {}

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
    # username = userinfo.get('cognito:username') or userinfo.get('username')
    # if username:
    #     set_cookie(response, 'username', username, expires_in, http_only=False)

    # # roles/groups - store as a comma-separated string if present
    # groups = userinfo.get('cognito:groups') or userinfo.get('cognito:roles')
    # if groups:
    #     if isinstance(groups, (list, tuple)):
    #         role_value = ','.join(groups)
    #     else:
    #         role_value = str(groups)
    #     set_cookie(response, 'role', role_value, expires_in, http_only=False)

    # # email
    # email = userinfo.get('email')
    # if email:
    #     set_cookie(response, 'email', email, expires_in, http_only=False)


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
        # 'username',
        # 'role',
        # 'email',
    ]:
        response.delete_cookie(name, **cookie_kwargs)
    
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
        
        if user.role == 'admin':
            redirect_url = 'https://crm.itsag1t3.com/'
        elif user.role == 'agent':
            redirect_url = 'https://crm.itsag1t3.com/'
        else:
            redirect_url = 'https://crm.itsag1t3.com/'

        response = redirect(redirect_url)
        print(f"About to set auth cookies, token has access_token: {bool(token.get('access_token'))}")
        set_auth_cookies(response, token)
        response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
        response.headers['Pragma'] = 'no-cache'
        response.headers['Expires'] = '0'

        # Diagnostic: print masked Set-Cookie headers that will be sent to the client.
        # We redact cookie values but show cookie names, value lengths and attributes
        # so we can confirm which cookies were attached to the response without
        # exposing the full token strings in logs.
        try:
            sc_list = []
            for k, v in response.headers:
                if k.lower() == 'set-cookie':
                    sc_list.append(v)
        except Exception:
            sc_list = []

        masked = []
        for hdr in sc_list:
            parts = hdr.split(';', 1)
            nv = parts[0] if parts else hdr
            if '=' in nv:
                name, val = nv.split('=', 1)
                masked_val = f"<REDACTED len={len(val)}>"
                attrs = (';' + parts[1]) if len(parts) > 1 else ''
                masked.append(f"{name}={masked_val}{attrs}")
            else:
                masked.append(hdr)

        print("Set-Cookie headers (masked):")
        if masked:
            for m in masked:
                print(m)
        else:
            print("(no Set-Cookie headers found on response)")

        return response

    except Exception as e:
        logger.error(f"Error in authorize route: {str(e)}")
        import traceback
        traceback.print_exc()
        return f"Authorization Error: {str(e)}<br><br>Debug info:<br>Request args: {request.args}<br>Request form: {request.form}", 500

@app.route('/logout')
def logout():
    try:
        # Get tokens before clearing session (needed for revocation)
        access_token = request.cookies.get('cognito_access_token')
        
        # Clear server-side session first
        session.clear()      
        logger.info("User logged out successfully")
        
        # Revoke Cognito tokens if available
        # This ensures tokens can't be reused even if cached
        if access_token:
            try:
                # Call Cognito's revoke endpoint to invalidate the tokens
                revoke_url = f"{AuthConfig.COGNITO_BASE_URL}/oauth2/revoke"
                revoke_data = {
                    'token': access_token,
                    'client_id': AuthConfig.COGNITO_CLIENT_ID
                }
                # Add client_secret if your app client has one configured
                client_secret = os.getenv('COGNITO_CLIENT_SECRET')
                if client_secret:
                    revoke_data['client_secret'] = client_secret
                
                revoke_response = requests.post(revoke_url, data=revoke_data)
                if revoke_response.ok:
                    logger.info("Successfully revoked Cognito tokens")
                else:
                    logger.warning(f"Token revocation failed: {revoke_response.status_code}")
            except Exception as revoke_error:
                logger.error(f"Error revoking tokens: {str(revoke_error)}")
                # Continue with logout even if revocation fails
    
        # Build the Cognito logout URL
        cognito_logout_url = (
            f"{AuthConfig.COGNITO_BASE_URL}/logout?"
            f"client_id={AuthConfig.COGNITO_CLIENT_ID}&"
            f"logout_uri={AuthConfig.LOGOUT_URI}"
        )
        
        # Create redirect response
        response = redirect(cognito_logout_url)
        
        # Clear all auth cookies
        clear_auth_cookies(response)
        
        # Add cache-control headers to prevent caching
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

if __name__ == '__main__':
    print("Starting User Authentication Service...")
    print(f"Cognito User Pool: {AuthConfig.COGNITO_USER_POOL_ID}")
    print(f"Cognito Client ID: {AuthConfig.COGNITO_CLIENT_ID}")
    app.run(host='0.0.0.0', port=5234, debug=True)