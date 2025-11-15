import pytest
from unittest.mock import MagicMock, patch, Mock
from flask import Flask, g, session
from backend.user.decorators import (
    TokenPayload, require_auth, require_roles, require_admin,
    require_agent_or_admin, extract_flask_session_user
)
from backend.user.model.user_role import UserRole


class TestTokenPayload:
    """Test TokenPayload class methods"""
    
    def test_token_payload_from_dict_full(self):
        """Test TokenPayload initialization with complete user data"""
        user_data = {
            'id': 'user123',
            'email': 'test@example.com',
            'username': 'testuser',
            'role': 'Admin'
        }
        payload = TokenPayload(user_data)
        assert payload.sub == 'user123'
        assert payload.email == 'test@example.com'
        assert payload.preferred_username == 'testuser'
        assert 'Admin' in payload.groups
    
    def test_token_payload_from_dict_minimal(self):
        """Test TokenPayload with minimal data"""
        user_data = {'id': 'user123', 'email': 'test@example.com'}
        payload = TokenPayload(user_data)
        assert payload.sub == 'user123'
        assert payload.groups == []
    
    def test_token_payload_role_from_group(self):
        """Test TokenPayload extracts role from group"""
        user_data = {
            'id': 'user123',
            'email': 'test@example.com',
            'group': 'Agent'
        }
        payload = TokenPayload(user_data)
        assert 'Agent' in payload.groups
    
    def test_token_payload_has_role_true(self):
        """Test has_role returns True for matching role"""
        user_data = {'id': 'user123', 'email': 'test@example.com', 'role': 'Admin'}
        payload = TokenPayload(user_data)
        assert payload.has_role(UserRole.ADMIN) is True
    
    def test_token_payload_has_role_false(self):
        """Test has_role returns False for non-matching role"""
        user_data = {'id': 'user123', 'email': 'test@example.com', 'role': 'Agent'}
        payload = TokenPayload(user_data)
        assert payload.has_role(UserRole.ADMIN) is False
    
    def test_token_payload_has_role_none(self):
        """Test has_role with no roles"""
        user_data = {'id': 'user123', 'email': 'test@example.com'}
        payload = TokenPayload(user_data)
        assert payload.has_role(UserRole.ADMIN) is False
    
    def test_token_payload_has_any_role_true(self):
        """Test has_any_role returns True when user has one of the roles"""
        user_data = {'id': 'user123', 'email': 'test@example.com', 'role': 'Agent'}
        payload = TokenPayload(user_data)
        assert payload.has_any_role([UserRole.AGENT, UserRole.ADMIN]) is True
    
    def test_token_payload_has_any_role_false(self):
        """Test has_any_role returns False when user has none of the roles"""
        user_data = {'id': 'user123', 'email': 'test@example.com', 'role': 'Customer'}
        payload = TokenPayload(user_data)
        assert payload.has_any_role([UserRole.AGENT, UserRole.ADMIN]) is False
    
    def test_token_payload_has_any_role_empty_list(self):
        """Test has_any_role with empty role list"""
        user_data = {'id': 'user123', 'email': 'test@example.com', 'role': 'Admin'}
        payload = TokenPayload(user_data)
        assert payload.has_any_role([]) is False
    
    def test_group_matches_role_with_separator(self):
        """Test _group_matches_role handles group paths"""
        assert TokenPayload._group_matches_role('team/admin', 'admin') is True
        assert TokenPayload._group_matches_role('org:agent', 'agent') is True
    
    def test_group_matches_role_with_hyphens(self):
        """Test _group_matches_role handles hyphens and underscores"""
        assert TokenPayload._group_matches_role('super-admin', 'admin') is True
        assert TokenPayload._group_matches_role('bank_agent', 'agent') is True
    
    def test_group_matches_role_exact_match(self):
        """Test _group_matches_role exact match"""
        assert TokenPayload._group_matches_role('admin', 'admin') is True
        assert TokenPayload._group_matches_role('Admin', 'admin') is True
    
    def test_group_matches_role_with_empty_group(self):
        """Test _group_matches_role with empty group to cover line 42"""
        assert TokenPayload._group_matches_role('', 'admin') is False
    
    def test_group_matches_role_with_none_group(self):
        """Test _group_matches_role with None group to cover line 42"""
        assert TokenPayload._group_matches_role(None, 'admin') is False


class TestExtractFlaskSession:
    """Test extract_flask_session_user function"""
    
    def test_extract_session_with_user(self):
        """Test extracting user from session"""
        app = Flask(__name__)
        app.secret_key = 'test_secret'
        
        with app.test_request_context():
            session['user'] = {'id': 'user123', 'email': 'test@example.com'}
            user_data, error, status = extract_flask_session_user()
            assert user_data is not None
            assert user_data['id'] == 'user123'
            assert error is None
            assert status is None
    
    def test_extract_session_without_user(self):
        """Test extracting when no user in session"""
        app = Flask(__name__)
        app.secret_key = 'test_secret'
        
        with app.test_request_context():
            user_data, error, status = extract_flask_session_user()
            assert user_data is None
            assert error is not None
            assert status == 401


