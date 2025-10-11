"""
Database models and initialization
"""

from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from sqlalchemy import JSON

db = SQLAlchemy()


class Field(db.Model):
    """Field/farm model"""
    __tablename__ = 'fields'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    location = db.Column(JSON)  # {lat, lon, bounds}
    area_hectares = db.Column(db.Float)
    crop_type = db.Column(db.String(50))
    owner = db.Column(db.String(100))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    analyses = db.relationship('Analysis', backref='field', lazy=True, cascade='all, delete-orphan')
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'location': self.location,
            'area_hectares': self.area_hectares,
            'crop_type': self.crop_type,
            'owner': self.owner,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }


class Analysis(db.Model):
    """Analysis results model"""
    __tablename__ = 'analyses'
    
    id = db.Column(db.Integer, primary_key=True)
    field_id = db.Column(db.Integer, db.ForeignKey('fields.id'), nullable=False)
    image_path = db.Column(db.String(500))
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Results
    pest_count = db.Column(db.Integer, default=0)
    pest_severity = db.Column(db.String(20))
    pest_details = db.Column(JSON)
    
    crop_distribution = db.Column(JSON)
    dominant_crop = db.Column(db.String(50))
    
    ndvi_mean = db.Column(db.Float)
    ndvi_std = db.Column(db.Float)
    health_status = db.Column(db.String(20))
    
    processing_time = db.Column(db.Float)
    
    # Relationships
    alerts = db.relationship('Alert', backref='analysis', lazy=True, cascade='all, delete-orphan')
    
    def to_dict(self):
        return {
            'id': self.id,
            'field_id': self.field_id,
            'image_path': self.image_path,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None,
            'pest_detection': {
                'count': self.pest_count,
                'severity': self.pest_severity,
                'details': self.pest_details
            },
            'crop_classification': {
                'distribution': self.crop_distribution,
                'dominant_crop': self.dominant_crop
            },
            'ndvi_analysis': {
                'mean': self.ndvi_mean,
                'std': self.ndvi_std,
                'health_status': self.health_status
            },
            'processing_time': self.processing_time
        }


class Alert(db.Model):
    """Alert model"""
    __tablename__ = 'alerts'
    
    id = db.Column(db.Integer, primary_key=True)
    analysis_id = db.Column(db.Integer, db.ForeignKey('analyses.id'))
    alert_type = db.Column(db.String(50), nullable=False)
    severity = db.Column(db.String(20), nullable=False)
    message = db.Column(db.Text, nullable=False)
    action_required = db.Column(db.Boolean, default=False)
    details = db.Column(JSON)
    
    status = db.Column(db.String(20), default='active')  # active, acknowledged, resolved
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    acknowledged_at = db.Column(db.DateTime)
    resolved_at = db.Column(db.DateTime)
    
    def to_dict(self):
        return {
            'id': self.id,
            'analysis_id': self.analysis_id,
            'type': self.alert_type,
            'severity': self.severity,
            'message': self.message,
            'action_required': self.action_required,
            'details': self.details,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'acknowledged_at': self.acknowledged_at.isoformat() if self.acknowledged_at else None,
            'resolved_at': self.resolved_at.isoformat() if self.resolved_at else None
        }


class Feedback(db.Model):
    """User feedback for model improvement"""
    __tablename__ = 'feedback'
    
    id = db.Column(db.Integer, primary_key=True)
    analysis_id = db.Column(db.Integer, db.ForeignKey('analyses.id'))
    feedback_type = db.Column(db.String(50))  # pest_detection, crop_classification
    is_correct = db.Column(db.Boolean)
    correction = db.Column(JSON)  # Corrected labels/annotations
    comments = db.Column(db.Text)
    user = db.Column(db.String(100))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'analysis_id': self.analysis_id,
            'feedback_type': self.feedback_type,
            'is_correct': self.is_correct,
            'correction': self.correction,
            'comments': self.comments,
            'user': self.user,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


def init_db():
    """Initialize database tables"""
    db.create_all()
    from loguru import logger
    logger.info("Database tables created")
