#!/usr/bin/env python3
"""
Model Optimization Script for Edge Deployment
Optimizes models for TensorRT on NVIDIA Jetson devices
"""

import argparse
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from models import ModelOptimizer
from config import Config
from loguru import logger


def main():
    parser = argparse.ArgumentParser(description='Optimize models for edge deployment')
    
    parser.add_argument(
        '--platform',
        type=str,
        choices=['jetson', 'cpu', 'gpu'],
        default='jetson',
        help='Target platform'
    )
    
    parser.add_argument(
        '--precision',
        type=str,
        choices=['fp32', 'fp16', 'int8'],
        default='fp16',
        help='Precision mode'
    )
    
    parser.add_argument(
        '--models-dir',
        type=str,
        default='models/weights',
        help='Directory containing models'
    )
    
    parser.add_argument(
        '--output-dir',
        type=str,
        default='models/optimized',
        help='Output directory for optimized models'
    )
    
    args = parser.parse_args()
    
    config = Config()
    optimizer = ModelOptimizer()
    
    models_dir = Path(args.models_dir)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    logger.info(f"Optimizing models for {args.platform} with {args.precision} precision")
    
    # Find model files
    model_files = list(models_dir.glob('*.pt')) + list(models_dir.glob('*.pth'))
    
    if not model_files:
        logger.error(f"No models found in {models_dir}")
        return
    
    for model_file in model_files:
        logger.info(f"Processing {model_file.name}...")
        
        try:
            # Export to ONNX
            onnx_path = output_dir / f"{model_file.stem}.onnx"
            
            # Load PyTorch model
            import torch
            model = torch.load(model_file, map_location='cpu')
            
            # Export
            optimizer.export_to_onnx(
                model,
                onnx_path,
                input_shape=(1, 3, 640, 640)
            )
            
            # Optimize for TensorRT if Jetson
            if args.platform == 'jetson':
                trt_path = output_dir / f"{model_file.stem}.trt"
                optimizer.optimize_for_tensorrt(
                    onnx_path,
                    trt_path,
                    precision=args.precision
                )
            
            # Benchmark
            results = optimizer.benchmark_model(onnx_path)
            logger.info(f"Benchmark results: {results}")
            
        except Exception as e:
            logger.error(f"Failed to optimize {model_file.name}: {e}")
    
    logger.info("Optimization complete")


if __name__ == '__main__':
    main()
