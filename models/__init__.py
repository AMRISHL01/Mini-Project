"""
AI Models Module
YOLOv8 for pest detection and MobileNetV3 for crop classification
"""

from .pest_detector import PestDetector, train_pest_detector
from .crop_classifier import CropClassifier, train_crop_classifier
from .model_optimizer import ModelOptimizer

__all__ = [
    'PestDetector',
    'CropClassifier',
    'ModelOptimizer',
    'train_pest_detector',
    'train_crop_classifier'
]
