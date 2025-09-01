"""
Tests for core components
"""

import pytest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

from src.core.config import (
    Config,
    ConfigManager,
    StorageConfig,
    ExchangeConfig,
    ClusteringConfig,
    LLMConfig,
    FrontendConfig,
)
from src.core.exceptions import (
    MailHelperException,
    ConfigurationError,
    AuthenticationError,
    ExchangeConnectionError,
    MailProcessingError,
    ClusteringError,
    LLMError,
    StorageError,
    FrontendError,
    ValidationError,
    CredentialError,
)
from src.core.engine import (
    MailHelperEngine,
    SystemStatus,
    get_engine,
    initialize_engine,
)


class TestMailHelperException:
    """Test MailHelperException"""

    def test_base_exception(self):
        """Test base exception"""
        with pytest.raises(MailHelperException):
            raise MailHelperException("Test exception")


class TestConfigurationError:
    """Test ConfigurationError"""

    def test_configuration_error(self):
        """Test configuration error"""
        with pytest.raises(ConfigurationError):
            raise ConfigurationError("Configuration error")


class TestAuthenticationError:
    """Test AuthenticationError"""

    def test_authentication_error(self):
        """Test authentication error"""
        with pytest.raises(AuthenticationError):
            raise AuthenticationError("Authentication error")


class TestExchangeConnectionError:
    """Test ExchangeConnectionError"""

    def test_exchange_connection_error(self):
        """Test exchange connection error"""
        with pytest.raises(ExchangeConnectionError):
            raise ExchangeConnectionError("Exchange connection error")


class TestMailProcessingError:
    """Test MailProcessingError"""

    def test_mail_processing_error(self):
        """Test mail processing error"""
        with pytest.raises(MailProcessingError):
            raise MailProcessingError("Mail processing error")


class TestClusteringError:
    """Test ClusteringError"""

    def test_clustering_error(self):
        """Test clustering error"""
        with pytest.raises(ClusteringError):
            raise ClusteringError("Clustering error")


class TestLLMError:
    """Test LLMError"""

    def test_llm_error(self):
        """Test LLM error"""
        with pytest.raises(LLMError):
            raise LLMError("LLM error")


class TestStorageError:
    """Test StorageError"""

    def test_storage_error(self):
        """Test storage error"""
        with pytest.raises(StorageError):
            raise StorageError("Storage error")


class TestFrontendError:
    """Test FrontendError"""

    def test_frontend_error(self):
        """Test frontend error"""
        with pytest.raises(FrontendError):
            raise FrontendError("Frontend error")


class TestValidationError:
    """Test ValidationError"""

    def test_validation_error(self):
        """Test validation error"""
        with pytest.raises(ValidationError):
            raise ValidationError("Validation error")


class TestCredentialError:
    """Test CredentialError"""

    def test_credential_error(self):
        """Test credential error"""
        with pytest.raises(CredentialError):
            raise CredentialError("Credential error")


class TestStorageConfig:
    """Test StorageConfig"""

    def test_default_config(self):
        """Test default configuration"""
        config = StorageConfig()
        assert config.base_path == "%USERPROFILE%\\MailHelper\\storage"
        assert config.cluster_dir == "cluster_data"
        assert config.config_dir == "config"
        assert config.credential_dir == "credentials"

    def test_get_resolved_base_path(self):
        """Test resolved base path"""
        config = StorageConfig(base_path="~\\test")
        resolved = config.get_resolved_base_path()
        assert str(resolved).endswith("test")

    def test_get_paths(self):
        """Test getting specific paths"""
        config = StorageConfig()
        base_path = config.get_resolved_base_path()

        cluster_path = config.get_cluster_path()
        config_path = config.get_config_path()
        credential_path = config.get_credential_path()

        assert cluster_path == base_path / "cluster_data"
        assert config_path == base_path / "config"
        assert credential_path == base_path / "credentials"


