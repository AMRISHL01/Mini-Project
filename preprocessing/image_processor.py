"""
Image Preprocessing Pipeline
Handles normalization, distortion correction, and radiometric calibration
"""

import cv2
import numpy as np
from pathlib import Path
from typing import Optional, Tuple, Dict, Union
from loguru import logger

try:
    import rasterio
    from rasterio.warp import calculate_default_transform, reproject, Resampling
    RASTERIO_AVAILABLE = True
except ImportError:
    RASTERIO_AVAILABLE = False
    logger.warning("rasterio not available. GeoTIFF support limited.")

from config import Config


class ImageProcessor:
    """
    Main image preprocessing class
    Handles various preprocessing operations for drone and satellite imagery
    """
    
    def __init__(self):
        self.config = Config()
    
    def normalize_image(
        self,
        image: np.ndarray,
        method: str = 'minmax',
        target_range: Tuple[float, float] = (0.0, 1.0)
    ) -> np.ndarray:
        """
        Normalize image pixel values
        
        Args:
            image: Input image array
            method: Normalization method ('minmax', 'zscore', 'percentile')
            target_range: Target range for normalization
        
        Returns:
            Normalized image
        """
        if method == 'minmax':
            min_val = np.min(image)
            max_val = np.max(image)
            if max_val - min_val == 0:
                return np.zeros_like(image, dtype=np.float32)
            normalized = (image - min_val) / (max_val - min_val)
            normalized = normalized * (target_range[1] - target_range[0]) + target_range[0]
            
        elif method == 'zscore':
            mean = np.mean(image)
            std = np.std(image)
            if std == 0:
                return np.zeros_like(image, dtype=np.float32)
            normalized = (image - mean) / std
            
        elif method == 'percentile':
            p2, p98 = np.percentile(image, (2, 98))
            normalized = np.clip((image - p2) / (p98 - p2), 0, 1)
            normalized = normalized * (target_range[1] - target_range[0]) + target_range[0]
            
        else:
            raise ValueError(f"Unknown normalization method: {method}")
        
        return normalized.astype(np.float32)
    
    def correct_lens_distortion(
        self,
        image: np.ndarray,
        camera_matrix: Optional[np.ndarray] = None,
        dist_coeffs: Optional[np.ndarray] = None
    ) -> np.ndarray:
        """
        Correct lens distortion using camera calibration parameters
        
        Args:
            image: Input image
            camera_matrix: Camera intrinsic matrix (3x3)
            dist_coeffs: Distortion coefficients
        
        Returns:
            Undistorted image
        """
        if camera_matrix is None or dist_coeffs is None:
            # Use default parameters for common drone cameras (DJI Phantom 4)
            h, w = image.shape[:2]
            camera_matrix = np.array([
                [w * 1.2, 0, w / 2],
                [0, h * 1.2, h / 2],
                [0, 0, 1]
            ], dtype=np.float32)
            dist_coeffs = np.array([-0.2, 0.1, 0, 0, 0], dtype=np.float32)
        
        h, w = image.shape[:2]
        new_camera_matrix, roi = cv2.getOptimalNewCameraMatrix(
            camera_matrix, dist_coeffs, (w, h), 1, (w, h)
        )
        
        undistorted = cv2.undistort(
            image, camera_matrix, dist_coeffs, None, new_camera_matrix
        )
        
        # Crop to ROI
        x, y, w, h = roi
        if w > 0 and h > 0:
            undistorted = undistorted[y:y+h, x:x+w]
        
        return undistorted
    
    def apply_clahe(
        self,
        image: np.ndarray,
        clip_limit: float = 2.0,
        tile_grid_size: Tuple[int, int] = (8, 8)
    ) -> np.ndarray:
        """
        Apply Contrast Limited Adaptive Histogram Equalization (CLAHE)
        
        Args:
            image: Input image
            clip_limit: Threshold for contrast limiting
            tile_grid_size: Size of grid for histogram equalization
        
        Returns:
            Enhanced image
        """
        if len(image.shape) == 3:
            # Convert to LAB color space for color images
            lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
            l, a, b = cv2.split(lab)
            
            clahe = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=tile_grid_size)
            l_enhanced = clahe.apply(l)
            
            enhanced = cv2.merge([l_enhanced, a, b])
            enhanced = cv2.cvtColor(enhanced, cv2.COLOR_LAB2BGR)
        else:
            # Grayscale image
            clahe = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=tile_grid_size)
            enhanced = clahe.apply(image)
        
        return enhanced
    
    def denoise_image(
        self,
        image: np.ndarray,
        method: str = 'bilateral',
        strength: int = 10
    ) -> np.ndarray:
        """
        Apply denoising to image
        
        Args:
            image: Input image
            method: Denoising method ('bilateral', 'nlmeans', 'gaussian')
            strength: Denoising strength
        
        Returns:
            Denoised image
        """
        if method == 'bilateral':
            denoised = cv2.bilateralFilter(image, strength, strength * 2, strength / 2)
            
        elif method == 'nlmeans':
            if len(image.shape) == 3:
                denoised = cv2.fastNlMeansDenoisingColored(image, None, strength, strength, 7, 21)
            else:
                denoised = cv2.fastNlMeansDenoising(image, None, strength, 7, 21)
                
        elif method == 'gaussian':
            kernel_size = strength if strength % 2 == 1 else strength + 1
            denoised = cv2.GaussianBlur(image, (kernel_size, kernel_size), 0)
            
        else:
            raise ValueError(f"Unknown denoising method: {method}")
        
        return denoised
    
    def radiometric_calibration(
        self,
        image: np.ndarray,
        calibration_params: Optional[Dict] = None
    ) -> np.ndarray:
        """
        Apply radiometric calibration for multispectral imagery
        Converts DN (Digital Numbers) to reflectance values
        
        Args:
            image: Input image (DN values)
            calibration_params: Dictionary with gain and offset values per band
        
        Returns:
            Calibrated image (reflectance values)
        """
        if calibration_params is None:
            # Default calibration for Sentinel-2
            calibration_params = {
                'gain': 0.0001,
                'offset': 0.0
            }
        
        gain = calibration_params.get('gain', 0.0001)
        offset = calibration_params.get('offset', 0.0)
        
        # Convert to reflectance
        reflectance = (image.astype(np.float32) * gain) + offset
        
        # Clip to valid range [0, 1]
        reflectance = np.clip(reflectance, 0, 1)
        
        return reflectance
    
    def atmospheric_correction(
        self,
        image: np.ndarray,
        method: str = 'dos',
        dark_object_value: Optional[float] = None
    ) -> np.ndarray:
        """
        Apply atmospheric correction
        
        Args:
            image: Input image
            method: Correction method ('dos' for Dark Object Subtraction)
            dark_object_value: Dark object DN value (auto-detected if None)
        
        Returns:
            Atmospherically corrected image
        """
        if method == 'dos':
            if dark_object_value is None:
                # Estimate dark object value (1st percentile)
                dark_object_value = np.percentile(image, 1)
            
            corrected = image.astype(np.float32) - dark_object_value
            corrected = np.clip(corrected, 0, None)
            
            # Normalize
            max_val = np.max(corrected)
            if max_val > 0:
                corrected = corrected / max_val
            
            return corrected
        else:
            raise ValueError(f"Unknown atmospheric correction method: {method}")
    
    def resize_image(
        self,
        image: np.ndarray,
        target_size: Optional[Tuple[int, int]] = None,
        scale_factor: Optional[float] = None,
        interpolation: str = 'bilinear'
    ) -> np.ndarray:
        """
        Resize image
        
        Args:
            image: Input image
            target_size: Target size (width, height)
            scale_factor: Scale factor (alternative to target_size)
            interpolation: Interpolation method ('nearest', 'bilinear', 'bicubic', 'lanczos')
        
        Returns:
            Resized image
        """
        interp_map = {
            'nearest': cv2.INTER_NEAREST,
            'bilinear': cv2.INTER_LINEAR,
            'bicubic': cv2.INTER_CUBIC,
            'lanczos': cv2.INTER_LANCZOS4
        }
        
        interp_method = interp_map.get(interpolation, cv2.INTER_LINEAR)
        
        if target_size:
            resized = cv2.resize(image, target_size, interpolation=interp_method)
        elif scale_factor:
            resized = cv2.resize(image, None, fx=scale_factor, fy=scale_factor, 
                               interpolation=interp_method)
        else:
            raise ValueError("Either target_size or scale_factor must be provided")
        
        return resized
    
    def process_pipeline(
        self,
        image_path: Union[str, Path],
        output_path: Optional[Union[str, Path]] = None,
        operations: Optional[list] = None
    ) -> np.ndarray:
        """
        Run complete preprocessing pipeline
        
        Args:
            image_path: Path to input image
            output_path: Path to save processed image
            operations: List of operations to apply (default: all)
        
        Returns:
            Processed image
        """
        image_path = Path(image_path)
        
        # Load image
        if image_path.suffix.lower() in ['.tif', '.tiff'] and RASTERIO_AVAILABLE:
            with rasterio.open(image_path) as src:
                image = src.read()
                # Transpose to (H, W, C) format
                if image.ndim == 3:
                    image = np.transpose(image, (1, 2, 0))
        else:
            image = cv2.imread(str(image_path), cv2.IMREAD_UNCHANGED)
        
        if image is None:
            raise ValueError(f"Failed to load image: {image_path}")
        
        logger.info(f"Processing image: {image_path.name}, shape: {image.shape}")
        
        # Default operations
        if operations is None:
            operations = [
                'normalize',
                'denoise',
                'enhance'
            ]
        
        # Apply operations
        processed = image.copy()
        
        for op in operations:
            if op == 'normalize':
                processed = self.normalize_image(processed, method='percentile')
                logger.debug("Applied normalization")
                
            elif op == 'distortion_correction':
                processed = self.correct_lens_distortion(processed)
                logger.debug("Applied distortion correction")
                
            elif op == 'denoise':
                # Convert to uint8 for denoising if needed
                if processed.dtype != np.uint8:
                    temp = (processed * 255).astype(np.uint8)
                    temp = self.denoise_image(temp, method='bilateral', strength=5)
                    processed = temp.astype(np.float32) / 255.0
                else:
                    processed = self.denoise_image(processed, method='bilateral', strength=5)
                logger.debug("Applied denoising")
                
            elif op == 'enhance':
                # Convert to uint8 for CLAHE if needed
                if processed.dtype != np.uint8:
                    temp = (processed * 255).astype(np.uint8)
                    temp = self.apply_clahe(temp)
                    processed = temp.astype(np.float32) / 255.0
                else:
                    processed = self.apply_clahe(processed)
                logger.debug("Applied CLAHE enhancement")
                
            elif op == 'radiometric_calibration':
                processed = self.radiometric_calibration(processed)
                logger.debug("Applied radiometric calibration")
                
            elif op == 'atmospheric_correction':
                processed = self.atmospheric_correction(processed)
                logger.debug("Applied atmospheric correction")
        
        # Save if output path provided
        if output_path:
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            if output_path.suffix.lower() in ['.tif', '.tiff'] and RASTERIO_AVAILABLE:
                # Save as GeoTIFF
                if processed.ndim == 3:
                    processed_save = np.transpose(processed, (2, 0, 1))
                else:
                    processed_save = processed[np.newaxis, :, :]
                
                with rasterio.open(
                    output_path, 'w',
                    driver='GTiff',
                    height=processed.shape[0],
                    width=processed.shape[1],
                    count=processed_save.shape[0],
                    dtype=processed.dtype
                ) as dst:
                    dst.write(processed_save)
            else:
                # Save as regular image
                if processed.dtype == np.float32 or processed.dtype == np.float64:
                    processed_save = (processed * 255).astype(np.uint8)
                else:
                    processed_save = processed
                cv2.imwrite(str(output_path), processed_save)
            
            logger.info(f"Saved processed image to: {output_path}")
        
        return processed


def main():
    """Example usage"""
    processor = ImageProcessor()
    
    # Example: Process a single image
    input_path = "data/raw_images/field_001.jpg"
    output_path = "data/processed/field_001_processed.jpg"
    
    processed = processor.process_pipeline(
        input_path,
        output_path,
        operations=['normalize', 'denoise', 'enhance']
    )
    
    print(f"Processed image shape: {processed.shape}")


if __name__ == '__main__':
    main()
