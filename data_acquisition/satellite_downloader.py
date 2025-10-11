"""
Satellite Imagery Downloader
Supports Sentinel-2, Landsat, and Google Earth Engine
"""

import os
from pathlib import Path
from typing import List, Tuple, Optional, Dict
from datetime import datetime, timedelta
import numpy as np
from loguru import logger

try:
    from sentinelhub import (
        SHConfig, BBox, CRS, DataCollection, SentinelHubRequest,
        MimeType, bbox_to_dimensions
    )
    SENTINELHUB_AVAILABLE = True
except ImportError:
    SENTINELHUB_AVAILABLE = False
    logger.warning("sentinelhub not installed")

try:
    import ee
    EARTHENGINE_AVAILABLE = True
except ImportError:
    EARTHENGINE_AVAILABLE = False
    logger.warning("earthengine-api not installed")

from config import Config


class SentinelDownloader:
    """
    Download Sentinel-2 satellite imagery using Sentinel Hub API
    """
    
    def __init__(self):
        self.config = Config()
        
        if not SENTINELHUB_AVAILABLE:
            logger.error("Sentinel Hub library not available")
            return
        
        # Configure Sentinel Hub
        self.sh_config = SHConfig()
        self.sh_config.sh_client_id = self.config.SENTINEL_HUB_CLIENT_ID
        self.sh_config.sh_client_secret = self.config.SENTINEL_HUB_CLIENT_SECRET
        self.sh_config.instance_id = self.config.SENTINEL_HUB_INSTANCE_ID
        
        if not all([self.sh_config.sh_client_id, self.sh_config.sh_client_secret]):
            logger.warning("Sentinel Hub credentials not configured")
    
    def download_area(
        self,
        bbox: List[float],
        date_range: Tuple[str, str],
        resolution: int = 10,
        output_dir: Optional[Path] = None,
        bands: Optional[List[str]] = None
    ) -> List[str]:
        """
        Download Sentinel-2 imagery for specified area and date range
        
        Args:
            bbox: Bounding box [lon_min, lat_min, lon_max, lat_max]
            date_range: Tuple of (start_date, end_date) in 'YYYY-MM-DD' format
            resolution: Spatial resolution in meters (10, 20, or 60)
            output_dir: Directory to save images
            bands: List of bands to download (default: RGB + NIR)
        
        Returns:
            List of downloaded image paths
        """
        if not SENTINELHUB_AVAILABLE:
            logger.error("Sentinel Hub not available")
            return []
        
        output_dir = output_dir or self.config.RAW_IMAGES_DIR / 'sentinel2'
        output_dir.mkdir(parents=True, exist_ok=True)
        
        bands = bands or ['B04', 'B03', 'B02', 'B08']  # RGB + NIR
        
        # Create bounding box
        bbox_coords = BBox(bbox=bbox, crs=CRS.WGS84)
        bbox_size = bbox_to_dimensions(bbox_coords, resolution=resolution)
        
        logger.info(f"Downloading Sentinel-2 for bbox {bbox}, dates {date_range}")
        logger.info(f"Image size: {bbox_size}")
        
        # Create evalscript for band selection
        evalscript = self._create_evalscript(bands)
        
        # Create request
        request = SentinelHubRequest(
            evalscript=evalscript,
            input_data=[
                SentinelHubRequest.input_data(
                    data_collection=DataCollection.SENTINEL2_L2A,
                    time_interval=date_range,
                    maxcc=0.3  # Max cloud coverage 30%
                )
            ],
            responses=[
                SentinelHubRequest.output_response('default', MimeType.TIFF)
            ],
            bbox=bbox_coords,
            size=bbox_size,
            config=self.sh_config
        )
        
        # Download
        try:
            images = request.get_data()
            
            downloaded_paths = []
            for i, image in enumerate(images):
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"sentinel2_{timestamp}_{i}.tif"
                output_path = output_dir / filename
                
                # Save image
                import rasterio
                from rasterio.transform import from_bounds
                
                transform = from_bounds(
                    bbox[0], bbox[1], bbox[2], bbox[3],
                    image.shape[1], image.shape[0]
                )
                
                with rasterio.open(
                    output_path, 'w',
                    driver='GTiff',
                    height=image.shape[0],
                    width=image.shape[1],
                    count=image.shape[2],
                    dtype=image.dtype,
                    crs='EPSG:4326',
                    transform=transform
                ) as dst:
                    for band_idx in range(image.shape[2]):
                        dst.write(image[:, :, band_idx], band_idx + 1)
                
                downloaded_paths.append(str(output_path))
                logger.info(f"Saved: {output_path}")
            
            return downloaded_paths
            
        except Exception as e:
            logger.error(f"Failed to download Sentinel-2 imagery: {e}")
            return []
    
    def _create_evalscript(self, bands: List[str]) -> str:
        """Create evalscript for Sentinel Hub API"""
        band_list = ', '.join([f'"{band}"' for band in bands])
        
        evalscript = f"""
        //VERSION=3
        function setup() {{
            return {{
                input: [{{
                    bands: [{band_list}]
                }}],
                output: {{
                    bands: {len(bands)},
                    sampleType: "UINT16"
                }}
            }};
        }}
        
        function evaluatePixel(sample) {{
            return [{', '.join([f'sample.{band}' for band in bands])}];
        }}
        """
        return evalscript


