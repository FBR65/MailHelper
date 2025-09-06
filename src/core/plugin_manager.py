"""
Plugin Manager for MailHelper
"""

import logging
import importlib
import importlib.util
import inspect
import sys
from pathlib import Path
from typing import Dict, List, Any, Optional, Type, Callable
from dataclasses import dataclass, field
from abc import ABC, abstractmethod

from .exceptions import PluginError
from .logging_config import get_logger
from .config import PluginConfig as CorePluginConfig, PluginConfig

logger = get_logger("plugins")


@dataclass
class PluginInfo:
    """Information about a plugin"""

    name: str
    version: str
    description: str
    author: str
    dependencies: List[str] = field(default_factory=list)
    entry_point: Optional[str] = None
    config_schema: Optional[Dict[str, Any]] = None
    enabled: bool = True
    priority: int = 0  # Higher number = higher priority


class BasePlugin(ABC):
    """Base class for all MailHelper plugins"""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        self.name = self.__class__.__name__
        self.enabled = True

    @abstractmethod
    def initialize(self) -> bool:
        """Initialize the plugin. Return True if successful."""
        pass

    @abstractmethod
    def execute(self, *args, **kwargs) -> Any:
        """Execute the plugin's main functionality."""
        pass

    def cleanup(self) -> None:
        """Cleanup resources when plugin is disabled."""
        pass

    def get_info(self) -> PluginInfo:
        """Get plugin information."""
        return PluginInfo(
            name=self.name,
            version="1.0.0",
            description="Base plugin",
            author="Unknown",
        )


class MailProcessorPlugin(BasePlugin):
    """Base class for mail processing plugins"""

    def process_mail(self, mail_data: Dict[str, Any]) -> Dict[str, Any]:
        """Process mail data. Should be implemented by subclasses."""
        raise NotImplementedError("Subclasses must implement process_mail")


class NotificationPlugin(BasePlugin):
    """Base class for notification plugins"""

    def get_notification_channels(self) -> List[str]:
        """Get available notification channels. Should be implemented by subclasses."""
        raise NotImplementedError("Subclasses must implement get_notification_channels")

    def send_notification(self, message: str, **kwargs) -> bool:
        """Send notification. Should be implemented by subclasses."""
        raise NotImplementedError("Subclasses must implement send_notification")


class PluginInterface:
    """Interface definition for MailHelper plugins"""

    def __init__(
        self,
        name: str = "",
        version: str = "1.0.0",
        description: str = "",
        author: str = "",
        enabled: bool = False,
        config: Dict[str, Any] = None,
    ):
        self.name = name
        self.version = version
        self.description = description
        self.author = author
        self.enabled = enabled
        self.config = config or {}

    def get_name(self) -> str:
        """Get the plugin name"""
        return self.name

    def get_version(self) -> str:
        """Get the plugin version"""
        return self.version

    def get_description(self) -> str:
        """Get the plugin description"""
        return self.description

    def initialize(self, config: Dict[str, Any]) -> bool:
        """Initialize the plugin with configuration"""
        self.config.update(config)
        return True

    def execute(self, action: str, **kwargs) -> Any:
        """Execute a plugin action"""
        if action == "test":
            return {"status": "success", "message": "Test action executed"}
        return {"status": "error", "message": f"Unknown action: {action}"}

    def cleanup(self) -> None:
        """Cleanup resources"""
        pass

    def get_info(self) -> Dict[str, Any]:
        """Get plugin information"""
        return {
            "name": self.name,
            "version": self.version,
            "description": self.description,
            "author": self.author,
            "enabled": self.enabled,
            "config": self.config,
        }

    def get_supported_actions(self) -> List[str]:
        """Get list of supported actions"""
        return ["test"]

    def enable(self) -> None:
        """Enable the plugin"""
        self.enabled = True

    def disable(self) -> None:
        """Disable the plugin"""
        self.enabled = False

    def update_config(self, config: Dict[str, Any], merge: bool = True) -> None:
        """Update plugin configuration"""
        if merge:
            self.config.update(config)
        else:
            self.config = config


