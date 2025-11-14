import json
import boto3
import os
from decimal import Decimal

dynamodb = boto3.resource('dynamodb')
logs_table = dynamodb.Table(
    os.getenv('LOGS_TABLE', 'scrooge-crm-dev-activity-logs'))


class DecimalEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return float(obj)
        return super(DecimalEncoder, self).default(obj)


def lambda_handler(event, context):
    http_method = event.get('httpMethod')
    query_parameters = event.get('queryStringParameters') or {}

    try:
        if http_method == 'GET':
            # Apply filters
            filter_expressions = []
            expression_values = {}

            if 'userId' in query_parameters:
                filter_expressions.append('userId = :userId')
                expression_values[':userId'] = query_parameters['userId']

            if 'action' in query_parameters:
                filter_expressions.append('action = :action')
                expression_values[':action'] = query_parameters['action']

            scan_params = {}
            if filter_expressions:
                scan_params['FilterExpression'] = ' AND '.join(
                    filter_expressions)
                scan_params['ExpressionAttributeValues'] = expression_values

            response = logs_table.scan(**scan_params)

            return {
                'statusCode': 200,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*'
                },
                'body': json.dumps(response['Items'], cls=DecimalEncoder)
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

