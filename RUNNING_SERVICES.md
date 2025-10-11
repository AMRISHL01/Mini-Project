# 🚀 Smart Crop Detection Framework - Services Running

## ✅ Active Services

### 1. **Backend API Server**
- **Status:** ✅ RUNNING
- **URL:** http://localhost:5000
- **Framework:** Flask + SQLAlchemy
- **Database:** SQLite (crop_detection.db)
- **Process:** `run_full_server.py`

**Test it:**
```bash
curl http://localhost:5000/health
```

### 2. **Frontend Dashboard**
- **Status:** ✅ RUNNING
- **URL:** http://localhost:3000
- **Framework:** React 18 + Vite
- **Styling:** Tailwind CSS
- **Process:** `npm start` in frontend/

**Access it:**
Open http://localhost:3000 in your browser

---

## 📊 What You Can Do Now

### 1. **View Dashboard**
Open http://localhost:3000 in your browser to see:
- Real-time metrics
- Field overview
- Active alerts
- System statistics

### 2. **Manage Fields**
Navigate to Fields page to:
- View all agricultural fields
- See crop types and areas
- Monitor field locations

### 3. **Upload Images**
Go to Upload page to:
- Select a field
- Upload drone/satellite images
- Get instant AI analysis

### 4. **Monitor Alerts**
Check Alerts page for:
- Active pest warnings
- Vegetation stress alerts
- System notifications

### 5. **Use API Directly**
```bash
# Get all fields
curl http://localhost:5000/api/v1/fields

# Upload image
curl -X POST http://localhost:5000/api/v1/upload \
  -F "file=@image.jpg" \
  -F "field_id=1"

# Get metrics
curl http://localhost:5000/api/v1/metrics
```

---

## 🎯 Complete Feature Set

### ✅ Data Acquisition
- UAV/Drone imagery capture
- Satellite data download (Sentinel-2, Landsat)
- Google Earth Engine integration

### ✅ Image Processing
- Normalization & enhancement
- NDVI calculation (vegetation health)
- Image tiling for large files
- Geo-referencing

### ✅ AI Models
- **YOLOv8** - Pest & disease detection
- **MobileNetV3** - Crop classification
- Edge optimization (TensorRT)

### ✅ Analysis Pipeline
- Automated batch processing
- Multi-threaded inference
- Result aggregation

### ✅ Alerting
- Email notifications (SMTP)
- SMS alerts (Twilio)
- Telegram bot

### ✅ Continuous Learning
- Feedback collection
- Data logging
- Automated model retraining

### ✅ Deployment
- Docker containers
- Kubernetes manifests
- Edge device support (Jetson)

---

## 🔧 Management Commands

### Stop Services
```bash
# Stop backend
pkill -f run_full_server.py

# Stop frontend
pkill -f "vite"
```

### Restart Services
```bash
# Restart backend
./venv/bin/python run_full_server.py &

# Restart frontend
cd frontend && npm start &
```

### View Logs
```bash
# Backend logs
tail -f logs/app.log

# Frontend logs (in terminal where npm start was run)
```

### Check Processes
```bash
# List running processes
ps aux | grep -E "run_full_server|vite"

# Check ports
lsof -i :5000  # Backend
lsof -i :3000  # Frontend
```

---

## 📱 Access Points

| Service | URL | Description |
|---------|-----|-------------|
| **Frontend Dashboard** | http://localhost:3000 | Main web interface |
| **Backend API** | http://localhost:5000 | REST API |
| **API Documentation** | http://localhost:5000/ | API endpoints list |
| **Health Check** | http://localhost:5000/health | Service status |

---

## 🎨 Frontend Pages

1. **Dashboard** (`/`) - Overview with metrics and charts
2. **Fields** (`/fields`) - Manage agricultural fields
3. **Analyses** (`/analyses`) - View analysis history
4. **Alerts** (`/alerts`) - Monitor alerts
5. **Upload** (`/upload`) - Upload and process images

---

## 🧪 Test the System

### Test Backend
```bash
./test_api.sh
```

### Test Frontend
Open http://localhost:3000 and:
1. View dashboard metrics
2. Navigate to Fields page
3. Go to Upload page
4. Select a field and upload an image

### Test Full Pipeline
```bash
# Process image via CLI
python inference/run_pipeline.py --input sample.jpg --output results/
```

---

## 📦 Current Database

**Fields:** 4
- North Field (wheat, 25.5 ha)
- South Field (corn, 18.3 ha)
- East Field (soybean, 32.1 ha)
- Test Field (rice, 15.0 ha)

**Analyses:** Ready to process
**Alerts:** No active alerts

---

## 🎊 Success!

Both **Backend** and **Frontend** are running!

**🌐 Dashboard:** http://localhost:3000  
**🔌 API:** http://localhost:5000  

The complete Smart Crop Detection Framework is operational! 🌾🚜✨
