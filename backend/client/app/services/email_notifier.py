"""
Email notification service for client operations.

Handles sending email notifications via SQS queue for client CRUD operations.
Follows Single Responsibility Principle by separating email concerns from business logic.
"""
import os
import json
import boto3
import logging
from datetime import datetime
from typing import Optional

logger = logging.getLogger(__name__)


class EmailNotifier:
    """
    Service for sending email notifications via SQS queue.
    
    Sends emails asynchronously by queuing messages to SQS, which are then
    processed by a Lambda function that sends emails via AWS SES.
    """
    
    def __init__(
        self,
        sqs_client: Optional[boto3.client] = None,
        email_queue_url: Optional[str] = None,
        login_url: Optional[str] = None,
        project_name: Optional[str] = None,
        environment: Optional[str] = None,
        aws_region: Optional[str] = None
    ):
        """
        Initialize email notifier with SQS client and configuration.
        
        Args:
            sqs_client: Boto3 SQS client (defaults to creating new client)
            email_queue_url: SQS queue URL for email messages (from env if not provided)
            login_url: Login URL for email templates (from env if not provided)
            project_name: Project name for template naming (from env if not provided)
            environment: Environment name for template naming (from env if not provided)
            aws_region: AWS region for SQS client (from env if not provided)
        """
        self.sqs = sqs_client or boto3.client('sqs', region_name=aws_region or os.getenv('AWS_REGION', 'ap-southeast-1'))
        self.email_queue_url = email_queue_url or os.getenv('EMAIL_QUEUE_URL')
        self.login_url = login_url or os.getenv('LOGIN_URL', 'https://crm.itsag1t3.com')
        self.project_name = project_name or os.getenv('PROJECT_NAME', 'scrooge-crm')
        self.environment = environment or os.getenv('ENVIRONMENT', 'dev')
    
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
            logger.warning("EMAIL_QUEUE_URL not set, skipping welcome email")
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
            
            logger.info(f"Welcome email queued for client {client_id}, MessageId: {response['MessageId']}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to queue welcome email for client {client_id}: {str(e)}", exc_info=True)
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
            logger.warning("EMAIL_QUEUE_URL not set, skipping update email")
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
            
            logger.info(f"Update notification email queued for client {client_id}, MessageId: {response['MessageId']}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to queue update email for client {client_id}: {str(e)}", exc_info=True)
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
            logger.warning("EMAIL_QUEUE_URL not set, skipping deletion email")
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
            
            logger.info(f"Deletion notification email queued for client {client_id}, MessageId: {response['MessageId']}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to queue deletion email for client {client_id}: {str(e)}", exc_info=True)
            return False
    
    def send_verification_email(self, client_id: str, client_email: str, client_name: str) -> bool:
        """
        Send verification email when client is verified.
        
        Args:
            client_id: Client identifier
            client_email: Client email address
            client_name: Client full name
            
        Returns:
            bool: True if email queued successfully
        """
        if not self.email_queue_url:
            logger.warning("EMAIL_QUEUE_URL not set, skipping verification email")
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
            
            logger.info(f"Verification email queued for client {client_id}, MessageId: {response['MessageId']}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to queue verification email for client {client_id}: {str(e)}", exc_info=True)
            return False

