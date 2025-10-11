"""
Feedback API endpoints for continuous model improvement
"""

from flask import Blueprint, jsonify, request
from backend.database import db, Feedback
from loguru import logger

feedback_bp = Blueprint('feedback', __name__)


@feedback_bp.route('', methods=['POST'])
def submit_feedback():
    """Submit feedback on analysis results"""
    try:
        data = request.get_json()
        
        feedback = Feedback(
            analysis_id=data.get('analysis_id'),
            feedback_type=data.get('feedback_type'),
            is_correct=data.get('is_correct'),
            correction=data.get('correction'),
            comments=data.get('comments'),
            user=data.get('user')
        )
        
        db.session.add(feedback)
        db.session.commit()
        
        logger.info(f"Feedback submitted for analysis {feedback.analysis_id}")
        return jsonify(feedback.to_dict()), 201
        
    except Exception as e:
        logger.error(f"Error submitting feedback: {e}")
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@feedback_bp.route('', methods=['GET'])
def get_feedback():
    """Get all feedback"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 50, type=int)
        feedback_type = request.args.get('type')
        
        query = Feedback.query
        
        if feedback_type:
            query = query.filter_by(feedback_type=feedback_type)
        
        feedback_items = query.order_by(Feedback.created_at.desc())\
            .paginate(page=page, per_page=per_page, error_out=False)
        
        return jsonify({
            'feedback': [f.to_dict() for f in feedback_items.items],
            'total': feedback_items.total,
            'page': page,
            'per_page': per_page,
            'pages': feedback_items.pages
        })
        
    except Exception as e:
        logger.error(f"Error fetching feedback: {e}")
        return jsonify({'error': str(e)}), 500


@feedback_bp.route('/statistics', methods=['GET'])
def get_feedback_statistics():
    """Get feedback statistics for model improvement"""
    try:
        total_feedback = Feedback.query.count()
        correct_predictions = Feedback.query.filter_by(is_correct=True).count()
        
        accuracy = (correct_predictions / total_feedback * 100) if total_feedback > 0 else 0
        
        # Feedback by type
        pest_feedback = Feedback.query.filter_by(feedback_type='pest_detection').count()
        crop_feedback = Feedback.query.filter_by(feedback_type='crop_classification').count()
        
        return jsonify({
            'total_feedback': total_feedback,
            'correct_predictions': correct_predictions,
            'accuracy_percentage': accuracy,
            'feedback_by_type': {
                'pest_detection': pest_feedback,
                'crop_classification': crop_feedback
            }
        })
        
    except Exception as e:
        logger.error(f"Error fetching feedback statistics: {e}")
        return jsonify({'error': str(e)}), 500
