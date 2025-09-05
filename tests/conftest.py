"""
Pytest configuration and fixtures
"""

import pytest
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch
import json
from datetime import datetime

from src.core.config import Config, ConfigManager, LLMConfig, StorageConfig
from src.core.mail_service import MailServiceConfig
from src.storage.credentials import CredentialData
from src.clustering.engine import ClusterConfig


@pytest.fixture
def temp_dir():
    """Create a temporary directory for tests"""
    with tempfile.TemporaryDirectory() as temp_dir:
        yield Path(temp_dir)


@pytest.fixture
def test_config(temp_dir):
    """Create a test configuration"""
    config = Config()
    config.storage.base_path = str(temp_dir)
    config.llm.api_key = "test-api-key"
    return config


@pytest.fixture
def config_manager(test_config):
    """Create a test configuration manager"""
    with patch("src.core.config.ConfigManager.get_config_path") as mock_path:
        mock_path.return_value = Path("test_config.json")

        # Create test config file
        config_file = Path("test_config.json")
        with open(config_file, "w") as f:
            json.dump(test_config.dict(), f)

        manager = ConfigManager()
        yield manager

        # Cleanup
        if config_file.exists():
            config_file.unlink()


@pytest.fixture
def mail_service_config():
    """Create a test mail service configuration"""
    return MailServiceConfig(
        email="test@example.com",
        password="testpass",
        domain="example.com",
        autodiscover=True,
        access_type="delegate",
        timeout=300,
    )


@pytest.fixture
def credential_data():
    """Create test credential data"""
    return CredentialData(
        email="test@example.com", password="testpass", domain="example.com"
    )


@pytest.fixture
def cluster_config():
    """Create a test clustering configuration"""
    return ClusterConfig(
        algorithm="lda",
        num_clusters=10,
        min_cluster_size=2,
        max_features=1000,
        subject_weight=0.3,
        body_weight=0.7,
        passes=10,
        iterations=50,
        random_state=42,
    )


@pytest.fixture
def llm_config():
    """Create a test LLM configuration"""
    return LLMConfig(
        provider="ollama",
        base_url="http://localhost:11434/v1",
        model="qwen2.5:latest",
        temperature=0.7,
        api_key="test-api-key",
    )


@pytest.fixture
def storage_config(temp_dir):
    """Create a test storage configuration"""
    return StorageConfig(
        base_path=str(temp_dir),
        cluster_dir="cluster_data",
        config_dir="config",
        credential_dir="credentials",
    )


@pytest.fixture
def mock_exchange_connector():
    """Create a mock exchange connector"""
    mock_connector = Mock()
    mock_connector.connect.return_value = None
    mock_connector.disconnect.return_value = None
    mock_connector.get_folders.return_value = []
    mock_connector.get_inbox.return_value = Mock(
        folder_id="inbox", total_count=0, unread_count=0
    )
    mock_connector.get_mails.return_value = Mock(mails=[], total_count=0)
    mock_connector.search_mails.return_value = Mock(mails=[], total_count=0)
    mock_connector.get_mail_by_id.return_value = None
    mock_connector.move_mail.return_value = True
    mock_connector.delete_mail.return_value = True
    mock_connector.send_mail.return_value = True
    mock_connector.get_connection_info.return_value = {
        "status": "connected",
        "email": "test@example.com",
    }
    return mock_connector


@pytest.fixture
def mock_llm_client():
    """Create a mock LLM client"""
    mock_client = Mock()
    mock_client.generate_text.return_value = "Generated text"
    mock_client.categorize_text.return_value = "work"
    mock_client.detect_sentiment.return_value = "positive"
    mock_client.extract_keywords.return_value = ["keyword1", "keyword2", "keyword3"]
    mock_client.analyze_mail.return_value = {
        "category": "work",
        "priority": "high",
        "sentiment": "positive",
        "summary": "Test summary",
    }
    mock_client.get_model_info.return_value = {
        "provider": "ollama",
        "base_url": "http://localhost:11434/v1",
        "model": "qwen2.5:latest",
        "temperature": 0.7,
        "api_key": "test-api-key",
    }
    mock_client.get_client_status.return_value = {
        "initialized": True,
        "provider": "ollama",
        "model": "qwen2.5:latest",
        "temperature": 0.7,
        "api_key_set": True,
    }
    return mock_client


