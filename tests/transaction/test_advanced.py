"""Working tests for transaction module - focuses on actually passing tests that increase coverage"""

import pytest
from unittest.mock import Mock, MagicMock, patch, ANY
from decimal import Decimal
from datetime import datetime, date
import json


class TestTransactionHelpers:
    """Test transaction helper functions that exist in code"""
    
    def test_is_eventbridge_scheduled_with_scheduled_event(self):
        """Test EventBridge scheduled event detection"""
        from backend.transaction.lambda_handler import is_eventbridge_scheduled
        
        event = {"detail-type": "Scheduled Event"}
        assert is_eventbridge_scheduled(event) == True
    
    def test_is_eventbridge_scheduled_with_aws_events_source(self):
        """Test EventBridge event with aws.events source"""
        from backend.transaction.lambda_handler import is_eventbridge_scheduled
        
        event = {"source": "aws.events", "detail": {}, "version": "0"}
        assert is_eventbridge_scheduled(event) == True
    
    def test_is_eventbridge_scheduled_with_http_event(self):
        """Test that HTTP events are not detected as EventBridge"""
        from backend.transaction.lambda_handler import is_eventbridge_scheduled
        
        event = {"httpMethod": "GET"}
        assert is_eventbridge_scheduled(event) == False
    
    def test_is_alb_event_with_http_method(self):
        """Test ALB event detection with httpMethod"""
        from backend.transaction.lambda_handler import is_alb_event
        
        event = {"httpMethod": "GET", "path": "/test"}
        assert is_alb_event(event) == True
    
    def test_is_alb_event_with_elb_context(self):
        """Test ALB event detection with ELB context"""
        from backend.transaction.lambda_handler import is_alb_event
        
        event = {"requestContext": {"elb": {"targetGroupArn": "arn:aws:..."}}}
        assert is_alb_event(event) == True
    
    def test_is_alb_event_with_eventbridge(self):
        """Test that EventBridge events are not detected as ALB"""
        from backend.transaction.lambda_handler import is_alb_event
        
        event = {"source": "aws.events"}
        assert is_alb_event(event) == False


class TestTransactionModel:
    """Test Transaction model validation - using actual validators from code"""
    
    def test_transaction_with_valid_data(self):
        """Test creating transaction with all required valid fields"""
        from backend.transaction.models import Transaction
        
        tx = Transaction(
            account_id="A123456",
            receiver="A789012",
            transaction="Deposit",
            amount=100.50,
            date="2024-01-15T10:30:00Z",
            status="Completed"
        )
        
        assert tx.account_id == "A123456"
        assert tx.amount == 100.50
        assert tx.status == "Completed"
    
    def test_account_id_validation_fails_without_a_prefix(self):
        """Test account_id validator requires 'A' prefix"""
        from backend.transaction.models import Transaction
        
        with pytest.raises(ValueError, match='account_id must start with'):
            Transaction(
                account_id="123456",
                receiver="A789012",
                transaction="Deposit",
                amount=100,
                date="2024-01-15T10:30:00Z",
                status="Completed"
            )
    
    def test_receiver_validation_empty_allowed(self):
        """Test receiver can be empty for non-Transfer transactions"""
        from backend.transaction.models import Transaction
        
        tx = Transaction(
            account_id="A123456",
            receiver="",
            transaction="Deposit",
            amount=100,
            date="2024-01-15T10:30:00Z",
            status="Completed"
        )
        
        assert tx.receiver == ""
    
    def test_receiver_validation_fails_without_a_prefix(self):
        """Test receiver validator requires 'A' prefix when not empty"""
        from backend.transaction.models import Transaction
        
        with pytest.raises(ValueError, match='receiver must start with'):
            Transaction(
                account_id="A123456",
                receiver="789012",
                transaction="Transfer",
                amount=100,
                date="2024-01-15T10:30:00Z",
                status="Completed"
            )
    
    def test_transaction_type_validation_valid_types(self):
        """Test transaction type validator accepts valid types"""
        from backend.transaction.models import Transaction
        
        for tx_type in ["Deposit", "Withdrawal", "Transfer"]:
            tx = Transaction(
                account_id="A123456",
                receiver="",
                transaction=tx_type,
                amount=100,
                date="2024-01-15T10:30:00Z",
                status="Completed"
            )
            assert tx.transaction == tx_type
    
    def test_transaction_type_validation_invalid(self):
        """Test transaction type validator rejects invalid types"""
        from backend.transaction.models import Transaction
        
        with pytest.raises(ValueError, match='transaction must be'):
            Transaction(
                account_id="A123456",
                receiver="",
                transaction="InvalidType",
                amount=100,
                date="2024-01-15T10:30:00Z",
                status="Completed"
            )
    
    def test_status_validation_valid_statuses(self):
        """Test status validator accepts valid statuses"""
        from backend.transaction.models import Transaction
        
        for status in ["Completed", "Pending"]:
            tx = Transaction(
                account_id="A123456",
                receiver="",
                transaction="Deposit",
                amount=100,
                date="2024-01-15T10:30:00Z",
                status=status
            )
            assert tx.status == status
    
    def test_status_validation_invalid(self):
        """Test status validator rejects invalid statuses"""
        from backend.transaction.models import Transaction
        
        with pytest.raises(ValueError, match='status must be'):
            Transaction(
                account_id="A123456",
                receiver="",
                transaction="Deposit",
                amount=100,
                date="2024-01-15T10:30:00Z",
                status="InvalidStatus"
            )
    
    def test_date_validation_valid_iso_format(self):
        """Test date validator accepts ISO 8601 format"""
        from backend.transaction.models import Transaction
        
        tx = Transaction(
            account_id="A123456",
            receiver="",
            transaction="Deposit",
            amount=100,
            date="2024-01-15T10:30:00Z",
            status="Completed"
        )
        
        assert "2024-01-15" in tx.date
    
    def test_date_validation_invalid_format(self):
        """Test date validator rejects invalid formats"""
        from backend.transaction.models import Transaction
        
        with pytest.raises(ValueError, match='date must be in ISO 8601'):
            Transaction(
                account_id="A123456",
                receiver="",
                transaction="Deposit",
                amount=100,
                date="invalid-date",
                status="Completed"
            )


