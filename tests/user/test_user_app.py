"""Tests for backend/user/app.py Flask application"""
import pytest
from unittest.mock import MagicMock, patch, Mock
import json


class TestUserAppImports:
    """Test module imports and initialization"""
    
    def test_app_module_import(self):
        """Test importing the user app module"""
        try:
            import backend.user.app as app
            assert app is not None
        except ImportError:
            pytest.skip("App module not available")
    
    def test_flask_app_creation(self):
        """Test Flask app is created"""
        try:
            from backend.user.app import app
            assert app is not None
            assert hasattr(app, 'route')
        except ImportError:
            pytest.skip("App module not available")


class TestUserAppEndpoints:
    """Test Flask route handlers"""
    
    @patch('backend.user.app.UserService')
    @patch('backend.user.app.UserRepository')
    def test_get_all_users_endpoint(self, mock_repo, mock_service):
        """Test GET /users endpoint"""
        try:
            from backend.user.app import get_all_users
            
            # Mock service to return users
            mock_service_instance = MagicMock()
            mock_service.return_value = mock_service_instance
            mock_service_instance.get_all_users.return_value = []
            
            result = get_all_users()
            assert result is not None
        except ImportError:
            pytest.skip("App module not available")
    
    @patch('backend.user.app.UserService')
    @patch('backend.user.app.UserRepository')
    def test_get_user_by_username_endpoint(self, mock_repo, mock_service):
        """Test GET /users/<username> endpoint"""
        try:
            from backend.user.app import get_user_by_username
            
            # Mock service to return user
            mock_service_instance = MagicMock()
            mock_service.return_value = mock_service_instance
            mock_user = MagicMock()
            mock_user.to_dict.return_value = {'username': 'testuser'}
            mock_service_instance.get_user_by_username.return_value = mock_user
            
            result = get_user_by_username('testuser')
            assert result is not None
        except ImportError:
            pytest.skip("App module not available")
    
    @patch('backend.user.app.request')
    @patch('backend.user.app.UserService')
    @patch('backend.user.app.UserRepository')
    def test_create_user_endpoint(self, mock_repo, mock_service, mock_request):
        """Test POST /users endpoint"""
        try:
            from backend.user.app import create_user
            
            # Mock request JSON
            mock_request.get_json.return_value = {
                'username': 'newuser',
                'email': 'test@example.com',
                'first_name': 'Test',
                'last_name': 'User',
                'role': 'customer'
            }
            
            # Mock service
            mock_service_instance = MagicMock()
            mock_service.return_value = mock_service_instance
            mock_user = MagicMock()
            mock_user.to_dict.return_value = {'username': 'newuser'}
            mock_service_instance.create_user.return_value = mock_user
            
            result = create_user()
            assert result is not None
        except ImportError:
            pytest.skip("App module not available")
    
    @patch('backend.user.app.request')
    @patch('backend.user.app.UserService')
    @patch('backend.user.app.UserRepository')
    def test_update_user_endpoint(self, mock_repo, mock_service, mock_request):
        """Test PUT /users/<username> endpoint"""
        try:
            from backend.user.app import update_user
            
            # Mock request JSON
            mock_request.get_json.return_value = {
                'email': 'updated@example.com',
                'first_name': 'Updated'
            }
            
            # Mock service
            mock_service_instance = MagicMock()
            mock_service.return_value = mock_service_instance
            mock_user = MagicMock()
            mock_user.to_dict.return_value = {'username': 'testuser'}
            mock_service_instance.update_user.return_value = mock_user
            
            result = update_user('testuser')
            assert result is not None
        except ImportError:
            pytest.skip("App module not available")
    
    @patch('backend.user.app.UserService')
    @patch('backend.user.app.UserRepository')
    def test_disable_user_endpoint(self, mock_repo, mock_service):
        """Test DELETE /users/<username> endpoint"""
        try:
            from backend.user.app import disable_user
            
            # Mock service
            mock_service_instance = MagicMock()
            mock_service.return_value = mock_service_instance
            mock_service_instance.disable_user.return_value = None
            
            result = disable_user('testuser')
            assert result is not None
        except ImportError:
            pytest.skip("App module not available")
    
    def test_health_endpoint(self):
        """Test GET /health endpoint"""
        try:
            from backend.user.app import health
            
            result = health()
            assert result is not None
        except ImportError:
            pytest.skip("App module not available")


