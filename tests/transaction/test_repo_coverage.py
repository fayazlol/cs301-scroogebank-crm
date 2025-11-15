"""
Unit tests for TransactionRepository - coverage improvement tests.
Tests database operations with mocked PostgreSQL connections and AWS Secrets Manager.
"""
import pytest
from unittest.mock import MagicMock, patch, Mock
from decimal import Decimal


class TestTransactionRepository:
    """Test suite for TransactionRepository RDS operations."""
    
    @patch('backend.transaction.repository.boto3.session.Session')
    @patch('backend.transaction.repository.SimpleConnectionPool')
    def test_init_with_direct_password(self, mock_pool_class, mock_boto_session):
        """Test repository initialization with direct password (no Secrets Manager)."""
        from backend.transaction.repository import TransactionRepository
        
        # Mock the connection pool
        mock_pool = MagicMock()
        mock_pool_class.return_value = mock_pool
        
        # Mock a connection for schema init
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_conn.cursor.return_value = mock_cursor
        mock_pool.getconn.return_value = mock_conn
        
        # Initialize repository with direct password
        repo = TransactionRepository(
            db_host='test-host',
            db_name='test-db',
            db_user='test-user',
            db_password='test-password',
            db_port=5432
        )
        
        # Verify pool was created with correct parameters
        mock_pool_class.assert_called_once()
        call_kwargs = mock_pool_class.call_args[1]
        assert call_kwargs['host'] == 'test-host'
        assert call_kwargs['database'] == 'test-db'
        assert call_kwargs['user'] == 'test-user'
        assert call_kwargs['password'] == 'test-password'
        assert call_kwargs['port'] == 5432
        
        # Verify schema initialization was called
        assert mock_cursor.execute.called
        assert mock_conn.commit.called
        
    @patch('backend.transaction.repository.boto3.session.Session')
    @patch('backend.transaction.repository.SimpleConnectionPool')
    def test_init_with_secrets_manager(self, mock_pool_class, mock_boto_session):
        """Test repository initialization with AWS Secrets Manager password retrieval."""
        from backend.transaction.repository import TransactionRepository
        
        # Mock Secrets Manager client
        mock_sm_client = MagicMock()
        mock_sm_client.get_secret_value.return_value = {
            'SecretString': 'retrieved-password'
        }
        mock_session = MagicMock()
        mock_session.client.return_value = mock_sm_client
        mock_boto_session.return_value = mock_session
        
        # Mock the connection pool
        mock_pool = MagicMock()
        mock_pool_class.return_value = mock_pool
        
        # Mock a connection for schema init
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_conn.cursor.return_value = mock_cursor
        mock_pool.getconn.return_value = mock_conn
        
        # Initialize repository with Secrets Manager ARN
        repo = TransactionRepository(
            db_host='test-host',
            db_name='test-db',
            db_user='test-user',
            db_password_secret_arn='arn:aws:secretsmanager:us-east-1:123456789012:secret:test-secret',
            db_port=5432
        )
        
        # Verify Secrets Manager was called
        mock_sm_client.get_secret_value.assert_called_once_with(
            SecretId='arn:aws:secretsmanager:us-east-1:123456789012:secret:test-secret'
        )
        
        # Verify pool was created with retrieved password
        call_kwargs = mock_pool_class.call_args[1]
        assert call_kwargs['password'] == 'retrieved-password'
    
    @patch('backend.transaction.repository.boto3.session.Session')
    def test_init_missing_required_config(self, mock_boto_session):
        """Test repository initialization fails with missing required configuration."""
        from backend.transaction.repository import TransactionRepository
        
        # Mock Secrets Manager to return a string password
        mock_sm_client = MagicMock()
        mock_sm_client.get_secret_value.return_value = {
            'SecretString': 'test-password'
        }
        mock_session = MagicMock()
        mock_session.client.return_value = mock_sm_client
        mock_boto_session.return_value = mock_session
        
        # Should raise ValueError when missing required config
        with pytest.raises(ValueError, match="Missing required database configuration"):
            TransactionRepository(
                db_host='test-host',
                db_name='test-db'
                # Missing db_user and password
            )
    
    @patch('backend.transaction.repository.boto3.session.Session')
    @patch('backend.transaction.repository.SimpleConnectionPool')
    def test_save_new_transaction_success(self, mock_pool_class, mock_boto_session):
        """Test saving a new transaction successfully."""
        from backend.transaction.repository import TransactionRepository
        from backend.transaction.models import Transaction
        
        # Setup mocks
        mock_pool, mock_conn, mock_cursor, repo = self._setup_repository_mocks(
            mock_pool_class, mock_boto_session
        )
        
        # Mock _transaction_exists to return False (new transaction)
        with patch.object(repo, '_transaction_exists', return_value=False):
            # Create test transaction with valid Pydantic field values
            txn = Transaction(
                id='TXN-001',
                account_id='A12345',
                receiver='A67890',
                transaction='Deposit',
                amount=Decimal('100.50'),
                date='2024-01-15',
                status='Completed'
            )
            
            # Call save
            result = repo.save(txn)
            
            # Verify INSERT was executed
            assert mock_cursor.execute.called
            execute_calls = mock_cursor.execute.call_args_list
            insert_call = None
            for call in execute_calls:
                if 'INSERT INTO transactions' in str(call):
                    insert_call = call
                    break
            
            assert insert_call is not None
            assert insert_call is not None
            insert_sql = insert_call[0][0]
            insert_params = insert_call[0][1]
            
            assert 'INSERT INTO transactions' in insert_sql
            assert insert_params[0] == 'TXN-001'
            assert insert_params[1] == 'A12345'
            assert insert_params[2] == 'A67890'
            
            # Verify commit was called
            assert mock_conn.commit.called
            
            # Verify returned transaction
            assert result.id == 'TXN-001'
            assert result.amount == Decimal('100.50')
    
    @patch('backend.transaction.repository.boto3.session.Session')
    @patch('backend.transaction.repository.SimpleConnectionPool')
    def test_save_existing_transaction_skips(self, mock_pool_class, mock_boto_session):
        """Test saving an existing transaction skips the insert."""
        from backend.transaction.repository import TransactionRepository
        from backend.transaction.models import Transaction
        
        # Setup mocks
        mock_pool, mock_conn, mock_cursor, repo = self._setup_repository_mocks(
            mock_pool_class, mock_boto_session
        )
        
        # Mock _transaction_exists to return True (existing transaction)
        with patch.object(repo, '_transaction_exists', return_value=True):
            txn = Transaction(
                id='TXN-002',
                account_id='A12345',
                receiver='A67890',
                transaction='Deposit',
                amount=Decimal('50.00'),
                date='2024-01-15',
                status='Completed'
            )
            
            # Call save
            result = repo.save(txn)
            
            # Verify INSERT was NOT executed (only schema init and _transaction_exists query)
            execute_calls = mock_cursor.execute.call_args_list
            insert_found = False
            for call in execute_calls:
                if 'INSERT INTO transactions' in str(call):
                    insert_found = True
            
            assert not insert_found, "INSERT should not be called for existing transaction"
            
            # Verify transaction is returned as-is
            assert result.id == 'TXN-002'
    
    @patch('backend.transaction.repository.boto3.session.Session')
    @patch('backend.transaction.repository.SimpleConnectionPool')
    def test_save_database_error_raises_exception(self, mock_pool_class, mock_boto_session):
        """Test save raises DatabaseError when database insert fails."""
        from backend.transaction.repository import TransactionRepository
        from backend.transaction.models import Transaction
        from backend.transaction.exceptions import DatabaseError
        
        # Setup mocks
        mock_pool, mock_conn, mock_cursor, repo = self._setup_repository_mocks(
            mock_pool_class, mock_boto_session
        )
        
        # Mock _transaction_exists to return False
        with patch.object(repo, '_transaction_exists', return_value=False):
            # Make cursor.execute raise an exception on INSERT
            def execute_side_effect(sql, params=None):
                if 'INSERT INTO transactions' in sql:
                    raise Exception("Database connection lost")
            
            mock_cursor.execute.side_effect = execute_side_effect
            
            txn = Transaction(
                id='TXN-003',
                account_id='A12345',
                receiver='A67890',
                transaction='Deposit',
                amount=Decimal('75.00'),
                date='2024-01-15',
                status='Completed'
            )
            
            # Call save and expect DatabaseError
            with pytest.raises(DatabaseError, match="Save failed for transaction TXN-003"):
                repo.save(txn)
            
            # Verify rollback was called
            assert mock_conn.rollback.called
    
    @patch('backend.transaction.repository.boto3.session.Session')
    @patch('backend.transaction.repository.SimpleConnectionPool')
    def test_find_by_id_success(self, mock_pool_class, mock_boto_session):
        """Test finding a transaction by ID returns the transaction."""
        from backend.transaction.repository import TransactionRepository
        
        # Setup mocks
        mock_pool, mock_conn, mock_cursor, repo = self._setup_repository_mocks(
            mock_pool_class, mock_boto_session
        )
        
        # Mock fetchone to return a transaction row
        mock_cursor.fetchone.return_value = {
            'id': 'TXN-100',
            'account_id': 'A99999',
            'receiver': 'A88888',
            'transaction': 'Withdrawal',
            'amount': Decimal('250.00'),
            'date': '2024-02-20',
            'status': 'Pending'
        }
        
        # Call find_by_id
        result = repo.find_by_id('TXN-100')
        
        # Verify SELECT was executed with correct ID
        execute_calls = mock_cursor.execute.call_args_list
        select_call = None
        for call in execute_calls:
            if len(call[0]) > 0 and 'SELECT' in str(call[0][0]) and 'WHERE id' in str(call[0][0]):
                select_call = call
                break
        
        assert select_call is not None
        assert 'TXN-100' in str(select_call)
        
        # Verify returned transaction
        assert result is not None
        assert result.id == 'TXN-100'
        assert result.account_id == 'A99999'
        assert result.amount == Decimal('250.00')
    
    @patch('backend.transaction.repository.boto3.session.Session')
    @patch('backend.transaction.repository.SimpleConnectionPool')
    def test_find_by_id_not_found(self, mock_pool_class, mock_boto_session):
        """Test finding a non-existent transaction returns None."""
        from backend.transaction.repository import TransactionRepository
        
        # Setup mocks
        mock_pool, mock_conn, mock_cursor, repo = self._setup_repository_mocks(
            mock_pool_class, mock_boto_session
        )
        
        # Mock fetchone to return None (not found)
        mock_cursor.fetchone.return_value = None
        
        # Call find_by_id
        result = repo.find_by_id('TXN-NOTFOUND')
        
        # Verify result is None
        assert result is None
    
    @patch('backend.transaction.repository.boto3.session.Session')
    @patch('backend.transaction.repository.SimpleConnectionPool')
    def test_find_by_id_database_error(self, mock_pool_class, mock_boto_session):
        """Test find_by_id raises DatabaseError on query failure."""
        from backend.transaction.repository import TransactionRepository
        from backend.transaction.exceptions import DatabaseError
        
        # Setup mocks
        mock_pool, mock_conn, mock_cursor, repo = self._setup_repository_mocks(
            mock_pool_class, mock_boto_session
        )
        
        # Make cursor.execute raise exception on SELECT
        def execute_side_effect(sql, params=None):
            if 'SELECT' in sql and 'WHERE id' in sql:
                raise Exception("Network timeout")
        
        mock_cursor.execute.side_effect = execute_side_effect
        
        # Call find_by_id and expect DatabaseError
        with pytest.raises(DatabaseError, match="Find failed for transaction TXN-ERROR"):
            repo.find_by_id('TXN-ERROR')
    
    @patch('backend.transaction.repository.boto3.session.Session')
    @patch('backend.transaction.repository.SimpleConnectionPool')
    def test_find_all_returns_transactions(self, mock_pool_class, mock_boto_session):
        """Test find_all returns all transactions ordered by date."""
        from backend.transaction.repository import TransactionRepository
        
        # Setup mocks
        mock_pool, mock_conn, mock_cursor, repo = self._setup_repository_mocks(
            mock_pool_class, mock_boto_session
        )
        
        # Mock fetchall to return multiple transactions
        mock_cursor.fetchall.return_value = [
            {
                'id': 'TXN-1',
                'account_id': 'A11111',
                'receiver': 'A22222',
                'transaction': 'Deposit',
                'amount': Decimal('100.00'),
                'date': '2024-01-10',
                'status': 'Completed'
            },
            {
                'id': 'TXN-2',
                'account_id': 'A33333',
                'receiver': 'A44444',
                'transaction': 'Withdrawal',
                'amount': Decimal('50.00'),
                'date': '2024-01-09',
                'status': 'Pending'
            }
        ]
        
        # Call find_all
        results = repo.find_all()
        
        # Verify results
        assert len(results) == 2
        assert results[0].id == 'TXN-1'
        assert results[1].id == 'TXN-2'
        assert results[0].amount == Decimal('100.00')
    
    @patch('backend.transaction.repository.boto3.session.Session')
    @patch('backend.transaction.repository.SimpleConnectionPool')
    def test_find_by_account_ids_with_results(self, mock_pool_class, mock_boto_session):
        """Test finding transactions by multiple account IDs."""
        from backend.transaction.repository import TransactionRepository
        
        # Setup mocks
        mock_pool, mock_conn, mock_cursor, repo = self._setup_repository_mocks(
            mock_pool_class, mock_boto_session
        )
        
        # Mock fetchall to return transactions for multiple accounts
        mock_cursor.fetchall.return_value = [
            {
                'id': 'TXN-A1',
                'account_id': 'A11111',
                'receiver': 'A99999',
                'transaction': 'Deposit',
                'amount': Decimal('200.00'),
                'date': '2024-01-10',
                'status': 'Completed'
            },
            {
                'id': 'TXN-A2',
                'account_id': 'A22222',
                'receiver': 'A88888',
                'transaction': 'Withdrawal',
                'amount': Decimal('150.00'),
                'date': '2024-01-09',
                'status': 'Completed'
            }
        ]
        
        # Call find_by_account_ids
        results = repo.find_by_account_ids(['ACC-111', 'ACC-222'], limit=10, offset=0)
        
        # Verify query was executed with correct placeholders
        execute_calls = mock_cursor.execute.call_args_list
        select_call = None
        for call in execute_calls:
            if len(call[0]) > 0 and 'WHERE account_id IN' in str(call[0][0]):
                select_call = call
                break
        
        assert select_call is not None
        
        # Verify results
        assert len(results) == 2
        assert results[0].id == 'TXN-A1'
        assert results[1].id == 'TXN-A2'
    
    @patch('backend.transaction.repository.boto3.session.Session')
    @patch('backend.transaction.repository.SimpleConnectionPool')
    def test_find_by_account_ids_empty_list(self, mock_pool_class, mock_boto_session):
        """Test finding transactions with empty account_ids list returns empty list."""
        from backend.transaction.repository import TransactionRepository
        
        # Setup mocks
        mock_pool, mock_conn, mock_cursor, repo = self._setup_repository_mocks(
            mock_pool_class, mock_boto_session
        )
        
        # Call with empty list
        results = repo.find_by_account_ids([], limit=10, offset=0)
        
        # Should return empty list without querying database
        assert results == []
    
    @patch('backend.transaction.repository.boto3.session.Session')
    @patch('backend.transaction.repository.SimpleConnectionPool')
    def test_delete_success(self, mock_pool_class, mock_boto_session):
        """Test deleting a transaction successfully."""
        from backend.transaction.repository import TransactionRepository
        
        # Setup mocks
        mock_pool, mock_conn, mock_cursor, repo = self._setup_repository_mocks(
            mock_pool_class, mock_boto_session
        )
        
        # Mock rowcount to indicate 1 row deleted
        mock_cursor.rowcount = 1
        
        # Call delete
        result = repo.delete('TXN-DELETE')
        
        # Verify DELETE was executed
        execute_calls = mock_cursor.execute.call_args_list
        delete_call = None
        for call in execute_calls:
            if len(call[0]) > 0 and 'DELETE FROM transactions' in str(call[0][0]):
                delete_call = call
                break
        
        assert delete_call is not None
        
        # Verify commit was called
        assert mock_conn.commit.called
        
        # Verify result is True (deleted)
        assert result is True
    
    @patch('backend.transaction.repository.boto3.session.Session')
    @patch('backend.transaction.repository.SimpleConnectionPool')
    def test_delete_not_found(self, mock_pool_class, mock_boto_session):
        """Test deleting a non-existent transaction returns False."""
        from backend.transaction.repository import TransactionRepository
        
        # Setup mocks
        mock_pool, mock_conn, mock_cursor, repo = self._setup_repository_mocks(
            mock_pool_class, mock_boto_session
        )
        
        # Mock rowcount to indicate 0 rows deleted
        mock_cursor.rowcount = 0
        
        # Call delete
        result = repo.delete('TXN-NOTFOUND')
        
        # Verify result is False (not found)
        assert result is False
    
    @patch('backend.transaction.repository.boto3.session.Session')
    @patch('backend.transaction.repository.SimpleConnectionPool')
    def test_count_returns_total(self, mock_pool_class, mock_boto_session):
        """Test count returns the total number of transactions."""
        from backend.transaction.repository import TransactionRepository
        
        # Setup mocks
        mock_pool, mock_conn, mock_cursor, repo = self._setup_repository_mocks(
            mock_pool_class, mock_boto_session
        )
        
        # Mock fetchone to return count
        mock_cursor.fetchone.return_value = (42,)
        
        # Call count
        result = repo.count()
        
        # Verify COUNT query was executed
        execute_calls = mock_cursor.execute.call_args_list
        count_call = None
        for call in execute_calls:
            if len(call[0]) > 0 and 'COUNT(*)' in str(call[0][0]):
                count_call = call
                break
        
        assert count_call is not None
        
        # Verify result
        assert result == 42
    
    # Helper method to setup common mocks
    def _setup_repository_mocks(self, mock_pool_class, mock_boto_session):
        """Helper to setup repository with mocked database connection."""
        from backend.transaction.repository import TransactionRepository
        
        # Mock Secrets Manager
        mock_sm_client = MagicMock()
        mock_sm_client.get_secret_value.return_value = {
            'SecretString': 'test-password'
        }
        mock_session = MagicMock()
        mock_session.client.return_value = mock_sm_client
        mock_boto_session.return_value = mock_session
        
        # Mock connection pool
        mock_pool = MagicMock()
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        
        # Setup cursor factory for RealDictCursor
        def cursor_factory_side_effect(cursor_factory=None):
            return mock_cursor
        
        mock_conn.cursor.side_effect = cursor_factory_side_effect
        mock_pool.getconn.return_value = mock_conn
        mock_pool_class.return_value = mock_pool
        
        # Create repository
        repo = TransactionRepository(
            db_host='test-host',
            db_name='test-db',
            db_user='test-user',
            db_password='test-password',
            db_port=5432
        )
        
        # Reset mocks after init (schema creation calls)
        mock_cursor.reset_mock()
        mock_conn.reset_mock()
        
        return mock_pool, mock_conn, mock_cursor, repo
    
    @patch('backend.transaction.repository.boto3.session.Session')
    @patch('backend.transaction.repository.SimpleConnectionPool')
    def test_count_database_error(self, mock_pool_class, mock_boto_session):
        """Test count raises DatabaseError on failure."""
        from backend.transaction.repository import TransactionRepository
        from backend.transaction.exceptions import DatabaseError
        
        # Setup mocks
        mock_pool, mock_conn, mock_cursor, repo = self._setup_repository_mocks(
            mock_pool_class, mock_boto_session
        )
        mock_cursor.execute.side_effect = Exception("DB connection lost")
        
        # Execute & Assert
        with pytest.raises(DatabaseError, match="Count failed"):
            repo.count()
    
    @patch('backend.transaction.repository.boto3.session.Session')
    @patch('backend.transaction.repository.SimpleConnectionPool')
    def test_transaction_exists_found(self, mock_pool_class, mock_boto_session):
        """Test _transaction_exists returns True when transaction found."""
        from backend.transaction.repository import TransactionRepository
        
        # Setup mocks
        mock_pool, mock_conn, mock_cursor, repo = self._setup_repository_mocks(
            mock_pool_class, mock_boto_session
        )
        mock_cursor.fetchone.return_value = (1,)
        
        # Execute
        result = repo._transaction_exists('TXN-123')
        
        # Assert
        assert result is True
    
    @patch('backend.transaction.repository.boto3.session.Session')
    @patch('backend.transaction.repository.SimpleConnectionPool')
    def test_transaction_exists_not_found(self, mock_pool_class, mock_boto_session):
        """Test _transaction_exists returns False when transaction not found."""
        from backend.transaction.repository import TransactionRepository
        
        # Setup mocks
        mock_pool, mock_conn, mock_cursor, repo = self._setup_repository_mocks(
            mock_pool_class, mock_boto_session
        )
        mock_cursor.fetchone.return_value = None
        
        # Execute
        result = repo._transaction_exists('TXN-999')
        
        # Assert
        assert result is False
    
    @patch('backend.transaction.repository.boto3.session.Session')
    @patch('backend.transaction.repository.SimpleConnectionPool')
    def test_transaction_exists_error_returns_false(self, mock_pool_class, mock_boto_session):
        """Test _transaction_exists returns False on database error."""
        from backend.transaction.repository import TransactionRepository
        
        # Setup mocks
        mock_pool, mock_conn, mock_cursor, repo = self._setup_repository_mocks(
            mock_pool_class, mock_boto_session
        )
        mock_cursor.execute.side_effect = Exception("DB error")
        
        # Execute
        result = repo._transaction_exists('TXN-123')
        
        # Assert
        assert result is False
    
    @patch('backend.transaction.repository.boto3.session.Session')
    @patch('backend.transaction.repository.SimpleConnectionPool')
    def test_ensure_connection_healthy(self, mock_pool_class, mock_boto_session):
        """Test _ensure_connection returns same connection when healthy."""
        from backend.transaction.repository import TransactionRepository
        
        # Setup mocks
        mock_pool, mock_conn, mock_cursor, repo = self._setup_repository_mocks(
            mock_pool_class, mock_boto_session
        )
        
        # Create a test connection
        test_conn = MagicMock()
        test_cursor = MagicMock()
        test_conn.cursor.return_value = test_cursor
        
        # Execute
        result = repo._ensure_connection(test_conn)
        
        # Assert - should return same connection
        assert result == test_conn
        test_cursor.execute.assert_called_once_with("SELECT 1")
        test_cursor.close.assert_called_once()
    
    @patch('backend.transaction.repository.boto3.session.Session')
    @patch('backend.transaction.repository.SimpleConnectionPool')
    def test_ensure_connection_bad_gets_new(self, mock_pool_class, mock_boto_session):
        """Test _ensure_connection gets new connection when current is bad."""
        from backend.transaction.repository import TransactionRepository
        
        # Setup initial repo
        mock_pool, mock_conn, mock_cursor, repo = self._setup_repository_mocks(
            mock_pool_class, mock_boto_session
        )
        
        # Setup bad connection that fails
        bad_conn = MagicMock()
        bad_cursor = MagicMock()
        bad_conn.cursor.return_value = bad_cursor
        bad_cursor.execute.side_effect = Exception("Connection lost")
        
        # Setup good replacement connection
        good_conn = MagicMock()
        good_cursor = MagicMock()
        good_conn.cursor.return_value = good_cursor
        mock_pool.getconn.return_value = good_conn
        
        # Execute
        result = repo._ensure_connection(bad_conn)
        
        # Assert - should return new connection
        assert result == good_conn
        mock_pool.putconn.assert_called_with(bad_conn, close=True)
        good_cursor.execute.assert_called_with("SELECT 1")
    
    @patch('backend.transaction.repository.boto3.session.Session')
    @patch('backend.transaction.repository.SimpleConnectionPool')
    def test_ensure_connection_all_bad_raises_error(self, mock_pool_class, mock_boto_session):
        """Test _ensure_connection raises DatabaseError when all connections fail."""
        from backend.transaction.repository import TransactionRepository
        from backend.transaction.exceptions import DatabaseError
        
        # Setup initial repo
        mock_pool, mock_conn, mock_cursor, repo = self._setup_repository_mocks(
            mock_pool_class, mock_boto_session
        )
        
        # Setup bad connection
        bad_conn = MagicMock()
        bad_cursor = MagicMock()
        bad_conn.cursor.return_value = bad_cursor
        bad_cursor.execute.side_effect = Exception("Connection lost")
        
        # Setup new connection that also fails
        new_bad_conn = MagicMock()
        new_bad_cursor = MagicMock()
        new_bad_conn.cursor.return_value = new_bad_cursor
        new_bad_cursor.execute.side_effect = Exception("Still bad")
        mock_pool.getconn.return_value = new_bad_conn
        
        # Execute & Assert
        with pytest.raises(DatabaseError, match="Database connection is not available"):
            repo._ensure_connection(bad_conn)
    
    @patch('backend.transaction.repository.boto3.session.Session')
    @patch('backend.transaction.repository.SimpleConnectionPool')
    def test_close_closes_pool(self, mock_pool_class, mock_boto_session):
        """Test close method closes the connection pool."""
        from backend.transaction.repository import TransactionRepository
        
        # Setup mocks
        mock_pool, mock_conn, mock_cursor, repo = self._setup_repository_mocks(
            mock_pool_class, mock_boto_session
        )
        
        # Execute
        repo.close()
        
        # Assert
        mock_pool.closeall.assert_called_once()
    
    @patch('backend.transaction.repository.boto3.session.Session')
    @patch('backend.transaction.repository.SimpleConnectionPool')
    def test_secrets_manager_resource_not_found(self, mock_pool_class, mock_boto_session):
        """Test Secrets Manager raises DatabaseError on ResourceNotFoundException."""
        from backend.transaction.repository import TransactionRepository
        from backend.transaction.exceptions import DatabaseError
        from botocore.exceptions import ClientError
        
        # Setup
        mock_sm_client = MagicMock()
        mock_session = MagicMock()
        mock_session.client.return_value = mock_sm_client
        mock_boto_session.return_value = mock_session
        
        error_response = {'Error': {'Code': 'ResourceNotFoundException', 'Message': 'Secret not found'}}
        mock_sm_client.get_secret_value.side_effect = ClientError(error_response, 'GetSecretValue')
        
        # Mock pool
        mock_pool_class.return_value = MagicMock()
        
        # Execute & Assert
        with pytest.raises(DatabaseError, match="Secret not found"):
            TransactionRepository(
                db_host='localhost',
                db_port=5432,
                db_name='testdb',
                db_user='testuser',
                db_password_secret_arn='arn:aws:secretsmanager:region:account:secret:test'
            )
    
    @patch('backend.transaction.repository.boto3.session.Session')
    @patch('backend.transaction.repository.SimpleConnectionPool')
    def test_secrets_manager_decryption_failure(self, mock_pool_class, mock_boto_session):
        """Test Secrets Manager raises DatabaseError on DecryptionFailure."""
        from backend.transaction.repository import TransactionRepository
        from backend.transaction.exceptions import DatabaseError
        from botocore.exceptions import ClientError
        
        # Setup
        mock_sm_client = MagicMock()
        mock_session = MagicMock()
        mock_session.client.return_value = mock_sm_client
        mock_boto_session.return_value = mock_session
        
        error_response = {'Error': {'Code': 'DecryptionFailure', 'Message': 'Cannot decrypt'}}
        mock_sm_client.get_secret_value.side_effect = ClientError(error_response, 'GetSecretValue')
        
        mock_pool_class.return_value = MagicMock()
        
        # Execute & Assert
        with pytest.raises(DatabaseError, match="Cannot decrypt secret - check KMS permissions"):
            TransactionRepository(
                db_host='localhost',
                db_port=5432,
                db_name='testdb',
                db_user='testuser',
                db_password_secret_arn='arn:aws:secretsmanager:region:account:secret:test'
            )
    
    @patch('backend.transaction.repository.boto3.session.Session')
    @patch('backend.transaction.repository.SimpleConnectionPool')
    def test_secrets_manager_invalid_request(self, mock_pool_class, mock_boto_session):
        """Test Secrets Manager raises DatabaseError on InvalidRequestException."""
        from backend.transaction.repository import TransactionRepository
        from backend.transaction.exceptions import DatabaseError
        from botocore.exceptions import ClientError
        
        # Setup
        mock_sm_client = MagicMock()
        mock_session = MagicMock()
        mock_session.client.return_value = mock_sm_client
        mock_boto_session.return_value = mock_session
        
        error_response = {'Error': {'Code': 'InvalidRequestException', 'Message': 'Invalid request'}}
        mock_sm_client.get_secret_value.side_effect = ClientError(error_response, 'GetSecretValue')
        
        mock_pool_class.return_value = MagicMock()
        
        # Execute & Assert
        with pytest.raises(DatabaseError, match="Invalid request to Secrets Manager"):
            TransactionRepository(
                db_host='localhost',
                db_port=5432,
                db_name='testdb',
                db_user='testuser',
                db_password_secret_arn='arn:aws:secretsmanager:region:account:secret:test'
            )
    
    @patch('backend.transaction.repository.boto3.session.Session')
    @patch('backend.transaction.repository.SimpleConnectionPool')
    def test_secrets_manager_invalid_parameter(self, mock_pool_class, mock_boto_session):
        """Test Secrets Manager raises DatabaseError on InvalidParameterException."""
        from backend.transaction.repository import TransactionRepository
        from backend.transaction.exceptions import DatabaseError
        from botocore.exceptions import ClientError
        
        # Setup
        mock_sm_client = MagicMock()
        mock_session = MagicMock()
        mock_session.client.return_value = mock_sm_client
        mock_boto_session.return_value = mock_session
        
        error_response = {'Error': {'Code': 'InvalidParameterException', 'Message': 'Invalid param'}}
        mock_sm_client.get_secret_value.side_effect = ClientError(error_response, 'GetSecretValue')
        
        mock_pool_class.return_value = MagicMock()
        
        # Execute & Assert
        with pytest.raises(DatabaseError, match="Invalid parameter"):
            TransactionRepository(
                db_host='localhost',
                db_port=5432,
                db_name='testdb',
                db_user='testuser',
                db_password_secret_arn='arn:aws:secretsmanager:region:account:secret:test'
            )
    
    @patch('backend.transaction.repository.boto3.session.Session')
    @patch('backend.transaction.repository.SimpleConnectionPool')
    def test_secrets_manager_internal_service_error(self, mock_pool_class, mock_boto_session):
        """Test Secrets Manager raises DatabaseError on InternalServiceError."""
        from backend.transaction.repository import TransactionRepository
        from backend.transaction.exceptions import DatabaseError
        from botocore.exceptions import ClientError
        
        # Setup
        mock_sm_client = MagicMock()
        mock_session = MagicMock()
        mock_session.client.return_value = mock_sm_client
        mock_boto_session.return_value = mock_session
        
        error_response = {'Error': {'Code': 'InternalServiceError', 'Message': 'Internal error'}}
        mock_sm_client.get_secret_value.side_effect = ClientError(error_response, 'GetSecretValue')
        
        mock_pool_class.return_value = MagicMock()
        
        # Execute & Assert
        with pytest.raises(DatabaseError, match="Secrets Manager internal error - try again"):
            TransactionRepository(
                db_host='localhost',
                db_port=5432,
                db_name='testdb',
                db_user='testuser',
                db_password_secret_arn='arn:aws:secretsmanager:region:account:secret:test'
            )
    
    @patch('backend.transaction.repository.boto3.session.Session')
    @patch('backend.transaction.repository.SimpleConnectionPool')
    def test_secrets_manager_generic_client_error(self, mock_pool_class, mock_boto_session):
        """Test Secrets Manager raises DatabaseError on generic ClientError."""
        from backend.transaction.repository import TransactionRepository
        from backend.transaction.exceptions import DatabaseError
        from botocore.exceptions import ClientError
        
        # Setup
        mock_sm_client = MagicMock()
        mock_session = MagicMock()
        mock_session.client.return_value = mock_sm_client
        mock_boto_session.return_value = mock_session
        
        error_response = {'Error': {'Code': 'SomeOtherError', 'Message': 'Unknown error'}}
        mock_sm_client.get_secret_value.side_effect = ClientError(error_response, 'GetSecretValue')
        
        mock_pool_class.return_value = MagicMock()
        
        # Execute & Assert
        with pytest.raises(DatabaseError, match="Failed to retrieve secret"):
            TransactionRepository(
                db_host='localhost',
                db_port=5432,
                db_name='testdb',
                db_user='testuser',
                db_password_secret_arn='arn:aws:secretsmanager:region:account:secret:test'
            )
    
    @patch('backend.transaction.repository.boto3.session.Session')
    @patch('backend.transaction.repository.SimpleConnectionPool')
    def test_secrets_manager_unexpected_exception(self, mock_pool_class, mock_boto_session):
        """Test Secrets Manager raises DatabaseError on unexpected exception."""
        from backend.transaction.repository import TransactionRepository
        from backend.transaction.exceptions import DatabaseError
        
        # Setup
        mock_sm_client = MagicMock()
        mock_session = MagicMock()
        mock_session.client.return_value = mock_sm_client
        mock_boto_session.return_value = mock_session
        mock_sm_client.get_secret_value.side_effect = Exception("Unexpected error")
        
        mock_pool_class.return_value = MagicMock()
        
        # Execute & Assert
        with pytest.raises(DatabaseError, match="Secret retrieval failed"):
            TransactionRepository(
                db_host='localhost',
                db_port=5432,
                db_name='testdb',
                db_user='testuser',
                db_password_secret_arn='arn:aws:secretsmanager:region:account:secret:test'
            )
    
    @patch('backend.transaction.repository.boto3.session.Session')
    @patch('backend.transaction.repository.SimpleConnectionPool')
    def test_secrets_manager_json_with_password_key(self, mock_pool_class, mock_boto_session):
        """Test Secrets Manager correctly parses JSON with 'password' key."""
        from backend.transaction.repository import TransactionRepository
        
        # Setup
        mock_sm_client = MagicMock()
        mock_session = MagicMock()
        mock_session.client.return_value = mock_sm_client
        mock_boto_session.return_value = mock_session
        mock_sm_client.get_secret_value.return_value = {
            'SecretString': '{"username": "admin", "password": "secret123"}'
        }
        
        mock_pool_class.return_value = MagicMock()
        
        # Execute
        repo = TransactionRepository(
            db_host='localhost',
            db_port=5432,
            db_name='testdb',
            db_user='testuser',
            db_password_secret_arn='arn:aws:secretsmanager:region:account:secret:test'
        )
        
        # Assert - repository should be created with password extracted
        assert repo.db_password == 'secret123'
    
    @patch('backend.transaction.repository.boto3.session.Session')
    @patch('backend.transaction.repository.SimpleConnectionPool')
    def test_secrets_manager_json_with_db_password_key(self, mock_pool_class, mock_boto_session):
        """Test Secrets Manager correctly parses JSON with 'db_password' key."""
        from backend.transaction.repository import TransactionRepository
        
        # Setup
        mock_sm_client = MagicMock()
        mock_session = MagicMock()
        mock_session.client.return_value = mock_sm_client
        mock_boto_session.return_value = mock_session
        mock_sm_client.get_secret_value.return_value = {
            'SecretString': '{"username": "admin", "db_password": "secret456"}'
        }
        
        mock_pool_class.return_value = MagicMock()
        
        # Execute
        repo = TransactionRepository(
            db_host='localhost',
            db_port=5432,
            db_name='testdb',
            db_user='testuser',
            db_password_secret_arn='arn:aws:secretsmanager:region:account:secret:test'
        )
        
        # Assert
        assert repo.db_password == 'secret456'
    
    @patch('backend.transaction.repository.boto3.session.Session')
    @patch('backend.transaction.repository.SimpleConnectionPool')
    def test_secrets_manager_json_without_password_key_raises_error(self, mock_pool_class, mock_boto_session):
        """Test Secrets Manager raises error when JSON lacks password key."""
        from backend.transaction.repository import TransactionRepository
        from backend.transaction.exceptions import DatabaseError
        
        # Setup
        mock_sm_client = MagicMock()
        mock_session = MagicMock()
        mock_session.client.return_value = mock_sm_client
        mock_boto_session.return_value = mock_session
        mock_sm_client.get_secret_value.return_value = {
            'SecretString': '{"username": "admin", "other_field": "value"}'
        }
        
        mock_pool_class.return_value = MagicMock()
        
        # Execute & Assert
        with pytest.raises(DatabaseError, match="Expected 'password' key in secret dict"):
            TransactionRepository(
                db_host='localhost',
                db_port=5432,
                db_name='testdb',
                db_user='testuser',
                db_password_secret_arn='arn:aws:secretsmanager:region:account:secret:test'
            )
    
    @patch('backend.transaction.repository.boto3.session.Session')
    @patch('backend.transaction.repository.SimpleConnectionPool')
    def test_secrets_manager_plain_string_not_json(self, mock_pool_class, mock_boto_session):
        """Test Secrets Manager returns plain string when not valid JSON."""
        from backend.transaction.repository import TransactionRepository
        
        # Setup
        mock_sm_client = MagicMock()
        mock_session = MagicMock()
        mock_session.client.return_value = mock_sm_client
        mock_boto_session.return_value = mock_session
        mock_sm_client.get_secret_value.return_value = {
            'SecretString': 'plain-password-string'
        }
        
        mock_pool_class.return_value = MagicMock()
        
        # Execute
        repo = TransactionRepository(
            db_host='localhost',
            db_port=5432,
            db_name='testdb',
            db_user='testuser',
            db_password_secret_arn='arn:aws:secretsmanager:region:account:secret:test'
        )
        
        # Assert
        assert repo.db_password == 'plain-password-string'
