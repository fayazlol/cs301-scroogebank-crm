from flask import Blueprint, request, jsonify
from app.repositories.client_repository import ClientRepository
from app.exceptions.client_exceptions import (
    ClientNotFoundError,
    InvalidClientDataError,
)
from app.utils.auth import require_jwt
import boto3
import json
import os
from datetime import datetime

client_bp = Blueprint('clients', __name__)
sqs = boto3.client('sqs')


@client_bp.route('/', methods=['POST'])
@require_jwt
def create_client():
    try:
        data = request.get_json()
        client = ClientRepository.create(
            agent_id=request.claims['sub'],
            first_name=data['first_name'],
            last_name=data['last_name'],
            email=data['email'],
            phone=data.get('phone')
        )

        # Log to SQS
        sqs.send_message(
            QueueUrl=os.getenv('SQS_QUEUE_URL'),
            MessageBody=json.dumps({
                'action': 'create_client',
                'client_id': client.id,
                'timestamp': datetime.utcnow().isoformat()
            })
        )

        return jsonify(client.to_dict()), 201
    except KeyError as e:
        raise InvalidClientDataError(f"Missing required field: {str(e)}")


@client_bp.route('/<int:client_id>', methods=['GET'])
@require_jwt
def get_client(client_id):
    try:
        client = ClientRepository.get_by_id(client_id)
        if client.agent_id != request.claims['sub']:
            return jsonify({'error': 'Unauthorized'}), 403
        return jsonify(client.to_dict())
    except ClientNotFoundError as e:
        return jsonify({'error': str(e)}), 404


@client_bp.route('/agent', methods=['GET'])
@require_jwt
def get_agent_clients():
    clients = ClientRepository.get_by_agent_id(request.claims['sub'])
    return jsonify([client.to_dict() for client in clients])


@client_bp.route('/<int:client_id>', methods=['PUT'])
@require_jwt
def update_client(client_id):
    try:
        client = ClientRepository.get_by_id(client_id)
        if client.agent_id != request.claims['sub']:
            return jsonify({'error': 'Unauthorized'}), 403

        data = request.get_json()
        client = ClientRepository.update(client_id, **data)

        # Log to SQS
        sqs.send_message(
            QueueUrl=os.getenv('SQS_QUEUE_URL'),
            MessageBody=json.dumps({
                'action': 'update_client',
                'client_id': client.id,
                'timestamp': datetime.utcnow().isoformat()
            })
        )

        return jsonify(client.to_dict())
    except ClientNotFoundError as e:
        return jsonify({'error': str(e)}), 404


@client_bp.route('/<int:client_id>/verify', methods=['POST'])
@require_jwt
def verify_client(client_id):
    try:
        client = ClientRepository.get_by_id(client_id)
        if client.agent_id != request.claims['sub']:
            return jsonify({'error': 'Unauthorized'}), 403

        data = request.get_json()
        client = ClientRepository.update_verification_status(
            client_id, data['status'])

        # Log to SQS
        sqs.send_message(
            QueueUrl=os.getenv('SQS_QUEUE_URL'),
            MessageBody=json.dumps({
                'action': 'verify_client',
                'client_id': client.id,
                'status': client.verification_status,
                'timestamp': datetime.utcnow().isoformat()
            })
        )

        return jsonify(client.to_dict())
    except ClientNotFoundError as e:
        return jsonify({'error': str(e)}), 404
