"""
Metrics API endpoints
"""

from flask import Blueprint, jsonify, request
from backend.database import db, Field, Analysis, Alert
from sqlalchemy import func
from datetime import datetime, timedelta
from loguru import logger

metrics_bp = Blueprint('metrics', __name__)


@metrics_bp.route('', methods=['GET'])
def get_metrics():
    """Get overall system metrics"""
    try:
        # Count totals
        total_fields = Field.query.count()
        total_analyses = Analysis.query.count()
        total_alerts = Alert.query.filter_by(status='active').count()
        
        # Recent activity (last 7 days)
        week_ago = datetime.utcnow() - timedelta(days=7)
        recent_analyses = Analysis.query.filter(Analysis.timestamp >= week_ago).count()
        
        # Average NDVI
        avg_ndvi = db.session.query(func.avg(Analysis.ndvi_mean))\
            .filter(Analysis.ndvi_mean.isnot(None)).scalar()
        
        # Pest statistics
        total_pests = db.session.query(func.sum(Analysis.pest_count)).scalar() or 0
        
        # Severity distribution
        severity_dist = db.session.query(
            Alert.severity,
            func.count(Alert.id)
        ).filter_by(status='active').group_by(Alert.severity).all()
        
        severity_counts = {severity: count for severity, count in severity_dist}
        
        return jsonify({
            'overview': {
                'total_fields': total_fields,
                'total_analyses': total_analyses,
                'active_alerts': total_alerts,
                'recent_analyses': recent_analyses
            },
            'vegetation_health': {
                'average_ndvi': float(avg_ndvi) if avg_ndvi else 0
            },
            'pest_detection': {
                'total_pests_detected': int(total_pests)
            },
            'alert_severity': severity_counts
        })
        
    except Exception as e:
        logger.error(f"Error fetching metrics: {e}")
        return jsonify({'error': str(e)}), 500


@metrics_bp.route('/timeseries', methods=['GET'])
def get_timeseries():
    """Get time series data"""
    try:
        days = request.args.get('days', 30, type=int)
        field_id = request.args.get('field_id', type=int)
        
        start_date = datetime.utcnow() - timedelta(days=days)
        
        query = Analysis.query.filter(Analysis.timestamp >= start_date)
        
        if field_id:
            query = query.filter_by(field_id=field_id)
        
        analyses = query.order_by(Analysis.timestamp).all()
        
        # Format time series data
        timeseries = {
            'dates': [],
            'ndvi': [],
            'pest_count': [],
            'alerts': []
        }
        
        for analysis in analyses:
            timeseries['dates'].append(analysis.timestamp.isoformat())
            timeseries['ndvi'].append(analysis.ndvi_mean if analysis.ndvi_mean else 0)
            timeseries['pest_count'].append(analysis.pest_count or 0)
            timeseries['alerts'].append(len(analysis.alerts))
        
        return jsonify(timeseries)
        
    except Exception as e:
        logger.error(f"Error fetching timeseries: {e}")
        return jsonify({'error': str(e)}), 500


@metrics_bp.route('/dashboard', methods=['GET'])
def get_dashboard_data():
    """Get comprehensive dashboard data"""
    try:
        # Recent analyses
        recent_analyses = Analysis.query.order_by(Analysis.timestamp.desc()).limit(10).all()
        
        # Active alerts
        active_alerts = Alert.query.filter_by(status='active')\
            .order_by(Alert.created_at.desc()).limit(10).all()
        
        # Field statistics
        fields = Field.query.all()
        field_stats = []
        
        for field in fields:
            latest_analysis = Analysis.query.filter_by(field_id=field.id)\
                .order_by(Analysis.timestamp.desc()).first()
            
            field_stats.append({
                'field': field.to_dict(),
                'latest_analysis': latest_analysis.to_dict() if latest_analysis else None
            })
        
        return jsonify({
            'recent_analyses': [a.to_dict() for a in recent_analyses],
            'active_alerts': [a.to_dict() for a in active_alerts],
            'field_statistics': field_stats
        })
        
    except Exception as e:
        logger.error(f"Error fetching dashboard data: {e}")
        return jsonify({'error': str(e)}), 500
