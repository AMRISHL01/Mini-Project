"""
Geo-referencing Module
Handles GPS tagging, GCP-based georeferencing, and coordinate transformations
"""

import numpy as np
from pathlib import Path
from typing import List, Tuple, Optional, Dict, Union
from loguru import logger
import json

try:
    import rasterio
    from rasterio.transform import from_bounds, from_gcps
    from rasterio.control import GroundControlPoint
    from rasterio.warp import calculate_default_transform, reproject, Resampling
    from rasterio.crs import CRS
    RASTERIO_AVAILABLE = True
except ImportError:
    RASTERIO_AVAILABLE = False
    logger.warning("rasterio not installed. Geo-referencing features limited.")

try:
    from pyproj import Transformer
    PYPROJ_AVAILABLE = True
except ImportError:
    PYPROJ_AVAILABLE = False
    logger.warning("pyproj not installed. Coordinate transformation limited.")


class GeoReferencer:
    """
    Geo-reference images using GPS tags or Ground Control Points
    """
    
    def __init__(self):
        self.default_crs = 'EPSG:4326'  # WGS84
    
    def georeference_with_bounds(
        self,
        image_path: Union[str, Path],
        output_path: Union[str, Path],
        bounds: Tuple[float, float, float, float],
        crs: str = 'EPSG:4326'
    ):
        """
        Geo-reference image using bounding box coordinates
        
        Args:
            image_path: Path to input image
            output_path: Path to output GeoTIFF
            bounds: (west, south, east, north) coordinates
            crs: Coordinate reference system
        """
        if not RASTERIO_AVAILABLE:
            logger.error("rasterio not available")
            return
        
        image_path = Path(image_path)
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Read image
        with rasterio.open(image_path) as src:
            image = src.read()
            
            # Calculate transform from bounds
            transform = from_bounds(
                bounds[0], bounds[1], bounds[2], bounds[3],
                src.width, src.height
            )
            
            # Write georeferenced image
            with rasterio.open(
                output_path, 'w',
                driver='GTiff',
                height=src.height,
                width=src.width,
                count=src.count,
                dtype=src.dtypes[0],
                crs=crs,
                transform=transform
            ) as dst:
                dst.write(image)
        
        logger.info(f"Georeferenced image saved to: {output_path}")
    
    def georeference_with_gcps(
        self,
        image_path: Union[str, Path],
        output_path: Union[str, Path],
        gcps: List[Dict],
        crs: str = 'EPSG:4326'
    ):
        """
        Geo-reference image using Ground Control Points
        
        Args:
            image_path: Path to input image
            output_path: Path to output GeoTIFF
            gcps: List of GCP dictionaries with keys: 'row', 'col', 'x', 'y', 'z' (optional)
            crs: Coordinate reference system
        """
        if not RASTERIO_AVAILABLE:
            logger.error("rasterio not available")
            return
        
        image_path = Path(image_path)
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Convert GCP dictionaries to GroundControlPoint objects
        gcp_objects = []
        for gcp in gcps:
            gcp_objects.append(
                GroundControlPoint(
                    row=gcp['row'],
                    col=gcp['col'],
                    x=gcp['x'],
                    y=gcp['y'],
                    z=gcp.get('z', 0.0)
                )
            )
        
        logger.info(f"Using {len(gcp_objects)} ground control points")
        
        # Read image
        with rasterio.open(image_path) as src:
            image = src.read()
            
            # Calculate transform from GCPs
            transform = from_gcps(gcp_objects)
            
            # Write georeferenced image
            with rasterio.open(
                output_path, 'w',
                driver='GTiff',
                height=src.height,
                width=src.width,
                count=src.count,
                dtype=src.dtypes[0],
                crs=crs,
                transform=transform
            ) as dst:
                dst.write(image)
                dst.gcps = (gcp_objects, CRS.from_string(crs))
        
        logger.info(f"Georeferenced image with GCPs saved to: {output_path}")
    
    def reproject_image(
        self,
        input_path: Union[str, Path],
        output_path: Union[str, Path],
        target_crs: str,
        resampling_method: str = 'bilinear'
    ):
        """
        Reproject image to different coordinate system
        
        Args:
            input_path: Path to input GeoTIFF
            output_path: Path to output GeoTIFF
            target_crs: Target coordinate reference system
            resampling_method: Resampling method ('nearest', 'bilinear', 'cubic', 'lanczos')
        """
        if not RASTERIO_AVAILABLE:
            logger.error("rasterio not available")
            return
        
        resampling_map = {
            'nearest': Resampling.nearest,
            'bilinear': Resampling.bilinear,
            'cubic': Resampling.cubic,
            'lanczos': Resampling.lanczos
        }
        
        resampling = resampling_map.get(resampling_method, Resampling.bilinear)
        
        with rasterio.open(input_path) as src:
            # Calculate transform and dimensions for target CRS
            transform, width, height = calculate_default_transform(
                src.crs, target_crs, src.width, src.height, *src.bounds
            )
            
            # Update metadata
            kwargs = src.meta.copy()
            kwargs.update({
                'crs': target_crs,
                'transform': transform,
                'width': width,
                'height': height
            })
            
            # Reproject
            with rasterio.open(output_path, 'w', **kwargs) as dst:
                for i in range(1, src.count + 1):
                    reproject(
                        source=rasterio.band(src, i),
                        destination=rasterio.band(dst, i),
                        src_transform=src.transform,
                        src_crs=src.crs,
                        dst_transform=transform,
                        dst_crs=target_crs,
                        resampling=resampling
                    )
        
        logger.info(f"Reprojected image to {target_crs}: {output_path}")
    
    def extract_gps_from_exif(self, image_path: Union[str, Path]) -> Optional[Dict]:
        """
        Extract GPS coordinates from image EXIF data
        
        Args:
            image_path: Path to image
        
        Returns:
            Dictionary with GPS coordinates or None
        """
        try:
            from PIL import Image
            from PIL.ExifTags import TAGS, GPSTAGS
        except ImportError:
            logger.error("Pillow not installed")
            return None
        
        image = Image.open(image_path)
        exif_data = image._getexif()
        
        if not exif_data:
            logger.warning(f"No EXIF data found in {image_path}")
            return None
        
        gps_info = {}
        
        for tag, value in exif_data.items():
            tag_name = TAGS.get(tag, tag)
            
            if tag_name == 'GPSInfo':
                for gps_tag in value:
                    gps_tag_name = GPSTAGS.get(gps_tag, gps_tag)
                    gps_info[gps_tag_name] = value[gps_tag]
        
        if not gps_info:
            logger.warning(f"No GPS data found in {image_path}")
            return None
        
        # Convert GPS data to decimal degrees
        def convert_to_degrees(value):
            d, m, s = value
            return d + (m / 60.0) + (s / 3600.0)
        
        try:
            lat = convert_to_degrees(gps_info['GPSLatitude'])
            if gps_info['GPSLatitudeRef'] == 'S':
                lat = -lat
            
            lon = convert_to_degrees(gps_info['GPSLongitude'])
            if gps_info['GPSLongitudeRef'] == 'W':
                lon = -lon
            
            alt = gps_info.get('GPSAltitude', 0)
            
            return {
                'latitude': lat,
                'longitude': lon,
                'altitude': alt
            }
        except Exception as e:
            logger.error(f"Failed to parse GPS data: {e}")
            return None
    
    def transform_coordinates(
        self,
        coords: List[Tuple[float, float]],
        source_crs: str,
        target_crs: str
    ) -> List[Tuple[float, float]]:
        """
        Transform coordinates between coordinate systems
        
        Args:
            coords: List of (x, y) coordinate tuples
            source_crs: Source CRS (e.g., 'EPSG:4326')
            target_crs: Target CRS (e.g., 'EPSG:3857')
        
        Returns:
            List of transformed coordinates
        """
        if not PYPROJ_AVAILABLE:
            logger.error("pyproj not available")
            return coords
        
        transformer = Transformer.from_crs(source_crs, target_crs, always_xy=True)
        
        transformed = []
        for x, y in coords:
            x_new, y_new = transformer.transform(x, y)
            transformed.append((x_new, y_new))
        
        return transformed
    
    def create_mosaic(
        self,
        image_paths: List[Union[str, Path]],
        output_path: Union[str, Path],
        method: str = 'first'
    ):
        """
        Create mosaic from multiple georeferenced images
        
        Args:
            image_paths: List of georeferenced image paths
            output_path: Path to output mosaic
            method: Mosaic method ('first', 'last', 'min', 'max', 'mean')
        """
        if not RASTERIO_AVAILABLE:
            logger.error("rasterio not available")
            return
        
        from rasterio.merge import merge
        
        # Open all images
        src_files = [rasterio.open(path) for path in image_paths]
        
        # Merge
        mosaic, out_transform = merge(src_files, method=method)
        
        # Get metadata from first image
        out_meta = src_files[0].meta.copy()
        out_meta.update({
            'driver': 'GTiff',
            'height': mosaic.shape[1],
            'width': mosaic.shape[2],
            'transform': out_transform
        })
        
        # Write mosaic
        with rasterio.open(output_path, 'w', **out_meta) as dst:
            dst.write(mosaic)
        
        # Close source files
        for src in src_files:
            src.close()
        
        logger.info(f"Created mosaic from {len(image_paths)} images: {output_path}")
    
    def calculate_image_bounds(
        self,
        image_path: Union[str, Path]
    ) -> Optional[Tuple[float, float, float, float]]:
        """
        Calculate geographic bounds of georeferenced image
        
        Args:
            image_path: Path to georeferenced image
        
        Returns:
            Tuple of (west, south, east, north) or None
        """
        if not RASTERIO_AVAILABLE:
            logger.error("rasterio not available")
            return None
        
        with rasterio.open(image_path) as src:
            bounds = src.bounds
            return (bounds.left, bounds.bottom, bounds.right, bounds.top)
    
    def save_gcps_to_file(
        self,
        gcps: List[Dict],
        output_path: Union[str, Path]
    ):
        """
        Save GCPs to JSON file
        
        Args:
            gcps: List of GCP dictionaries
            output_path: Path to output JSON file
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w') as f:
            json.dump(gcps, f, indent=2)
        
        logger.info(f"Saved {len(gcps)} GCPs to {output_path}")
    
    def load_gcps_from_file(
        self,
        input_path: Union[str, Path]
    ) -> List[Dict]:
        """
        Load GCPs from JSON file
        
        Args:
            input_path: Path to GCP JSON file
        
        Returns:
            List of GCP dictionaries
        """
        with open(input_path, 'r') as f:
            gcps = json.load(f)
        
        logger.info(f"Loaded {len(gcps)} GCPs from {input_path}")
        return gcps


def main():
    """Example usage"""
    georef = GeoReferencer()
    
    # Example 1: Georeference with bounds
    bounds = (-122.5, 37.7, -122.3, 37.9)  # San Francisco area
    # georef.georeference_with_bounds(
    #     'data/raw_images/field.jpg',
    #     'data/processed/field_georef.tif',
    #     bounds
    # )
    
    # Example 2: Georeference with GCPs
    gcps = [
        {'row': 0, 'col': 0, 'x': -122.5, 'y': 37.9, 'z': 0},
        {'row': 0, 'col': 1000, 'x': -122.3, 'y': 37.9, 'z': 0},
        {'row': 1000, 'col': 0, 'x': -122.5, 'y': 37.7, 'z': 0},
        {'row': 1000, 'col': 1000, 'x': -122.3, 'y': 37.7, 'z': 0}
    ]
    
    # georef.georeference_with_gcps(
    #     'data/raw_images/field.jpg',
    #     'data/processed/field_georef_gcp.tif',
    #     gcps
    # )
    
    # Example 3: Transform coordinates
    coords = [(-122.4194, 37.7749)]  # San Francisco
    transformed = georef.transform_coordinates(
        coords,
        'EPSG:4326',  # WGS84
        'EPSG:3857'   # Web Mercator
    )
    print(f"Transformed coordinates: {transformed}")


if __name__ == '__main__':
    main()