class TestExchangeConfig:
    """Test ExchangeConfig"""

    def test_default_config(self):
        """Test default configuration"""
        config = ExchangeConfig()
        assert config.autodiscover is True
        assert config.access_type == "delegate"
        assert config.timeout == 300
        assert config.server_url is None

    def test_validate_access_type(self):
        """Test access type validation"""
        # Valid access types
        config1 = ExchangeConfig(access_type="delegate")
        assert config1.access_type == "delegate"

        config2 = ExchangeConfig(access_type="restricted")
        assert config2.access_type == "restricted"

        # Invalid access type
        with pytest.raises(ValueError):
            ExchangeConfig(access_type="invalid")


class TestClusteringConfig:
    """Test ClusteringConfig"""

    def test_default_config(self):
        """Test default configuration"""
        config = ClusteringConfig()
        assert config.subject_weight == 0.3
        assert config.body_weight == 0.7
        assert config.min_cluster_size == 2
        assert config.max_features == 1000

    def test_validate_weights(self):
        """Test weight validation"""
        # Valid weights
        config1 = ClusteringConfig(subject_weight=0.5, body_weight=0.5)
        assert config1.subject_weight == 0.5
        assert config1.body_weight == 0.5

        # Invalid weights
        with pytest.raises(ValueError):
            ClusteringConfig(subject_weight=1.5, body_weight=0.5)

        with pytest.raises(ValueError):
            ClusteringConfig(subject_weight=0.5, body_weight=-0.1)

        # Weights don't sum to 1.0
        with pytest.raises(ValueError):
            ClusteringConfig(subject_weight=0.4, body_weight=0.5)


class TestLLMConfig:
    """Test LLMConfig"""

    def test_default_config(self):
        """Test default configuration"""
        config = LLMConfig()
        assert config.provider == "ollama"
        assert config.base_url == "http://localhost:11434/v1"
        assert config.model == "qwen2.5:latest"
        assert config.temperature == 0.7
        assert config.api_key is None

    def test_validate_temperature(self):
        """Test temperature validation"""
        # Valid temperatures
        config1 = LLMConfig(temperature=0.0)
        assert config1.temperature == 0.0

        config2 = LLMConfig(temperature=2.0)
        assert config2.temperature == 2.0

        # Invalid temperatures
        with pytest.raises(ValueError):
            LLMConfig(temperature=-0.1)

        with pytest.raises(ValueError):
            LLMConfig(temperature=2.1)


class TestFrontendConfig:
    """Test FrontendConfig"""

    def test_default_config(self):
        """Test default configuration"""
        config = FrontendConfig()
        assert config.theme == "monochrome"
        assert config.title == "MailHelper"
        assert config.port == 7860
        assert config.share is False
        assert config.height == 800
        assert config.width == 1200


class TestConfig:
    """Test Config"""

    def test_default_config(self):
        """Test default configuration"""
        config = Config()
        assert isinstance(config.exchange, ExchangeConfig)
        assert isinstance(config.clustering, ClusteringConfig)
        assert isinstance(config.llm, LLMConfig)
        assert isinstance(config.storage, StorageConfig)
        assert isinstance(config.frontend, FrontendConfig)

    def test_from_file(self):
        """Test loading configuration from file"""
        config_data = {
            "exchange": {
                "autodiscover": False,
                "access_type": "restricted",
                "timeout": 600,
            },
            "llm": {"provider": "openai", "model": "gpt-4", "temperature": 0.5},
        }

        with tempfile.NamedTemporaryFile(mode="w", suffix=".toml", delete=False) as f:
            import tomli_w

            tomli_w.dump(config_data, f)
            temp_path = f.name

        try:
            config = Config.from_file(temp_path)
            assert config.exchange.autodiscover is False
            assert config.exchange.access_type == "restricted"
            assert config.exchange.timeout == 600
            assert config.llm.provider == "openai"
            assert config.llm.model == "gpt-4"
            assert config.llm.temperature == 0.5
        finally:
            Path(temp_path).unlink()

    def test_from_file_not_found(self):
        """Test loading configuration from non-existent file"""
        with pytest.raises(FileNotFoundError):
            Config.from_file("nonexistent.toml")

    def test_to_file(self):
        """Test saving configuration to file"""
        config = Config()
        config.exchange.autodiscover = False
        config.llm.provider = "openai"

        with tempfile.NamedTemporaryFile(suffix=".toml", delete=False) as f:
            temp_path = f.name

        try:
            config.to_file(temp_path)

            # Verify file was created and contains expected data
            assert Path(temp_path).exists()

            # Load and verify
            loaded_config = Config.from_file(temp_path)
            assert loaded_config.exchange.autodiscover is False
            assert loaded_config.llm.provider == "openai"
        finally:
            Path(temp_path).unlink()

    def test_get_env_llm_api_key(self):
        """Test getting API key from environment"""
        with patch.dict("os.environ", {"OPENAI_API_KEY": "test-key"}):
            config = Config()
            api_key = config.get_env_llm_api_key()
            assert api_key == "test-key"

        with patch.dict("os.environ", {}, clear=True):
            config = Config()
            api_key = config.get_env_llm_api_key()
            assert api_key is None


