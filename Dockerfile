# Multi-stage Dockerfile for Smart Crop Detection Framework

FROM python:3.9-slim as base

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    libgdal-dev \
    gdal-bin \
    libgeos-dev \
    libproj-dev \
    libspatialindex-dev \
    build-essential \
    libopencv-dev \
    python3-opencv \
    git \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    GDAL_CONFIG=/usr/bin/gdal-config

# Copy requirements
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create necessary directories
RUN mkdir -p data/raw_images data/processed data/results logs models/weights

# Expose port
EXPOSE 5000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:5000/health || exit 1

# Run application
CMD ["python", "backend/app.py"]


# Production stage with gunicorn
FROM base as production

RUN pip install --no-cache-dir gunicorn

CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "4", "--timeout", "300", "backend.app:create_app()"]


# Development stage
FROM base as development

RUN pip install --no-cache-dir \
    pytest \
    pytest-cov \
    black \
    flake8 \
    ipython

CMD ["python", "backend/app.py"]


# Edge deployment stage (optimized for NVIDIA Jetson)
FROM nvcr.io/nvidia/l4t-pytorch:r32.7.1-pth1.10-py3 as edge

WORKDIR /app

# Install dependencies
RUN apt-get update && apt-get install -y \
    python3-pip \
    libopencv-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

# Install lightweight dependencies for edge
RUN pip3 install --no-cache-dir \
    flask \
    flask-cors \
    opencv-python-headless \
    numpy \
    pillow \
    loguru

COPY . .

# Optimize for edge
ENV EDGE_DEVICE=True \
    TENSORRT_OPTIMIZATION=True

CMD ["python3", "backend/app.py"]
