# Quick Start Guide

Get started with Smart Crop Detection Framework in 5 minutes!

## Option 1: Docker (Recommended)

```bash
# 1. Clone repository
git clone https://github.com/yourusername/smart-crop-detection.git
cd smart-crop-detection

# 2. Configure environment
cp .env.example .env
# Edit .env with your settings (optional for testing)

# 3. Start all services
docker-compose up -d

# 4. Check status
docker-compose ps

# 5. Access services
# - Backend API: http://localhost:5000
# - Frontend: http://localhost:3000
# - MLflow: http://localhost:5001
```

## Option 2: Local Installation

```bash
# 1. Run setup script
bash scripts/setup.sh

# 2. Activate virtual environment
source venv/bin/activate

# 3. Start backend
python backend/app.py

# 4. Test API
curl http://localhost:5000/health
```

## Process Your First Image

### Using Command Line

```bash
# Single image
python inference/run_pipeline.py \
  --input data/raw_images/field.jpg \
  --output results/

# Batch processing
python inference/run_pipeline.py \
  --input data/raw_images/ \
  --output results/ \
  --batch
```

### Using API

```bash
# Upload and analyze image
curl -X POST http://localhost:5000/api/v1/upload \
  -F "file=@field.jpg" \
  -F "field_id=1"
```

### Using Python

```python
from inference import InferencePipeline

# Initialize pipeline
pipeline = InferencePipeline()

# Process image
results = pipeline.process_image('field.jpg')

print(f"Pests detected: {results['pest_detection']['total_detections']}")
print(f"Dominant crop: {results['crop_classification']['dominant_crop']}")
print(f"NDVI mean: {results['ndvi_analysis']['ndvi_mean']}")
```

## View Results

### Dashboard
Open http://localhost:3000 in your browser to view:
- Field maps with pest locations
- Crop distribution charts
- NDVI health indicators
- Active alerts

### API Endpoints

```bash
# Get all fields
curl http://localhost:5000/api/v1/fields

# Get field analyses
curl http://localhost:5000/api/v1/fields/1/analyses

# Get active alerts
curl http://localhost:5000/api/v1/alerts/active

# Get metrics
curl http://localhost:5000/api/v1/metrics
```

## Example Workflow

### 1. Create a Field

```bash
curl -X POST http://localhost:5000/api/v1/fields \
  -H "Content-Type: application/json" \
  -d '{
    "name": "North Field",
    "location": {"lat": 37.7749, "lon": -122.4194},
    "area_hectares": 25.5,
    "crop_type": "wheat"
  }'
```

### 2. Upload Image

```bash
curl -X POST http://localhost:5000/api/v1/upload \
  -F "file=@field_image.jpg" \
  -F "field_id=1"
```

### 3. Check Results

```bash
# Get latest analysis
curl http://localhost:5000/api/v1/fields/1/analyses?page=1&per_page=1

# Check for alerts
curl http://localhost:5000/api/v1/alerts/active
```

## Configure Alerts

Edit `.env` file:

```env
# Email alerts
SMTP_USER=your_email@gmail.com
SMTP_PASSWORD=your_app_password

# SMS alerts (Twilio)
TWILIO_ACCOUNT_SID=your_sid
TWILIO_AUTH_TOKEN=your_token
TWILIO_PHONE_NUMBER=+1234567890

# Telegram alerts
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_CHAT_ID=your_chat_id
```

## Satellite Imagery

Configure Sentinel Hub access:

```env
SENTINEL_HUB_CLIENT_ID=your_client_id
SENTINEL_HUB_CLIENT_SECRET=your_secret
```

Download satellite imagery:

```python
from data_acquisition import SentinelDownloader

downloader = SentinelDownloader()
downloader.download_area(
    bbox=[-122.5, 37.7, -122.3, 37.9],
    date_range=('2025-09-01', '2025-10-01')
)
```

## Train Custom Models

### Pest Detection

```python
from models import train_pest_detector

model_path = train_pest_detector(
    data_yaml='datasets/pests/data.yaml',
    epochs=100,
    img_size=640
)
```

### Crop Classification

```python
from models import train_crop_classifier

model_path = train_crop_classifier(
    train_dir='datasets/crops/train',
    val_dir='datasets/crops/val',
    epochs=50
)
```

## Troubleshooting

### Services not starting?
```bash
docker-compose logs backend
```

### Port already in use?
```bash
# Change ports in docker-compose.yml or .env
```

### Models not found?
```bash
bash scripts/download_models.sh
```

## Next Steps

1. ✅ **Read full documentation**: [README.md](README.md)
2. ✅ **Installation guide**: [INSTALL.md](INSTALL.md)
3. ✅ **API documentation**: Check `/api/v1/` endpoints
4. ✅ **Train custom models**: Use your own data
5. ✅ **Deploy to production**: See Kubernetes configs

## Support

- 📧 Email: support@crop-detection.ai
- 💬 Discord: [Join our community]
- 📖 Docs: [Full documentation]
- 🐛 Issues: [GitHub Issues]

Happy farming! 🌾🚜
