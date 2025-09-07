"""
Unified provider interface for LLM clients

This module provides a factory pattern for creating different LLM providers
while maintaining a consistent interface.
"""

from typing import Dict, Type, List, Optional, Any
from abc import ABC, abstractmethod
from dataclasses import dataclass

from .client import LLMConfig, ChatMessage
from .onnx.config import ONNXConfig
from .onnx.onnx_client import ONNXClient
from ..core.exceptions import LLMError, ConfigurationError


@dataclass
class ProviderCapabilities:
    """Capabilities of a provider"""

    supports_chat: bool = True
    supports_completion: bool = True
    supports_streaming: bool = False
    supports_gpu: bool = False
    requires_api_key: bool = False
    supports_local_models: bool = False
    max_tokens: Optional[int] = None
    context_length: Optional[int] = None


class LLMProvider(ABC):
    """Abstract base class for LLM providers"""

    def __init__(self, config: LLMConfig):
        self.config = config
        self.initialized = False

    @abstractmethod
    def initialize(self) -> None:
        """Initialize the provider"""
        pass

    @abstractmethod
    def generate_response(self, messages: List[ChatMessage], **kwargs) -> str:
        """Generate a response from the provider"""
        pass

    @abstractmethod
    def get_model_info(self) -> Dict[str, Any]:
        """Get information about the current model"""
        pass

    @abstractmethod
    def get_capabilities(self) -> ProviderCapabilities:
        """Get provider capabilities"""
        pass

    def test_connection(self) -> bool:
        """Test if the provider is working"""
        try:
            if not self.initialized:
                self.initialize()

            # Simple test
            test_messages = [ChatMessage(role="user", content="Hello")]
            response = self.generate_response(test_messages, max_tokens=10)

            return bool(response and len(response.strip()) > 0)

        except Exception:
            return False

    def is_available(self) -> bool:
        """Check if the provider is available"""
        return self.initialized


class OllamaProvider(LLMProvider):
    """Provider for Ollama models"""

    def __init__(self, config: LLMConfig):
        super().__init__(config)
        self.client = None

    def initialize(self) -> None:
        """Initialize Ollama client"""
        try:
            from openai import OpenAI

            self.client = OpenAI(
                base_url=self.config.base_url, api_key=self.config.api_key or "ollama"
            )
            self.initialized = True

        except Exception as e:
            raise LLMError(f"Failed to initialize Ollama provider: {str(e)}") from e

    def generate_response(self, messages: List[ChatMessage], **kwargs) -> str:
        """Generate response using Ollama"""
        try:
            if not self.initialized:
                self.initialize()

            # Convert messages to OpenAI format
            openai_messages = [
                {"role": msg.role, "content": msg.content} for msg in messages
            ]

            # Prepare request
            request_params = {
                "model": self.config.model,
                "messages": openai_messages,
                "temperature": kwargs.get("temperature", self.config.temperature),
                "max_tokens": kwargs.get("max_tokens", self.config.max_tokens),
            }

            # Make request
            response = self.client.chat.completions.create(**request_params)
            return response.choices[0].message.content

        except Exception as e:
            raise LLMError(f"Ollama request failed: {str(e)}") from e

    def get_model_info(self) -> Dict[str, Any]:
        """Get Ollama model information"""
        return {
            "provider": "ollama",
            "model": self.config.model,
            "base_url": self.config.base_url,
            "api_key_set": bool(self.config.api_key),
            "initialized": self.initialized,
        }

    def get_capabilities(self) -> ProviderCapabilities:
        """Get Ollama capabilities"""
        return ProviderCapabilities(
            supports_chat=True,
            supports_completion=True,
            supports_streaming=True,
            requires_api_key=False,
            max_tokens=8192,
            context_length=8192,
        )


