"""
Integration tests for MailHelper application
"""

import unittest
import pytest
import tempfile
import shutil
import logging
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock, call

# Logging für Debugging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)
from typing import Dict, Any, List
from datetime import datetime
from src.core.engine import MailHelperEngine, SystemStatus
from src.core.config import Config, ConfigManager
from src.core.mail_service import MailService, MailServiceConfig, MailStats
from src.core.plugin_manager import PluginManager
from src.clustering.engine import ClusteringEngine, ClusterConfig
from src.llm.client import LLMClient, LLMConfig
from src.storage.manager import StorageManager
from src.storage.credentials import CredentialManager
from src.exchange.models import (
    MailItem,
    MailFolder,
    MailSearchCriteria,
    MailSearchResult,
)
from src.exchange.connector import ExchangeConnector, ConnectionConfig


class TestMailHelperEngineIntegration(unittest.TestCase):
    """Integration tests for MailHelperEngine"""

    def setUp(self):
        """Setup test environment"""
        self.temp_dir = Path(tempfile.mkdtemp())
        self.config_manager = ConfigManager(self.temp_dir)
        self.engine = MailHelperEngine(self.config_manager)

    def tearDown(self):
        """Cleanup test environment"""
        if hasattr(self, "engine"):
            self.engine.shutdown()
        shutil.rmtree(self.temp_dir)

    def test_engine_initialization(self):
        """Test complete engine initialization"""
        logger = logging.getLogger(__name__)
        logger.debug("Running test_engine_initialization")

        try:
            # Should not raise any exception
            logger.debug("Calling initialize_all()")
            self.engine.initialize_all()
            logger.debug("initialize_all() completed successfully")

            # Check status
            logger.debug(f"Engine status: {self.engine.get_status()}")

            # Verify all components are initialized
            self.assertIsNotNone(self.engine.storage_manager)
            self.assertIsNotNone(self.engine.exchange_connector)
            self.assertIsNotNone(self.engine.clustering_engine)
            self.assertIsNotNone(self.engine.llm_client)
            logger.debug("All components verified successfully")

        except Exception as e:
            logger.error(f"test_engine_initialization failed: {e}")
            logger.error(f"Error type: {type(e)}")
            raise
        status = self.engine.get_status()
        self.assertTrue(status.storage_ready)
        self.assertFalse(status.exchange_connected)  # Not connected yet
        self.assertFalse(status.llm_available)  # Not initialized yet
        self.assertFalse(status.clusters_loaded)

    def test_engine_with_mock_components(self):
        """Test engine initialization with mocked components"""
        # Mock components
        with (
            patch("src.core.engine.ExchangeConnector") as mock_exchange,
            patch("src.core.engine.ClusteringEngine") as mock_clustering,
            patch("src.core.engine.LLMClient") as mock_llm,
            patch("src.core.engine.StorageManager") as mock_storage,
        ):
            # Setup mocks
            mock_exchange_instance = Mock()
            mock_exchange.return_value = mock_exchange_instance

            mock_clustering_instance = Mock()
            mock_clustering.return_value = mock_clustering_instance

            mock_llm_instance = Mock()
            mock_llm.return_value = mock_llm_instance

            mock_storage_instance = Mock()
            mock_storage.return_value = mock_storage_instance

            # Initialize engine
            self.engine.initialize_all()

            # Verify components were initialized
            mock_storage.assert_called_once()
            mock_exchange.assert_called_once()
            mock_clustering.assert_called_once()
            mock_llm.assert_called_once()

    def test_engine_status_tracking(self):
        """Test engine status tracking"""
        # Initialize with mocked components
        with (
            patch("src.core.engine.ExchangeConnector") as mock_exchange,
            patch("src.core.engine.ClusteringEngine") as mock_clustering,
            patch("src.core.engine.LLMClient") as mock_llm,
            patch("src.core.engine.StorageManager") as mock_storage,
        ):
            # Setup mocks
            mock_exchange_instance = Mock()
            mock_exchange.return_value = mock_exchange_instance

            mock_clustering_instance = Mock()
            mock_clustering.return_value = mock_clustering_instance

            mock_llm_instance = Mock()
            mock_llm.return_value = mock_llm_instance

            mock_storage_instance = Mock()
            mock_storage.return_value = mock_storage_instance

            # Initialize engine
            self.engine.initialize_all()

            # Check component status
            component_status = self.engine.get_component_status()

            self.assertTrue(component_status["storage"]["ready"])
            self.assertIsNotNone(component_status["storage"]["manager"])
            self.assertIsNotNone(component_status["exchange"]["connector"])
            self.assertIsNotNone(component_status["llm"]["client"])
            self.assertIsNotNone(component_status["clustering"]["engine"])

    def test_engine_configuration_update(self):
        """Test engine configuration update"""
        # Update configuration
        self.engine.update_config(
            llm={"provider": "openai", "model": "gpt-4"}, exchange={"timeout": 600}
        )

        # Verify config was updated
        config = self.engine.config
        self.assertEqual(config.llm.provider, "openai")
        self.assertEqual(config.llm.model, "gpt-4")
        self.assertEqual(config.exchange.timeout, 600)

    def test_engine_configuration_reset(self):
        """Test engine configuration reset"""
        # Modify configuration
        self.engine.update_config(llm={"provider": "openai"})

        # Reset configuration
        self.engine.reset_config()

        # Verify config was reset to defaults
        config = self.engine.config
        self.assertEqual(config.llm.provider, "ollama")  # Default value

    def test_engine_context_manager(self):
        """Test engine as context manager"""
        with (
            patch("src.core.engine.ExchangeConnector") as mock_exchange,
            patch("src.core.engine.ClusteringEngine") as mock_clustering,
            patch("src.core.engine.LLMClient") as mock_llm,
            patch("src.core.engine.StorageManager") as mock_storage,
        ):
            # Setup mocks
            mock_exchange_instance = Mock()
            mock_exchange.return_value = mock_exchange_instance

            mock_clustering_instance = Mock()
            mock_clustering.return_value = mock_clustering_instance

            mock_llm_instance = Mock()
            mock_llm.return_value = mock_llm_instance

            mock_storage_instance = Mock()
            mock_storage.return_value = mock_storage_instance

            # Test context manager
            with MailHelperEngine(self.config_manager) as engine:
                engine.initialize_all()
                self.assertIsNotNone(engine)

            # Verify shutdown was called
            mock_storage_instance.save_all.assert_called_once()

    def test_engine_shutdown_exception(self):
        """Test engine shutdown when exception occurs"""
        with (
            patch("src.core.engine.ExchangeConnector") as mock_exchange,
            patch("src.core.engine.ClusteringEngine") as mock_clustering,
            patch("src.core.engine.LLMClient") as mock_llm,
            patch("src.core.engine.StorageManager") as mock_storage,
        ):
            # Setup mocks with exception
            mock_exchange_instance = Mock()
            mock_exchange.return_value = mock_exchange_instance
            mock_exchange_instance.disconnect.side_effect = Exception(
                "Disconnect error"
            )

            mock_clustering_instance = Mock()
            mock_clustering.return_value = mock_clustering_instance

            mock_llm_instance = Mock()
            mock_llm.return_value = mock_llm_instance

            mock_storage_instance = Mock()
            mock_storage.return_value = mock_storage_instance

            # Initialize engine
            self.engine.initialize_all()

            # Shutdown should not raise exception despite error
            # (should log error and continue)
            try:
                self.engine.shutdown()
            except Exception:
                pytest.fail("Shutdown should not raise exception")


