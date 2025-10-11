#!/usr/bin/env python3
"""
Database initialization script
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.app import app
from backend.database import db, init_db, Field
from loguru import logger


def create_sample_data():
    """Create sample field data for testing"""
    
    # Check if data already exists
    if Field.query.first():
        logger.info("Sample data already exists")
        return
    
    # Create sample fields
    sample_fields = [
        {
            'name': 'North Field',
            'location': {
                'lat': 37.7749,
                'lon': -122.4194,
                'bounds': [-122.42, 37.77, -122.41, 37.78]
            },
            'area_hectares': 25.5,
            'crop_type': 'wheat',
            'owner': 'John Doe'
        },
        {
            'name': 'South Field',
            'location': {
                'lat': 37.7649,
                'lon': -122.4294,
                'bounds': [-122.43, 37.76, -122.42, 37.77]
            },
            'area_hectares': 18.3,
            'crop_type': 'corn',
            'owner': 'Jane Smith'
        },
        {
            'name': 'East Field',
            'location': {
                'lat': 37.7849,
                'lon': -122.4094,
                'bounds': [-122.41, 37.78, -122.40, 37.79]
            },
            'area_hectares': 32.1,
            'crop_type': 'soybean',
            'owner': 'Bob Johnson'
        }
    ]
    
    for field_data in sample_fields:
        field = Field(**field_data)
        db.session.add(field)
    
    db.session.commit()
    logger.info(f"Created {len(sample_fields)} sample fields")


def main():
    """Main initialization function"""
    
    logger.info("Initializing database...")
    
    with app.app_context():
        # Create tables
        init_db()
        logger.info("Database tables created")
        
        # Create sample data
        create_sample_data()
    
    logger.info("Database initialization complete")


if __name__ == '__main__':
    main()