class TestConfigManager:
    """Test ConfigManager"""

    def setup_method(self):
        """Setup test environment"""
        self.temp_dir = tempfile.mkdtemp()
        self.config_manager = ConfigManager(Path(self.temp_dir))

    def teardown_method(self):
        """Cleanup test environment"""
        shutil.rmtree(self.temp_dir)

    def test_init(self):
        """Test initialization"""
        assert self.config_manager.config_dir.exists()
        assert self.config_manager.config_dir.is_dir()

    def test_get_config_path(self):
        """Test getting config path"""
        config_path = self.config_manager.get_config_path()
        assert config_path == self.config_manager.config_dir / "default.toml"

    def test_load_config_new(self):
        """Test loading configuration when file doesn't exist"""
        config = self.config_manager.load_config()
        assert isinstance(config, Config)
        assert self.config_manager.get_config_path().exists()

    def test_load_config_existing(self):
        """Test loading existing configuration"""
        # Create a config file first
        config = Config()
        config.exchange.autodiscover = False
        config.to_file(self.config_manager.get_config_path())

        # Load it
        loaded_config = self.config_manager.load_config()
        assert loaded_config.exchange.autodiscover is False

    def test_save_config(self):
        """Test saving configuration"""
        config = Config()
        config.llm.provider = "openai"

        self.config_manager.save_config(config)

        # Verify file was saved
        saved_config = Config.from_file(self.config_manager.get_config_path())
        assert saved_config.llm.provider == "openai"

    def test_get_config(self):
        """Test getting configuration"""
        config = self.config_manager.get_config()
        assert isinstance(config, Config)

    def test_update_config(self):
        """Test updating configuration"""
        self.config_manager.update_config(exchange={"autodiscover": False})

        config = self.config_manager.get_config()
        assert config.exchange.autodiscover is False

    def test_reset_config(self):
        """Test resetting configuration to defaults"""
        # Modify config first
        self.config_manager.update_config(exchange={"autodiscover": False})

        # Reset
        self.config_manager.reset_config()

        # Verify reset
        config = self.config_manager.get_config()
        assert config.exchange.autodiscover is True  # Default value


class TestSystemStatus:
    """Test SystemStatus"""

    def test_default_status(self):
        """Test default system status"""
        status = SystemStatus()
        assert status.exchange_connected is False
        assert status.llm_available is False
        assert status.storage_ready is False
        assert status.clusters_loaded is False
        assert status.last_error is None

    def test_status_with_error(self):
        """Test status with error"""
        status = SystemStatus(last_error="Connection failed")
        assert status.last_error == "Connection failed"