class TestMailServiceIntegration(unittest.TestCase):
    """Integration tests for MailService"""

    def setup_method(self):
        """Setup test environment"""
        self.temp_dir = Path(tempfile.mkdtemp())
        self.credential_manager = CredentialManager(self.temp_dir)
        self.config = MailServiceConfig(
            email="test@example.com",
            password="test_password",
            autodiscover=True,
            access_type="delegate",
        )
        self.mail_service = MailService(self.config, self.credential_manager)

    def teardown_method(self):
        """Cleanup test environment"""
        if hasattr(self, "mail_service"):
            self.mail_service.disconnect()
        shutil.rmtree(self.temp_dir)

    def test_mail_service_connection(self):
        """Test mail service connection with mocked connector"""
        with patch("src.core.mail_service.ExchangeConnector") as mock_connector:
            # Setup mock connector
            mock_connector_instance = Mock()
            mock_connector.return_value = mock_connector_instance
            mock_connector_instance.connect.return_value = None
            mock_connector_instance.get_connection_info.return_value = {
                "email": "test@example.com",
                "status": "connected",
            }

            # Connect
            self.mail_service.connect()

            # Verify connection
            self.assertEqual(self.mail_service.status.value, "connected")
            mock_connector_instance.connect.assert_called_once()

    def test_mail_service_with_credential_manager(self):
        """Test mail service with credential manager"""
        # Store credentials
        self.credential_manager.save_credential(
            "test@example.com", "stored_password", "example.com"
        )

        # Create config without password
        config = MailServiceConfig(
            email="test@example.com",
            password="",  # Empty password
            autodiscover=True,
            access_type="delegate",
        )

        mail_service = MailService(config, self.credential_manager)

        with patch("src.core.mail_service.ExchangeConnector") as mock_connector:
            # Setup mock connector
            mock_connector_instance = Mock()
            mock_connector.return_value = mock_connector_instance
            mock_connector_instance.connect.return_value = None

            # Connect should use stored credentials
            mail_service.connect()

            # Verify password was updated from credential manager
            self.assertEqual(mail_service.config.password, "stored_password")

    def test_mail_service_mail_operations(self):
        """Test mail service mail operations"""
        with patch("src.core.mail_service.ExchangeConnector") as mock_connector:
            # Setup mock connector
            mock_connector_instance = Mock()
            mock_connector.return_value = mock_connector_instance

            # Mock folders
            mock_inbox = Mock()
            mock_inbox.folder_id = "inbox_id"
            mock_inbox.total_count = 100
            mock_inbox.unread_count = 25

            mock_connector_instance.get_folders.return_value = [mock_inbox]
            mock_connector_instance.get_inbox.return_value = mock_inbox

            # Mock mails
            mock_mails = [
                Mock(
                    subject="Test Mail 1",
                    sender=Mock(email="sender1@example.com"),
                    datetime_sent=datetime(2023, 1, 1, 9, 0, 0),
                    datetime_received=datetime(2023, 1, 1, 10, 0, 0),
                    status=Mock(value="unread"),
                ),
                Mock(
                    subject="Test Mail 2",
                    sender=Mock(email="sender2@example.com"),
                    datetime_sent=datetime(2023, 1, 1, 10, 0, 0),
                    datetime_received=datetime(2023, 1, 1, 11, 0, 0),
                    status=Mock(value="read"),
                ),
            ]

            mock_result = Mock()
            mock_result.mails = mock_mails
            mock_result.total_count = 2
            mock_connector_instance.get_mails.return_value = mock_result

            # Connect
            self.mail_service.connect()

            # Test mail operations
            folders = self.mail_service.get_folders()
            self.assertEqual(len(folders), 1)
            self.assertEqual(folders[0].folder_id, "inbox_id")

            inbox = self.mail_service.get_inbox()
            self.assertEqual(inbox.folder_id, "inbox_id")

            mails = self.mail_service.get_mails(inbox)
            self.assertEqual(len(mails.mails), 2)
            self.assertEqual(mails.mails[0].subject, "Test Mail 1")

    def test_mail_service_caching(self):
        """Test mail service caching functionality"""
        with patch("src.core.mail_service.ExchangeConnector") as mock_connector:
            # Setup mock connector
            mock_connector_instance = Mock()
            mock_connector.return_value = mock_connector_instance

            # Mock data
            mock_inbox = Mock()
            mock_inbox.folder_id = "inbox_id"
            mock_connector_instance.get_inbox.return_value = mock_inbox

            mock_result = Mock()
            mock_result.mails = []
            mock_result.total_count = 0
            mock_connector_instance.get_mails.return_value = mock_result

            # Connect
            self.mail_service.connect()

            # Enable caching
            self.mail_service.config.cache_enabled = True
            self.mail_service.config.cache_ttl = 3600

            # First call should hit connector
            self.mail_service.get_mails(mock_inbox)
            self.assertEqual(mock_connector_instance.get_mails.call_count, 1)

            # Second call should use cache
            self.mail_service.get_mails(mock_inbox)
            self.assertEqual(
                mock_connector_instance.get_mails.call_count, 1
            )  # Still 1, used cache

            # Clear cache and verify
            self.mail_service.clear_cache()
            self.mail_service.get_mails(mock_inbox)
            self.assertEqual(
                mock_connector_instance.get_mails.call_count, 2
            )  # Now 2, cache cleared

    def test_mail_service_statistics(self):
        """Test mail service statistics calculation"""
        with patch("src.core.mail_service.ExchangeConnector") as mock_connector:
            # Setup mock connector
            mock_connector_instance = Mock()
            mock_connector.return_value = mock_connector_instance

            # Mock inbox
            mock_inbox = Mock()
            mock_inbox.folder_id = "inbox_id"
            mock_inbox.total_count = 100
            mock_inbox.unread_count = 25
            mock_connector_instance.get_inbox.return_value = mock_inbox

            # Mock recent mails
            mock_mails = [
                Mock(
                    subject="Mail 1",
                    body="Content 1",
                    datetime_sent=datetime(2023, 1, 1, 9, 0, 0),
                    datetime_received=datetime(2023, 1, 1, 10, 0, 0),
                    has_attachments=Mock(return_value=True),
                ),
                Mock(
                    subject="Mail 2",
                    body="Content 2",
                    datetime_sent=datetime(2023, 1, 2, 9, 0, 0),
                    datetime_received=datetime(2023, 1, 2, 10, 0, 0),
                    has_attachments=Mock(return_value=False),
                ),
            ]
            mock_connector_instance.get_recent_mails.return_value = mock_mails

            # Connect
            self.mail_service.connect()

            # Get statistics
            stats = self.mail_service.get_mail_stats()

            self.assertEqual(stats.total_mails, 100)
            self.assertEqual(stats.unread_mails, 25)
            self.assertEqual(stats.mails_with_attachments, 1)
            self.assertGreater(stats.average_mails_per_day, 0)
            self.assertIn("start", stats.date_range)
            self.assertIn("end", stats.date_range)


