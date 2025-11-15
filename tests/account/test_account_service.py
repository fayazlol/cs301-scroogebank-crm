"""Unit tests for Account Service."""
import pytest
from unittest.mock import Mock, patch
from decimal import Decimal


class TestAccountServiceCreate:
    """Test account creation functionality."""
    
    def test_create_account_success(self, account_service, mock_repository, mock_logger, sample_account_create, sample_account_db, sample_token_payload):
        """Test successful account creation."""
        # Arrange
        mock_repository.create.return_value = sample_account_db
        
        # Act
        result = account_service.create_account(sample_account_create, sample_token_payload)
        
        # Assert
        assert result.account_id == "ACC123456"
        assert result.client_id == "client123"
        mock_repository.create.assert_called_once_with(
            account_data=sample_account_create,
            preferred_username=sample_token_payload.preferred_username
        )
        mock_logger.log_account_action.assert_called_once()
    
    def test_create_account_logs_action(self, account_service, mock_repository, mock_logger, sample_account_create, sample_account_db, sample_token_payload):
        """Test that account creation is logged."""
        # Arrange
        mock_repository.create.return_value = sample_account_db
        
        # Act
        account_service.create_account(sample_account_create, sample_token_payload)
        
        # Assert
        mock_logger.log_account_action.assert_called_once()
        call_args = mock_logger.log_account_action.call_args
        assert call_args[1]["action"] == "CREATE_ACCOUNT"
        assert call_args[1]["account_id"] == "ACC123456"


class TestAccountServiceRead:
    """Test account read operations."""
    
    def test_get_account_by_id(self, account_service, mock_repository, sample_account_db):
        """Test getting account by ID."""
        # Arrange
        mock_repository.get_by_id.return_value = sample_account_db
        
        # Act
        result = account_service.get_account_by_id("ACC123456")
        
        # Assert
        assert result is not None
        assert result.account_id == "ACC123456"
        mock_repository.get_by_id.assert_called_once_with("ACC123456")
    
    def test_get_account_by_id_not_found(self, account_service, mock_repository):
        """Test getting non-existent account."""
        # Arrange
        mock_repository.get_by_id.return_value = None
        
        # Act
        result = account_service.get_account_by_id("nonexistent")
        
        # Assert
        assert result is None
    
    def test_get_account_by_client_id(self, account_service, mock_repository, sample_account_db):
        """Test getting account by client ID."""
        # Arrange
        mock_repository.get_by_client_id.return_value = sample_account_db
        
        # Act
        result = account_service.get_account_by_client_id("client123")
        
        # Assert
        assert result is not None
        assert result.client_id == "client123"
    
    def test_get_accounts_by_agent(self, account_service, mock_repository, sample_account_db):
        """Test getting all accounts for an agent."""
        # Arrange
        mock_repository.get_by_agent.return_value = [sample_account_db]
        
        # Act
        result = account_service.get_accounts_by_agent("agent1")
        
        # Assert
        assert len(result) == 1
        assert result[0].created_by == "agent1"
    
    def test_get_all_accounts(self, account_service, mock_repository, sample_account_db):
        """Test getting all accounts with pagination."""
        # Arrange
        mock_repository.get_all.return_value = [sample_account_db]
        
        # Act
        result = account_service.get_all_accounts(skip=0, limit=100)
        
        # Assert
        assert len(result) == 1
        mock_repository.get_all.assert_called_once_with(skip=0, limit=100)


class TestAccountServiceDelete:
    """Test account deletion operations."""
    
    def test_delete_account_success(self, account_service, mock_repository, mock_logger):
        """Test successful account deletion."""
        # Arrange
        mock_repository.delete.return_value = True
        
        # Act
        result = account_service.delete_account("ACC123456", user_id="user123", user_name="agent1")
        
        # Assert
        assert result is True
        mock_repository.delete.assert_called_once_with("ACC123456")
        mock_logger.log_account_action.assert_called_once()
    
    def test_delete_account_not_found(self, account_service, mock_repository, mock_logger):
        """Test deleting non-existent account."""
        # Arrange
        mock_repository.delete.return_value = False
        
        # Act
        result = account_service.delete_account("nonexistent")
        
        # Assert
        assert result is False
        mock_logger.log_account_action.assert_not_called()
    
    def test_delete_account_logs_action(self, account_service, mock_repository, mock_logger):
        """Test that account deletion is logged."""
        # Arrange
        mock_repository.delete.return_value = True
        
        # Act
        account_service.delete_account("ACC123456", user_id="user123", user_name="agent1")
        
        # Assert
        call_args = mock_logger.log_account_action.call_args
        assert call_args[1]["action"] == "DELETE_ACCOUNT"
        assert call_args[1]["account_id"] == "ACC123456"
