"""
ONNX integration for MailHelper

This module provides local LLM inference using ONNX Runtime,
allowing offline usage of models like Gemma 3.
"""

from .config import ONNXConfig
from .model_downloader import ONNXModelDownloader
from .onnx_client import ONNXClient

__all__ = ["ONNXConfig", "ONNXModelDownloader", "ONNXClient"]