class TestClusteringEngineIntegration:
    """Integration tests for ClusteringEngine"""

    def setup_method(self):
        """Setup test environment"""
        self.temp_dir = Path(tempfile.mkdtemp())
        self.config = ClusterConfig(
            subject_weight=0.3, body_weight=0.7, min_cluster_size=2, max_features=1000
        )
        self.clustering_engine = ClusteringEngine(self.config)

    def teardown_method(self):
        """Cleanup test environment"""
        shutil.rmtree(self.temp_dir)

    def test_clustering_engine_with_mails(self):
        """Test clustering engine with mail data"""
        # Create test mails
        test_mails = [
            Mock(
                subject="Angebot für Dienstleistungen",
                body="Hier ist das Angebot für die angefragten Dienstleistungen.",
                datetime_sent=datetime(2023, 1, 1, 9, 0, 0),
                datetime_received=datetime(2023, 1, 1, 10, 0, 0),
            ),
            Mock(
                subject="Angebot für Beratung",
                body="Wir bieten professionelle Beratungsdienstleistungen an.",
                datetime_sent=datetime(2023, 1, 2, 9, 0, 0),
                datetime_received=datetime(2023, 1, 2, 10, 0, 0),
            ),
            Mock(
                subject="Rechnung Januar 2023",
                body="Die Rechnung für Januar 2023 ist beigefügt.",
                datetime_sent=datetime(2023, 1, 3, 9, 0, 0),
                datetime_received=datetime(2023, 1, 3, 10, 0, 0),
            ),
            Mock(
                subject="Rechnung Februar 2023",
                body="Bitte bezahlen Sie die Rechnung für Februar.",
                datetime_sent=datetime(2023, 1, 4, 9, 0, 0),
                datetime_received=datetime(2023, 1, 4, 10, 0, 0),
            ),
        ]

        # Cluster mails
        clusters = self.clustering_engine.cluster_mails(test_mails)

        # Verify clustering results
        self.assertGreater(len(clusters), 0)
        self.assertLessEqual(len(clusters), len(test_mails))

        # Check cluster structure
        for cluster_id, cluster in clusters.items():
            self.assertTrue(hasattr(cluster, "size"))
            self.assertTrue(hasattr(cluster, "keywords"))
            self.assertTrue(hasattr(cluster, "avg_similarity"))
            self.assertGreater(cluster.size, 0)

    def test_clustering_engine_save_load(self):
        """Test clustering engine save and load functionality"""
        # Create test mails and cluster
        test_mails = [
            Mock(
                subject="Test Mail 1",
                body="Test content 1",
                datetime_sent=datetime(2023, 1, 1, 9, 0, 0),
                datetime_received=datetime(2023, 1, 1, 10, 0, 0),
            ),
            Mock(
                subject="Test Mail 2",
                body="Test content 2",
                datetime_sent=datetime(2023, 1, 2, 9, 0, 0),
                datetime_received=datetime(2023, 1, 2, 10, 0, 0),
            ),
        ]

        clusters = self.clustering_engine.cluster_mails(test_mails)

        # Save model
        model_path = self.temp_dir / "test_model.pkl"
        self.clustering_engine.save_model(model_path)

        # Verify file exists
        self.assertTrue(model_path.exists())

        # Create new engine and load model
        new_engine = ClusteringEngine(self.config)
        new_engine.load_model(model_path)

        # Verify model was loaded
        self.assertGreater(len(new_engine.clusters), 0)

    def test_clustering_engine_export(self):
        """Test clustering engine export functionality"""
        # Create test mails and cluster
        test_mails = [
            Mock(
                subject="Test Mail 1",
                body="Test content 1",
                datetime_sent=datetime(2023, 1, 1, 9, 0, 0),
                datetime_received=datetime(2023, 1, 1, 10, 0, 0),
            ),
            Mock(
                subject="Test Mail 2",
                body="Test content 2",
                datetime_sent=datetime(2023, 1, 2, 9, 0, 0),
                datetime_received=datetime(2023, 1, 2, 10, 0, 0),
            ),
        ]

        clusters = self.clustering_engine.cluster_mails(test_mails)

        # Export cluster data
        export_path = self.temp_dir / "export.json"
        self.clustering_engine.export_cluster_data(export_path)

        # Verify file exists
        self.assertTrue(export_path.exists())

        # Verify export content
        import json

        with open(export_path, "r", encoding="utf-8") as f:
            export_data = json.load(f)

        self.assertIn("exported_at", export_data)
        self.assertIn("config", export_data)
        self.assertIn("clusters", export_data)
        self.assertIn("statistics", export_data)

    def test_clustering_engine_optimization(self):
        """Test clustering engine cluster count optimization"""
        # Create test mails
        test_mails = [
            Mock(
                subject=f"Test Mail {i}",
                body=f"Test content {i}",
                datetime_sent=datetime(2023, 1, i, 9, 0, 0),
                datetime_received=datetime(2023, 1, i, 10, 0, 0),
            )
            for i in range(20)  # 20 mails for optimization
        ]

        # Optimize cluster count
        optimal_clusters = self.clustering_engine.optimize_cluster_count(test_mails)

        # Verify optimization result
        self.assertGreater(optimal_clusters, 0)
        self.assertLessEqual(optimal_clusters, len(test_mails))


