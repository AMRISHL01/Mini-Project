"""
Alerts API endpoints
"""

from flask import Blueprint, jsonify, request
from backend.database import db, Alert
from datetime import datetime
from loguru import logger

alerts_bp = Blueprint('alerts', __name__)


@alerts_bp.route('', methods=['GET'])
def get_alerts():
    """Get all alerts"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 50, type=int)
        status = request.args.get('status')
        severity = request.args.get('severity')
        
        query = Alert.query
        
        if status:
            query = query.filter_by(status=status)
        if severity:
            query = query.filter_by(severity=severity)
        
        alerts = query.order_by(Alert.created_at.desc())\
            .paginate(page=page, per_page=per_page, error_out=False)
        
        return jsonify({
            'alerts': [alert.to_dict() for alert in alerts.items],
            'total': alerts.total,
            'page': page,
            'per_page': per_page,
            'pages': alerts.pages
        })
        
    except Exception as e:
        logger.error(f"Error fetching alerts: {e}")
        return jsonify({'error': str(e)}), 500


@alerts_bp.route('/<int:alert_id>', methods=['GET'])
def get_alert(alert_id):
    """Get specific alert"""
    try:
        alert = Alert.query.get_or_404(alert_id)
        return jsonify(alert.to_dict())
    except Exception as e:
        logger.error(f"Error fetching alert {alert_id}: {e}")
        return jsonify({'error': str(e)}), 500


@alerts_bp.route('/<int:alert_id>/acknowledge', methods=['POST'])
def acknowledge_alert(alert_id):
    """Acknowledge an alert"""
    try:
        alert = Alert.query.get_or_404(alert_id)
        alert.status = 'acknowledged'
        alert.acknowledged_at = datetime.utcnow()
        
        db.session.commit()
        
        logger.info(f"Alert {alert_id} acknowledged")
        return jsonify(alert.to_dict())
        
    except Exception as e:
        logger.error(f"Error acknowledging alert {alert_id}: {e}")
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@alerts_bp.route('/<int:alert_id>/resolve', methods=['POST'])
def resolve_alert(alert_id):
    """Resolve an alert"""
    try:
        alert = Alert.query.get_or_404(alert_id)
        alert.status = 'resolved'
        alert.resolved_at = datetime.utcnow()
        
        db.session.commit()
        
        logger.info(f"Alert {alert_id} resolved")
        return jsonify(alert.to_dict())
        
    except Exception as e:
        logger.error(f"Error resolving alert {alert_id}: {e}")
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@alerts_bp.route('/active', methods=['GET'])
def get_active_alerts():
    """Get all active alerts"""
    try:
        alerts = Alert.query.filter_by(status='active')\
            .order_by(Alert.created_at.desc()).all()
        
        return jsonify({
            'alerts': [alert.to_dict() for alert in alerts],
            'count': len(alerts)
        })
        
    except Exception as e:
        logger.error(f"Error fetching active alerts: {e}")
        return jsonify({'error': str(e)}), 500
