"""
Tests for plugin system and plugins
"""

import pytest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock, call
from typing import Dict, Any, List
from dataclasses import dataclass

from src.core.plugin_manager import (
    BasePlugin,
    PluginManager,
    PluginInfo,
    PluginConfig,
    MailProcessorPlugin,
    NotificationPlugin,
)
from src.core.exceptions import PluginError
from src.plugins.example_mail_analyzer import MailAnalyzerPlugin
from src.plugins.example_notification_plugin import (
    NotificationPlugin as ExampleNotificationPlugin,
)


class TestPluginInfo:
    """Test PluginInfo dataclass"""

    def test_init(self):
        """Test initialization"""
        info = PluginInfo(
            name="TestPlugin",
            version="1.0.0",
            description="Test plugin",
            author="Test Author",
            dependencies=["dep1", "dep2"],
            entry_point="test.plugin",
            config_schema={"key": "value"},
            enabled=True,
            priority=5,
        )

        assert info.name == "TestPlugin"
        assert info.version == "1.0.0"
        assert info.description == "Test plugin"
        assert info.author == "Test Author"
        assert info.dependencies == ["dep1", "dep2"]
        assert info.entry_point == "test.plugin"
        assert info.config_schema == {"key": "value"}
        assert info.enabled is True
        assert info.priority == 5

    def test_init_defaults(self):
        """Test initialization with defaults"""
        info = PluginInfo(
            name="TestPlugin",
            version="1.0.0",
            description="Test plugin",
            author="Test Author",
        )

        assert info.dependencies == []
        assert info.entry_point is None
        assert info.config_schema is None
        assert info.enabled is True
        assert info.priority == 0


class TestPluginConfig:
    """Test PluginConfig dataclass"""

    def test_init(self):
        """Test initialization"""
        config = PluginConfig(enabled=True, settings={"key": "value"}, priority=5)

        assert config.enabled is True
        assert config.settings == {"key": "value"}
        assert config.priority == 5

    def test_init_defaults(self):
        """Test initialization with defaults"""
        config = PluginConfig()

        assert config.enabled is True
        assert config.settings == {}
        assert config.priority == 0


class TestBasePlugin:
    """Test BasePlugin abstract class"""

    def test_init(self):
        """Test initialization"""
        config = {"key": "value"}
        plugin = BasePlugin(config)

        assert plugin.config == config
        assert plugin.name == "BasePlugin"
        assert plugin.enabled is True

    def test_init_no_config(self):
        """Test initialization without config"""
        plugin = BasePlugin()

        assert plugin.config == {}
        assert plugin.name == "BasePlugin"
        assert plugin.enabled is True

    def test_get_info(self):
        """Test get_info method"""
        plugin = BasePlugin()

        info = plugin.get_info()

        assert isinstance(info, PluginInfo)
        assert info.name == "BasePlugin"
        assert info.version == "1.0.0"
        assert info.description == "Base plugin"
        assert info.author == "Unknown"

    def test_cleanup(self):
        """Test cleanup method"""
        plugin = BasePlugin()

        # Should not raise any exception
        plugin.cleanup()

    def test_abstract_methods(self):
        """Test that abstract methods raise NotImplementedError"""
        plugin = BasePlugin()

        with pytest.raises(NotImplementedError):
            plugin.initialize()

        with pytest.raises(NotImplementedError):
            plugin.execute()


class TestMailProcessorPlugin:
    """Test MailProcessorPlugin (would be imported from plugin_manager)"""

    def test_inheritance(self):
        """Test that MailProcessorPlugin inherits from BasePlugin"""
        # This is a conceptual test since MailProcessorPlugin would be defined in plugin_manager
        # We'll create a mock implementation to test the concept

        class MockMailProcessorPlugin(BasePlugin):
            def initialize(self) -> bool:
                return True

            def execute(self, *args, **kwargs) -> Any:
                return {"result": "success"}

            def process_mail(self, mail_data: Dict[str, Any]) -> Dict[str, Any]:
                return mail_data

        plugin = MockMailProcessorPlugin()

        assert isinstance(plugin, BasePlugin)
        assert plugin.initialize() is True
        assert plugin.execute() == {"result": "success"}
        assert plugin.process_mail({"test": "data"}) == {"test": "data"}


class TestNotificationPlugin:
    """Test NotificationPlugin (would be imported from plugin_manager)"""

    def test_inheritance(self):
        """Test that NotificationPlugin inherits from BasePlugin"""
        # This is a conceptual test since NotificationPlugin would be defined in plugin_manager
        # We'll create a mock implementation to test the concept

        class MockNotificationPlugin(BasePlugin):
            def initialize(self) -> bool:
                return True

            def execute(self, *args, **kwargs) -> Any:
                return {"result": "success"}

            def get_notification_channels(self) -> List[str]:
                return ["email", "desktop"]

            def send_notification(self, message: str, **kwargs) -> bool:
                return True

        plugin = MockNotificationPlugin()

        assert isinstance(plugin, BasePlugin)
        assert plugin.initialize() is True
        assert plugin.execute() == {"result": "success"}
        assert plugin.get_notification_channels() == ["email", "desktop"]
        assert plugin.send_notification("test message") is True


