"""
Verification Strategy Pattern.
Allows different verification methods to be used interchangeably.
"""
from abc import ABC, abstractmethod
from typing import Optional, Dict, Any
import boto3
import json
import os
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
    Default verification strategy implementation with SQS email notification.
    
    Sends verification emails via SQS queue to decouple email sending.
    """
    
    def __init__(self):
        """Initialize SQS client for email notifications"""
        self.sqs = boto3.client('sqs', region_name=os.getenv('AWS_REGION'))
        self.email_queue_url = os.getenv('EMAIL_QUEUE_URL')
    
    def send_verification_request(self, client_id: str) -> bool:
        """
        Send verification request email to client via SQS queue.
        
        Args:
            client_id: Client identifier
            
        Returns:
            bool: True if message sent to queue successfully
        """
        if not self.email_queue_url:
            print(f"[WARNING] EMAIL_QUEUE_URL not set. Skipping email for client {client_id}")
            return False
        
        try:
            # Send email message to SQS queue
            message = {
                'template': 'client-verified',
                'to_email': 'placeholder@example.com',  # Will be replaced with actual client email
                'data': {
                    'client_id': client_id,
                    'verification_url': f'https://crm.itsag1t3.com/verify/{client_id}'
                }
            }
            
            self.sqs.send_message(
                QueueUrl=self.email_queue_url,
                MessageBody=json.dumps(message)
            )
            
            print(f"[INFO] Verification email queued for client {client_id}")
            return True
            
        except Exception as e:
            print(f"[ERROR] Failed to queue verification email: {str(e)}")
            return False
    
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

