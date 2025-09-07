"""
ONNX configuration for MailHelper
"""

from typing import Optional
from pathlib import Path
from pydantic import BaseModel, Field


class ONNXConfig(BaseModel):
    """ONNX-specific configuration for local model inference"""

    # Model configuration
    model_name: str = "Prince-1/Gemma-3-4B-IT-Onnx"
    repo_id: Optional[str] = None
    model_size: Optional[str] = None  # "4b", "8b", etc.
    quantization: Optional[str] = None  # "fp32", "fp16", "int8"

    # Cache and storage
    cache_dir: Optional[Path] = None
    auto_download: bool = True
    cleanup_old_models: bool = True
    keep_models_count: int = 3

    # Inference parameters
    max_tokens: int = 2048
    temperature: float = 0.7
    top_p: float = 0.9
    top_k: int = 50
    repetition_penalty: float = 1.1
    do_sample: bool = True

    # Performance settings
    use_gpu: bool = True
    intra_op_num_threads: int = 4
    inter_op_num_threads: int = 4
    enable_memort_optimization: bool = True

    # Safety settings
    enable_safety_check: bool = True
    safety_threshold: float = 0.5

    # Logging
    enable_logging: bool = True
    log_level: str = "INFO"

    @property
    def resolved_cache_dir(self) -> Path:
        """Get resolved cache directory path"""
        if self.cache_dir:
            return self.cache_dir
        return Path.home() / ".mailhelper" / "models" / "onnx"

    def get_model_filename(self) -> str:
        """Get the filename for the model based on configuration"""
        base_name = self.model_name.replace("/", "_").replace("\\", "_")

        if self.quantization:
            return f"{base_name}_{self.quantization}.onnx"
        else:
            return f"{base_name}.onnx"

    def validate_config(self) -> bool:
        """Validate the configuration"""
        try:
            # Validate model name
            if not self.model_name:
                return False

            # Validate quantization
            if self.quantization and self.quantization not in ["fp32", "fp16", "int8"]:
                return False

            # Validate temperature
            if not 0.0 <= self.temperature <= 2.0:
                return False

            # Validate top_p
            if not 0.0 <= self.top_p <= 1.0:
                return False

            # Validate top_k
            if self.top_k < 0:
                return False

            # Validate max_tokens
            if self.max_tokens <= 0 or self.max_tokens > 8192:
                return False

            # Validate thread counts
            if self.intra_op_num_threads <= 0 or self.inter_op_num_threads <= 0:
                return False

            return True

        except Exception:
            return False

    def get_onnx_provider_options(self) -> dict:
        """Get ONNX Runtime provider options"""
        options = {}

        if self.use_gpu:
            options["provider"] = "CUDAExecutionProvider"
        else:
            options["provider"] = "CPUExecutionProvider"

        # Add provider-specific options
        if self.use_gpu:
            options["device_id"] = 0

        return options

    def get_inference_session_options(self) -> dict:
        """Get ONNX Runtime inference session options"""
        options = {
            "intra_op_num_threads": self.intra_op_num_threads,
            "inter_op_num_threads": self.inter_op_num_threads,
        }

        if self.enable_memort_optimization:
            # Note: ort.GraphOptimizationLevel will be set when onnxruntime is imported
            pass

        return options
