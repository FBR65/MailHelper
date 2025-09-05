"""
LLM client with OpenAI compatible interface
"""

import logging
import json
from typing import Dict, List, Any, Optional, Union
from dataclasses import dataclass, asdict, field
from datetime import datetime
import os

from openai import OpenAI
import requests

from ..core.exceptions import LLMError, ConfigurationError
from ..core.logging_config import get_logger
from ..core.config import LLMConfig as CoreLLMConfig, LLMConfig

logger = get_logger("llm")


@dataclass
class ChatMessage:
    """Chat message structure"""

    role: str  # "system", "user", "assistant"
    content: str
    timestamp: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ChatMessage":
        """Create from dictionary"""
        return cls(
            role=data["role"],
            content=data["content"],
            timestamp=datetime.fromisoformat(data["timestamp"])
            if "timestamp" in data
            else datetime.now(),
        )


class LLMClient:
    """LLM client with OpenAI compatible interface"""

    def __init__(self, config: CoreLLMConfig):
        self.config = config
        self.client = None
        self._initialize_client()

    def _initialize_client(self) -> None:
        """Initialize the LLM client"""
        try:
            if self.config.provider == "ollama":
                # For Ollama, we use the OpenAI client with Ollama's API
                self.client = OpenAI(
                    base_url=self.config.base_url,
                    api_key=self.config.api_key
                    or "ollama",  # Use "ollama" as fallback for Ollama
                )
                logger.info(
                    f"Initialized Ollama client with model: {self.config.model}"
                )
            elif self.config.provider == "openai":
                # For OpenAI, we use the official OpenAI client
                self.client = OpenAI(
                    api_key=self.config.api_key,
                    base_url=self.config.base_url if self.config.base_url else None,
                )
                logger.info(
                    f"Initialized OpenAI client with model: {self.config.model}"
                )
            else:
                raise ConfigurationError(
                    f"Unsupported provider: {self.config.provider}"
                )

        except Exception as e:
            logger.error(f"Failed to initialize LLM client: {str(e)}")
            raise LLMError(f"Failed to initialize LLM client: {str(e)}")

    def chat(self, messages: List[ChatMessage], **kwargs) -> str:
        """Send a chat completion request"""
        try:
            # Convert messages to the format expected by OpenAI
            openai_messages = [
                {"role": msg.role, "content": msg.content} for msg in messages
            ]

            # Prepare request parameters
            request_params = {
                "model": self.config.model,
                "messages": openai_messages,
                "temperature": kwargs.get("temperature", self.config.temperature),
                "max_tokens": kwargs.get("max_tokens", self.config.max_tokens),
            }

            # Add optional parameters if provided
            if "top_p" in kwargs:
                request_params["top_p"] = kwargs["top_p"]
            if "frequency_penalty" in kwargs:
                request_params["frequency_penalty"] = kwargs["frequency_penalty"]
            if "presence_penalty" in kwargs:
                request_params["presence_penalty"] = kwargs["presence_penalty"]

            logger.info(f"Sending chat request to {self.config.provider}")
            logger.debug(f"Request parameters: {request_params}")

            # Make the request
            response = self.client.chat.completions.create(**request_params)

            # Extract the response content
            content = response.choices[0].message.content

            logger.info(f"Received response from {self.config.provider}")
            logger.debug(f"Response length: {len(content)} characters")

            return content

        except Exception as e:
            logger.error(f"Chat request failed: {str(e)}")
            raise LLMError(f"Chat request failed: {str(e)}")

    def test_model(self) -> bool:
        """Test if the model is accessible"""
        try:
            # Send a simple test message
            messages = [ChatMessage(role="user", content="Hello")]
            response = self.chat(messages, max_tokens=10)

            if response and len(response.strip()) > 0:
                logger.info(f"Model test successful for {self.config.model}")
                return True
            else:
                logger.warning(
                    f"Model test returned empty response for {self.config.model}"
                )
                return False

        except Exception as e:
            logger.error(f"Model test failed for {self.config.model}: {str(e)}")
            return False

    def get_model_info(self) -> Dict[str, Any]:
        """Get information about the current model"""
        try:
            # For now, return basic config info
            # In a more advanced implementation, you could query the model directly
            return {
                "provider": self.config.provider,
                "model": self.config.model,
                "base_url": self.config.base_url,
                "api_key": self.config.api_key,
                "temperature": self.config.temperature,
            }
        except Exception as e:
            logger.error(f"Failed to get model info: {str(e)}")
            return {}

    def close(self) -> None:
        """Close the client connection"""
        try:
            if self.client:
                # The OpenAI client doesn't have an explicit close method
                # but we can clean up resources
                self.client = None
                logger.info("LLM client closed")
        except Exception as e:
            logger.error(f"Error closing LLM client: {str(e)}")
