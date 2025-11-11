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
        project_name: Optional[str] = None,
        environment: Optional[str] = None,
        aws_region: Optional[str] = None
    ):
        """
        Initialize email notifier with SQS client and configuration.
        
        Args:
            sqs_client: Boto3 SQS client (defaults to creating new client)
            email_queue_url: SQS queue URL for email messages (from env if not provided)
            project_name: Project name for template naming (from env if not provided)
            environment: Environment name for template naming (from env if not provided)
            aws_region: AWS region for SQS client (from env if not provided)
        """
        logger.info("=== EMAIL_NOTIFIER: Initializing EmailNotifier ===")
        aws_region_value = aws_region or os.getenv('AWS_REGION', 'ap-southeast-1')
        logger.info(f"=== EMAIL_NOTIFIER: AWS_REGION = {aws_region_value} ===")
        
        self.sqs = sqs_client or boto3.client('sqs', region_name=aws_region_value)
        logger.info(f"=== EMAIL_NOTIFIER: SQS client created: {self.sqs} ===")
        
        env_email_queue_url = os.getenv('EMAIL_QUEUE_URL')
        logger.info(f"=== EMAIL_NOTIFIER: os.getenv('EMAIL_QUEUE_URL') = {env_email_queue_url} ===")
        logger.info(f"=== EMAIL_NOTIFIER: email_queue_url parameter = {email_queue_url} ===")
        
        self.email_queue_url = email_queue_url or env_email_queue_url
        logger.info(f"=== EMAIL_NOTIFIER: Final email_queue_url = {self.email_queue_url} ===")
        
        self.project_name = project_name or os.getenv('PROJECT_NAME', 'scrooge-crm')
        self.environment = environment or os.getenv('ENVIRONMENT', 'dev')
        
        logger.info(f"=== EMAIL_NOTIFIER: Configuration - project_name={self.project_name}, environment={self.environment} ===")
    
    def send_welcome_email(self, client_id: str, client_email: str, client_name: str, agent_name: str) -> bool:
        """
        Send welcome email when client is created.
        
        Args:
            client_id: Client identifier
            client_email: Client email address
            client_name: Client full name
            agent_name: Name of the agent who created the client
            
        Returns:
            bool: True if email queued successfully
        """
        logger.info(f"=== EMAIL_NOTIFIER: send_welcome_email called for client {client_id} ===")
        logger.info(f"=== EMAIL_NOTIFIER: Parameters - client_id={client_id}, client_email={client_email}, client_name={client_name}, agent_name={agent_name} ===")
        logger.info(f"=== EMAIL_NOTIFIER: EMAIL_QUEUE_URL = {self.email_queue_url} ===")
        logger.info(f"=== EMAIL_NOTIFIER: SQS client = {self.sqs} ===")
        logger.info(f"=== EMAIL_NOTIFIER: project_name = {self.project_name}, environment = {self.environment} ===")
        
        if not self.email_queue_url:
            logger.warning("=== EMAIL_NOTIFIER: EMAIL_QUEUE_URL is None or empty, skipping welcome email ===")
            logger.warning(f"=== EMAIL_NOTIFIER: Checked os.getenv('EMAIL_QUEUE_URL') = {os.getenv('EMAIL_QUEUE_URL')} ===")
            return False
        
        try:
            template_name = f"{self.project_name}-client-welcome-{self.environment}"
            logger.info(f"=== EMAIL_NOTIFIER: Template name: {template_name} ===")
            message = {
                'to': client_email,
                'template': template_name,
                'templateData': {
                    'clientName': client_name,
                    'agentName': agent_name,
                    'year': str(datetime.now().year)
                }
            }
            logger.info(f"=== EMAIL_NOTIFIER: Message payload: {json.dumps(message, indent=2)} ===")
            logger.info(f"=== EMAIL_NOTIFIER: About to call sqs.send_message with QueueUrl={self.email_queue_url} ===")
            
            response = self.sqs.send_message(
                QueueUrl=self.email_queue_url,
                MessageBody=json.dumps(message)
            )
            
            logger.info(f"=== EMAIL_NOTIFIER: SQS send_message response: {response} ===")
            logger.info(f"=== EMAIL_NOTIFIER: Welcome email queued successfully! Client: {client_id}, MessageId: {response.get('MessageId', 'N/A')} ===")
            return True
            
        except Exception as e:
            logger.error(f"=== EMAIL_NOTIFIER: Exception during SQS send_message: {type(e).__name__}: {str(e)} ===", exc_info=True)
            logger.error(f"=== EMAIL_NOTIFIER: Exception details - QueueUrl={self.email_queue_url}, Message={json.dumps(message) if 'message' in locals() else 'N/A'} ===")
            return False
    
    def send_update_email(self, client_id: str, client_email: str, client_name: str, agent_name: str, updated_attributes: list = None) -> bool:
        """
        Send notification email when client information is updated.
        
        Args:
            client_id: Client identifier
            client_email: Client email address
            client_name: Client full name
            agent_name: Name of the agent who made the update
            updated_attributes: List of formatted attribute names that were updated (e.g., ["First Name", "Email"])
            
        Returns:
            bool: True if email queued successfully
        """
        logger.info(f"=== EMAIL_NOTIFIER: send_update_email called for client {client_id} ===")
        logger.info(f"=== EMAIL_NOTIFIER: Parameters - client_id={client_id}, client_email={client_email}, client_name={client_name}, agent_name={agent_name}, updated_attributes={updated_attributes} ===")
        logger.info(f"=== EMAIL_NOTIFIER: EMAIL_QUEUE_URL = {self.email_queue_url} ===")
        
        if not self.email_queue_url:
            logger.warning("=== EMAIL_NOTIFIER: EMAIL_QUEUE_URL is None or empty, skipping update email ===")
            logger.warning(f"=== EMAIL_NOTIFIER: Checked os.getenv('EMAIL_QUEUE_URL') = {os.getenv('EMAIL_QUEUE_URL')} ===")
            return False
        
        try:
            template_name = f"{self.project_name}-client-updated-{self.environment}"
            logger.info(f"=== EMAIL_NOTIFIER: Template name: {template_name} ===")
            
            # Format updated attributes for template
            updated_attrs_list = updated_attributes if updated_attributes else []
            updated_attrs_text = ', '.join(updated_attrs_list) if updated_attrs_list else 'account information'
            
            message = {
                'to': client_email,
                'template': template_name,
                'templateData': {
                    'clientName': client_name,
                    'updateDate': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'agentName': agent_name,
                    'updatedAttributes': updated_attrs_list,
                    'updatedAttributesText': updated_attrs_text,
                    'year': str(datetime.now().year)
                }
            }
            logger.info(f"=== EMAIL_NOTIFIER: Message payload: {json.dumps(message, indent=2)} ===")
            logger.info(f"=== EMAIL_NOTIFIER: About to call sqs.send_message with QueueUrl={self.email_queue_url} ===")
            
            response = self.sqs.send_message(
                QueueUrl=self.email_queue_url,
                MessageBody=json.dumps(message)
            )
            
            logger.info(f"=== EMAIL_NOTIFIER: SQS send_message response: {response} ===")
            logger.info(f"=== EMAIL_NOTIFIER: Update email queued successfully! Client: {client_id}, MessageId: {response.get('MessageId', 'N/A')} ===")
            return True
            
        except Exception as e:
            logger.error(f"=== EMAIL_NOTIFIER: Exception during SQS send_message: {type(e).__name__}: {str(e)} ===", exc_info=True)
            logger.error(f"=== EMAIL_NOTIFIER: Exception details - QueueUrl={self.email_queue_url}, Message={json.dumps(message) if 'message' in locals() else 'N/A'} ===")
            return False
    
    def send_deletion_email(self, client_id: str, client_email: str, client_name: str, agent_name: str) -> bool:
        """
        Send notification email when client account is deactivated.
        
        Args:
            client_id: Client identifier
            client_email: Client email address
            client_name: Client full name
            agent_name: Name of the agent who deactivated the account
            
        Returns:
            bool: True if email queued successfully
        """
        if not self.email_queue_url:
            logger.warning("EMAIL_QUEUE_URL not set, skipping deletion email")
            return False
        
        try:
            # Extract last 4 digits of client_id for security
            client_profile_last4 = client_id[-4:] if len(client_id) >= 4 else client_id
            
            template_name = f"{self.project_name}-client-deleted-{self.environment}"
            message = {
                'to': client_email,
                'template': template_name,
                'templateData': {
                    'clientName': client_name,
                    'clientProfileLast4': client_profile_last4,
                    'agentName': agent_name,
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
    
    def send_verification_email(self, client_id: str, client_email: str, client_name: str, agent_name: str) -> bool:
        """
        Send verification email when client is verified.
        
        Args:
            client_id: Client identifier
            client_email: Client email address
            client_name: Client full name
            agent_name: Name of the agent who verified the client
            
        Returns:
            bool: True if email queued successfully
        """
        if not self.email_queue_url:
            logger.warning("EMAIL_QUEUE_URL not set, skipping verification email")
            return False
        
        try:
            # Extract last 4 digits of client_id for security
            client_profile_last4 = client_id[-4:] if len(client_id) >= 4 else client_id
            
            template_name = f"{self.project_name}-client-verified-{self.environment}"
            message = {
                'to': client_email,
                'template': template_name,
                'templateData': {
                    'clientName': client_name,
                    'clientProfileLast4': client_profile_last4,
                    'agentName': agent_name,
                    'verifiedDate': datetime.now().strftime('%Y-%m-%d'),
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
    
    def send_verification_rejected_email(self, client_id: str, client_email: str, client_name: str, agent_name: str) -> bool:
        """
        Send rejection email when client verification is rejected.
        
        Args:
            client_id: Client identifier
            client_email: Client email address
            client_name: Client full name
            agent_name: Name of the agent who rejected the verification
            
        Returns:
            bool: True if email queued successfully
        """
        if not self.email_queue_url:
            logger.warning("EMAIL_QUEUE_URL not set, skipping verification rejection email")
            return False
        
        try:
            # Extract last 4 digits of client_id for security
            client_profile_last4 = client_id[-4:] if len(client_id) >= 4 else client_id
            
            template_name = f"{self.project_name}-client-verification-rejected-{self.environment}"
            message = {
                'to': client_email,
                'template': template_name,
                'templateData': {
                    'clientName': client_name,
                    'clientProfileLast4': client_profile_last4,
                    'agentName': agent_name,
                    'rejectedDate': datetime.now().strftime('%Y-%m-%d'),
                    'year': str(datetime.now().year)
                }
            }
            
            response = self.sqs.send_message(
                QueueUrl=self.email_queue_url,
                MessageBody=json.dumps(message)
            )
            
            logger.info(f"Verification rejection email queued for client {client_id}, MessageId: {response['MessageId']}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to queue verification rejection email for client {client_id}: {str(e)}", exc_info=True)
            return False

