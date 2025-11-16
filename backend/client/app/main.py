from flask import Flask, jsonify
from flask_cors import CORS
from app.config.settings import get_settings
from app.database.connection import db_connection
from app.cache import initialize_cache
from app.routes.client import client_bp
from app.routes.health import health_bp
from app.exceptions.client_exceptions import (
    ClientNotFoundError,
    DuplicateEmailError,
    DuplicatePhoneError,
    InvalidClientDataError
)
import logging
import sys
from sqlalchemy import text, inspect

# Configure logging to output to stdout/stderr for CloudWatch
# CloudWatch captures stdout and stderr from containers
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)  # Output to stdout for CloudWatch
    ],
    force=True  # Override any existing configuration 
)

# Configure Flask's logger
logging.getLogger('werkzeug').setLevel(logging.INFO)

logger = logging.getLogger(__name__)
logger.info("=== APPLICATION: Logging configured, application starting ===")


def _initialize_database_schema():
    """Initialize database schema by running the SQL script if tables don't exist"""
    try:
        # Check if the clients table already exists
        inspector = inspect(db_connection._engine)
        if 'clients' in inspector.get_table_names():
            logger.info("Database tables already exist, skipping initialization")
            return
        
        logger.info("Initializing database schema...")
        
        # Read the SQL script file (in /app directory in container)
        sql_file_path = '/app/init_postgres.sql'
        with open(sql_file_path, 'r') as f:
            sql_script = f.read()
        
        # Execute the SQL script
        with db_connection._engine.connect() as conn:
            conn.execute(text(sql_script))
            conn.commit()
        
        logger.info("Database schema initialized successfully!")
        
    except FileNotFoundError:
        logger.warning(f"SQL initialization script not found at {sql_file_path}")
    except Exception as e:
        logger.error(f"Failed to initialize database schema: {str(e)}")
        # Don't raise the exception - let the app continue even if schema init fails
        # This allows the manual endpoint to be used as a fallback


def create_app():
    """Application factory pattern"""
    app = Flask(__name__)
    
    # Load settings
    settings = get_settings()
    app.config['DEBUG'] = settings.DEBUG
    
    # Enable CORS
    # For local development, allow requests from the frontend dev server and
    # support credentials so cookies can be used for authentication.
    # In production, replace the origin with your deployed frontend domain.
    import os
    secret_key = os.getenv('FLASK_SECRET_KEY')
    if not secret_key:
        raise ValueError("FLASK_SECRET_KEY environment variable must be set for session management")
    app.config['SECRET_KEY'] = secret_key

    CORS(app, resources={
        r"/*": {
            "origins": "https://crm.itsag1t3.com",
            "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization", "X-Amzn-Oidc-Data", "X-Amzn-Oidc-Identity"]
        }
    }, supports_credentials=True)
    
    # Initialize database
    db_connection.initialize()
    
    # Eagerly initialize Redis cache at startup
    # This ensures connection is established early and configuration issues are detected immediately
    cache_manager = initialize_cache()
    if cache_manager.enabled:
        logger.info("Redis cache initialized and ready")
    else:
        logger.info("Redis cache not available - continuing without cache")
    
    # Automatically initialize database schema on startup
    _initialize_database_schema()
    
    # Temporary endpoint to manually reinitialize database schema if needed
    @app.route('/api/clients/_internal/init-db', methods=['POST'])
    def init_database():
        """Manual endpoint to reinitialize database tables"""
        try:
            _initialize_database_schema()
            return jsonify({'message': 'Database reinitialized successfully!'}), 200
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    
    # Register blueprints
    app.register_blueprint(health_bp)
    app.register_blueprint(client_bp)
    
    # Request teardown - cleanup database session
    @app.teardown_appcontext
    def shutdown_session(exception=None):
        db_connection.remove_session()
    
    # Error handlers
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({'error': 'Not found'}), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        db_connection.remove_session()
        # Return actual error message for debugging
        error_message = str(error) if error and str(error) else 'Internal server error'
        logger.error(f"Flask 500 error handler caught: {error_message}", exc_info=True)
        return jsonify({'error': error_message}), 500
    
    @app.errorhandler(Exception)
    def handle_exception(error):
        """Catch-all exception handler for unhandled exceptions"""
        db_connection.remove_session()
        error_message = str(error) if error and str(error) else 'Internal server error'
        logger.error(f"Unhandled exception: {type(error).__name__}: {error_message}", exc_info=True)
        return jsonify({'error': error_message}), 500
    
    # Error handlers for custom exceptions
    @app.errorhandler(ClientNotFoundError)
    def handle_client_not_found(error):
        return jsonify({'error': str(error)}), 404
    
    @app.errorhandler(DuplicateEmailError)
    def handle_duplicate_email(error):
        return jsonify({'error': str(error)}), 409
    
    @app.errorhandler(DuplicatePhoneError)
    def handle_duplicate_phone(error):
        return jsonify({'error': str(error)}), 409
    
    @app.errorhandler(InvalidClientDataError)
    def handle_invalid_client_data(error):
        return jsonify({'error': str(error)}), 400
    
    return app


# Create app instance
app = create_app()


if __name__ == '__main__':
    settings = get_settings()
    app.run(host='0.0.0.0', port=8000, debug=settings.DEBUG)