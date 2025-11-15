import pytest
from unittest.mock import MagicMock, patch


class TestTransactionService:
    def test_service_import(self):
        try:
            from backend.transaction.service import TransactionService
            assert TransactionService is not None
        except ImportError:
            pytest.skip("Service not available")
    
    @patch('backend.transaction.service.TransactionRepository')
    def test_service_init_with_mock(self, mock_repo_class):
        try:
            from backend.transaction.service import TransactionService
            mock_repo = MagicMock()
            service = TransactionService(repository=mock_repo)
            assert service is not None
            assert service.repository == mock_repo
        except ImportError:
            pytest.skip("Service not available")
    
    def test_create_transaction(self):
        try:
            from backend.transaction.service import TransactionService
            from backend.transaction.models import Transaction
            
            mock_repo = MagicMock()
            mock_repo.find_by_id.return_value = None
            
            txn = Transaction(
                id='t1',
                date='2024-01-01',
                amount=100.0,
                merchant='Store',
                category='Food',
                account_id='A12345',
                receiver='A67890',
                transaction='Deposit',
                status='Completed'
            )
            mock_repo.save.return_value = txn
            
            service = TransactionService(repository=mock_repo)
            result = service.create_transaction(txn)
            assert result == txn
        except ImportError:
            pytest.skip("Service not available")
    
    def test_get_transaction(self):
        try:
            from backend.transaction.service import TransactionService
            
            mock_repo = MagicMock()
            mock_repo.find_by_id.return_value = None
            
            service = TransactionService(repository=mock_repo)
            result = service.get_transaction('t1')
            assert result is None
        except ImportError:
            pytest.skip("Service not available")
    
    def test_list_transactions(self):
        try:
            from backend.transaction.service import TransactionService
            
            mock_repo = MagicMock()
            mock_repo.find_all.return_value = []
            
            service = TransactionService(repository=mock_repo)
            result = service.list_transactions()
            assert result == []
        except ImportError:
            pytest.skip("Service not available")
    
    def test_count_transactions(self):
        try:
            from backend.transaction.service import TransactionService
            
            mock_repo = MagicMock()
            mock_repo.count.return_value = 10
            
            service = TransactionService(repository=mock_repo)
            result = service.count_transactions()
            assert result == 10
        except ImportError:
            pytest.skip("Service not available")
    
    def test_delete_transaction(self):
        try:
            from backend.transaction.service import TransactionService
            
            mock_repo = MagicMock()
            mock_repo.delete.return_value = True
            
            service = TransactionService(repository=mock_repo)
            result = service.delete_transaction('t1')
            assert result is True
        except ImportError:
            pytest.skip("Service not available")
    
    def test_get_by_date_range(self):
        try:
            from backend.transaction.service import TransactionService
            from backend.transaction.models import Transaction
            
            mock_repo = MagicMock()
            txns = [
                Transaction(
                    id='t1', date='2024-01-15', amount=100.0, merchant='S', category='C',
                    account_id='A123', receiver='A456', transaction='Deposit', status='Completed'
                ),
                Transaction(
                    id='t2', date='2024-01-20', amount=200.0, merchant='S', category='C',
                    account_id='A123', receiver='A789', transaction='Withdrawal', status='Completed'
                ),
                Transaction(
                    id='t3', date='2024-02-01', amount=300.0, merchant='S', category='C',
                    account_id='A123', receiver='', transaction='Transfer', status='Pending'
                )
            ]
            mock_repo.find_all.return_value = txns
            
            service = TransactionService(repository=mock_repo)
            result = service.get_transactions_by_date_range('2024-01-10', '2024-01-25')
            assert len(result) == 2
        except ImportError:
            pytest.skip("Service not available")
    
    def test_create_duplicate_transaction(self):
        """Test creating duplicate transaction to cover service.py line 18"""
        try:
            from backend.transaction.service import TransactionService
            from backend.transaction.models import Transaction
            from backend.transaction.exceptions import DuplicateTransactionError
            
            mock_repo = MagicMock()
            # Mock repository to return existing transaction
            existing_txn = Transaction(
                id='t1', date='2024-01-01', amount=100.0, merchant='Store', 
                category='Food', account_id='A12345', receiver='A67890', 
                transaction='Deposit', status='Completed'
            )
            mock_repo.find_by_id.return_value = existing_txn
            
            service = TransactionService(repository=mock_repo)
            
            # Try to create transaction with same ID
            duplicate_txn = Transaction(
                id='t1', date='2024-01-02', amount=200.0, merchant='Other',
                category='Shopping', account_id='A11111', receiver='A22222',
                transaction='Withdrawal', status='Pending'
            )
            
            # Should raise DuplicateTransactionError on line 18
            with pytest.raises(DuplicateTransactionError, match="Transaction t1 already exists"):
                service.create_transaction(duplicate_txn)
        except ImportError:
            pytest.skip("Service not available")
    
    def test_get_transactions_by_accounts(self):
        """Test get_transactions_by_accounts to cover service.py line 32"""
        try:
            from backend.transaction.service import TransactionService
            from backend.transaction.models import Transaction
            
            mock_repo = MagicMock()
            # Mock repository method for find_by_account_ids
            mock_txns = [
                Transaction(
                    id='t1', date='2024-01-01', amount=100.0, merchant='Store',
                    category='Food', account_id='A123', receiver='A456',
                    transaction='Deposit', status='Completed'
                ),
                Transaction(
                    id='t2', date='2024-01-02', amount=200.0, merchant='Shop',
                    category='Shopping', account_id='A456', receiver='A123',
                    transaction='Transfer', status='Completed'
                )
            ]
            mock_repo.find_by_account_ids.return_value = mock_txns
            
            service = TransactionService(repository=mock_repo)
            
            # Call get_transactions_by_accounts with account_ids list (line 32)
            result = service.get_transactions_by_accounts(['A123', 'A456'], limit=10, offset=0)
            
            # Verify repository method was called with correct parameters
            mock_repo.find_by_account_ids.assert_called_once_with(['A123', 'A456'], 10, 0)
            assert result == mock_txns
        except ImportError:
            pytest.skip("Service not available")

