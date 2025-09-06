"""
Core engine for MailHelper application
"""

import logging
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass

from .config import Config, ConfigManager
from .exceptions import MailHelperException, ConfigurationError
from .plugin_manager import PluginManager
from .mail_service import MailService

logger = logging.getLogger(__name__)


@dataclass
class SystemStatus:
    """System status information"""

    exchange_connected: bool = False
    llm_available: bool = False
    storage_ready: bool = False
    clusters_loaded: bool = False
    last_error: Optional[str] = None


class MailHelperEngine:
    """Main engine for MailHelper application"""

    def __init__(self, config_manager: Optional[ConfigManager] = None):
        self.config_manager = config_manager or ConfigManager()
        self.config = self.config_manager.get_config()
        self.status = SystemStatus()

        # Initialize storage paths
        self._ensure_storage_paths()

        # Initialize components
        self.exchange_connector = None
        self.clustering_engine = None
        self.llm_client = None
        self.storage_manager = None
        self.mail_service = None
        self.plugin_manager = None

        logger.info("MailHelper engine initialized")

    def _ensure_storage_paths(self) -> None:
        """Ensure all necessary storage paths exist"""
        try:
            storage_config = self.config.storage

            # Create base storage directory
            base_path = storage_config.get_resolved_base_path()
            base_path.mkdir(parents=True, exist_ok=True)

            # Create subdirectories
            storage_config.get_cluster_path().mkdir(parents=True, exist_ok=True)
            storage_config.get_config_path().mkdir(parents=True, exist_ok=True)
            storage_config.get_credential_path().mkdir(parents=True, exist_ok=True)

            self.status.storage_ready = True
            logger.info(f"Storage paths created at: {base_path}")

        except Exception as e:
            error_msg = f"Failed to create storage paths: {str(e)}"
            logger.error(error_msg)
            self.status.last_error = error_msg
            self.status.storage_ready = False
            raise ConfigurationError(error_msg)

    def initialize_exchange_connector(self) -> None:
        """Initialize Exchange connector"""
        try:
            from ..exchange.connector import ExchangeConnector, ConnectionConfig

            # Convert ExchangeConfig to ConnectionConfig
            exchange_config = self.config.exchange
            connection_config = ConnectionConfig(
                email=exchange_config.username,
                password=exchange_config.password,
                domain=exchange_config.server.split(".")[0]
                if exchange_config.server
                else None,
                autodiscover=exchange_config.autodiscover,
                access_type=exchange_config.access_type,
                timeout=exchange_config.timeout,
                server_url=exchange_config.server_url,
            )

            self.exchange_connector = ExchangeConnector(connection_config)
            self.status.exchange_connected = True
            logger.info("Exchange connector initialized")
        except Exception as e:
            error_msg = f"Failed to initialize Exchange connector: {str(e)}"
            logger.error(error_msg)
            self.status.last_error = error_msg
            self.status.exchange_connected = False
            raise

    def initialize_clustering_engine(self) -> None:
        """Initialize clustering engine"""
        try:
            from ..clustering.engine import ClusteringEngine, ClusterConfig

            clustering_config = self.config.clustering

            # Create ClusterConfig for the clustering engine
            engine_config = ClusterConfig(
                algorithm=clustering_config.algorithm,
                num_clusters=clustering_config.n_clusters,
                min_cluster_size=clustering_config.min_cluster_size,
                max_features=1000,
                subject_weight=clustering_config.subject_weight,
                body_weight=clustering_config.body_weight,
                passes=10,
                iterations=50,
                random_state=42,
                alpha="symmetric",
                eta="symmetric",
            )

            self.clustering_engine = ClusteringEngine(engine_config)
            logger.info("Clustering engine initialized")
        except Exception as e:
            error_msg = f"Failed to initialize clustering engine: {str(e)}"
            logger.error(error_msg)
            self.status.last_error = error_msg
            raise

    def initialize_llm_client(self) -> None:
        """Initialize LLM client"""
        try:
            from ..llm.client import LLMClient

            llm_config = self.config.llm

            # Get API key from environment if not configured
            if not llm_config.api_key:
                llm_config.api_key = self.config.get_env_llm_api_key()

            # Set default temperature if not configured
            if llm_config.temperature is None:
                llm_config.temperature = 0.7

            self.llm_client = LLMClient(llm_config)
            self.status.llm_available = True
            logger.info("LLM client initialized")
        except Exception as e:
            error_msg = f"Failed to initialize LLM client: {str(e)}"
            logger.error(error_msg)
            self.status.last_error = error_msg
            self.status.llm_available = False
            raise

    def initialize_storage_manager(self) -> None:
        """Initialize storage manager"""
        try:
            from ..storage.manager import StorageManager

            # Update the storage config with the current base path
            storage_config = self.config.storage
            if hasattr(self.config, "storage") and hasattr(
                self.config.storage, "base_path"
            ):
                storage_config.base_path = str(storage_config.get_resolved_base_path())

            self.storage_manager = StorageManager(storage_config)
            self.status.storage_ready = True
            logger.info("Storage manager initialized")
        except Exception as e:
            error_msg = f"Failed to initialize storage manager: {str(e)}"
            logger.error(error_msg)
            self.status.last_error = error_msg
            self.status.storage_ready = False
            raise

    def initialize_mail_service(self) -> None:
        """Initialize mail service"""
        try:
            # Create a default mail service config if not available
            mail_service_config = getattr(self.config, "mail_service", None)
            if mail_service_config is None:
                # Create a default config
                from .mail_service import MailServiceConfig

                mail_service_config = MailServiceConfig(
                    email="test@example.com",
                    password="testpass",
                    domain="example.com",
                    autodiscover=True,
                    access_type="delegate",
                    timeout=300,
                )

            self.mail_service = MailService(
                mail_service_config, self.exchange_connector
            )
            self.status.exchange_connected = True
            logger.info("Mail service initialized")
        except Exception as e:
            error_msg = f"Failed to initialize mail service: {str(e)}"
            logger.error(error_msg)
            self.status.last_error = error_msg
            self.status.exchange_connected = False
            raise

    def initialize_plugin_manager(self) -> None:
        """Initialize plugin manager"""
        try:
            # Create a default plugin config if not available
            plugin_config = getattr(self.config, "plugins", None)
            if plugin_config is None:
                # Create a default config
                plugin_config = type(
                    "PluginConfig",
                    (),
                    {
                        "enabled_plugins": [],
                        "disabled_plugins": [],
                        "auto_load": True,
                        "plugin_timeout": 30,
                        "plugin_dir": "plugins",
                    },
                )()

            self.plugin_manager = PluginManager(plugin_config)
            logger.info("Plugin manager initialized")
        except Exception as e:
            error_msg = f"Failed to initialize plugin manager: {str(e)}"
            logger.error(error_msg)
            self.status.last_error = error_msg
            raise

    def initialize_all(self) -> None:
        """Initialize all components"""
        try:
            logger.info("Initializing all MailHelper components...")

            # Initialize storage first (required by other components)
            self.initialize_storage_manager()

            # Initialize other components
            self.initialize_exchange_connector()
            self.initialize_clustering_engine()
            self.initialize_llm_client()
            self.initialize_mail_service()
            self.initialize_plugin_manager()

            logger.info("All components initialized successfully")

        except Exception as e:
            error_msg = f"Failed to initialize all components: {str(e)}"
            logger.error(error_msg)
            self.status.last_error = error_msg
            raise ConfigurationError(error_msg)

    def get_status(self) -> SystemStatus:
        """Get current system status"""
        # Update status based on component states
        if self.storage_manager is not None:
            self.status.storage_ready = True

        if self.exchange_connector is not None:
            self.status.exchange_connected = True

        if self.llm_client is not None:
            self.status.llm_available = True

        # clusters_loaded should only be True if clusters are actually loaded
        # For now, keep it as False since we don't track cluster loading state
        self.status.clusters_loaded = False

        # If there's an error, set storage_ready to False
        if self.status.last_error:
            self.status.storage_ready = False

        return self.status

    def get_component_status(self) -> Dict[str, Any]:
        """Get detailed status of all components"""
        return {
            "exchange": {
                "connected": self.status.exchange_connected,
                "connector": self.exchange_connector is not None,
            },
            "llm": {
                "available": self.status.llm_available,
                "client": self.llm_client is not None,
            },
            "storage": {
                "ready": self.status.storage_ready,
                "manager": self.storage_manager is not None,
            },
            "clustering": {
                "engine": self.clustering_engine is not None,
                "clusters_loaded": self.status.clusters_loaded,
            },
        }

    def update_config(self, **kwargs) -> None:
        """Update configuration"""
        try:
            logger.info("Updating configuration...")

            # Handle nested configuration updates
            for key, value in kwargs.items():
                if isinstance(value, dict) and hasattr(self.config, key):
                    config_section = getattr(self.config, key)
                    for sub_key, sub_value in value.items():
                        if hasattr(config_section, sub_key):
                            setattr(config_section, sub_key, sub_value)

            # Save configuration
            self.config_manager.save_config(self.config)
            self.config = self.config_manager.get_config()

            # Reinitialize components if needed
            if "storage" in kwargs:
                self._ensure_storage_paths()
                self.initialize_storage_manager()

            logger.info("Configuration updated successfully")

        except Exception as e:
            error_msg = f"Failed to update configuration: {str(e)}"
            logger.error(error_msg)
            self.status.last_error = error_msg
            raise ConfigurationError(error_msg)

    def reset_config(self) -> None:
        """Reset configuration to defaults"""
        self.config_manager.reset_config()
        self.config = self.config_manager.get_config()
        logger.info("Configuration reset to defaults")

    def shutdown(self) -> None:
        """Shutdown the engine and cleanup resources"""
        try:
            logger.info("Shutting down MailHelper engine...")

            # Cleanup exchange connection
            if self.exchange_connector:
                self.exchange_connector.disconnect()

            # Save any pending data
            if self.storage_manager:
                self.storage_manager.save_all({}, {}, {})

            logger.info("MailHelper engine shutdown completed")

        except Exception as e:
            logger.error(f"Error during shutdown: {str(e)}")
            raise MailHelperException(f"Shutdown failed: {str(e)}")

    def __enter__(self):
        """Context manager entry"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.shutdown()


# Global engine instance
_engine: Optional[MailHelperEngine] = None


def get_engine() -> MailHelperEngine:
    """Get global engine instance"""
    global _engine
    if _engine is None:
        _engine = MailHelperEngine()
    return _engine


def initialize_engine(
    config_manager: Optional[ConfigManager] = None,
) -> MailHelperEngine:
    """Initialize and return engine instance"""
    global _engine
    _engine = MailHelperEngine(config_manager)
    _engine.initialize_all()
    return _engine
