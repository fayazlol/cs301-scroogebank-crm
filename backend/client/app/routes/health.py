from flask import Blueprint, request, jsonify, g, session
from app.api.decorators import require_auth, TokenPayload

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
    """Validate Flask session from request"""
    user_data = session.get('user')
    
    if not user_data:
        return jsonify({
            'valid': False,
            'message': 'No session found'
        }), 401
    
    # Create TokenPayload from session data
    token_payload = TokenPayload(user_data)
    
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

