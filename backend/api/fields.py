"""
Fields API endpoints
"""

from flask import Blueprint, jsonify, request
from backend.database import db, Field, Analysis
from loguru import logger

fields_bp = Blueprint('fields', __name__)


@fields_bp.route('', methods=['GET'])
def get_fields():
    """Get all fields"""
    try:
        fields = Field.query.all()
        return jsonify({
            'fields': [field.to_dict() for field in fields],
            'count': len(fields)
        })
    except Exception as e:
        logger.error(f"Error fetching fields: {e}")
        return jsonify({'error': str(e)}), 500


@fields_bp.route('/<int:field_id>', methods=['GET'])
def get_field(field_id):
    """Get specific field"""
    try:
        field = Field.query.get_or_404(field_id)
        return jsonify(field.to_dict())
    except Exception as e:
        logger.error(f"Error fetching field {field_id}: {e}")
        return jsonify({'error': str(e)}), 500


@fields_bp.route('', methods=['POST'])
def create_field():
    """Create new field"""
    try:
        data = request.get_json()
        
        field = Field(
            name=data.get('name'),
            location=data.get('location'),
            area_hectares=data.get('area_hectares'),
            crop_type=data.get('crop_type'),
            owner=data.get('owner')
        )
        
        db.session.add(field)
        db.session.commit()
        
        logger.info(f"Created field: {field.name}")
        return jsonify(field.to_dict()), 201
        
    except Exception as e:
        logger.error(f"Error creating field: {e}")
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@fields_bp.route('/<int:field_id>', methods=['PUT'])
def update_field(field_id):
    """Update field"""
    try:
        field = Field.query.get_or_404(field_id)
        data = request.get_json()
        
        if 'name' in data:
            field.name = data['name']
        if 'location' in data:
            field.location = data['location']
        if 'area_hectares' in data:
            field.area_hectares = data['area_hectares']
        if 'crop_type' in data:
            field.crop_type = data['crop_type']
        if 'owner' in data:
            field.owner = data['owner']
        
        db.session.commit()
        
        logger.info(f"Updated field: {field.name}")
        return jsonify(field.to_dict())
        
    except Exception as e:
        logger.error(f"Error updating field {field_id}: {e}")
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@fields_bp.route('/<int:field_id>', methods=['DELETE'])
def delete_field(field_id):
    """Delete field"""
    try:
        field = Field.query.get_or_404(field_id)
        db.session.delete(field)
        db.session.commit()
        
        logger.info(f"Deleted field: {field.name}")
        return jsonify({'message': 'Field deleted successfully'})
        
    except Exception as e:
        logger.error(f"Error deleting field {field_id}: {e}")
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@fields_bp.route('/<int:field_id>/analyses', methods=['GET'])
def get_field_analyses(field_id):
    """Get all analyses for a field"""
    try:
        field = Field.query.get_or_404(field_id)
        
        # Pagination
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        
        analyses = Analysis.query.filter_by(field_id=field_id)\
            .order_by(Analysis.timestamp.desc())\
            .paginate(page=page, per_page=per_page, error_out=False)
        
        return jsonify({
            'field': field.to_dict(),
            'analyses': [analysis.to_dict() for analysis in analyses.items],
            'total': analyses.total,
            'page': page,
            'per_page': per_page,
            'pages': analyses.pages
        })
        
    except Exception as e:
        logger.error(f"Error fetching analyses for field {field_id}: {e}")
        return jsonify({'error': str(e)}), 500


@fields_bp.route('/<int:field_id>/statistics', methods=['GET'])
def get_field_statistics(field_id):
    """Get statistics for a field"""
    try:
        field = Field.query.get_or_404(field_id)
        analyses = Analysis.query.filter_by(field_id=field_id).all()
        
        if not analyses:
            return jsonify({
                'field': field.to_dict(),
                'statistics': {
                    'total_analyses': 0,
                    'avg_pest_count': 0,
                    'avg_ndvi': 0
                }
            })
        
        total_pests = sum(a.pest_count for a in analyses if a.pest_count)
        ndvi_values = [a.ndvi_mean for a in analyses if a.ndvi_mean is not None]
        
        stats = {
            'total_analyses': len(analyses),
            'total_pests_detected': total_pests,
            'avg_pest_count': total_pests / len(analyses) if analyses else 0,
            'avg_ndvi': sum(ndvi_values) / len(ndvi_values) if ndvi_values else 0,
            'latest_analysis': analyses[-1].to_dict() if analyses else None
        }
        
        return jsonify({
            'field': field.to_dict(),
            'statistics': stats
        })
        
    except Exception as e:
        logger.error(f"Error fetching statistics for field {field_id}: {e}")
        return jsonify({'error': str(e)}), 500
