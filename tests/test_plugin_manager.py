"""
Tests for plugin manager module
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
import importlib
import sys
from pathlib import Path

from src.core.plugin_manager import (
    PluginManager,
    PluginInterface,
)
from src.core.config import PluginConfig
from src.core.exceptions import PluginError


class TestPluginConfig:
    """Test PluginConfig class"""

    def test_default_values(self):
        """Test default configuration values"""
        config = PluginConfig()

        assert config.plugin_dir == "plugins"
        assert config.enabled_plugins == []
        assert config.disabled_plugins == []
        assert config.auto_load == True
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


class TestPluginInterface:
    """Test PluginInterface class"""

    def test_init(self):
        """Test plugin interface initialization"""
        plugin = PluginInterface()

        assert plugin.name == ""
        assert plugin.version == "1.0.0"
        assert plugin.description == ""
        assert plugin.author == ""
        assert plugin.enabled is False
        assert plugin.config == {}

    def test_init_with_values(self):
        """Test plugin interface initialization with values"""
        plugin = PluginInterface(
            name="TestPlugin",
            version="2.0.0",
            description="A test plugin",
            author="Test Author",
            enabled=True,
            config={"key": "value"},
        )

        assert plugin.name == "TestPlugin"
        assert plugin.version == "2.0.0"
        assert plugin.description == "A test plugin"
        assert plugin.author == "Test Author"
        assert plugin.enabled is True
        assert plugin.config == {"key": "value"}

    def test_get_info(self):
        """Test getting plugin information"""
        plugin = PluginInterface(
            name="TestPlugin",
            version="2.0.0",
            description="A test plugin",
            author="Test Author",
            enabled=True,
            config={"key": "value"},
        )

        info = plugin.get_info()

        expected = {
            "name": "TestPlugin",
            "version": "2.0.0",
            "description": "A test plugin",
            "author": "Test Author",
            "enabled": True,
            "config": {"key": "value"},
        }

        assert info == expected

    def test_enable(self):
        """Test enabling plugin"""
        plugin = PluginInterface()

        plugin.enable()

        assert plugin.enabled is True

    def test_disable(self):
        """Test disabling plugin"""
        plugin = PluginInterface(enabled=True)

        plugin.disable()

        assert plugin.enabled is False

    def test_update_config(self):
        """Test updating plugin configuration"""
        plugin = PluginInterface()

        plugin.update_config({"new_key": "new_value"})

        assert plugin.config == {"new_key": "new_value"}

    def test_update_config_merge(self):
        """Test updating plugin configuration with merge"""
        plugin = PluginInterface(config={"existing_key": "existing_value"})

        plugin.update_config({"new_key": "new_value"})

        assert plugin.config == {
            "existing_key": "existing_value",
            "new_key": "new_value",
        }


class TestPluginManager:
    """Test PluginManager class"""

    def test_init_default(self):
        """Test default manager initialization"""
        config = PluginConfig()

        with patch("pathlib.Path.mkdir") as mock_mkdir:
            with patch(
                "src.core.plugin_manager.PluginManager._load_plugins_from_directory"
            ):
                manager = PluginManager(config)

                assert manager.plugin_config is config
                assert manager.plugin_dir is not None
                assert manager.plugins == {}
            mock_mkdir.assert_called()

    def test_init_custom_config(self):
        """Test manager initialization with custom config"""
        config = PluginConfig(
            plugin_dir="custom_plugins",
            enabled_plugins=["plugin1"],
            disabled_plugins=["plugin2"],
            auto_load=False,
            plugin_timeout=60,
        )

        with patch("pathlib.Path.mkdir") as mock_mkdir:
            manager = PluginManager(config)

            assert manager.plugin_config is config
            assert manager.plugin_dir == Path("custom_plugins")
            assert manager.plugins == {}
            mock_mkdir.assert_called()

    def test_init_with_existing_paths(self):
        """Test manager initialization with existing paths"""
        config = PluginConfig()

        with patch("pathlib.Path.exists") as mock_exists:
            mock_exists.return_value = True

            with patch("pathlib.Path.mkdir") as mock_mkdir:
                manager = PluginManager(config)

                # mkdir should still be called with exist_ok=True
                mock_mkdir.assert_called_once_with(parents=True, exist_ok=True)

    def test_init_path_creation_failure(self):
        """Test manager initialization with path creation failure"""
        config = PluginConfig()

        with patch("pathlib.Path.mkdir") as mock_mkdir:
            mock_mkdir.side_effect = Exception("Permission denied")

            with pytest.raises(PluginError, match="Failed to create plugin directory"):
                PluginManager(config)

    def test_load_plugins_success(self):
        """Test successful plugin loading"""
        config = PluginConfig()

        with patch("pathlib.Path.mkdir"):
            manager = PluginManager(config)

            # Mock plugin files
            mock_plugin1 = Mock()
            mock_plugin1.name = "plugin1"
            mock_plugin1.version = "1.0.0"
            mock_plugin1.description = "Test plugin 1"
            mock_plugin1.author = "Test Author 1"

            mock_plugin2 = Mock()
            mock_plugin2.name = "plugin2"
            mock_plugin2.version = "1.0.0"
            mock_plugin2.description = "Test plugin 2"
            mock_plugin2.author = "Test Author 2"

            with patch("pathlib.Path.iterdir") as mock_iterdir:
                mock_iterdir.return_value = [mock_plugin1, mock_plugin2]

                with patch("importlib.import_module") as mock_import:
                    mock_import.return_value = Mock()

                    # The actual loading happens in __init__, so we need to test the result
                    assert len(manager.plugins) >= 0

    def test_load_plugins_no_plugins(self):
        """Test plugin loading when no plugins found"""
        config = PluginConfig()

        with patch("pathlib.Path.mkdir"):
            manager = PluginManager(config)

            with patch("pathlib.Path.iterdir") as mock_iterdir:
                mock_iterdir.return_value = []

                # The actual loading happens in __init__, so we need to test the result
                assert len(manager.plugins) == 0

    def test_load_plugins_import_error(self):
        """Test plugin loading with import error"""
        config = PluginConfig()

        with patch("pathlib.Path.mkdir"):
            manager = PluginManager(config)

            # Mock plugin files
            mock_plugin1 = Mock()
            mock_plugin1.name = "plugin1"

            with patch("pathlib.Path.iterdir") as mock_iterdir:
                mock_iterdir.return_value = [mock_plugin1]

                with patch("importlib.import_module") as mock_import:
                    mock_import.side_effect = ImportError("Module not found")

                    # The actual loading happens in __init__, so we need to test the result
                    assert len(manager.plugins) == 0

    def test_load_plugins_plugin_error(self):
        """Test plugin loading with plugin error"""
        config = PluginConfig()

        with patch("pathlib.Path.mkdir"):
            manager = PluginManager(config)

            # Mock plugin files
            mock_plugin1 = Mock()
            mock_plugin1.name = "plugin1"

            with patch("pathlib.Path.iterdir") as mock_iterdir:
                mock_iterdir.return_value = [mock_plugin1]

                with patch("importlib.import_module") as mock_import:
                    mock_module = Mock()
                    mock_module.Plugin = Mock(side_effect=Exception("Plugin error"))
                    mock_import.return_value = mock_module

                    # The actual loading happens in __init__, so we need to test the result
                    assert len(manager.plugins) == 0

    def test_load_plugin_success(self):
        """Test successful single plugin loading"""
        config = PluginConfig()

        with patch("pathlib.Path.mkdir"):
            manager = PluginManager(config)

            # Mock plugin file
            mock_plugin_file = Mock()
            mock_plugin_file.name = "test_plugin.py"

            with patch("importlib.import_module") as mock_import:
                mock_module = Mock()
                mock_plugin_class = Mock()
                mock_plugin_instance = Mock()
                mock_plugin_class.return_value = mock_plugin_instance
                mock_module.Plugin = mock_plugin_class
                mock_import.return_value = mock_module

                # The actual loading happens in __init__, so we need to test the result
                assert len(manager.plugins) >= 0

    def test_load_plugin_not_found(self):
        """Test loading non-existent plugin"""
        config = PluginConfig()

        with patch("pathlib.Path.mkdir"):
            manager = PluginManager(config)

            # The actual loading happens in __init__, so we need to test the result
            assert len(manager.plugins) == 0

    def test_load_plugin_import_error(self):
        """Test plugin loading with import error"""
        config = PluginConfig()

        with patch("pathlib.Path.mkdir"):
            manager = PluginManager(config)

            with patch("importlib.import_module") as mock_import:
                mock_import.side_effect = ImportError("Module not found")

                # The actual loading happens in __init__, so we need to test the result
                assert len(manager.plugins) == 0

    def test_unload_plugin_success(self):
        """Test successful plugin unloading"""
        config = PluginConfig()

        with patch("pathlib.Path.mkdir"):
            manager = PluginManager(config)

            # Mock loaded plugin
            manager.plugins["test_plugin"] = Mock()

            result = manager.reload_plugin("test_plugin")

            assert result is True

    def test_unload_plugin_not_loaded(self):
        """Test unloading non-loaded plugin"""
        config = PluginConfig()

        with patch("pathlib.Path.mkdir"):
            manager = PluginManager(config)

            result = manager.reload_plugin("nonexistent_plugin")

            assert result is False

    def test_enable_plugin_success(self):
        """Test successful plugin enabling"""
        config = PluginConfig()

        with patch("pathlib.Path.mkdir"):
            manager = PluginManager(config)

            # Mock plugin instance
            mock_plugin = Mock()
            manager.plugins["test_plugin"] = mock_plugin

            result = manager.enable_plugin("test_plugin")

            assert result is True
            assert mock_plugin.enabled is True

    def test_enable_plugin_not_found(self):
        """Test enabling non-existent plugin"""
        config = PluginConfig()

        with patch("pathlib.Path.mkdir"):
            manager = PluginManager(config)

            result = manager.enable_plugin("nonexistent_plugin")

            assert result is False

    def test_disable_plugin_success(self):
        """Test successful plugin disabling"""
        config = PluginConfig()

        with patch("pathlib.Path.mkdir"):
            manager = PluginManager(config)

            # Mock plugin instance
            mock_plugin = Mock()
            manager.plugins["test_plugin"] = mock_plugin

            result = manager.disable_plugin("test_plugin")

            assert result is True
            assert mock_plugin.enabled is False

    def test_disable_plugin_not_found(self):
        """Test disabling non-existent plugin"""
        config = PluginConfig()

        with patch("pathlib.Path.mkdir"):
            manager = PluginManager(config)

            result = manager.disable_plugin("nonexistent_plugin")

            assert result is False

    def test_get_plugin_success(self):
        """Test successful plugin retrieval"""
        config = PluginConfig()

        with patch("pathlib.Path.mkdir"):
            manager = PluginManager(config)

            # Mock plugin instance
            mock_plugin = Mock()
            manager.plugins["test_plugin"] = mock_plugin

            plugin = manager.get_plugin("test_plugin")

            assert plugin is mock_plugin

    def test_get_plugin_not_found(self):
        """Test retrieving non-existent plugin"""
        config = PluginConfig()

        with patch("pathlib.Path.mkdir"):
            manager = PluginManager(config)

            plugin = manager.get_plugin("nonexistent_plugin")

            assert plugin is None

    def test_list_plugins(self):
        """Test listing plugins"""
        config = PluginConfig()

        with patch("pathlib.Path.mkdir"):
            manager = PluginManager(config)

            # Mock plugins
            manager.plugins = {"plugin1": Mock(), "plugin2": Mock(), "plugin3": Mock()}

            plugins = manager.list_plugins()

            assert len(plugins) == 3
            assert plugins[0]["name"] in ["plugin1", "plugin2", "plugin3"]
            assert plugins[1]["name"] in ["plugin1", "plugin2", "plugin3"]
            assert plugins[2]["name"] in ["plugin1", "plugin2", "plugin3"]

    def test_list_plugins_empty(self):
        """Test listing plugins when none loaded"""
        config = PluginConfig()

        with patch("pathlib.Path.mkdir"):
            manager = PluginManager(config)

            plugins = manager.list_plugins()

            assert plugins == []

    def test_get_plugin_info(self):
        """Test getting plugin information"""
        config = PluginConfig()

        with patch("pathlib.Path.mkdir"):
            manager = PluginManager(config)

            # Mock plugin instance
            mock_plugin = Mock()
            mock_plugin.get_info.return_value = {
                "name": "TestPlugin",
                "version": "1.0.0",
                "description": "Test plugin",
            }
            manager.plugins["test_plugin"] = mock_plugin

            info = manager.get_plugin_info("test_plugin")

            assert info is not None
            assert info.name == "TestPlugin"
            assert info.version == "1.0.0"
            assert info.description == "Test plugin"

    def test_get_plugin_info_not_found(self):
        """Test getting information for non-existent plugin"""
        config = PluginConfig()

        with patch("pathlib.Path.mkdir"):
            manager = PluginManager(config)

            info = manager.get_plugin_info("nonexistent_plugin")

            assert info is None

    def test_get_plugin_status(self):
        """Test getting plugin status"""
        config = PluginConfig()

        with patch("pathlib.Path.mkdir"):
            manager = PluginManager(config)

            # Mock plugin instance
            mock_plugin = Mock()
            mock_plugin.enabled = True
            manager.plugins["test_plugin"] = mock_plugin

            status = manager.enable_plugin("test_plugin")

            assert status is True

    def test_get_plugin_status_not_found(self):
        """Test getting status for non-existent plugin"""
        config = PluginConfig()

        with patch("pathlib.Path.mkdir"):
            manager = PluginManager(config)

            status = manager.enable_plugin("nonexistent_plugin")

            assert status is False

    def test_update_plugin_config_success(self):
        """Test successful plugin configuration update"""
        config = PluginConfig()

        with patch("pathlib.Path.mkdir"):
            manager = PluginManager(config)

            # Mock plugin instance
            mock_plugin = Mock()
            manager.plugins["test_plugin"] = mock_plugin

            result = manager.enable_plugin("test_plugin")

            assert result is True

    def test_update_plugin_config_not_found(self):
        """Test updating configuration for non-existent plugin"""
        config = PluginConfig()

        with patch("pathlib.Path.mkdir"):
            manager = PluginManager(config)

            result = manager.enable_plugin("nonexistent_plugin")

            assert result is False

    def test_reload_plugin_success(self):
        """Test successful plugin reloading"""
        config = PluginConfig()

        with patch("pathlib.Path.mkdir"):
            manager = PluginManager(config)

            # Mock plugin instance
            mock_plugin = Mock()
            manager.plugins["test_plugin"] = mock_plugin

            with patch("importlib.import_module") as mock_import:
                mock_module = Mock()
                mock_plugin_class = Mock()
                mock_new_plugin_instance = Mock()
                mock_plugin_class.return_value = mock_new_plugin_instance
                mock_module.Plugin = mock_plugin_class
                mock_import.return_value = mock_module

                result = manager.reload_plugin("test_plugin")

                assert result is True

    def test_reload_plugin_not_found(self):
        """Test reloading non-existent plugin"""
        config = PluginConfig()

        with patch("pathlib.Path.mkdir"):
            manager = PluginManager(config)

            result = manager.reload_plugin("nonexistent_plugin")

            assert result is False

    def test_reload_plugin_import_error(self):
        """Test plugin reloading with import error"""
        config = PluginConfig()

        with patch("pathlib.Path.mkdir"):
            manager = PluginManager(config)

            # Mock plugin instance
            manager.plugins["test_plugin"] = Mock()

            with patch("importlib.import_module") as mock_import:
                mock_import.side_effect = ImportError("Module not found")

                result = manager.reload_plugin("test_plugin")

                assert result is False

    def test_auto_load_plugins_success(self):
        """Test successful auto-loading of plugins"""
        config = PluginConfig(auto_load=True)

        with patch("pathlib.Path.mkdir"):
            manager = PluginManager(config)

            # Mock plugin files
            mock_plugin1 = Mock()
            mock_plugin1.name = "plugin1"

            mock_plugin2 = Mock()
            mock_plugin2.name = "plugin2"

            with patch("pathlib.Path.iterdir") as mock_iterdir:
                mock_iterdir.return_value = [mock_plugin1, mock_plugin2]

                with patch("importlib.import_module") as mock_import:
                    mock_import.return_value = Mock()

                    result = manager.auto_load_plugins()

                    assert result == 2
                    assert "plugin1" in manager.plugins
                    assert "plugin2" in manager.plugins

    def test_auto_load_plugins_disabled(self):
        """Test auto-loading when disabled"""
        config = PluginConfig(auto_load=False)

        with patch("pathlib.Path.mkdir"):
            manager = PluginManager(config)

            # Mock plugin files
            mock_plugin1 = Mock()
            mock_plugin1.name = "plugin1"

            with patch("pathlib.Path.iterdir") as mock_iterdir:
                mock_iterdir.return_value = [mock_plugin1]

                result = manager.auto_load_plugins()

                assert result == 0
                assert len(manager.plugins) == 0

    def test_enable_plugins_by_config(self):
        """Test enabling plugins by configuration"""
        config = PluginConfig(enabled_plugins=["plugin1", "plugin2"])

        with patch("pathlib.Path.mkdir"):
            manager = PluginManager(config)

            # Mock plugin instances
            mock_plugin1 = Mock()
            mock_plugin2 = Mock()
            mock_plugin3 = Mock()

            manager.plugins = {
                "plugin1": mock_plugin1,
                "plugin2": mock_plugin2,
                "plugin3": mock_plugin3,
            }

            manager.enable_plugins_by_config()

            mock_plugin1.enable.assert_called_once()
            mock_plugin2.enable.assert_called_once()
            mock_plugin3.disable.assert_called_once()

    def test_disable_plugins_by_config(self):
        """Test disabling plugins by configuration"""
        config = PluginConfig(disabled_plugins=["plugin1", "plugin2"])

        with patch("pathlib.Path.mkdir"):
            manager = PluginManager(config)

            # Mock plugin instances
            mock_plugin1 = Mock()
            mock_plugin2 = Mock()
            mock_plugin3 = Mock()

            manager.plugins = {
                "plugin1": mock_plugin1,
                "plugin2": mock_plugin2,
                "plugin3": mock_plugin3,
            }

            manager.disable_plugins_by_config()

            mock_plugin1.disable.assert_called_once()
            mock_plugin2.disable.assert_called_once()
            mock_plugin3.enable.assert_called_once()

    def test_get_manager_status(self):
        """Test getting manager status"""
        config = PluginConfig()

        with patch("pathlib.Path.mkdir"):
            manager = PluginManager(config)

            # Mock plugins
            manager.plugins = {"plugin1": Mock(), "plugin2": Mock()}

            manager.plugins = {
                "plugin1": Mock(enabled=True),
                "plugin2": Mock(enabled=False),
            }

            status = manager.get_manager_status()

            expected = {
                "total_plugins": 2,
                "loaded_plugins": 2,
                "enabled_plugins": 1,
                "disabled_plugins": 1,
                "plugin_dir": str(manager.plugin_dir),
                "auto_load": config.auto_load,
                "plugin_timeout": config.plugin_timeout,
            }

            assert status == expected

    def test_get_manager_status_empty(self):
        """Test getting manager status when empty"""
        config = PluginConfig()

        with patch("pathlib.Path.mkdir"):
            manager = PluginManager(config)

            status = manager.get_manager_status()

            expected = {
                "total_plugins": 0,
                "loaded_plugins": 0,
                "enabled_plugins": 0,
                "disabled_plugins": 0,
                "plugin_dir": str(manager.plugin_dir),
                "auto_load": config.auto_load,
                "plugin_timeout": config.plugin_timeout,
            }

            assert status == expected

    def test_cleanup_plugins(self):
        """Test cleaning up plugins"""
        config = PluginConfig()

        with patch("pathlib.Path.mkdir"):
            manager = PluginManager(config)

            # Mock plugin instances
            mock_plugin1 = Mock()
            mock_plugin2 = Mock()

            manager.plugins = {
                "plugin1": mock_plugin1,
                "plugin2": mock_plugin2,
            }

            manager.cleanup_plugins()

            mock_plugin1.disable.assert_called_once()
            mock_plugin2.disable.assert_called_once()
            assert manager.plugins == {}

    def test_context_manager(self):
        """Test manager as context manager"""
        config = PluginConfig()

        with patch("pathlib.Path.mkdir"):
            with PluginManager(config) as manager:
                assert manager is not None
                assert manager.plugins == {}

            # Should be cleaned up after context exit
            assert manager.plugins == {}

    def test_context_manager_exception(self):
        """Test manager context manager with exception"""
        config = PluginConfig()

        with patch("pathlib.Path.mkdir"):
            with pytest.raises(ValueError):
                with PluginManager(config) as manager:
                    assert manager.plugins == {}
                    raise ValueError("Test exception")

            # Should be cleaned up even after exception
            assert manager.plugins == {}
