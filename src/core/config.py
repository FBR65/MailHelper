"""Configuration management for MailHelper"""

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Optional, Union

import tomli
import tomli_w
from pydantic import BaseModel, Field, field_validator

# Import ONNX config with forward reference
from ..llm.onnx.config import ONNXConfig


class ConfigurationError(Exception):
    """Exception raised for configuration errors"""

    pass


class ExchangeConfig(BaseModel):
    """Exchange configuration"""

    server: str = "outlook.office365.com"
    username: str = ""
    password: str = ""
    use_ssl: bool = True
    timeout: int = 30
    autodiscover: bool = True
    access_type: str = "delegate"
    server_url: Optional[str] = None

    @field_validator("timeout")
    @classmethod
    def validate_timeout(cls, v):
        if not 1 <= v <= 3600:
            raise ValueError("Timeout must be between 1 and 3600 seconds")
        return v

    def validate_server(self, server: str) -> bool:
        """Validate server address"""
        return bool(server and "." in server and server.strip())

    def validate_timeout(self, timeout: int) -> bool:
        """Validate timeout value"""
        return 15 <= timeout <= 250


class ClusteringConfig(BaseModel):
    """Clustering configuration"""

    algorithm: str = "kmeans"
    n_clusters: int = 5
    min_cluster_size: int = 3
    max_cluster_size: int = 100
    similarity_threshold: float = 0.7
    enable_clustering: bool = True
    clustering_interval: int = 24
    auto_clustering: bool = True
    subject_weight: float = 0.3
    body_weight: float = 0.7

    @field_validator("n_clusters")
    @classmethod
    def validate_n_clusters(cls, v):
        if not 1 <= v <= 20:
            raise ValueError("Number of clusters must be between 1 and 20")
        return v

    @field_validator("similarity_threshold")
    @classmethod
    def validate_similarity_threshold(cls, v):
        if not 0 <= v <= 1:
            raise ValueError("Similarity threshold must be between 0 and 1")
        return v

    @field_validator("subject_weight")
    @classmethod
    def validate_subject_weight(cls, v):
        if not 0 <= v <= 1:
            raise ValueError("Subject weight must be between 0 and 1")
        return v

    @field_validator("body_weight")
    @classmethod
    def validate_body_weight(cls, v):
        if not 0 <= v <= 1:
            raise ValueError("Body weight must be between 0 and 1")
        return v


class LLMConfig(BaseModel):
    """LLM configuration"""

    provider: str = "ollama"
    base_url: str = "http://localhost:11434/v1"
    model: str = "qwen2.5:latest"
    temperature: float = 0.7
    api_key: Optional[str] = None
    max_tokens: Optional[int] = None

    # ONNX-specific configuration
    onnx: ONNXConfig = Field(default_factory=ONNXConfig)

    @field_validator("temperature")
    @classmethod
    def validate_temperature(cls, v):
        if not 0 <= v <= 2:
            raise ValueError("Temperature must be between 0 and 2")
        return v

    @field_validator("provider")
    @classmethod
    def validate_provider(cls, v):
        """Validate LLM provider"""
        from ..llm.providers import LLMProviderFactory

        if v not in LLMProviderFactory.get_supported_providers():
            raise ValueError(f"Unsupported provider: {v}")
        return v

    def validate_provider(self, provider: str) -> bool:
        """Validate LLM provider"""
        return provider in ["ollama", "openai", "anthropic"]

    def validate_temperature(self, temperature: float) -> bool:
        """Validate temperature value"""
        return 0 <= temperature <= 1


class StorageConfig(BaseModel):
    """Storage configuration"""

    storage_type: str = "file"
    storage_path: str = "storage"
    base_path: str = "storage"  # Hinzugefügt für Testkompatibilität
    backup_enabled: bool = True
    backup_interval: int = 24
    encryption_enabled: bool = False
    compression_enabled: bool = True
    retention_days: int = 30

    @field_validator("backup_interval")
    @classmethod
    def validate_backup_interval(cls, v):
        if not 1 <= v <= 168:
            raise ValueError("Backup interval must be between 1 and 168 hours")
        return v

    @field_validator("retention_days")
    @classmethod
    def validate_retention_days(cls, v):
        if not 1 <= v <= 365:
            raise ValueError("Retention days must be between 1 and 365")
        return v

    def validate_storage_type(self, storage_type: str) -> bool:
        """Validate storage type"""
        valid_types = ["file", "database", "memory"]
        return storage_type in valid_types

    def validate_backup_interval(self, backup_interval: int) -> bool:
        """Validate backup interval"""
        return 1 <= backup_interval <= 168

    def get_resolved_base_path(self) -> Path:
        """Get resolved base path for storage"""
        return Path(self.base_path)

    def get_cluster_path(self) -> Path:
        """Get cluster data path"""
        return Path(self.base_path) / "cluster_data"

    def get_config_path(self) -> Path:
        """Get configuration path"""
        return Path(self.base_path) / "config"

    def get_credential_path(self) -> Path:
        """Get credential path"""
        return Path(self.base_path) / "credentials"