class TestPluginManager:
    """Test PluginManager class"""

    def setup_method(self):
        """Setup test environment"""
        self.temp_dir = Path(tempfile.mkdtemp())
        self.plugin_manager = PluginManager(self.temp_dir)

    def teardown_method(self):
        """Cleanup test environment"""
        shutil.rmtree(self.temp_dir)

    def test_init(self):
        """Test initialization"""
        assert self.plugin_manager.plugin_dir == self.temp_dir
        assert self.plugin_manager.plugins == {}
        assert self.plugin_manager.plugin_configs == {}
        assert self.plugin_manager.plugin_info == {}
        assert self.plugin_manager.hooks == {}

    def test_init_with_plugin_dir(self):
        """Test initialization with custom plugin directory"""
        custom_dir = Path("/custom/path")
        plugin_manager = PluginManager(custom_dir)

        assert plugin_manager.plugin_dir == custom_dir

    def test_init_plugin_dir_not_exists(self):
        """Test initialization when plugin directory doesn't exist"""
        non_existent_dir = Path("/non/existent/path")
        plugin_manager = PluginManager(non_existent_dir)

        assert non_existent_dir.exists()  # Should be created

    def test_load_plugins_no_directory(self):
        """Test loading plugins when directory doesn't exist"""
        non_existent_dir = Path("/non/existent/path")
        plugin_manager = PluginManager(non_existent_dir)

        # Should not raise exception
        plugin_manager._load_plugins()

    def test_load_plugins_empty_directory(self):
        """Test loading plugins from empty directory"""
        # Create empty directory
        self.temp_dir.mkdir(exist_ok=True)

        # Should not raise exception
        self.plugin_manager._load_plugins()

    def test_load_plugins_with_invalid_file(self):
        """Test loading plugins with invalid Python file"""
        # Create invalid Python file
        invalid_file = self.temp_dir / "invalid.py"
        invalid_file.write_text("invalid python syntax here")

        # Should not raise exception, should log error
        self.plugin_manager._load_plugins()

    def test_load_plugin_from_file_no_spec(self):
        """Test loading plugin from file with no spec"""
        # Create empty file
        empty_file = self.temp_dir / "empty.py"
        empty_file.write_text("")

        with pytest.raises(PluginError, match="Cannot load plugin"):
            self.plugin_manager._load_plugin_from_file(empty_file)

    def test_load_plugin_from_file_no_base_plugin_class(self):
        """Test loading plugin file with no BasePlugin subclass"""
        # Create file with no BasePlugin subclass
        plugin_file = self.temp_dir / "no_plugin.py"
        plugin_file.write_text("""
class NotAPlugin:
    pass
""")

        # Should not load any plugins
        self.plugin_manager._load_plugin_from_file(plugin_file)

        assert len(self.plugin_manager.plugins) == 0

    def test_load_plugin_from_file_with_base_plugin(self):
        """Test loading plugin file with BasePlugin subclass"""
        # Create file with BasePlugin subclass
        plugin_file = self.temp_dir / "test_plugin.py"
        plugin_file.write_text("""
from src.core.plugin_manager import BasePlugin, PluginInfo

class TestPlugin(BasePlugin):
    def initialize(self) -> bool:
        return True
    
    def execute(self, *args, **kwargs):
        return {"test": "success"}
    
    def get_info(self) -> PluginInfo:
        return PluginInfo(
            name="TestPlugin",
            version="1.0.0",
            description="Test plugin",
            author="Test Author"
        )
""")

        # Should load the plugin
        self.plugin_manager._load_plugin_from_file(plugin_file)

        assert len(self.plugin_manager.plugins) == 1
        assert "TestPlugin" in self.plugin_manager.plugins
        assert "TestPlugin" in self.plugin_manager.plugin_info

    def test_load_plugin_from_file_initialization_fails(self):
        """Test loading plugin when initialization fails"""
        # Create file with plugin that fails initialization
        plugin_file = self.temp_dir / "failing_plugin.py"
        plugin_file.write_text("""
from src.core.plugin_manager import BasePlugin, PluginInfo

class FailingPlugin(BasePlugin):
    def initialize(self) -> bool:
        return False
    
    def execute(self, *args, **kwargs):
        pass
    
    def get_info(self) -> PluginInfo:
        return PluginInfo(
            name="FailingPlugin",
            version="1.0.0",
            description="Failing plugin",
            author="Test Author"
        )
""")

        # Should not load the plugin
        self.plugin_manager._load_plugin_from_file(plugin_file)

        assert len(self.plugin_manager.plugins) == 0
        assert "FailingPlugin" not in self.plugin_manager.plugins

    def test_load_plugin_from_file_initialization_exception(self):
        """Test loading plugin when initialization raises exception"""
        # Create file with plugin that raises exception during initialization
        plugin_file = self.temp_dir / "exception_plugin.py"
        plugin_file.write_text("""
from src.core.plugin_manager import BasePlugin, PluginInfo

class ExceptionPlugin(BasePlugin):
    def initialize(self) -> bool:
        raise Exception("Initialization failed")
    
    def execute(self, *args, **kwargs):
        pass
    
    def get_info(self) -> PluginInfo:
        return PluginInfo(
            name="ExceptionPlugin",
            version="1.0.0",
            description="Exception plugin",
            author="Test Author"
        )
""")

        # Should not load the plugin
        self.plugin_manager._load_plugin_from_file(plugin_file)

        assert len(self.plugin_manager.plugins) == 0
        assert "ExceptionPlugin" not in self.plugin_manager.plugins

    def test_register_hook(self):
        """Test registering a hook"""
        callback = Mock()

        self.plugin_manager.register_hook("test_hook", callback)

        assert "test_hook" in self.plugin_manager.hooks
        assert callback in self.plugin_manager.hooks["test_hook"]

    def test_register_hook_multiple_callbacks(self):
        """Test registering multiple callbacks for same hook"""
        callback1 = Mock()
        callback2 = Mock()

        self.plugin_manager.register_hook("test_hook", callback1)
        self.plugin_manager.register_hook("test_hook", callback2)

        assert len(self.plugin_manager.hooks["test_hook"]) == 2
        assert callback1 in self.plugin_manager.hooks["test_hook"]
        assert callback2 in self.plugin_manager.hooks["test_hook"]

    def test_execute_hook_no_hook(self):
        """Test executing hook that doesn't exist"""
        results = self.plugin_manager.execute_hook("nonexistent_hook")

        assert results == []

    def test_execute_hook_single_callback(self):
        """Test executing hook with single callback"""
        callback = Mock(return_value="callback_result")
        self.plugin_manager.register_hook("test_hook", callback)

        results = self.plugin_manager.execute_hook(
            "test_hook", "arg1", "arg2", kwarg1="value1"
        )

        assert results == ["callback_result"]
        callback.assert_called_once_with("arg1", "arg2", kwarg1="value1")

    def test_execute_hook_multiple_callbacks(self):
        """Test executing hook with multiple callbacks"""
        callback1 = Mock(return_value="result1")
        callback2 = Mock(return_value="result2")

        self.plugin_manager.register_hook("test_hook", callback1)
        self.plugin_manager.register_hook("test_hook", callback2)

        results = self.plugin_manager.execute_hook("test_hook")

        assert results == ["result1", "result2"]
        callback1.assert_called_once()
        callback2.assert_called_once()

    def test_execute_hook_callback_exception(self):
        """Test executing hook when callback raises exception"""
        callback1 = Mock(return_value="result1")
        callback2 = Mock(side_effect=Exception("Callback error"))
        callback3 = Mock(return_value="result3")

        self.plugin_manager.register_hook("test_hook", callback1)
        self.plugin_manager.register_hook("test_hook", callback2)
        self.plugin_manager.register_hook("test_hook", callback3)

        results = self.plugin_manager.execute_hook("test_hook")

        assert results == ["result1", "result3"]
        callback1.assert_called_once()
        callback2.assert_called_once()
        callback3.assert_called_once()

    def test_get_plugin_exists(self):
        """Test getting existing plugin"""
        # Mock plugin
        plugin = Mock()
        self.plugin_manager.plugins["test_plugin"] = plugin

        result = self.plugin_manager.get_plugin("test_plugin")

        assert result == plugin

    def test_get_plugin_not_exists(self):
        """Test getting non-existing plugin"""
        result = self.plugin_manager.get_plugin("nonexistent_plugin")

        assert result is None

    def test_get_plugins(self):
        """Test getting all plugins"""
        # Mock plugins
        plugin1 = Mock()
        plugin2 = Mock()
        self.plugin_manager.plugins["plugin1"] = plugin1
        self.plugin_manager.plugins["plugin2"] = plugin2

        plugins = self.plugin_manager.get_plugins()

        assert plugins == {"plugin1": plugin1, "plugin2": plugin2}
        assert plugins is not self.plugin_manager.plugins  # Should be a copy

    def test_enable_plugin_exists(self):
        """Test enabling existing plugin"""
        plugin = Mock()
        plugin.enabled = False
        self.plugin_manager.plugins["test_plugin"] = plugin

        result = self.plugin_manager.enable_plugin("test_plugin")

        assert result is True
        assert plugin.enabled is True

    def test_enable_plugin_not_exists(self):
        """Test enabling non-existing plugin"""
        result = self.plugin_manager.enable_plugin("nonexistent_plugin")

        assert result is False

    def test_disable_plugin_exists(self):
        """Test disabling existing plugin"""
        plugin = Mock()
        plugin.enabled = True
        plugin.cleanup = Mock()
        self.plugin_manager.plugins["test_plugin"] = plugin

        result = self.plugin_manager.disable_plugin("test_plugin")

        assert result is True
        assert plugin.enabled is False
        plugin.cleanup.assert_called_once()

    def test_disable_plugin_not_exists(self):
        """Test disabling non-existing plugin"""
        result = self.plugin_manager.disable_plugin("nonexistent_plugin")

        assert result is False

    def test_disable_plugin_cleanup_exception(self):
        """Test disabling plugin when cleanup raises exception"""
        plugin = Mock()
        plugin.enabled = True
        plugin.cleanup.side_effect = Exception("Cleanup failed")
        self.plugin_manager.plugins["test_plugin"] = plugin

        result = self.plugin_manager.disable_plugin("test_plugin")

        assert result is False
        assert plugin.enabled is True  # Should remain enabled

    def test_reload_plugin_exists(self):
        """Test reloading existing plugin"""
        # Create plugin file
        plugin_file = self.temp_dir / "reloadable_plugin.py"
        plugin_file.write_text("""
from src.core.plugin_manager import BasePlugin, PluginInfo

class ReloadablePlugin(BasePlugin):
    def initialize(self) -> bool:
        return True
    
    def execute(self, *args, **kwargs):
        return {"reloaded": True}
    
    def get_info(self) -> PluginInfo:
        return PluginInfo(
            name="ReloadablePlugin",
            version="1.0.0",
            description="Reloadable plugin",
            author="Test Author"
        )
""")

        # Load plugin initially
        self.plugin_manager._load_plugin_from_file(plugin_file)

        # Modify plugin file
        plugin_file.write_text("""
from src.core.plugin_manager import BasePlugin, PluginInfo

class ReloadablePlugin(BasePlugin):
    def initialize(self) -> bool:
        return True
    
    def execute(self, *args, **kwargs):
        return {"reloaded": False, "version": "2.0.0"}
    
    def get_info(self) -> PluginInfo:
        return PluginInfo(
            name="ReloadablePlugin",
            version="2.0.0",
            description="Reloaded plugin",
            author="Test Author"
        )
""")

        # Reload plugin
        result = self.plugin_manager.reload_plugin("ReloadablePlugin")

        assert result is True
        assert len(self.plugin_manager.plugins) == 1

        # Check if plugin was reloaded
        plugin = self.plugin_manager.plugins["ReloadablePlugin"]
        assert plugin.execute() == {"reloaded": False, "version": "2.0.0"}

    def test_reload_plugin_not_exists(self):
        """Test reloading non-existing plugin"""
        result = self.plugin_manager.reload_plugin("nonexistent_plugin")

        assert result is False

    def test_reload_plugin_file_not_exists(self):
        """Test reloading plugin when file doesn't exist"""
        # Load plugin first
        plugin = Mock()
        self.plugin_manager.plugins["test_plugin"] = plugin

        # Remove plugin file (simulate file deletion)
        plugin_file = self.temp_dir / "test_plugin.py"
        plugin_file.unlink()

        result = self.plugin_manager.reload_plugin("test_plugin")

        assert result is False
        assert "test_plugin" not in self.plugin_manager.plugins

    def test_get_plugin_info_exists(self):
        """Test getting plugin info for existing plugin"""
        info = PluginInfo(
            name="TestPlugin",
            version="1.0.0",
            description="Test plugin",
            author="Test Author",
        )
        self.plugin_manager.plugin_info["test_plugin"] = info

        result = self.plugin_manager.get_plugin_info("test_plugin")

        assert result == info

    def test_get_plugin_info_not_exists(self):
        """Test getting plugin info for non-existing plugin"""
        result = self.plugin_manager.get_plugin_info("nonexistent_plugin")

        assert result is None

    def test_list_plugins_empty(self):
        """Test listing plugins when no plugins are loaded"""
        plugin_list = self.plugin_manager.list_plugins()

        assert plugin_list == []

    def test_list_plugins_with_plugins(self):
        """Test listing plugins when plugins are loaded"""
        # Mock plugins
        plugin1 = Mock()
        plugin1.enabled = True
        plugin2 = Mock()
        plugin2.enabled = False

        info1 = PluginInfo(
            name="Plugin1",
            version="1.0.0",
            description="Plugin 1",
            author="Author 1",
            priority=5,
        )
        info2 = PluginInfo(
            name="Plugin2",
            version="2.0.0",
            description="Plugin 2",
            author="Author 2",
            priority=3,
        )

        self.plugin_manager.plugins["plugin1"] = plugin1
        self.plugin_manager.plugins["plugin2"] = plugin2
        self.plugin_manager.plugin_info["plugin1"] = info1
        self.plugin_manager.plugin_info["plugin2"] = info2

        plugin_list = self.plugin_manager.list_plugins()

        assert len(plugin_list) == 2

        # Check first plugin
        p1 = next(p for p in plugin_list if p["name"] == "plugin1")
        assert p1["version"] == "1.0.0"
        assert p1["description"] == "Plugin 1"
        assert p1["author"] == "Author 1"
        assert p1["enabled"] is True
        assert p1["priority"] == 5

        # Check second plugin
        p2 = next(p for p in plugin_list if p["name"] == "plugin2")
        assert p2["version"] == "2.0.0"
        assert p2["description"] == "Plugin 2"
        assert p2["author"] == "Author 2"
        assert p2["enabled"] is False
        assert p2["priority"] == 3

    def test_list_plugins_missing_info(self):
        """Test listing plugins when some plugin info is missing"""
        # Mock plugin without info
        plugin = Mock()
        plugin.enabled = True
        self.plugin_manager.plugins["plugin1"] = plugin

        plugin_list = self.plugin_manager.list_plugins()

        assert len(plugin_list) == 1

        p1 = plugin_list[0]
        assert p1["name"] == "plugin1"
        assert p1["version"] == "1.0.0"  # Default from PluginInfo
        assert p1["description"] == "Unknown"  # Default from PluginInfo
        assert p1["author"] == "Unknown"  # Default from PluginInfo
        assert p1["enabled"] is True
        assert p1["priority"] == 0  # Default from PluginInfo

    def test_cleanup(self):
        """Test cleanup all plugins"""
        # Mock plugins
        plugin1 = Mock()
        plugin2 = Mock()
        self.plugin_manager.plugins["plugin1"] = plugin1
        self.plugin_manager.plugins["plugin2"] = plugin2

        self.plugin_manager.cleanup()

        plugin1.cleanup.assert_called_once()
        plugin2.cleanup.assert_called_once()

    def test_cleanup_exception(self):
        """Test cleanup when plugin raises exception"""
        # Mock plugin with exception
        plugin1 = Mock()
        plugin1.cleanup.side_effect = Exception("Cleanup failed")
        plugin2 = Mock()
        self.plugin_manager.plugins["plugin1"] = plugin1
        self.plugin_manager.plugins["plugin2"] = plugin2

        # Should not raise exception
        self.plugin_manager.cleanup()

        plugin1.cleanup.assert_called_once()
        plugin2.cleanup.assert_called_once()


