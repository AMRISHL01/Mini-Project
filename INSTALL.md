# Installation Guide

## Prerequisites

- Python 3.9 or higher
- Node.js 16+ (for frontend)
- Docker and Docker Compose (optional, for containerized deployment)
- NVIDIA GPU with CUDA support (optional, for faster inference)
- PostgreSQL 13+ (or use Docker)

## Local Installation

### 1. Clone Repository

```bash
git clone https://github.com/yourusername/smart-crop-detection.git
cd smart-crop-detection
```

### 2. Create Virtual Environment

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install Python Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

**Note**: If you encounter issues with GDAL installation:

```bash
# Ubuntu/Debian
sudo apt-get install gdal-bin libgdal-dev

# macOS
brew install gdal

# Then install Python GDAL
pip install GDAL==$(gdal-config --version)
```

### 4. Configure Environment

```bash
cp .env.example .env
```

Edit `.env` with your configuration:

```env
# Database
DATABASE_URL=postgresql://user:password@localhost:5432/crop_detection

# AWS S3 (optional)
AWS_ACCESS_KEY_ID=your_key
AWS_SECRET_ACCESS_KEY=your_secret

# Sentinel Hub (for satellite imagery)
SENTINEL_HUB_CLIENT_ID=your_client_id
SENTINEL_HUB_CLIENT_SECRET=your_secret

# Twilio (for SMS alerts)
TWILIO_ACCOUNT_SID=your_sid
TWILIO_AUTH_TOKEN=your_token

# Email (SMTP)
SMTP_USER=your_email@gmail.com
SMTP_PASSWORD=your_app_password
```

### 5. Initialize Database

```bash
python -c "from backend.database import db, init_db; from backend.app import app; app.app_context().push(); init_db()"
```

Or use the provided script:

```bash
python scripts/init_db.py
```

### 6. Download Pretrained Models

```bash
# YOLOv8 for pest detection
mkdir -p models/weights
cd models/weights
wget https://github.com/ultralytics/assets/releases/download/v0.0.0/yolov8n.pt

# MobileNetV3 will be downloaded automatically on first use
```

### 7. Run Backend

```bash
python backend/app.py
```

Backend will be available at `http://localhost:5000`

### 8. Install Frontend Dependencies (Optional)

```bash
cd frontend
npm install
npm start
```

Frontend will be available at `http://localhost:3000`

## Docker Installation

### Quick Start with Docker Compose

```bash
# Copy environment file
cp .env.example .env

# Edit .env with your configuration
nano .env

# Start all services
docker-compose up -d

# Check status
docker-compose ps

# View logs
docker-compose logs -f backend
```

Services will be available at:
- Backend API: `http://localhost:5000`
- Frontend: `http://localhost:3000`
- MLflow: `http://localhost:5001`
- Prometheus: `http://localhost:9090`
- Grafana: `http://localhost:3001`

### Build Custom Image

```bash
docker build -t crop-detection:latest .
docker run -p 5000:5000 crop-detection:latest
```

## Kubernetes Deployment

### Prerequisites

- Kubernetes cluster (v1.20+)
- kubectl configured
- Helm 3+ (optional)

### Deploy to Kubernetes

```bash
# Create namespace
kubectl create namespace crop-detection

# Apply configurations
kubectl apply -f deployment/k8s/configmap.yaml -n crop-detection
kubectl apply -f deployment/k8s/secrets.yaml -n crop-detection
kubectl apply -f deployment/k8s/pvc.yaml -n crop-detection
kubectl apply -f deployment/k8s/deployment.yaml -n crop-detection

# Check deployment
kubectl get pods -n crop-detection
kubectl get services -n crop-detection
```

### Access Services

```bash
# Get external IP
kubectl get service crop-detection-backend -n crop-detection

# Port forward for local access
kubectl port-forward service/crop-detection-backend 5000:80 -n crop-detection
```

## Edge Deployment (NVIDIA Jetson)

### 1. Prepare Jetson Device

```bash
# Install JetPack SDK (includes CUDA, cuDNN, TensorRT)
# Follow NVIDIA's official guide

# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
```

### 2. Optimize Models for Edge

```bash
python deployment/optimize_models.py --platform jetson --precision fp16
```

### 3. Deploy to Jetson

```bash
# Build edge image
docker build -t crop-detection:edge --target edge .

# Run on Jetson
docker run --runtime nvidia --gpus all \
  -p 5000:5000 \
  -v $(pwd)/data:/app/data \
  -v $(pwd)/models:/app/models \
  crop-detection:edge
```

## Verification

### Test Backend API

```bash
curl http://localhost:5000/health
```

Expected response:
```json
{
  "status": "healthy",
  "database": "connected"
}
```

### Test Inference Pipeline

```bash
python inference/run_pipeline.py --input data/test_images/sample.jpg --output results/
```

### Run Tests

```bash
pytest tests/ -v --cov=.
```

## Troubleshooting

### GDAL Installation Issues

```bash
# Check GDAL version
gdal-config --version

# Install matching Python GDAL
pip install GDAL==$(gdal-config --version)
```

### CUDA/GPU Issues

```bash
# Check CUDA availability
python -c "import torch; print(torch.cuda.is_available())"

# Check GPU
nvidia-smi
```

### Database Connection Issues

```bash
# Check PostgreSQL status
sudo systemctl status postgresql

# Test connection
psql -h localhost -U postgres -d crop_detection
```

### Port Already in Use

```bash
# Find process using port 5000
lsof -i :5000

# Kill process
kill -9 <PID>
```

## Next Steps

1. Configure your field data in the database
2. Upload test images via the API or dashboard
3. Set up alerting with your Twilio/SMTP credentials
4. Configure satellite imagery access (Sentinel Hub)
5. Train custom models with your data

For detailed usage instructions, see [README.md](README.md)
