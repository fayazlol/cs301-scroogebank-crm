"""Tests for backend/log/user_activity_handler.py"""
import pytest
from decimal import Decimal
from datetime import datetime, timezone
from backend.log.user_activity_handler import UserActivityHandler


class TestUserActivityHandler:
    """Test UserActivityHandler for user activity log events."""
    
    def test_create_dynamodb_item_with_all_fields(self):
        """Test creating DynamoDB item with all fields provided."""
        handler = UserActivityHandler(table_name='test-user-activity')
        
        payload = {
            'activity_id': 'act-12345',
            'date_time': '2024-11-14T10:30:00.000000+00:00',
            'user_id': 'user-123',
            'activity_type': 'UPDATE',
            'event_type': 'client_profile_action',
            'client_id': 'client-456',
            'user_name': 'john.doe',
            'attributes_changed': {'email': {'old': 'old@test.com', 'new': 'new@test.com'}}
        }
        
        result = handler.create_dynamodb_item(payload)
        
        # Verify all fields are present
        assert result['activity_id'] == 'act-12345'
        assert isinstance(result['timestamp'], int)
        assert result['user_id'] == 'user-123'
        assert result['activity_type'] == 'UPDATE'
        assert result['event_type'] == 'client_profile_action'
        assert result['client_id'] == 'client-456'
        assert result['user_name'] == 'john.doe'
        assert result['date_time'] == '2024-11-14T10:30:00.000000+00:00'
        assert 'attributes_changed' in result
        assert result['attributes_changed']['email']['old'] == 'old@test.com'
    
    def test_create_dynamodb_item_generates_activity_id(self):
        """Test that activity_id is generated if not provided."""
        handler = UserActivityHandler(table_name='test-user-activity')
        
        payload = {
            'user_id': 'user-123',
            'activity_type': 'CREATE',
            'event_type': 'client_profile_action'
        }
        
        result = handler.create_dynamodb_item(payload)
        
        # Verify activity_id was generated (UUID format)
        assert 'activity_id' in result
        assert len(result['activity_id']) > 0
        assert '-' in result['activity_id']  # UUID format
    
    def test_create_dynamodb_item_generates_timestamp(self):
        """Test that timestamp is generated if date_time not provided."""
        handler = UserActivityHandler(table_name='test-user-activity')
        
        payload = {
            'activity_id': 'act-123',
            'user_id': 'user-123',
            'activity_type': 'VIEW'
        }
        
        result = handler.create_dynamodb_item(payload)
        
        # Verify timestamp was generated
        assert 'timestamp' in result
        assert isinstance(result['timestamp'], int)
        assert result['timestamp'] > 0
        # Verify date_time was also set
        assert 'date_time' in result
    
    def test_create_dynamodb_item_without_attributes_changed(self):
        """Test creating item without attributes_changed (CREATE/VIEW actions)."""
        handler = UserActivityHandler(table_name='test-user-activity')
        
        payload = {
            'activity_id': 'act-789',
            'user_id': 'user-456',
            'activity_type': 'CREATE',
            'date_time': '2024-11-14T12:00:00.000000+00:00'
        }
        
        result = handler.create_dynamodb_item(payload)
        
        # Verify attributes_changed is not in result
        assert 'attributes_changed' not in result
        assert result['activity_id'] == 'act-789'
        assert result['user_id'] == 'user-456'
        assert result['activity_type'] == 'CREATE'
    
    def test_create_dynamodb_item_with_default_event_type(self):
        """Test that default event_type is set if not provided."""
        handler = UserActivityHandler(table_name='test-user-activity')
        
        payload = {
            'activity_id': 'act-999',
            'user_id': 'user-789',
            'activity_type': 'DELETE'
        }
        
        result = handler.create_dynamodb_item(payload)
        
        # Verify default event_type
        assert result['event_type'] == 'client_profile_action'
    
    def test_create_dynamodb_item_with_empty_optional_fields(self):
        """Test that empty strings are set for missing optional fields."""
        handler = UserActivityHandler(table_name='test-user-activity')
        
        payload = {
            'activity_id': 'act-empty',
            'date_time': '2024-11-14T14:00:00.000000+00:00'
        }
        
        result = handler.create_dynamodb_item(payload)
        
        # Verify empty strings for missing fields
        assert result['user_id'] == ''
        assert result['activity_type'] == ''
        assert result['client_id'] == ''
        assert result['user_name'] == ''
    
    def test_create_dynamodb_item_cleans_none_values(self):
        """Test that None values are removed from the final item."""
        handler = UserActivityHandler(table_name='test-user-activity')
        
        payload = {
            'activity_id': 'act-clean',
            'user_id': 'user-123',
            'activity_type': 'UPDATE',
            'client_id': None,  # This should be removed
            'attributes_changed': None  # This should be removed
        }
        
        result = handler.create_dynamodb_item(payload)
        
        # Verify None values are not in result
        # Note: client_id gets default '', not None, so it won't be cleaned
        # But attributes_changed being None should prevent it from being added
        assert 'attributes_changed' not in result or result.get('attributes_changed') is not None
    
    def test_create_dynamodb_item_with_update_action(self):
        """Test complete UPDATE action with attributes_changed."""
        handler = UserActivityHandler(table_name='test-user-activity')
        
        payload = {
            'activity_id': 'act-update-001',
            'date_time': '2024-11-14T15:30:00.000000+00:00',
            'user_id': 'admin-001',
            'activity_type': 'UPDATE',
            'event_type': 'client_profile_action',
            'client_id': 'CL-2024-001',
            'user_name': 'admin.user',
            'attributes_changed': {
                'phone': {'old': '+6512345678', 'new': '+6587654321'},
                'address': {'old': '123 Old St', 'new': '456 New Ave'}
            }
        }
        
        result = handler.create_dynamodb_item(payload)
        
        # Verify all UPDATE-specific fields
        assert result['activity_type'] == 'UPDATE'
        assert 'attributes_changed' in result
        assert 'phone' in result['attributes_changed']
        assert 'address' in result['attributes_changed']
        assert result['attributes_changed']['phone']['new'] == '+6587654321'