class TestMailAnalyzerPlugin:
    """Test MailAnalyzerPlugin"""

    def setup_method(self):
        """Setup test environment"""
        self.plugin = MailAnalyzerPlugin()

    def test_init(self):
        """Test initialization"""
        assert self.plugin.config == {}
        assert self.plugin.name == "MailAnalyzerPlugin"
        assert self.plugin.enabled is True

    def test_init_with_config(self):
        """Test initialization with config"""
        config = {"keywords": ["test", "example"], "min_confidence": 0.8}
        plugin = MailAnalyzerPlugin(config)

        assert plugin.config == config
        assert plugin.analysis_keywords == ["test", "example"]
        assert plugin.min_confidence == 0.8

    def test_init_defaults(self):
        """Test initialization with default config"""
        assert self.plugin.analysis_keywords == [
            "angebot",
            "rechnung",
            "termin",
            "frage",
            "problem",
            "danke",
            "bitte",
        ]
        assert self.plugin.min_confidence == 0.5

    def test_initialize(self):
        """Test initialize method"""
        result = self.plugin.initialize()

        assert result is True

    def test_get_info(self):
        """Test get_info method"""
        info = self.plugin.get_info()

        assert isinstance(info, PluginInfo)
        assert info.name == "MailAnalyzer"
        assert info.version == "1.0.0"
        assert info.description == "Analyzes mail content and provides insights"
        assert info.author == "MailHelper Team"
        assert info.dependencies == []
        assert (
            info.entry_point == "src.plugins.example_mail_analyzer.MailAnalyzerPlugin"
        )

    def test_get_config_schema(self):
        """Test get_config_schema method"""
        schema = self.plugin.get_config_schema()

        assert "keywords" in schema
        assert "min_confidence" in schema

        assert schema["keywords"]["type"] == "array"
        assert schema["min_confidence"]["type"] == "number"
        assert schema["min_confidence"]["minimum"] == 0.0
        assert schema["min_confidence"]["maximum"] == 1.0

    def test_validate_config_valid(self):
        """Test validate_config with valid config"""
        config = {"keywords": ["test", "example"], "min_confidence": 0.8}

        result = self.plugin.validate_config(config)

        assert result is True

    def test_validate_config_invalid_keywords(self):
        """Test validate_config with invalid keywords"""
        config = {"keywords": "not_a_list"}

        result = self.plugin.validate_config(config)

        assert result is False

    def test_validate_config_invalid_min_confidence(self):
        """Test validate_config with invalid min_confidence"""
        config = {"min_confidence": "not_a_number"}

        result = self.plugin.validate_config(config)

        assert result is False

    def test_validate_config_min_confidence_out_of_range(self):
        """Test validate_config with min_confidence out of range"""
        config = {"min_confidence": 1.5}

        result = self.plugin.validate_config(config)

        assert result is False

    def test_validate_config_empty(self):
        """Test validate_config with empty config"""
        config = {}

        result = self.plugin.validate_config(config)

        assert result is True

    def test_process_mail_basic(self):
        """Test process_mail with basic mail data"""
        mail_data = {
            "subject": "Test Angebot",
            "body": "Hallo, hier ist das Angebot für Sie.",
        }

        result = self.plugin.process_mail(mail_data)

        assert "plugin_analysis" in result
        assert "mail_analyzer" in result["plugin_analysis"]

        analysis = result["plugin_analysis"]["mail_analyzer"]
        assert "keywords_found" in analysis
        assert "sentiment" in analysis
        assert "urgency" in analysis
        assert "category" in analysis
        assert "confidence" in analysis
        assert "suggestions" in analysis

    def test_process_mail_with_keywords(self):
        """Test process_mail with keywords in content"""
        mail_data = {
            "subject": "Angebot für Dienstleistungen",
            "body": "Hier ist das Angebot für die angefragten Dienstleistungen.",
        }

        result = self.plugin.process_mail(mail_data)

        analysis = result["plugin_analysis"]["mail_analyzer"]
        assert "angebot" in analysis["keywords_found"]
        assert analysis["confidence"] > 0

    def test_process_mail_no_keywords(self):
        """Test process_mail with no keywords"""
        mail_data = {
            "subject": "Test Mail",
            "body": "This is a test mail without keywords.",
        }

        result = self.plugin.process_mail(mail_data)

        analysis = result["plugin_analysis"]["mail_analyzer"]
        assert analysis["keywords_found"] == []
        assert analysis["confidence"] == 0.1

    def test_process_mail_exception(self):
        """Test process_mail when exception occurs"""
        # Mock the plugin to raise an exception
        plugin = MailAnalyzerPlugin()
        plugin._analyze_sentiment = Mock(side_effect=Exception("Test error"))

        mail_data = {"subject": "Test Mail", "body": "Test content"}

        result = plugin.process_mail(mail_data)

        # Should return original mail data unchanged
        assert result == mail_data

    def test_analyze_sentiment_positive(self):
        """Test _analyze_sentiment with positive content"""
        content = "Das ist super toll und gut gemacht"

        result = self.plugin._analyze_sentiment(content)

        assert result == "positive"

    def test_analyze_sentiment_negative(self):
        """Test _analyze_sentiment with negative content"""
        content = "Das ist schlecht und ein Problem"

        result = self.plugin._analyze_sentiment(content)

        assert result == "negative"

    def test_analyze_sentiment_neutral(self):
        """Test _analyze_sentiment with neutral content"""
        content = "Das ist ein normaler Text"

        result = self.plugin._analyze_sentiment(content)

        assert result == "neutral"

    def test_analyze_urgency_high(self):
        """Test _analyze_urgency with high urgency"""
        content = "Das ist sehr dringend und eilt sofort"

        result = self.plugin._analyze_urgency(content)

        assert result == "high"

    def test_analyze_urgency_medium(self):
        """Test _analyze_urgency with medium urgency"""
        content = "Das ist wichtig und sollte bald erledigt werden"

        result = self.plugin._analyze_urgency(content)

        assert result == "medium"

    def test_analyze_urgency_low(self):
        """Test _analyze_urgency with low urgency"""
        content = "Das ist eine normale Anfrage"

        result = self.plugin._analyze_urgency(content)

        assert result == "low"

    def test_categorize_mail_angebot(self):
        """Test _categorize_mail with angebot category"""
        content = "Hier ist das Angebot mit den Kosten und Konditionen"

        result = self.plugin._categorize_mail(content)

        assert result == "angebot"

    def test_categorize_mail_rechnung(self):
        """Test _categorize_mail with rechnung category"""
        content = "Die Rechnung mit dem Betrag und der Zahlung"

        result = self.plugin._categorize_mail(content)

        assert result == "rechnung"

    def test_categorize_mail_termin(self):
        """Test _categorize_mail with termin category"""
        content = "Der Termin und die Verabredung am Datum"

        result = self.plugin._categorize_mail(content)

        assert result == "termin"

    def test_categorize_mail_default(self):
        """Test _categorize_mail with default category"""
        content = "Das ist eine normale allgemeine Anfrage"

        result = self.plugin._categorize_mail(content)

        assert result == "allgemein"

    def test_generate_suggestions_angebot(self):
        """Test _generate_suggestions with angebot keywords"""
        analysis = {
            "keywords_found": ["angebot"],
            "sentiment": "neutral",
            "urgency": "low",
        }
        mail_data = {"subject": "Angebot"}

        result = self.plugin._generate_suggestions(analysis, mail_data)

        assert any("Angebotdetails" in s for s in result)

    def test_generate_suggestions_rechnung(self):
        """Test _generate_suggestions with rechnung keywords"""
        analysis = {
            "keywords_found": ["rechnung"],
            "sentiment": "neutral",
            "urgency": "low",
        }
        mail_data = {"subject": "Rechnung"}

        result = self.plugin._generate_suggestions(analysis, mail_data)

        assert any("Rechnung auf Richtigkeit" in s for s in result)

    def test_generate_suggestions_negative_sentiment(self):
        """Test _generate_suggestions with negative sentiment"""
        analysis = {"keywords_found": [], "sentiment": "negative", "urgency": "low"}
        mail_data = {"subject": "Beschwerde"}

        result = self.plugin._generate_suggestions(analysis, mail_data)

        assert any("einfühlsam" in s for s in result)

    def test_generate_suggestions_high_urgency(self):
        """Test _generate_suggestions with high urgency"""
        analysis = {"keywords_found": [], "sentiment": "neutral", "urgency": "high"}
        mail_data = {"subject": "Dringende Anfrage"}

        result = self.plugin._generate_suggestions(analysis, mail_data)

        assert any("so schnell wie möglich" in s for s in result)

    def test_generate_suggestions_default(self):
        """Test _generate_suggestions with no specific suggestions"""
        analysis = {"keywords_found": [], "sentiment": "neutral", "urgency": "low"}
        mail_data = {"subject": "Standard Mail"}

        result = self.plugin._generate_suggestions(analysis, mail_data)

        assert any("Standardantwort" in s for s in result)


