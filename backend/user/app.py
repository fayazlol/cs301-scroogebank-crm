"""
Flask app for User Service routes, to run on Lambda via awsgi.
Mirrors the existing business logic (service + repository), without decorators for now.
"""
from typing import Any, Dict

from flask import Flask, jsonify, request, g
from flask_cors import CORS

try:
    from repository import UserRepository
    from service import UserService, get_user_log_handler
    from model import User
    from exceptions import (
        UserNotFoundError,
        InvalidUserDataError,
        UserAlreadyExistsError,
        UnauthorizedOperationError,
        RootAdminProtectedError,
        DisabledUserOperationError,
    )
    from decorators import require_admin
except ImportError:
    from backend.user.repository import UserRepository
    from backend.user.service import UserService, get_user_log_handler
    from backend.user.model import User
    from backend.user.exceptions import (
        UserNotFoundError,
        InvalidUserDataError,
        UserAlreadyExistsError,
        UnauthorizedOperationError,
        RootAdminProtectedError,
        DisabledUserOperationError,
    )
    from backend.user.decorators import require_admin

# App setup
app = Flask(__name__)
# Set Flask secret key for session management
# Must be the same as user-auth-lambda for session compatibility
import os
secret_key = os.getenv('FLASK_SECRET_KEY')
if not secret_key:
    raise ValueError("FLASK_SECRET_KEY environment variable must be set for session management")
app.config['SECRET_KEY'] = secret_key

# Enable CORS
# For local development, allow requests from the frontend dev server and
# support credentials so cookies can be used for authentication.
# In production, replace the origin with your deployed frontend domain.
CORS(app, resources={
    r"/*": {
        "origins": "https://crm.itsag1t3.com",
        "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        "allow_headers": ["Content-Type", "Authorization", "X-Amzn-Oidc-Data", "X-Amzn-Oidc-Identity"]
    }
}, supports_credentials=True)

# Dependencies
user_repository = UserRepository()
user_service = UserService(user_repository)
log_handler = get_user_log_handler()


def _json_body() -> Dict[str, Any]:
    data = request.get_json(silent=True) or {}
    return data


@app.route("/api/users", methods=["GET"]) 
@require_admin
def get_all_users():
    try:
        users = user_service.get_all_users()
        
        # Log action after successful retrieval
        log_handler.log_get_all_users()
        
        return jsonify([u.dict() for u in users]), 200
    except Exception as e:
        import traceback
        error_details = traceback.format_exc()
        # Print full error details to console for debugging
        print("=" * 80)
        print("ERROR in get_all_users endpoint:")
        print(f"Exception Type: {type(e).__name__}")
        print(f"Exception Message: {str(e)}")
        print("\nFull Traceback:")
        print(error_details)
        print("=" * 80)
        return jsonify({
            "error": "Failed to retrieve users", 
            "message": str(e),
            "type": type(e).__name__
        }), 500


@app.route("/api/users/<username>", methods=["GET"])
@require_admin
def get_user_by_username(username: str):
    try:
        user = user_service.get_user_by_username(username)
        if not user:
            return jsonify({"error": "User not found"}), 404
        
        # Log action after successful retrieval
        log_handler.log_view_user(user)
        
        return jsonify(user.dict()), 200
    except Exception as e:
        return jsonify({"error": "Failed to retrieve user", "message": str(e)}), 500


@app.route("/api/users", methods=["POST"])
@require_admin
def create_user():
    try:
        body = _json_body()
        user = User(**body)
        created = user_service.create_user(user)
        
        # Log action after successful creation
        log_handler.log_create_user(created)
        
        return jsonify(created.dict()), 201
    except UserAlreadyExistsError as e:
        return jsonify({"error": str(e)}), 409
    except InvalidUserDataError as e:
        return jsonify({"error": str(e)}), 400
    except UnauthorizedOperationError as e:
        return jsonify({"error": str(e)}), 403
    except Exception as e:
        return jsonify({"error": "Failed to create user", "message": str(e)}), 500


@app.route("/api/users/<username>", methods=["PUT"])
@require_admin
def update_user(username: str):
    try:
        body = _json_body()
        # Service returns both existing and updated users to avoid redundant calls
        existing_user, updated = user_service.update_user(username, body)
        
        # Log action after successful update (handler builds updated_fields internally)
        log_handler.log_update_user(username, existing_user, body)
        
        return jsonify(updated.dict()), 200
    except UserNotFoundError as e:
        return jsonify({"error": str(e)}), 404
    except UserAlreadyExistsError as e:
        return jsonify({"error": str(e)}), 409
    except (InvalidUserDataError, DisabledUserOperationError) as e:
        return jsonify({"error": str(e)}), 400
    except (UnauthorizedOperationError, RootAdminProtectedError) as e:
        return jsonify({"error": str(e)}), 403
    except Exception as e:
        return jsonify({"error": "Failed to update user", "message": str(e)}), 500


@app.route("/api/users/<username>", methods=["DELETE"])
@require_admin
def disable_user(username: str):
    try:
        disabled = user_service.disable_user(username)
        
        # Log action after successful disable
        log_handler.log_disable_user(disabled)
        
        return jsonify(disabled.dict()), 200
    except UserNotFoundError as e:
        return jsonify({"error": str(e)}), 404
    except (UnauthorizedOperationError, RootAdminProtectedError) as e:
        return jsonify({"error": str(e)}), 403
    except Exception as e:
        return jsonify({"error": "Failed to disable user", "message": str(e)}), 500


# Optional: health
@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"}), 200