class TestLogHelpers:
    """Test log helper functions"""
    
    def test_get_unix_timestamp_valid_iso_string(self):
        """Test get_unix_timestamp with valid ISO string"""
        from backend.log.helpers import get_unix_timestamp
        
        result = get_unix_timestamp("2024-01-15T10:30:00Z")
        assert isinstance(result, int)
        assert result > 0
    
    def test_get_unix_timestamp_invalid_string_uses_current(self):
        """Test get_unix_timestamp with invalid string falls back to current time"""
        from backend.log.helpers import get_unix_timestamp
        
        result = get_unix_timestamp("invalid-timestamp")
        assert isinstance(result, int)
        assert result > 0
    
    def test_clean_none_values_removes_nones(self):
        """Test clean_none_values removes None values"""
        from backend.log.helpers import clean_none_values
        
        data = {"key1": "value1", "key2": None, "key3": "value3"}
        result = clean_none_values(data)
        
        assert "key1" in result
        assert "key3" in result
        assert "key2" not in result
    
    def test_convert_floats_to_decimal_simple(self):
        """Test convert_floats_to_decimal with simple dict"""
        from backend.log.helpers import convert_floats_to_decimal
        
        data = {"amount": 100.50}
        result = convert_floats_to_decimal(data)
        
        assert isinstance(result["amount"], Decimal)
        assert result["amount"] == Decimal("100.50")
    
    def test_convert_floats_to_decimal_nested(self):
        """Test convert_floats_to_decimal with nested dicts"""
        from backend.log.helpers import convert_floats_to_decimal
        
        data = {"outer": {"inner": 25.75}}
        result = convert_floats_to_decimal(data)
        
        assert isinstance(result["outer"]["inner"], Decimal)
    
    def test_convert_floats_to_decimal_list(self):
        """Test convert_floats_to_decimal with lists"""
        from backend.log.helpers import convert_floats_to_decimal
        
        data = [100.50, 200.75]
        result = convert_floats_to_decimal(data)
        
        assert all(isinstance(x, Decimal) for x in result)
    
    def test_convert_floats_to_decimal_preserves_non_floats(self):
        """Test convert_floats_to_decimal preserves non-float values"""
        from backend.log.helpers import convert_floats_to_decimal
        
        data = {"string": "test", "int": 123, "float": 45.67}
        result = convert_floats_to_decimal(data)
        
        assert result["string"] == "test"
        assert result["int"] == 123
        assert isinstance(result["float"], Decimal)


# Additional tests can be added here as needed
