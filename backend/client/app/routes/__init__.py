from flask import Blueprint, request, jsonify
from pydantic import ValidationError
from app.exceptions.client_exceptions import (
    ClientNotFoundError,
    InvalidClientDataError,
)
from app.utils.auth import require_jwt
from app.database.connection import get_db_session
from app.services import ClientService
from app.models.client import ClientCreate, ClientUpdate


client_bp = Blueprint('clients', __name__)


@client_bp.route('/', methods=['POST'])
@require_jwt
def create_client():
    """Create client profile"""
    session = get_db_session()
    service = ClientService(session)
    try:
        payload = request.get_json() or {}
        # Build Pydantic model; inject agent ownership from token
        client_data = ClientCreate(
            agent_id=request.claims['sub'],
            first_name=payload.get('first_name'),
            last_name=payload.get('last_name'),
            date_of_birth=payload.get('date_of_birth'),
            gender=payload.get('gender'),
            email=payload.get('email'),
            phone=payload.get('phone'),
            address=payload.get('address'),
            city=payload.get('city'),
            state=payload.get('state'),
            country=payload.get('country'),
            postal_code=payload.get('postal_code')
        )

        client = service.create_client(client_data)
        session.commit()
        return jsonify(client.model_dump()), 201
    except ValidationError as e:
        session.rollback()
        return jsonify({'error': 'Validation error', 'details': e.errors()}), 400
    except InvalidClientDataError as e:
        session.rollback()
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        session.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        session.close()


@client_bp.route('/<client_id>', methods=['GET'])
@require_jwt
def get_client(client_id):
    """Get client by id"""
    session = get_db_session()
    service = ClientService(session)
    try:
        client = service.get_client_by_id(client_id)
        if not client:
            return jsonify({'error': 'Client not found'}), 404
        # Optional ownership check; keep if required
        # if client.agent_id != request.claims['sub']:
        #     return jsonify({'error': 'Unauthorized'}), 403
        return jsonify(client.model_dump())
    except ClientNotFoundError as e:
        return jsonify({'error': str(e)}), 404
    finally:
        session.close()


@client_bp.route('/agent', methods=['GET'])
@require_jwt
def get_agent_clients():
    session = get_db_session()
    service = ClientService(session)
    try:
        clients = service.get_clients_by_agent(request.claims['sub'])
        return jsonify([c.model_dump() for c in clients])
    finally:
        session.close()


@client_bp.route('/<client_id>', methods=['PUT'])
@require_jwt
def update_client(client_id):
    session = get_db_session()
    service = ClientService(session)
    try:
        payload = request.get_json() or {}
        update_data = ClientUpdate(**payload)
        client = service.update_client(client_id, update_data)
        if not client:
            return jsonify({'error': 'Client not found'}), 404
        session.commit()
        return jsonify(client.model_dump())
    except ValidationError as e:
        session.rollback()
        return jsonify({'error': 'Validation error', 'details': e.errors()}), 400
    except ClientNotFoundError as e:
        session.rollback()
        return jsonify({'error': str(e)}), 404
    except Exception as e:
        session.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        session.close()


@client_bp.route('/<client_id>/verify', methods=['POST'])
@require_jwt
def verify_client(client_id):
    """Verify client identity (placeholder workflow)"""
    session = get_db_session()
    service = ClientService(session)
    try:
        verification_data = request.get_json() or {}
        client = service.verify_client_identity(client_id, verification_data)
        if not client:
            return jsonify({'error': 'Client not found'}), 404
        session.commit()
        return jsonify(client.model_dump())
    except ClientNotFoundError as e:
        session.rollback()
        return jsonify({'error': str(e)}), 404
    except Exception as e:
        session.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        session.close()

@client_bp.route('/<client_id>', methods=['DELETE'])
@require_jwt
def delete_client(client_id):
    """Soft delete client profile"""
    session = get_db_session()
    service = ClientService(session)
    try:
        success = service.delete_client(client_id)
        if not success:
            return jsonify({'error': 'Client not found'}), 404
        session.commit()
        return '', 204
    except Exception as e:
        session.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        session.close()
