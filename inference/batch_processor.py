"""
Batch Processing Module
Process multiple images in parallel with progress tracking
"""

import multiprocessing as mp
from pathlib import Path
from typing import List, Dict, Optional, Union
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
from tqdm import tqdm
from loguru import logger
import json

from config import Config
from inference.pipeline import InferencePipeline


class BatchProcessor:
    """
    Process multiple images in parallel
    """
    
    def __init__(
        self,
        pest_model_path: Optional[str] = None,
        crop_model_path: Optional[str] = None,
        max_workers: Optional[int] = None,
        use_gpu: bool = True
    ):
        """
        Initialize batch processor
        
        Args:
            pest_model_path: Path to pest detection model
            crop_model_path: Path to crop classification model
            max_workers: Maximum number of parallel workers
            use_gpu: Whether to use GPU for inference
        """
        self.config = Config()
        self.pest_model_path = pest_model_path
        self.crop_model_path = crop_model_path
        self.max_workers = max_workers or self.config.MAX_WORKERS
        self.use_gpu = use_gpu
    
    def process_directory(
        self,
        input_dir: Union[str, Path],
        output_dir: Union[str, Path],
        file_pattern: str = '*.jpg',
        recursive: bool = False
    ) -> Dict:
        """
        Process all images in directory
        
        Args:
            input_dir: Input directory path
            output_dir: Output directory path
            file_pattern: File pattern to match (e.g., '*.jpg', '*.png')
            recursive: Whether to search recursively
        
        Returns:
            Dictionary with processing summary
        """
        input_dir = Path(input_dir)
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Find all images
        if recursive:
            image_paths = list(input_dir.rglob(file_pattern))
        else:
            image_paths = list(input_dir.glob(file_pattern))
        
        logger.info(f"Found {len(image_paths)} images to process")
        
        if not image_paths:
            logger.warning(f"No images found matching pattern '{file_pattern}' in {input_dir}")
            return {'total': 0, 'successful': 0, 'failed': 0}
        
        # Process images
        results = self.process_images(image_paths, output_dir)
        
        return results
    
    def process_images(
        self,
        image_paths: List[Union[str, Path]],
        output_dir: Union[str, Path],
        show_progress: bool = True
    ) -> Dict:
        """
        Process list of images
        
        Args:
            image_paths: List of image paths
            output_dir: Output directory
            show_progress: Whether to show progress bar
        
        Returns:
            Dictionary with processing summary
        """
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"Processing {len(image_paths)} images with {self.max_workers} workers")
        
        all_results = []
        failed_images = []
        
        # Process in parallel
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # Submit all tasks
            future_to_path = {
                executor.submit(
                    self._process_single_image,
                    image_path,
                    output_dir
                ): image_path
                for image_path in image_paths
            }
            
            # Collect results with progress bar
            if show_progress:
                pbar = tqdm(total=len(image_paths), desc="Processing images")
            
            for future in as_completed(future_to_path):
                image_path = future_to_path[future]
                
                try:
                    result = future.result()
                    if result:
                        all_results.append(result)
                    else:
                        failed_images.append(str(image_path))
                except Exception as e:
                    logger.error(f"Failed to process {image_path}: {e}")
                    failed_images.append(str(image_path))
                
                if show_progress:
                    pbar.update(1)
            
            if show_progress:
                pbar.close()
        
        # Generate summary
        summary = self._generate_summary(all_results, failed_images)
        
        # Save summary
        summary_path = output_dir / 'batch_summary.json'
        with open(summary_path, 'w') as f:
            json.dump(summary, f, indent=2)
        
        logger.info(f"Batch processing complete: {summary['successful']}/{summary['total']} successful")
        logger.info(f"Summary saved to {summary_path}")
        
        return summary
    
    def _process_single_image(
        self,
        image_path: Union[str, Path],
        output_dir: Path
    ) -> Optional[Dict]:
        """Process single image"""
        try:
            # Create pipeline for this worker
            pipeline = InferencePipeline(
                pest_model_path=self.pest_model_path,
                crop_model_path=self.crop_model_path
            )
            
            # Process image
            results = pipeline.process_image(
                image_path,
                save_results=True,
                output_dir=output_dir
            )
            
            return results
            
        except Exception as e:
            logger.error(f"Error processing {image_path}: {e}")
            return None
    
    def _generate_summary(
        self,
        results: List[Dict],
        failed_images: List[str]
    ) -> Dict:
        """Generate processing summary"""
        total = len(results) + len(failed_images)
        successful = len(results)
        failed = len(failed_images)
        
        # Aggregate statistics
        total_pests = sum(r['pest_detection']['total_detections'] for r in results)
        total_alerts = sum(len(r['alerts']) for r in results)
        
        # Pest distribution
        pest_classes = {}
        for result in results:
            for pest_class in result['pest_detection']['classes_detected']:
                pest_classes[pest_class] = pest_classes.get(pest_class, 0) + 1
        
        # Crop distribution
        crop_types = {}
        for result in results:
            dominant_crop = result['crop_classification'].get('dominant_crop')
            if dominant_crop:
                crop_types[dominant_crop] = crop_types.get(dominant_crop, 0) + 1
        
        # NDVI statistics
        ndvi_values = []
        for result in results:
            if result.get('ndvi_analysis'):
                ndvi_values.append(result['ndvi_analysis']['ndvi_mean'])
        
        avg_ndvi = sum(ndvi_values) / len(ndvi_values) if ndvi_values else 0
        
        summary = {
            'total': total,
            'successful': successful,
            'failed': failed,
            'success_rate': (successful / total * 100) if total > 0 else 0,
            'statistics': {
                'total_pests_detected': total_pests,
                'total_alerts_generated': total_alerts,
                'pest_distribution': pest_classes,
                'crop_distribution': crop_types,
                'average_ndvi': avg_ndvi
            },
            'failed_images': failed_images
        }
        
        return summary
    
    def process_with_scheduling(
        self,
        input_dir: Union[str, Path],
        output_dir: Union[str, Path],
        schedule_interval_hours: int = 24
    ):
        """
        Process images on a schedule
        
        Args:
            input_dir: Input directory
            output_dir: Output directory
            schedule_interval_hours: Interval between processing runs
        """
        import schedule
        import time
        
        def job():
            logger.info("Starting scheduled processing...")
            self.process_directory(input_dir, output_dir)
        
        # Run immediately
        job()
        
        # Schedule recurring job
        schedule.every(schedule_interval_hours).hours.do(job)
        
        logger.info(f"Scheduled processing every {schedule_interval_hours} hours")
        
        while True:
            schedule.run_pending()
            time.sleep(60)  # Check every minute


def main():
    """Example usage"""
    processor = BatchProcessor(max_workers=4)
    
    # Example: Process directory
    # results = processor.process_directory(
    #     input_dir='data/raw_images',
    #     output_dir='data/results',
    #     file_pattern='*.jpg'
    # )
    # print(f"Processed {results['successful']}/{results['total']} images")
    
    print("Batch processor initialized")


if __name__ == '__main__':
    main()
