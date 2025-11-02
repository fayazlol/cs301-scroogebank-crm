"""
Verification Strategy Pattern.
Allows different verification methods to be used interchangeably.
"""
from abc import ABC, abstractmethod
from typing import Optional, Dict, Any
from app.models.client import ClientResponse
from app.models.enums import VerificationStatus


class VerificationStrategy(ABC):
    """
    Abstract verification strategy.
    
    Follows Strategy Pattern and Open/Closed Principle:
    - New verification methods can be added without modifying existing code
    - Strategies are interchangeable
    """
    
    @abstractmethod
    def send_verification_request(self, client_id: str) -> bool:
        """
        Send verification request to client.
        
        Args:
            client_id: Client identifier
            
        Returns:
            bool: True if request sent successfully
        """
        pass
    
    @abstractmethod
    def process_documents(
        self, 
        client_id: str, 
        documents: Optional[Dict[str, Any]]
    ) -> bool:
        """
        Process and store client documents.
        
        Args:
            client_id: Client identifier
            documents: Document data (NRIC, etc.)
            
        Returns:
            bool: True if documents processed successfully
        """
        pass
    
    @abstractmethod
    def validate_documents(
        self,
        client_id: str,
        client_info: ClientResponse,
        documents: Optional[Dict[str, Any]]
    ) -> VerificationStatus:
        """
        Validate documents against client information.
        
        Args:
            client_id: Client identifier
            client_info: Client information
            documents: Document data to validate
            
        Returns:
            VerificationStatus: Verification result (VERIFIED, REJECTED, PENDING)
        """
        pass


class DefaultVerificationStrategy(VerificationStrategy):
    """
    Default/Placeholder verification strategy implementation.
    
    This is a placeholder implementation for the verification workflow.
    In production, this would be replaced with actual verification logic.
    """
    
    def send_verification_request(self, client_id: str) -> bool:
        """
        Placeholder: Send verification request to client.
        
        TODO: Implement actual verification request sending
        - Send email/SMS to client
        - Generate verification link
        - Store request in database
        """
        # Placeholder implementation
        return True
    
    def process_documents(
        self, 
        client_id: str, 
        documents: Optional[Dict[str, Any]]
    ) -> bool:
        """
        Placeholder: Process and store client documents (NRIC, etc.).
        
        TODO: Implement actual document processing
        - Upload documents to S3/storage
        - Extract data from documents
        - Store document metadata
        """
        # Placeholder implementation
        return True
    
    def validate_documents(
        self,
        client_id: str,
        client_info: ClientResponse,
        documents: Optional[Dict[str, Any]]
    ) -> VerificationStatus:
        """
        Placeholder: Validate documents against client information.
        
        TODO: Implement actual document validation
        - Compare document data with client info (name, DOB, etc.)
        - Run OCR/ML validation if needed
        - Check document authenticity
        - Return appropriate verification status
        """
        # Placeholder: Always returns VERIFIED for now
        # In production, this would perform actual validation
        return VerificationStatus.VERIFIED

