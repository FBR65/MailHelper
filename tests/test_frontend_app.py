"""
Tests for frontend app module
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
import tempfile
from pathlib import Path

from src.frontend.app import (
    MailHelperApp,
    AppConfig,
)
from src.core.exceptions import FrontendError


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


class TestMailHelperApp:
    """Test MailHelperApp class"""

    def test_init_default(self):
        """Test default app initialization"""
        with patch("src.frontend.app.Gradio") as mock_gradio:
            mock_gradio_interface = Mock()
            mock_gradio.Interface.return_value = mock_gradio_interface

            app = MailHelperApp()

            assert app.config.theme == "monochrome"
            assert app.config.title == "MailHelper"
            assert app.config.port == 7860
            assert app.config.share is False
            assert app.config.height == 800
            assert app.config.width == 1200
            assert app.interface is mock_gradio_interface

    def test_init_custom_config(self):
        """Test app initialization with custom config"""
        config = AppConfig(
            theme="dark",
            title="Custom MailHelper",
            port=8000,
            share=True,
            height=900,
            width=1400,
        )

        with patch("src.frontend.app.Gradio") as mock_gradio:
            mock_gradio_interface = Mock()
            mock_gradio.Interface.return_value = mock_gradio_interface

            app = MailHelperApp(config)

            assert app.config is config
            assert app.interface is mock_gradio_interface

    def test_init_with_custom_interface(self):
        """Test app initialization with custom interface"""
        mock_interface = Mock()

        app = MailHelperApp(interface=mock_interface)

        assert app.interface is mock_interface

    def test_launch_default(self):
        """Test launching app with default settings"""
        with patch("src.frontend.app.Gradio") as mock_gradio:
            mock_interface = Mock()
            mock_gradio.Interface.return_value = mock_interface

            app = MailHelperApp()

            app.launch()

            mock_interface.launch.assert_called_once_with(
                server_name="0.0.0.0",
                server_port=7860,
                share=False,
                height=800,
                width=1200,
                show_api=False,
            )

    def test_launch_custom_settings(self):
        """Test launching app with custom settings"""
        config = AppConfig(
            theme="dark",
            title="Custom MailHelper",
            port=8000,
            share=True,
            height=900,
            width=1400,
        )

        with patch("src.frontend.app.Gradio") as mock_gradio:
            mock_interface = Mock()
            mock_gradio.Interface.return_value = mock_interface

            app = MailHelperApp(config)

            app.launch()

            mock_interface.launch.assert_called_once_with(
                server_name="0.0.0.0",
                server_port=8000,
                share=True,
                height=900,
                width=1400,
                show_api=False,
            )

    def test_launch_with_custom_args(self):
        """Test launching app with custom arguments"""
        with patch("src.frontend.app.Gradio") as mock_gradio:
            mock_interface = Mock()
            mock_gradio.Interface.return_value = mock_interface

            app = MailHelperApp()

            app.launch(
                server_name="localhost",
                server_port=9000,
                share=True,
                height=1000,
                width=1600,
                show_api=True,
                debug=True,
                quiet=False,
            )

            mock_interface.launch.assert_called_once_with(
                server_name="localhost",
                server_port=9000,
                share=True,
                height=1000,
                width=1600,
                show_api=True,
                debug=True,
                quiet=False,
            )

    def test_launch_not_initialized(self):
        """Test launching app when not initialized"""
        app = MailHelperApp()
        app.interface = None

        with pytest.raises(FrontendError, match="App not initialized"):
            app.launch()

    def test_stop(self):
        """Test stopping the app"""
        with patch("src.frontend.app.Gradio") as mock_gradio:
            mock_interface = Mock()
            mock_gradio.Interface.return_value = mock_interface

            app = MailHelperApp()

            app.stop()

            mock_interface.close.assert_called_once()

    def test_stop_not_initialized(self):
        """Test stopping app when not initialized"""
        app = MailHelperApp()
        app.interface = None

        # Should not raise exception
        app.stop()

    def test_get_interface(self):
        """Test getting the interface"""
        mock_interface = Mock()

        app = MailHelperApp(interface=mock_interface)

        interface = app.get_interface()

        assert interface is mock_interface

    def test_get_interface_not_initialized(self):
        """Test getting interface when not initialized"""
        app = MailHelperApp()
        app.interface = None

        interface = app.get_interface()

        assert interface is None

    def test_set_interface(self):
        """Test setting the interface"""
        mock_interface = Mock()

        app = MailHelperApp()

        app.set_interface(mock_interface)

        assert app.interface is mock_interface

    def test_update_config(self):
        """Test updating configuration"""
        with patch("src.frontend.app.Gradio") as mock_gradio:
            mock_interface = Mock()
            mock_gradio.Interface.return_value = mock_interface

            app = MailHelperApp()

            new_config = AppConfig(
                theme="dark",
                title="Updated MailHelper",
                port=9000,
                share=True,
                height=1000,
                width=1600,
            )

            app.update_config(new_config)

            assert app.config is new_config

    def test_update_config_partial(self):
        """Test updating configuration partially"""
        with patch("src.frontend.app.Gradio") as mock_gradio:
            mock_interface = Mock()
            mock_gradio.Interface.return_value = mock_interface

            app = MailHelperApp()

            app.update_config(port=9000, share=True)

            assert app.config.port == 9000
            assert app.config.share is True
            # Other values should remain unchanged
            assert app.config.theme == "monochrome"
            assert app.config.title == "MailHelper"
            assert app.config.height == 800
            assert app.config.width == 1200

    def test_get_config(self):
        """Test getting configuration"""
        config = AppConfig(theme="dark", title="Custom MailHelper")

        app = MailHelperApp(config)

        retrieved_config = app.get_config()

        assert retrieved_config is config

    def test_get_status(self):
        """Test getting app status"""
        with patch("src.frontend.app.Gradio") as mock_gradio:
            mock_interface = Mock()
            mock_interface.is_launched = True
            mock_gradio.Interface.return_value = mock_interface

            app = MailHelperApp()

            status = app.get_status()

            expected = {
                "initialized": True,
                "launched": True,
                "config": {
                    "theme": "monochrome",
                    "title": "MailHelper",
                    "port": 7860,
                    "share": False,
                    "height": 800,
                    "width": 1200,
                },
            }

            assert status == expected

    def test_get_status_not_initialized(self):
        """Test getting app status when not initialized"""
        app = MailHelperApp()
        app.interface = None

        status = app.get_status()

        expected = {
            "initialized": False,
            "launched": False,
            "config": {
                "theme": "monochrome",
                "title": "MailHelper",
                "port": 7860,
                "share": False,
                "height": 800,
                "width": 1200,
            },
        }

        assert status == expected

    def test_context_manager(self):
        """Test app as context manager"""
        with patch("src.frontend.app.Gradio") as mock_gradio:
            mock_interface = Mock()
            mock_gradio.Interface.return_value = mock_interface

            with MailHelperApp() as app:
                assert app is not None
                assert app.interface is mock_interface

            # Should be stopped after context exit
            mock_interface.close.assert_called_once()

    def test_context_manager_exception(self):
        """Test app context manager with exception"""
        with patch("src.frontend.app.Gradio") as mock_gradio:
            mock_interface = Mock()
            mock_gradio.Interface.return_value = mock_interface

            with pytest.raises(ValueError):
                with MailHelperApp() as app:
                    assert app.interface is mock_interface
                    raise ValueError("Test exception")

            # Should be stopped even after exception
            mock_interface.close.assert_called_once()

    def test_reload_interface(self):
        """Test reloading the interface"""
        with patch("src.frontend.app.Gradio") as mock_gradio:
            mock_interface1 = Mock()
            mock_interface2 = Mock()
            mock_gradio.Interface.side_effect = [mock_interface1, mock_interface2]

            app = MailHelperApp()

            # Stop first interface
            app.stop()

            # Reload with new interface
            app.reload_interface()

            assert app.interface is mock_interface2
            mock_interface1.close.assert_called_once()

    def test_reload_interface_not_initialized(self):
        """Test reloading interface when not initialized"""
        with patch("src.frontend.app.Gradio") as mock_gradio:
            mock_interface = Mock()
            mock_gradio.Interface.return_value = mock_interface

            app = MailHelperApp()
            app.interface = None

            app.reload_interface()

            assert app.interface is mock_interface

    def test_create_interface_default(self):
        """Test creating interface with default settings"""
        with patch("src.frontend.app.Gradio") as mock_gradio:
            mock_interface = Mock()
            mock_gradio.Interface.return_value = mock_interface

            app = MailHelperApp()

            interface = app.create_interface()

            assert interface is mock_interface
            mock_gradio.Interface.assert_called_once()

    def test_create_interface_custom_components(self):
        """Test creating interface with custom components"""
        with patch("src.frontend.app.Gradio") as mock_gradio:
            mock_interface = Mock()
            mock_gradio.Interface.return_value = mock_interface

            app = MailHelperApp()

            # Mock components
            mock_header = Mock()
            mock_sidebar = Mock()
            mock_main = Mock()
            mock_footer = Mock()

            interface = app.create_interface(
                header=mock_header,
                sidebar=mock_sidebar,
                main=mock_main,
                footer=mock_footer,
            )

            assert interface is mock_interface
            mock_gradio.Interface.assert_called_once()

    def test_create_interface_custom_layout(self):
        """Test creating interface with custom layout"""
        with patch("src.frontend.app.Gradio") as mock_gradio:
            mock_interface = Mock()
            mock_gradio.Interface.return_value = mock_interface

            app = MailHelperApp()

            interface = app.create_interface(
                layout="column", title="Custom Title", description="Custom Description"
            )

            assert interface is mock_interface
            mock_gradio.Interface.assert_called_once()

    def test_create_interface_with_theme(self):
        """Test creating interface with theme"""
        with patch("src.frontend.app.Gradio") as mock_gradio:
            mock_interface = Mock()
            mock_gradio.Interface.return_value = mock_interface

            app = MailHelperApp()

            interface = app.create_interface(theme="dark")

            assert interface is mock_interface
            mock_gradio.Interface.assert_called_once()

    def test_create_interface_with_css(self):
        """Test creating interface with custom CSS"""
        with patch("src.frontend.app.Gradio") as mock_gradio:
            mock_interface = Mock()
            mock_gradio.Interface.return_value = mock_interface

            app = MailHelperApp()

            interface = app.create_interface(css="custom-css")

            assert interface is mock_interface
            mock_gradio.Interface.assert_called_once()

    def test_create_interface_with_js(self):
        """Test creating interface with custom JavaScript"""
        with patch("src.frontend.app.Gradio") as mock_gradio:
            mock_interface = Mock()
            mock_gradio.Interface.return_value = mock_interface

            app = MailHelperApp()

            interface = app.create_interface(js="custom-js")

            assert interface is mock_interface
            mock_gradio.Interface.assert_called_once()

    def test_create_interface_with_all_options(self):
        """Test creating interface with all options"""
        with patch("src.frontend.app.Gradio") as mock_gradio:
            mock_interface = Mock()
            mock_gradio.Interface.return_value = mock_interface

            app = MailHelperApp()

            interface = app.create_interface(
                layout="column",
                title="Custom Title",
                description="Custom Description",
                theme="dark",
                css="custom-css",
                js="custom-js",
                allow_flagging=True,
                allow_screenshot=True,
                show_error=True,
                show_progress=True,
            )

            assert interface is mock_interface
            mock_gradio.Interface.assert_called_once()

    def test_create_interface_failure(self):
        """Test creating interface failure"""
        with patch("src.frontend.app.Gradio") as mock_gradio:
            mock_gradio.Interface.side_effect = Exception("Failed to create interface")

            app = MailHelperApp()

            with pytest.raises(FrontendError, match="Failed to create interface"):
                app.create_interface()

    def test_update_interface(self):
        """Test updating interface"""
        with patch("src.frontend.app.Gradio") as mock_gradio:
            mock_interface = Mock()
            mock_gradio.Interface.return_value = mock_interface

            app = MailHelperApp()

            app.update_interface(
                theme="dark",
                title="Updated Title",
                description="Updated Description",
            )

            # Interface should be updated
            assert app.interface is mock_interface

    def test_update_interface_failure(self):
        """Test updating interface failure"""
        with patch("src.frontend.app.Gradio") as mock_gradio:
            mock_interface = Mock()
            mock_gradio.Interface.return_value = mock_interface

            app = MailHelperApp()

            # Stop the interface
            app.stop()

            # Try to update when not initialized
            with pytest.raises(FrontendError, match="App not initialized"):
                app.update_interface(theme="dark")

    def test_get_interface_info(self):
        """Test getting interface information"""
        with patch("src.frontend.app.Gradio") as mock_gradio:
            mock_interface = Mock()
            mock_interface.title = "Test Interface"
            mock_interface.description = "Test Description"
            mock_interface.theme = "dark"
            mock_gradio.Interface.return_value = mock_interface

            app = MailHelperApp()

            info = app.get_interface_info()

            expected = {
                "title": "Test Interface",
                "description": "Test Description",
                "theme": "dark",
                "initialized": True,
                "launched": False,
            }

            assert info == expected

    def test_get_interface_info_not_initialized(self):
        """Test getting interface information when not initialized"""
        app = MailHelperApp()
        app.interface = None

        info = app.get_interface_info()

        expected = {
            "title": None,
            "description": None,
            "theme": None,
            "initialized": False,
            "launched": False,
        }

        assert info == expected

    def test_set_theme(self):
        """Test setting theme"""
        with patch("src.frontend.app.Gradio") as mock_gradio:
            mock_interface = Mock()
            mock_gradio.Interface.return_value = mock_interface

            app = MailHelperApp()

            app.set_theme("dark")

            assert app.config.theme == "dark"

    def test_set_theme_invalid(self):
        """Test setting invalid theme"""
        app = MailHelperApp()

        with pytest.raises(ValueError, match="Invalid theme"):
            app.set_theme("invalid_theme")

    def test_set_title(self):
        """Test setting title"""
        with patch("src.frontend.app.Gradio") as mock_gradio:
            mock_interface = Mock()
            mock_gradio.Interface.return_value = mock_interface

            app = MailHelperApp()

            app.set_title("Custom Title")

            assert app.config.title == "Custom Title"

    def test_set_port(self):
        """Test setting port"""
        with patch("src.frontend.app.Gradio") as mock_gradio:
            mock_interface = Mock()
            mock_gradio.Interface.return_value = mock_interface

            app = MailHelperApp()

            app.set_port(8000)

            assert app.config.port == 8000

    def test_set_port_invalid(self):
        """Test setting invalid port"""
        app = MailHelperApp()

        with pytest.raises(ValueError, match="Invalid port"):
            app.set_port(0)

    def test_set_share(self):
        """Test setting share"""
        with patch("src.frontend.app.Gradio") as mock_gradio:
            mock_interface = Mock()
            mock_gradio.Interface.return_value = mock_interface

            app = MailHelperApp()

            app.set_share(True)

            assert app.config.share is True

    def test_set_dimensions(self):
        """Test setting dimensions"""
        with patch("src.frontend.app.Gradio") as mock_gradio:
            mock_interface = Mock()
            mock_gradio.Interface.return_value = mock_interface

            app = MailHelperApp()

            app.set_dimensions(1000, 1600)

            assert app.config.height == 1000
            assert app.config.width == 1600

    def test_set_dimensions_invalid(self):
        """Test setting invalid dimensions"""
        app = MailHelperApp()

        with pytest.raises(ValueError, match="Invalid dimensions"):
            app.set_dimensions(0, 1600)

    def test_validate_config(self):
        """Test validating configuration"""
        with patch("src.frontend.app.Gradio") as mock_gradio:
            mock_interface = Mock()
            mock_gradio.Interface.return_value = mock_interface

            app = MailHelperApp()

            result = app.validate_config()

            assert result is True

    def test_validate_config_invalid(self):
        """Test validating invalid configuration"""
        app = MailHelperApp()

        # Set invalid port
        app.config.port = 0

        result = app.validate_config()

        assert result is False

    def test_get_supported_themes(self):
        """Test getting supported themes"""
        with patch("src.frontend.app.Gradio") as mock_gradio:
            mock_interface = Mock()
            mock_gradio.Interface.return_value = mock_interface

            app = MailHelperApp()

            themes = app.get_supported_themes()

            expected = ["monochrome", "dark", "light"]

            assert themes == expected

    def test_get_supported_layouts(self):
        """Test getting supported layouts"""
        with patch("src.frontend.app.Gradio") as mock_gradio:
            mock_interface = Mock()
            mock_gradio.Interface.return_value = mock_interface

            app = MailHelperApp()

            layouts = app.get_supported_layouts()

            expected = ["column", "row", "grid"]

            assert layouts == expected

    def test_export_config(self):
        """Test exporting configuration"""
        with patch("src.frontend.app.Gradio") as mock_gradio:
            mock_interface = Mock()
            mock_gradio.Interface.return_value = mock_interface

            app = MailHelperApp()

            config_dict = app.export_config()

            expected = {
                "theme": "monochrome",
                "title": "MailHelper",
                "port": 7860,
                "share": False,
                "height": 800,
                "width": 1200,
            }

            assert config_dict == expected

    def test_import_config(self):
        """Test importing configuration"""
        with patch("src.frontend.app.Gradio") as mock_gradio:
            mock_interface = Mock()
            mock_gradio.Interface.return_value = mock_interface

            app = MailHelperApp()

            config_dict = {
                "theme": "dark",
                "title": "Custom MailHelper",
                "port": 8000,
                "share": True,
                "height": 900,
                "width": 1400,
            }

            app.import_config(config_dict)

            assert app.config.theme == "dark"
            assert app.config.title == "Custom MailHelper"
            assert app.config.port == 8000
            assert app.config.share is True
            assert app.config.height == 900
            assert app.config.width == 1400

    def test_import_config_invalid(self):
        """Test importing invalid configuration"""
        with patch("src.frontend.app.Gradio") as mock_gradio:
            mock_interface = Mock()
            mock_gradio.Interface.return_value = mock_interface

            app = MailHelperApp()

            config_dict = {
                "theme": "invalid_theme",
                "title": "Custom MailHelper",
                "port": 0,
                "share": True,
                "height": 900,
                "width": 1400,
            }

            with pytest.raises(ValueError, match="Invalid configuration"):
                app.import_config(config_dict)

    def test_reset_config(self):
        """Test resetting configuration"""
        with patch("src.frontend.app.Gradio") as mock_gradio:
            mock_interface = Mock()
            mock_gradio.Interface.return_value = mock_interface

            app = MailHelperApp()

            # Modify configuration
            app.config.theme = "dark"
            app.config.title = "Custom MailHelper"
            app.config.port = 8000

            # Reset configuration
            app.reset_config()

            # Check if configuration was reset to defaults
            assert app.config.theme == "monochrome"
            assert app.config.title == "MailHelper"
            assert app.config.port == 7860

    def test_get_app_info(self):
        """Test getting application information"""
        with patch("src.frontend.app.Gradio") as mock_gradio:
            mock_interface = Mock()
            mock_gradio.Interface.return_value = mock_interface

            app = MailHelperApp()

            info = app.get_app_info()

            expected = {
                "name": "MailHelper",
                "version": "1.0.0",
                "description": "MailHelper Frontend Application",
                "author": "MailHelper Team",
                "initialized": True,
                "launched": False,
                "config": {
                    "theme": "monochrome",
                    "title": "MailHelper",
                    "port": 7860,
                    "share": False,
                    "height": 800,
                    "width": 1200,
                },
            }

            assert info == expected

    def test_get_app_info_not_initialized(self):
        """Test getting application information when not initialized"""
        app = MailHelperApp()
        app.interface = None

        info = app.get_app_info()

        expected = {
            "name": "MailHelper",
            "version": "1.0.0",
            "description": "MailHelper Frontend Application",
            "author": "MailHelper Team",
            "initialized": False,
            "launched": False,
            "config": {
                "theme": "monochrome",
                "title": "MailHelper",
                "port": 7860,
                "share": False,
                "height": 800,
                "width": 1200,
            },
        }

        assert info == expected