class OpenAIProvider(LLMProvider):
    """Provider for OpenAI models"""

    def __init__(self, config: LLMConfig):
        super().__init__(config)
        self.client = None

    def initialize(self) -> None:
        """Initialize OpenAI client"""
        try:
            from openai import OpenAI

            self.client = OpenAI(
                api_key=self.config.api_key,
                base_url=self.config.base_url if self.config.base_url else None,
            )
            self.initialized = True

        except Exception as e:
            raise LLMError(f"Failed to initialize OpenAI provider: {str(e)}") from e

    def generate_response(self, messages: List[ChatMessage], **kwargs) -> str:
        """Generate response using OpenAI"""
        try:
            if not self.initialized:
                self.initialize()

            # Convert messages to OpenAI format
            openai_messages = [
                {"role": msg.role, "content": msg.content} for msg in messages
            ]

            # Prepare request
            request_params = {
                "model": self.config.model,
                "messages": openai_messages,
                "temperature": kwargs.get("temperature", self.config.temperature),
                "max_tokens": kwargs.get("max_tokens", self.config.max_tokens),
            }

            # Make request
            response = self.client.chat.completions.create(**request_params)
            return response.choices[0].message.content

        except Exception as e:
            raise LLMError(f"OpenAI request failed: {str(e)}") from e

    def get_model_info(self) -> Dict[str, Any]:
        """Get OpenAI model information"""
        return {
            "provider": "openai",
            "model": self.config.model,
            "base_url": self.config.base_url,
            "api_key_set": bool(self.config.api_key),
            "initialized": self.initialized,
        }

    def get_capabilities(self) -> ProviderCapabilities:
        """Get OpenAI capabilities"""
        return ProviderCapabilities(
            supports_chat=True,
            supports_completion=True,
            supports_streaming=True,
            requires_api_key=True,
            max_tokens=8192,
            context_length=8192,
        )


class ONNXProvider(LLMProvider):
    """Provider for ONNX models"""

    def __init__(self, config: LLMConfig):
        super().__init__(config)
        self.onnx_config = config.onnx
        self.onnx_client = None

    def initialize(self) -> None:
        """Initialize ONNX client"""
        try:
            self.onnx_client = ONNXClient(self.onnx_config)
            self.onnx_client.initialize()
            self.initialized = True

        except Exception as e:
            raise LLMError(f"Failed to initialize ONNX provider: {str(e)}") from e

    def generate_response(self, messages: List[ChatMessage], **kwargs) -> str:
        """Generate response using ONNX"""
        try:
            if not self.initialized:
                self.initialize()

            return self.onnx_client.generate_response(messages, **kwargs)

        except Exception as e:
            raise LLMError(f"ONNX request failed: {str(e)}") from e

    def get_model_info(self) -> Dict[str, Any]:
        """Get ONNX model information"""
        try:
            if not self.initialized:
                self.initialize()

            return self.onnx_client.get_model_info()

        except Exception as e:
            return {
                "provider": "onnx",
                "model": self.onnx_config.model_name,
                "error": str(e),
                "initialized": self.initialized,
            }

    def get_capabilities(self) -> ProviderCapabilities:
        """Get ONNX capabilities"""
        return ProviderCapabilities(
            supports_chat=True,
            supports_completion=True,
            supports_streaming=False,
            supports_gpu=True,
            requires_api_key=False,
            supports_local_models=True,
            max_tokens=2048,
            context_length=2048,
        )

    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics for ONNX models"""
        if not self.initialized:
            self.initialize()

        return self.onnx_client.get_cache_stats()


class LLMProviderFactory:
    """Factory for creating LLM providers"""

    _providers: Dict[str, Type[LLMProvider]] = {
        "ollama": OllamaProvider,
        "openai": OpenAIProvider,
        "onnx": ONNXProvider,
    }

    @classmethod
    def create_provider(cls, config: LLMConfig) -> LLMProvider:
        """Create a provider based on the configuration"""
        provider_class = cls._providers.get(config.provider)

        if not provider_class:
            raise ConfigurationError(f"Unsupported provider: {config.provider}")

        return provider_class(config)

    @classmethod
    def get_supported_providers(cls) -> List[str]:
        """Get list of supported providers"""
        return list(cls._providers.keys())

    @classmethod
    def get_provider_capabilities(cls, provider_name: str) -> ProviderCapabilities:
        """Get capabilities for a specific provider"""
        provider_class = cls._providers.get(provider_name)
        if not provider_class:
            raise ConfigurationError(f"Unsupported provider: {provider_name}")

        # Create a dummy config to get capabilities
        config = LLMConfig(provider=provider_name)
        provider = provider_class(config)
        return provider.get_capabilities()

    @classmethod
    def register_provider(cls, name: str, provider_class: Type[LLMProvider]) -> None:
        """Register a new provider"""
        cls._providers[name] = provider_class

    @classmethod
    def is_provider_available(cls, provider_name: str) -> bool:
        """Check if a provider is available"""
        try:
            provider_class = cls._providers.get(provider_name)
            if not provider_class:
                return False

            # Check if required dependencies are available
            if provider_name == "onnx":
                try:
                    import onnxruntime
                    import transformers

                    return True
                except ImportError:
                    return False
            elif provider_name == "ollama":
                try:
                    import openai

                    return True
                except ImportError:
                    return False
            elif provider_name == "openai":
                try:
                    import openai

                    return True
                except ImportError:
                    return False

            return True

        except Exception:
            return False
