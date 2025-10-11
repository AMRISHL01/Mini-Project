"""
Main Inference Pipeline
Orchestrates preprocessing, model inference, and result aggregation
"""

import numpy as np
from pathlib import Path
from typing import Dict, List, Optional, Union
from datetime import datetime
from loguru import logger
import cv2
import json

from config import Config
from preprocessing import ImageProcessor, NDVICalculator, ImageTiler
from models import PestDetector, CropClassifier


class InferencePipeline:
    """
    Complete inference pipeline for crop detection and analysis
    """
    
    def __init__(
        self,
        pest_model_path: Optional[str] = None,
        crop_model_path: Optional[str] = None,
        enable_ndvi: bool = True
    ):
        """
        Initialize inference pipeline
        
        Args:
            pest_model_path: Path to pest detection model
            crop_model_path: Path to crop classification model
            enable_ndvi: Whether to calculate NDVI
        """
        self.config = Config()
        self.enable_ndvi = enable_ndvi
        
        # Initialize components
        logger.info("Initializing inference pipeline...")
        
        self.image_processor = ImageProcessor()
        self.image_tiler = ImageTiler(
            tile_size=self.config.TILE_SIZE,
            overlap=self.config.TILE_OVERLAP
        )
        
        if enable_ndvi:
            self.ndvi_calculator = NDVICalculator()
        
        self.pest_detector = PestDetector(model_path=pest_model_path)
        self.crop_classifier = CropClassifier(model_path=crop_model_path)
        
        logger.info("Pipeline initialized successfully")
    
    def process_image(
        self,
        image_path: Union[str, Path],
        multispectral_bands: Optional[Dict[str, np.ndarray]] = None,
        save_results: bool = True,
        output_dir: Optional[Path] = None
    ) -> Dict:
        """
        Process single image through complete pipeline
        
        Args:
            image_path: Path to input image
            multispectral_bands: Optional multispectral bands for NDVI
            save_results: Whether to save results to disk
            output_dir: Directory to save results
        
        Returns:
            Dictionary with complete analysis results
        """
        image_path = Path(image_path)
        logger.info(f"Processing image: {image_path.name}")
        
        start_time = datetime.now()
        
        # Load and preprocess image
        image = cv2.imread(str(image_path))
        if image is None:
            logger.error(f"Failed to load image: {image_path}")
            return {}
        
        original_shape = image.shape[:2]
        
        # Preprocess
        processed_image = self.image_processor.process_pipeline(
            image_path,
            operations=['normalize', 'denoise', 'enhance']
        )
        
        # Calculate NDVI if multispectral data available
        ndvi_results = None
        if self.enable_ndvi and multispectral_bands:
            ndvi_results = self._process_ndvi(multispectral_bands, original_shape)
        
        # Create tiles for model inference
        tiles, positions = self.image_tiler.create_tiles(
            processed_image if processed_image.dtype == np.uint8 else (processed_image * 255).astype(np.uint8),
            return_positions=True
        )
        
        logger.info(f"Created {len(tiles)} tiles for inference")
        
        # Pest detection on tiles
        pest_results = self._detect_pests_on_tiles(tiles, positions, original_shape)
        
        # Crop classification on tiles
        crop_results = self._classify_crops_on_tiles(tiles, positions, original_shape)
        
        # Aggregate results
        results = {
            'image_name': image_path.name,
            'image_path': str(image_path),
            'timestamp': datetime.now().isoformat(),
            'processing_time_seconds': (datetime.now() - start_time).total_seconds(),
            'image_shape': {
                'height': original_shape[0],
                'width': original_shape[1]
            },
            'pest_detection': pest_results,
            'crop_classification': crop_results,
            'ndvi_analysis': ndvi_results,
            'alerts': self._generate_alerts(pest_results, ndvi_results)
        }
        
        # Save results
        if save_results:
            output_dir = output_dir or self.config.RESULTS_DIR
            self._save_results(results, output_dir, image_path.stem)
        
        logger.info(f"Processing complete in {results['processing_time_seconds']:.2f}s")
        
        return results
    
    def _process_ndvi(
        self,
        bands: Dict[str, np.ndarray],
        output_shape: tuple
    ) -> Dict:
        """Process NDVI analysis"""
        logger.info("Calculating NDVI...")
        
        # Calculate vegetation indices
        indices = self.ndvi_calculator.calculate_all_indices(bands)
        
        if 'ndvi' not in indices:
            return None
        
        ndvi = indices['ndvi']
        
        # Classify health
        health_classification = self.ndvi_calculator.classify_health(ndvi)
        
        # Detect stress areas
        stress_mask, stress_regions = self.ndvi_calculator.detect_stress_areas(ndvi)
        
        # Calculate statistics
        stats = self.ndvi_calculator.calculate_statistics(ndvi)
        
        return {
            'ndvi_mean': stats.get('mean', 0),
            'ndvi_std': stats.get('std', 0),
            'ndvi_min': stats.get('min', 0),
            'ndvi_max': stats.get('max', 0),
            'health_distribution': {
                'bare_soil': int(np.sum(health_classification == 0)),
                'unhealthy': int(np.sum(health_classification == 1)),
                'moderate': int(np.sum(health_classification == 2)),
                'healthy': int(np.sum(health_classification == 3))
            },
            'stress_regions_count': len(stress_regions),
            'stress_area_percentage': float(np.sum(stress_mask) / stress_mask.size * 100)
        }
    
    def _detect_pests_on_tiles(
        self,
        tiles: List[np.ndarray],
        positions: List[Dict],
        output_shape: tuple
    ) -> Dict:
        """Run pest detection on tiles"""
        logger.info("Running pest detection...")
        
        # Batch detection
        all_detections = []
        
        for tile, pos in zip(tiles, positions):
            results = self.pest_detector.detect(tile, return_annotated=False)
            
            # Adjust coordinates to full image
            for detection in results['detections']:
                detection['bbox']['x1'] += pos['x_start']
                detection['bbox']['y1'] += pos['y_start']
                detection['bbox']['x2'] += pos['x_start']
                detection['bbox']['y2'] += pos['y_start']
                detection['center']['x'] += pos['x_start']
                detection['center']['y'] += pos['y_start']
                
                all_detections.append(detection)
        
        # Remove duplicate detections (from overlapping tiles)
        all_detections = self._remove_duplicate_detections(all_detections)
        
        # Get severity score
        severity = self.pest_detector.get_severity_score(all_detections)
        
        # Create heatmap
        heatmap = self.pest_detector.create_heatmap(all_detections, output_shape)
        
        return {
            'total_detections': len(all_detections),
            'detections': all_detections,
            'classes_detected': list(set([d['class_name'] for d in all_detections])),
            'severity': severity,
            'heatmap_available': True
        }
    
    def _classify_crops_on_tiles(
        self,
        tiles: List[np.ndarray],
        positions: List[Dict],
        output_shape: tuple
    ) -> Dict:
        """Run crop classification on tiles"""
        logger.info("Running crop classification...")
        
        # Batch classification
        classifications = self.crop_classifier.classify_batch(tiles)
        
        # Create crop map
        crop_map = self.crop_classifier.create_crop_map(
            classifications,
            positions,
            output_shape
        )
        
        # Calculate statistics
        stats = self.crop_classifier.get_crop_statistics(crop_map)
        
        return {
            'crop_map_available': True,
            'crop_distribution': stats,
            'dominant_crop': max(stats.items(), key=lambda x: x[1]['percentage'])[0] if stats else None
        }
    
    def _remove_duplicate_detections(
        self,
        detections: List[Dict],
        iou_threshold: float = 0.5
    ) -> List[Dict]:
        """Remove duplicate detections using NMS"""
        if not detections:
            return []
        
        # Sort by confidence
        detections = sorted(detections, key=lambda x: x['confidence'], reverse=True)
        
        keep = []
        
        while detections:
            current = detections.pop(0)
            keep.append(current)
            
            # Remove overlapping detections
            detections = [
                d for d in detections
                if self._calculate_iou(current['bbox'], d['bbox']) < iou_threshold
            ]
        
        return keep
    
    def _calculate_iou(self, box1: Dict, box2: Dict) -> float:
        """Calculate IoU between two bounding boxes"""
        x1 = max(box1['x1'], box2['x1'])
        y1 = max(box1['y1'], box2['y1'])
        x2 = min(box1['x2'], box2['x2'])
        y2 = min(box1['y2'], box2['y2'])
        
        if x2 < x1 or y2 < y1:
            return 0.0
        
        intersection = (x2 - x1) * (y2 - y1)
        area1 = (box1['x2'] - box1['x1']) * (box1['y2'] - box1['y1'])
        area2 = (box2['x2'] - box2['x1']) * (box2['y2'] - box2['y1'])
        union = area1 + area2 - intersection
        
        return intersection / union if union > 0 else 0.0
    
    def _generate_alerts(
        self,
        pest_results: Dict,
        ndvi_results: Optional[Dict]
    ) -> List[Dict]:
        """Generate alerts based on analysis results"""
        alerts = []
        
        # Pest alerts
        if pest_results['total_detections'] > 0:
            severity = pest_results['severity']
            
            if severity['severity_level'] in ['high', 'critical']:
                alerts.append({
                    'type': 'pest_infestation',
                    'severity': severity['severity_level'],
                    'message': f"High pest activity detected: {pest_results['total_detections']} pests found",
                    'action_required': True,
                    'details': {
                        'pest_count': pest_results['total_detections'],
                        'classes': pest_results['classes_detected']
                    }
                })
        
        # NDVI alerts
        if ndvi_results:
            if ndvi_results['ndvi_mean'] < self.config.NDVI_ALERT_THRESHOLD:
                alerts.append({
                    'type': 'vegetation_stress',
                    'severity': 'high',
                    'message': f"Low vegetation health detected (NDVI: {ndvi_results['ndvi_mean']:.2f})",
                    'action_required': True,
                    'details': {
                        'ndvi_mean': ndvi_results['ndvi_mean'],
                        'stress_area_percentage': ndvi_results['stress_area_percentage']
                    }
                })
        
        return alerts
    
    def _save_results(
        self,
        results: Dict,
        output_dir: Path,
        base_name: str
    ):
        """Save analysis results to disk"""
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Save JSON results
        json_path = output_dir / f"{base_name}_results.json"
        with open(json_path, 'w') as f:
            json.dump(results, f, indent=2)
        
        logger.info(f"Results saved to {json_path}")


def main():
    """Example usage"""
    pipeline = InferencePipeline()
    
    # Example: Process single image
    # results = pipeline.process_image('data/raw_images/field_001.jpg')
    # print(f"Detected {results['pest_detection']['total_detections']} pests")
    # print(f"Alerts: {len(results['alerts'])}")
    
    print("Inference pipeline initialized")


if __name__ == '__main__':
    main()
