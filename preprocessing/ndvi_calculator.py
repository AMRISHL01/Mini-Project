"""
NDVI and Vegetation Index Calculator
Calculates various vegetation indices from multispectral imagery
"""

import numpy as np
from pathlib import Path
from typing import Dict, Optional, Tuple, Union
from loguru import logger
import cv2

from config import Config


class NDVICalculator:
    """
    Calculate vegetation indices from multispectral imagery
    Supports NDVI, NDRE, EVI, SAVI, and more
    """
    
    def __init__(self):
        self.config = Config()
    
    def calculate_ndvi(
        self,
        nir_band: np.ndarray,
        red_band: np.ndarray,
        epsilon: float = 1e-10
    ) -> np.ndarray:
        """
        Calculate Normalized Difference Vegetation Index (NDVI)
        NDVI = (NIR - Red) / (NIR + Red)
        
        Args:
            nir_band: Near-infrared band
            red_band: Red band
            epsilon: Small value to avoid division by zero
        
        Returns:
            NDVI array (values between -1 and 1)
        """
        nir = nir_band.astype(np.float32)
        red = red_band.astype(np.float32)
        
        numerator = nir - red
        denominator = nir + red + epsilon
        
        ndvi = numerator / denominator
        
        # Clip to valid range
        ndvi = np.clip(ndvi, -1, 1)
        
        return ndvi
    
    def calculate_ndre(
        self,
        nir_band: np.ndarray,
        red_edge_band: np.ndarray,
        epsilon: float = 1e-10
    ) -> np.ndarray:
        """
        Calculate Normalized Difference Red Edge Index (NDRE)
        NDRE = (NIR - RedEdge) / (NIR + RedEdge)
        
        More sensitive to chlorophyll content than NDVI
        
        Args:
            nir_band: Near-infrared band
            red_edge_band: Red edge band
            epsilon: Small value to avoid division by zero
        
        Returns:
            NDRE array
        """
        nir = nir_band.astype(np.float32)
        red_edge = red_edge_band.astype(np.float32)
        
        numerator = nir - red_edge
        denominator = nir + red_edge + epsilon
        
        ndre = numerator / denominator
        ndre = np.clip(ndre, -1, 1)
        
        return ndre
    
    def calculate_evi(
        self,
        nir_band: np.ndarray,
        red_band: np.ndarray,
        blue_band: np.ndarray,
        G: float = 2.5,
        C1: float = 6.0,
        C2: float = 7.5,
        L: float = 1.0
    ) -> np.ndarray:
        """
        Calculate Enhanced Vegetation Index (EVI)
        EVI = G * ((NIR - Red) / (NIR + C1*Red - C2*Blue + L))
        
        Better for high biomass areas than NDVI
        
        Args:
            nir_band: Near-infrared band
            red_band: Red band
            blue_band: Blue band
            G: Gain factor
            C1, C2: Coefficients for atmospheric resistance
            L: Canopy background adjustment
        
        Returns:
            EVI array
        """
        nir = nir_band.astype(np.float32)
        red = red_band.astype(np.float32)
        blue = blue_band.astype(np.float32)
        
        numerator = nir - red
        denominator = nir + C1 * red - C2 * blue + L
        
        # Avoid division by zero
        denominator = np.where(np.abs(denominator) < 1e-10, 1e-10, denominator)
        
        evi = G * (numerator / denominator)
        evi = np.clip(evi, -1, 3)
        
        return evi
    
    def calculate_savi(
        self,
        nir_band: np.ndarray,
        red_band: np.ndarray,
        L: float = 0.5
    ) -> np.ndarray:
        """
        Calculate Soil Adjusted Vegetation Index (SAVI)
        SAVI = ((NIR - Red) / (NIR + Red + L)) * (1 + L)
        
        Minimizes soil brightness influences
        
        Args:
            nir_band: Near-infrared band
            red_band: Red band
            L: Soil brightness correction factor (0.5 for intermediate vegetation)
        
        Returns:
            SAVI array
        """
        nir = nir_band.astype(np.float32)
        red = red_band.astype(np.float32)
        
        numerator = nir - red
        denominator = nir + red + L
        
        denominator = np.where(np.abs(denominator) < 1e-10, 1e-10, denominator)
        
        savi = (numerator / denominator) * (1 + L)
        savi = np.clip(savi, -1, 1)
        
        return savi
    
    def calculate_gndvi(
        self,
        nir_band: np.ndarray,
        green_band: np.ndarray,
        epsilon: float = 1e-10
    ) -> np.ndarray:
        """
        Calculate Green Normalized Difference Vegetation Index (GNDVI)
        GNDVI = (NIR - Green) / (NIR + Green)
        
        More sensitive to chlorophyll concentration
        
        Args:
            nir_band: Near-infrared band
            green_band: Green band
            epsilon: Small value to avoid division by zero
        
        Returns:
            GNDVI array
        """
        nir = nir_band.astype(np.float32)
        green = green_band.astype(np.float32)
        
        numerator = nir - green
        denominator = nir + green + epsilon
        
        gndvi = numerator / denominator
        gndvi = np.clip(gndvi, -1, 1)
        
        return gndvi
    
    def calculate_all_indices(
        self,
        bands: Dict[str, np.ndarray]
    ) -> Dict[str, np.ndarray]:
        """
        Calculate all available vegetation indices
        
        Args:
            bands: Dictionary with band names as keys and arrays as values
                   Expected keys: 'nir', 'red', 'green', 'blue', 'red_edge' (optional)
        
        Returns:
            Dictionary with index names and arrays
        """
        indices = {}
        
        # NDVI (requires NIR and Red)
        if 'nir' in bands and 'red' in bands:
            indices['ndvi'] = self.calculate_ndvi(bands['nir'], bands['red'])
            logger.debug("Calculated NDVI")
        
        # NDRE (requires NIR and Red Edge)
        if 'nir' in bands and 'red_edge' in bands:
            indices['ndre'] = self.calculate_ndre(bands['nir'], bands['red_edge'])
            logger.debug("Calculated NDRE")
        
        # EVI (requires NIR, Red, and Blue)
        if 'nir' in bands and 'red' in bands and 'blue' in bands:
            indices['evi'] = self.calculate_evi(bands['nir'], bands['red'], bands['blue'])
            logger.debug("Calculated EVI")
        
        # SAVI (requires NIR and Red)
        if 'nir' in bands and 'red' in bands:
            indices['savi'] = self.calculate_savi(bands['nir'], bands['red'])
            logger.debug("Calculated SAVI")
        
        # GNDVI (requires NIR and Green)
        if 'nir' in bands and 'green' in bands:
            indices['gndvi'] = self.calculate_gndvi(bands['nir'], bands['green'])
            logger.debug("Calculated GNDVI")
        
        return indices
    
    def classify_health(
        self,
        ndvi: np.ndarray,
        thresholds: Optional[Dict[str, float]] = None
    ) -> np.ndarray:
        """
        Classify vegetation health based on NDVI values
        
        Args:
            ndvi: NDVI array
            thresholds: Custom thresholds (default from config)
        
        Returns:
            Classification array (0: bare soil, 1: unhealthy, 2: moderate, 3: healthy)
        """
        if thresholds is None:
            thresholds = {
                'bare_soil': 0.2,
                'unhealthy': self.config.NDVI_ALERT_THRESHOLD,
                'moderate': self.config.NDVI_MODERATE_MIN,
                'healthy': self.config.NDVI_HEALTHY_MIN
            }
        
        classification = np.zeros_like(ndvi, dtype=np.uint8)
        
        # 0: Bare soil or water (NDVI < 0.2)
        classification[ndvi < thresholds['bare_soil']] = 0
        
        # 1: Unhealthy vegetation (0.2 <= NDVI < 0.3)
        classification[(ndvi >= thresholds['bare_soil']) & 
                      (ndvi < thresholds['unhealthy'])] = 1
        
        # 2: Moderate vegetation (0.3 <= NDVI < 0.6)
        classification[(ndvi >= thresholds['unhealthy']) & 
                      (ndvi < thresholds['healthy'])] = 2
        
        # 3: Healthy vegetation (NDVI >= 0.6)
        classification[ndvi >= thresholds['healthy']] = 3
        
        return classification
    
    def create_ndvi_colormap(
        self,
        ndvi: np.ndarray,
        colormap: str = 'RdYlGn'
    ) -> np.ndarray:
        """
        Create colored visualization of NDVI
        
        Args:
            ndvi: NDVI array
            colormap: Colormap name ('RdYlGn', 'viridis', 'jet')
        
        Returns:
            RGB image
        """
        # Normalize NDVI to 0-255 range
        ndvi_normalized = ((ndvi + 1) / 2 * 255).astype(np.uint8)
        
        # Apply colormap
        if colormap == 'RdYlGn':
            # Red-Yellow-Green colormap (custom for vegetation)
            colored = cv2.applyColorMap(ndvi_normalized, cv2.COLORMAP_RdYlGn)
        elif colormap == 'viridis':
            colored = cv2.applyColorMap(ndvi_normalized, cv2.COLORMAP_VIRIDIS)
        elif colormap == 'jet':
            colored = cv2.applyColorMap(ndvi_normalized, cv2.COLORMAP_JET)
        else:
            colored = cv2.applyColorMap(ndvi_normalized, cv2.COLORMAP_JET)
        
        # Convert BGR to RGB
        colored = cv2.cvtColor(colored, cv2.COLOR_BGR2RGB)
        
        return colored
    
    def detect_stress_areas(
        self,
        ndvi: np.ndarray,
        threshold: Optional[float] = None,
        min_area: int = 100
    ) -> Tuple[np.ndarray, list]:
        """
        Detect areas with vegetation stress (low NDVI)
        
        Args:
            ndvi: NDVI array
            threshold: NDVI threshold for stress detection
            min_area: Minimum area in pixels for stress region
        
        Returns:
            Tuple of (stress mask, list of stress region contours)
        """
        threshold = threshold or self.config.NDVI_ALERT_THRESHOLD
        
        # Create binary mask for stressed areas
        stress_mask = (ndvi < threshold).astype(np.uint8)
        
        # Remove small regions
        kernel = np.ones((5, 5), np.uint8)
        stress_mask = cv2.morphologyEx(stress_mask, cv2.MORPH_OPEN, kernel)
        stress_mask = cv2.morphologyEx(stress_mask, cv2.MORPH_CLOSE, kernel)
        
        # Find contours
        contours, _ = cv2.findContours(
            stress_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )
        
        # Filter by area
        stress_regions = []
        for contour in contours:
            area = cv2.contourArea(contour)
            if area >= min_area:
                stress_regions.append(contour)
        
        logger.info(f"Detected {len(stress_regions)} stress regions")
        
        return stress_mask, stress_regions
    
    def calculate_statistics(
        self,
        ndvi: np.ndarray,
        mask: Optional[np.ndarray] = None
    ) -> Dict[str, float]:
        """
        Calculate NDVI statistics for a region
        
        Args:
            ndvi: NDVI array
            mask: Optional mask to limit calculation to specific region
        
        Returns:
            Dictionary with statistics
        """
        if mask is not None:
            ndvi_masked = ndvi[mask > 0]
        else:
            ndvi_masked = ndvi.flatten()
        
        # Remove invalid values
        ndvi_masked = ndvi_masked[~np.isnan(ndvi_masked)]
        
        if len(ndvi_masked) == 0:
            return {}
        
        stats = {
            'mean': float(np.mean(ndvi_masked)),
            'median': float(np.median(ndvi_masked)),
            'std': float(np.std(ndvi_masked)),
            'min': float(np.min(ndvi_masked)),
            'max': float(np.max(ndvi_masked)),
            'q25': float(np.percentile(ndvi_masked, 25)),
            'q75': float(np.percentile(ndvi_masked, 75))
        }
        
        return stats
    
    def save_ndvi(
        self,
        ndvi: np.ndarray,
        output_path: Union[str, Path],
        metadata: Optional[Dict] = None
    ):
        """
        Save NDVI array to file
        
        Args:
            ndvi: NDVI array
            output_path: Output file path
            metadata: Optional metadata to save
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Save as numpy array
        if output_path.suffix == '.npy':
            np.save(output_path, ndvi)
        
        # Save as GeoTIFF
        elif output_path.suffix in ['.tif', '.tiff']:
            import rasterio
            with rasterio.open(
                output_path, 'w',
                driver='GTiff',
                height=ndvi.shape[0],
                width=ndvi.shape[1],
                count=1,
                dtype=ndvi.dtype
            ) as dst:
                dst.write(ndvi, 1)
        
        # Save as colored image
        else:
            colored = self.create_ndvi_colormap(ndvi)
            cv2.imwrite(str(output_path), cv2.cvtColor(colored, cv2.COLOR_RGB2BGR))
        
        logger.info(f"Saved NDVI to: {output_path}")


def main():
    """Example usage"""
    calculator = NDVICalculator()
    
    # Create sample bands (replace with actual data)
    height, width = 1000, 1000
    nir_band = np.random.rand(height, width) * 0.8 + 0.2
    red_band = np.random.rand(height, width) * 0.4
    green_band = np.random.rand(height, width) * 0.3
    blue_band = np.random.rand(height, width) * 0.2
    
    # Calculate NDVI
    ndvi = calculator.calculate_ndvi(nir_band, red_band)
    print(f"NDVI range: {ndvi.min():.3f} to {ndvi.max():.3f}")
    
    # Calculate all indices
    bands = {
        'nir': nir_band,
        'red': red_band,
        'green': green_band,
        'blue': blue_band
    }
    indices = calculator.calculate_all_indices(bands)
    print(f"Calculated {len(indices)} vegetation indices")
    
    # Classify health
    classification = calculator.classify_health(ndvi)
    print(f"Health classes: {np.unique(classification)}")
    
    # Detect stress areas
    stress_mask, stress_regions = calculator.detect_stress_areas(ndvi)
    print(f"Found {len(stress_regions)} stress regions")
    
    # Calculate statistics
    stats = calculator.calculate_statistics(ndvi)
    print(f"NDVI statistics: {stats}")


if __name__ == '__main__':
    main()
