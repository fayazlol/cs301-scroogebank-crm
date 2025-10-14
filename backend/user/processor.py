import boto3
import os
import json
from models import User
from exceptions import UserNotFoundError


class UserProcessor:
    def __init__(self, event):
        self.event = event
        self.cognito = boto3.client('cognito-idp')
        self.sqs = boto3.client('sqs')

    def process(self):
        try:
            action = self.event.get('action')
            if action == 'create_user':
                return self._create_user()
            elif action == 'update_user':
                return self._update_user()
            elif action == 'delete_user':
                return self._delete_user()
            else:
                return {
                    'statusCode': 400,
                    'body': json.dumps({'error': f'Invalid action: {action}'})
                }
        except Exception as e:
            self._log_error(str(e))
            return {
                'statusCode': 500,
                'body': json.dumps({'error': str(e)})
            }

    def _create_user(self):
        data = self.event.get('data', {})
        user = User(
            email=data['email'],
            role=data['role']
        )

        # Create user in Cognito
        response = self.cognito.admin_create_user(
            UserPoolId=os.getenv('COGNITO_USER_POOL_ID'),
            Username=user.email,
            UserAttributes=[
                {
                    'Name': 'custom:role',
                    'Value': user.role
                }
            ]
        )

        self._log_action('create_user', user.to_dict())

        return {
            'statusCode': 201,
            'body': json.dumps(user.to_dict())
        }

    def _update_user(self):
        data = self.event.get('data', {})
        user_id = data['user_id']

        try:
            response = self.cognito.admin_update_user_attributes(
                UserPoolId=os.getenv('COGNITO_USER_POOL_ID'),
                Username=user_id,
                UserAttributes=[
                    {
                        'Name': 'custom:role',
                        'Value': data['role']
                    }
                ]
            )

            self._log_action('update_user', {'user_id': user_id})

            return {
                'statusCode': 200,
                'body': json.dumps({'message': 'User updated successfully'})
            }
        except self.cognito.exceptions.UserNotFoundException:
            raise UserNotFoundError(f"User {user_id} not found")

    def _delete_user(self):
        user_id = self.event.get('data', {}).get('user_id')

        try:
            response = self.cognito.admin_delete_user(
                UserPoolId=os.getenv('COGNITO_USER_POOL_ID'),
                Username=user_id
            )

            self._log_action('delete_user', {'user_id': user_id})

            return {
                'statusCode': 204,
                'body': ''
            }
        except self.cognito.exceptions.UserNotFoundException:
            raise UserNotFoundError(f"User {user_id} not found")

    def _log_action(self, action, data):
        self.sqs.send_message(
            QueueUrl=os.getenv('SQS_QUEUE_URL'),
            MessageBody=json.dumps({
                'action': action,
                'data': data,
                'service': 'user_lambda'
            })
        )

    def _log_error(self, error_message):
        self.sqs.send_message(
            QueueUrl=os.getenv('SQS_QUEUE_URL'),
            MessageBody=json.dumps({
                'action': 'error',
                'error': error_message,
                'service': 'user_lambda'
            })
        )
