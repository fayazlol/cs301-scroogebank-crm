from flask import Blueprint, request, jsonify, g
from app.services.auth_service import get_auth_service
from app.api.decorators import require_auth

health_bp = Blueprint('health', __name__)

@health_bp.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'service': 'clients'
    }), 200

@health_bp.route('/auth/validate-jwt', methods=['POST'])
def validate_jwt():
    """Validate JWT token"""
    auth_header = request.headers.get('Authorization')
    
    # Also check ALB header
    if not auth_header:
        alb_token = request.headers.get('X-Amzn-Oidc-Data')
        if alb_token:
            token = alb_token
        else:
            return jsonify({
                'valid': False,
                'message': 'Missing or invalid Authorization header'
            }), 400
    else:
        if not auth_header.startswith('Bearer '):
            return jsonify({
                'valid': False,
                'message': 'Invalid Authorization header format'
            }), 400
        token = auth_header[7:]
    
    auth_service = get_auth_service()
    token_payload = auth_service.validate_jwt(token)
    
    if not token_payload:
        return jsonify({
            'valid': False,
            'message': 'Invalid or expired token'
        }), 200
    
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
    
    auth_service = get_auth_service()
    has_role = auth_service.validate_role(g.current_user, [role])
    
    return jsonify({
        'valid': has_role,
        'user': {
            'preferred_username': g.current_user.preferred_username,
            'groups': g.current_user.groups
        },
        'required_role': required_role
    }), 200

