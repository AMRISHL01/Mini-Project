"""
Crop Type Classification using MobileNetV3
Efficient deep learning model for crop identification
"""

import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import Dataset, DataLoader
import torchvision.transforms as transforms
import numpy as np
from pathlib import Path
from typing import List, Dict, Optional, Union, Tuple
from loguru import logger
import cv2
from PIL import Image

try:
    import timm
    TIMM_AVAILABLE = True
except ImportError:
    TIMM_AVAILABLE = False
    logger.warning("timm not installed. MobileNetV3 features limited.")

from config import Config


class CropClassifier:
    """
    MobileNetV3-based crop type classifier
    """
    
    def __init__(
        self,
        model_path: Optional[str] = None,
        num_classes: int = 10,
        confidence_threshold: Optional[float] = None,
        device: Optional[str] = None
    ):
        """
        Initialize crop classifier
        
        Args:
            model_path: Path to trained model
            num_classes: Number of crop classes
            confidence_threshold: Classification confidence threshold
            device: Device to run inference
        """
        self.config = Config()
        self.model_path = model_path or self.config.MOBILENET_MODEL_PATH
        self.num_classes = num_classes
        self.confidence_threshold = confidence_threshold or self.config.CROP_CONFIDENCE_THRESHOLD
        
        # Determine device
        if device is None:
            if self.config.ENABLE_GPU and torch.cuda.is_available():
                self.device = torch.device(f'cuda:{self.config.GPU_DEVICE_ID}')
            else:
                self.device = torch.device('cpu')
        else:
            self.device = torch.device(device)
        
        self.model = None
        self.class_names = []
        
        # Image preprocessing
        self.transform = transforms.Compose([
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize(
                mean=[0.485, 0.456, 0.406],
                std=[0.229, 0.224, 0.225]
            )
        ])
        
        if TIMM_AVAILABLE:
            self.load_model()
    
    def load_model(self):
        """Load MobileNetV3 model"""
        if not TIMM_AVAILABLE:
            logger.error("timm library not available")
            return
        
        model_path = Path(self.model_path)
        
        # Create model
        self.model = timm.create_model(
            'mobilenetv3_large_100',
            pretrained=not model_path.exists(),
            num_classes=self.num_classes
        )
        
        # Load weights if available
        if model_path.exists():
            checkpoint = torch.load(model_path, map_location=self.device)
            self.model.load_state_dict(checkpoint['model_state_dict'])
            self.class_names = checkpoint.get('class_names', [])
            logger.info(f"Loaded model from {model_path}")
        else:
            logger.warning(f"Model not found at {model_path}. Using pretrained weights.")
            # Default crop classes
            self.class_names = [
                'wheat', 'corn', 'rice', 'soybean', 'cotton',
                'sugarcane', 'barley', 'potato', 'tomato', 'other'
            ][:self.num_classes]
        
        self.model.to(self.device)
        self.model.eval()
        
        logger.info(f"Model loaded on {self.device}")
        logger.info(f"Classes: {self.class_names}")
    
    def preprocess_image(self, image: Union[np.ndarray, Image.Image]) -> torch.Tensor:
        """
        Preprocess image for inference
        
        Args:
            image: Input image (numpy array or PIL Image)
        
        Returns:
            Preprocessed tensor
        """
        if isinstance(image, np.ndarray):
            # Convert BGR to RGB if needed
            if len(image.shape) == 3 and image.shape[2] == 3:
                image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            image = Image.fromarray(image)
        
        # Apply transforms
        tensor = self.transform(image)
        
        return tensor
    
    def classify(
        self,
        image: Union[np.ndarray, str, Path, Image.Image],
        top_k: int = 3
    ) -> Dict:
        """
        Classify crop type in image
        
        Args:
            image: Input image
            top_k: Number of top predictions to return
        
        Returns:
            Dictionary with classification results
        """
        if self.model is None:
            logger.error("Model not loaded")
            return {'predictions': [], 'top_class': None}
        
        # Load image if path provided
        if isinstance(image, (str, Path)):
            image = Image.open(image).convert('RGB')
        
        # Preprocess
        tensor = self.preprocess_image(image)
        tensor = tensor.unsqueeze(0).to(self.device)
        
        # Inference
        with torch.no_grad():
            outputs = self.model(tensor)
            probabilities = torch.softmax(outputs, dim=1)
        
        # Get top-k predictions
        top_probs, top_indices = torch.topk(probabilities, k=min(top_k, self.num_classes))
        
        predictions = []
        for prob, idx in zip(top_probs[0], top_indices[0]):
            prob_val = float(prob.cpu().numpy())
            idx_val = int(idx.cpu().numpy())
            
            predictions.append({
                'class_id': idx_val,
                'class_name': self.class_names[idx_val] if idx_val < len(self.class_names) else f'class_{idx_val}',
                'confidence': prob_val
            })
        
        # Get top prediction
        top_pred = predictions[0]
        
        return {
            'predictions': predictions,
            'top_class': top_pred['class_name'],
            'top_confidence': top_pred['confidence'],
            'is_confident': top_pred['confidence'] >= self.confidence_threshold
        }
    
    def classify_batch(
        self,
        images: List[Union[np.ndarray, str, Path]],
        batch_size: Optional[int] = None
    ) -> List[Dict]:
        """
        Classify batch of images
        
        Args:
            images: List of images
            batch_size: Batch size for inference
        
        Returns:
            List of classification results
        """
        if self.model is None:
            logger.error("Model not loaded")
            return []
        
        batch_size = batch_size or self.config.BATCH_SIZE
        all_results = []
        
        for i in range(0, len(images), batch_size):
            batch = images[i:i+batch_size]
            
            # Preprocess batch
            tensors = []
            for img in batch:
                if isinstance(img, (str, Path)):
                    img = Image.open(img).convert('RGB')
                tensor = self.preprocess_image(img)
                tensors.append(tensor)
            
            batch_tensor = torch.stack(tensors).to(self.device)
            
            # Inference
            with torch.no_grad():
                outputs = self.model(batch_tensor)
                probabilities = torch.softmax(outputs, dim=1)
            
            # Parse results
            for probs in probabilities:
                top_prob, top_idx = torch.max(probs, dim=0)
                
                result = {
                    'top_class': self.class_names[int(top_idx)],
                    'top_confidence': float(top_prob),
                    'is_confident': float(top_prob) >= self.confidence_threshold
                }
                all_results.append(result)
        
        return all_results
    
    def create_crop_map(
        self,
        tile_classifications: List[Dict],
        tile_positions: List[Dict],
        output_shape: Tuple[int, int]
    ) -> np.ndarray:
        """
        Create crop type map from tile classifications
        
        Args:
            tile_classifications: List of classification results
            tile_positions: List of tile position dictionaries
            output_shape: Shape of output map (height, width)
        
        Returns:
            Crop map array with class IDs
        """
        height, width = output_shape
        crop_map = np.zeros((height, width), dtype=np.uint8)
        
        for classification, position in zip(tile_classifications, tile_positions):
            if not classification['is_confident']:
                continue
            
            # Get class ID
            class_name = classification['top_class']
            class_id = self.class_names.index(class_name) if class_name in self.class_names else 0
            
            # Fill tile region
            y_start = position['y_start']
            x_start = position['x_start']
            y_end = position['y_end']
            x_end = position['x_end']
            
            crop_map[y_start:y_end, x_start:x_end] = class_id
        
        return crop_map
    
    def visualize_crop_map(
        self,
        crop_map: np.ndarray,
        colormap: Optional[Dict[int, Tuple[int, int, int]]] = None
    ) -> np.ndarray:
        """
        Create colored visualization of crop map
        
        Args:
            crop_map: Crop map array with class IDs
            colormap: Optional custom colormap {class_id: (R, G, B)}
        
        Returns:
            RGB visualization
        """
        if colormap is None:
            # Default colormap
            colormap = {
                0: (139, 69, 19),    # Brown - bare soil
                1: (255, 215, 0),    # Gold - wheat
                2: (255, 255, 0),    # Yellow - corn
                3: (144, 238, 144),  # Light green - rice
                4: (34, 139, 34),    # Forest green - soybean
                5: (255, 255, 255),  # White - cotton
                6: (210, 180, 140),  # Tan - sugarcane
                7: (184, 134, 11),   # Dark goldenrod - barley
                8: (160, 82, 45),    # Sienna - potato
                9: (255, 99, 71),    # Tomato - tomato
            }
        
        height, width = crop_map.shape
        visualization = np.zeros((height, width, 3), dtype=np.uint8)
        
        for class_id, color in colormap.items():
            mask = crop_map == class_id
            visualization[mask] = color
        
        return visualization
    
    def get_crop_statistics(
        self,
        crop_map: np.ndarray,
        pixel_area: float = 1.0
    ) -> Dict[str, Dict]:
        """
        Calculate crop distribution statistics
        
        Args:
            crop_map: Crop map array
            pixel_area: Area represented by each pixel (in m²)
        
        Returns:
            Dictionary with statistics per crop type
        """
        unique_classes, counts = np.unique(crop_map, return_counts=True)
        
        total_pixels = crop_map.size
        statistics = {}
        
        for class_id, count in zip(unique_classes, counts):
            class_name = self.class_names[class_id] if class_id < len(self.class_names) else f'class_{class_id}'
            
            area = count * pixel_area
            percentage = (count / total_pixels) * 100
            
            statistics[class_name] = {
                'pixel_count': int(count),
                'area_m2': float(area),
                'area_hectares': float(area / 10000),
                'percentage': float(percentage)
            }
        
        return statistics


