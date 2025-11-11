import json
import os
import boto3
from datetime import datetime
from typing import Dict, Any
import logging

# Configure logging for Lambda (logs go to CloudWatch automatically)
logging.basicConfig(
    level=logging.INFO,
    format='%(levelname)s - %(message)s',
    force=True  # Override any existing configuration
)
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Initialize AWS clients
ses_client = boto3.client('ses')
sqs_client = boto3.client('sqs')

# Environment variables
CONFIGURATION_SET = os.environ.get('SES_CONFIGURATION_SET')
FROM_EMAIL = os.environ.get('FROM_EMAIL')


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    logger.info(f"=== MAILER_LAMBDA: Lambda invoked ===")
    logger.info(f"=== MAILER_LAMBDA: Event keys: {list(event.keys())} ===")
    logger.info(f"=== MAILER_LAMBDA: Event: {json.dumps(event, default=str)} ===")
    logger.info(f"=== MAILER_LAMBDA: Records count: {len(event.get('Records', []))} ===")
    
    successful = []
    failed = []
    
    records = event.get('Records', [])
    if not records:
        logger.warning("=== MAILER_LAMBDA: No Records found in event, returning empty result ===")
        return {
            'statusCode': 200,
            'body': json.dumps({
                'successful': 0,
                'failed': 0,
                'details': {
                    'successful': [],
                    'failed': [],
                    'message': 'No records to process'
                }
            })
        }
    
    for idx, record in enumerate(records):
        logger.info(f"=== MAILER_LAMBDA: Processing record {idx + 1}/{len(records)} ===")
        logger.info(f"=== MAILER_LAMBDA: Record keys: {list(record.keys())} ===")
        try:
            # Parse message body
            logger.info(f"=== MAILER_LAMBDA: Record body: {record.get('body', 'N/A')} ===")
            message = json.loads(record['body'])
            receipt_handle = record['receiptHandle']
            logger.info(f"=== MAILER_LAMBDA: Parsed message: {json.dumps(message, default=str)} ===")
            
            # Extract email parameters
            to_email = message.get('to')
            template_name = message.get('template')
            template_data = message.get('templateData', {})
            from_email = message.get('from', FROM_EMAIL)
            logger.info(f"=== MAILER_LAMBDA: Email params - to={to_email}, template={template_name}, from={from_email} ===")
            
            if not to_email or not template_name:
                logger.error(f"Missing required fields: to={to_email}, template={template_name}")
                failed.append({
                    'messageId': record.get('messageId'),
                    'error': 'Missing required fields'
                })
                continue
            
            # Send email via SES
            logger.info(f"=== MAILER_LAMBDA: Sending email to {to_email} using template {template_name} ===")
            logger.info(f"=== MAILER_LAMBDA: FROM_EMAIL env var: {FROM_EMAIL} ===")
            logger.info(f"=== MAILER_LAMBDA: CONFIGURATION_SET env var: {CONFIGURATION_SET} ===")
            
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
                logger.info(f"=== MAILER_LAMBDA: Added ConfigurationSetName: {CONFIGURATION_SET} ===")
            
            logger.info(f"=== MAILER_LAMBDA: Calling ses_client.send_templated_email with params: {json.dumps(send_params, default=str)} ===")
            response = ses_client.send_templated_email(**send_params)
            logger.info(f"=== MAILER_LAMBDA: SES response: {json.dumps(response, default=str)} ===")
            
            logger.info(f"=== MAILER_LAMBDA: Email sent successfully. MessageId: {response['MessageId']} ===")
            successful.append({
                'messageId': record.get('messageId'),
                'sesMessageId': response['MessageId'],
                'to': to_email
            })
            
        except ses_client.exceptions.MessageRejected as e:
            logger.error(f"=== MAILER_LAMBDA: SES rejected message: {str(e)} ===", exc_info=True)
            failed.append({
                'messageId': record.get('messageId'),
                'error': f"MessageRejected: {str(e)}"
            })
            
        except ses_client.exceptions.MailFromDomainNotVerifiedException as e:
            logger.error(f"=== MAILER_LAMBDA: Domain not verified: {str(e)} ===", exc_info=True)
            failed.append({
                'messageId': record.get('messageId'),
                'error': f"DomainNotVerified: {str(e)}"
            })
            
        except ses_client.exceptions.ConfigurationSetDoesNotExistException as e:
            logger.error(f"=== MAILER_LAMBDA: Configuration set does not exist: {str(e)} ===", exc_info=True)
            failed.append({
                'messageId': record.get('messageId'),
                'error': f"ConfigSetNotFound: {str(e)}"
            })
            
        except Exception as e:
            logger.error(f"=== MAILER_LAMBDA: Unexpected error sending email: {type(e).__name__}: {str(e)} ===", exc_info=True)
            failed.append({
                'messageId': record.get('messageId'),
                'error': str(e)
            })
    
    logger.info(f"=== MAILER_LAMBDA: Email batch complete: {len(successful)} successful, {len(failed)} failed ===")
    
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
