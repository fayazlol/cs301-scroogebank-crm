from flask import Flask, g, jsonify
from flask_cors import CORS
from app.config.settings import get_settings
from app.database.connection import db_connection
from app.routes.accounts import accounts_bp
from app.routes.health import health_bp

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
    CORS(app, resources={
        r"/*": {
            "origins": "https://crm.itsag1t3.com",
            "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization", "X-Amzn-Oidc-Data", "X-Amzn-Oidc-Identity"]
        }
    }, supports_credentials=True)
    
    # Initialize database
    db_connection.initialize()
    
    # Temporary endpoint to initialize database schema (must be before blueprints)
    @app.route('/api/accounts/_internal/init-db', methods=['POST'])
    def init_database():
        """One-time endpoint to create database tables"""
        try:
            import os
            from sqlalchemy import text
            
            # Read the SQL script file
            sql_file_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'init_postgres.sql')
            with open(sql_file_path, 'r') as f:
                sql_script = f.read()
            
            # Use the private _engine attribute
            with db_connection._engine.connect() as conn:
                conn.execute(text(sql_script))
                conn.commit()
            
            return jsonify({'message': 'Database initialized successfully!'}), 200
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    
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
    app.run(host='0.0.0.0', port=8081, debug=settings.DEBUG)