@pytest.fixture
def mock_storage_manager():
    """Create a mock storage manager"""
    mock_manager = Mock()
    mock_manager.save_json.return_value = None
    mock_manager.load_json.return_value = {}
    mock_manager.save_pickle.return_value = None
    mock_manager.load_pickle.return_value = {}
    mock_manager.save_text.return_value = None
    mock_manager.load_text.return_value = "test text"
    mock_manager.file_exists.return_value = True
    mock_manager.delete_file.return_value = True
    mock_manager.list_files.return_value = ["file1.txt", "file2.txt"]
    mock_manager.create_directory.return_value = True
    mock_manager.get_storage_info.return_value = {
        "base_path": "/test/path",
        "cluster_path": "/test/path/cluster_data",
        "config_path": "/test/path/config",
        "credential_path": "/test/path/credentials",
        "cluster_files": [],
        "config_files": [],
        "credential_files": [],
    }
    mock_manager.save_clusters.return_value = None
    mock_manager.load_clusters.return_value = {}
    mock_manager.save_credentials.return_value = None
    mock_manager.load_credentials.return_value = {}
    mock_manager.save_config.return_value = None
    mock_manager.load_config.return_value = {}
    mock_manager.save_all.return_value = None
    mock_manager.load_all.return_value = ({}, {}, {})
    mock_manager.clear_all.return_value = None
    mock_manager.backup_data.return_value = None
    mock_manager.restore_data.return_value = True
    mock_manager.get_storage_stats.return_value = {
        "total_files": 0,
        "total_size": 0,
        "cluster_files": 0,
        "config_files": 0,
        "credential_files": 0,
    }
    return mock_manager


@pytest.fixture
def mock_clustering_engine():
    """Create a mock clustering engine"""
    mock_engine = Mock()
    mock_engine.cluster_mails.return_value = {}
    mock_engine.get_clusters.return_value = {}
    mock_engine.save_clusters.return_value = None
    mock_engine.load_clusters.return_value = {}
    mock_engine.get_cluster_info.return_value = {}
    mock_engine.update_clusters.return_value = None
    mock_engine.delete_cluster.return_value = True
    mock_engine.get_similarity.return_value = 0.5
    mock_engine.get_keywords.return_value = ["keyword1", "keyword2"]
    mock_engine.get_topic_distribution.return_value = {"topic1": 0.5, "topic2": 0.5}
    return mock_engine


@pytest.fixture
def mock_plugin_manager():
    """Create a mock plugin manager"""
    mock_manager = Mock()
    mock_manager.load_plugins.return_value = 0
    mock_manager.load_plugin.return_value = True
    mock_manager.unload_plugin.return_value = True
    mock_manager.enable_plugin.return_value = True
    mock_manager.disable_plugin.return_value = True
    mock_manager.get_plugin.return_value = None
    mock_manager.list_plugins.return_value = {}
    mock_manager.get_plugin_info.return_value = None
    mock_manager.get_plugin_status.return_value = False
    mock_manager.update_plugin_config.return_value = True
    mock_manager.reload_plugin.return_value = True
    mock_manager.auto_load_plugins.return_value = 0
    mock_manager.enable_plugins_by_config.return_value = None
    mock_manager.disable_plugins_by_config.return_value = None
    mock_manager.get_manager_status.return_value = {
        "total_plugins": 0,
        "loaded_plugins": 0,
        "enabled_plugins": 0,
        "disabled_plugins": 0,
        "plugin_dir": "plugins",
        "auto_load": True,
        "plugin_timeout": 30,
    }
    mock_manager.cleanup_plugins.return_value = None
    return mock_manager


@pytest.fixture
def mock_mail_service():
    """Create a mock mail service"""
    mock_service = Mock()
    mock_service.get_status.return_value.value = "disconnected"
    mock_service.connect.return_value = None
    mock_service.disconnect.return_value = None
    mock_service.get_folders.return_value = []
    mock_service.get_inbox.return_value = Mock(
        folder_id="inbox", total_count=0, unread_count=0
    )
    mock_service.get_mails.return_value = Mock(mails=[], total_count=0)
    mock_service.search_mails.return_value = Mock(mails=[], total_count=0)
    mock_service.get_mail_by_id.return_value = None
    mock_service.get_recent_mails.return_value = []
    mock_service.get_unread_mails.return_value = []
    mock_service.get_mails_with_attachments.return_value = []
    mock_service.get_mail_stats.return_value = Mock(
        total_mails=0,
        unread_mails=0,
        mails_with_attachments=0,
        average_mails_per_day=0.0,
        date_range={},
    )
    mock_service.move_mail.return_value = True
    mock_service.delete_mail.return_value = True
    mock_service.send_mail.return_value = True
    mock_service._ensure_connected.return_value = True
    mock_service._is_cache_valid.return_value = False
    mock_service.clear_cache.return_value = None
    mock_service.get_cache_info.return_value = {
        "enabled": True,
        "ttl": 3600,
        "entries": 0,
        "timestamped_entries": 0,
    }
    mock_service.get_connection_info.return_value = {
        "status": "disconnected",
        "email": "test@example.com",
    }
    return mock_service


