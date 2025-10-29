import json
import boto3
import os
from datetime import datetime

dynamodb = boto3.resource('dynamodb')
clients_table = dynamodb.Table(
    os.getenv('CLIENTS_TABLE', 'scrooge-crm-dev-clients'))
sns = boto3.client('sns')


def lambda_handler(event, context):
    http_method = event.get('httpMethod')
    path_parameters = event.get('pathParameters') or {}

    try:
        if http_method == 'POST':
            client_id = path_parameters.get('id')
            body = json.loads(event.get('body', '{}'))

            # Update client verification status
            clients_table.update_item(
                Key={'id': client_id},
                UpdateExpression='SET verificationStatus = :status, verifiedAt = :timestamp',
                ExpressionAttributeValues={
                    ':status': 'Verified',
                    ':timestamp': datetime.utcnow().isoformat()
                }
            )

            # Send SNS notification
            if os.getenv('VERIFICATION_TOPIC_ARN'):
                sns.publish(
                    TopicArn=os.getenv('VERIFICATION_TOPIC_ARN'),
                    Message=json.dumps({
                        'clientId': client_id,
                        'status': 'Verified',
                        'timestamp': datetime.utcnow().isoformat()
                    }),
                    Subject='Client Verification Complete'
                )

            return {
                'statusCode': 200,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*'
                },
                'body': json.dumps({'success': True})
            }

        return {
            'statusCode': 405,
            'body': json.dumps({'error': 'Method not allowed'})
        }

    except Exception as e:
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }
