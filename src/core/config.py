"""
Configuration management for MailHelper
"""

import os
from pathlib import Path
from typing import Any, Dict, Optional, Union
from dataclasses import dataclass, field
import tomli
from pydantic import BaseModel, Field, field_validator


@dataclass
class StorageConfig:
    """Storage configuration"""

    base_path: str = "%USERPROFILE%\\MailHelper\\storage"
    cluster_dir: str = "cluster_data"
    config_dir: str = "config"
    credential_dir: str = "credentials"

    def get_resolved_base_path(self) -> Path:
        """Resolve base path with environment variables"""
        resolved_path = self.base_path.replace("%USERPROFILE%", os.path.expanduser("~"))
        return Path(resolved_path)

    def get_cluster_path(self) -> Path:
        """Get cluster data path"""
        return self.get_resolved_base_path() / self.cluster_dir

    def get_config_path(self) -> Path:
        """Get config path"""
        return self.get_resolved_base_path() / self.config_dir

    def get_credential_path(self) -> Path:
        """Get credential path"""
        return self.get_resolved_base_path() / self.credential_dir


@dataclass
class ExchangeConfig:
    """Exchange server configuration"""

    autodiscover: bool = True
    access_type: str = "delegate"
    timeout: int = 300
    server_url: Optional[str] = None

    @field_validator("access_type")
    @classmethod
    def validate_access_type(cls, v):
        valid_types = ["delegate", "restricted"]
        if v not in valid_types:
            raise ValueError(f"access_type must be one of {valid_types}")
        return v


@dataclass
class ClusteringConfig:
    """Clustering configuration"""

    subject_weight: float = 0.3
    body_weight: float = 0.7
    min_cluster_size: int = 2
    max_features: int = 1000

    @field_validator("subject_weight", "body_weight", mode="before")
    @classmethod
    def validate_weights(cls, v):
        if not 0 <= v <= 1:
            raise ValueError("Weight must be between 0 and 1")
        return v

    @field_validator("subject_weight", "body_weight")
    @classmethod
    def validate_weights_sum(cls, values):
        if "subject_weight" in values and "body_weight" in values:
            if values["subject_weight"] + values["body_weight"] != 1.0:
                raise ValueError("Subject weight + body weight must equal 1.0")
        return values


@dataclass
class LLMConfig:
    """LLM configuration"""

    provider: str = "ollama"
    base_url: str = "http://localhost:11434/v1"
    model: str = "qwen2.5:latest"
    temperature: float = 0.7
    api_key: Optional[str] = None

    @field_validator("temperature")
    @classmethod
    def validate_temperature(cls, v):
        if not 0 <= v <= 2:
            raise ValueError("Temperature must be between 0 and 2")
        return v


@dataclass
class FrontendConfig:
    """Frontend configuration"""

    theme: str = "monochrome"
    title: str = "MailHelper"
    port: int = 7860
    share: bool = False
    height: int = 800
    width: int = 1200


class Config(BaseModel):
    """Main configuration class"""

    exchange: ExchangeConfig = Field(default_factory=ExchangeConfig)
    clustering: ClusteringConfig = Field(default_factory=ClusteringConfig)
    llm: LLMConfig = Field(default_factory=LLMConfig)
    storage: StorageConfig = Field(default_factory=StorageConfig)
    frontend: FrontendConfig = Field(default_factory=FrontendConfig)

    @classmethod
    def from_file(cls, config_path: Union[str, Path]) -> "Config":
        """Load configuration from file"""
        config_path = Path(config_path)
        if not config_path.exists():
            raise FileNotFoundError(f"Configuration file not found: {config_path}")

        with open(config_path, "rb") as f:
            config_data = tomli.load(f)

        return cls(**config_data)

    def to_file(self, config_path: Union[str, Path]) -> None:
        """Save configuration to file"""
        config_path = Path(config_path)
        config_path.parent.mkdir(parents=True, exist_ok=True)

        with open(config_path, "wb") as f:
            tomli.dump(self.dict(), f)

    def get_env_llm_api_key(self) -> Optional[str]:
        """Get API key from environment variable"""
        return os.getenv("OPENAI_API_KEY")


class ConfigManager:
    """Configuration manager for handling configuration files"""

    def __init__(self, config_dir: Optional[Path] = None):
        self.config_dir = config_dir or Path.cwd() / "config"
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self._config: Optional[Config] = None

    def get_config_path(self) -> Path:
        """Get configuration file path"""
        return self.config_dir / "default.toml"

    def load_config(self) -> Config:
        """Load configuration from file"""
        config_path = self.get_config_path()
        if not config_path.exists():
            # Create default configuration
            config = Config()
            config.to_file(config_path)
            return config

        self._config = Config.from_file(config_path)
        return self._config

    def save_config(self, config: Config) -> None:
        """Save configuration to file"""
        config.to_file(self.get_config_path())
        self._config = config

    def get_config(self) -> Config:
        """Get current configuration"""
        if self._config is None:
            self._config = self.load_config()
        return self._config

    def update_config(self, **kwargs) -> None:
        """Update configuration with new values"""
        config = self.get_config()
        for key, value in kwargs.items():
            if hasattr(config, key):
                setattr(config, key, value)
        self.save_config(config)

    def reset_config(self) -> None:
        """Reset configuration to defaults"""
        config = Config()
        self.save_config(config)
        self._config = config


# Global configuration manager instance
config_manager = ConfigManager()