@pytest.fixture
def mock_mail_item():
    """Create a mock mail item"""
    mock_mail = Mock()
    mock_mail.subject = "Test Subject"
    mock_mail.body = "Test Body"
    mock_mail.sender = "sender@example.com"
    mock_mail.recipients = ["recipient@example.com"]
    mock_mail.cc = []
    mock_mail.bcc = []
    mock_mail.datetime_received = datetime(2023, 1, 1, 0, 0, 0)
    mock_mail.has_attachments.return_value = False
    mock_mail.to_dict.return_value = {
        "subject": "Test Subject",
        "body": "Test Body",
        "sender": "sender@example.com",
        "recipients": ["recipient@example.com"],
        "cc": [],
        "bcc": [],
        "datetime_received": "2023-01-01T00:00:00",
        "has_attachments": False,
    }
    return mock_mail


@pytest.fixture
def mock_mail_folder():
    """Create a mock mail folder"""
    mock_folder = Mock()
    mock_folder.folder_id = "inbox"
    mock_folder.name = "Inbox"
    mock_folder.total_count = 0
    mock_folder.unread_count = 0
    mock_folder.to_dict.return_value = {
        "folder_id": "inbox",
        "name": "Inbox",
        "total_count": 0,
        "unread_count": 0,
    }
    return mock_folder


@pytest.fixture
def mock_mail_search_criteria():
    """Create a mock mail search criteria"""
    mock_criteria = Mock()
    mock_criteria.to_dict.return_value = {}
    return mock_criteria


@pytest.fixture
def mock_mail_search_result():
    """Create a mock mail search result"""
    mock_result = Mock()
    mock_result.mails = []
    mock_result.total_count = 0
    mock_result.folder_id = None
    mock_result.search_criteria = None
    mock_result.to_dict.return_value = {
        "mails": [],
        "total_count": 0,
        "folder_id": None,
        "search_criteria": None,
    }
    return mock_result


@pytest.fixture
def mock_credential_manager():
    """Create a mock credential manager"""
    mock_manager = Mock()
    mock_manager.get_credential.return_value = None
    mock_manager.save_credential.return_value = True
    mock_manager.delete_credential.return_value = True
    mock_manager.list_credentials.return_value = []
    mock_manager.get_credential_info.return_value = {}
    mock_manager.update_credential.return_value = True
    mock_manager.credential_exists.return_value = False
    mock_manager.validate_credential.return_value = True
    mock_manager.cleanup_credentials.return_value = None
    return mock_manager


@pytest.fixture
def mock_frontend_app():
    """Create a mock frontend app"""
    mock_app = Mock()
    mock_app.launch.return_value = None
    mock_app.close.return_value = None
    mock_app.get_interface.return_value = None
    mock_app.update_interface.return_value = None
    mock_app.get_status.return_value = {"status": "running"}
    mock_app.handle_error.return_value = None
    mock_app.get_logs.return_value = []
    mock_app.clear_logs.return_value = None
    return mock_app


@pytest.fixture
def mock_cluster():
    """Create a mock cluster"""
    mock_cluster = Mock()
    mock_cluster.cluster_id = "test_cluster"
    mock_cluster.mails = []
    mock_cluster.keywords = ["keyword1", "keyword2"]
    mock_cluster.topic_distribution = {"topic1": 0.5, "topic2": 0.5}
    mock_cluster.created_at = "2023-01-01T00:00:00"
    mock_cluster.updated_at = "2023-01-01T00:00:00"
    mock_cluster.size = 0
    mock_cluster.avg_similarity = 0.0
    mock_cluster.to_dict.return_value = {
        "cluster_id": "test_cluster",
        "mails": [],
        "keywords": ["keyword1", "keyword2"],
        "topic_distribution": {"topic1": 0.5, "topic2": 0.5},
        "created_at": "2023-01-01T00:00:00",
        "updated_at": "2023-01-01T00:00:00",
        "size": 0,
        "avg_similarity": 0.0,
    }
    return mock_cluster


