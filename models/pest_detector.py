"""
Pest and Disease Detection using YOLOv8
Real-time object detection for agricultural pests and plant diseases
"""

import torch
import numpy as np
from pathlib import Path
from typing import List, Dict, Optional, Union, Tuple
from loguru import logger
import cv2

try:
    from ultralytics import YOLO
    YOLO_AVAILABLE = True
except ImportError:
    YOLO_AVAILABLE = False
    logger.warning("ultralytics not installed. YOLOv8 features unavailable.")

from config import Config


class PestDetector:
    """
    YOLOv8-based pest and disease detector
    """
    
    def __init__(
        self,
        model_path: Optional[str] = None,
        confidence_threshold: Optional[float] = None,
        device: Optional[str] = None
    ):
        """
        Initialize pest detector
        
        Args:
            model_path: Path to trained YOLOv8 model
            confidence_threshold: Detection confidence threshold
            device: Device to run inference ('cpu', 'cuda', 'cuda:0', etc.)
        """
        self.config = Config()
        self.model_path = model_path or self.config.YOLO_MODEL_PATH
        self.confidence_threshold = confidence_threshold or self.config.PEST_CONFIDENCE_THRESHOLD
        
        # Determine device
        if device is None:
            if self.config.ENABLE_GPU and torch.cuda.is_available():
                self.device = f'cuda:{self.config.GPU_DEVICE_ID}'
            else:
                self.device = 'cpu'
        else:
            self.device = device
        
        self.model = None
        self.class_names = []
        
        if YOLO_AVAILABLE:
            self.load_model()
    
    def load_model(self):
        """Load YOLOv8 model"""
        if not YOLO_AVAILABLE:
            logger.error("YOLOv8 not available")
            return
        
        model_path = Path(self.model_path)
        
        if not model_path.exists():
            logger.warning(f"Model not found at {model_path}. Using pretrained YOLOv8n.")
            self.model = YOLO('yolov8n.pt')
        else:
            self.model = YOLO(str(model_path))
            logger.info(f"Loaded model from {model_path}")
        
        # Move to device
        self.model.to(self.device)
        
        # Get class names
        self.class_names = self.model.names
        logger.info(f"Model classes: {self.class_names}")
    
    def detect(
        self,
        image: Union[np.ndarray, str, Path],
        confidence: Optional[float] = None,
        iou_threshold: float = 0.45,
        return_annotated: bool = False
    ) -> Dict:
        """
        Detect pests and diseases in image
        
        Args:
            image: Input image (array, path, or URL)
            confidence: Confidence threshold (overrides default)
            iou_threshold: IoU threshold for NMS
            return_annotated: Whether to return annotated image
        
        Returns:
            Dictionary with detection results
        """
        if not YOLO_AVAILABLE or self.model is None:
            logger.error("Model not loaded")
            return {'detections': [], 'count': 0}
        
        confidence = confidence or self.confidence_threshold
        
        # Run inference
        results = self.model.predict(
            image,
            conf=confidence,
            iou=iou_threshold,
            device=self.device,
            verbose=False
        )
        
        # Parse results
        detections = []
        
        for result in results:
            boxes = result.boxes
            
            for i in range(len(boxes)):
                box = boxes[i]
                
                # Get box coordinates
                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                
                # Get confidence and class
                conf = float(box.conf[0].cpu().numpy())
                cls = int(box.cls[0].cpu().numpy())
                class_name = self.class_names[cls]
                
                detection = {
                    'class_id': cls,
                    'class_name': class_name,
                    'confidence': conf,
                    'bbox': {
                        'x1': float(x1),
                        'y1': float(y1),
                        'x2': float(x2),
                        'y2': float(y2),
                        'width': float(x2 - x1),
                        'height': float(y2 - y1)
                    },
                    'center': {
                        'x': float((x1 + x2) / 2),
                        'y': float((y1 + y2) / 2)
                    }
                }
                
                detections.append(detection)
        
        # Prepare output
        output = {
            'detections': detections,
            'count': len(detections),
            'classes_detected': list(set([d['class_name'] for d in detections]))
        }
        
        # Add annotated image if requested
        if return_annotated and len(results) > 0:
            annotated = results[0].plot()
            output['annotated_image'] = annotated
        
        return output
    
    def detect_batch(
        self,
        images: List[Union[np.ndarray, str, Path]],
        confidence: Optional[float] = None,
        batch_size: Optional[int] = None
    ) -> List[Dict]:
        """
        Detect pests in batch of images
        
        Args:
            images: List of images
            confidence: Confidence threshold
            batch_size: Batch size for inference
        
        Returns:
            List of detection results
        """
        if not YOLO_AVAILABLE or self.model is None:
            logger.error("Model not loaded")
            return []
        
        confidence = confidence or self.confidence_threshold
        batch_size = batch_size or self.config.BATCH_SIZE
        
        all_results = []
        
        # Process in batches
        for i in range(0, len(images), batch_size):
            batch = images[i:i+batch_size]
            
            results = self.model.predict(
                batch,
                conf=confidence,
                device=self.device,
                verbose=False
            )
            
            for result in results:
                detections = []
                boxes = result.boxes
                
                for j in range(len(boxes)):
                    box = boxes[j]
                    x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                    conf = float(box.conf[0].cpu().numpy())
                    cls = int(box.cls[0].cpu().numpy())
                    
                    detections.append({
                        'class_id': cls,
                        'class_name': self.class_names[cls],
                        'confidence': conf,
                        'bbox': {
                            'x1': float(x1), 'y1': float(y1),
                            'x2': float(x2), 'y2': float(y2)
                        }
                    })
                
                all_results.append({
                    'detections': detections,
                    'count': len(detections)
                })
        
        return all_results
    
    def create_heatmap(
        self,
        detections: List[Dict],
        image_shape: Tuple[int, int],
        kernel_size: int = 50
    ) -> np.ndarray:
        """
        Create detection heatmap
        
        Args:
            detections: List of detection dictionaries
            image_shape: (height, width) of image
            kernel_size: Size of Gaussian kernel
        
        Returns:
            Heatmap array
        """
        height, width = image_shape
        heatmap = np.zeros((height, width), dtype=np.float32)
        
        for detection in detections:
            center = detection['center']
            x, y = int(center['x']), int(center['y'])
            conf = detection['confidence']
            
            # Add weighted point
            if 0 <= x < width and 0 <= y < height:
                heatmap[y, x] += conf
        
        # Apply Gaussian blur
        heatmap = cv2.GaussianBlur(heatmap, (kernel_size, kernel_size), 0)
        
        # Normalize
        if heatmap.max() > 0:
            heatmap = heatmap / heatmap.max()
        
        return heatmap
    
    def get_severity_score(self, detections: List[Dict]) -> Dict[str, float]:
        """
        Calculate pest infestation severity score
        
        Args:
            detections: List of detections
        
        Returns:
            Dictionary with severity metrics
        """
        if not detections:
            return {
                'severity_score': 0.0,
                'pest_count': 0,
                'avg_confidence': 0.0,
                'severity_level': 'none'
            }
        
        pest_count = len(detections)
        avg_confidence = np.mean([d['confidence'] for d in detections])
        
        # Calculate severity score (0-100)
        # Based on count and confidence
        severity_score = min(100, (pest_count * 10 + avg_confidence * 50))
        
        # Determine severity level
        if severity_score < 20:
            severity_level = 'low'
        elif severity_score < 50:
            severity_level = 'moderate'
        elif severity_score < 75:
            severity_level = 'high'
        else:
            severity_level = 'critical'
        
        return {
            'severity_score': float(severity_score),
            'pest_count': pest_count,
            'avg_confidence': float(avg_confidence),
            'severity_level': severity_level
        }
    
    def save_detections(
        self,
        image: np.ndarray,
        detections: List[Dict],
        output_path: Union[str, Path]
    ):
        """
        Save annotated image with detections
        
        Args:
            image: Input image
            detections: List of detections
            output_path: Path to save annotated image
        """
        annotated = image.copy()
        
        for detection in detections:
            bbox = detection['bbox']
            x1, y1 = int(bbox['x1']), int(bbox['y1'])
            x2, y2 = int(bbox['x2']), int(bbox['y2'])
            
            class_name = detection['class_name']
            confidence = detection['confidence']
            
            # Draw box
            color = (0, 255, 0) if confidence > 0.8 else (0, 165, 255)
            cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)
            
            # Draw label
            label = f"{class_name}: {confidence:.2f}"
            label_size, _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 2)
            cv2.rectangle(
                annotated,
                (x1, y1 - label_size[1] - 10),
                (x1 + label_size[0], y1),
                color,
                -1
            )
            cv2.putText(
                annotated,
                label,
                (x1, y1 - 5),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (255, 255, 255),
                2
            )
        
        cv2.imwrite(str(output_path), annotated)
        logger.info(f"Saved annotated image to {output_path}")


