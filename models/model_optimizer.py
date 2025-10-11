"""
Model Optimization for Edge Deployment
TensorRT, ONNX, and quantization support for NVIDIA Jetson and edge devices
"""

import torch
import numpy as np
from pathlib import Path
from typing import Optional, Union, Tuple
from loguru import logger

try:
    import onnx
    import onnxruntime as ort
    ONNX_AVAILABLE = True
except ImportError:
    ONNX_AVAILABLE = False
    logger.warning("ONNX not available")

from config import Config


class ModelOptimizer:
    """
    Optimize models for edge deployment
    """
    
    def __init__(self):
        self.config = Config()
    
    def export_to_onnx(
        self,
        model: torch.nn.Module,
        output_path: Union[str, Path],
        input_shape: Tuple[int, ...] = (1, 3, 640, 640),
        opset_version: int = 12,
        dynamic_axes: bool = True
    ) -> str:
        """
        Export PyTorch model to ONNX format
        
        Args:
            model: PyTorch model
            output_path: Path to save ONNX model
            input_shape: Input tensor shape
            opset_version: ONNX opset version
            dynamic_axes: Enable dynamic batch size
        
        Returns:
            Path to exported model
        """
        if not ONNX_AVAILABLE:
            logger.error("ONNX not available")
            return ""
        
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        model.eval()
        
        # Create dummy input
        dummy_input = torch.randn(*input_shape)
        
        # Dynamic axes for variable batch size
        if dynamic_axes:
            dynamic_axes_dict = {
                'input': {0: 'batch_size'},
                'output': {0: 'batch_size'}
            }
        else:
            dynamic_axes_dict = None
        
        # Export
        torch.onnx.export(
            model,
            dummy_input,
            str(output_path),
            export_params=True,
            opset_version=opset_version,
            do_constant_folding=True,
            input_names=['input'],
            output_names=['output'],
            dynamic_axes=dynamic_axes_dict
        )
        
        logger.info(f"Exported model to ONNX: {output_path}")
        
        # Verify
        onnx_model = onnx.load(str(output_path))
        onnx.checker.check_model(onnx_model)
        logger.info("ONNX model verified successfully")
        
        return str(output_path)
    
    def quantize_model(
        self,
        model: torch.nn.Module,
        calibration_data: Optional[torch.Tensor] = None,
        quantization_type: str = 'dynamic'
    ) -> torch.nn.Module:
        """
        Quantize model to reduce size and improve inference speed
        
        Args:
            model: PyTorch model
            calibration_data: Data for calibration (for static quantization)
            quantization_type: 'dynamic' or 'static'
        
        Returns:
            Quantized model
        """
        model.eval()
        
        if quantization_type == 'dynamic':
            # Dynamic quantization (weights only)
            quantized_model = torch.quantization.quantize_dynamic(
                model,
                {torch.nn.Linear, torch.nn.Conv2d},
                dtype=torch.qint8
            )
            logger.info("Applied dynamic quantization")
            
        elif quantization_type == 'static':
            # Static quantization (requires calibration)
            if calibration_data is None:
                logger.error("Calibration data required for static quantization")
                return model
            
            model.qconfig = torch.quantization.get_default_qconfig('fbgemm')
            torch.quantization.prepare(model, inplace=True)
            
            # Calibrate
            with torch.no_grad():
                model(calibration_data)
            
            quantized_model = torch.quantization.convert(model, inplace=False)
            logger.info("Applied static quantization")
        
        else:
            logger.error(f"Unknown quantization type: {quantization_type}")
            return model
        
        return quantized_model
    
    def optimize_for_tensorrt(
        self,
        onnx_path: Union[str, Path],
        output_path: Union[str, Path],
        precision: str = 'fp16',
        max_batch_size: int = 16
    ) -> str:
        """
        Optimize ONNX model for TensorRT (NVIDIA GPUs)
        
        Args:
            onnx_path: Path to ONNX model
            output_path: Path to save TensorRT engine
            precision: Precision mode ('fp32', 'fp16', 'int8')
            max_batch_size: Maximum batch size
        
        Returns:
            Path to TensorRT engine
        """
        try:
            import tensorrt as trt
        except ImportError:
            logger.error("TensorRT not available. Install tensorrt package.")
            return ""
        
        logger.info(f"Optimizing model for TensorRT with {precision} precision")
        
        TRT_LOGGER = trt.Logger(trt.Logger.WARNING)
        builder = trt.Builder(TRT_LOGGER)
        network = builder.create_network(1 << int(trt.NetworkDefinitionCreationFlag.EXPLICIT_BATCH))
        parser = trt.OnnxParser(network, TRT_LOGGER)
        
        # Parse ONNX
        with open(onnx_path, 'rb') as f:
            if not parser.parse(f.read()):
                logger.error("Failed to parse ONNX model")
                for error in range(parser.num_errors):
                    logger.error(parser.get_error(error))
                return ""
        
        # Build engine
        config = builder.create_builder_config()
        config.max_workspace_size = 1 << 30  # 1GB
        
        if precision == 'fp16':
            config.set_flag(trt.BuilderFlag.FP16)
        elif precision == 'int8':
            config.set_flag(trt.BuilderFlag.INT8)
        
        engine = builder.build_engine(network, config)
        
        # Save engine
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'wb') as f:
            f.write(engine.serialize())
        
        logger.info(f"TensorRT engine saved to: {output_path}")
        return str(output_path)
    
    def benchmark_model(
        self,
        model: Union[torch.nn.Module, str],
        input_shape: Tuple[int, ...] = (1, 3, 640, 640),
        num_iterations: int = 100,
        warmup_iterations: int = 10
    ) -> dict:
        """
        Benchmark model inference speed
        
        Args:
            model: PyTorch model or ONNX model path
            input_shape: Input tensor shape
            num_iterations: Number of iterations for benchmarking
            warmup_iterations: Number of warmup iterations
        
        Returns:
            Dictionary with benchmark results
        """
        import time
        
        if isinstance(model, str):
            # ONNX model
            if not ONNX_AVAILABLE:
                logger.error("ONNX not available")
                return {}
            
            session = ort.InferenceSession(model)
            input_name = session.get_inputs()[0].name
            
            # Warmup
            dummy_input = np.random.randn(*input_shape).astype(np.float32)
            for _ in range(warmup_iterations):
                session.run(None, {input_name: dummy_input})
            
            # Benchmark
            times = []
            for _ in range(num_iterations):
                start = time.time()
                session.run(None, {input_name: dummy_input})
                times.append(time.time() - start)
        
        else:
            # PyTorch model
            model.eval()
            device = next(model.parameters()).device
            dummy_input = torch.randn(*input_shape).to(device)
            
            # Warmup
            with torch.no_grad():
                for _ in range(warmup_iterations):
                    model(dummy_input)
            
            # Benchmark
            times = []
            with torch.no_grad():
                for _ in range(num_iterations):
                    start = time.time()
                    model(dummy_input)
                    if device.type == 'cuda':
                        torch.cuda.synchronize()
                    times.append(time.time() - start)
        
        times = np.array(times)
        
        results = {
            'mean_time_ms': float(np.mean(times) * 1000),
            'std_time_ms': float(np.std(times) * 1000),
            'min_time_ms': float(np.min(times) * 1000),
            'max_time_ms': float(np.max(times) * 1000),
            'fps': float(1.0 / np.mean(times)),
            'throughput_imgs_per_sec': float(input_shape[0] / np.mean(times))
        }
        
        logger.info(f"Benchmark results: {results['mean_time_ms']:.2f}ms ({results['fps']:.1f} FPS)")
        
        return results
    
    def compare_models(
        self,
        original_model: torch.nn.Module,
        optimized_model_path: str,
        test_input: torch.Tensor,
        tolerance: float = 1e-3
    ) -> dict:
        """
        Compare outputs of original and optimized models
        
        Args:
            original_model: Original PyTorch model
            optimized_model_path: Path to optimized model (ONNX)
            test_input: Test input tensor
            tolerance: Acceptable difference tolerance
        
        Returns:
            Dictionary with comparison results
        """
        if not ONNX_AVAILABLE:
            logger.error("ONNX not available")
            return {}
        
        # Original model output
        original_model.eval()
        with torch.no_grad():
            original_output = original_model(test_input).cpu().numpy()
        
        # Optimized model output
        session = ort.InferenceSession(optimized_model_path)
        input_name = session.get_inputs()[0].name
        optimized_output = session.run(None, {input_name: test_input.cpu().numpy()})[0]
        
        # Compare
        diff = np.abs(original_output - optimized_output)
        max_diff = np.max(diff)
        mean_diff = np.mean(diff)
        
        results = {
            'max_difference': float(max_diff),
            'mean_difference': float(mean_diff),
            'within_tolerance': bool(max_diff < tolerance),
            'tolerance': tolerance
        }
        
        logger.info(f"Model comparison - Max diff: {max_diff:.6f}, Mean diff: {mean_diff:.6f}")
        
        return results


def main():
    """Example usage"""
    optimizer = ModelOptimizer()
    
    # Example: Create a simple model
    model = torch.nn.Sequential(
        torch.nn.Conv2d(3, 64, 3, padding=1),
        torch.nn.ReLU(),
        torch.nn.AdaptiveAvgPool2d(1),
        torch.nn.Flatten(),
        torch.nn.Linear(64, 10)
    )
    
    # Export to ONNX
    onnx_path = optimizer.export_to_onnx(
        model,
        'models/optimized/test_model.onnx',
        input_shape=(1, 3, 224, 224)
    )
    
    # Benchmark
    if onnx_path:
        results = optimizer.benchmark_model(onnx_path, input_shape=(1, 3, 224, 224))
        print(f"Benchmark: {results}")


if __name__ == '__main__':
    main()