def train_crop_classifier(
    train_dir: str,
    val_dir: str,
    output_dir: str = 'models/weights',
    num_classes: int = 10,
    epochs: int = 50,
    batch_size: int = 32,
    learning_rate: float = 0.001,
    device: Optional[str] = None
) -> str:
    """
    Train MobileNetV3 crop classifier
    
    Args:
        train_dir: Training data directory
        val_dir: Validation data directory
        output_dir: Directory to save model
        num_classes: Number of crop classes
        epochs: Number of training epochs
        batch_size: Batch size
        learning_rate: Learning rate
        device: Device for training
    
    Returns:
        Path to trained model
    """
    if not TIMM_AVAILABLE:
        logger.error("timm library not available")
        return ""
    
    if device is None:
        device = 'cuda:0' if torch.cuda.is_available() else 'cpu'
    
    device = torch.device(device)
    logger.info(f"Training MobileNetV3 classifier on {device}")
    
    # Create model
    model = timm.create_model(
        'mobilenetv3_large_100',
        pretrained=True,
        num_classes=num_classes
    )
    model.to(device)
    
    # Data transforms
    train_transform = transforms.Compose([
        transforms.Resize((256, 256)),
        transforms.RandomCrop(224),
        transforms.RandomHorizontalFlip(),
        transforms.RandomRotation(15),
        transforms.ColorJitter(brightness=0.2, contrast=0.2, saturation=0.2),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
    ])
    
    val_transform = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
    ])
    
    # Load datasets
    from torchvision.datasets import ImageFolder
    
    train_dataset = ImageFolder(train_dir, transform=train_transform)
    val_dataset = ImageFolder(val_dir, transform=val_transform)
    
    train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True, num_workers=4)
    val_loader = DataLoader(val_dataset, batch_size=batch_size, shuffle=False, num_workers=4)
    
    # Loss and optimizer
    criterion = nn.CrossEntropyLoss()
    optimizer = optim.Adam(model.parameters(), lr=learning_rate)
    scheduler = optim.lr_scheduler.ReduceLROnPlateau(optimizer, mode='max', patience=5, factor=0.5)
    
    # Training loop
    best_acc = 0.0
    output_path = Path(output_dir) / 'mobilenetv3_crop_classifier.pt'
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    for epoch in range(epochs):
        # Training
        model.train()
        train_loss = 0.0
        train_correct = 0
        train_total = 0
        
        for images, labels in train_loader:
            images, labels = images.to(device), labels.to(device)
            
            optimizer.zero_grad()
            outputs = model(images)
            loss = criterion(outputs, labels)
            loss.backward()
            optimizer.step()
            
            train_loss += loss.item()
            _, predicted = torch.max(outputs, 1)
            train_total += labels.size(0)
            train_correct += (predicted == labels).sum().item()
        
        train_acc = 100 * train_correct / train_total
        
        # Validation
        model.eval()
        val_loss = 0.0
        val_correct = 0
        val_total = 0
        
        with torch.no_grad():
            for images, labels in val_loader:
                images, labels = images.to(device), labels.to(device)
                outputs = model(images)
                loss = criterion(outputs, labels)
                
                val_loss += loss.item()
                _, predicted = torch.max(outputs, 1)
                val_total += labels.size(0)
                val_correct += (predicted == labels).sum().item()
        
        val_acc = 100 * val_correct / val_total
        
        logger.info(f"Epoch {epoch+1}/{epochs} - Train Acc: {train_acc:.2f}% - Val Acc: {val_acc:.2f}%")
        
        # Save best model
        if val_acc > best_acc:
            best_acc = val_acc
            torch.save({
                'epoch': epoch,
                'model_state_dict': model.state_dict(),
                'optimizer_state_dict': optimizer.state_dict(),
                'accuracy': val_acc,
                'class_names': train_dataset.classes
            }, output_path)
            logger.info(f"Saved best model with accuracy: {val_acc:.2f}%")
        
        scheduler.step(val_acc)
    
    logger.info(f"Training complete. Best accuracy: {best_acc:.2f}%")
    return str(output_path)


def main():
    """Example usage"""
    classifier = CropClassifier(num_classes=10)
    
    print("Crop classifier initialized")
    print(f"Classes: {classifier.class_names}")


if __name__ == '__main__':
    main()
