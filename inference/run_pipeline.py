#!/usr/bin/env python3
"""
Command-line interface for running inference pipeline
"""

import argparse
from pathlib import Path
from loguru import logger

from config import Config
from inference import InferencePipeline, BatchProcessor


def main():
    parser = argparse.ArgumentParser(
        description='Smart Crop Detection Inference Pipeline'
    )
    
    parser.add_argument(
        '--input',
        type=str,
        required=True,
        help='Input image or directory path'
    )
    
    parser.add_argument(
        '--output',
        type=str,
        default='results',
        help='Output directory for results'
    )
    
    parser.add_argument(
        '--pest-model',
        type=str,
        default=None,
        help='Path to pest detection model'
    )
    
    parser.add_argument(
        '--crop-model',
        type=str,
        default=None,
        help='Path to crop classification model'
    )
    
    parser.add_argument(
        '--batch',
        action='store_true',
        help='Process directory in batch mode'
    )
    
    parser.add_argument(
        '--workers',
        type=int,
        default=4,
        help='Number of parallel workers for batch processing'
    )
    
    parser.add_argument(
        '--pattern',
        type=str,
        default='*.jpg',
        help='File pattern for batch processing'
    )
    
    parser.add_argument(
        '--recursive',
        action='store_true',
        help='Search recursively in batch mode'
    )
    
    parser.add_argument(
        '--auto',
        action='store_true',
        help='Run in automated mode (scheduled processing)'
    )
    
    parser.add_argument(
        '--schedule-hours',
        type=int,
        default=24,
        help='Interval in hours for scheduled processing'
    )
    
    args = parser.parse_args()
    
    # Setup logging
    config = Config()
    config.init_directories()
    
    logger.add(
        config.LOG_FILE,
        rotation="10 MB",
        retention="30 days",
        level=config.LOG_LEVEL
    )
    
    input_path = Path(args.input)
    output_path = Path(args.output)
    
    if not input_path.exists():
        logger.error(f"Input path does not exist: {input_path}")
        return
    
    # Batch processing
    if args.batch or input_path.is_dir():
        logger.info("Running in batch mode")
        
        processor = BatchProcessor(
            pest_model_path=args.pest_model,
            crop_model_path=args.crop_model,
            max_workers=args.workers
        )
        
        if args.auto:
            # Scheduled processing
            logger.info(f"Starting scheduled processing (every {args.schedule_hours} hours)")
            processor.process_with_scheduling(
                input_dir=input_path,
                output_dir=output_path,
                schedule_interval_hours=args.schedule_hours
            )
        else:
            # One-time batch processing
            results = processor.process_directory(
                input_dir=input_path,
                output_dir=output_path,
                file_pattern=args.pattern,
                recursive=args.recursive
            )
            
            logger.info(f"Batch processing complete:")
            logger.info(f"  Total: {results['total']}")
            logger.info(f"  Successful: {results['successful']}")
            logger.info(f"  Failed: {results['failed']}")
            logger.info(f"  Success rate: {results['success_rate']:.1f}%")
    
    # Single image processing
    else:
        logger.info("Processing single image")
        
        pipeline = InferencePipeline(
            pest_model_path=args.pest_model,
            crop_model_path=args.crop_model
        )
        
        results = pipeline.process_image(
            image_path=input_path,
            save_results=True,
            output_dir=output_path
        )
        
        logger.info(f"Processing complete:")
        logger.info(f"  Pests detected: {results['pest_detection']['total_detections']}")
        logger.info(f"  Dominant crop: {results['crop_classification'].get('dominant_crop', 'N/A')}")
        logger.info(f"  Alerts: {len(results['alerts'])}")
        
        if results['alerts']:
            logger.warning("ALERTS GENERATED:")
            for alert in results['alerts']:
                logger.warning(f"  [{alert['severity'].upper()}] {alert['message']}")


if __name__ == '__main__':
    main()