class LandsatDownloader:
    """
    Download Landsat imagery using Google Earth Engine or USGS API
    """
    
    def __init__(self):
        self.config = Config()
    
    def download_area(
        self,
        bbox: List[float],
        date_range: Tuple[str, str],
        output_dir: Optional[Path] = None,
        satellite: str = 'LANDSAT_8'
    ) -> List[str]:
        """
        Download Landsat imagery
        
        Args:
            bbox: Bounding box [lon_min, lat_min, lon_max, lat_max]
            date_range: Tuple of (start_date, end_date)
            output_dir: Directory to save images
            satellite: Landsat satellite ('LANDSAT_8', 'LANDSAT_9')
        
        Returns:
            List of downloaded image paths
        """
        output_dir = output_dir or self.config.RAW_IMAGES_DIR / 'landsat'
        output_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"Downloading {satellite} for bbox {bbox}, dates {date_range}")
        
        # Implementation would use USGS M2M API or Earth Engine
        # For now, returning placeholder
        logger.warning("Landsat download not fully implemented. Use Earth Engine downloader.")
        return []


class EarthEngineDownloader:
    """
    Download satellite imagery using Google Earth Engine
    Supports multiple satellite sources
    """
    
    def __init__(self):
        self.config = Config()
        self.initialized = False
        
        if not EARTHENGINE_AVAILABLE:
            logger.error("Earth Engine library not available")
            return
        
        self._initialize_ee()
    
    def _initialize_ee(self):
        """Initialize Earth Engine with service account"""
        try:
            if self.config.EARTH_ENGINE_SERVICE_ACCOUNT and self.config.EARTH_ENGINE_PRIVATE_KEY:
                credentials = ee.ServiceAccountCredentials(
                    self.config.EARTH_ENGINE_SERVICE_ACCOUNT,
                    self.config.EARTH_ENGINE_PRIVATE_KEY
                )
                ee.Initialize(credentials)
            else:
                ee.Initialize()
            
            self.initialized = True
            logger.info("Earth Engine initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize Earth Engine: {e}")
            logger.info("Run 'earthengine authenticate' to set up credentials")
    
    def download_sentinel2(
        self,
        bbox: List[float],
        date_range: Tuple[str, str],
        output_dir: Optional[Path] = None,
        max_cloud_cover: float = 30.0
    ) -> List[str]:
        """
        Download Sentinel-2 imagery using Earth Engine
        
        Args:
            bbox: Bounding box [lon_min, lat_min, lon_max, lat_max]
            date_range: Tuple of (start_date, end_date)
            output_dir: Directory to save images
            max_cloud_cover: Maximum cloud cover percentage
        
        Returns:
            List of downloaded image paths
        """
        if not self.initialized:
            logger.error("Earth Engine not initialized")
            return []
        
        output_dir = output_dir or self.config.RAW_IMAGES_DIR / 'sentinel2_ee'
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Define area of interest
        aoi = ee.Geometry.Rectangle(bbox)
        
        # Load Sentinel-2 collection
        collection = (ee.ImageCollection('COPERNICUS/S2_SR')
                     .filterBounds(aoi)
                     .filterDate(date_range[0], date_range[1])
                     .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', max_cloud_cover)))
        
        # Get collection info
        count = collection.size().getInfo()
        logger.info(f"Found {count} Sentinel-2 images")
        
        if count == 0:
            logger.warning("No images found for specified criteria")
            return []
        
        # Get median composite
        composite = collection.median().clip(aoi)
        
        # Select bands (RGB + NIR + SWIR)
        bands = ['B4', 'B3', 'B2', 'B8', 'B11', 'B12']
        composite = composite.select(bands)
        
        # Export (this creates a task, actual download requires manual trigger or Drive API)
        task = ee.batch.Export.image.toDrive(
            image=composite,
            description='sentinel2_composite',
            folder='earth_engine_exports',
            scale=10,
            region=aoi,
            maxPixels=1e13
        )
        
        task.start()
        logger.info(f"Export task started: {task.id}")
        logger.info("Check Google Drive 'earth_engine_exports' folder for downloaded images")
        
        return []
    
    def download_landsat(
        self,
        bbox: List[float],
        date_range: Tuple[str, str],
        output_dir: Optional[Path] = None,
        satellite: str = 'LANDSAT_8'
    ) -> List[str]:
        """
        Download Landsat imagery using Earth Engine
        
        Args:
            bbox: Bounding box [lon_min, lat_min, lon_max, lat_max]
            date_range: Tuple of (start_date, end_date)
            output_dir: Directory to save images
            satellite: 'LANDSAT_8' or 'LANDSAT_9'
        
        Returns:
            List of downloaded image paths
        """
        if not self.initialized:
            logger.error("Earth Engine not initialized")
            return []
        
        output_dir = output_dir or self.config.RAW_IMAGES_DIR / 'landsat_ee'
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Define area of interest
        aoi = ee.Geometry.Rectangle(bbox)
        
        # Collection mapping
        collection_map = {
            'LANDSAT_8': 'LANDSAT/LC08/C02/T1_L2',
            'LANDSAT_9': 'LANDSAT/LC09/C02/T1_L2'
        }
        
        collection_name = collection_map.get(satellite, collection_map['LANDSAT_8'])
        
        # Load collection
        collection = (ee.ImageCollection(collection_name)
                     .filterBounds(aoi)
                     .filterDate(date_range[0], date_range[1])
                     .filter(ee.Filter.lt('CLOUD_COVER', 30)))
        
        count = collection.size().getInfo()
        logger.info(f"Found {count} {satellite} images")
        
        if count == 0:
            logger.warning("No images found")
            return []
        
        # Get median composite
        composite = collection.median().clip(aoi)
        
        # Select bands
        bands = ['SR_B4', 'SR_B3', 'SR_B2', 'SR_B5', 'SR_B6', 'SR_B7']
        composite = composite.select(bands)
        
        # Export
        task = ee.batch.Export.image.toDrive(
            image=composite,
            description=f'{satellite.lower()}_composite',
            folder='earth_engine_exports',
            scale=30,
            region=aoi,
            maxPixels=1e13
        )
        
        task.start()
        logger.info(f"Export task started: {task.id}")
        
        return []
    
    def calculate_ndvi_timeseries(
        self,
        bbox: List[float],
        date_range: Tuple[str, str],
        interval_days: int = 7
    ) -> Dict:
        """
        Calculate NDVI time series for monitoring crop health
        
        Args:
            bbox: Bounding box
            date_range: Date range
            interval_days: Interval between measurements
        
        Returns:
            Dictionary with dates and NDVI values
        """
        if not self.initialized:
            logger.error("Earth Engine not initialized")
            return {}
        
        aoi = ee.Geometry.Rectangle(bbox)
        
        # Load Sentinel-2 collection
        collection = (ee.ImageCollection('COPERNICUS/S2_SR')
                     .filterBounds(aoi)
                     .filterDate(date_range[0], date_range[1])
                     .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 20)))
        
        # Calculate NDVI
        def add_ndvi(image):
            ndvi = image.normalizedDifference(['B8', 'B4']).rename('NDVI')
            return image.addBands(ndvi)
        
        collection_ndvi = collection.map(add_ndvi)
        
        # Get time series
        def get_ndvi_stats(image):
            stats = image.select('NDVI').reduceRegion(
                reducer=ee.Reducer.mean(),
                geometry=aoi,
                scale=10,
                maxPixels=1e9
            )
            return ee.Feature(None, {
                'date': image.date().format('YYYY-MM-dd'),
                'ndvi': stats.get('NDVI')
            })
        
        ndvi_timeseries = collection_ndvi.map(get_ndvi_stats)
        
        # Get results
        results = ndvi_timeseries.getInfo()
        
        timeseries_data = {
            'dates': [],
            'ndvi_values': []
        }
        
        for feature in results['features']:
            props = feature['properties']
            if props.get('ndvi') is not None:
                timeseries_data['dates'].append(props['date'])
                timeseries_data['ndvi_values'].append(props['ndvi'])
        
        logger.info(f"Retrieved {len(timeseries_data['dates'])} NDVI measurements")
        return timeseries_data


def main():
    """Example usage"""
    
    # Example bounding box (San Francisco Bay Area)
    bbox = [-122.5, 37.7, -122.3, 37.9]
    date_range = ('2025-09-01', '2025-10-01')
    
    # Sentinel-2 download
    sentinel = SentinelDownloader()
    sentinel_images = sentinel.download_area(bbox, date_range)
    
    # Earth Engine download
    ee_downloader = EarthEngineDownloader()
    ee_downloader.download_sentinel2(bbox, date_range)
    
    # NDVI time series
    ndvi_data = ee_downloader.calculate_ndvi_timeseries(bbox, date_range)
    print(f"NDVI time series: {len(ndvi_data.get('dates', []))} points")


if __name__ == '__main__':
    main()
