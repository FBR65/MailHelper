"""
MailHelper LLM Module

This module provides LLM integration with support for multiple providers:
- Ollama (local models)
- OpenAI (cloud models)
- ONNX (local models with ONNX Runtime)
"""

from .client import LLMClient, ChatMessage
from .providers import LLMProviderFactory, LLMProvider
from .onnx import ONNXConfig, ONNXModelDownloader, ONNXClient

__all__ = [
    "LLMClient",
    "ChatMessage",
    "LLMProviderFactory",
    "LLMProvider",
    "ONNXConfig",
    "ONNXModelDownloader",
    "ONNXClient",
]
