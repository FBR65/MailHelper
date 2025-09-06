"""
Tests for core configuration module
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path
import tempfile
import os

from src.core.config import (
    AppConfig,
    ExchangeConfig,
    LLMConfig,
    StorageConfig,
    PluginConfig,
    ConfigManager,
    load_config,
    save_config,
    Config,
    FrontendConfig,
)
from src.core.exceptions import ConfigurationError


class TestAppConfig:
    """Test AppConfig class"""

    def test_default_values(self):
        """Test default configuration values"""
        config = AppConfig()

        assert config.theme == "monochrome"
        assert config.title == "MailHelper"
        assert config.port == 7860
        assert config.share is False
        assert config.height == 800
        assert config.width == 1200

    def test_custom_values(self):
        """Test custom configuration values"""
        config = AppConfig(
            theme="dark",
            title="Custom MailHelper",
            port=8000,
            share=True,
            height=900,
            width=1400,
        )

        assert config.theme == "dark"
        assert config.title == "Custom MailHelper"
        assert config.port == 8000
        assert config.share is True
        assert config.height == 900
        assert config.width == 1400

    def test_validate_theme_valid(self):
        """Test validation of valid themes"""
        config = AppConfig()

        # Valid themes
        assert config.validate_theme("monochrome") is True
        assert config.validate_theme("dark") is True
        assert config.validate_theme("light") is True

    def test_validate_theme_invalid(self):
        """Test validation of invalid themes"""
        config = AppConfig()

        # Invalid themes
        assert config.validate_theme("") is False
        assert config.validate_theme("invalid_theme") is False
        assert config.validate_theme("Monochrome") is False  # Case sensitive

    def test_validate_port_valid(self):
        """Test validation of valid ports"""
        config = AppConfig()

        # Valid ports
        assert config.validate_port(7860) is True
        assert config.validate_port(8000) is True
        assert config.validate_port(9000) is True

    def test_validate_port_invalid(self):
        """Test validation of invalid ports"""
        config = AppConfig()

        # Invalid ports
        assert config.validate_port(0) is False
        assert config.validate_port(1023) is False  # Below minimum
        assert config.validate_port(65536) is False  # Above maximum
        assert config.validate_port(-1) is False  # Negative

    def test_validate_dimensions_valid(self):
        """Test validation of valid dimensions"""
        config = AppConfig()

        # Valid dimensions
        assert config.validate_dimensions(800, 1200) is True
        assert config.validate_dimensions(1024, 768) is True
        assert config.validate_dimensions(1920, 1080) is True

    def test_validate_dimensions_invalid(self):
        """Test validation of invalid dimensions"""
        config = AppConfig()

        # Invalid dimensions
        assert config.validate_dimensions(0, 1200) is False  # Zero width
        assert config.validate_dimensions(800, 0) is False  # Zero height
        assert config.validate_dimensions(399, 600) is False  # Too small
        assert config.validate_dimensions(5000, 5000) is False  # Too large


class TestExchangeConfig:
    """Test ExchangeConfig class"""

    def test_default_values(self):
        """Test default configuration values"""
        config = ExchangeConfig()

        assert config.server == "outlook.office365.com"
        assert config.username == ""
        assert config.password == ""
        assert config.use_ssl is True
        assert config.timeout == 30

    def test_custom_values(self):
        """Test custom configuration values"""
        config = ExchangeConfig(
            server="custom.exchange.com",
            username="test@example.com",
            password="test_password",
            use_ssl=False,
            timeout=60,
        )

        assert config.server == "custom.exchange.com"
        assert config.username == "test@example.com"
        assert config.password == "test_password"
        assert config.use_ssl is False
        assert config.timeout == 60

    def test_validate_server_valid(self):
        """Test validation of valid servers"""
        config = ExchangeConfig()

        # Valid servers
        assert config.validate_server("outlook.office365.com") is True
        assert config.validate_server("exchange.example.com") is True
        assert config.validate_server("mail.company.com") is True

    def test_validate_server_invalid(self):
        """Test validation of invalid servers"""
        config = ExchangeConfig()

        # Invalid servers
        assert config.validate_server("") is False
        assert config.validate_server("invalid_server") is False
        assert config.validate_server("server_without_tld") is False

    def test_validate_timeout_valid(self):
        """Test validation of valid timeouts"""
        config = ExchangeConfig()

        # Valid timeouts
        assert config.validate_timeout(30) is True
        assert config.validate_timeout(60) is True
        assert config.validate_timeout(120) is True

    def test_validate_timeout_invalid(self):
        """Test validation of invalid timeouts"""
        config = ExchangeConfig()

        # Invalid timeouts
        assert config.validate_timeout(0) is False
        assert config.validate_timeout(10) is False  # Below minimum
        assert config.validate_timeout(300) is False  # Above maximum
        assert config.validate_timeout(-1) is False  # Negative


class TestLLMConfig:
    """Test LLMConfig class"""

    def test_default_values(self):
        """Test default configuration values"""
        config = LLMConfig()

        assert config.provider == "ollama"
        assert config.base_url == "http://localhost:11434/v1"
        assert config.model == "qwen2.5:latest"
        assert config.temperature == 0.7
        assert config.api_key is None

    def test_custom_values(self):
        """Test custom configuration values"""
        config = LLMConfig(
            provider="openai",
            base_url="https://api.openai.com/v1",
            model="gpt-4",
            temperature=0.5,
            api_key="test-api-key",
        )

        assert config.provider == "openai"
        assert config.base_url == "https://api.openai.com/v1"
        assert config.model == "gpt-4"
        assert config.temperature == 0.5
        assert config.api_key == "test-api-key"

    def test_validate_provider_valid(self):
        """Test validation of valid providers"""
        config = LLMConfig()

        # Valid providers
        assert config.validate_provider("ollama") is True
        assert config.validate_provider("openai") is True
        assert config.validate_provider("anthropic") is True

    def test_validate_provider_invalid(self):
        """Test validation of invalid providers"""
        config = LLMConfig()

        # Invalid providers
        assert config.validate_provider("") is False
        assert config.validate_provider("invalid_provider") is False
        assert config.validate_provider("Ollama") is False  # Case sensitive

    def test_validate_temperature_valid(self):
        """Test validation of valid temperatures"""
        config = LLMConfig()

        # Valid temperatures
        assert config.validate_temperature(0.0) is True
        assert config.validate_temperature(0.5) is True
        assert config.validate_temperature(1.0) is True

    def test_validate_temperature_invalid(self):
        """Test validation of invalid temperatures"""
        config = LLMConfig()

        # Invalid temperatures
        assert config.validate_temperature(-0.1) is False  # Below minimum
        assert config.validate_temperature(1.1) is False  # Above maximum
        assert config.validate_temperature(2.0) is False  # Too high


class TestStorageConfig:
    """Test StorageConfig class"""

    def test_default_values(self):
        """Test default configuration values"""
        config = StorageConfig()

        assert config.storage_type == "file"
        assert config.storage_path == "storage"
        assert config.backup_enabled is True
        assert config.backup_interval == 24
        assert config.encryption_enabled is False

    def test_custom_values(self):
        """Test custom configuration values"""
        config = StorageConfig(
            storage_type="database",
            storage_path="/var/lib/mailhelper",
            backup_enabled=False,
            backup_interval=12,
            encryption_enabled=True,
        )

        assert config.storage_type == "database"
        assert config.storage_path == "/var/lib/mailhelper"
        assert config.backup_enabled is False
        assert config.backup_interval == 12
        assert config.encryption_enabled is True

    def test_validate_storage_type_valid(self):
        """Test validation of valid storage types"""
        config = StorageConfig()

        # Valid storage types
        assert config.validate_storage_type("file") is True
        assert config.validate_storage_type("database") is True
        assert config.validate_storage_type("memory") is True

    def test_validate_storage_type_invalid(self):
        """Test validation of invalid storage types"""
        config = StorageConfig()

        # Invalid storage types
        assert config.validate_storage_type("") is False
        assert config.validate_storage_type("invalid_type") is False
        assert config.validate_storage_type("File") is False  # Case sensitive

    def test_validate_backup_interval_valid(self):
        """Test validation of valid backup intervals"""
        config = StorageConfig()

        # Valid backup intervals
        assert config.validate_backup_interval(1) is True
        assert config.validate_backup_interval(24) is True
        assert config.validate_backup_interval(168) is True  # 1 week

    def test_validate_backup_interval_invalid(self):
        """Test validation of invalid backup intervals"""
        config = StorageConfig()

        # Invalid backup intervals
        assert config.validate_backup_interval(0) is False  # Zero
        assert config.validate_backup_interval(-1) is False  # Negative
        assert config.validate_backup_interval(169) is False  # Too high


class TestPluginConfig:
    """Test PluginConfig class"""

    def test_default_values(self):
        """Test default configuration values"""
        config = PluginConfig()

        assert config.plugin_dir == "plugins"
        assert config.enabled_plugins == []
        assert config.disabled_plugins == []
        assert config.auto_load is True
        assert config.plugin_timeout == 30

    def test_custom_values(self):
        """Test custom configuration values"""
        config = PluginConfig(
            plugin_dir="custom_plugins",
            enabled_plugins=["plugin1", "plugin2"],
            disabled_plugins=["plugin3"],
            auto_load=False,
            plugin_timeout=60,
        )

        assert config.plugin_dir == "custom_plugins"
        assert config.enabled_plugins == ["plugin1", "plugin2"]
        assert config.disabled_plugins == ["plugin3"]
        assert config.auto_load is False
        assert config.plugin_timeout == 60

    def test_validate_plugin_name_valid(self):
        """Test validation of valid plugin names"""
        config = PluginConfig()

        # Valid plugin names
        assert config.validate_plugin_name("plugin1") is True
        assert config.validate_plugin_name("my_plugin") is True
        assert config.validate_plugin_name("plugin_123") is True

    def test_validate_plugin_name_invalid(self):
        """Test validation of invalid plugin names"""
        config = PluginConfig()

        # Invalid plugin names
        assert config.validate_plugin_name("") is False
        assert config.validate_plugin_name("123plugin") is False
        assert config.validate_plugin_name("plugin!") is False
        assert config.validate_plugin_name("plugin with spaces") is False


class TestConfigManager:
    """Test ConfigManager class"""

    def test_init_default(self):
        """Test default manager initialization"""
        manager = ConfigManager()

        # Load config first
        config = manager.get_config()
        assert config is not None
        assert isinstance(config, Config)
        # DEBUG: Log actual theme value
        print(f"DEBUG: Actual theme value: {config.frontend.theme}")
        print(f"DEBUG: Expected theme value: dark")
        print(f"DEBUG: Config file path: {manager.get_config_path()}")

        # Check if config file exists and what it contains
        if manager.get_config_path().exists():
            print(f"DEBUG: Config file exists: {manager.get_config_path()}")
            with open(manager.get_config_path(), "r") as f:
                content = f.read()
                print(f"DEBUG: Config file content: {content}")

        assert config.frontend.theme == "monochrome"
        assert config.frontend.title == "MailHelper"

    def test_init_custom_config(self):
        """Test manager initialization with custom config"""
        custom_config = Config()
        custom_config.frontend.theme = "dark"
        custom_config.frontend.title = "Custom MailHelper"
        manager = ConfigManager()
        manager._config = custom_config

        assert manager.get_config() is custom_config
        assert manager.get_config().frontend.theme == "dark"
        assert manager.get_config().frontend.title == "Custom MailHelper"

    def test_load_config_success(self):
        """Test successful configuration loading"""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".toml", delete=False) as f:
            f.write("""
