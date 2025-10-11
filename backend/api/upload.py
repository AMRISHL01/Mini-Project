"""
Upload API endpoints
"""

from flask import Blueprint, jsonify, request
from werkzeug.utils import secure_filename
from pathlib import Path
import sys
from loguru import logger

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from config import Config
from inference import InferencePipeline
from backend.database import db, Analysis, Alert

upload_bp = Blueprint('upload', __name__)

config = Config()
ALLOWED_EXTENSIONS = {'jpg', 'jpeg', 'png', 'tif', 'tiff'}


def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@upload_bp.route('', methods=['POST'])
def upload_image():
    """Upload and process image"""
    try:
        # Check if file is present
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if not allowed_file(file.filename):
            return jsonify({'error': 'Invalid file type'}), 400
        
        # Get field_id from form
        field_id = request.form.get('field_id', type=int)
        if not field_id:
            return jsonify({'error': 'field_id required'}), 400
        
        # Save file
        filename = secure_filename(file.filename)
        upload_dir = config.RAW_IMAGES_DIR
        upload_dir.mkdir(parents=True, exist_ok=True)
        
        filepath = upload_dir / filename
        file.save(str(filepath))
        
        logger.info(f"File uploaded: {filename}")
        
        # Process image
        pipeline = InferencePipeline()
        results = pipeline.process_image(
            filepath,
            save_results=True,
            output_dir=config.RESULTS_DIR
        )
        
        # Save to database
        analysis = Analysis(
            field_id=field_id,
            image_path=str(filepath),
            pest_count=results['pest_detection']['total_detections'],
            pest_severity=results['pest_detection']['severity']['severity_level'],
            pest_details=results['pest_detection'],
            crop_distribution=results['crop_classification'].get('crop_distribution'),
            dominant_crop=results['crop_classification'].get('dominant_crop'),
            ndvi_mean=results['ndvi_analysis']['ndvi_mean'] if results.get('ndvi_analysis') else None,
            ndvi_std=results['ndvi_analysis']['ndvi_std'] if results.get('ndvi_analysis') else None,
            processing_time=results['processing_time_seconds']
        )
        
        db.session.add(analysis)
        db.session.flush()
        
        # Save alerts
        for alert_data in results.get('alerts', []):
            alert = Alert(
                analysis_id=analysis.id,
                alert_type=alert_data['type'],
                severity=alert_data['severity'],
                message=alert_data['message'],
                action_required=alert_data.get('action_required', False),
                details=alert_data.get('details')
            )
            db.session.add(alert)
        
        db.session.commit()
        
        logger.info(f"Analysis saved: {analysis.id}")
        
        return jsonify({
            'message': 'Image processed successfully',
            'analysis': analysis.to_dict(),
            'alerts': [alert.to_dict() for alert in analysis.alerts]
        }), 201
        
    except Exception as e:
        logger.error(f"Error processing upload: {e}")
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@upload_bp.route('/batch', methods=['POST'])
def upload_batch():
    """Upload and process multiple images"""
    try:
        if 'files' not in request.files:
            return jsonify({'error': 'No files provided'}), 400
        
        files = request.files.getlist('files')
        field_id = request.form.get('field_id', type=int)
        
        if not field_id:
            return jsonify({'error': 'field_id required'}), 400
        
        results = []
        
        for file in files:
            if file and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                filepath = config.RAW_IMAGES_DIR / filename
                file.save(str(filepath))
                
                results.append({
                    'filename': filename,
                    'status': 'uploaded'
                })
        
        logger.info(f"Batch upload: {len(results)} files")
        
        return jsonify({
            'message': f'{len(results)} files uploaded',
            'files': results
        }), 201
        
    except Exception as e:
        logger.error(f"Error in batch upload: {e}")
        return jsonify({'error': str(e)}), 500