@pytest.fixture
def mock_plugin_interface():
    """Create a mock plugin interface"""
    mock_plugin = Mock()
    mock_plugin.name = "test_plugin"
    mock_plugin.version = "1.0.0"
    mock_plugin.description = "Test plugin"
    mock_plugin.author = "Test Author"
    mock_plugin.enabled = False
    mock_plugin.config = {}
    mock_plugin.get_info.return_value = {
        "name": "test_plugin",
        "version": "1.0.0",
        "description": "Test plugin",
        "author": "Test Author",
        "enabled": False,
        "config": {},
    }
    mock_plugin.enable.return_value = None
    mock_plugin.disable.return_value = None
    mock_plugin.update_config.return_value = None
    return mock_plugin


@pytest.fixture
def mock_plugin_config():
    """Create a mock plugin configuration"""
    mock_config = Mock()
    mock_config.plugin_dir = "plugins"
    mock_config.enabled_plugins = []
    mock_config.disabled_plugins = []
    mock_config.auto_load = True
    mock_config.plugin_timeout = 30
    mock_config.validate_plugin_name.return_value = True
    return mock_config


@pytest.fixture
def mock_system_status():
    """Create a mock system status"""
    mock_status = Mock()
    mock_status.exchange_connected = False
    mock_status.llm_available = False
    mock_status.storage_ready = False
    mock_status.clusters_loaded = False
    mock_status.last_error = None
    return mock_status


@pytest.fixture
def mock_logging_config():
    """Create a mock logging configuration"""
    mock_config = Mock()
    mock_config.log_level = "INFO"
    mock_config.log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    mock_config.log_file = "mailhelper.log"
    mock_config.max_file_size = 10485760
    mock_config.backup_count = 5
    mock_config.enable_console = True
    mock_config.enable_file = True
    mock_config.enable_rotating = True
    return mock_config


@pytest.fixture
def mock_exceptions():
    """Create mock exceptions"""
    mock_exception = Mock()
    mock_exception.args = ("Test error",)
    return mock_exception


@pytest.fixture
def mock_pathlib_path():
    """Create a mock pathlib Path"""
    mock_path = Mock()
    mock_path.exists.return_value = True
    mock_path.mkdir.return_value = None
    mock_path.unlink.return_value = None
    mock_path.iterdir.return_value = []
    mock_path.stat.return_value = Mock(st_size=1024)
    mock_path.name = "test_file"
    mock_path.is_file.return_value = True
    mock_path.is_dir.return_value = False
    return mock_path


@pytest.fixture
def mock_datetime():
    """Create a mock datetime"""
    mock_dt = Mock()
    mock_dt.now.return_value = datetime(2023, 1, 1, 0, 0, 0)
    mock_dt.isoformat.return_value = "2023-01-01T00:00:00"
    return mock_dt


@pytest.fixture
def mock_json():
    """Create a mock json module"""
    mock_json = Mock()
    mock_json.dumps.return_value = '{"key": "value"}'
    mock_json.loads.return_value = {"key": "value"}
    return mock_json


@pytest.fixture
def mock_pickle():
    """Create a mock pickle module"""
    mock_pickle = Mock()
    mock_pickle.dumps.return_value = b"pickle_data"
    mock_pickle.loads.return_value = {"key": "value"}
    return mock_pickle


@pytest.fixture
def mock_os():
    """Create a mock os module"""
    mock_os = Mock()
    mock_os.path.expanduser.return_value = "/home/user"
    mock_os.path.exists.return_value = True
    mock_os.path.join.return_value = "/path/to/file"
    mock_os.path.dirname.return_value = "/path/to"
    mock_os.path.basename.return_value = "file"
    mock_os.path.splitext.return_value = ("file", ".ext")
    mock_os.path.getsize.return_value = 1024
    mock_os.path.getmtime.return_value = 1234567890
    mock_os.path.getatime.return_value = 1234567890
    mock_os.path.getctime.return_value = 1234567890
    return mock_os


@pytest.fixture
def mock_sys():
    """Create a mock sys module"""
    mock_sys = Mock()
    mock_sys.path = ["/path/to/module"]
    mock_sys.version = "3.11.0"
    mock_sys.platform = "linux"
    mock_sys.executable = "/usr/bin/python"
    return mock_sys


@pytest.fixture
def mock_importlib():
    """Create a mock importlib module"""
    mock_importlib = Mock()
    mock_importlib.import_module.return_value = Mock()
    mock_importlib.reload.return_value = Mock()
    return mock_importlib


@pytest.fixture
def mock_tempfile():
    """Create a mock tempfile module"""
    mock_tempfile = Mock()
    mock_tempfile.TemporaryDirectory.return_value = "/tmp/temp_dir"
    mock_tempfile.NamedTemporaryFile.return_value = Mock(name="temp_file")
    return mock_tempfile


