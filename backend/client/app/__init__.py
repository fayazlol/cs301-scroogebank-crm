"""
Client Service Flask Application
Following the application factory pattern for better testability and configuration.
"""
from flask import Flask
from flask_cors import CORS
from app.config.settings import get_settings
from app.database.connection import db_connection
from app.routes import client_bp


def create_app():
    """Application factory pattern"""
    app = Flask(__name__)
    
    # Load settings
    settings = get_settings()
    app.config['DEBUG'] = settings.DEBUG
    
    # Enable CORS
    CORS(app, resources={
        r"/*": {
            "origins": "*",  # Configure appropriately for production
            "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization"]
        }
    })
    
    # Initialize database connection
    db_connection.initialize()
    
    # Register blueprints
    app.register_blueprint(client_bp, url_prefix='/api/clients')
    
    # Request teardown - cleanup database session
    @app.teardown_appcontext
    def shutdown_session(exception=None):
        """Clean up database session at end of request"""
        db_connection.remove_session()
    
    # Error handlers
    @app.errorhandler(404)
    def not_found(error):
        return {'error': 'Not found'}, 404
    
    @app.errorhandler(500)
    def internal_error(error):
        """Handle internal server errors and cleanup database session"""
        db_connection.remove_session()
        return {'error': 'Internal server error'}, 500
    
    return app


# Create app instance
app = create_app()


if __name__ == '__main__':
    settings = get_settings()
    app.run(host='0.0.0.0', port=8000, debug=settings.DEBUG)