class TestPluginManagerIntegration:
    """Integration tests for PluginManager"""

    def setup_method(self):
        """Setup test environment"""
        self.temp_dir = Path(tempfile.mkdtemp())
        self.plugin_manager = PluginManager(self.temp_dir)

    def teardown_method(self):
        """Cleanup test environment"""
        shutil.rmtree(self.temp_dir)

    def test_plugin_manager_with_plugins(self):
        """Test plugin manager with actual plugin files"""
        # Create plugin files
        plugin1_file = self.temp_dir / "test_plugin1.py"
        plugin1_file.write_text("""
from src.core.plugin_manager import BasePlugin, PluginInfo

class TestPlugin1(BasePlugin):
    def initialize(self) -> bool:
        return True
    
    def execute(self, *args, **kwargs):
        return {"plugin": "test_plugin1", "result": "success"}
    
    def get_info(self) -> PluginInfo:
        return PluginInfo(
            name="TestPlugin1",
            version="1.0.0",
            description="Test plugin 1",
            author="Test Author"
        )
""")

        plugin2_file = self.temp_dir / "test_plugin2.py"
        plugin2_file.write_text("""
from src.core.plugin_manager import BasePlugin, PluginInfo

class TestPlugin2(BasePlugin):
    def initialize(self) -> bool:
        return True
    
    def execute(self, *args, **kwargs):
        return {"plugin": "test_plugin2", "result": "success"}
    
    def get_info(self) -> PluginInfo:
        return PluginInfo(
            name="TestPlugin2",
            version="1.0.0",
            description="Test plugin 2",
            author="Test Author"
        )
""")

        # Reload plugins
        self.plugin_manager._load_plugins()

        # Verify plugins were loaded
        self.assertEqual(len(self.plugin_manager.plugins), 2)
        self.assertIn("TestPlugin1", self.plugin_manager.plugins)
        self.assertIn("TestPlugin2", self.plugin_manager.plugins)

        # Test plugin execution
        result1 = self.plugin_manager.plugins["TestPlugin1"].execute()
        self.assertEqual(result1, {"plugin": "test_plugin1", "result": "success"})

        result2 = self.plugin_manager.plugins["TestPlugin2"].execute()
        self.assertEqual(result2, {"plugin": "test_plugin2", "result": "success"})

    def test_plugin_manager_with_hooks(self):
        """Test plugin manager with hooks"""
        # Create plugin with hooks
        plugin_file = self.temp_dir / "hook_plugin.py"
        plugin_file.write_text("""
from src.core.plugin_manager import BasePlugin, PluginInfo

class HookPlugin(BasePlugin):
    def initialize(self) -> bool:
        return True
    
    def execute(self, *args, **kwargs):
        return {"hook_plugin": "executed"}
    
    def get_info(self) -> PluginInfo:
        return PluginInfo(
            name="HookPlugin",
            version="1.0.0",
            description="Hook plugin",
            author="Test Author"
        )
""")

        # Load plugin
        self.plugin_manager._load_plugins()

        # Register hooks
        def hook_callback(*args, **kwargs):
            return {"hook": "callback_result"}

        self.plugin_manager.register_hook("test_hook", hook_callback)

        # Execute hook
        results = self.plugin_manager.execute_hook("test_hook", "arg1", kwarg1="value1")

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0], {"hook": "callback_result"})

    def test_plugin_manager_lifecycle(self):
        """Test plugin manager lifecycle"""
        # Create plugin
        plugin_file = self.temp_dir / "lifecycle_plugin.py"
        plugin_file.write_text("""
from src.core.plugin_manager import BasePlugin, PluginInfo

class LifecyclePlugin(BasePlugin):
    def __init__(self, config=None):
        super().__init__(config)
        self.initialized = False
        self.cleaned_up = False
    
    def initialize(self) -> bool:
        self.initialized = True
        return True
    
    def execute(self, *args, **kwargs):
        return {"lifecycle": "executed"}
    
    def cleanup(self) -> None:
        self.cleaned_up = True
    
    def get_info(self) -> PluginInfo:
        return PluginInfo(
            name="LifecyclePlugin",
            version="1.0.0",
            description="Lifecycle plugin",
            author="Test Author"
        )
""")

        # Load plugin
        self.plugin_manager._load_plugins()

        # Test plugin state
        plugin = self.plugin_manager.plugins["LifecyclePlugin"]
        self.assertTrue(plugin.initialized)
        self.assertFalse(plugin.cleaned_up)

        # Disable plugin
        result = self.plugin_manager.disable_plugin("LifecyclePlugin")
        self.assertTrue(result)
        self.assertFalse(plugin.enabled)
        self.assertTrue(plugin.cleaned_up)

        # Re-enable plugin
        result = self.plugin_manager.enable_plugin("LifecyclePlugin")
        self.assertTrue(result)
        self.assertTrue(plugin.enabled)

        # Reload plugin
        result = self.plugin_manager.reload_plugin("LifecyclePlugin")
        self.assertTrue(result)
        self.assertTrue(plugin.initialized)  # Should be re-initialized


