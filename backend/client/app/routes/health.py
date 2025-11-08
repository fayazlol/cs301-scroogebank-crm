from flask import Blueprint, request, jsonify, g
from app.api.decorators import require_auth, decode_alb_header, extract_alb_token, TokenPayload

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
    # Try to extract token from ALB headers first
    token, error, status_code = extract_alb_token()
    
    # If no ALB token, check Authorization header
    if not token:
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({
                'valid': False,
                'message': 'Missing or invalid Authorization header'
            }), 400
        token = auth_header[7:]
    
    # Decode the token
    decoded = decode_alb_header(token)
    
    if not decoded:
        return jsonify({
            'valid': False,
            'message': 'Invalid or expired token'
        }), 200
    
    # Create TokenPayload from decoded token
    token_payload = TokenPayload(decoded)
    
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
    
    # Use TokenPayload's has_role method (already set by require_auth decorator)
    has_role = g.current_user.has_role(role)
    
    return jsonify({
        'valid': has_role,
        'user': {
            'preferred_username': g.current_user.preferred_username,
            'groups': g.current_user.groups
        },
        'required_role': required_role
    }), 200

