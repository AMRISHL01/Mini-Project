#!/bin/bash
# Complete setup script for Smart Crop Detection Framework

set -e

echo "======================================"
echo "Smart Crop Detection Framework Setup"
echo "======================================"
echo ""

# Check Python version
echo "Checking Python version..."
python_version=$(python3 --version 2>&1 | awk '{print $2}')
required_version="3.9"

if [ "$(printf '%s\n' "$required_version" "$python_version" | sort -V | head -n1)" != "$required_version" ]; then
    echo "Error: Python 3.9+ required (found $python_version)"
    exit 1
fi
echo "✓ Python $python_version"

# Create virtual environment
echo ""
echo "Creating virtual environment..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo "✓ Virtual environment created"
else
    echo "✓ Virtual environment already exists"
fi

# Activate virtual environment
echo ""
echo "Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo ""
echo "Upgrading pip..."
pip install --upgrade pip > /dev/null 2>&1
echo "✓ pip upgraded"

# Install dependencies
echo ""
echo "Installing Python dependencies..."
echo "(This may take several minutes...)"
pip install -r requirements.txt > /dev/null 2>&1
echo "✓ Dependencies installed"

# Create directories
echo ""
echo "Creating directories..."
mkdir -p data/raw_images
mkdir -p data/processed
mkdir -p data/results
mkdir -p logs
mkdir -p models/weights
echo "✓ Directories created"

# Copy environment file
echo ""
echo "Setting up environment configuration..."
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo "✓ .env file created (please edit with your configuration)"
else
    echo "✓ .env file already exists"
fi

# Download models
echo ""
echo "Downloading pretrained models..."
bash scripts/download_models.sh

# Initialize database
echo ""
echo "Initializing database..."
python scripts/init_db.py

echo ""
echo "======================================"
echo "Setup Complete!"
echo "======================================"
echo ""
echo "Next steps:"
echo "1. Edit .env file with your API keys and configuration"
echo "2. Start the backend: python backend/app.py"
echo "3. (Optional) Start frontend: cd frontend && npm install && npm start"
echo ""
echo "For Docker deployment:"
echo "  docker-compose up -d"
echo ""
echo "For more information, see README.md and INSTALL.md"
