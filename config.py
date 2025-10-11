"""
Central configuration management for Smart Crop Detection Framework
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Base directory
BASE_DIR = Path(__file__).parent.absolute()

class Config:
    """Base configuration"""
    
    # Application
    APP_ENV = os.getenv('APP_ENV', 'development')
    DEBUG = os.getenv('DEBUG', 'False').lower() == 'true'
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    API_VERSION = os.getenv('API_VERSION', 'v1')
    
    # Server
    BACKEND_HOST = os.getenv('BACKEND_HOST', '0.0.0.0')
    BACKEND_PORT = int(os.getenv('BACKEND_PORT', 5000))
    FRONTEND_URL = os.getenv('FRONTEND_URL', 'http://localhost:3000')
    
    # Database
    DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///crop_detection.db')
    SQLALCHEMY_DATABASE_URI = DATABASE_URL
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_size': int(os.getenv('DATABASE_POOL_SIZE', 10)),
        'max_overflow': int(os.getenv('DATABASE_MAX_OVERFLOW', 20)),
        'pool_pre_ping': True,
    }
    
    # Redis & Celery
    REDIS_URL = os.getenv('REDIS_URL', 'redis://localhost:6379/0')
    CELERY_BROKER_URL = os.getenv('CELERY_BROKER_URL', REDIS_URL)
    CELERY_RESULT_BACKEND = os.getenv('CELERY_RESULT_BACKEND', REDIS_URL)
    
    # AWS S3
    AWS_ACCESS_KEY_ID = os.getenv('AWS_ACCESS_KEY_ID')
    AWS_SECRET_ACCESS_KEY = os.getenv('AWS_SECRET_ACCESS_KEY')
    AWS_REGION = os.getenv('AWS_REGION', 'us-east-1')
    S3_BUCKET = os.getenv('S3_BUCKET', 'crop-detection-data')
    S3_RAW_IMAGES_PREFIX = os.getenv('S3_RAW_IMAGES_PREFIX', 'raw_images/')
    S3_PROCESSED_PREFIX = os.getenv('S3_PROCESSED_PREFIX', 'processed/')
    S3_MODELS_PREFIX = os.getenv('S3_MODELS_PREFIX', 'models/')
    
    # Google Cloud
    GCS_PROJECT_ID = os.getenv('GCS_PROJECT_ID')
    GCS_BUCKET = os.getenv('GCS_BUCKET', 'crop-detection-gcs')
    GOOGLE_APPLICATION_CREDENTIALS = os.getenv('GOOGLE_APPLICATION_CREDENTIALS')
    
    # Sentinel Hub
    SENTINEL_HUB_CLIENT_ID = os.getenv('SENTINEL_HUB_CLIENT_ID')
    SENTINEL_HUB_CLIENT_SECRET = os.getenv('SENTINEL_HUB_CLIENT_SECRET')
    SENTINEL_HUB_INSTANCE_ID = os.getenv('SENTINEL_HUB_INSTANCE_ID')
    
    # Earth Engine
    EARTH_ENGINE_SERVICE_ACCOUNT = os.getenv('EARTH_ENGINE_SERVICE_ACCOUNT')
    EARTH_ENGINE_PRIVATE_KEY = os.getenv('EARTH_ENGINE_PRIVATE_KEY')
    
    # Twilio
    TWILIO_ACCOUNT_SID = os.getenv('TWILIO_ACCOUNT_SID')
    TWILIO_AUTH_TOKEN = os.getenv('TWILIO_AUTH_TOKEN')
    TWILIO_PHONE_NUMBER = os.getenv('TWILIO_PHONE_NUMBER')
    
    # Email
    SMTP_HOST = os.getenv('SMTP_HOST', 'smtp.gmail.com')
    SMTP_PORT = int(os.getenv('SMTP_PORT', 587))
    SMTP_USE_TLS = os.getenv('SMTP_USE_TLS', 'True').lower() == 'true'
    SMTP_USER = os.getenv('SMTP_USER')
    SMTP_PASSWORD = os.getenv('SMTP_PASSWORD')
    ALERT_EMAIL_FROM = os.getenv('ALERT_EMAIL_FROM', 'alerts@crop-detection.ai')
    
    # Telegram
    TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
    TELEGRAM_CHAT_ID = os.getenv('TELEGRAM_CHAT_ID')
    
    # Model Paths
    MODELS_DIR = BASE_DIR / 'models' / 'weights'
    YOLO_MODEL_PATH = os.getenv('YOLO_MODEL_PATH', str(MODELS_DIR / 'yolov8_pest_detection.pt'))
    MOBILENET_MODEL_PATH = os.getenv('MOBILENET_MODEL_PATH', str(MODELS_DIR / 'mobilenetv3_crop_classifier.pt'))
    
    # Model Configuration
    PEST_CONFIDENCE_THRESHOLD = float(os.getenv('PEST_CONFIDENCE_THRESHOLD', 0.8))
    CROP_CONFIDENCE_THRESHOLD = float(os.getenv('CROP_CONFIDENCE_THRESHOLD', 0.7))
    BATCH_SIZE = int(os.getenv('BATCH_SIZE', 16))
    IMAGE_SIZE = int(os.getenv('IMAGE_SIZE', 640))
    TILE_SIZE = int(os.getenv('TILE_SIZE', 512))
    TILE_OVERLAP = float(os.getenv('TILE_OVERLAP', 0.1))
    
    # NDVI Thresholds
    NDVI_HEALTHY_MIN = float(os.getenv('NDVI_HEALTHY_MIN', 0.6))
    NDVI_MODERATE_MIN = float(os.getenv('NDVI_MODERATE_MIN', 0.3))
    NDVI_ALERT_THRESHOLD = float(os.getenv('NDVI_ALERT_THRESHOLD', 0.3))
    
    # MLflow
    MLFLOW_TRACKING_URI = os.getenv('MLFLOW_TRACKING_URI', 'http://localhost:5001')
    MLFLOW_EXPERIMENT_NAME = os.getenv('MLFLOW_EXPERIMENT_NAME', 'crop-detection')
    
    # Weights & Biases
    WANDB_API_KEY = os.getenv('WANDB_API_KEY')
    WANDB_PROJECT = os.getenv('WANDB_PROJECT', 'smart-crop-detection')
    WANDB_ENTITY = os.getenv('WANDB_ENTITY')
    
    # Processing
    MAX_WORKERS = int(os.getenv('MAX_WORKERS', 4))
    ENABLE_GPU = os.getenv('ENABLE_GPU', 'True').lower() == 'true'
    GPU_DEVICE_ID = int(os.getenv('GPU_DEVICE_ID', 0))
    EDGE_DEVICE = os.getenv('EDGE_DEVICE', 'False').lower() == 'true'
    TENSORRT_OPTIMIZATION = os.getenv('TENSORRT_OPTIMIZATION', 'False').lower() == 'true'
    
    # Scheduling
    AUTO_PROCESS_ENABLED = os.getenv('AUTO_PROCESS_ENABLED', 'True').lower() == 'true'
    PROCESS_SCHEDULE_CRON = os.getenv('PROCESS_SCHEDULE_CRON', '0 2 * * 1')
    SATELLITE_DOWNLOAD_INTERVAL_DAYS = int(os.getenv('SATELLITE_DOWNLOAD_INTERVAL_DAYS', 7))
    MODEL_RETRAIN_INTERVAL_DAYS = int(os.getenv('MODEL_RETRAIN_INTERVAL_DAYS', 90))
    
    # Monitoring
    PROMETHEUS_PORT = int(os.getenv('PROMETHEUS_PORT', 9090))
    ENABLE_METRICS = os.getenv('ENABLE_METRICS', 'True').lower() == 'true'
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    LOG_FILE = os.getenv('LOG_FILE', 'logs/app.log')
    
    # Feature Flags
    ENABLE_MULTISPECTRAL = os.getenv('ENABLE_MULTISPECTRAL', 'True').lower() == 'true'
    ENABLE_WEATHER_INTEGRATION = os.getenv('ENABLE_WEATHER_INTEGRATION', 'True').lower() == 'true'
    ENABLE_SOIL_ANALYSIS = os.getenv('ENABLE_SOIL_ANALYSIS', 'False').lower() == 'true'
    ENABLE_YIELD_PREDICTION = os.getenv('ENABLE_YIELD_PREDICTION', 'True').lower() == 'true'
    
    # Security
    JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY', SECRET_KEY)
    JWT_ACCESS_TOKEN_EXPIRES = int(os.getenv('JWT_ACCESS_TOKEN_EXPIRES', 3600))
    CORS_ORIGINS = os.getenv('CORS_ORIGINS', 'http://localhost:3000').split(',')
    RATE_LIMIT_PER_MINUTE = int(os.getenv('RATE_LIMIT_PER_MINUTE', 60))
    
    # UAV/Drone
    UAV_FLIGHT_ALTITUDE = int(os.getenv('UAV_FLIGHT_ALTITUDE', 100))
    UAV_IMAGE_OVERLAP = float(os.getenv('UAV_IMAGE_OVERLAP', 0.75))
    UAV_CAMERA_TYPE = os.getenv('UAV_CAMERA_TYPE', 'RGB')
    UAV_MULTISPECTRAL_ENABLED = os.getenv('UAV_MULTISPECTRAL_ENABLED', 'False').lower() == 'true'
    
    # Directories
    DATA_DIR = BASE_DIR / 'data'
    RAW_IMAGES_DIR = DATA_DIR / 'raw_images'
    PROCESSED_IMAGES_DIR = DATA_DIR / 'processed'
    RESULTS_DIR = DATA_DIR / 'results'
    LOGS_DIR = BASE_DIR / 'logs'
    
    @classmethod
    def init_directories(cls):
        """Create necessary directories if they don't exist"""
        for directory in [cls.DATA_DIR, cls.RAW_IMAGES_DIR, cls.PROCESSED_IMAGES_DIR, 
                         cls.RESULTS_DIR, cls.LOGS_DIR, cls.MODELS_DIR]:
            directory.mkdir(parents=True, exist_ok=True)


class DevelopmentConfig(Config):
    """Development configuration"""
    DEBUG = True
    TESTING = False


class ProductionConfig(Config):
    """Production configuration"""
    DEBUG = False
    TESTING = False


class TestingConfig(Config):
    """Testing configuration"""
    DEBUG = True
    TESTING = True
    DATABASE_URL = 'sqlite:///:memory:'


# Configuration dictionary
config_by_name = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}


def get_config(env=None):
    """Get configuration based on environment"""
    if env is None:
        env = os.getenv('APP_ENV', 'development')
    return config_by_name.get(env, DevelopmentConfig)
