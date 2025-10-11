"""
Data Logger
Stores raw images, predictions, and metadata for model improvement
"""

import json
import shutil
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime
from loguru import logger

try:
    import boto3
    S3_AVAILABLE = True
except ImportError:
    S3_AVAILABLE = False
    logger.warning("boto3 not installed. S3 storage unavailable.")

from config import Config


class DataLogger:
    """
    Log data for continuous model improvement
    """
    
    def __init__(self):
        self.config = Config()
        
        # Initialize S3 client if available
        self.s3_client = None
        if S3_AVAILABLE and self.config.AWS_ACCESS_KEY_ID:
            self.s3_client = boto3.client(
                's3',
                aws_access_key_id=self.config.AWS_ACCESS_KEY_ID,
                aws_secret_access_key=self.config.AWS_SECRET_ACCESS_KEY,
                region_name=self.config.AWS_REGION
            )
            logger.info("S3 client initialized")
    
    def log_inference_data(
        self,
        image_path: Path,
        predictions: Dict,
        metadata: Dict,
        upload_to_cloud: bool = True
    ) -> str:
        """
        Log inference data for future training
        
        Args:
            image_path: Path to input image
            predictions: Model predictions
            metadata: Additional metadata
            upload_to_cloud: Whether to upload to cloud storage
        
        Returns:
            Log ID
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_id = f"log_{timestamp}"
        
        # Create log directory
        log_dir = self.config.DATA_DIR / 'logs' / log_id
        log_dir.mkdir(parents=True, exist_ok=True)
        
        # Copy image
        image_dest = log_dir / image_path.name
        shutil.copy(image_path, image_dest)
        
        # Save predictions
        predictions_file = log_dir / 'predictions.json'
        with open(predictions_file, 'w') as f:
            json.dump(predictions, f, indent=2)
        
        # Save metadata
        metadata['log_id'] = log_id
        metadata['timestamp'] = timestamp
        metadata['image_path'] = str(image_path)
        
        metadata_file = log_dir / 'metadata.json'
        with open(metadata_file, 'w') as f:
            json.dump(metadata, f, indent=2)
        
        logger.info(f"Logged inference data: {log_id}")
        
        # Upload to cloud if enabled
        if upload_to_cloud and self.s3_client:
            self._upload_to_s3(log_dir, log_id)
        
        return log_id
    
    def log_feedback(
        self,
        log_id: str,
        feedback: Dict,
        corrected_labels: Optional[Dict] = None
    ):
        """
        Log user feedback for model improvement
        
        Args:
            log_id: Log identifier
            feedback: Feedback data
            corrected_labels: Corrected annotations
        """
        log_dir = self.config.DATA_DIR / 'logs' / log_id
        
        if not log_dir.exists():
            logger.error(f"Log directory not found: {log_id}")
            return
        
        # Save feedback
        feedback_file = log_dir / 'feedback.json'
        feedback_data = {
            'timestamp': datetime.now().isoformat(),
            'feedback': feedback,
            'corrected_labels': corrected_labels
        }
        
        with open(feedback_file, 'w') as f:
            json.dump(feedback_data, f, indent=2)
        
        logger.info(f"Logged feedback for: {log_id}")
        
        # Upload to cloud
        if self.s3_client:
            self._upload_file_to_s3(
                feedback_file,
                f"{self.config.S3_RAW_IMAGES_PREFIX}logs/{log_id}/feedback.json"
            )
    
    def get_training_data(
        self,
        data_type: str = 'all',
        with_feedback: bool = True,
        limit: Optional[int] = None
    ) -> List[Dict]:
        """
        Retrieve logged data for training
        
        Args:
            data_type: Type of data ('pest_detection', 'crop_classification', 'all')
            with_feedback: Only include data with feedback
            limit: Maximum number of samples
        
        Returns:
            List of training samples
        """
        logs_dir = self.config.DATA_DIR / 'logs'
        
        if not logs_dir.exists():
            logger.warning("No logs directory found")
            return []
        
        training_data = []
        
        for log_dir in sorted(logs_dir.iterdir()):
            if not log_dir.is_dir():
                continue
            
            # Check if feedback exists
            feedback_file = log_dir / 'feedback.json'
            if with_feedback and not feedback_file.exists():
                continue
            
            # Load metadata
            metadata_file = log_dir / 'metadata.json'
            if not metadata_file.exists():
                continue
            
            with open(metadata_file, 'r') as f:
                metadata = json.load(f)
            
            # Load predictions
            predictions_file = log_dir / 'predictions.json'
            with open(predictions_file, 'r') as f:
                predictions = json.load(f)
            
            # Load feedback if exists
            feedback = None
            if feedback_file.exists():
                with open(feedback_file, 'r') as f:
                    feedback = json.load(f)
            
            sample = {
                'log_id': log_dir.name,
                'image_path': log_dir / Path(metadata['image_path']).name,
                'metadata': metadata,
                'predictions': predictions,
                'feedback': feedback
            }
            
            training_data.append(sample)
            
            if limit and len(training_data) >= limit:
                break
        
        logger.info(f"Retrieved {len(training_data)} training samples")
        return training_data
    
    def _upload_to_s3(self, log_dir: Path, log_id: str):
        """Upload log directory to S3"""
        if not self.s3_client:
            return
        
        try:
            for file_path in log_dir.rglob('*'):
                if file_path.is_file():
                    s3_key = f"{self.config.S3_RAW_IMAGES_PREFIX}logs/{log_id}/{file_path.relative_to(log_dir)}"
                    self.s3_client.upload_file(
                        str(file_path),
                        self.config.S3_BUCKET,
                        s3_key
                    )
            
            logger.info(f"Uploaded log to S3: {log_id}")
            
        except Exception as e:
            logger.error(f"Failed to upload to S3: {e}")
    
    def _upload_file_to_s3(self, file_path: Path, s3_key: str):
        """Upload single file to S3"""
        if not self.s3_client:
            return
        
        try:
            self.s3_client.upload_file(
                str(file_path),
                self.config.S3_BUCKET,
                s3_key
            )
            logger.debug(f"Uploaded file to S3: {s3_key}")
        except Exception as e:
            logger.error(f"Failed to upload file to S3: {e}")
    
    def export_training_dataset(
        self,
        output_dir: Path,
        format: str = 'yolo'
    ):
        """
        Export logged data as training dataset
        
        Args:
            output_dir: Output directory
            format: Dataset format ('yolo', 'coco', 'csv')
        """
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        training_data = self.get_training_data(with_feedback=True)
        
        if format == 'yolo':
            self._export_yolo_format(training_data, output_dir)
        elif format == 'coco':
            self._export_coco_format(training_data, output_dir)
        else:
            logger.error(f"Unsupported format: {format}")
    
    def _export_yolo_format(self, training_data: List[Dict], output_dir: Path):
        """Export in YOLO format"""
        images_dir = output_dir / 'images'
        labels_dir = output_dir / 'labels'
        
        images_dir.mkdir(exist_ok=True)
        labels_dir.mkdir(exist_ok=True)
        
        for sample in training_data:
            if not sample.get('feedback'):
                continue
            
            # Copy image
            image_src = sample['image_path']
            image_dest = images_dir / image_src.name
            shutil.copy(image_src, image_dest)
            
            # Create label file
            corrected_labels = sample['feedback'].get('corrected_labels', {})
            if corrected_labels:
                label_file = labels_dir / f"{image_src.stem}.txt"
                with open(label_file, 'w') as f:
                    for label in corrected_labels.get('detections', []):
                        # YOLO format: class_id x_center y_center width height
                        f.write(f"{label['class_id']} {label['x_center']} {label['y_center']} {label['width']} {label['height']}\n")
        
        logger.info(f"Exported YOLO dataset to {output_dir}")
    
    def _export_coco_format(self, training_data: List[Dict], output_dir: Path):
        """Export in COCO format"""
        # Implementation for COCO format
        logger.info(f"COCO export not yet implemented")


def main():
    """Example usage"""
    logger_obj = DataLogger()
    
    # Example: Log inference data
    # log_id = logger_obj.log_inference_data(
    #     image_path=Path('data/test.jpg'),
    #     predictions={'detections': []},
    #     metadata={'field_id': 1}
    # )
    
    # Example: Get training data
    training_data = logger_obj.get_training_data(with_feedback=True, limit=10)
    print(f"Retrieved {len(training_data)} training samples")


if __name__ == '__main__':
    main()
