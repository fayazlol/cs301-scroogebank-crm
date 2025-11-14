import pytest
from backend.transaction.models import Transaction, TransactionStatus
from backend.user.model.user import User, UserRole
from backend.user.model.user_role import UserRole as UserRoleEnum
from datetime import datetime


class TestModelsExtended:
    """Extended tests for model classes to improve coverage"""
    
    def test_transaction_with_all_fields(self):
        """Test Transaction model with all fields"""
        txn = Transaction(
            transaction_id='txn123',
            sender='A1234567',
            receiver='A7654321',
            amount=150.75,
            transaction='Transfer',
            status=TransactionStatus.COMPLETED,
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        assert txn.transaction_id == 'txn123'
        assert txn.amount == 150.75
        assert txn.status == TransactionStatus.COMPLETED
    
    def test_transaction_deposit(self):
        """Test Transaction with Deposit type"""
        txn = Transaction(
            transaction_id='txn124',
            sender='A1234567',
            receiver='',
            amount=100.0,
            transaction='Deposit',
            status=TransactionStatus.PENDING
        )
        assert txn.transaction == 'Deposit'
        assert txn.receiver == ''
    
    def test_transaction_withdrawal(self):
        """Test Transaction with Withdrawal type"""
        txn = Transaction(
            transaction_id='txn125',
            sender='A1234567',
            receiver='',
            amount=50.0,
            transaction='Withdrawal',
            status=TransactionStatus.COMPLETED
        )
        assert txn.transaction == 'Withdrawal'
    
    def test_transaction_status_pending(self):
        """Test Transaction with pending status"""
        txn = Transaction(
            transaction_id='txn126',
            sender='A1234567',
            receiver='A7654321',
            amount=200.0,
            transaction='Transfer',
            status=TransactionStatus.PENDING
        )
        assert txn.status == TransactionStatus.PENDING
    
    def test_user_role_agent(self):
        """Test User with Agent role"""
        user = User(
            user_id='u1',
            username='agent1',
            email='agent@example.com',
            given_name='John',
            family_name='Agent',
            role=UserRole.AGENT
        )
        assert user.role == UserRole.AGENT
    
    def test_user_role_customer(self):
        """Test User with Customer role"""
        user = User(
            user_id='u2',
            username='customer1',
            email='customer@example.com',
            given_name='Jane',
            family_name='Customer',
            role=UserRole.CUSTOMER
        )
        assert user.role == UserRole.CUSTOMER
    
    def test_user_with_optional_fields(self):
        """Test User with optional fields set"""
        user = User(
            user_id='u3',
            username='user3',
            email='user3@example.com',
            given_name='Bob',
            family_name='Smith',
            role=UserRole.AGENT,
            email_verified=True,
            enabled=True
        )
        assert user.email_verified is True
        assert user.enabled is True
    
    def test_user_model_dump(self):
        """Test User model_dump method"""
        user = User(
            user_id='u4',
            username='user4',
            email='user4@example.com',
            given_name='Alice',
            family_name='Johnson',
            role=UserRole.ADMIN
        )
        data = user.model_dump()
        assert isinstance(data, dict)
        assert data['username'] == 'user4'
    
    def test_user_role_enum_values(self):
        """Test UserRole enum values"""
        assert UserRoleEnum.ADMIN.value == 'Admin'
        assert UserRoleEnum.AGENT.value == 'Agent'
        assert UserRoleEnum.CUSTOMER.value == 'Customer'
    
    def test_transaction_string_status(self):
        """Test Transaction with string status"""
        txn = Transaction(
            transaction_id='txn127',
            sender='A1234567',
            receiver='A7654321',
            amount=100.0,
            transaction='Transfer',
            status='Completed'
        )
        assert txn.status in [TransactionStatus.COMPLETED, 'Completed']
    
    def test_transaction_large_amount(self):
        """Test Transaction with large amount"""
        txn = Transaction(
            transaction_id='txn128',
            sender='A1234567',
            receiver='A7654321',
            amount=999999.99,
            transaction='Transfer',
            status=TransactionStatus.COMPLETED
        )
        assert txn.amount == 999999.99
    
    def test_transaction_small_amount(self):
        """Test Transaction with small amount"""
        txn = Transaction(
            transaction_id='txn129',
            sender='A1234567',
            receiver='A7654321',
            amount=0.01,
            transaction='Transfer',
            status=TransactionStatus.COMPLETED
        )
        assert txn.amount == 0.01
    
    def test_user_email_formats(self):
        """Test User with various email formats"""
        user = User(
            user_id='u5',
            username='user5',
            email='test.user+tag@example.co.uk',
            given_name='Test',
            family_name='User',
            role=UserRole.CUSTOMER
        )
        assert '@' in user.email
        assert '.' in user.email
    
    def test_transaction_receiver_starting_with_a(self):
        """Test Transaction receiver validation"""
        txn = Transaction(
            transaction_id='txn130',
            sender='A1111111',
            receiver='A2222222',
            amount=100.0,
            transaction='Transfer',
            status=TransactionStatus.COMPLETED
        )
        assert txn.receiver.startswith('A')
    
    def test_user_username_variations(self):
        """Test User with different username styles"""
        user = User(
            user_id='u6',
            username='user_name_123',
            email='user6@example.com',
            given_name='User',
            family_name='Six',
            role=UserRole.AGENT
        )
        assert '_' in user.username
        assert user.username.isascii()
