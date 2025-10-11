"""
Flask Backend API
Main application entry point
"""

from flask import Flask, jsonify, request, send_file
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from loguru import logger
from pathlib import Path
import sys

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from config import Config
from backend.api import register_blueprints
from backend.database import db, init_db

# Initialize Flask app
app = Flask(__name__)
config = Config()

# Configuration
app.config['SECRET_KEY'] = config.SECRET_KEY
app.config['SQLALCHEMY_DATABASE_URI'] = config.DATABASE_URL
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB max upload

# CORS
CORS(app, origins=config.CORS_ORIGINS)

# Initialize database
db.init_app(app)

# Register API blueprints
register_blueprints(app)

# Setup logging
logger.add(
    config.LOG_FILE,
    rotation="10 MB",
    retention="30 days",
    level=config.LOG_LEVEL
)


@app.route('/')
def index():
    """API root endpoint"""
    return jsonify({
        'name': 'Smart Crop Detection API',
        'version': config.API_VERSION,
        'status': 'running',
        'endpoints': {
            'fields': f'/api/{config.API_VERSION}/fields',
            'analysis': f'/api/{config.API_VERSION}/analysis',
            'alerts': f'/api/{config.API_VERSION}/alerts',
            'upload': f'/api/{config.API_VERSION}/upload',
            'metrics': f'/api/{config.API_VERSION}/metrics'
        }
    })


@app.route('/health')
def health():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'database': 'connected' if db.engine else 'disconnected'
    })


@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors"""
    return jsonify({'error': 'Not found'}), 404


@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors"""
    logger.error(f"Internal error: {error}")
    return jsonify({'error': 'Internal server error'}), 500


def create_app():
    """Application factory"""
    with app.app_context():
        init_db()
    return app


if __name__ == '__main__':
    # Create tables
    with app.app_context():
        init_db()
    
    # Run app
    logger.info(f"Starting Flask server on {config.BACKEND_HOST}:{config.BACKEND_PORT}")
    app.run(
        host=config.BACKEND_HOST,
        port=config.BACKEND_PORT,
        debug=config.DEBUG
    )