def train_pest_detector(
    data_yaml: str,
    output_dir: str = 'models/weights',
    epochs: int = 100,
    img_size: int = 640,
    batch_size: int = 16,
    pretrained: str = 'yolov8n.pt',
    device: Optional[str] = None
) -> str:
    """
    Train YOLOv8 pest detection model
    
    Args:
        data_yaml: Path to dataset YAML file
        output_dir: Directory to save trained model
        epochs: Number of training epochs
        img_size: Image size for training
        batch_size: Batch size
        pretrained: Pretrained model to start from
        device: Device for training
    
    Returns:
        Path to trained model
    """
    if not YOLO_AVAILABLE:
        logger.error("YOLOv8 not available")
        return ""
    
    config = Config()
    
    if device is None:
        device = 'cuda:0' if torch.cuda.is_available() else 'cpu'
    
    logger.info(f"Training YOLOv8 pest detector on {device}")
    
    # Load pretrained model
    model = YOLO(pretrained)
    
    # Train
    results = model.train(
        data=data_yaml,
        epochs=epochs,
        imgsz=img_size,
        batch=batch_size,
        device=device,
        project=output_dir,
        name='pest_detector',
        exist_ok=True,
        patience=20,
        save=True,
        plots=True
    )
    
    # Get best model path
    best_model_path = Path(output_dir) / 'pest_detector' / 'weights' / 'best.pt'
    
    logger.info(f"Training complete. Best model saved to: {best_model_path}")
    
    return str(best_model_path)


def main():
    """Example usage"""
    detector = PestDetector()
    
    # Example: Detect pests in image
    # image_path = "data/test_images/field_with_pests.jpg"
    # results = detector.detect(image_path, return_annotated=True)
    
    # print(f"Detected {results['count']} pests")
    # print(f"Classes: {results['classes_detected']}")
    
    # # Get severity score
    # severity = detector.get_severity_score(results['detections'])
    # print(f"Severity: {severity}")
    
    print("Pest detector initialized")


if __name__ == '__main__':
    main()
