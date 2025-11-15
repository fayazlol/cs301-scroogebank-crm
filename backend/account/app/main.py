from flask import Flask, g, jsonify
from flask_cors import CORS
from app.config.settings import get_settings
from app.database.connection import db_connection
from app.routes.accounts import accounts_bp
from app.routes.health import health_bp
import logging
from sqlalchemy import text, inspect

logger = logging.getLogger(__name__)  


def _initialize_database_schema():
    """Initialize database schema by running the SQL script if tables don't exist"""
    try:
        # Check if the accounts table already exists
        inspector = inspect(db_connection._engine)
        if 'accounts' in inspector.get_table_names():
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
 


def create_app():
    """Application factory pattern"""
    app = Flask(__name__)
    
    settings = get_settings()
    app.config['DEBUG'] = settings.DEBUG
    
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
    db_connection.initialize()
    _initialize_database_schema()
    
    # manual endpoint to reinitialize database schema 
    @app.route('/api/accounts/_internal/init-db', methods=['POST'])
    def init_database():
        """Manual endpoint to reinitialize database tables"""
        try:
            _initialize_database_schema()
            return jsonify({'message': 'Database reinitialized successfully!'}), 200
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