class PluginManager:
    """Manages plugin loading, execution, and lifecycle"""

    def __init__(self, plugin_config: CorePluginConfig, auto_load: bool = True):
        self.plugin_config = plugin_config
        self.plugin_dir = Path(plugin_config.plugin_dir)
        self.plugins: Dict[str, BasePlugin] = {}
        self.plugin_configs: Dict[str, CorePluginConfig] = {}
        self.plugin_info: Dict[str, PluginInfo] = {}
        self.hooks: Dict[str, List[Callable]] = {}

        # Ensure plugin directory exists
        self.plugin_dir.mkdir(parents=True, exist_ok=True)

        # Load plugins if auto_load is True
        if auto_load:
            self._load_plugins()

    def _load_plugins(self) -> None:
        """Load all plugins from the plugin directory"""
        logger.info(f"Loading plugins from {self.plugin_dir}")

        if not self.plugin_dir.exists():
            logger.warning(f"Plugin directory {self.plugin_dir} does not exist")
            return

        # Load Python files as plugins
        for plugin_file in self.plugin_dir.glob("*.py"):
            if plugin_file.name.startswith("__"):
                continue

            try:
                self._load_plugin_from_file(plugin_file)
            except Exception as e:
                logger.error(f"Failed to load plugin {plugin_file}: {str(e)}")

    def _load_plugin_from_file(self, plugin_file: Path) -> None:
        """Load a plugin from a Python file"""
        module_name = plugin_file.stem
        spec = importlib.util.spec_from_file_location(module_name, plugin_file)
        if spec is None or spec.loader is None:
            raise PluginError(f"Cannot load plugin from {plugin_file}")

        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        spec.loader.exec_module(module)

        # Find plugin classes
        for name, obj in inspect.getmembers(module):
            if (
                inspect.isclass(obj)
                and issubclass(obj, BasePlugin)
                and obj != BasePlugin
            ):
                # Create plugin instance
                plugin_instance = obj()
                plugin_name = plugin_instance.name

                # Store plugin
                self.plugins[plugin_name] = plugin_instance
                self.plugin_info[plugin_name] = plugin_instance.get_info()

                logger.info(f"Loaded plugin: {plugin_name}")

                # Initialize plugin
                try:
                    if plugin_instance.initialize():
                        logger.info(f"Initialized plugin: {plugin_name}")
                    else:
                        logger.warning(f"Failed to initialize plugin: {plugin_name}")
                        del self.plugins[plugin_name]
                        del self.plugin_info[plugin_name]
                except Exception as e:
                    logger.error(f"Error initializing plugin {plugin_name}: {str(e)}")
                    del self.plugins[plugin_name]
                    del self.plugin_info[plugin_name]

    def register_hook(self, hook_name: str, callback: Callable) -> None:
        """Register a callback for a specific hook"""
        if hook_name not in self.hooks:
            self.hooks[hook_name] = []
        self.hooks[hook_name].append(callback)

    def execute_hook(self, hook_name: str, *args, **kwargs) -> List[Any]:
        """Execute all callbacks for a specific hook"""
        results = []
        if hook_name in self.hooks:
            for callback in self.hooks[hook_name]:
                try:
                    result = callback(*args, **kwargs)
                    results.append(result)
                except Exception as e:
                    logger.error(f"Error executing hook {hook_name}: {str(e)}")
        return results

    def get_plugin(self, name: str) -> Optional[BasePlugin]:
        """Get a plugin by name"""
        return self.plugins.get(name)

    def get_plugins(self) -> Dict[str, BasePlugin]:
        """Get all loaded plugins"""
        return self.plugins.copy()

    def enable_plugin(self, name: str) -> bool:
        """Enable a plugin"""
        if name in self.plugins:
            self.plugins[name].enabled = True
            return True
        return False

    def disable_plugin(self, name: str) -> bool:
        """Disable a plugin"""
        if name in self.plugins:
            try:
                self.plugins[name].cleanup()
                self.plugins[name].enabled = False
                return True
            except Exception as e:
                logger.error(f"Error disabling plugin {name}: {str(e)}")
                return False
        return False

    def reload_plugin(self, name: str) -> bool:
        """Reload a plugin"""
        if name in self.plugins:
            # Disable current plugin
            self.disable_plugin(name)

            # Remove from loaded plugins
            del self.plugins[name]
            if name in self.plugin_info:
                del self.plugin_info[name]

            # Reload from file
            plugin_file = self.plugin_dir / f"{name}.py"
            if plugin_file.exists():
                try:
                    self._load_plugin_from_file(plugin_file)
                    return True
                except Exception as e:
                    logger.error(f"Failed to reload plugin {name}: {str(e)}")
                    return False

        return False

    def get_plugin_info(self, name: str) -> Optional[PluginInfo]:
        """Get plugin information"""
        return self.plugin_info.get(name)

    def list_plugins(self) -> List[Dict[str, Any]]:
        """List all plugins with their status"""
        plugin_list = []
        for name, plugin in self.plugins.items():
            info = self.plugin_info.get(
                name, PluginInfo(name, "1.0.0", "Unknown", "Unknown")
            )
            plugin_list.append(
                {
                    "name": name,
                    "version": info.version,
                    "description": info.description,
                    "author": info.author,
                    "enabled": plugin.enabled,
                    "priority": info.priority,
                }
            )
        return plugin_list

    def auto_load_plugins(self) -> int:
        """Auto-load plugins based on configuration"""
        loaded_count = 0
        for name, plugin in self.plugins.items():
            if plugin.enabled and not hasattr(plugin, "_loaded"):
                try:
                    if plugin.initialize():
                        plugin._loaded = True
                        loaded_count += 1
                        logger.info(f"Auto-loaded plugin: {name}")
                    else:
                        logger.warning(f"Failed to auto-load plugin: {name}")
                except Exception as e:
                    logger.error(f"Error auto-loading plugin {name}: {str(e)}")
        return loaded_count

    def enable_plugins_by_config(self) -> None:
        """Enable plugins based on configuration"""
        for name, plugin in self.plugins.items():
            if hasattr(plugin, "config") and plugin.config.get("enabled", False):
                plugin.enable()

    def disable_plugins_by_config(self) -> None:
        """Disable plugins based on configuration"""
        for name, plugin in self.plugins.items():
            if hasattr(plugin, "config") and not plugin.config.get("enabled", True):
                plugin.disable()

    def get_manager_status(self) -> Dict[str, Any]:
        """Get manager status information"""
        return {
            "total_plugins": len(self.plugins),
            "loaded_plugins": sum(
                1 for p in self.plugins.values() if hasattr(p, "_loaded")
            ),
            "enabled_plugins": sum(1 for p in self.plugins.values() if p.enabled),
            "disabled_plugins": sum(1 for p in self.plugins.values() if not p.enabled),
            "plugin_dir": str(self.plugin_dir),
            "auto_load": True,
            "plugin_timeout": 30,
        }

    def cleanup_plugins(self) -> None:
        """Cleanup all plugins"""
        logger.info("Cleaning up plugins")
        for name, plugin in self.plugins.items():
            try:
                plugin.cleanup()
            except Exception as e:
                logger.error(f"Error cleaning up plugin {name}: {str(e)}")
        # Clear plugins after cleanup
        self.plugins.clear()

    def cleanup(self) -> None:
        """Alias for cleanup_plugins"""
        self.cleanup_plugins()

    def __enter__(self):
        """Context manager entry"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.cleanup()