@pytest.fixture
def mock_unittest():
    """Create a mock unittest module"""
    mock_unittest = Mock()
    mock_unittest.mock = Mock()
    mock_unittest.mock.Mock = Mock
    mock_unittest.mock.MagicMock = Mock
    mock_unittest.mock.patch = Mock()
    mock_unittest.mock.patch.return_value = Mock()
    return mock_unittest


@pytest.fixture
def mock_pytest():
    """Create a mock pytest module"""
    mock_pytest = Mock()
    mock_pytest.fixture = Mock()
    mock_pytest.fixture.return_value = Mock()
    mock_pytest.mark = Mock()
    mock_pytest.mark.parametrize = Mock()
    mock_pytest.mark.parametrize.return_value = Mock()
    return mock_pytest


@pytest.fixture
def mock_path():
    """Create a mock path module"""
    mock_path = Mock()
    mock_path.Path = Mock()
    mock_path.Path.return_value = Mock()
    return mock_path


@pytest.fixture
def mock_datetime_module():
    """Create a mock datetime module"""
    mock_datetime = Mock()
    mock_datetime.datetime = Mock()
    mock_datetime.datetime.now.return_value = datetime(2023, 1, 1, 0, 0, 0)
    mock_datetime.datetime.isoformat.return_value = "2023-01-01T00:00:00"
    return mock_datetime


@pytest.fixture
def mock_json_module():
    """Create a mock json module"""
    mock_json = Mock()
    mock_json.dumps.return_value = '{"key": "value"}'
    mock_json.loads.return_value = {"key": "value"}
    return mock_json


@pytest.fixture
def mock_pickle_module():
    """Create a mock pickle module"""
    mock_pickle = Mock()
    mock_pickle.dumps.return_value = b"pickle_data"
    mock_pickle.loads.return_value = {"key": "value"}
    return mock_pickle


@pytest.fixture
def mock_os_module():
    """Create a mock os module"""
    mock_os = Mock()
    mock_os.path.expanduser.return_value = "/home/user"
    mock_os.path.exists.return_value = True
    mock_os.path.join.return_value = "/path/to/file"
    mock_os.path.dirname.return_value = "/path/to"
    mock_os.path.basename.return_value = "file"
    mock_os.path.splitext.return_value = ("file", ".ext")
    mock_os.path.getsize.return_value = 1024
    mock_os.path.getmtime.return_value = 1234567890
    mock_os.path.getatime.return_value = 1234567890
    mock_os.path.getctime.return_value = 1234567890
    return mock_os


@pytest.fixture
def mock_sys_module():
    """Create a mock sys module"""
    mock_sys = Mock()
    mock_sys.path = ["/path/to/module"]
    mock_sys.version = "3.11.0"
    mock_sys.platform = "linux"
    mock_sys.executable = "/usr/bin/python"
    return mock_sys


@pytest.fixture
def mock_importlib_module():
    """Create a mock importlib module"""
    mock_importlib = Mock()
    mock_importlib.import_module.return_value = Mock()
    mock_importlib.reload.return_value = Mock()
    return mock_importlib


@pytest.fixture
def mock_tempfile_module():
    """Create a mock tempfile module"""
    mock_tempfile = Mock()
    mock_tempfile.TemporaryDirectory.return_value = "/tmp/temp_dir"
    mock_tempfile.NamedTemporaryFile.return_value = Mock(name="temp_file")
    return mock_tempfile


@pytest.fixture
def mock_unittest_module():
    """Create a mock unittest module"""
    mock_unittest = Mock()
    mock_unittest.mock = Mock()
    mock_unittest.mock.Mock = Mock
    mock_unittest.mock.MagicMock = Mock
    mock_unittest.mock.patch = Mock()
    mock_unittest.mock.patch.return_value = Mock()
    return mock_unittest


@pytest.fixture
def mock_pytest_module():
    """Create a mock pytest module"""
    mock_pytest = Mock()
    mock_pytest.fixture = Mock()
    mock_pytest.fixture.return_value = Mock()
    mock_pytest.mark = Mock()
    mock_pytest.mark.parametrize = Mock()
    mock_pytest.mark.parametrize.return_value = Mock()
    return mock_pytest


@pytest.fixture
def mock_path_module():
    """Create a mock path module"""
    mock_path = Mock()
    mock_path.Path = Mock()
    mock_path.Path.return_value = Mock()
    return mock_path
