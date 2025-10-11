"""
Model Retrainer
Automated model retraining with logged feedback data
"""

from pathlib import Path
from typing import Optional
from datetime import datetime
from loguru import logger

from config import Config
from data_logging.data_logger import DataLogger
from models import train_pest_detector, train_crop_classifier


class ModelRetrainer:
    """
    Automated model retraining pipeline
    """
    
    def __init__(self):
        self.config = Config()
        self.data_logger = DataLogger()
    
    def retrain_pest_detector(
        self,
        min_samples: int = 100,
        epochs: int = 50,
        output_dir: Optional[Path] = None
    ) -> str:
        """
        Retrain pest detection model with feedback data
        
        Args:
            min_samples: Minimum number of samples required
            epochs: Number of training epochs
            output_dir: Directory to save model
        
        Returns:
            Path to trained model
        """
        logger.info("Starting pest detector retraining...")
        
        # Get training data
        training_data = self.data_logger.get_training_data(
            data_type='pest_detection',
            with_feedback=True
        )
        
        if len(training_data) < min_samples:
            logger.warning(f"Insufficient training data: {len(training_data)} < {min_samples}")
            return ""
        
        logger.info(f"Retraining with {len(training_data)} samples")
        
        # Export dataset
        dataset_dir = self.config.DATA_DIR / 'retraining' / 'pest_detection'
        self.data_logger.export_training_dataset(dataset_dir, format='yolo')
        
        # Create data.yaml
        data_yaml = dataset_dir / 'data.yaml'
        with open(data_yaml, 'w') as f:
            f.write(f"""
train: {dataset_dir}/images
val: {dataset_dir}/images
nc: 10
names: ['aphid', 'beetle', 'caterpillar', 'leafhopper', 'mite', 'thrips', 'whitefly', 'disease', 'other', 'healthy']
""")
        
        # Train model
        output_dir = output_dir or self.config.MODELS_DIR / 'retrained'
        output_dir.mkdir(parents=True, exist_ok=True)
        
        model_path = train_pest_detector(
            data_yaml=str(data_yaml),
            output_dir=str(output_dir),
            epochs=epochs,
            img_size=640,
            batch_size=16
        )
        
        logger.info(f"Pest detector retrained: {model_path}")
        
        # Log retraining metadata
        self._log_retraining_metadata('pest_detector', model_path, len(training_data))
        
        return model_path
    
    def retrain_crop_classifier(
        self,
        min_samples: int = 100,
        epochs: int = 30,
        output_dir: Optional[Path] = None
    ) -> str:
        """
        Retrain crop classifier with feedback data
        
        Args:
            min_samples: Minimum number of samples required
            epochs: Number of training epochs
            output_dir: Directory to save model
        
        Returns:
            Path to trained model
        """
        logger.info("Starting crop classifier retraining...")
        
        # Get training data
        training_data = self.data_logger.get_training_data(
            data_type='crop_classification',
            with_feedback=True
        )
        
        if len(training_data) < min_samples:
            logger.warning(f"Insufficient training data: {len(training_data)} < {min_samples}")
            return ""
        
        logger.info(f"Retraining with {len(training_data)} samples")
        
        # Organize data by class
        dataset_dir = self.config.DATA_DIR / 'retraining' / 'crop_classification'
        train_dir = dataset_dir / 'train'
        val_dir = dataset_dir / 'val'
        
        # Split and organize images
        # (Implementation would organize images into class folders)
        
        # Train model
        output_dir = output_dir or self.config.MODELS_DIR / 'retrained'
        output_dir.mkdir(parents=True, exist_ok=True)
        
        model_path = train_crop_classifier(
            train_dir=str(train_dir),
            val_dir=str(val_dir),
            output_dir=str(output_dir),
            epochs=epochs,
            batch_size=32
        )
        
        logger.info(f"Crop classifier retrained: {model_path}")
        
        # Log retraining metadata
        self._log_retraining_metadata('crop_classifier', model_path, len(training_data))
        
        return model_path
    
    def schedule_retraining(
        self,
        interval_days: Optional[int] = None
    ):
        """
        Schedule periodic model retraining
        
        Args:
            interval_days: Retraining interval in days
        """
        import schedule
        import time
        
        interval_days = interval_days or self.config.MODEL_RETRAIN_INTERVAL_DAYS
        
        def retrain_job():
            logger.info("Running scheduled retraining...")
            self.retrain_pest_detector()
            self.retrain_crop_classifier()
        
        # Schedule
        schedule.every(interval_days).days.do(retrain_job)
        
        logger.info(f"Scheduled retraining every {interval_days} days")
        
        while True:
            schedule.run_pending()
            time.sleep(3600)  # Check every hour
    
    def _log_retraining_metadata(
        self,
        model_type: str,
        model_path: str,
        num_samples: int
    ):
        """Log retraining metadata"""
        metadata = {
            'model_type': model_type,
            'model_path': model_path,
            'num_samples': num_samples,
            'timestamp': datetime.now().isoformat()
        }
        
        metadata_dir = self.config.DATA_DIR / 'retraining' / 'metadata'
        metadata_dir.mkdir(parents=True, exist_ok=True)
        
        metadata_file = metadata_dir / f"{model_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        import json
        with open(metadata_file, 'w') as f:
            json.dump(metadata, f, indent=2)
        
        logger.info(f"Logged retraining metadata: {metadata_file}")


def main():
    """Example usage"""
    retrainer = ModelRetrainer()
    
    # Example: Retrain models
    # pest_model = retrainer.retrain_pest_detector(min_samples=50)
    # crop_model = retrainer.retrain_crop_classifier(min_samples=50)
    
    print("Model retrainer initialized")


if __name__ == '__main__':
    main()
