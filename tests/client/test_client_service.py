"""Unit tests for Client Service."""
import pytest
from unittest.mock import Mock
from enum import Enum

# Define enums locally to avoid importing backend.client.app which triggers DB connection
class VerificationStatus(str, Enum):
    """Client verification status - duplicated from backend to avoid import issues."""
    PENDING = "Pending"
    VERIFIED = "Verified"
    REJECTED = "Rejected"


class TestClientServiceCreate:
    """Test client creation functionality."""
    
    def test_create_client_success(self, client_service, mock_repository, sample_client_create, sample_client_response):
        """Test successful client creation."""
        # Arrange
        mock_repository.create.return_value = sample_client_response
        
        # Act
        result = client_service.create_client(sample_client_create)
        
        # Assert
        assert result.client_id == "client123"
        assert result.email == "john.doe@example.com"
        mock_repository.create.assert_called_once_with(sample_client_create)
    
    def test_create_client_calls_repository(self, client_service, mock_repository, sample_client_create):
        """Test that create_client delegates to repository."""
        # Act
        client_service.create_client(sample_client_create)
        
        # Assert
        mock_repository.create.assert_called_once()


class TestClientServiceRead:
    """Test client read operations."""
    
    def test_get_client_by_id_success(self, client_service, mock_repository, sample_client_response):
        """Test getting client by ID when client exists."""
        # Arrange
        mock_repository.get_by_id.return_value = sample_client_response
        
        # Act
        result = client_service.get_client("client123")
        
        # Assert
        assert result == sample_client_response
        mock_repository.get_by_id.assert_called_once_with("client123")
    
    def test_get_client_by_id_not_found(self, client_service, mock_repository):
        """Test getting client by ID when client doesn't exist."""
        # Arrange
        mock_repository.get_by_id.return_value = None
        
        # Act
        result = client_service.get_client("nonexistent")
        
        # Assert
        assert result is None
        mock_repository.get_by_id.assert_called_once_with("nonexistent")
    
    def test_get_clients_by_agent(self, client_service, mock_repository, sample_client_response):
        """Test getting all clients for a specific agent."""
        # Arrange
        mock_repository.get_by_agent.return_value = [sample_client_response]
        
        # Act
        result = client_service.get_clients_by_agent("agent123")
        
        # Assert
        assert len(result) == 1
        assert result[0] == sample_client_response
        mock_repository.get_by_agent.assert_called_once_with("agent123")
    
    def test_get_all_clients(self, client_service, mock_repository, sample_client_response):
        """Test getting all clients with pagination."""
        # Arrange
        mock_repository.get_all.return_value = [sample_client_response]
        
        # Act
        result = client_service.get_all_clients(skip=0, limit=10)
        
        # Assert
        assert len(result) == 1
        mock_repository.get_all.assert_called_once_with(skip=0, limit=10)


class TestClientServiceUpdate:
    """Test client update operations."""
    
    def test_update_verification_status_success(self, client_service, mock_repository, sample_client_response):
        """Test successful verification status update."""
        # Arrange
        mock_repository.get_by_id.return_value = sample_client_response
        updated_client = sample_client_response.model_copy()
        updated_client.verification_status = VerificationStatus.VERIFIED
        mock_repository.update.return_value = updated_client
        
        # Act
        result = client_service.update_verification_status("client123", VerificationStatus.VERIFIED)
        
        # Assert
        assert result.verification_status == VerificationStatus.VERIFIED
        mock_repository.get_by_id.assert_called_once_with("client123")
        mock_repository.update.assert_called_once()


class TestClientServiceDelete:
    """Test client deletion operations."""
    
    def test_delete_client_success(self, client_service, mock_repository):
        """Test successful client deletion."""
        # Arrange
        mock_repository.delete.return_value = True
        
        # Act
        result = client_service.delete_client("client123")
        
        # Assert
        assert result is True
        mock_repository.delete.assert_called_once_with("client123")
    
    def test_delete_client_not_found(self, client_service, mock_repository):
        """Test deleting non-existent client."""
        # Arrange
        mock_repository.delete.return_value = False
        
        # Act
        result = client_service.delete_client("nonexistent")
        
        # Assert
        assert result is False
