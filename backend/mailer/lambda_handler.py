"""
Mailer Lambda Handler
Consumes email requests from SQS and sends via SES
"""
import json
import os
import boto3
from datetime import datetime
from typing import Dict, Any
import logging

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Initialize AWS clients
ses_client = boto3.client('ses')
sqs_client = boto3.client('sqs')

# Environment variables
CONFIGURATION_SET = os.environ.get('SES_CONFIGURATION_SET', '')
FROM_EMAIL = os.environ.get('FROM_EMAIL', 'noreply@example.com')


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Process SQS messages and send emails via SES
    
    Expected message format:
    {
        "to": "recipient@example.com",
        "template": "client-verified",
        "templateData": {
            "clientName": "John Doe",
            "accountNumber": "12345",
            "verifiedDate": "2025-10-31",
            "loginUrl": "https://crm.example.com",
            "year": "2025"
        },
        "from": "optional-override@example.com"  # Optional
    }
    """
    
    successful = []
    failed = []
    
    for record in event.get('Records', []):
        try:
            # Parse message body
            message = json.loads(record['body'])
            receipt_handle = record['receiptHandle']
            
            # Extract email parameters
            to_email = message.get('to')
            template_name = message.get('template')
            template_data = message.get('templateData', {})
            from_email = message.get('from', FROM_EMAIL)
            
            if not to_email or not template_name:
                logger.error(f"Missing required fields: to={to_email}, template={template_name}")
                failed.append({
                    'messageId': record.get('messageId'),
                    'error': 'Missing required fields'
                })
                continue
            
            # Send email via SES
            logger.info(f"Sending email to {to_email} using template {template_name}")
            
            send_params = {
                'Source': from_email,
                'Destination': {
                    'ToAddresses': [to_email]
                },
                'Template': template_name,
                'TemplateData': json.dumps(template_data)
            }
            
            # Add configuration set if provided
            if CONFIGURATION_SET:
                send_params['ConfigurationSetName'] = CONFIGURATION_SET
            
            response = ses_client.send_templated_email(**send_params)
            
            logger.info(f"Email sent successfully. MessageId: {response['MessageId']}")
            successful.append({
                'messageId': record.get('messageId'),
                'sesMessageId': response['MessageId'],
                'to': to_email
            })
            
        except ses_client.exceptions.MessageRejected as e:
            logger.error(f"SES rejected message: {str(e)}")
            failed.append({
                'messageId': record.get('messageId'),
                'error': f"MessageRejected: {str(e)}"
            })
            
        except ses_client.exceptions.MailFromDomainNotVerifiedException as e:
            logger.error(f"Domain not verified: {str(e)}")
            failed.append({
                'messageId': record.get('messageId'),
                'error': f"DomainNotVerified: {str(e)}"
            })
            
        except ses_client.exceptions.ConfigurationSetDoesNotExistException as e:
            logger.error(f"Configuration set does not exist: {str(e)}")
            failed.append({
                'messageId': record.get('messageId'),
                'error': f"ConfigSetNotFound: {str(e)}"
            })
            
        except Exception as e:
            logger.error(f"Unexpected error sending email: {str(e)}")
            failed.append({
                'messageId': record.get('messageId'),
                'error': str(e)
            })
    
    # Log summary
    logger.info(f"Email batch complete: {len(successful)} successful, {len(failed)} failed")
    
    # Return results (Lambda will auto-delete successful messages)
    return {
        'statusCode': 200,
        'body': json.dumps({
            'successful': len(successful),
            'failed': len(failed),
            'details': {
                'successful': successful,
                'failed': failed
            }
        })
    }