class TestMailHelperEngine:
    """Test MailHelperEngine"""

    def setup_method(self):
        """Setup test environment"""
        self.temp_dir = tempfile.mkdtemp()
        self.config_manager = ConfigManager(Path(self.temp_dir))

    def teardown_method(self):
        """Cleanup test environment"""
        shutil.rmtree(self.temp_dir)

    def test_init(self):
        """Test engine initialization"""
        engine = MailHelperEngine(self.config_manager)
        assert engine.config_manager == self.config_manager
        assert isinstance(engine.config, Config)
        assert isinstance(engine.status, SystemStatus)
        assert engine.exchange_connector is None
        assert engine.clustering_engine is None
        assert engine.llm_client is None
        assert engine.storage_manager is None

    def test_init_without_config_manager(self):
        """Test engine initialization without config manager"""
        engine = MailHelperEngine()
        assert isinstance(engine.config_manager, ConfigManager)
        assert isinstance(engine.config, Config)

    def test_ensure_storage_paths(self):
        """Test ensuring storage paths"""
        engine = MailHelperEngine(self.config_manager)

        # Should create paths without error
        engine._ensure_storage_paths()

        # Verify paths were created
        storage_config = engine.config.storage
        assert storage_config.get_resolved_base_path().exists()
        assert storage_config.get_cluster_path().exists()
        assert storage_config.get_config_path().exists()
        assert storage_config.get_credential_path().exists()

        # Verify status
        assert engine.status.storage_ready is True

    def test_ensure_storage_paths_error(self):
        """Test ensuring storage paths with error"""
        # Use an invalid path
        config_manager = ConfigManager(Path("/invalid/path"))
        engine = MailHelperEngine(config_manager)

        with pytest.raises(ConfigurationError):
            engine._ensure_storage_paths()

        assert engine.status.storage_ready is False
        assert engine.status.last_error is not None

    @patch("src.core.engine.ExchangeConnector")
    def test_initialize_exchange_connector(self, mock_connector):
        """Test initializing exchange connector"""
        engine = MailHelperEngine(self.config_manager)

        mock_connector_instance = Mock()
        mock_connector.return_value = mock_connector_instance

        engine.initialize_exchange_connector()

        assert engine.exchange_connector == mock_connector_instance
        assert engine.status.exchange_connected is True
        mock_connector.assert_called_once()
        mock_connector_instance.connect.assert_called_once()

    @patch("src.core.engine.ExchangeConnector")
    def test_initialize_exchange_connector_error(self, mock_connector):
        """Test initializing exchange connector with error"""
        engine = MailHelperEngine(self.config_manager)

        mock_connector.side_effect = Exception("Connection failed")

        with pytest.raises(Exception):
            engine.initialize_exchange_connector()

        assert engine.status.exchange_connected is False
        assert engine.status.last_error is not None

    @patch("src.core.engine.ClusteringEngine")
    def test_initialize_clustering_engine(self, mock_engine):
        """Test initializing clustering engine"""
        engine = MailHelperEngine(self.config_manager)

        mock_engine_instance = Mock()
        mock_engine.return_value = mock_engine_instance

        engine.initialize_clustering_engine()

        assert engine.clustering_engine == mock_engine_instance
        mock_engine.assert_called_once()

    @patch("src.core.engine.ClusteringEngine")
    def test_initialize_clustering_engine_error(self, mock_engine):
        """Test initializing clustering engine with error"""
        engine = MailHelperEngine(self.config_manager)

        mock_engine.side_effect = Exception("Initialization failed")

        with pytest.raises(Exception):
            engine.initialize_clustering_engine()

        assert engine.status.last_error is not None

    @patch("src.core.engine.LLMClient")
    def test_initialize_llm_client(self, mock_client):
        """Test initializing LLM client"""
        engine = MailHelperEngine(self.config_manager)

        mock_client_instance = Mock()
        mock_client.return_value = mock_client_instance

        engine.initialize_llm_client()

        assert engine.llm_client == mock_client_instance
        assert engine.status.llm_available is True
        mock_client.assert_called_once()

    @patch("src.core.engine.LLMClient")
    def test_initialize_llm_client_with_env_key(self, mock_client):
        """Test initializing LLM client with environment API key"""
        engine = MailHelperEngine(self.config_manager)

        with patch.dict("os.environ", {"OPENAI_API_KEY": "env-key"}):
            engine.initialize_llm_client()

        # Verify that the environment key was used
        mock_client.assert_called_once()
        call_args = mock_client.call_args
        assert call_args[1]["api_key"] == "env-key"

    @patch("src.core.engine.LLMClient")
    def test_initialize_llm_client_error(self, mock_client):
        """Test initializing LLM client with error"""
        engine = MailHelperEngine(self.config_manager)

        mock_client.side_effect = Exception("Client failed")

        with pytest.raises(Exception):
            engine.initialize_llm_client()

        assert engine.status.llm_available is False
        assert engine.status.last_error is not None

    @patch("src.core.engine.StorageManager")
    def test_initialize_storage_manager(self, mock_manager):
        """Test initializing storage manager"""
        engine = MailHelperEngine(self.config_manager)

        mock_manager_instance = Mock()
        mock_manager.return_value = mock_manager_instance

        engine.initialize_storage_manager()

        assert engine.storage_manager == mock_manager_instance
        mock_manager.assert_called_once()

    @patch("src.core.engine.StorageManager")
    def test_initialize_storage_manager_error(self, mock_manager):
        """Test initializing storage manager with error"""
        engine = MailHelperEngine(self.config_manager)

        mock_manager.side_effect = Exception("Manager failed")

        with pytest.raises(Exception):
            engine.initialize_storage_manager()

        assert engine.status.last_error is not None

    @patch("src.core.engine.ExchangeConnector")
    @patch("src.core.engine.ClusteringEngine")
    @patch("src.core.engine.LLMClient")
    @patch("src.core.engine.StorageManager")
    def test_initialize_all(
        self, mock_storage, mock_llm, mock_clustering, mock_exchange
    ):
        """Test initializing all components"""
        engine = MailHelperEngine(self.config_manager)

        mock_storage_instance = Mock()
        mock_storage.return_value = mock_storage_instance

        mock_llm_instance = Mock()
        mock_llm.return_value = mock_llm_instance

        mock_clustering_instance = Mock()
        mock_clustering.return_value = mock_clustering_instance

        mock_exchange_instance = Mock()
        mock_exchange.return_value = mock_exchange_instance

        engine.initialize_all()

        assert engine.storage_manager == mock_storage_instance
        assert engine.llm_client == mock_llm_instance
        assert engine.clustering_engine == mock_clustering_instance
        assert engine.exchange_connector == mock_exchange_instance

        assert engine.status.storage_ready is True
        assert engine.status.llm_available is True
        assert engine.status.exchange_connected is True

    @patch("src.core.engine.ExchangeConnector")
    @patch("src.core.engine.ClusteringEngine")
    @patch("src.core.engine.LLMClient")
    @patch("src.core.engine.StorageManager")
    def test_initialize_all_error(
        self, mock_storage, mock_llm, mock_clustering, mock_exchange
    ):
        """Test initializing all components with error"""
        engine = MailHelperEngine(self.config_manager)

        mock_storage_instance = Mock()
        mock_storage.return_value = mock_storage_instance

        mock_llm.side_effect = Exception("LLM failed")

        engine.initialize_all()

        assert engine.status.last_error is not None

    def test_get_status(self):
        """Test getting system status"""
        engine = MailHelperEngine(self.config_manager)
        status = engine.get_status()
        assert isinstance(status, SystemStatus)

    def test_get_component_status(self):
        """Test getting component status"""
        engine = MailHelperEngine(self.config_manager)

        status = engine.get_component_status()

        assert "exchange" in status
        assert "llm" in status
        assert "storage" in status
        assert "clustering" in status

        assert status["exchange"]["connected"] is False
        assert status["llm"]["available"] is False
        assert status["storage"]["ready"] is False
        assert status["clustering"]["engine"] is False

    def test_update_config(self):
        """Test updating configuration"""
        engine = MailHelperEngine(self.config_manager)

        engine.update_config(exchange={"autodiscover": False})

        assert engine.config.exchange.autodiscover is False

    def test_update_config_storage(self):
        """Test updating storage configuration"""
        engine = MailHelperEngine(self.config_manager)

        with (
            patch.object(engine, "_ensure_storage_paths"),
            patch.object(engine, "initialize_storage_manager"),
        ):
            engine.update_config(storage={"base_path": "new_path"})

            assert engine.config.storage.base_path == "new_path"

    def test_reset_config(self):
        """Test resetting configuration"""
        engine = MailHelperEngine(self.config_manager)

        # Modify config first
        engine.update_config(exchange={"autodiscover": False})

        # Reset
        engine.reset_config()

        # Verify reset
        assert engine.config.exchange.autodiscover is True

    @patch("src.core.engine.ExchangeConnector")
    @patch("src.core.engine.StorageManager")
    def test_shutdown(self, mock_storage, mock_exchange):
        """Test engine shutdown"""
        engine = MailHelperEngine(self.config_manager)

        mock_exchange_instance = Mock()
        mock_exchange.return_value = mock_exchange_instance

        mock_storage_instance = Mock()
        mock_storage.return_value = mock_storage_instance

        engine.initialize_all()
        engine.shutdown()

        mock_exchange_instance.disconnect.assert_called_once()
        mock_storage_instance.save_all.assert_called_once()

    @patch("src.core.engine.ExchangeConnector")
    @patch("src.core.engine.StorageManager")
    def test_shutdown_error(self, mock_storage, mock_exchange):
        """Test engine shutdown with error"""
        engine = MailHelperEngine(self.config_manager)

        mock_exchange_instance = Mock()
        mock_exchange.return_value = mock_exchange_instance

        mock_storage_instance = Mock()
        mock_storage.return_value = mock_storage_instance

        mock_storage_instance.save_all.side_effect = Exception("Save failed")

        engine.initialize_all()

        with pytest.raises(MailHelperException):
            engine.shutdown()

    def test_context_manager(self):
        """Test engine as context manager"""
        with patch.object(MailHelperEngine, "shutdown") as mock_shutdown:
            with MailHelperEngine(self.config_manager) as engine:
                assert engine is not None

            mock_shutdown.assert_called_once()

    def test_context_manager_exception(self):
        """Test context manager with exception"""
        with patch.object(MailHelperEngine, "shutdown") as mock_shutdown:
            with pytest.raises(Exception):
                with MailHelperEngine(self.config_manager) as engine:
                    raise Exception("Test exception")

            mock_shutdown.assert_called_once()


