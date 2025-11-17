import json
import os
import boto3
from datetime import datetime
from typing import Dict, Any, Optional
import logging
from botocore.exceptions import ClientError

# Configure logging for Lambda with structured format for CloudWatch
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] [%(name)s] %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
    force=True  # Override any existing configuration
) 
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

# Initialize AWS clients
ses_client = boto3.client('ses')
sqs_client = boto3.client('sqs')

# Environment variables
CONFIGURATION_SET = os.environ.get('SES_CONFIGURATION_SET') 
FROM_EMAIL = os.environ.get('FROM_EMAIL')
AWS_REGION = os.environ.get('AWS_REGION', 'ap-southeast-1')


def _log_structured(log_level: str, message: str, context: Optional[Dict[str, Any]] = None, exc_info: bool = False):
    """
    Log structured data for better CloudWatch Insights queries.
    
    Args:
        log_level: Log level (INFO, ERROR, WARNING, DEBUG)
        message: Log message
        context: Additional context data to include
        exc_info: Whether to include exception info
    """
    log_data = {
        'message': message,
        'timestamp': datetime.utcnow().isoformat() + 'Z',
        'service': 'mailer-lambda' 
    }
    
    if context:
        log_data.update(context)
    
    log_message = json.dumps(log_data, default=str)
    
    if log_level == 'INFO':
        logger.info(log_message)
    elif log_level == 'ERROR':
        logger.error(log_message, exc_info=exc_info)
    elif log_level == 'WARNING':
        logger.warning(log_message)
    elif log_level == 'DEBUG':
        logger.debug(log_message)


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Lambda handler for processing email messages from SQS.
    
    Args:
        event: SQS event containing records
        context: Lambda context object
        
    Returns:
        Response with successful and failed email counts
    """
    request_id = context.aws_request_id if context else 'unknown'
    start_time = datetime.utcnow()
    
    _log_structured('INFO', 'Lambda invocation started', {
        'request_id': request_id,
        'function_name': context.function_name if context else 'unknown',
        'function_version': context.function_version if context else 'unknown',
        'remaining_time_ms': context.get_remaining_time_in_millis() if context else None,
        'event_source': 'sqs',
        'event_keys': list(event.keys())
    })
    
    # Log environment configuration (without revealing values)
    _log_structured('INFO', 'Environment configuration', {
        'request_id': request_id,
        'has_from_email': bool(FROM_EMAIL),
        'has_configuration_set': bool(CONFIGURATION_SET),
        'aws_region': AWS_REGION  # Region is not sensitive
    })
    
    successful = []
    failed = []
    
    records = event.get('Records', [])
    total_records = len(records)
    
    _log_structured('INFO', 'Processing SQS records', {
        'request_id': request_id,
        'total_records': total_records
    })
    
    if not records:
        _log_structured('WARNING', 'No records found in event', {
            'request_id': request_id
        })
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
        record_start_time = datetime.utcnow()
        sqs_message_id = record.get('messageId', 'unknown')
        receipt_handle = record.get('receiptHandle', 'unknown')
        
        _log_structured('INFO', f'Processing record {idx + 1}/{total_records}', {
            'request_id': request_id,
            'record_index': idx + 1,
            'sqs_message_id': sqs_message_id,
            'record_attributes': record.get('attributes', {}),
            'record_source_arn': record.get('eventSourceARN', 'unknown')
        })
        
        try:
            # Parse message body
            record_body = record.get('body', '')
            _log_structured('DEBUG', 'Parsing SQS message body', {
                'request_id': request_id,
                'sqs_message_id': sqs_message_id,
                'body_length': len(record_body),
                'body_preview': record_body[:200] if len(record_body) > 200 else record_body
            })
            
            try:
                message = json.loads(record_body)
            except json.JSONDecodeError as e:
                _log_structured('ERROR', 'Failed to parse message body as JSON', {
                    'request_id': request_id,
                    'sqs_message_id': sqs_message_id,
                    'error': str(e),
                    'body': record_body
                }, exc_info=True)
                failed.append({
                    'messageId': sqs_message_id,
                    'error': f'Invalid JSON: {str(e)}'
                })
                continue
            
            _log_structured('DEBUG', 'Message parsed successfully', {
                'request_id': request_id,
                'sqs_message_id': sqs_message_id,
                'message_keys': list(message.keys())
            })
            
            # Extract email parameters
            to_email = message.get('to')
            template_name = message.get('template')
            template_data = message.get('templateData', {})
            from_email = message.get('from', FROM_EMAIL)
            
            _log_structured('INFO', 'Extracted email parameters', {
                'request_id': request_id,
                'sqs_message_id': sqs_message_id,
                'to_email': to_email,
                'template_name': template_name,
                'has_from_email': bool(from_email),
                'from_email_provided_in_message': 'from' in message,
                'has_template_data': bool(template_data),
                'template_data_keys': list(template_data.keys()) if isinstance(template_data, dict) else []
            })
            
            # Validate required fields
            if not to_email or not template_name:
                _log_structured('ERROR', 'Missing required email fields', {
                    'request_id': request_id,
                    'sqs_message_id': sqs_message_id,
                    'has_to_email': bool(to_email),
                    'has_template_name': bool(template_name),
                    'to_email': to_email,
                    'template_name': template_name
                })
                failed.append({
                    'messageId': sqs_message_id,
                    'error': f'Missing required fields: to={to_email}, template={template_name}'
                })
                continue
            
            # Prepare SES send parameters
            send_params = {
                'Source': from_email,
                'Destination': {
                    'ToAddresses': [to_email]
                },
                'Template': template_name,
                'TemplateData': json.dumps(template_data)
            }
            
            if CONFIGURATION_SET:
                send_params['ConfigurationSetName'] = CONFIGURATION_SET
            
            _log_structured('INFO', 'Sending email via SES', {
                'request_id': request_id,
                'sqs_message_id': sqs_message_id,
                'to_email': to_email,
                'template_name': template_name,
                'has_configuration_set': bool(CONFIGURATION_SET)
            })
            
            # Send email via SES
            ses_start_time = datetime.utcnow()
            try:
                response = ses_client.send_templated_email(**send_params)
                ses_duration_ms = (datetime.utcnow() - ses_start_time).total_seconds() * 1000
                ses_message_id = response.get('MessageId', 'unknown')
                
                _log_structured('INFO', 'Email sent successfully via SES', {
                    'request_id': request_id,
                    'sqs_message_id': sqs_message_id,
                    'ses_message_id': ses_message_id,
                    'to_email': to_email,
                    'template_name': template_name,
                    'ses_duration_ms': round(ses_duration_ms, 2),
                    'response_metadata': response.get('ResponseMetadata', {})
                })
                
                successful.append({
                    'messageId': sqs_message_id,
                    'sesMessageId': ses_message_id,
                    'to': to_email,
                    'template': template_name
                })
                
            except ClientError as e:
                ses_duration_ms = (datetime.utcnow() - ses_start_time).total_seconds() * 1000
                error_code = e.response.get('Error', {}).get('Code', 'Unknown')
                error_message = e.response.get('Error', {}).get('Message', str(e))
                
                _log_structured('ERROR', 'SES client error', {
                    'request_id': request_id,
                    'sqs_message_id': sqs_message_id,
                    'to_email': to_email,
                    'template_name': template_name,
                    'error_code': error_code,
                    'error_message': error_message,
                    'ses_duration_ms': round(ses_duration_ms, 2),
                    'http_status_code': e.response.get('ResponseMetadata', {}).get('HTTPStatusCode'),
                    'request_id_aws': e.response.get('ResponseMetadata', {}).get('RequestId')
                }, exc_info=True)
                
                failed.append({
                    'messageId': sqs_message_id,
                    'error': f'{error_code}: {error_message}',
                    'error_code': error_code
                })
                
            except Exception as e:
                ses_duration_ms = (datetime.utcnow() - ses_start_time).total_seconds() * 1000
                _log_structured('ERROR', 'Unexpected error sending email', {
                    'request_id': request_id,
                    'sqs_message_id': sqs_message_id,
                    'to_email': to_email,
                    'template_name': template_name,
                    'error_type': type(e).__name__,
                    'error_message': str(e),
                    'ses_duration_ms': round(ses_duration_ms, 2)
                }, exc_info=True)
                
                failed.append({
                    'messageId': sqs_message_id,
                    'error': f'{type(e).__name__}: {str(e)}'
                })
            
            record_duration_ms = (datetime.utcnow() - record_start_time).total_seconds() * 1000
            _log_structured('DEBUG', f'Record {idx + 1} processing complete', {
                'request_id': request_id,
                'sqs_message_id': sqs_message_id,
                'record_duration_ms': round(record_duration_ms, 2)
            })
            
        except Exception as e:
            record_duration_ms = (datetime.utcnow() - record_start_time).total_seconds() * 1000
            _log_structured('ERROR', 'Unexpected error processing record', {
                'request_id': request_id,
                'sqs_message_id': sqs_message_id,
                'record_index': idx + 1,
                'error_type': type(e).__name__,
                'error_message': str(e),
                'record_duration_ms': round(record_duration_ms, 2)
            }, exc_info=True)
            
            failed.append({
                'messageId': sqs_message_id,
                'error': f'{type(e).__name__}: {str(e)}'
            })
    
    total_duration_ms = (datetime.utcnow() - start_time).total_seconds() * 1000
    
    _log_structured('INFO', 'Email batch processing complete', {
        'request_id': request_id,
        'total_records': total_records,
        'successful_count': len(successful),
        'failed_count': len(failed),
        'total_duration_ms': round(total_duration_ms, 2),
        'avg_duration_per_record_ms': round(total_duration_ms / total_records, 2) if total_records > 0 else 0
    })
    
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

