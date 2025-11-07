"""
Client Service Flask Application
Following the application factory pattern for better testability and configuration.
"""
import os
import logging
from flask import Flask, jsonify
from flask_cors import CORS
from pydantic import ValidationError
from app.config.settings import get_settings
from app.database.connection import db_connection
from app.routes.client import client_bp
from app.routes.health import health_bp
from app.exceptions.client_exceptions import (
    ClientNotFoundError,
    DuplicateEmailError,
    DuplicatePhoneError,
    InvalidClientDataError
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def create_app():
    """Application factory pattern"""
    app = Flask(__name__)
    
    # Load settings
    settings = get_settings()
    app.config['DEBUG'] = settings.DEBUG
    
    # Enable CORS - configure allowed origins from environment
    allowed_origins = os.getenv('CORS_ALLOWED_ORIGINS', '*').split(',')
    if allowed_origins == ['*']:
        # Allow all origins (useful for development)
        CORS(app, resources={
            r"/*": {
                "origins": "*",
                "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
                "allow_headers": ["Content-Type", "Authorization", "X-Amzn-Oidc-Data"],
                "supports_credentials": True
            }
        })
    else:
        # Restrict to specific origins (production)
        CORS(app, resources={
            r"/*": {
                "origins": allowed_origins,
                "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
                "allow_headers": ["Content-Type", "Authorization", "X-Amzn-Oidc-Data"],
                "supports_credentials": True
            }
        })
    
    # Initialize database connection
    db_connection.initialize()
    
    # Temporary endpoint to initialize database schema (must be before blueprints)
    @app.route('/api/clients/_internal/init-db', methods=['POST'])
    def init_database():
        """One-time endpoint to create database tables"""
        try:
            import os
            from sqlalchemy import text
            
            # Read the SQL script file (in /app directory in container)
            sql_file_path = '/app/init_postgres.sql'
            with open(sql_file_path, 'r') as f:
                sql_script = f.read()
            
            # Use the private _engine attribute
            with db_connection._engine.connect() as conn:
                conn.execute(text(sql_script))
                conn.commit()
            
            return jsonify({'message': 'Database initialized successfully!'}), 200
        except Exception as e:
            logger.error(f"Database initialization failed: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
            return jsonify({'error': str(e)}), 500
    
    # Register blueprints
    app.register_blueprint(health_bp)
    app.register_blueprint(client_bp)
    
    # Request teardown - cleanup database session
    @app.teardown_appcontext
    def shutdown_session(exception=None):
        """Clean up database session at end of request"""
        db_connection.remove_session()
    
    # Error handlers for HTTP status codes
    @app.errorhandler(404)
    def not_found(error):
        """Handle 404 Not Found errors"""
        return jsonify({'error': 'Not found'}), 404
    
    @app.errorhandler(400)
    def bad_request(error):
        """Handle 400 Bad Request errors"""
        return jsonify({'error': 'Bad request'}), 400
    
    @app.errorhandler(500)
    def internal_error(error):
        """Handle internal server errors and cleanup database session"""
        import traceback
        logger.error(f"ERROR 500: {str(error)}")
        logger.error(f"Traceback: {traceback.format_exc()}")
        db_connection.remove_session()
        return jsonify({'error': 'Internal server error'}), 500
    
    @app.errorhandler(Exception)
    def handle_exception(error):
        """Handle all unhandled exceptions"""
        import traceback
        logger.error(f"UNHANDLED EXCEPTION: {str(error)}")
        logger.error(f"Exception type: {type(error).__name__}")
        logger.error(f"Traceback: {traceback.format_exc()}")
        db_connection.remove_session()
        return jsonify({'error': 'Internal server error'}), 500
    
    # Error handlers for custom exceptions
    @app.errorhandler(ClientNotFoundError)
    def handle_client_not_found(error):
        """Handle client not found errors"""
        return jsonify({'error': str(error)}), 404
    
    @app.errorhandler(DuplicateEmailError)
    def handle_duplicate_email(error):
        """Handle duplicate email errors"""
        return jsonify({'error': str(error)}), 409
    
    @app.errorhandler(DuplicatePhoneError)
    def handle_duplicate_phone(error):
        """Handle duplicate phone errors"""
        return jsonify({'error': str(error)}), 409
    
    @app.errorhandler(InvalidClientDataError)
    def handle_invalid_client_data(error):
        """Handle invalid client data errors"""
        return jsonify({'error': str(error)}), 400
    
    @app.errorhandler(ValidationError)
    def handle_validation_error(error):
        """Handle Pydantic validation errors"""
        return jsonify({
            'error': 'Validation error',
            'details': error.errors()
        }), 400
    
    return app


# Create app instance
app = create_app()


if __name__ == '__main__':
    settings = get_settings()
    app.run(host='0.0.0.0', port=8000, debug=settings.DEBUG)
