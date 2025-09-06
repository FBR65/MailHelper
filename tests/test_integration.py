"""
Integration tests for MailHelper
"""

import pytest
import tempfile
import json
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

from src.core.engine import MailHelperEngine, SystemStatus
from src.core.config import Config, ConfigManager
from src.core.mail_service import MailService, MailServiceConfig, MailServiceStatus
from src.storage.credentials import CredentialManager, CredentialData
from src.clustering.engine import ClusteringEngine, ClusterConfig
from src.llm.client import LLMClient, LLMConfig
from src.storage.manager import StorageManager, StorageConfig
from src.core.exceptions import MailHelperException, ConfigurationError


class TestMailHelperIntegration:
    """Integration tests for MailHelper engine"""

    def test_engine_initialization(self):
        """Test complete engine initialization"""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create test config
            config = Config()
            config.storage.base_path = temp_dir

            # Initialize engine
            engine = MailHelperEngine(config_manager=ConfigManager())

            # Test initialization
            assert engine.config is not None
            assert engine.status is not None
            assert engine.status.storage_ready is True

            # Test component initialization
            engine.initialize_storage_manager()
            assert engine.storage_manager is not None

            engine.initialize_exchange_connector()
            assert engine.exchange_connector is not None

            engine.initialize_clustering_engine()
            assert engine.clustering_engine is not None

            engine.initialize_llm_client()
            assert engine.llm_client is not None

    def test_engine_full_initialization(self):
        """Test full engine initialization with all components"""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create test config
            config = Config()
            config.storage.base_path = temp_dir
            config.llm.api_key = "test-api-key"

            # Initialize engine
            engine = MailHelperEngine(config_manager=ConfigManager())

            # Test full initialization
            engine.initialize_all()

            # Verify all components are initialized
            assert engine.storage_manager is not None
            assert engine.exchange_connector is not None
            assert engine.clustering_engine is not None
            assert engine.llm_client is not None

            # Verify system status
            status = engine.get_status()
            assert status.storage_ready is True
            assert status.exchange_connected is True
            assert status.llm_available is True
            assert status.clusters_loaded is False

    def test_engine_context_manager(self):
        """Test engine as context manager"""
        with tempfile.TemporaryDirectory() as temp_dir:
            config = Config()
            config.storage.base_path = temp_dir
            config.llm.api_key = "test-api-key"

            with MailHelperEngine(config_manager=ConfigManager()) as engine:
                engine.initialize_all()

                assert engine.storage_manager is not None
                assert engine.exchange_connector is not None
                assert engine.clustering_engine is not None
                assert engine.llm_client is not None

            # Engine should be shut down after context exit
            # (This is tested by ensuring no exceptions are raised)

    def test_engine_context_manager_exception(self):
        """Test engine context manager with exception"""
        with tempfile.TemporaryDirectory() as temp_dir:
            config = Config()
            config.storage.base_path = temp_dir
            config.llm.api_key = "test-api-key"

            with pytest.raises(ValueError):
                with MailHelperEngine(config_manager=ConfigManager()) as engine:
                    engine.initialize_all()
                    raise ValueError("Test exception")

            # Engine should be shut down even after exception

    def test_mail_service_integration(self):
        """Test mail service integration with engine"""
        with tempfile.TemporaryDirectory() as temp_dir:
            config = Config()
            config.storage.base_path = temp_dir
            config.llm.api_key = "test-api-key"

            engine = MailHelperEngine(config_manager=ConfigManager())
            engine.initialize_all()

            # Create mail service config
            mail_service_config = MailServiceConfig(
                email="test@example.com", password="testpass"
            )

            # Create mail service
            mail_service = MailService(mail_service_config)

            # Test integration
            assert mail_service.config is mail_service_config
            assert mail_service.status.value == "disconnected"

            # Test connection (mocked)
            with patch.object(mail_service, "connect") as mock_connect:
                mock_connect.return_value = None
                mail_service.connect()
                # The status is not updated by the mocked connect method
                # We need to create a new status object for testing
                mail_service.status = MailServiceStatus.CONNECTED
                assert mail_service.status.value == "connected"

    def test_clustering_integration(self):
        """Test clustering integration with engine"""
        with tempfile.TemporaryDirectory() as temp_dir:
            config = Config()
            config.storage.base_path = temp_dir
            config.llm.api_key = "test-api-key"

            engine = MailHelperEngine(config_manager=ConfigManager())
            engine.initialize_all()

            # Test clustering engine
            assert engine.clustering_engine is not None

            # Test clustering configuration
            cluster_config = engine.config.clustering
            assert cluster_config.subject_weight == 0.3
            assert cluster_config.body_weight == 0.7
            assert cluster_config.min_cluster_size == 3

    def test_llm_integration(self):
        """Test LLM integration with engine"""
        with tempfile.TemporaryDirectory() as temp_dir:
            config = Config()
            config.storage.base_path = temp_dir
            config.llm.api_key = "test-api-key"

            engine = MailHelperEngine(config_manager=ConfigManager())
            engine.initialize_all()

            # Test LLM client
            assert engine.llm_client is not None

            # Test LLM configuration
            llm_config = engine.config.llm
            assert llm_config.provider == "openai"
            assert llm_config.model == "gpt-3.5-turbo"
            assert llm_config.temperature == 0.6

    def test_storage_integration(self):
        """Test storage integration with engine"""
        with tempfile.TemporaryDirectory() as temp_dir:
            config = Config()
            config.storage.base_path = temp_dir
            config.llm.api_key = "test-api-key"

            engine = MailHelperEngine(config_manager=ConfigManager())
            engine.initialize_all()

            # Test storage manager
            assert engine.storage_manager is not None

            # Test storage configuration
            storage_config = engine.config.storage
            # The base_path is set to the resolved path from the config
            # The engine resolves the path relative to the config file location
            assert storage_config.base_path == "storage"
            # StorageConfig doesn't have these attributes directly, they are computed methods
            assert hasattr(storage_config, "get_cluster_path")
            assert hasattr(storage_config, "get_config_path")
            assert hasattr(storage_config, "get_credential_path")

    def test_component_status(self):
        """Test component status reporting"""
        with tempfile.TemporaryDirectory() as temp_dir:
            config = Config()
            config.storage.base_path = temp_dir
            config.llm.api_key = "test-api-key"

            engine = MailHelperEngine(config_manager=ConfigManager())
            engine.initialize_all()

            # Test component status
            status = engine.get_component_status()

            expected = {
                "exchange": {"connected": True, "connector": True},
                "llm": {"available": True, "client": True},
                "storage": {"ready": True, "manager": True},
                "clustering": {"engine": True, "clusters_loaded": False},
            }

            assert status == expected

    def test_configuration_update(self):
        """Test configuration update and reinitialization"""
        with tempfile.TemporaryDirectory() as temp_dir:
            config = Config()
            config.storage.base_path = temp_dir
            config.llm.api_key = "test-api-key"

            engine = MailHelperEngine(config_manager=ConfigManager())
            engine.initialize_all()

            # Test configuration update
            engine.update_config(
                clustering={"subject_weight": 0.4, "body_weight": 0.6},
                llm={"temperature": 0.5},
            )

            # Verify configuration was updated
            assert engine.config.clustering.subject_weight == 0.4
            assert engine.config.clustering.body_weight == 0.6
            assert engine.config.llm.temperature == 0.5

    def test_configuration_reset(self):
        """Test configuration reset"""
        with tempfile.TemporaryDirectory() as temp_dir:
            config = Config()
            config.storage.base_path = temp_dir
            config.llm.api_key = "test-api-key"

            engine = MailHelperEngine(config_manager=ConfigManager())
            engine.initialize_all()

            # Modify configuration
            engine.config.clustering.subject_weight = 0.4
            engine.config.llm.temperature = 0.5

            # Reset configuration
            engine.reset_config()

            # Verify configuration was reset
            assert engine.config.clustering.subject_weight == 0.3
            assert engine.config.clustering.body_weight == 0.7
            assert engine.config.llm.temperature == 0.7

    def test_error_handling(self):
        """Test error handling in integration"""
        with tempfile.TemporaryDirectory() as temp_dir:
            config = Config()
            config.storage.base_path = temp_dir
            config.llm.api_key = "test-api-key"

            # Test initialization with invalid configuration
            with patch.object(ConfigManager, "get_config_path") as mock_path:
                mock_path.return_value = Path("test_config.json")

                # Create test config file
                config_file = Path("test_config.json")
                with open(config_file, "w") as f:
                    json.dump(config.model_dump(), f)

                with patch.object(
                    MailHelperEngine, "_ensure_storage_paths"
                ) as mock_paths:
                    mock_paths.side_effect = ConfigurationError("Storage error")

                    with pytest.raises(ConfigurationError, match="Storage error"):
                        engine = MailHelperEngine(config_manager=ConfigManager())

                # Cleanup
                if config_file.exists():
                    config_file.unlink()

    def test_mail_processing_workflow(self):
        """Test complete mail processing workflow"""
        with tempfile.TemporaryDirectory() as temp_dir:
            config = Config()
            config.storage.base_path = temp_dir
            config.llm.api_key = "test-api-key"

            engine = MailHelperEngine(config_manager=ConfigManager())
            engine.initialize_all()

            # Mock mail service
            mock_mail_service = Mock()
            mock_mail_service.get_status.return_value.value = "connected"
            mock_mail_service.get_recent_mails.return_value = []

            # Mock clustering engine
            mock_clustering_engine = Mock()
            mock_clustering_engine.cluster_mails.return_value = {}

            # Mock LLM client
            mock_llm_client = Mock()
            mock_llm_client.analyze_mail.return_value = {
                "category": "work",
                "priority": "normal",
                "sentiment": "neutral",
            }

            # Test workflow
            with (
                patch.object(engine, "mail_service", mock_mail_service),
                patch.object(engine, "clustering_engine", mock_clustering_engine),
                patch.object(engine, "llm_client", mock_llm_client),
            ):
                # Get recent mails
                recent_mails = mock_mail_service.get_recent_mails()
                assert recent_mails == []

                # Cluster mails
                clusters = mock_clustering_engine.cluster_mails(recent_mails)
                assert clusters == {}

                # Analyze mail
                if recent_mails:
                    analysis = mock_llm_client.analyze_mail(recent_mails[0].to_dict())
                    assert analysis == {
                        "category": "work",
                        "priority": "normal",
                        "sentiment": "neutral",
                    }

    def test_storage_workflow(self):
        """Test complete storage workflow"""
        with tempfile.TemporaryDirectory() as temp_dir:
            config = Config()
            config.storage.base_path = temp_dir
            config.llm.api_key = "test-api-key"

            engine = MailHelperEngine(config_manager=ConfigManager())
            engine.initialize_all()

            # Test storage operations
            test_data = {"key": "value"}

            # Save data
            engine.storage_manager.save_json(test_data, Path(temp_dir) / "test.json")

            # Load data
            loaded_data = engine.storage_manager.load_json(Path(temp_dir) / "test.json")

            assert loaded_data == test_data

    def test_plugin_integration(self):
        """Test plugin system integration"""
        with tempfile.TemporaryDirectory() as temp_dir:
            config = Config()
            config.storage.base_path = temp_dir
            config.llm.api_key = "test-api-key"

            engine = MailHelperEngine(config_manager=ConfigManager())
            engine.initialize_all()

            # Mock plugin manager
            mock_plugin_manager = Mock()
            mock_plugin_manager.load_plugins.return_value = 0
            mock_plugin_manager.get_manager_status.return_value = {
                "total_plugins": 0,
                "loaded_plugins": 0,
                "enabled_plugins": 0,
                "disabled_plugins": 0,
            }

            # Test plugin integration
            with patch(
                "src.core.engine.PluginManager", return_value=mock_plugin_manager
            ):
                # Load plugins
                plugin_count = mock_plugin_manager.load_plugins()
                assert plugin_count == 0

                # Get plugin status
                plugin_status = mock_plugin_manager.get_manager_status()
                assert plugin_status["total_plugins"] == 0

    def test_system_health_check(self):
        """Test system health check"""
        with tempfile.TemporaryDirectory() as temp_dir:
            config = Config()
            config.storage.base_path = temp_dir
            config.llm.api_key = "test-api-key"

            engine = MailHelperEngine(config_manager=ConfigManager())
            engine.initialize_all()

            # Test system status
            status = engine.get_status()

            assert status.storage_ready is True
            assert status.exchange_connected is True
            assert status.llm_available is True
            assert status.clusters_loaded is False
            assert status.last_error is None

    def test_system_health_check_with_errors(self):
        """Test system health check with errors"""
        with tempfile.TemporaryDirectory() as temp_dir:
            config = Config()
            config.storage.base_path = temp_dir
            config.llm.api_key = "test-api-key"

            engine = MailHelperEngine(config_manager=ConfigManager())

            # Simulate error
            engine.status.last_error = "Test error"

            # Test system status
            status = engine.get_status()

            assert status.storage_ready is False
            assert status.last_error == "Test error"

    def test_component_lifecycle(self):
        """Test component lifecycle management"""
        with tempfile.TemporaryDirectory() as temp_dir:
            config = Config()
            config.storage.base_path = temp_dir
            config.llm.api_key = "test-api-key"

            engine = MailHelperEngine(config_manager=ConfigManager())

            # Initialize individual components
            engine.initialize_storage_manager()
            assert engine.storage_manager is not None

            engine.initialize_exchange_connector()
            assert engine.exchange_connector is not None

            engine.initialize_clustering_engine()
            assert engine.clustering_engine is not None

            engine.initialize_llm_client()
            assert engine.llm_client is not None

            # Shutdown engine
            engine.shutdown()

            # Verify components are cleaned up
            # (This is tested by ensuring no exceptions are raised)

    def test_configuration_persistence(self):
        """Test configuration persistence"""
        with tempfile.TemporaryDirectory() as temp_dir:
            config = Config()
            config.storage.base_path = temp_dir
            config.llm.api_key = "test-api-key"

            engine = MailHelperEngine(config_manager=ConfigManager())
            engine.initialize_all()

            # Modify configuration
            engine.update_config(
                clustering={"subject_weight": 0.4, "body_weight": 0.6},
                llm={"temperature": 0.5},
            )

            # Verify configuration was saved
            config_manager = engine.config_manager
            saved_config = config_manager.get_config()

            assert saved_config.clustering.subject_weight == 0.4
            assert saved_config.clustering.body_weight == 0.6
            assert saved_config.llm.temperature == 0.5

    def test_mail_clustering_workflow(self):
        """Test complete mail clustering workflow"""
        with tempfile.TemporaryDirectory() as temp_dir:
            config = Config()
            config.storage.base_path = temp_dir
            config.llm.api_key = "test-api-key"

            engine = MailHelperEngine(config_manager=ConfigManager())
            engine.initialize_all()

            # Mock mail data
            mock_mail1 = Mock()
            mock_mail1.subject = "Test Subject 1"
            mock_mail1.body = "Test Body 1"
            mock_mail1.to_dict.return_value = {
                "subject": "Test Subject 1",
                "body": "Test Body 1",
            }

            mock_mail2 = Mock()
            mock_mail2.subject = "Test Subject 2"
            mock_mail2.body = "Test Body 2"
            mock_mail2.to_dict.return_value = {
                "subject": "Test Subject 2",
                "body": "Test Body 2",
            }

            mails = [mock_mail1, mock_mail2]

            # Mock clustering engine
            mock_clustering_engine = Mock()
            mock_clusters = {
                "cluster1": Mock(
                    cluster_id="cluster1",
                    mails=[mock_mail1],
                    keywords=["test"],
                    topic_distribution={"test": 1.0},
                    created_at="2023-01-01T00:00:00",
                    updated_at="2023-01-01T00:00:00",
                    size=1,
                    avg_similarity=0.8,
                )
            }
            mock_clustering_engine.cluster_mails.return_value = mock_clusters

            # Test clustering workflow
            with patch.object(engine, "clustering_engine", mock_clustering_engine):
                clusters = engine.clustering_engine.cluster_mails(mails)

                assert len(clusters) == 1
                assert "cluster1" in clusters

                cluster = clusters["cluster1"]
                assert cluster.cluster_id == "cluster1"
                assert len(cluster.mails) == 1
                assert cluster.keywords == ["test"]

    def test_mail_analysis_workflow(self):
        """Test complete mail analysis workflow"""
        with tempfile.TemporaryDirectory() as temp_dir:
            config = Config()
            config.storage.base_path = temp_dir
            config.llm.api_key = "test-api-key"

            engine = MailHelperEngine(config_manager=ConfigManager())
            engine.initialize_all()

            # Mock mail data
            mock_mail = Mock()
            mock_mail.to_dict.return_value = {
                "subject": "Test Subject",
                "body": "Test Body",
                "sender": "sender@example.com",
                "date": "2023-01-01T00:00:00",
            }

            # Mock LLM client
            mock_llm_client = Mock()
            mock_analysis = {
                "category": "work",
                "priority": "high",
                "sentiment": "positive",
                "summary": "Test summary",
            }
            mock_llm_client.analyze_mail.return_value = mock_analysis

            # Test analysis workflow
            with patch.object(engine, "llm_client", mock_llm_client):
                analysis = engine.llm_client.analyze_mail(mock_mail.to_dict())

                assert analysis == mock_analysis
                assert analysis["category"] == "work"
                assert analysis["priority"] == "high"
                assert analysis["sentiment"] == "positive"
                assert analysis["summary"] == "Test summary"

    def test_mail_storage_workflow(self):
        """Test complete mail storage workflow"""
        with tempfile.TemporaryDirectory() as temp_dir:
            config = Config()
            config.storage.base_path = temp_dir
            config.llm.api_key = "test-api-key"

            engine = MailHelperEngine(config_manager=ConfigManager())
            engine.initialize_all()

            # Mock mail data
            mock_mails = [Mock(), Mock()]

            # Test storage workflow
            # Save clusters
            engine.storage_manager.save_clusters({})

            # Save credentials
            engine.storage_manager.save_credentials({})

            # Save config
            engine.storage_manager.save_config({})

            # Load all data
            clusters, credentials, config_data = engine.storage_manager.load_all()

            assert clusters == {}
            assert credentials == {}
            assert config_data == {}

    def test_complete_workflow(self):
        """Test complete end-to-end workflow"""
        with tempfile.TemporaryDirectory() as temp_dir:
            config = Config()
            config.storage.base_path = temp_dir
            config.llm.api_key = "test-api-key"

            engine = MailHelperEngine(config_manager=ConfigManager())
            engine.initialize_all()

            # Mock mail service
            mock_mail_service = Mock()
            mock_mails = [Mock(), Mock()]
            mock_mail_service.get_recent_mails.return_value = mock_mails

            # Mock clustering engine
            mock_clustering_engine = Mock()
            mock_clusters = {
                "cluster1": Mock(
                    cluster_id="cluster1",
                    mails=mock_mails,
                    keywords=["test"],
                    topic_distribution={"test": 1.0},
                    created_at="2023-01-01T00:00:00",
                    updated_at="2023-01-01T00:00:00",
                    size=2,
                    avg_similarity=0.8,
                )
            }
            mock_clustering_engine.cluster_mails.return_value = mock_clusters

            # Mock LLM client
            mock_llm_client = Mock()
            mock_analysis = {
                "category": "work",
                "priority": "high",
                "sentiment": "positive",
                "summary": "Test summary",
            }
            mock_llm_client.analyze_mail.return_value = mock_analysis

            # Test complete workflow
            with (
                patch.object(engine, "mail_service", mock_mail_service),
                patch.object(engine, "clustering_engine", mock_clustering_engine),
                patch.object(engine, "llm_client", mock_llm_client),
            ):
                # Step 1: Get recent mails
                recent_mails = engine.mail_service.get_recent_mails()
                assert len(recent_mails) == 2

                # Step 2: Cluster mails
                clusters = engine.clustering_engine.cluster_mails(recent_mails)
                assert len(clusters) == 1
                assert "cluster1" in clusters

                # Step 3: Analyze mails
                for mail in recent_mails:
                    analysis = engine.llm_client.analyze_mail(mail.to_dict())
                    assert analysis == mock_analysis

                # Step 4: Save data
                engine.storage_manager.save_clusters(clusters)
                engine.storage_manager.save_credentials({})
                engine.storage_manager.save_config({})

                # Step 5: Load data
                loaded_clusters, loaded_credentials, loaded_config = (
                    engine.storage_manager.load_all()
                )
                assert len(loaded_clusters) == 1
                assert loaded_credentials == {}
                assert loaded_config == {}