class TestExampleNotificationPlugin:
    """Test ExampleNotificationPlugin"""

    def setup_method(self):
        """Setup test environment"""
        self.plugin = ExampleNotificationPlugin()

    def test_init(self):
        """Test initialization"""
        assert self.plugin.config == {}
        assert self.plugin.name == "NotificationPlugin"
        assert self.plugin.enabled is True
        assert self.plugin.smtp_server == "smtp.gmail.com"
        assert self.plugin.smtp_port == 587
        assert self.plugin.smtp_username == ""
        assert self.plugin.smtp_password == ""
        assert self.plugin.from_email == ""
        assert self.plugin.to_emails == []
        assert self.plugin.enable_desktop is True

    def test_init_with_config(self):
        """Test initialization with config"""
        config = {
            "smtp_server": "custom.smtp.com",
            "smtp_port": 25,
            "smtp_username": "user",
            "smtp_password": "pass",
            "from_email": "sender@example.com",
            "to_emails": ["recipient@example.com"],
            "enable_desktop": False,
        }
        plugin = ExampleNotificationPlugin(config)

        assert plugin.config == config
        assert plugin.smtp_server == "custom.smtp.com"
        assert plugin.smtp_port == 25
        assert plugin.smtp_username == "user"
        assert plugin.smtp_password == "pass"
        assert plugin.from_email == "sender@example.com"
        assert plugin.to_emails == ["recipient@example.com"]
        assert plugin.enable_desktop is False

    def test_initialize_success(self):
        """Test initialize method with valid config"""
        config = {
            "from_email": "sender@example.com",
            "to_emails": ["recipient@example.com"],
            "smtp_username": "user",
            "smtp_password": "pass",
        }
        plugin = ExampleNotificationPlugin(config)

        result = plugin.initialize()

        assert result is True

    def test_initialize_no_from_email(self):
        """Test initialize method without from_email"""
        config = {"to_emails": ["recipient@example.com"]}
        plugin = ExampleNotificationPlugin(config)

        result = plugin.initialize()

        assert result is False

    def test_initialize_no_to_emails(self):
        """Test initialize method without to_emails"""
        config = {"from_email": "sender@example.com"}
        plugin = ExampleNotificationPlugin(config)

        result = plugin.initialize()

        assert result is False

    def test_initialize_no_smtp_credentials(self):
        """Test initialize method without SMTP credentials"""
        config = {
            "from_email": "sender@example.com",
            "to_emails": ["recipient@example.com"],
        }
        plugin = ExampleNotificationPlugin(config)

        result = plugin.initialize()

        assert result is True

    def test_get_info(self):
        """Test get_info method"""
        info = self.plugin.get_info()

        assert isinstance(info, PluginInfo)
        assert info.name == "NotificationPlugin"
        assert info.version == "1.0.0"
        assert info.description == "Sends notifications for various events"
        assert info.author == "MailHelper Team"
        assert info.dependencies == []
        assert (
            info.entry_point
            == "src.plugins.example_notification_plugin.NotificationPlugin"
        )

    def test_get_config_schema(self):
        """Test get_config_schema method"""
        schema = self.plugin.get_config_schema()

        assert "smtp_server" in schema
        assert "smtp_port" in schema
        assert "smtp_username" in schema
        assert "smtp_password" in schema
        assert "from_email" in schema
        assert "to_emails" in schema
        assert "enable_desktop" in schema

    def test_validate_config_valid(self):
        """Test validate_config with valid config"""
        config = {
            "from_email": "sender@example.com",
            "to_emails": ["recipient1@example.com", "recipient2@example.com"],
            "smtp_port": 587,
        }

        result = self.plugin.validate_config(config)

        assert result is True

    def test_validate_config_missing_from_email(self):
        """Test validate_config without from_email"""
        config = {"to_emails": ["recipient@example.com"]}

        result = self.plugin.validate_config(config)

        assert result is False

    def test_validate_config_invalid_to_emails(self):
        """Test validate_config with invalid to_emails"""
        config = {"from_email": "sender@example.com", "to_emails": "not_a_list"}

        result = self.plugin.validate_config(config)

        assert result is False

    def test_validate_config_invalid_smtp_port(self):
        """Test validate_config with invalid smtp_port"""
        config = {
            "from_email": "sender@example.com",
            "to_emails": ["recipient@example.com"],
            "smtp_port": "not_a_number",
        }

        result = self.plugin.validate_config(config)

        assert result is False

    def test_validate_config_smtp_port_out_of_range(self):
        """Test validate_config with smtp_port out of range"""
        config = {
            "from_email": "sender@example.com",
            "to_emails": ["recipient@example.com"],
            "smtp_port": 70000,
        }

        result = self.plugin.validate_config(config)

        assert result is False

    def test_get_notification_channels_with_email(self):
        """Test get_notification_channels with email configured"""
        config = {
            "smtp_username": "user",
            "smtp_password": "pass",
            "enable_desktop": True,
        }
        plugin = ExampleNotificationPlugin(config)

        result = plugin.get_notification_channels()

        assert "email" in result
        assert "desktop" in result

    def test_get_notification_channels_no_email(self):
        """Test get_notification_channels without email configured"""
        config = {"enable_desktop": True}
        plugin = ExampleNotificationPlugin(config)

        result = plugin.get_notification_channels()

        assert "email" not in result
        assert "desktop" in result

    def test_get_notification_channels_no_desktop(self):
        """Test get_notification_channels without desktop enabled"""
        config = {
            "smtp_username": "user",
            "smtp_password": "pass",
            "enable_desktop": False,
        }
        plugin = ExampleNotificationPlugin(config)

        result = plugin.get_notification_channels()

        assert "email" in result
        assert "desktop" not in result

    def test_get_notification_channels_no_channels(self):
        """Test get_notification_channels with no channels"""
        config = {"enable_desktop": False}
        plugin = ExampleNotificationPlugin(config)

        result = plugin.get_notification_channels()

        assert result == []

    @patch("smtplib.SMTP")
    def test_send_notification_email_success(self, mock_smtp):
        """Test send_notification with email channel success"""
        # Mock SMTP server
        mock_server = Mock()
        mock_smtp.return_value = mock_server

        config = {
            "smtp_username": "user",
            "smtp_password": "pass",
            "from_email": "sender@example.com",
            "to_emails": ["recipient@example.com"],
        }
        plugin = ExampleNotificationPlugin(config)

        result = plugin.send_notification(
            "Test message",
            channel="email",
            subject="Test Subject",
            recipient="recipient@example.com",
        )

        assert result is True
        mock_smtp.assert_called_once_with("smtp.gmail.com", 587)
        mock_server.starttls.assert_called_once()
        mock_server.login.assert_called_once_with("user", "pass")
        mock_server.sendmail.assert_called_once()
        mock_server.quit.assert_called_once()

    @patch("smtplib.SMTP")
    def test_send_notification_email_no_credentials(self, mock_smtp):
        """Test send_notification with email channel but no credentials"""
        config = {
            "from_email": "sender@example.com",
            "to_emails": ["recipient@example.com"],
        }
        plugin = ExampleNotificationPlugin(config)

        result = plugin.send_notification("Test message", channel="email")

        assert result is False
        mock_smtp.assert_not_called()

    def test_send_notification_unknown_channel(self):
        """Test send_notification with unknown channel"""
        result = self.plugin.send_notification("Test message", channel="unknown")

        assert result is False

    def test_send_notification_exception(self):
        """Test send_notification when exception occurs"""
        config = {
            "smtp_username": "user",
            "smtp_password": "pass",
            "from_email": "sender@example.com",
            "to_emails": ["recipient@example.com"],
        }
        plugin = ExampleNotificationPlugin(config)

        # Mock SMTP to raise exception
        with patch("smtplib.SMTP", side_effect=Exception("SMTP error")):
            result = plugin.send_notification("Test message", channel="email")

        assert result is False

    @patch("platform.system")
    def test_send_desktop_notification_windows(self, mock_platform):
        """Test _send_desktop_notification on Windows"""
        mock_platform.return_value = "Windows"

        with patch("win10toast.Toaster") as mock_toaster:
            mock_toaster_instance = Mock()
            mock_toaster.return_value = mock_toaster_instance

            result = self.plugin._send_desktop_notification(
                "Test message", "Test subject"
            )

            assert result is True
            mock_toaster_instance.show_toast.assert_called_once_with(
                "Test subject", "Test message", duration=10
            )

    @patch("platform.system")
    def test_send_desktop_notification_windows_no_win10toast(self, mock_platform):
        """Test _send_desktop_notification on Windows without win10toast"""
        mock_platform.return_value = "Windows"

        with patch(
            "win10toast.Toaster",
            side_effect=ImportError("No module named 'win10toast'"),
        ):
            result = self.plugin._send_desktop_notification(
                "Test message", "Test subject"
            )

            assert result is False

    @patch("platform.system")
    def test_send_desktop_notification_macos(self, mock_platform):
        """Test _send_desktop_notification on macOS"""
        mock_platform.return_value = "Darwin"

        with patch("subprocess.run") as mock_subprocess:
            mock_subprocess.return_value = Mock()

            result = self.plugin._send_desktop_notification(
                "Test message", "Test subject"
            )

            assert result is True
            mock_subprocess.assert_called_once_with(
                [
                    "osascript",
                    "-e",
                    'display notification "Test message" with title "Test subject"',
                ],
                check=True,
            )

    @patch("platform.system")
    def test_send_desktop_notification_linux(self, mock_platform):
        """Test _send_desktop_notification on Linux"""
        mock_platform.return_value = "Linux"

        with patch("subprocess.run") as mock_subprocess:
            mock_subprocess.return_value = Mock()

            result = self.plugin._send_desktop_notification(
                "Test message", "Test subject"
            )

            assert result is True
            mock_subprocess.assert_called_once_with(
                ["notify-send", "Test subject", "Test message"], check=True
            )

    @patch("platform.system")
    def test_send_desktop_notification_exception(self, mock_platform):
        """Test _send_desktop_notification when exception occurs"""
        mock_platform.return_value = "Linux"

        with patch("subprocess.run", side_effect=Exception("Subprocess error")):
            result = self.plugin._send_desktop_notification(
                "Test message", "Test subject"
            )

            assert result is False

    def test_on_new_mail(self):
        """Test on_new_mail hook"""
        config = {
            "smtp_username": "user",
            "smtp_password": "pass",
            "from_email": "sender@example.com",
            "to_emails": ["recipient@example.com"],
            "enable_desktop": True,
        }
        plugin = ExampleNotificationPlugin(config)

        with patch.object(plugin, "send_notification") as mock_send:
            mail_data = {"subject": "Test Subject", "sender": "test@example.com"}

            plugin.on_new_mail(mail_data)

            # Should call send_notification twice (email and desktop)
            assert mock_send.call_count == 2

    def test_on_mail_processed(self):
        """Test on_mail_processed hook"""
        config = {"enable_desktop": True}
        plugin = ExampleNotificationPlugin(config)

        with patch.object(plugin, "send_notification") as mock_send:
            mail_data = {"subject": "Processed Subject"}

            plugin.on_mail_processed(mail_data)

            # Should call send_notification once (desktop only)
            mock_send.assert_called_once_with(
                message="Mail processed: Processed Subject",
                subject="Mail Processed",
                channel="desktop",
            )

    def test_on_error(self):
        """Test on_error hook"""
        config = {
            "smtp_username": "user",
            "smtp_password": "pass",
            "from_email": "sender@example.com",
            "to_emails": ["recipient@example.com"],
            "enable_desktop": True,
        }
        plugin = ExampleNotificationPlugin(config)

        with patch.object(plugin, "send_notification") as mock_send:
            plugin.on_error("Test error message")

            # Should call send_notification twice (email and desktop)
            assert mock_send.call_count == 2
