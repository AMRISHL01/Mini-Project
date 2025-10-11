"""
API Blueprints
"""

from flask import Blueprint
from .fields import fields_bp
from .analysis import analysis_bp
from .alerts import alerts_bp
from .upload import upload_bp
from .metrics import metrics_bp
from .feedback import feedback_bp


def register_blueprints(app):
    """Register all API blueprints"""
    api_prefix = f'/api/{app.config.get("API_VERSION", "v1")}'
    
    app.register_blueprint(fields_bp, url_prefix=f'{api_prefix}/fields')
    app.register_blueprint(analysis_bp, url_prefix=f'{api_prefix}/analysis')
    app.register_blueprint(alerts_bp, url_prefix=f'{api_prefix}/alerts')
    app.register_blueprint(upload_bp, url_prefix=f'{api_prefix}/upload')
    app.register_blueprint(metrics_bp, url_prefix=f'{api_prefix}/metrics')
    app.register_blueprint(feedback_bp, url_prefix=f'{api_prefix}/feedback')
