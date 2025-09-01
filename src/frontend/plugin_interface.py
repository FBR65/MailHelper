"""
Plugin Interface for MailHelper
"""

import logging
import json
from typing import Dict, List, Any, Optional
from pathlib import Path
import gradio as gr

from ..core.plugin_manager import PluginManager, PluginConfig
from ..core.exceptions import PluginError
from ..core.logging_config import get_logger

logger = get_logger("plugin_interface")


class PluginInterface:
    """Interface for plugin management in Gradio"""

    def __init__(self, plugin_manager: PluginManager):
        self.plugin_manager = plugin_manager

    def get_plugin_list(self) -> List[Dict[str, Any]]:
        """Get list of all plugins with their status"""
        try:
            status = self.plugin_manager.get_plugin_status()
            return list(status.values())
        except Exception as e:
            logger.error(f"Error getting plugin list: {e}")
            return []

    def get_plugin_details(self, plugin_name: str) -> Dict[str, Any]:
        """Get detailed information about a specific plugin"""
        try:
            plugin = self.plugin_manager.get_plugin(plugin_name)
            if not plugin:
                return {"error": f"Plugin {plugin_name} not found"}

            info = plugin.get_info()
            config = self.plugin_manager.plugin_configs.get(plugin_name, PluginConfig())

            return {
                "name": info.name,
                "version": info.version,
                "description": info.description,
                "author": info.author,
                "dependencies": info.dependencies,
                "enabled": plugin.enabled,
                "priority": config.priority,
                "settings": config.settings,
                "config_schema": plugin.get_config_schema(),
            }
        except Exception as e:
            logger.error(f"Error getting plugin details: {e}")
            return {"error": str(e)}

    def enable_plugin(self, plugin_name: str) -> bool:
        """Enable a plugin"""
        try:
            return self.plugin_manager.enable_plugin(plugin_name)
        except Exception as e:
            logger.error(f"Error enabling plugin {plugin_name}: {e}")
            return False

    def disable_plugin(self, plugin_name: str) -> bool:
        """Disable a plugin"""
        try:
            return self.plugin_manager.disable_plugin(plugin_name)
        except Exception as e:
            logger.error(f"Error disabling plugin {plugin_name}: {e}")
            return False

    def install_plugin(self, plugin_file: str, config: str = "{}") -> Dict[str, Any]:
        """Install a plugin from a file"""
        try:
            # Parse config
            config_dict = json.loads(config) if config else {}

            # Install plugin
            success = self.plugin_manager.install_plugin(plugin_file, config_dict)

            if success:
                return {"success": True, "message": f"Plugin installed successfully"}
            else:
                return {"success": False, "message": f"Failed to install plugin"}

        except json.JSONDecodeError:
            return {"success": False, "message": "Invalid JSON configuration"}
        except Exception as e:
            logger.error(f"Error installing plugin: {e}")
            return {"success": False, "message": str(e)}

    def uninstall_plugin(self, plugin_name: str) -> Dict[str, Any]:
        """Uninstall a plugin"""
        try:
            success = self.plugin_manager.uninstall_plugin(plugin_name)

            if success:
                return {"success": True, "message": f"Plugin uninstalled successfully"}
            else:
                return {"success": False, "message": f"Failed to uninstall plugin"}

        except Exception as e:
            logger.error(f"Error uninstalling plugin: {e}")
            return {"success": False, "message": str(e)}

    def update_plugin_config(self, plugin_name: str, config: str) -> Dict[str, Any]:
        """Update plugin configuration"""
        try:
            # Parse config
            config_dict = json.loads(config)

            # Validate config
            plugin = self.plugin_manager.get_plugin(plugin_name)
            if not plugin:
                return {"success": False, "message": f"Plugin {plugin_name} not found"}

            if not plugin.validate_config(config_dict):
                return {"success": False, "message": "Invalid configuration"}

            # Update config
            if plugin_name in self.plugin_manager.plugin_configs:
                self.plugin_manager.plugin_configs[plugin_name].settings = config_dict
            else:
                self.plugin_manager.plugin_configs[plugin_name] = PluginConfig(
                    settings=config_dict
                )

            # Reload plugin if needed
            self.plugin_manager.reload_plugin(plugin_name)

            return {"success": True, "message": "Configuration updated successfully"}

        except json.JSONDecodeError:
            return {"success": False, "message": "Invalid JSON configuration"}
        except Exception as e:
            logger.error(f"Error updating plugin config: {e}")
            return {"success": False, "message": str(e)}

    def discover_plugins(self) -> List[str]:
        """Discover available plugins"""
        try:
            return self.plugin_manager.discover_plugins()
        except Exception as e:
            logger.error(f"Error discovering plugins: {e}")
            return []

    def get_plugin_hooks(self, plugin_name: str) -> List[str]:
        """Get available hooks for a plugin"""
        try:
            plugin = self.plugin_manager.get_plugin(plugin_name)
            if not plugin:
                return []

            # Get methods that start with "on_"
            hooks = []
            for method_name in dir(plugin):
                if method_name.startswith("on_") and callable(
                    getattr(plugin, method_name)
                ):
                    hooks.append(method_name[3:])  # Remove "on_" prefix

            return hooks
        except Exception as e:
            logger.error(f"Error getting plugin hooks: {e}")
            return []

    def execute_plugin_hook(self, hook_name: str, *args, **kwargs) -> List[Any]:
        """Execute a hook in all plugins"""
        try:
            return self.plugin_manager.execute_hook(hook_name, *args, **kwargs)
        except Exception as e:
            logger.error(f"Error executing hook {hook_name}: {e}")
            return []


