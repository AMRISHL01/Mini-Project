# API Documentation

Base URL: `http://localhost:5000/api/v1`

## Authentication

Currently, the API is open. For production, implement JWT authentication.

## Endpoints

### Fields

#### List all fields
```http
GET /fields
```

Response:
```json
{
  "fields": [
    {
      "id": 1,
      "name": "North Field",
      "location": {"lat": 37.7749, "lon": -122.4194},
      "area_hectares": 25.5,
      "crop_type": "wheat",
      "owner": "John Doe"
    }
  ],
  "count": 1
}
```

#### Get field by ID
```http
GET /fields/{id}
```

#### Create field
```http
POST /fields
Content-Type: application/json

{
  "name": "South Field",
  "location": {"lat": 37.7649, "lon": -122.4294},
  "area_hectares": 18.3,
  "crop_type": "corn",
  "owner": "Jane Smith"
}
```

#### Update field
```http
PUT /fields/{id}
Content-Type: application/json

{
  "crop_type": "soybean"
}
```

#### Delete field
```http
DELETE /fields/{id}
```

#### Get field analyses
```http
GET /fields/{id}/analyses?page=1&per_page=20
```

#### Get field statistics
```http
GET /fields/{id}/statistics
```

### Analysis

#### List analyses
```http
GET /analysis?page=1&per_page=20&field_id=1
```

#### Get analysis by ID
```http
GET /analysis/{id}
```

Response:
```json
{
  "id": 1,
  "field_id": 1,
  "timestamp": "2025-10-09T18:00:00",
  "pest_detection": {
    "count": 12,
    "severity": "moderate",
    "details": {...}
  },
  "crop_classification": {
    "dominant_crop": "wheat",
    "distribution": {...}
  },
  "ndvi_analysis": {
    "mean": 0.65,
    "std": 0.12
  },
  "alerts": [...]
}
```

#### Create analysis
```http
POST /analysis
Content-Type: application/json

{
  "field_id": 1,
  "pest_count": 5,
  "ndvi_mean": 0.7
}
```

### Alerts

#### List alerts
```http
GET /alerts?page=1&per_page=50&status=active&severity=high
```

#### Get alert by ID
```http
GET /alerts/{id}
```

#### Acknowledge alert
```http
POST /alerts/{id}/acknowledge
```

#### Resolve alert
```http
POST /alerts/{id}/resolve
```

#### Get active alerts
```http
GET /alerts/active
```

### Upload

#### Upload single image
```http
POST /upload
Content-Type: multipart/form-data

file: <image_file>
field_id: 1
```

Response:
```json
{
  "message": "Image processed successfully",
  "analysis": {...},
  "alerts": [...]
}
```

#### Upload multiple images
```http
POST /upload/batch
Content-Type: multipart/form-data

files: <image_files>
field_id: 1
```

### Metrics

#### Get system metrics
```http
GET /metrics
```

Response:
```json
{
  "overview": {
    "total_fields": 10,
    "total_analyses": 150,
    "active_alerts": 3
  },
  "vegetation_health": {
    "average_ndvi": 0.68
  },
  "pest_detection": {
    "total_pests_detected": 245
  }
}
```

#### Get time series data
```http
GET /metrics/timeseries?days=30&field_id=1
```

#### Get dashboard data
```http
GET /metrics/dashboard
```

### Feedback

#### Submit feedback
```http
POST /feedback
Content-Type: application/json

{
  "analysis_id": 1,
  "feedback_type": "pest_detection",
  "is_correct": false,
  "correction": {
    "actual_class": "beetle",
    "bbox": {...}
  },
  "comments": "Misclassified as aphid",
  "user": "farmer@example.com"
}
```

#### Get feedback
```http
GET /feedback?page=1&per_page=50&type=pest_detection
```

#### Get feedback statistics
```http
GET /feedback/statistics
```

## Error Responses

### 400 Bad Request
```json
{
  "error": "Invalid request parameters"
}
```

### 404 Not Found
```json
{
  "error": "Resource not found"
}
```

### 500 Internal Server Error
```json
{
  "error": "Internal server error"
}
```

## Rate Limiting

Default: 60 requests per minute per IP

## Pagination

All list endpoints support pagination:
- `page`: Page number (default: 1)
- `per_page`: Items per page (default: 20, max: 100)

Response includes:
```json
{
  "items": [...],
  "total": 150,
  "page": 1,
  "per_page": 20,
  "pages": 8
}
```

## Filtering

Supported filters vary by endpoint. Common filters:
- `field_id`: Filter by field
- `status`: Filter by status (active, acknowledged, resolved)
- `severity`: Filter by severity (low, moderate, high, critical)
- `date_from`: Start date (ISO 8601)
- `date_to`: End date (ISO 8601)

## WebSocket Support

Real-time updates (if implemented):
```javascript
const ws = new WebSocket('ws://localhost:5000/ws');
ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  console.log('New alert:', data);
};
```

## Examples

### Python
```python
import requests

# Upload image
with open('field.jpg', 'rb') as f:
    response = requests.post(
        'http://localhost:5000/api/v1/upload',
        files={'file': f},
        data={'field_id': 1}
    )
print(response.json())
```

### JavaScript
```javascript
// Fetch fields
fetch('http://localhost:5000/api/v1/fields')
  .then(res => res.json())
  .then(data => console.log(data));

// Upload image
const formData = new FormData();
formData.append('file', fileInput.files[0]);
formData.append('field_id', 1);

fetch('http://localhost:5000/api/v1/upload', {
  method: 'POST',
  body: formData
})
  .then(res => res.json())
  .then(data => console.log(data));
```

### cURL
```bash
# Get metrics
curl http://localhost:5000/api/v1/metrics

# Upload image
curl -X POST http://localhost:5000/api/v1/upload \
  -F "file=@field.jpg" \
  -F "field_id=1"

# Create field
curl -X POST http://localhost:5000/api/v1/fields \
  -H "Content-Type: application/json" \
  -d '{"name":"Test Field","area_hectares":10}'
```