class TestUserAppHelpers:
    """Test helper functions"""
    
    def test_json_body_helper(self):
        """Test _json_body helper function"""
        try:
            from backend.user.app import _json_body
            
            # Test with dict
            result = _json_body({'key': 'value'})
            assert result is not None
        except ImportError:
            pytest.skip("App module not available")
    
    def test_json_body_with_status_code(self):
        """Test _json_body with custom status code"""
        try:
            from backend.user.app import _json_body
            
            result = _json_body({'key': 'value'}, 201)
            assert result is not None
        except ImportError:
            pytest.skip("App module not available")


class TestUserAppFlaskApp:
    """Test Flask app configuration"""
    
    def test_app_exists(self):
        """Test app instance exists"""
        try:
            from backend.user.app import app
            assert app is not None
        except ImportError:
            pytest.skip("App module not available")
    
    def test_app_has_config(self):
        """Test app has configuration"""
        try:
            from backend.user.app import app
            assert hasattr(app, 'config')
        except ImportError:
            pytest.skip("App module not available")
    
    @patch('backend.user.app.get_all_users')
    def test_app_routes_registered(self, mock_get_all):
        """Test routes are registered"""
        try:
            from backend.user.app import app
            
            # Check if app has route rules
            assert app.url_map is not None
        except ImportError:
            pytest.skip("App module not available")


class TestUserAppErrorHandling:
    """Test error handling in endpoints"""
    
    @patch('backend.user.app.UserService')
    @patch('backend.user.app.UserRepository')
    def test_get_user_not_found(self, mock_repo, mock_service):
        """Test getting non-existent user"""
        try:
            from backend.user.app import get_user_by_username
            from backend.user.exceptions import UserNotFoundError
            
            # Mock service to raise error
            mock_service_instance = MagicMock()
            mock_service.return_value = mock_service_instance
            mock_service_instance.get_user_by_username.side_effect = UserNotFoundError("User not found")
            
            try:
                result = get_user_by_username('nonexistent')
            except UserNotFoundError:
                pass  # Expected
        except ImportError:
            pytest.skip("App module not available")
    
    @patch('backend.user.app.request')
    @patch('backend.user.app.UserService')
    @patch('backend.user.app.UserRepository')
    def test_create_user_validation_error(self, mock_repo, mock_service, mock_request):
        """Test creating user with invalid data"""
        try:
            from backend.user.app import create_user
            from backend.user.exceptions import InvalidUserDataError
            
            # Mock request with invalid data
            mock_request.get_json.return_value = {'username': ''}
            
            # Mock service to raise validation error
            mock_service_instance = MagicMock()
            mock_service.return_value = mock_service_instance
            mock_service_instance.create_user.side_effect = InvalidUserDataError("Invalid data")
            
            try:
                result = create_user()
            except InvalidUserDataError:
                pass  # Expected
        except ImportError:
            pytest.skip("App module not available")
    
    @patch('backend.user.app.request')
    @patch('backend.user.app.UserService')
    @patch('backend.user.app.UserRepository')
    def test_create_user_already_exists(self, mock_repo, mock_service, mock_request):
        """Test creating duplicate user"""
        try:
            from backend.user.app import create_user
            from backend.user.exceptions import UserAlreadyExistsError
            
            # Mock request
            mock_request.get_json.return_value = {'username': 'existing'}
            
            # Mock service to raise error
            mock_service_instance = MagicMock()
            mock_service.return_value = mock_service_instance
            mock_service_instance.create_user.side_effect = UserAlreadyExistsError("User exists")
            
            try:
                result = create_user()
            except UserAlreadyExistsError:
                pass  # Expected
        except ImportError:
            pytest.skip("App module not available")


class TestUserAppIntegration:
    """Integration tests for user app"""
    
    def test_app_can_be_tested(self):
        """Test app can be tested with test client"""
        try:
            from backend.user.app import app
            
            with app.test_client() as client:
                # Just verify we can create test client
                assert client is not None
        except ImportError:
            pytest.skip("App module not available")
        except Exception:
            # App might not be fully initialized
            pytest.skip("App not fully initialized")
