"""
Image Tiler
Splits large images into smaller tiles for model inference
"""

import numpy as np
from pathlib import Path
from typing import List, Tuple, Optional, Union, Dict
from loguru import logger
import cv2
import json

from config import Config


class ImageTiler:
    """
    Split large images into tiles and reconstruct predictions
    Handles overlapping tiles to avoid edge artifacts
    """
    
    def __init__(self, tile_size: Optional[int] = None, overlap: Optional[float] = None):
        """
        Initialize tiler
        
        Args:
            tile_size: Size of tiles in pixels (default from config)
            overlap: Overlap ratio between tiles (default from config)
        """
        self.config = Config()
        self.tile_size = tile_size or self.config.TILE_SIZE
        self.overlap = overlap or self.config.TILE_OVERLAP
        self.stride = int(self.tile_size * (1 - self.overlap))
    
    def create_tiles(
        self,
        image: np.ndarray,
        return_positions: bool = True
    ) -> Union[List[np.ndarray], Tuple[List[np.ndarray], List[Dict]]]:
        """
        Split image into overlapping tiles
        
        Args:
            image: Input image (H, W, C) or (H, W)
            return_positions: Whether to return tile positions
        
        Returns:
            List of tiles, optionally with position information
        """
        height, width = image.shape[:2]
        
        tiles = []
        positions = []
        
        # Calculate number of tiles
        n_rows = (height - self.tile_size) // self.stride + 1
        n_cols = (width - self.tile_size) // self.stride + 1
        
        # Handle edge cases
        if height < self.tile_size:
            n_rows = 1
        if width < self.tile_size:
            n_cols = 1
        
        logger.info(f"Creating {n_rows}x{n_cols} = {n_rows*n_cols} tiles from image {height}x{width}")
        
        for row in range(n_rows):
            for col in range(n_cols):
                # Calculate tile boundaries
                y_start = row * self.stride
                x_start = col * self.stride
                
                y_end = min(y_start + self.tile_size, height)
                x_end = min(x_start + self.tile_size, width)
                
                # Adjust start positions if we're at the edge
                if y_end - y_start < self.tile_size:
                    y_start = max(0, y_end - self.tile_size)
                if x_end - x_start < self.tile_size:
                    x_start = max(0, x_end - self.tile_size)
                
                # Extract tile
                tile = image[y_start:y_end, x_start:x_end]
                
                # Pad if necessary (for edge tiles)
                if tile.shape[0] < self.tile_size or tile.shape[1] < self.tile_size:
                    if len(tile.shape) == 3:
                        padded = np.zeros((self.tile_size, self.tile_size, tile.shape[2]), 
                                        dtype=tile.dtype)
                        padded[:tile.shape[0], :tile.shape[1], :] = tile
                    else:
                        padded = np.zeros((self.tile_size, self.tile_size), dtype=tile.dtype)
                        padded[:tile.shape[0], :tile.shape[1]] = tile
                    tile = padded
                
                tiles.append(tile)
                
                if return_positions:
                    positions.append({
                        'row': row,
                        'col': col,
                        'y_start': y_start,
                        'x_start': x_start,
                        'y_end': y_end,
                        'x_end': x_end
                    })
        
        if return_positions:
            return tiles, positions
        return tiles
    
    def reconstruct_from_tiles(
        self,
        tiles: List[np.ndarray],
        positions: List[Dict],
        output_shape: Tuple[int, int],
        blend_mode: str = 'average'
    ) -> np.ndarray:
        """
        Reconstruct full image from tiles
        
        Args:
            tiles: List of tile arrays
            positions: List of tile position dictionaries
            output_shape: Shape of output image (height, width)
            blend_mode: How to blend overlapping regions ('average', 'max', 'first')
        
        Returns:
            Reconstructed image
        """
        height, width = output_shape
        
        # Determine number of channels
        if len(tiles[0].shape) == 3:
            channels = tiles[0].shape[2]
            reconstructed = np.zeros((height, width, channels), dtype=np.float32)
            counts = np.zeros((height, width, channels), dtype=np.float32)
        else:
            reconstructed = np.zeros((height, width), dtype=np.float32)
            counts = np.zeros((height, width), dtype=np.float32)
        
        # Place tiles
        for tile, pos in zip(tiles, positions):
            y_start = pos['y_start']
            x_start = pos['x_start']
            y_end = pos['y_end']
            x_end = pos['x_end']
            
            # Get valid tile region (excluding padding)
            tile_h = y_end - y_start
            tile_w = x_end - x_start
            
            tile_region = tile[:tile_h, :tile_w]
            
            if blend_mode == 'average':
                reconstructed[y_start:y_end, x_start:x_end] += tile_region
                if len(tiles[0].shape) == 3:
                    counts[y_start:y_end, x_start:x_end, :] += 1
                else:
                    counts[y_start:y_end, x_start:x_end] += 1
            
            elif blend_mode == 'max':
                reconstructed[y_start:y_end, x_start:x_end] = np.maximum(
                    reconstructed[y_start:y_end, x_start:x_end],
                    tile_region
                )
            
            elif blend_mode == 'first':
                mask = counts[y_start:y_end, x_start:x_end] == 0
                reconstructed[y_start:y_end, x_start:x_end][mask] = tile_region[mask]
                counts[y_start:y_end, x_start:x_end] += 1
        
        # Average overlapping regions
        if blend_mode == 'average':
            counts = np.maximum(counts, 1)  # Avoid division by zero
            reconstructed = reconstructed / counts
        
        return reconstructed
    
    def save_tiles(
        self,
        tiles: List[np.ndarray],
        positions: List[Dict],
        output_dir: Union[str, Path],
        base_name: str = 'tile'
    ) -> List[Path]:
        """
        Save tiles to disk
        
        Args:
            tiles: List of tile arrays
            positions: List of tile positions
            output_dir: Directory to save tiles
            base_name: Base name for tile files
        
        Returns:
            List of saved file paths
        """
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        saved_paths = []
        
        for i, (tile, pos) in enumerate(zip(tiles, positions)):
            # Create filename
            filename = f"{base_name}_r{pos['row']}_c{pos['col']}.png"
            filepath = output_dir / filename
            
            # Save tile
            if tile.dtype == np.float32 or tile.dtype == np.float64:
                tile_save = (tile * 255).astype(np.uint8)
            else:
                tile_save = tile
            
            cv2.imwrite(str(filepath), tile_save)
            saved_paths.append(filepath)
        
        # Save positions metadata
        metadata_path = output_dir / f"{base_name}_positions.json"
        with open(metadata_path, 'w') as f:
            json.dump({
                'tile_size': self.tile_size,
                'overlap': self.overlap,
                'positions': positions
            }, f, indent=2)
        
        logger.info(f"Saved {len(tiles)} tiles to {output_dir}")
        
        return saved_paths
    
    def load_tiles(
        self,
        tile_dir: Union[str, Path],
        base_name: str = 'tile'
    ) -> Tuple[List[np.ndarray], List[Dict]]:
        """
        Load tiles from disk
        
        Args:
            tile_dir: Directory containing tiles
            base_name: Base name of tile files
        
        Returns:
            Tuple of (tiles, positions)
        """
        tile_dir = Path(tile_dir)
        
        # Load metadata
        metadata_path = tile_dir / f"{base_name}_positions.json"
        with open(metadata_path, 'r') as f:
            metadata = json.load(f)
        
        positions = metadata['positions']
        
        # Load tiles
        tiles = []
        for pos in positions:
            filename = f"{base_name}_r{pos['row']}_c{pos['col']}.png"
            filepath = tile_dir / filename
            
            tile = cv2.imread(str(filepath), cv2.IMREAD_UNCHANGED)
            if tile is None:
                raise ValueError(f"Failed to load tile: {filepath}")
            
            tiles.append(tile)
        
        logger.info(f"Loaded {len(tiles)} tiles from {tile_dir}")
        
        return tiles, positions
    
    def create_tiles_batch(
        self,
        image_paths: List[Union[str, Path]],
        output_dir: Union[str, Path]
    ) -> Dict[str, List[Path]]:
        """
        Create tiles for multiple images
        
        Args:
            image_paths: List of image paths
            output_dir: Directory to save tiles
        
        Returns:
            Dictionary mapping image names to tile paths
        """
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        results = {}
        
        for image_path in image_paths:
            image_path = Path(image_path)
            logger.info(f"Processing {image_path.name}")
            
            # Load image
            image = cv2.imread(str(image_path), cv2.IMREAD_UNCHANGED)
            if image is None:
                logger.error(f"Failed to load {image_path}")
                continue
            
            # Create tiles
            tiles, positions = self.create_tiles(image, return_positions=True)
            
            # Save tiles
            base_name = image_path.stem
            tile_dir = output_dir / base_name
            saved_paths = self.save_tiles(tiles, positions, tile_dir, base_name)
            
            results[image_path.name] = saved_paths
        
        logger.info(f"Processed {len(results)} images")
        
        return results
    
    def get_tile_grid_info(self, image_shape: Tuple[int, int]) -> Dict:
        """
        Get information about tile grid for given image shape
        
        Args:
            image_shape: (height, width) of image
        
        Returns:
            Dictionary with grid information
        """
        height, width = image_shape
        
        n_rows = (height - self.tile_size) // self.stride + 1
        n_cols = (width - self.tile_size) // self.stride + 1
        
        if height < self.tile_size:
            n_rows = 1
        if width < self.tile_size:
            n_cols = 1
        
        total_tiles = n_rows * n_cols
        
        return {
            'image_height': height,
            'image_width': width,
            'tile_size': self.tile_size,
            'overlap': self.overlap,
            'stride': self.stride,
            'n_rows': n_rows,
            'n_cols': n_cols,
            'total_tiles': total_tiles
        }


def main():
    """Example usage"""
    # Create sample image
    image = np.random.rand(2000, 2000, 3).astype(np.float32)
    
    # Initialize tiler
    tiler = ImageTiler(tile_size=512, overlap=0.1)
    
    # Create tiles
    tiles, positions = tiler.create_tiles(image, return_positions=True)
    print(f"Created {len(tiles)} tiles")
    
    # Get grid info
    grid_info = tiler.get_tile_grid_info(image.shape[:2])
    print(f"Grid info: {grid_info}")
    
    # Reconstruct image
    reconstructed = tiler.reconstruct_from_tiles(
        tiles, positions, image.shape[:2], blend_mode='average'
    )
    print(f"Reconstructed image shape: {reconstructed.shape}")
    
    # Check reconstruction error
    error = np.mean(np.abs(image - reconstructed))
    print(f"Reconstruction error: {error:.6f}")


if __name__ == '__main__':
    main()
