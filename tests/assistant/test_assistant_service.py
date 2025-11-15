"""Unit tests for Assistant Service (Chatbot Lambda)."""
import pytest
from unittest.mock import Mock, patch, MagicMock
import os


@pytest.fixture
def mock_genai_client():
    """Mock Google Gemini client."""
    mock_client = Mock()
    mock_chat = Mock()
    mock_response = Mock()
    mock_response.text = "This is a test response from the assistant."
    mock_chat.send_message.return_value = mock_response
    mock_client.chats.create.return_value = mock_chat
    return mock_client


@pytest.fixture
def assistant_service(mock_genai_client):
    """Create AssistantService with mocked Gemini client."""
    with patch.dict(os.environ, {'GOOGLE_API_KEY': 'test-api-key'}):
        with patch('backend.assistant.assistant_service.genai.Client', return_value=mock_genai_client):
            from backend.assistant.assistant_service import AssistantService
            service = AssistantService()
            service.client = mock_genai_client
            return service


class TestAssistantService:
    """Test assistant chatbot service."""
    
    def test_process_query_success(self, assistant_service, mock_genai_client):
        """Test successful query processing."""
        # Act
        response = assistant_service.process_query(
            query="How do I create a new client?",
            user_role="agent"
        )
        
        # Assert
        assert response == "This is a test response from the assistant."
        mock_genai_client.chats.create.assert_called_once()
    
    def test_process_query_with_role(self, assistant_service, mock_genai_client):
        """Test query processing includes role context."""
        # Act
        assistant_service.process_query(
            query="Show me the dashboard",
            user_role="admin"
        )
        
        # Assert
        mock_genai_client.chats.create.assert_called_once()
        call_kwargs = mock_genai_client.chats.create.call_args[1]
        assert "admin" in call_kwargs['config'].system_instruction.upper() or "ADMIN" in call_kwargs['config'].system_instruction.upper()
    
    def test_process_query_with_conversation_history(self, assistant_service, mock_genai_client):
        """Test query processing with conversation history."""
        # Arrange
        conversation_history = [
            {"role": "user", "content": "What is a client?"},
            {"role": "assistant", "content": "A client is a bank customer."}
        ]
        
        # Act
        response = assistant_service.process_query(
            query="How do I add one?",
            user_role="agent",
            conversation_history=conversation_history
        )
        
        # Assert
        assert response == "This is a test response from the assistant."
    
    def test_process_query_error_handling(self, assistant_service, mock_genai_client):
        """Test error handling when Gemini API fails."""
        # Arrange
        mock_genai_client.chats.create.side_effect = Exception("API Error")
        
        # Act
        response = assistant_service.process_query(
            query="Test query",
            user_role="agent"
        )
        
        # Assert
        assert "trouble processing your request" in response
    
    def test_health_check_healthy(self, assistant_service):
        """Test health check when service is healthy."""
        # Act
        health = assistant_service.health_check()
        
        # Assert
        assert health["status"] == "healthy"
        assert "model" in health
        assert "temperature" in health
    
    def test_health_check_unhealthy(self, assistant_service):
        """Test health check when client is not initialized."""
        # Arrange
        assistant_service.client = None
        
        # Act
        health = assistant_service.health_check()
        
        # Assert
        assert health["status"] == "unhealthy"
        assert "not initialized" in health["message"]


class TestAssistantLambdaHandler:
    """Test Lambda handler for assistant service."""
    
    @patch('backend.assistant.lambda_handler.get_assistant_service')
    def test_lambda_handler_success(self, mock_get_service):
        """Test successful Lambda invocation."""
        from backend.assistant.lambda_handler import lambda_handler
        
        # Arrange
        mock_service = Mock()
        mock_service.process_query.return_value = "Test response"
        mock_get_service.return_value = mock_service
        
        event = {
            "httpMethod": "POST",
            "path": "/api/assistant/query",
            "body": '{"query": "How do I create a client?", "user_role": "agent"}'
        }
        
        # Act
        response = lambda_handler(event, None)
        
        # Assert
        assert response["statusCode"] == 200
        assert "Test response" in response["body"]
    
    @patch('backend.assistant.lambda_handler.get_assistant_service')
    def test_lambda_handler_missing_query(self, mock_get_service):
        """Test Lambda handler with missing query."""
        from backend.assistant.lambda_handler import lambda_handler
        
        # Arrange
        mock_service = Mock()
        mock_get_service.return_value = mock_service
        
        event = {
            "httpMethod": "POST",
            "path": "/api/assistant/query",
            "body": '{"user_role": "agent"}'
        }
        
        # Act
        response = lambda_handler(event, None)
        
        # Assert
        assert response["statusCode"] == 400
