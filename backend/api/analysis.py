"""
Analysis API endpoints
"""

from flask import Blueprint, jsonify, request
from backend.database import db, Analysis, Alert
from datetime import datetime
from loguru import logger

analysis_bp = Blueprint('analysis', __name__)


@analysis_bp.route('', methods=['GET'])
def get_analyses():
    """Get all analyses with pagination"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        field_id = request.args.get('field_id', type=int)
        
        query = Analysis.query
        
        if field_id:
            query = query.filter_by(field_id=field_id)
        
        analyses = query.order_by(Analysis.timestamp.desc())\
            .paginate(page=page, per_page=per_page, error_out=False)
        
        return jsonify({
            'analyses': [analysis.to_dict() for analysis in analyses.items],
            'total': analyses.total,
            'page': page,
            'per_page': per_page,
            'pages': analyses.pages
        })
        
    except Exception as e:
        logger.error(f"Error fetching analyses: {e}")
        return jsonify({'error': str(e)}), 500


@analysis_bp.route('/<int:analysis_id>', methods=['GET'])
def get_analysis(analysis_id):
    """Get specific analysis"""
    try:
        analysis = Analysis.query.get_or_404(analysis_id)
        
        # Include alerts
        result = analysis.to_dict()
        result['alerts'] = [alert.to_dict() for alert in analysis.alerts]
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Error fetching analysis {analysis_id}: {e}")
        return jsonify({'error': str(e)}), 500


@analysis_bp.route('', methods=['POST'])
def create_analysis():
    """Create new analysis record"""
    try:
        data = request.get_json()
        
        analysis = Analysis(
            field_id=data.get('field_id'),
            image_path=data.get('image_path'),
            pest_count=data.get('pest_count', 0),
            pest_severity=data.get('pest_severity'),
            pest_details=data.get('pest_details'),
            crop_distribution=data.get('crop_distribution'),
            dominant_crop=data.get('dominant_crop'),
            ndvi_mean=data.get('ndvi_mean'),
            ndvi_std=data.get('ndvi_std'),
            health_status=data.get('health_status'),
            processing_time=data.get('processing_time')
        )
        
        db.session.add(analysis)
        db.session.flush()
        
        # Add alerts if any
        for alert_data in data.get('alerts', []):
            alert = Alert(
                analysis_id=analysis.id,
                alert_type=alert_data.get('type'),
                severity=alert_data.get('severity'),
                message=alert_data.get('message'),
                action_required=alert_data.get('action_required', False),
                details=alert_data.get('details')
            )
            db.session.add(alert)
        
        db.session.commit()
        
        logger.info(f"Created analysis {analysis.id} for field {analysis.field_id}")
        return jsonify(analysis.to_dict()), 201
        
    except Exception as e:
        logger.error(f"Error creating analysis: {e}")
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@analysis_bp.route('/<int:analysis_id>', methods=['DELETE'])
def delete_analysis(analysis_id):
    """Delete analysis"""
    try:
        analysis = Analysis.query.get_or_404(analysis_id)
        db.session.delete(analysis)
        db.session.commit()
        
        logger.info(f"Deleted analysis {analysis_id}")
        return jsonify({'message': 'Analysis deleted successfully'})
        
    except Exception as e:
        logger.error(f"Error deleting analysis {analysis_id}: {e}")
        db.session.rollback()
        return jsonify({'error': str(e)}), 500
