#!/bin/bash
# Download pretrained models

set -e

echo "Downloading pretrained models..."

# Create models directory
mkdir -p models/weights

cd models/weights

# Download YOLOv8 models
echo "Downloading YOLOv8 models..."
wget -q --show-progress https://github.com/ultralytics/assets/releases/download/v0.0.0/yolov8n.pt
wget -q --show-progress https://github.com/ultralytics/assets/releases/download/v0.0.0/yolov8s.pt
wget -q --show-progress https://github.com/ultralytics/assets/releases/download/v0.0.0/yolov8m.pt

echo "✓ YOLOv8 models downloaded"

# MobileNetV3 will be downloaded automatically via timm
echo "✓ MobileNetV3 will be downloaded on first use"

echo ""
echo "All models downloaded successfully!"
echo "Models location: $(pwd)"
