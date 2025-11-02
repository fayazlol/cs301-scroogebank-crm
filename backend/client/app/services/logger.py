"""
Logging abstraction following Interface Segregation Principle.
Separates logging concerns from business logic.
"""
from abc import ABC, abstractmethod
from typing import Optional, Dict, Any


class ClientLogger(ABC):
    """
    Abstract interface for client action logging.
    
    Follows Interface Segregation Principle:
    - Clients depend only on the logging methods they need
    - Can have multiple implementations (file, database, cloud, null)
    """
    
    @abstractmethod
    def log_client_action(
        self,
        action: str,
        client_id: str,
        agent_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Log a client-related action.
        
        Args:
            action: Action type (CREATE_CLIENT, UPDATE_CLIENT, etc.)
            client_id: Client identifier
            agent_id: Agent identifier (optional)
            details: Additional details to log (optional)
        """
        pass


class NullClientLogger(ClientLogger):
    """
    Null Object Pattern implementation of ClientLogger.
    Does nothing but satisfies the interface.
    
    Used as placeholder until logging service is implemented.
    """
    
    def log_client_action(
        self,
        action: str,
        client_id: str,
        agent_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ) -> None:
        """No-op implementation - placeholder for future logging"""
        pass


# Singleton instance for placeholder
_placeholder_logger = NullClientLogger()


def get_client_logger() -> ClientLogger:
    """
    Factory function to get client logger instance.
    
    Follows Dependency Inversion Principle:
    - Returns abstraction (ClientLogger), not concrete implementation
    - Can be easily swapped with real implementation later
    
    Returns:
        ClientLogger: Logger instance (currently NullClientLogger)
    """
    # TODO: Replace with actual logging service when Feature 3 is implemented
    # return FileClientLogger() or DatabaseClientLogger() or CloudWatchClientLogger()
    return _placeholder_logger

