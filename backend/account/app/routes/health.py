from flask import Blueprint, request, jsonify
from app.services.auth_service import get_auth_service
from app.api.decorators import require_auth

health_bp = Blueprint('health', __name__)

@health_bp.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'service': 'accounts'
    }), 200

@health_bp.route('/debug/headers', methods=['GET'])
def debug_headers():
    """Debug endpoint to show all request headers (REMOVE IN PRODUCTION!)"""
    headers = dict(request.headers)
    alb_headers = {
        k: v for k, v in headers.items() 
        if k.lower().startswith('x-amzn-oidc') or k.lower() in ['authorization', 'cookie']
    }
    return jsonify({
        'alb_auth_headers': alb_headers,
        'all_headers': headers
    }), 200

@health_bp.route('/auth/validate-jwt', methods=['POST'])
@require_auth
def validate_jwt():
    """Validate JWT token using the standard auth decorator.
    """
    from flask import g

    token_payload = g.current_user

    return jsonify({
        'valid': True,
        'user': {
            'sub': token_payload.sub,
            'email': token_payload.email,
            'preferred_username': token_payload.preferred_username,
            'groups': token_payload.groups
        }
    }), 200

@health_bp.route('/auth/validate-role', methods=['POST'])
@require_auth
def validate_role():
    """Validate if user has required role"""
    from flask import g
    from app.models.enums import UserRole
    
    data = request.json
    required_role = data.get('required_role')
    
    if not required_role:
        return jsonify({
            'valid': False,
            'message': 'required_role is required'
        }), 400
    
    try:
        role = UserRole(required_role)
    except ValueError:
        return jsonify({
            'valid': False,
            'message': f'Invalid role: {required_role}'
        }), 400
    
    # Use TokenPayload helper directly (AuthService.validate_role removed)
    has_role = g.current_user.has_any_role([role])
    
    return jsonify({
        'valid': has_role,
        'user': {
            'preferred_username': g.current_user.preferred_username,
            'groups': g.current_user.groups
        },
        'required_role': required_role
    }), 200