class TestGlobalEngineFunctions:
    """Test global engine functions"""

    def setup_method(self):
        """Setup test environment"""
        self.temp_dir = tempfile.mkdtemp()
        self.config_manager = ConfigManager(Path(self.temp_dir))

    def teardown_method(self):
        """Cleanup test environment"""
        shutil.rmtree(self.temp_dir)

        # Reset global engine
        import src.core.engine as engine_module

        engine_module._engine = None

    def test_get_engine(self):
        """Test getting global engine instance"""
        engine1 = get_engine()
        engine2 = get_engine()

        assert engine1 is engine2
        assert isinstance(engine1, MailHelperEngine)

    def test_initialize_engine(self):
        """Test initializing global engine"""
        engine = initialize_engine(self.config_manager)

        assert isinstance(engine, MailHelperEngine)
        assert engine.config_manager == self.config_manager

        # Verify all components were initialized
        assert engine.storage_manager is not None
        assert engine.exchange_connector is not None
        assert engine.clustering_engine is not None
        assert engine.llm_client is not None

    def test_initialize_engine_without_config_manager(self):
        """Test initializing global engine without config manager"""
        engine = initialize_engine()

        assert isinstance(engine, MailHelperEngine)
        assert isinstance(engine.config_manager, ConfigManager)
