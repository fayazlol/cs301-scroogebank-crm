from flask import Flask, g
from flask_cors import CORS
from app.config.settings import get_settings
from app.database.connection import db_connection
from app.api.routes.accounts import accounts_bp
from app.api.routes.health import health_bp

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
    
    # Initialize database
    db_connection.initialize()
    
    # Register blueprints
    app.register_blueprint(health_bp)
    app.register_blueprint(accounts_bp)
    
    # Request teardown - cleanup database session
    @app.teardown_appcontext
    def shutdown_session(exception=None):
        db_connection.remove_session()
    
    # Error handlers
    @app.errorhandler(404)
    def not_found(error):
        return {'error': 'Not found'}, 404
    
    @app.errorhandler(500)
    def internal_error(error):
        db_connection.remove_session()
        return {'error': 'Internal server error'}, 500
    
    return app

# Create app instance
app = create_app()

if __name__ == '__main__':
    settings = get_settings()
    app.run(host='0.0.0.0', port=8000, debug=settings.DEBUG)