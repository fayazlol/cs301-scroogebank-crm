"""
Client Service Main Entry Point
Uses the application factory pattern from __init__.py
"""
from app import app
from app.config.settings import get_settings

if __name__ == '__main__':
    settings = get_settings()
    app.run(host='0.0.0.0', port=5001, debug=settings.DEBUG)