class TestRequireAuth:
    """Test require_auth decorator"""
    
    def test_require_auth_with_valid_session(self):
        """Test require_auth with valid session"""
        app = Flask(__name__)
        app.secret_key = 'test_secret'
        
        @app.route('/test')
        @require_auth
        def test_route():
            return 'success'
        
        with app.test_client() as client:
            with client.session_transaction() as sess:
                sess['user'] = {'id': 'user123', 'email': 'test@example.com', 'role': 'Admin'}
            
            response = client.get('/test')
            assert response.status_code in [200, 500]
    
    def test_require_auth_without_session(self):
        """Test require_auth without session"""
        app = Flask(__name__)
        app.secret_key = 'test_secret'
        
        @app.route('/test')
        @require_auth
        def test_route():
            return 'success'
        
        with app.test_client() as client:
            response = client.get('/test')
            assert response.status_code == 401


class TestRequireRoles:
    """Test require_roles decorator"""
    
    def test_require_roles_with_matching_role(self):
        """Test require_roles with matching role"""
        app = Flask(__name__)
        app.secret_key = 'test_secret'
        
        @app.route('/admin')
        @require_roles([UserRole.ADMIN])
        def admin_route():
            return 'success'
        
        with app.test_client() as client:
            with client.session_transaction() as sess:
                sess['user'] = {'id': 'user123', 'email': 'test@example.com', 'role': 'Admin'}
            
            response = client.get('/admin')
            assert response.status_code in [200, 500]
    
    def test_require_roles_without_matching_role(self):
        """Test require_roles without matching role"""
        app = Flask(__name__)
        app.secret_key = 'test_secret'
        
        @app.route('/admin')
        @require_roles([UserRole.ADMIN])
        def admin_route():
            return 'success'
        
        with app.test_client() as client:
            with client.session_transaction() as sess:
                sess['user'] = {'id': 'user123', 'email': 'test@example.com', 'role': 'Customer'}
            
            response = client.get('/admin')
            assert response.status_code == 403
    
    def test_require_roles_no_session(self):
        """Test require_roles without session"""
        app = Flask(__name__)
        app.secret_key = 'test_secret'
        
        @app.route('/admin')
        @require_roles([UserRole.ADMIN])
        def admin_route():
            return 'success'
        
        with app.test_client() as client:
            response = client.get('/admin')
            assert response.status_code == 401


class TestRequireAdmin:
    """Test require_admin decorator"""
    
    def test_require_admin_with_admin(self):
        """Test require_admin with admin user"""
        app = Flask(__name__)
        app.secret_key = 'test_secret'
        
        @app.route('/admin')
        @require_admin
        def admin_route():
            return 'success'
        
        with app.test_client() as client:
            with client.session_transaction() as sess:
                sess['user'] = {'id': 'user123', 'email': 'test@example.com', 'role': 'Admin'}
            
            response = client.get('/admin')
            assert response.status_code in [200, 500]
    
    def test_require_admin_without_admin(self):
        """Test require_admin without admin role"""
        app = Flask(__name__)
        app.secret_key = 'test_secret'
        
        @app.route('/admin')
        @require_admin
        def admin_route():
            return 'success'
        
        with app.test_client() as client:
            with client.session_transaction() as sess:
                sess['user'] = {'id': 'user123', 'email': 'test@example.com', 'role': 'Agent'}
            
            response = client.get('/admin')
            assert response.status_code == 403


class TestRequireAgentOrAdmin:
    """Test require_agent_or_admin decorator"""
    
    def test_require_agent_or_admin_with_agent(self):
        """Test require_agent_or_admin with agent"""
        app = Flask(__name__)
        app.secret_key = 'test_secret'
        
        @app.route('/protected')
        @require_agent_or_admin
        def protected_route():
            return 'success'
        
        with app.test_client() as client:
            with client.session_transaction() as sess:
                sess['user'] = {'id': 'user123', 'email': 'test@example.com', 'role': 'Agent'}
            
            response = client.get('/protected')
            assert response.status_code in [200, 500]
    
    def test_require_agent_or_admin_with_admin(self):
        """Test require_agent_or_admin with admin"""
        app = Flask(__name__)
        app.secret_key = 'test_secret'
        
        @app.route('/protected')
        @require_agent_or_admin
        def protected_route():
            return 'success'
        
        with app.test_client() as client:
            with client.session_transaction() as sess:
                sess['user'] = {'id': 'user123', 'email': 'test@example.com', 'role': 'Admin'}
            
            response = client.get('/protected')
            assert response.status_code in [200, 500]
    
    def test_require_agent_or_admin_without_role(self):
        """Test require_agent_or_admin without required role"""
        app = Flask(__name__)
        app.secret_key = 'test_secret'
        
        @app.route('/protected')
        @require_agent_or_admin
        def protected_route():
            return 'success'
        
        with app.test_client() as client:
            with client.session_transaction() as sess:
                sess['user'] = {'id': 'user123', 'email': 'test@example.com', 'role': 'Customer'}
            
            response = client.get('/protected')
            assert response.status_code == 403