class FrontendConfig(BaseModel):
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

    def validate_theme(self, theme: str) -> bool:
        """Validate theme value"""
        valid_themes = ["monochrome", "dark", "light"]
        return theme in valid_themes

    def validate_port(self, port: int) -> bool:
        """Validate port value"""
        return 1024 <= port <= 65535

    def validate_dimensions(self, height: int, width: int) -> bool:
        """Validate dimensions"""
        return (
            400 <= height <= 4000
            and 400 <= width <= 4000
            and height * width <= 1920 * 1080
        )

    def validate_server(self, server: str) -> bool:
        """Validate server address"""
        return (
            server
            and "." in server
            and not server.startswith("http://")
            and not server.startswith("https://")
        )

    def validate_timeout(self, timeout: int) -> bool:
        """Validate timeout value"""
        return 15 <= timeout <= 300

    def validate_provider(self, provider: str) -> bool:
        """Validate LLM provider"""
        valid_providers = ["ollama", "openai", "anthropic"]
        return provider in valid_providers

    def validate_temperature(self, temperature: float) -> bool:
        """Validate temperature value"""
        return 0 <= temperature <= 2

    def validate_storage_type(self, storage_type: str) -> bool:
        """Validate storage type"""
        valid_types = ["file", "database"]
        return storage_type in valid_types

    def validate_backup_interval(self, backup_interval: int) -> bool:
        """Validate backup interval"""
        return 1 <= backup_interval <= 168

    def validate_plugin_name(self, plugin_name: str) -> bool:
        """Validate plugin name"""
        return bool(
            plugin_name
            and plugin_name[0].isalpha()
            and plugin_name.replace("_", "").isalnum()
        )

    def get(self, key: str, default=None):
        """Dictionary-like get method for compatibility"""
        try:
            return getattr(self, key)
        except AttributeError:
            return default