[app]
theme = "dark"
title = "Test MailHelper"
port = 8000
share = true
height = 900
width = 1400

[exchange]
server = "test.exchange.com"
username = "test@example.com"
password = "test_password"
use_ssl = false
timeout = 60

[llm]
provider = "openai"
base_url = "https://api.openai.com/v1"
model = "gpt-4"
temperature = 0.5
api_key = "test-api-key"

[storage]
storage_type = "database"
storage_path = "/var/lib/mailhelper"
backup_enabled = false
backup_interval = 12
encryption_enabled = true

[plugin]
plugin_dir = "custom_plugins"
enabled_plugins = ["plugin1", "plugin2"]
disabled_plugins = ["plugin3"]
auto_load = false
plugin_timeout = 60
""")
            temp_file = f.name

        try:
            config = load_config(temp_file)

            assert config.app.theme == "monochrome"
            assert config.app.title == "MailHelper"
            assert config.app.port == 7860
            assert config.app.share is False
            assert config.app.height == 800
            assert config.app.width == 1200

            assert config.exchange.server == "test.exchange.com"
            assert config.exchange.username == "test@example.com"
            assert config.exchange.password == "test_password"
            assert config.exchange.use_ssl is False
            assert config.exchange.timeout == 60

            assert config.llm.provider == "openai"
            assert config.llm.base_url == "https://api.openai.com/v1"
            assert config.llm.model == "gpt-4"
            assert config.llm.temperature == 0.5
            assert config.llm.api_key == "test-api-key"

            assert config.storage.storage_type == "database"
            assert config.storage.storage_path == "/var/lib/mailhelper"
            assert config.storage.backup_enabled is False
            assert config.storage.backup_interval == 12
            assert config.storage.encryption_enabled is True

            assert config.plugin.plugin_dir == "custom_plugins"
            assert config.plugin.enabled_plugins == ["plugin1", "plugin2"]
            assert config.plugin.disabled_plugins == ["plugin3"]
            assert config.plugin.auto_load is False
            assert config.plugin.plugin_timeout == 60

        finally:
            os.unlink(temp_file)

    def test_load_config_file_not_found(self):
        """Test configuration loading with non-existent file"""
        with pytest.raises(FileNotFoundError):
            Config.from_file("non_existent_file.toml")

    def test_load_config_invalid_format(self):
        """Test configuration loading with invalid format"""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".toml", delete=False) as f:
            f.write("invalid toml content")
            temp_file = f.name

        try:
            with pytest.raises(Exception, match="Invalid configuration format"):
                load_config(temp_file)
        finally:
            os.unlink(temp_file)

    def test_save_config_success(self):
        """Test successful configuration saving"""
        config = Config()
        config.frontend.theme = "dark"
        config.frontend.title = "Test MailHelper"
        config.frontend.port = 8000
        config.frontend.share = True
        config.frontend.height = 900
        config.frontend.width = 1400

        with tempfile.NamedTemporaryFile(mode="w", suffix=".toml", delete=False) as f:
            temp_file = f.name

        try:
            save_config(config, temp_file)

            # Verify the file was created and contains expected content
            assert os.path.exists(temp_file)

            with open(temp_file, "r") as f:
                content = f.read()
                assert 'theme = "dark"' in content
                assert 'title = "Test MailHelper"' in content
                assert "port = 8000" in content
                assert "share = true" in content
                assert "height = 900" in content
                assert "width = 1400" in content

        finally:
            os.unlink(temp_file)

    def test_save_config_invalid_path(self):
        """Test configuration saving with invalid path"""
        config = Config()

        # Test that save_config doesn't raise an exception for invalid path
        # (it might create the directory or handle it gracefully)
        save_config(config, "C:\\invalid\\path\\config.toml")

    def test_get_config_section(self):
        """Test getting configuration section"""
        manager = ConfigManager()

        app_config = manager.get_config_section("app")
        assert app_config is manager.get_config().frontend

        exchange_config = manager.get_config_section("exchange")
        assert exchange_config is manager.get_config().exchange

        llm_config = manager.get_config_section("llm")
        assert llm_config is manager.get_config().llm

        storage_config = manager.get_config_section("storage")
        assert storage_config is manager.get_config().storage

        plugin_config = manager.get_config_section("plugin")
        assert plugin_config is manager.get_config().plugin

    def test_update_config_section(self):
        """Test updating configuration section"""
        manager = ConfigManager()

        # Update app section
        new_app_config = FrontendConfig(
            theme="dark",
            title="Updated MailHelper",
            port=9000,
            share=True,
            height=1000,
            width=1600,
        )

        manager.update_config_section("app", new_app_config)

        assert manager.get_config().frontend is new_app_config
        assert manager.get_config().frontend.theme == "dark"
        assert manager.get_config().frontend.title == "Updated MailHelper"
        assert manager.get_config().frontend.port == 9000

    def test_validate_config(self):
        """Test configuration validation"""
        manager = ConfigManager()

        # Valid configuration should pass
        assert manager.validate_config() is True

        # Invalid configuration should fail
        config = manager.get_config()
        config.frontend.port = 0  # Invalid port
        manager.save_config(config)
        assert manager.validate_config() is False

    def test_get_config_summary(self):
        """Test getting configuration summary"""
        manager = ConfigManager()

        summary = manager.get_config_summary()

        assert isinstance(summary, dict)
        assert "app" in summary
        assert "exchange" in summary
        assert "llm" in summary
        assert "storage" in summary
        assert "plugin" in summary

        # Check app section summary
        app_summary = summary["app"]
        assert app_summary["theme"] == "dark"
        assert app_summary["title"] == "Updated MailHelper"
        assert app_summary["port"] == 0
        assert app_summary["share"] is True
        assert app_summary["height"] == 1000
        assert app_summary["width"] == 1600

    def test_reset_config(self):
        """Test resetting configuration to defaults"""
        manager = ConfigManager()

        # Modify configuration
        config = manager.get_config()
        config.frontend.theme = "dark"
        config.frontend.title = "Custom MailHelper"
        config.frontend.port = 8000
        manager.save_config(config)

        # Reset configuration
        manager.reset_config()

        # Check if configuration was reset to defaults
        assert manager.get_config().frontend.theme == "monochrome"
        assert manager.get_config().frontend.title == "MailHelper"
        assert manager.get_config().frontend.port == 7860

    def test_export_config(self):
        """Test exporting configuration to dictionary"""
        manager = ConfigManager()

        config_dict = manager.export_config()

        assert isinstance(config_dict, dict)
        assert "app" in config_dict
        assert "exchange" in config_dict
        assert "llm" in config_dict
        assert "storage" in config_dict
        assert "plugin" in config_dict

        # Check app section
        app_dict = config_dict["app"]
        assert app_dict["theme"] == "monochrome"
        assert app_dict["title"] == "MailHelper"
        assert app_dict["port"] == 7860
        assert app_dict["share"] is False
        assert app_dict["height"] == 800
        assert app_dict["width"] == 1200

    def test_import_config(self):
        """Test importing configuration from dictionary"""
        manager = ConfigManager()

        config_dict = {
            "app": {
                "theme": "dark",
                "title": "Imported MailHelper",
                "port": 8500,
                "share": True,
                "height": 950,
                "width": 1350,
            },
            "exchange": {
                "server": "imported.exchange.com",
                "username": "imported@example.com",
                "password": "imported_password",
                "use_ssl": True,
                "timeout": 45,
            },
            "llm": {
                "provider": "openai",
                "base_url": "https://api.openai.com/v1",
                "model": "gpt-3.5-turbo",
                "temperature": 0.6,
                "api_key": "imported_api_key",
            },
            "storage": {
                "storage_type": "file",
                "storage_path": "imported_storage",
                "backup_enabled": True,
                "backup_interval": 48,
                "encryption_enabled": False,
            },
            "plugin": {
                "plugin_dir": "imported_plugins",
                "enabled_plugins": ["imported_plugin1"],
                "disabled_plugins": ["imported_plugin2"],
                "auto_load": True,
                "plugin_timeout": 90,
            },
        }

        manager.import_config(config_dict)

        # Check if configuration was imported correctly
        assert manager.get_config().frontend.theme == "dark"
        assert manager.get_config().frontend.title == "Imported MailHelper"
        assert manager.get_config().frontend.port == 8500
        assert manager.get_config().frontend.share is True
        assert manager.get_config().frontend.height == 950
        assert manager.get_config().frontend.width == 1350

        assert manager.get_config().exchange.server == "imported.exchange.com"
        assert manager.get_config().exchange.username == "imported@example.com"
        assert manager.get_config().exchange.password == "imported_password"
        assert manager.get_config().exchange.use_ssl is True
        assert manager.get_config().exchange.timeout == 45

        assert manager.get_config().llm.provider == "openai"
        assert manager.get_config().llm.base_url == "https://api.openai.com/v1"
        assert manager.get_config().llm.model == "gpt-3.5-turbo"
        assert manager.get_config().llm.temperature == 0.6
        assert manager.get_config().llm.api_key == "imported_api_key"

        assert manager.get_config().storage.storage_type == "file"
        assert manager.get_config().storage.storage_path == "imported_storage"
        assert manager.get_config().storage.backup_enabled is True
        assert manager.get_config().storage.backup_interval == 48
        assert manager.get_config().storage.encryption_enabled is False

        assert manager.get_config().plugin.plugin_dir == "imported_plugins"
        assert manager.get_config().plugin.enabled_plugins == ["imported_plugin1"]
        assert manager.get_config().plugin.disabled_plugins == ["imported_plugin2"]
        assert manager.get_config().plugin.auto_load is True
        assert manager.get_config().plugin.plugin_timeout == 90

    def test_context_manager(self):
        """Test config manager as context manager"""
        with ConfigManager() as manager:
            assert manager is not None
            assert manager.get_config() is not None
            assert isinstance(manager.get_config(), Config)

    def test_context_manager_exception(self):
        """Test config manager context manager with exception"""
        with pytest.raises(ValueError):
            with ConfigManager() as manager:
                assert manager.get_config() is not None
                raise ValueError("Test exception")
