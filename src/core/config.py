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
    storage_type: str = "file"
    storage_path: str = "storage"
    backup_enabled: bool = True
    backup_interval: int = 24
    encryption_enabled: bool = False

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
    server: str = "outlook.office365.com"
    username: str = ""
    password: str = ""
    use_ssl: bool = True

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

    @field_validator("subject_weight", "body_weight")
    @classmethod
    def validate_weights(cls, v):
        if not 0 <= v <= 1:
            raise ValueError("Weight must be between 0 and 1")
        return v

    @field_validator("subject_weight", "body_weight")
    @classmethod
    def validate_weights_sum(cls, v, info):
        # In Pydantic v2, we need to get the field values from the info object
        if info.field_name == "subject_weight":
            subject_weight = v
            body_weight = info.data.get("body_weight")
            if body_weight is not None and subject_weight + body_weight != 1.0:
                raise ValueError("Subject weight + body weight must equal 1.0")
        elif info.field_name == "body_weight":
            body_weight = v
            subject_weight = info.data.get("subject_weight")
            if subject_weight is not None and subject_weight + body_weight != 1.0:
                raise ValueError("Subject weight + body weight must equal 1.0")
        return v


@dataclass
class LLMConfig:
    """LLM configuration"""

    provider: str = "ollama"
    base_url: str = "http://localhost:11434/v1"
    model: str = "qwen2.5:latest"
    temperature: float = 0.7
    api_key: Optional[str] = None
    max_tokens: Optional[int] = None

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


# Legacy class names for backward compatibility
class AppConfig(FrontendConfig):
    """Legacy AppConfig class - alias for FrontendConfig"""

    pass


class PluginConfig(BaseModel):
    """Plugin configuration"""

    plugin_dir: str = "plugins"
    enabled_plugins: list = Field(default_factory=list)
    disabled_plugins: list = Field(default_factory=list)
    auto_load: bool = True
    plugin_timeout: int = 30


class Config(BaseModel):
    """Main configuration class"""

    exchange: ExchangeConfig = Field(default_factory=ExchangeConfig)
    clustering: ClusteringConfig = Field(default_factory=ClusteringConfig)
    llm: LLMConfig = Field(default_factory=LLMConfig)
    storage: StorageConfig = Field(default_factory=StorageConfig)
    frontend: FrontendConfig = Field(default_factory=FrontendConfig)
    plugin: PluginConfig = Field(default_factory=PluginConfig)

    # Legacy property for backward compatibility
    @property
    def app(self) -> FrontendConfig:
        """Legacy property for app configuration"""
        return self.frontend

    @app.setter
    def app(self, value: FrontendConfig) -> None:
        """Legacy property setter for app configuration"""
        self.frontend = value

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

    # Additional methods for backward compatibility
    def get_config_section(self, section: str) -> Any:
        """Get configuration section"""
        if section == "app":
            return self.config.frontend
        elif section == "exchange":
            return self.config.exchange
        elif section == "llm":
            return self.config.llm
        elif section == "storage":
            return self.config.storage
        elif section == "plugin":
            return self.config.plugin
        else:
            raise ValueError(f"Unknown section: {section}")

    def update_config_section(self, section: str, config: Any) -> None:
        """Update configuration section"""
        if section == "app":
            self.config.frontend = config
        elif section == "exchange":
            self.config.exchange = config
        elif section == "llm":
            self.config.llm = config
        elif section == "storage":
            self.config.storage = config
        elif section == "plugin":
            self.config.plugin = config
        else:
            raise ValueError(f"Unknown section: {section}")
        self.save_config(self.config)

    def validate_config(self) -> bool:
        """Validate configuration"""
        try:
            # Basic validation - check if required fields are present
            if not self.config.frontend.theme:
                return False
            if not self.config.exchange.server:
                return False
            if not self.config.llm.provider:
                return False
            if not self.config.storage.base_path:
                return False
            return True
        except Exception:
            return False

    def get_config_summary(self) -> Dict[str, Any]:
        """Get configuration summary"""
        return {
            "app": {
                "theme": self.config.frontend.theme,
                "title": self.config.frontend.title,
                "port": self.config.frontend.port,
                "share": self.config.frontend.share,
                "height": self.config.frontend.height,
                "width": self.config.frontend.width,
            },
            "exchange": {
                "server": self.config.exchange.server,
                "username": self.config.exchange.username,
                "password": self.config.exchange.password,
                "use_ssl": self.config.exchange.use_ssl,
                "timeout": self.config.exchange.timeout,
            },
            "llm": {
                "provider": self.config.llm.provider,
                "base_url": self.config.llm.base_url,
                "model": self.config.llm.model,
                "temperature": self.config.llm.temperature,
                "api_key": self.config.llm.api_key,
            },
            "storage": {
                "storage_type": self.config.storage.storage_type,
                "storage_path": self.config.storage.storage_path,
                "backup_enabled": self.config.storage.backup_enabled,
                "backup_interval": self.config.storage.backup_interval,
                "encryption_enabled": self.config.storage.encryption_enabled,
            },
            "plugin": {
                "plugin_dir": self.config.plugin.plugin_dir,
                "enabled_plugins": self.config.plugin.enabled_plugins,
                "disabled_plugins": self.config.plugin.disabled_plugins,
                "auto_load": self.config.plugin.auto_load,
                "plugin_timeout": self.config.plugin.plugin_timeout,
            },
        }

    def export_config(self) -> Dict[str, Any]:
        """Export configuration to dictionary"""
        return self.config.dict()

    def import_config(self, config_dict: Dict[str, Any]) -> None:
        """Import configuration from dictionary"""
        self.config = Config(**config_dict)
        self.save_config(self.config)

    def __enter__(self):
        """Context manager entry"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        pass


# Global configuration manager instance
config_manager = ConfigManager()


# Legacy functions for backward compatibility
def load_config(config_path: Union[str, Path]) -> Config:
    """Load configuration from file - legacy function"""
    return Config.from_file(config_path)


def save_config(config: Config, config_path: Union[str, Path]) -> None:
    """Save configuration to file - legacy function"""
    config.to_file(config_path)