@dataclass
class PluginConfig:
    """Plugin configuration"""

    plugin_dir: str = "plugins"
    enabled_plugins: list[str] = field(default_factory=list)
    disabled_plugins: list[str] = field(default_factory=list)
    auto_load: bool = True
    plugin_timeout: int = 30

    def validate_plugin_name(self, plugin_name: str) -> bool:
        """Validate plugin name"""
        return bool(
            plugin_name
            and plugin_name[0].isalpha()
            and plugin_name.replace("_", "").isalnum()
        )

    def validate_plugin_timeout(self, plugin_timeout: int) -> bool:
        """Validate plugin timeout"""
        return 30 <= plugin_timeout <= 300

    def items(self):
        """Dictionary-like items method for compatibility"""
        return {
            "plugin_dir": self.plugin_dir,
            "enabled_plugins": self.enabled_plugins,
            "disabled_plugins": self.disabled_plugins,
            "auto_load": self.auto_load,
            "plugin_timeout": self.plugin_timeout,
        }.items()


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

        # Convert empty strings to appropriate defaults
        processed_data = {}
        for key, value in config_data.items():
            if isinstance(value, dict):
                processed_dict = {}
                for sub_key, sub_value in value.items():
                    if sub_value == "":
                        if sub_key in ["api_key", "password", "username"]:
                            processed_dict[sub_key] = ""
                        elif sub_key == "max_tokens":
                            processed_dict[sub_key] = None
                        else:
                            processed_dict[sub_key] = sub_value
                    else:
                        processed_dict[sub_key] = sub_value
                processed_data[key] = processed_dict
            else:
                processed_data[key] = value

        return cls(**processed_data)

    def to_file(self, config_path: Union[str, Path]) -> None:
        """Save configuration to file"""
        config_path = Path(config_path)
        config_path.parent.mkdir(parents=True, exist_ok=True)

        with open(config_path, "wb") as f:
            import tomli_w

            # Convert None values to empty strings for TOML serialization
            config_dict = self.model_dump()
            for key, value in config_dict.items():
                if isinstance(value, dict):
                    for sub_key, sub_value in value.items():
                        if sub_value is None:
                            config_dict[key][sub_key] = ""
            tomli_w.dump(config_dict, f)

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
            self._config = config
            return config

        try:
            self._config = Config.from_file(config_path)
            return self._config
        except Exception as e:
            # If there's an error loading the config, create a default one
            config = Config()
            config.to_file(config_path)
            self._config = config
            return config

    def save_config(self, config: Config) -> None:
        """Save configuration to file"""
        try:
            config.to_file(self.get_config_path())
            self._config = config
        except Exception as e:
            raise ConfigurationError(f"Failed to save configuration: {e}")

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
        config = self.get_config()
        if section == "app":
            return config.frontend
        elif section == "exchange":
            return config.exchange
        elif section == "llm":
            return config.llm
        elif section == "storage":
            return config.storage
        elif section == "plugin":
            return config.plugin
        else:
            raise ValueError(f"Unknown section: {section}")

    def update_config_section(self, section: str, config: Any) -> None:
        """Update configuration section"""
        current_config = self.get_config()
        if section == "app":
            current_config.frontend = config
        elif section == "exchange":
            current_config.exchange = config
        elif section == "llm":
            current_config.llm = config
        elif section == "storage":
            current_config.storage = config
        elif section == "plugin":
            current_config.plugin = config
        else:
            raise ValueError(f"Unknown section: {section}")
        self.save_config(current_config)

    def validate_config(self) -> bool:
        """Validate configuration"""
        try:
            config = self.get_config()
            # Validate frontend config
            if not (1024 <= config.frontend.port <= 65535):
                return False
            if not (
                400 <= config.frontend.height <= 4000
                and 400 <= config.frontend.width <= 4000
            ):
                return False

            # Validate exchange config
            if not config.exchange.validate_server(config.exchange.server):
                return False
            if not config.exchange.validate_timeout(config.exchange.timeout):
                return False

            # Validate LLM config
            if not config.llm.validate_provider(config.llm.provider):
                return False
            if not config.llm.validate_temperature(config.llm.temperature):
                return False

            # Validate storage config
            if not config.storage.validate_storage_type(config.storage.storage_type):
                return False
            if not config.storage.validate_backup_interval(
                config.storage.backup_interval
            ):
                return False

            # Validate plugin config
            if not config.plugin.validate_plugin_name(config.plugin.plugin_dir):
                return False

            return True
        except Exception:
            return False

    def get_config_summary(self) -> Dict[str, Any]:
        """Get configuration summary"""
        config = self.get_config()
        return {
            "app": {
                "theme": config.frontend.theme,
                "title": config.frontend.title,
                "port": config.frontend.port,
                "share": config.frontend.share,
                "height": config.frontend.height,
                "width": config.frontend.width,
            },
            "exchange": {
                "server": config.exchange.server,
                "username": config.exchange.username,
                "use_ssl": config.exchange.use_ssl,
                "timeout": config.exchange.timeout,
            },
            "llm": {
                "provider": config.llm.provider,
                "base_url": config.llm.base_url,
                "model": config.llm.model,
                "temperature": config.llm.temperature,
            },
            "storage": {
                "storage_type": config.storage.storage_type,
                "storage_path": config.storage.storage_path,
                "backup_enabled": config.storage.backup_enabled,
                "backup_interval": config.storage.backup_interval,
                "encryption_enabled": config.storage.encryption_enabled,
            },
            "plugin": {
                "plugin_dir": config.plugin.plugin_dir,
                "enabled_plugins": config.plugin.enabled_plugins,
                "disabled_plugins": config.plugin.disabled_plugins,
                "auto_load": config.plugin.auto_load,
                "plugin_timeout": config.plugin.plugin_timeout,
            },
        }

    def export_config(self) -> Dict[str, Any]:
        """Export configuration to dictionary"""
        config = self.get_config()
        result = config.model_dump()
        # Rename frontend to app for backward compatibility
        if "frontend" in result:
            result["app"] = result.pop("frontend")
        return result

    def import_config(self, config_dict: Dict[str, Any]) -> None:
        """Import configuration from dictionary"""
        # Convert app to frontend for compatibility
        if "app" in config_dict:
            config_dict["frontend"] = config_dict.pop("app")

        config = Config(**config_dict)
        self.save_config(config)

    def __enter__(self):
        """Context manager entry"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        pass


# Legacy functions for backward compatibility
def load_config(config_path: Union[str, Path]) -> Config:
    """Load configuration from file - legacy function"""
    try:
        return Config.from_file(config_path)
    except FileNotFoundError:
        raise ConfigurationError(f"Configuration file not found: {config_path}")
    except Exception as e:
        raise ConfigurationError(f"Invalid configuration format: {e}")


def save_config(config: Config, config_path: Union[str, Path]) -> None:
    """Save configuration to file - legacy function"""
    try:
        config.to_file(config_path)
    except Exception as e:
        raise ConfigurationError(f"Failed to save configuration: {e}")
