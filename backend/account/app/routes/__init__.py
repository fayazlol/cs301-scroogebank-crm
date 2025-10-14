import datetime
import os
from flask import Blueprint, request, jsonify
from app.repositories.account_repository import AccountRepository
from app.exceptions.account_exceptions import (
    AccountNotFoundError,
    InvalidAccountDataError
)
from app.utils.auth import require_jwt
import boto3
import json

account_bp = Blueprint('accounts', __name__)
sqs = boto3.client('sqs')


@account_bp.route('/', methods=['POST'])
@require_jwt
def create_account():
    try:
        data = request.get_json()
        account = AccountRepository.create(
            client_id=data['client_id'],
            account_number=data['account_number'],
            account_type=data['account_type']
        )

        # Log to SQS
        sqs.send_message(
            QueueUrl=os.getenv('SQS_QUEUE_URL'),
            MessageBody=json.dumps({
                'action': 'create_account',
                'account_id': account.id,
                'timestamp': datetime.utcnow().isoformat()
            })
        )

        return jsonify(account.to_dict()), 201
    except KeyError as e:
        raise InvalidAccountDataError(f"Missing required field: {str(e)}")


@account_bp.route('/<int:account_id>', methods=['GET'])
@require_jwt
def get_account(account_id):
    try:
        account = AccountRepository.get_by_id(account_id)
        return jsonify(account.to_dict())
    except AccountNotFoundError as e:
        return jsonify({'error': str(e)}), 404


@account_bp.route('/client/<int:client_id>', methods=['GET'])
@require_jwt
def get_client_accounts(client_id):
    accounts = AccountRepository.get_by_client_id(client_id)
    return jsonify([account.to_dict() for account in accounts])


@account_bp.route('/<int:account_id>', methods=['PUT'])
@require_jwt
def update_account(account_id):
    try:
        data = request.get_json()
        account = AccountRepository.update(account_id, **data)

        # Log to SQS
        sqs.send_message(
            QueueUrl=os.getenv('SQS_QUEUE_URL'),
            MessageBody=json.dumps({
                'action': 'update_account',
                'account_id': account.id,
                'timestamp': datetime.utcnow().isoformat()
            })
        )

        return jsonify(account.to_dict())
    except AccountNotFoundError as e:
        return jsonify({'error': str(e)}), 404


@account_bp.route('/<int:account_id>', methods=['DELETE'])
@require_jwt
def delete_account(account_id):
    try:
        AccountRepository.delete(account_id)

        # Log to SQS
        sqs.send_message(
            QueueUrl=os.getenv('SQS_QUEUE_URL'),
            MessageBody=json.dumps({
                'action': 'delete_account',
                'account_id': account_id,
                'timestamp': datetime.utcnow().isoformat()
            })
        )

        return '', 204
    except AccountNotFoundError as e:
        return jsonify({'error': str(e)}), 404
