"""
Verification Strategy Pattern.
Allows different verification methods to be used interchangeably.
"""
import os
import json
import boto3
from abc import ABC, abstractmethod
from typing import Optional, Dict, Any
from datetime import datetime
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
    def send_verification_request(self, client_id: str, client_email: str, client_name: str) -> bool:
        """
        Send verification request to client.
        
        Args:
            client_id: Client identifier
            client_email: Client email address
            client_name: Client full name
            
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
    Default verification strategy with SQS email notification.
    
    Sends emails via SQS queue to decouple email sending from business logic.
    """
    
    def __init__(self):
        """Initialize SQS client and queue URL from environment"""
        self.sqs = boto3.client('sqs', region_name=os.getenv('AWS_REGION', 'ap-southeast-1'))
        self.email_queue_url = os.getenv('EMAIL_QUEUE_URL')
        self.login_url = os.getenv('LOGIN_URL', 'https://crm.itsag1t3.com')
        self.project_name = os.getenv('PROJECT_NAME', 'scrooge-crm')
        self.environment = os.getenv('ENVIRONMENT', 'dev')
    
    def send_verification_request(self, client_id: str, client_email: str, client_name: str) -> bool:
        """
        Send verification email via SQS queue.
        
        Args:
            client_id: Client identifier
            client_email: Client email address
            client_name: Client full name
            
        Returns:
            bool: True if email queued successfully
        """
        if not self.email_queue_url:
            print(f"[WARNING] EMAIL_QUEUE_URL not set, skipping email")
            return False
        
        try:
            template_name = f"{self.project_name}-client-verified-{self.environment}"
            message = {
                'to': client_email,
                'template': template_name,
                'templateData': {
                    'clientName': client_name,
                    'accountNumber': client_id,
                    'verifiedDate': datetime.now().strftime('%Y-%m-%d'),
                    'loginUrl': self.login_url,
                    'year': str(datetime.now().year)
                }
            }
            
            response = self.sqs.send_message(
                QueueUrl=self.email_queue_url,
                MessageBody=json.dumps(message)
            )
            
            print(f"[INFO] Verification email queued for client {client_id}, MessageId: {response['MessageId']}")
            return True
            
        except Exception as e:
            print(f"[ERROR] Failed to queue verification email for client {client_id}: {str(e)}")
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


class EmailNotificationMixin:
    """
    Mixin for sending email notifications for CRUD operations.
    
    Provides reusable email sending functionality for all client operations.
    """
    
    def __init__(self):
        """Initialize SQS client and configuration"""
        self.sqs = boto3.client('sqs', region_name=os.getenv('AWS_REGION', 'ap-southeast-1'))
        self.email_queue_url = os.getenv('EMAIL_QUEUE_URL')
        self.login_url = os.getenv('LOGIN_URL', 'https://crm.itsag1t3.com')
        self.project_name = os.getenv('PROJECT_NAME', 'scrooge-crm')
        self.environment = os.getenv('ENVIRONMENT', 'dev')
    
    def send_welcome_email(self, client_id: str, client_email: str, client_name: str) -> bool:
        """
        Send welcome email when client is created.
        
        Args:
            client_id: Client identifier
            client_email: Client email address
            client_name: Client full name
            
        Returns:
            bool: True if email queued successfully
        """
        if not self.email_queue_url:
            print(f"[WARNING] EMAIL_QUEUE_URL not set, skipping welcome email")
            return False
        
        try:
            template_name = f"{self.project_name}-client-welcome-{self.environment}"
            message = {
                'to': client_email,
                'template': template_name,
                'templateData': {
                    'clientName': client_name,
                    'loginUrl': self.login_url,
                    'year': str(datetime.now().year)
                }
            }
            
            response = self.sqs.send_message(
                QueueUrl=self.email_queue_url,
                MessageBody=json.dumps(message)
            )
            
            print(f"[INFO] Welcome email queued for client {client_id}, MessageId: {response['MessageId']}")
            return True
            
        except Exception as e:
            print(f"[ERROR] Failed to queue welcome email for client {client_id}: {str(e)}")
            return False
    
    def send_update_email(self, client_id: str, client_email: str, client_name: str, agent_id: str) -> bool:
        """
        Send notification email when client information is updated.
        
        Args:
            client_id: Client identifier
            client_email: Client email address
            client_name: Client full name
            agent_id: Agent who made the update
            
        Returns:
            bool: True if email queued successfully
        """
        if not self.email_queue_url:
            print(f"[WARNING] EMAIL_QUEUE_URL not set, skipping update email")
            return False
        
        try:
            template_name = f"{self.project_name}-client-updated-{self.environment}"
            message = {
                'to': client_email,
                'template': template_name,
                'templateData': {
                    'clientName': client_name,
                    'updateDate': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'agentId': agent_id,
                    'loginUrl': self.login_url,
                    'year': str(datetime.now().year)
                }
            }
            
            response = self.sqs.send_message(
                QueueUrl=self.email_queue_url,
                MessageBody=json.dumps(message)
            )
            
            print(f"[INFO] Update notification email queued for client {client_id}, MessageId: {response['MessageId']}")
            return True
            
        except Exception as e:
            print(f"[ERROR] Failed to queue update email for client {client_id}: {str(e)}")
            return False
    
    def send_deletion_email(self, client_id: str, client_email: str, client_name: str) -> bool:
        """
        Send notification email when client account is deactivated.
        
        Args:
            client_id: Client identifier
            client_email: Client email address
            client_name: Client full name
            
        Returns:
            bool: True if email queued successfully
        """
        if not self.email_queue_url:
            print(f"[WARNING] EMAIL_QUEUE_URL not set, skipping deletion email")
            return False
        
        try:
            template_name = f"{self.project_name}-client-deleted-{self.environment}"
            message = {
                'to': client_email,
                'template': template_name,
                'templateData': {
                    'clientName': client_name,
                    'accountNumber': client_id,
                    'deleteDate': datetime.now().strftime('%Y-%m-%d'),
                    'year': str(datetime.now().year)
                }
            }
            
            response = self.sqs.send_message(
                QueueUrl=self.email_queue_url,
                MessageBody=json.dumps(message)
            )
            
            print(f"[INFO] Deletion notification email queued for client {client_id}, MessageId: {response['MessageId']}")
            return True
            
        except Exception as e:
            print(f"[ERROR] Failed to queue deletion email for client {client_id}: {str(e)}")
            return False


