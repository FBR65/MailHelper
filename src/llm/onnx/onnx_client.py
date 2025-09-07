"""
ONNX client for MailHelper

Provides local LLM inference using ONNX Runtime with support for models like Gemma 3.
"""

import logging
import json
import numpy as np
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path
from dataclasses import dataclass
import time

try:
    import onnxruntime as ort
    from transformers import AutoTokenizer, AutoConfig

    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False

from .config import ONNXConfig
from .model_downloader import ONNXModelDownloader, ModelInfo
from ..client import ChatMessage
from ..core.exceptions import LLMError, ConfigurationError
from ..core.logging_config import get_logger

logger = get_logger("onnx_client")


@dataclass
class GenerationResult:
    """Result from text generation"""

    text: str
    tokens: List[int]
    logprobs: Optional[List[float]] = None
    generated_tokens: int = 0
    total_time: float = 0.0
    metadata: Dict[str, Any] = None


class ONNXClient:
    """ONNX-based LLM client for local inference"""

    def __init__(self, config: ONNXConfig):
        self.config = config
        self.model_path = None
        self.model = None
        self.tokenizer = None
        self.session = None
        self.model_info = None
        self.initialized = False

        # Initialize model downloader
        self.downloader = ONNXModelDownloader(config)

        logger.info(f"Initialized ONNX client with model: {config.model_name}")

    def initialize(self) -> None:
        """Initialize the ONNX model and tokenizer"""
        try:
            logger.info("Initializing ONNX client...")

            # Check if ONNX Runtime is available
            if not TRANSFORMERS_AVAILABLE:
                raise LLMError(
                    "ONNX Runtime and Transformers are required. Please install onnxruntime and transformers."
                )

            # Get model path
            self.model_path = self.downloader.get_model_path()
            if not self.model_path:
                if self.config.auto_download:
                    logger.info("Model not found, downloading...")
                    self.model_path = self.downloader.download_model()
                else:
                    raise LLMError(
                        f"Model not found and auto-download is disabled: {self.config.model_name}"
                    )

            # Load model info
            self.model_info = self.downloader.get_model_info()

            # Load tokenizer
            logger.info("Loading tokenizer...")
            self.tokenizer = self._load_tokenizer()

            # Load ONNX model
            logger.info("Loading ONNX model...")
            self.session = self._load_onnx_model()

            # Verify model integrity
            if self.downloader.verify_model_integrity():
                logger.info("Model integrity verified")
            else:
                logger.warning("Model integrity check failed, but continuing anyway")

            self.initialized = True
            logger.info("ONNX client initialized successfully")

        except Exception as e:
            error_msg = f"Failed to initialize ONNX client: {str(e)}"
            logger.error(error_msg)
            raise LLMError(error_msg) from e

    def generate_response(self, messages: List[ChatMessage], **kwargs) -> str:
        """
        Generate a response using the ONNX model

        Args:
            messages: List of chat messages
            **kwargs: Additional generation parameters

        Returns:
            Generated response text
        """
        if not self.initialized:
            self.initialize()

        try:
            # Prepare input
            prompt = self._prepare_prompt(messages)

            # Get generation parameters
            max_tokens = kwargs.get("max_tokens", self.config.max_tokens)
            temperature = kwargs.get("temperature", self.config.temperature)
            top_p = kwargs.get("top_p", self.config.top_p)
            top_k = kwargs.get("top_k", self.config.top_k)
            repetition_penalty = kwargs.get(
                "repetition_penalty", self.config.repetition_penalty
            )

            # Generate response
            start_time = time.time()
            result = self._generate_text(
                prompt=prompt,
                max_tokens=max_tokens,
                temperature=temperature,
                top_p=top_p,
                top_k=top_k,
                repetition_penalty=repetition_penalty,
                do_sample=self.config.do_sample,
            )
            end_time = time.time()

            # Update result metadata
            result.total_time = end_time - start_time
            result.metadata = {
                "model": self.config.model_name,
                "tokens_generated": result.generated_tokens,
                "total_time": result.total_time,
                "tokens_per_second": result.generated_tokens / result.total_time
                if result.total_time > 0
                else 0,
                "temperature": temperature,
                "top_p": top_p,
                "top_k": top_k,
            }

            logger.info(
                f"Generated response in {result.total_time:.2f}s ({result.generated_tokens} tokens)"
            )

            return result.text

        except Exception as e:
            error_msg = f"Failed to generate response: {str(e)}"
            logger.error(error_msg)
            raise LLMError(error_msg) from e

    def get_model_info(self) -> Dict[str, Any]:
        """Get information about the loaded model"""
        if not self.initialized:
            return {"error": "Model not initialized"}

        info = {
            "model_name": self.config.model_name,
            "model_path": str(self.model_path) if self.model_path else None,
            "quantization": self.config.quantization,
            "max_tokens": self.config.max_tokens,
            "use_gpu": self.config.use_gpu,
            "initialized": self.initialized,
            "model_size": self.model_info.size if self.model_info else None,
            "download_date": self.model_info.download_date.isoformat()
            if self.model_info
            else None,
        }

        # Add session info
        if self.session:
            providers = self.session.get_providers()
            info["providers"] = providers
            info["gpu_available"] = "CUDAExecutionProvider" in providers

        return info

    def test_model(self) -> bool:
        """Test if the model is working correctly"""
        try:
            if not self.initialized:
                self.initialize()

            # Simple test prompt
            test_messages = [ChatMessage(role="user", content="Hello, how are you?")]
            response = self.generate_response(test_messages, max_tokens=50)

            if response and len(response.strip()) > 0:
                logger.info("Model test successful")
                return True
            else:
                logger.warning("Model test returned empty response")
                return False

        except Exception as e:
            logger.error(f"Model test failed: {str(e)}")
            return False

    def _load_tokenizer(self) -> Any:
        """Load the tokenizer for the model"""
        try:
            # Use the model name to load tokenizer
            # This assumes the tokenizer is available in the same repo as the model
            tokenizer = AutoTokenizer.from_pretrained(
                self.config.model_name,
                cache_dir=str(self.downloader.cache_dir.parent),
                trust_remote_code=True,
            )

            # Set pad token if not set
            if tokenizer.pad_token is None:
                tokenizer.pad_token = tokenizer.eos_token

            return tokenizer

        except Exception as e:
            error_msg = f"Failed to load tokenizer: {str(e)}"
            logger.error(error_msg)
            raise LLMError(error_msg) from e

    def _load_onnx_model(self) -> ort.InferenceSession:
        """Load the ONNX model"""
        try:
            if not self.model_path or not self.model_path.exists():
                raise LLMError(f"Model file not found: {self.model_path}")

            # Get provider options
            provider_options = self.config.get_onnx_provider_options()
            session_options = self.config.get_inference_session_options()

            # Create inference session
            session = ort.InferenceSession(
                str(self.model_path),
                providers=provider_options.get("provider", ["CPUExecutionProvider"]),
                sess_options=ort.SessionOptions(**session_options),
            )

            logger.info(f"Loaded ONNX model with providers: {session.get_providers()}")
            return session

        except Exception as e:
            error_msg = f"Failed to load ONNX model: {str(e)}"
            logger.error(error_msg)
            raise LLMError(error_msg) from e

    def _prepare_prompt(self, messages: List[ChatMessage]) -> str:
        """Prepare prompt from chat messages"""
        try:
            # Simple prompt formatting - can be enhanced based on model requirements
            prompt_parts = []

            for message in messages:
                if message.role == "system":
                    prompt_parts.append(f"System: {message.content}")
                elif message.role == "user":
                    prompt_parts.append(f"User: {message.content}")
                elif message.role == "assistant":
                    prompt_parts.append(f"Assistant: {message.content}")

            # Add assistant prompt for generation
            prompt_parts.append("Assistant:")

            return "\n".join(prompt_parts)

        except Exception as e:
            error_msg = f"Failed to prepare prompt: {str(e)}"
            logger.error(error_msg)
            raise LLMError(error_msg) from e

    def _generate_text(
        self,
        prompt: str,
        max_tokens: int,
        temperature: float,
        top_p: float,
        top_k: int,
        repetition_penalty: float,
        do_sample: bool,
    ) -> GenerationResult:
        """Generate text using the ONNX model"""
        try:
            # Tokenize input
            inputs = self.tokenizer(
                prompt,
                return_tensors="np",
                padding=True,
                truncation=True,
                max_length=self.config.max_tokens,
            )

            # Prepare model inputs
            model_inputs = {
                "input_ids": inputs["input_ids"],
                "attention_mask": inputs["attention_mask"],
                "max_new_tokens": np.array([max_tokens], dtype=np.int64),
                "temperature": np.array([temperature], dtype=np.float32),
                "top_p": np.array([top_p], dtype=np.float32),
                "top_k": np.array([top_k], dtype=np.int64),
                "repetition_penalty": np.array([repetition_penalty], dtype=np.float32),
                "do_sample": np.array([do_sample], dtype=np.bool_),
            }

            # Run inference
            outputs = self.session.run(None, model_inputs)

            # Extract generated tokens
            generated_tokens = outputs[0][0, -max_tokens:]

            # Decode tokens to text
            generated_text = self.tokenizer.decode(
                generated_tokens, skip_special_tokens=True
            )

            return GenerationResult(
                text=generated_text,
                tokens=generated_tokens.tolist(),
                generated_tokens=len(generated_tokens),
            )

        except Exception as e:
            error_msg = f"Failed to generate text: {str(e)}"
            logger.error(error_msg)
            raise LLMError(error_msg) from e

    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        return self.downloader.get_cache_stats()

    def cleanup(self) -> None:
        """Clean up resources"""
        try:
            if self.session:
                self.session = None
            if self.tokenizer:
                self.tokenizer = None
            self.initialized = False
            logger.info("ONNX client cleaned up")
        except Exception as e:
            logger.error(f"Error during cleanup: {str(e)}")

    def __enter__(self):
        """Context manager entry"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.cleanup()
