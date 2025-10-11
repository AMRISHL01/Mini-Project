#!/usr/bin/env python3
"""
Simplified Demo Server for Smart Crop Detection Framework
Runs without heavy dependencies for quick testing
"""

from flask import Flask, jsonify, request
from flask_cors import CORS
from datetime import datetime
import json

app = Flask(__name__)
CORS(app)

# In-memory storage for demo
fields_db = [
    {
        'id': 1,
        'name': 'North Field',
        'location': {'lat': 37.7749, 'lon': -122.4194},
        'area_hectares': 25.5,
        'crop_type': 'wheat',
        'owner': 'John Doe'
    },
    {
        'id': 2,
        'name': 'South Field',
        'location': {'lat': 37.7649, 'lon': -122.4294},
        'area_hectares': 18.3,
        'crop_type': 'corn',
        'owner': 'Jane Smith'
    }
]

analyses_db = [
    {
        'id': 1,
        'field_id': 1,
        'timestamp': '2025-10-09T18:00:00',
        'pest_count': 12,
        'pest_severity': 'moderate',
        'dominant_crop': 'wheat',
        'ndvi_mean': 0.65,
        'processing_time': 2.3
    }
]

alerts_db = [
    {
        'id': 1,
        'type': 'pest_infestation',
        'severity': 'moderate',
        'message': 'Moderate pest activity detected in North Field',
        'status': 'active',
        'created_at': '2025-10-09T18:00:00'
    }
]


@app.route('/')
def index():
    """API root"""
    return jsonify({
        'name': 'Smart Crop Detection API (Demo)',
        'version': 'v1',
        'status': 'running',
        'message': 'Demo server running with mock data',
        'endpoints': {
            'health': '/health',
            'fields': '/api/v1/fields',
            'analyses': '/api/v1/analysis',
            'alerts': '/api/v1/alerts',
            'metrics': '/api/v1/metrics'
        }
    })


@app.route('/health')
def health():
    """Health check"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'mode': 'demo'
    })


@app.route('/api/v1/fields', methods=['GET'])
def get_fields():
    """Get all fields"""
    return jsonify({
        'fields': fields_db,
        'count': len(fields_db)
    })


@app.route('/api/v1/fields/<int:field_id>', methods=['GET'])
def get_field(field_id):
    """Get specific field"""
    field = next((f for f in fields_db if f['id'] == field_id), None)
    if field:
        return jsonify(field)
    return jsonify({'error': 'Field not found'}), 404


@app.route('/api/v1/fields', methods=['POST'])
def create_field():
    """Create new field"""
    data = request.get_json()
    new_id = max([f['id'] for f in fields_db]) + 1 if fields_db else 1
    
    new_field = {
        'id': new_id,
        'name': data.get('name', 'New Field'),
        'location': data.get('location', {}),
        'area_hectares': data.get('area_hectares', 0),
        'crop_type': data.get('crop_type', 'unknown'),
        'owner': data.get('owner', 'Unknown')
    }
    
    fields_db.append(new_field)
    return jsonify(new_field), 201


@app.route('/api/v1/analysis', methods=['GET'])
def get_analyses():
    """Get all analyses"""
    field_id = request.args.get('field_id', type=int)
    
    if field_id:
        filtered = [a for a in analyses_db if a['field_id'] == field_id]
        return jsonify({'analyses': filtered, 'count': len(filtered)})
    
    return jsonify({'analyses': analyses_db, 'count': len(analyses_db)})


@app.route('/api/v1/alerts', methods=['GET'])
def get_alerts():
    """Get all alerts"""
    status = request.args.get('status')
    
    if status:
        filtered = [a for a in alerts_db if a['status'] == status]
        return jsonify({'alerts': filtered, 'count': len(filtered)})
    
    return jsonify({'alerts': alerts_db, 'count': len(alerts_db)})


@app.route('/api/v1/alerts/active', methods=['GET'])
def get_active_alerts():
    """Get active alerts"""
    active = [a for a in alerts_db if a['status'] == 'active']
    return jsonify({'alerts': active, 'count': len(active)})


@app.route('/api/v1/metrics', methods=['GET'])
def get_metrics():
    """Get system metrics"""
    return jsonify({
        'overview': {
            'total_fields': len(fields_db),
            'total_analyses': len(analyses_db),
            'active_alerts': len([a for a in alerts_db if a['status'] == 'active']),
            'recent_analyses': len(analyses_db)
        },
        'vegetation_health': {
            'average_ndvi': 0.68
        },
        'pest_detection': {
            'total_pests_detected': sum(a.get('pest_count', 0) for a in analyses_db)
        },
        'alert_severity': {
            'moderate': 1,
            'high': 0,
            'critical': 0
        }
    })


@app.route('/api/v1/metrics/dashboard', methods=['GET'])
def get_dashboard():
    """Get dashboard data"""
    return jsonify({
        'recent_analyses': analyses_db[:10],
        'active_alerts': [a for a in alerts_db if a['status'] == 'active'],
        'field_statistics': [
            {
                'field': fields_db[0],
                'latest_analysis': analyses_db[0] if analyses_db else None
            }
        ]
    })


@app.route('/api/v1/upload', methods=['POST'])
def upload_image():
    """Mock upload endpoint"""
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    field_id = request.form.get('field_id', type=int)
    
    # Mock analysis result
    mock_analysis = {
        'id': len(analyses_db) + 1,
        'field_id': field_id,
        'timestamp': datetime.now().isoformat(),
        'pest_count': 8,
        'pest_severity': 'low',
        'dominant_crop': 'wheat',
        'ndvi_mean': 0.72,
        'processing_time': 1.5,
        'message': f'Mock analysis for {file.filename}'
    }
    
    analyses_db.append(mock_analysis)
    
    return jsonify({
        'message': 'Image processed successfully (mock)',
        'analysis': mock_analysis,
        'alerts': []
    }), 201


if __name__ == '__main__':
    print("=" * 60)
    print("🌾 Smart Crop Detection Framework - Demo Server")
    print("=" * 60)
    print("\n✅ Server starting on http://localhost:5000")
    print("\n📍 Available endpoints:")
    print("   • Health check:  http://localhost:5000/health")
    print("   • Fields:        http://localhost:5000/api/v1/fields")
    print("   • Analyses:      http://localhost:5000/api/v1/analysis")
    print("   • Alerts:        http://localhost:5000/api/v1/alerts")
    print("   • Metrics:       http://localhost:5000/api/v1/metrics")
    print("\n💡 This is a demo server with mock data")
    print("   For full functionality, install all dependencies:")
    print("   pip install -r requirements.txt")
    print("\n" + "=" * 60 + "\n")
    
    app.run(host='0.0.0.0', port=5000, debug=True)
