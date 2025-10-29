from flask import Blueprint, request, jsonify
from app.utils.auth import require_jwt
from app.routes.command_handler import (
    CreateClientCommand,
    GetClientCommand,
    GetAgentClientsCommand,
    UpdateClientCommand,
    VerifyClientCommand,
    DeleteClientCommand
)


client_bp = Blueprint('clients', __name__)


@client_bp.route('/', methods=['POST'])
@require_jwt
def create_client():
    """Create client profile"""
    command = CreateClientCommand()
    response_data, status_code = command.execute()
    return jsonify(response_data), status_code


@client_bp.route('/<client_id>', methods=['GET'])
@require_jwt
def get_client(client_id):
    """Get client by id"""
    command = GetClientCommand(client_id)
    response_data, status_code = command.execute()
    return jsonify(response_data), status_code


@client_bp.route('/agent', methods=['GET'])
@require_jwt
def get_agent_clients():
    """Get all clients for current agent"""
    command = GetAgentClientsCommand()
    response_data, status_code = command.execute()
    return jsonify(response_data), status_code


@client_bp.route('/<client_id>', methods=['PUT'])
@require_jwt
def update_client(client_id):
    """Update client profile"""
    command = UpdateClientCommand(client_id)
    response_data, status_code = command.execute()
    return jsonify(response_data), status_code


@client_bp.route('/<client_id>/verify', methods=['POST'])
@require_jwt
def verify_client(client_id):
    """Verify client identity (placeholder workflow)"""
    command = VerifyClientCommand(client_id)
    response_data, status_code = command.execute()
    return jsonify(response_data), status_code


@client_bp.route('/<client_id>', methods=['DELETE'])
@require_jwt
def delete_client(client_id):
    """Soft delete client profile"""
    command = DeleteClientCommand(client_id)
    response_data, status_code = command.execute()
    return jsonify(response_data), status_code