def create_plugin_interface(plugin_manager: PluginManager) -> gr.Blocks:
    """Create Gradio interface for plugin management"""

    plugin_interface = PluginInterface(plugin_manager)

    with gr.Blocks(theme=gr.themes.Monochrome()) as interface:
        gr.Markdown("## Plugin Management")

        with gr.Tabs():
            # Plugin List Tab
            with gr.TabItem("Plugin List"):
                with gr.Row():
                    with gr.Column(scale=3):
                        plugin_list = gr.Dataframe(
                            headers=[
                                "Name",
                                "Version",
                                "Description",
                                "Author",
                                "Enabled",
                                "Priority",
                            ],
                            datatype=["str", "str", "str", "str", "bool", "number"],
                            interactive=False,
                            height=400,
                        )

                        refresh_btn = gr.Button("Refresh List", variant="secondary")

                    with gr.Column(scale=2):
                        plugin_details = gr.JSON(
                            label="Plugin Details", interactive=False
                        )

                        plugin_name_input = gr.Textbox(
                            label="Plugin Name", placeholder="Enter plugin name..."
                        )

                        details_btn = gr.Button("Get Details")

                # Plugin Actions
                with gr.Row():
                    enable_btn = gr.Button("Enable Plugin", variant="primary")
                    disable_btn = gr.Button("Disable Plugin", variant="secondary")
                    uninstall_btn = gr.Button("Uninstall Plugin", variant="stop")

                # Status message
                status_message = gr.Textbox(label="Status", interactive=False, lines=2)

            # Plugin Configuration Tab
            with gr.TabItem("Plugin Configuration"):
                with gr.Row():
                    with gr.Column():
                        config_plugin_select = gr.Dropdown(
                            label="Select Plugin", choices=[]
                        )

                        config_json = gr.JSON(
                            label="Current Configuration", interactive=False
                        )

                        config_text = gr.Textbox(
                            label="Configuration (JSON)",
                            lines=10,
                            placeholder="Enter plugin configuration as JSON...",
                        )

                        update_config_btn = gr.Button("Update Configuration")

                    with gr.Column():
                        config_schema = gr.JSON(
                            label="Configuration Schema", interactive=False
                        )

                        config_validation = gr.Textbox(
                            label="Validation", interactive=False, lines=2
                        )

            # Plugin Installation Tab
            with gr.TabItem("Plugin Installation"):
                with gr.Row():
                    with gr.Column():
                        plugin_file = gr.File(label="Plugin File", file_types=[".py"])

                        install_config = gr.Textbox(
                            label="Installation Configuration (JSON)",
                            lines=5,
                            placeholder='{"setting1": "value1", "setting2": "value2"}',
                        )

                        install_btn = gr.Button("Install Plugin", variant="primary")

                    with gr.Column():
                        install_result = gr.JSON(
                            label="Installation Result", interactive=False
                        )

                        discover_btn = gr.Button("Discover Plugins")

                        discovered_plugins = gr.JSON(
                            label="Discovered Plugins", interactive=False
                        )

            # Plugin Hooks Tab
            with gr.TabItem("Plugin Hooks"):
                with gr.Row():
                    with gr.Column():
                        hook_plugin_select = gr.Dropdown(
                            label="Select Plugin", choices=[]
                        )

                        hooks_list = gr.Dataframe(
                            headers=["Hook Name"],
                            datatype=["str"],
                            interactive=False,
                            height=300,
                        )

                        hook_name_input = gr.Textbox(
                            label="Hook Name", placeholder="Enter hook name..."
                        )

                        execute_hook_btn = gr.Button("Execute Hook")

                    with gr.Column():
                        hook_args = gr.Textbox(
                            label="Hook Arguments (JSON)",
                            lines=5,
                            placeholder='{"arg1": "value1", "arg2": "value2"}',
                        )

                        hook_result = gr.JSON(label="Hook Result", interactive=False)

        # Event handlers
        def refresh_plugin_list():
            plugins = plugin_interface.get_plugin_list()
            if plugins:
                data = []
                for plugin in plugins:
                    data.append(
                        [
                            plugin["name"],
                            plugin["version"],
                            plugin["description"][:50] + "..."
                            if len(plugin["description"]) > 50
                            else plugin["description"],
                            plugin["author"],
                            plugin["enabled"],
                            plugin["priority"],
                        ]
                    )
                return gr.Dataframe(
                    value=data,
                    headers=[
                        "Name",
                        "Version",
                        "Description",
                        "Author",
                        "Enabled",
                        "Priority",
                    ],
                )
            return gr.Dataframe(
                value=[],
                headers=[
                    "Name",
                    "Version",
                    "Description",
                    "Author",
                    "Enabled",
                    "Priority",
                ],
            )

        def on_plugin_select(evt: gr.SelectData):
            if evt:
                plugin_name = evt["value"][0]  # First column is name
                details = plugin_interface.get_plugin_details(plugin_name)
                return details

        def on_details_click(plugin_name):
            if plugin_name:
                details = plugin_interface.get_plugin_details(plugin_name)
                return details
            return {}

        def on_enable_click(plugin_name):
            if plugin_name:
                success = plugin_interface.enable_plugin(plugin_name)
                if success:
                    return f"Plugin {plugin_name} enabled successfully"
                else:
                    return f"Failed to enable plugin {plugin_name}"
            return "Please select a plugin"

        def on_disable_click(plugin_name):
            if plugin_name:
                success = plugin_interface.disable_plugin(plugin_name)
                if success:
                    return f"Plugin {plugin_name} disabled successfully"
                else:
                    return f"Failed to disable plugin {plugin_name}"
            return "Please select a plugin"

        def on_uninstall_click(plugin_name):
            if plugin_name:
                result = plugin_interface.uninstall_plugin(plugin_name)
                return result["message"]
            return "Please select a plugin"

        def on_config_plugin_select(plugin_name):
            if plugin_name:
                details = plugin_interface.get_plugin_details(plugin_name)
                config_schema = details.get("config_schema", {})
                current_config = details.get("settings", {})
                return current_config, config_schema
            return {}, {}

        def on_update_config_click(plugin_name, config_text):
            if plugin_name and config_text:
                result = plugin_interface.update_plugin_config(plugin_name, config_text)
                return result["message"]
            return "Please select a plugin and enter configuration"

        def on_install_click(plugin_file, config_text):
            if plugin_file:
                result = plugin_interface.install_plugin(plugin_file.name, config_text)
                return result
            return {"success": False, "message": "Please select a plugin file"}

        def on_discover_click():
            discovered = plugin_interface.discover_plugins()
            return {"discovered_plugins": discovered}

        def on_hook_plugin_select(plugin_name):
            if plugin_name:
                hooks = plugin_interface.get_plugin_hooks(plugin_name)
                if hooks:
                    data = [[hook] for hook in hooks]
                    return gr.Dataframe(value=data, headers=["Hook Name"])
                return gr.Dataframe(value=[], headers=["Hook Name"])
            return gr.Dataframe(value=[], headers=["Hook Name"])

        def on_execute_hook_click(hook_name, args_text):
            if hook_name:
                try:
                    args = json.loads(args_text) if args_text else {}
                    result = plugin_interface.execute_plugin_hook(hook_name, **args)
                    return {"result": result}
                except json.JSONDecodeError:
                    return {"error": "Invalid JSON arguments"}
                except Exception as e:
                    return {"error": str(e)}
            return {"error": "Please enter a hook name"}

        # Connect event handlers
        refresh_btn.click(refresh_plugin_list, outputs=plugin_list)
        plugin_list.select(on_plugin_select, outputs=plugin_details)
        details_btn.click(
            on_details_click, inputs=plugin_name_input, outputs=plugin_details
        )
        enable_btn.click(
            on_enable_click, inputs=plugin_name_input, outputs=status_message
        )
        disable_btn.click(
            on_disable_click, inputs=plugin_name_input, outputs=status_message
        )
        uninstall_btn.click(
            on_uninstall_click, inputs=plugin_name_input, outputs=status_message
        )

        config_plugin_select.change(
            on_config_plugin_select, outputs=[config_json, config_schema]
        )
        update_config_btn.click(
            on_update_config_click,
            inputs=[config_plugin_select, config_text],
            outputs=status_message,
        )

        install_btn.click(
            on_install_click,
            inputs=[plugin_file, install_config],
            outputs=install_result,
        )
        discover_btn.click(on_discover_click, outputs=discovered_plugins)

        hook_plugin_select.change(on_hook_plugin_select, outputs=hooks_list)
        execute_hook_btn.click(
            on_execute_hook_click,
            inputs=[hook_name_input, hook_args],
            outputs=hook_result,
        )

        # Initialize
        interface.load(refresh_plugin_list, outputs=plugin_list)
        interface.load(refresh_plugin_list, outputs=config_plugin_select)
        interface.load(refresh_plugin_list, outputs=hook_plugin_select)

    return interface