class TestFullIntegration:
    """Full integration tests for the complete system"""

    def setup_method(self):
        """Setup test environment"""
        self.temp_dir = Path(tempfile.mkdtemp())
        self.config_manager = ConfigManager(self.temp_dir)

    def teardown_method(self):
        """Cleanup test environment"""
        shutil.rmtree(self.temp_dir)

    def test_complete_mail_processing_workflow(self):
        """Test complete mail processing workflow"""
        # Create engine
        engine = MailHelperEngine(self.config_manager)

        try:
            # Mock all components
            with (
                patch("src.core.engine.ExchangeConnector") as mock_exchange,
                patch("src.core.engine.ClusteringEngine") as mock_clustering,
                patch("src.core.engine.LLMClient") as mock_llm,
                patch("src.core.engine.StorageManager") as mock_storage,
            ):
                # Setup mocks
                mock_exchange_instance = Mock()
                mock_exchange.return_value = mock_exchange_instance

                mock_clustering_instance = Mock()
                mock_clustering.return_value = mock_clustering_instance

                mock_llm_instance = Mock()
                mock_llm.return_value = mock_llm_instance

                mock_storage_instance = Mock()
                mock_storage.return_value = mock_storage_instance

                # Initialize engine
                engine.initialize_all()

                # Create test mails
                test_mails = [
                    Mock(
                        subject="Angebot für Dienstleistungen",
                        body="Hier ist das Angebot für die angefragten Dienstleistungen.",
                        datetime_sent=datetime(2023, 1, 1, 9, 0, 0),
                        datetime_received=datetime(2023, 1, 1, 10, 0, 0),
                        status=Mock(value="unread"),
                    ),
                    Mock(
                        subject="Rechnung Januar 2023",
                        body="Die Rechnung für Januar 2023 ist beigefügt.",
                        datetime_sent=datetime(2023, 1, 2, 9, 0, 0),
                        datetime_received=datetime(2023, 1, 2, 10, 0, 0),
                        status=Mock(value="unread"),
                    ),
                ]

                # Mock mail service
                mock_storage_instance.mail_service = Mock()
                mock_storage_instance.mail_service.get_unread_mails.return_value = (
                    test_mails
                )

                # Mock clustering
                mock_clusters = {
                    "cluster_1": Mock(
                        size=2,
                        keywords=["angebot", "dienstleistung", "rechnung"],
                        avg_similarity=0.8,
                    )
                }
                mock_clustering_instance.cluster_mails.return_value = mock_clusters

                # Mock LLM analysis
                mock_llm_instance.analyze_text.return_value = {
                    "sentiment": "neutral",
                    "urgency": "medium",
                    "category": "business",
                }

                # Simulate complete workflow
                # 1. Get unread mails
                unread_mails = engine.storage_manager.mail_service.get_unread_mails(
                    limit=10
                )
                assert len(unread_mails) == 2

                # 2. Cluster mails
                clusters = engine.clustering_engine.cluster_mails(unread_mails)
                assert len(clusters) == 1

                # 3. Analyze mails with LLM
                for mail in unread_mails:
                    analysis = engine.llm_client.analyze_text(mail.body, "sentiment")
                    assert "sentiment" in analysis

                # 4. Get system status
                status = engine.get_status()
                assert status.storage_ready is True
                assert status.exchange_connected is True
                assert status.llm_available is True

                # 5. Get component status
                component_status = engine.get_component_status()
                assert component_status["storage"]["ready"] is True
                assert component_status["exchange"]["connected"] is True
                assert component_status["llm"]["available"] is True
                assert component_status["clustering"]["engine"] is not None

        finally:
            engine.shutdown()

    def test_plugin_integration_with_mail_processing(self):
        """Test plugin integration with mail processing"""
        # Create engine
        engine = MailHelperEngine(self.config_manager)

        try:
            # Mock components
            with (
                patch("src.core.engine.ExchangeConnector") as mock_exchange,
                patch("src.core.engine.ClusteringEngine") as mock_clustering,
                patch("src.core.engine.LLMClient") as mock_llm,
                patch("src.core.engine.StorageManager") as mock_storage,
            ):
                # Setup mocks
                mock_exchange_instance = Mock()
                mock_exchange.return_value = mock_exchange_instance

                mock_clustering_instance = Mock()
                mock_clustering.return_value = mock_clustering_instance

                mock_llm_instance = Mock()
                mock_llm.return_value = mock_llm_instance

                mock_storage_instance = Mock()
                mock_storage.return_value = mock_storage_instance

                # Initialize engine
                engine.initialize_all()

                # Create plugin directory and plugin
                plugin_dir = self.temp_dir / "plugins"
                plugin_dir.mkdir()

                plugin_file = plugin_dir / "mail_analyzer.py"
                plugin_file.write_text("""
from src.core.plugin_manager import BasePlugin, PluginInfo

class MailAnalyzerPlugin(BasePlugin):
    def initialize(self) -> bool:
        return True
    
    def execute(self, *args, **kwargs):
        return {"plugin": "mail_analyzer", "analyzed": True}
    
    def get_info(self) -> PluginInfo:
        return PluginInfo(
            name="MailAnalyzer",
            version="1.0.0",
            description="Mail analyzer plugin",
            author="Test Author"
        )
""")

                # Initialize plugin manager
                engine.plugin_manager = PluginManager(plugin_dir)

                # Create test mail
                test_mail = {
                    "subject": "Test Angebot",
                    "body": "Hier ist das Angebot für Sie.",
                    "sender": "sender@example.com",
                }

                # Execute plugin on mail
                plugin = engine.plugin_manager.get_plugin("MailAnalyzer")
                result = plugin.execute(test_mail)

                assert result == {"plugin": "mail_analyzer", "analyzed": True}

                # Test plugin hooks
                def new_mail_hook(mail_data):
                    mail_data["hook_processed"] = True
                    return mail_data

                engine.plugin_manager.register_hook("new_mail", new_mail_hook)

                hook_results = engine.plugin_manager.execute_hook("new_mail", test_mail)
                assert len(hook_results) == 1
                assert hook_results[0]["hook_processed"] is True

        finally:
            engine.shutdown()

    def test_error_handling_integration(self):
        """Test error handling across the system"""
        # Create engine
        engine = MailHelperEngine(self.config_manager)

        try:
            # Mock components with exceptions
            with (
                patch("src.core.engine.ExchangeConnector") as mock_exchange,
                patch("src.core.engine.ClusteringEngine") as mock_clustering,
                patch("src.core.engine.LLMClient") as mock_llm,
                patch("src.core.engine.StorageManager") as mock_storage,
            ):
                # Setup mocks with exceptions
                mock_exchange_instance = Mock()
                mock_exchange.return_value = mock_exchange_instance
                mock_exchange_instance.connect.side_effect = Exception(
                    "Connection failed"
                )

                mock_clustering_instance = Mock()
                mock_clustering.return_value = mock_clustering_instance

                mock_llm_instance = Mock()
                mock_llm.return_value = mock_llm_instance

                mock_storage_instance = Mock()
                mock_storage.return_value = mock_storage_instance

                # Initialize engine should handle exchange connection failure
                engine.initialize_all()

                # Check that engine still initialized despite error
                status = engine.get_status()
                assert status.storage_ready is True
                assert status.exchange_connected is False  # Failed to connect
                assert status.last_error is not None  # Error should be recorded

                # Test component status with failed component
                component_status = engine.get_component_status()
                assert component_status["exchange"]["connected"] is False
                assert component_status["exchange"]["connector"] is not None

                # Test configuration update with invalid values
                engine.update_config(
                    llm={"temperature": 5.0}  # Invalid temperature
                )

                # Should not raise exception, should handle gracefully
                config = engine.config
                assert config.llm.temperature == 0.7  # Should remain default

        finally:
            engine.shutdown()

    def test_performance_integration(self):
        """Test performance across the system"""
        import time

        # Create engine
        engine = MailHelperEngine(self.config_manager)

        try:
            # Mock components
            with (
                patch("src.core.engine.ExchangeConnector") as mock_exchange,
                patch("src.core.engine.ClusteringEngine") as mock_clustering,
                patch("src.core.engine.LLMClient") as mock_llm,
                patch("src.core.engine.StorageManager") as mock_storage,
            ):
                # Setup mocks
                mock_exchange_instance = Mock()
                mock_exchange.return_value = mock_exchange_instance

                mock_clustering_instance = Mock()
                mock_clustering.return_value = mock_clustering_instance

                mock_llm_instance = Mock()
                mock_llm.return_value = mock_llm_instance

                mock_storage_instance = Mock()
                mock_storage.return_value = mock_storage_instance

                # Initialize engine
                start_time = time.time()
                engine.initialize_all()
                init_time = time.time() - start_time

                # Verify initialization is fast enough
                self.assertLess(
                    init_time, 5.0
                )  # Should initialize in less than 5 seconds

                # Create large number of test mails
                test_mails = [
                    Mock(
                        subject=f"Test Mail {i}",
                        body=f"Test content {i} " * 10,  # Longer content
                        datetime_sent=datetime(2023, 1, i, 9, 0, 0),
                        datetime_received=datetime(2023, 1, i, 10, 0, 0),
                    )
                    for i in range(100)  # 100 mails
                ]

                # Mock mail service
                mock_storage_instance.mail_service = Mock()
                mock_storage_instance.mail_service.get_unread_mails.return_value = (
                    test_mails
                )

                # Test clustering performance
                start_time = time.time()
                clusters = engine.clustering_engine.cluster_mails(test_mails)
                clustering_time = time.time() - start_time

                # Verify clustering is fast enough
                self.assertLess(
                    clustering_time, 30.0
                )  # Should cluster 100 mails in less than 30 seconds

                # Test LLM analysis performance
                start_time = time.time()
                for mail in test_mails[:10]:  # Analyze first 10 mails
                    engine.llm_client.analyze_text(mail.body, "sentiment")
                analysis_time = time.time() - start_time

                # Verify analysis is fast enough
                self.assertLess(
                    analysis_time, 10.0
                )  # Should analyze 10 mails in less than 10 seconds

                # Test plugin performance
                plugin_dir = self.temp_dir / "plugins"
                plugin_dir.mkdir()

                plugin_file = plugin_dir / "performance_plugin.py"
                plugin_file.write_text("""
from src.core.plugin_manager import BasePlugin, PluginInfo

class PerformancePlugin(BasePlugin):
    def initialize(self) -> bool:
        return True
    
    def execute(self, *args, **kwargs):
        # Simulate some processing time
        import time
        time.sleep(0.01)  # 10ms processing time
        return {"plugin": "performance", "processed": True}
    
    def get_info(self) -> PluginInfo:
        return PluginInfo(
            name="PerformancePlugin",
            version="1.0.0",
            description="Performance test plugin",
            author="Test Author"
        )
""")

                # Initialize plugin manager
                engine.plugin_manager = PluginManager(plugin_dir)

                # Test plugin execution performance
                start_time = time.time()
                for i in range(50):  # Execute plugin 50 times
                    plugin = engine.plugin_manager.get_plugin("PerformancePlugin")
                    plugin.execute()
                plugin_time = time.time() - start_time

                # Verify plugin execution is fast enough
                self.assertLess(
                    plugin_time, 5.0
                )  # Should execute 50 times in less than 5 seconds

        finally:
            engine.shutdown()
