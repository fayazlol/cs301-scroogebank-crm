from flask import Blueprint, request, jsonify
from app.api.decorators import require_agent_or_admin
from app.routes.command_handler import (
    CreateClientCommand,
    GetClientCommand,
    GetAgentClientsCommand,
    UpdateClientCommand,
    VerificationCommandFactory,
    DeleteClientCommand
)


client_bp = Blueprint('clients', __name__, url_prefix='/api/clients')


@client_bp.route('/', methods=['POST'])
@require_agent_or_admin
def create_client():
    """Create client profile"""
    command = CreateClientCommand()
    response_data, status_code = command.execute()
    return jsonify(response_data), status_code


# IMPORTANT: More specific routes must come BEFORE generic parameter routes
@client_bp.route('/agent', methods=['GET'])
@require_agent_or_admin
def get_agent_clients():
    """Get all clients for current agent"""
    command = GetAgentClientsCommand()
    response_data, status_code = command.execute()
    return jsonify(response_data), status_code


@client_bp.route('/<client_id>', methods=['GET'])
@require_agent_or_admin
def get_client(client_id):
    """Get client by id"""
    command = GetClientCommand(client_id)
    response_data, status_code = command.execute()
    return jsonify(response_data), status_code


# More specific routes with additional path segments must come before generic parameter routes
@client_bp.route('/<client_id>/verify', methods=['POST'])
@require_agent_or_admin
def verify_client(client_id):
    """Verify or reject client identity verification"""
    try:
        payload = request.get_json() or {}
        status = payload.get('status')
        
        if not status:
            return jsonify({'error': 'Status is required. Must be "Verified" or "Rejected"'}), 400
        
        # Factory creates appropriate command based on status
        command = VerificationCommandFactory.create(client_id, status)
        response_data, status_code = command.execute()
        return jsonify(response_data), status_code
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400


@client_bp.route('/<client_id>', methods=['PUT'])
@require_agent_or_admin
def update_client(client_id):
    """Update client profile"""
    command = UpdateClientCommand(client_id)
    response_data, status_code = command.execute()
    return jsonify(response_data), status_code


@client_bp.route('/<client_id>', methods=['DELETE'])
@require_agent_or_admin
def delete_client(client_id):
    """Soft delete client profile"""
    command = DeleteClientCommand(client_id)
    response_data, status_code = command.execute()
    return jsonify(response_data), status_code