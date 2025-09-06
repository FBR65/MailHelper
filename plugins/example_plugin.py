"""Example plugin for MailHelper"""

import logging
from typing import Dict, Any
from src.core.plugin_manager import BasePlugin

logger = logging.getLogger(__name__)


class ExamplePlugin(BasePlugin):
    """Example plugin implementation"""

    def initialize(self) -> bool:
        """Initialize the plugin"""
        logger.info("Initializing ExamplePlugin")
        return True

    def execute(self, *args, **kwargs) -> Any:
        """Execute the plugin's main functionality"""
        logger.info("Executing ExamplePlugin")
        return {"status": "success", "message": "Example plugin executed"}

    def cleanup(self) -> None:
        """Cleanup resources"""
        logger.info("Cleaning up ExamplePlugin")
