from flask import Blueprint, request, jsonify, g, current_app
from datetime import date, datetime
from decimal import Decimal
from enum import Enum
import json
from pydantic import ValidationError
from app.models.account import AccountCreate, AccountUpdate, AccountDB
from app.services.account_service import AccountService
from app.database.connection import get_db_session
from app.api.decorators import require_admin, require_agent_or_admin


def serialize_for_json(data):
    if isinstance(data, Decimal):
        return str(data)
    if isinstance(data, (datetime, date)):
        return data.isoformat()
    if isinstance(data, Enum):
        return data.value if hasattr(data, "value") else data.name
    raise TypeError(f"Type {type(data)} not serializable")


def account_to_response(account: AccountDB) -> dict:
    if hasattr(account, "model_dump_json"):
        return json.loads(account.model_dump_json())
    if hasattr(account, "model_dump"):
        raw_data = account.model_dump()
        return json.loads(json.dumps(raw_data, default=serialize_for_json))
    if hasattr(account, "json"):
        return json.loads(account.json())  # Pydantic v1 fallback
    if hasattr(account, "dict"):
        raw_data = account.dict()
    elif hasattr(account, "__dict__"):
        raw_data = account.__dict__
    else:
        raw_data = account
    return json.loads(json.dumps(raw_data, default=serialize_for_json))

accounts_bp = Blueprint('accounts', __name__, url_prefix='/api/accounts')

@accounts_bp.route('/', methods=['POST'])
@require_agent_or_admin
def create_account():
    """Create new account (Agent or Admin)"""
    try:
        # Validate request data
        account_data = AccountCreate(**request.json)
        
        # Get database session
        session = get_db_session()
        account_service = AccountService(session)
        
        # Create account
        account = account_service.create_account(account_data, g.current_user)
        session.commit()
        
        return jsonify(account_to_response(account)), 201
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.errors()}), 400
    except Exception as e:
        current_app.logger.exception("Failed to create account")
        session.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        session.close()

@accounts_bp.route('/<account_id>', methods=['GET'])
@require_agent_or_admin
def get_account_by_id(account_id):
    """Get account by ID (Agent or Admin)"""
    try:
        session = get_db_session()
        account_service = AccountService(session)
        
        account = account_service.get_account_by_id(account_id)
        
        if not account:
            return jsonify({'error': 'Account not found'}), 404
        
        return jsonify(account_to_response(account)), 200
        
    except Exception as e:
        current_app.logger.exception("Failed to fetch account by id")
        return jsonify({'error': str(e)}), 500
    finally:
        session.close()

@accounts_bp.route('/client/<client_id>', methods=['GET'])
@require_agent_or_admin
def get_account_by_client_id(client_id):
    """Get account by client ID (Agent or Admin)"""
    try:
        session = get_db_session()
        account_service = AccountService(session)
        
        account = account_service.get_account_by_client_id(client_id)
        
        if not account:
            return jsonify({'error': 'Account not found for this client'}), 404
        
        return jsonify(account_to_response(account)), 200
        
    except Exception as e:
        current_app.logger.exception("Failed to fetch account by client id")
        return jsonify({'error': str(e)}), 500
    finally:
        session.close()

@accounts_bp.route('/agent/my-accounts', methods=['GET'])
@require_agent_or_admin
def get_my_accounts():
    """Get all accounts created by current agent"""
    try:
        session = get_db_session()
        account_service = AccountService(session)
        
        preferred_username = getattr(g.current_user, 'preferred_username', None)
        if not preferred_username:
            return jsonify({'error': 'User identity is missing'}), 400

        accounts = account_service.get_accounts_by_agent(preferred_username)
        
        return jsonify([account_to_response(acc) for acc in accounts]), 200
        
    except Exception as e:
        current_app.logger.exception("Failed to fetch agent accounts")
        return jsonify({'error': str(e)}), 500
    finally:
        session.close()

@accounts_bp.route('/', methods=['GET'])
@require_admin
def get_all_accounts():
    """Get all accounts with pagination (Admin only)"""
    try:
        skip = request.args.get('skip', 0, type=int)
        limit = request.args.get('limit', 100, type=int)
        
        # Validate pagination params
        if skip < 0:
            return jsonify({'error': 'skip must be >= 0'}), 400
        if limit < 1 or limit > 500:
            return jsonify({'error': 'limit must be between 1 and 500'}), 400
        
        session = get_db_session()
        account_service = AccountService(session)
        
        accounts = account_service.get_all_accounts(skip=skip, limit=limit)
        
        return jsonify([account_to_response(acc) for acc in accounts]), 200
        
    except Exception as e:
        current_app.logger.exception("Failed to fetch all accounts")
        return jsonify({'error': str(e)}), 500
    finally:
        session.close()

@accounts_bp.route('/<account_id>', methods=['PUT'])
@require_admin
def update_account(account_id):
    """Update account (Admin only)"""
    try:
        # Validate request data
        account_data = AccountUpdate(**request.json)
        
        session = get_db_session()
        account_service = AccountService(session)
        
        account = account_service.update_account(account_id, account_data)
        
        if not account:
            return jsonify({'error': 'Account not found'}), 404
        
        session.commit()
        return jsonify(account_to_response(account)), 200
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.errors()}), 400
    except Exception as e:
        current_app.logger.exception("Failed to update account")
        session.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        session.close()

@accounts_bp.route('/<account_id>', methods=['DELETE'])
@require_admin
def delete_account(account_id):
    """Delete account - soft delete (Admin only)"""
    try:
        session = get_db_session()
        account_service = AccountService(session)
        
        success = account_service.delete_account(account_id)
        
        if not success:
            return jsonify({'error': 'Account not found'}), 404
        
        session.commit()
        return '', 204
        
    except Exception as e:
        current_app.logger.exception("Failed to delete account")
        session.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        session.close()