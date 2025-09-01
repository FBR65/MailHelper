"""
Pytest configuration and fixtures for MailHelper tests
"""

import pytest
import tempfile
import shutil
from pathlib import Path
from typing import Dict, Any, Generator
from unittest.mock import Mock, patch, MagicMock

from src.core.config import ConfigManager, Config
from src.core.engine import MailHelperEngine
from src.core.mail_service import MailService, MailServiceConfig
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


@pytest.fixture
def temp_dir() -> Generator[Path, None, None]:
    """Create a temporary directory for tests"""
    temp_path = Path(tempfile.mkdtemp())
    yield temp_path
    shutil.rmtree(temp_path)


@pytest.fixture
def config_manager(temp_dir: Path) -> ConfigManager:
    """Create a ConfigManager instance for testing"""
    return ConfigManager(temp_dir)


@pytest.fixture
def test_config() -> Config:
    """Create a test configuration"""
    return Config()


@pytest.fixture
def mail_service_config() -> MailServiceConfig:
    """Create a test mail service configuration"""
    return MailServiceConfig(
        email="test@example.com",
        password="test_password",
        autodiscover=True,
        access_type="delegate",
    )


@pytest.fixture
def cluster_config() -> ClusterConfig:
    """Create a test cluster configuration"""
    return ClusterConfig(
        subject_weight=0.3, body_weight=0.7, min_cluster_size=2, max_features=1000
    )


@pytest.fixture
def llm_config() -> LLMConfig:
    """Create a test LLM configuration"""
    return LLMConfig(
        provider="ollama",
        base_url="http://localhost:11434/v1",
        model="qwen2.5:latest",
        temperature=0.7,
    )


@pytest.fixture
def credential_manager(temp_dir: Path) -> CredentialManager:
    """Create a CredentialManager instance for testing"""
    return CredentialManager(temp_dir)


@pytest.fixture
def mail_service(
    mail_service_config: MailServiceConfig, credential_manager: CredentialManager
) -> MailService:
    """Create a MailService instance for testing"""
    return MailService(mail_service_config, credential_manager)


@pytest.fixture
def clustering_engine(cluster_config: ClusterConfig) -> ClusteringEngine:
    """Create a ClusteringEngine instance for testing"""
    return ClusteringEngine(cluster_config)


@pytest.fixture
def llm_client(llm_config: LLMConfig) -> LLMClient:
    """Create an LLMClient instance for testing"""
    return LLMClient(llm_config)


@pytest.fixture
def storage_manager(temp_dir: Path) -> StorageManager:
    """Create a StorageManager instance for testing"""
    config = Config()
    config.storage.base_path = str(temp_dir)
    return StorageManager(config.storage)


@pytest.fixture
def plugin_manager(temp_dir: Path) -> PluginManager:
    """Create a PluginManager instance for testing"""
    return PluginManager(temp_dir)


@pytest.fixture
def mail_helper_engine(config_manager: ConfigManager) -> MailHelperEngine:
    """Create a MailHelperEngine instance for testing"""
    return MailHelperEngine(config_manager)


@pytest.fixture
def mock_exchange_connector() -> Mock:
    """Create a mock ExchangeConnector"""
    with patch("src.core.mail_service.ExchangeConnector") as mock:
        mock_instance = Mock()
        mock.return_value = mock_instance
        yield mock_instance


@pytest.fixture
def mock_mail_item() -> MailItem:
    """Create a mock MailItem"""
    return Mock(
        subject="Test Mail",
        sender=Mock(email="sender@example.com"),
        body="This is a test mail body.",
        datetime_received="2023-01-01T10:00:00",
        status=Mock(value="unread"),
        has_attachments=Mock(return_value=False),
    )


@pytest.fixture
def mock_mail_folder() -> MailFolder:
    """Create a mock MailFolder"""
    return Mock(folder_id="inbox", name="Inbox", total_count=100, unread_count=25)


@pytest.fixture
def mock_mail_search_criteria() -> MailSearchCriteria:
    """Create a mock MailSearchCriteria"""
    return Mock(limit=50, has_attachments=False, date_from=None, date_to=None)


@pytest.fixture
def mock_mail_search_result(mock_mail_item: MailItem) -> MailSearchResult:
    """Create a mock MailSearchResult"""
    return Mock(mails=[mock_mail_item], total_count=1)


@pytest.fixture
def sample_mails() -> list:
    """Create a list of sample mails for testing"""
    return [
        Mock(
            subject="Angebot für Dienstleistungen",
            body="Hier ist das Angebot für die angefragten Dienstleistungen.",
            datetime_received="2023-01-01T10:00:00",
            status=Mock(value="unread"),
            has_attachments=Mock(return_value=False),
        ),
        Mock(
            subject="Rechnung Januar 2023",
            body="Die Rechnung für Januar 2023 ist beigefügt.",
            datetime_received="2023-01-02T10:00:00",
            status=Mock(value="read"),
            has_attachments=Mock(return_value=True),
        ),
        Mock(
            subject="Terminbestätigung",
            body="Ihr Termin am 15.01.2023 wurde bestätigt.",
            datetime_received="2023-01-03T10:00:00",
            status=Mock(value="unread"),
            has_attachments=Mock(return_value=False),
        ),
    ]


@pytest.fixture
def sample_plugin_dir(temp_dir: Path) -> Path:
    """Create a sample plugin directory with test plugins"""
    plugin_dir = temp_dir / "plugins"
    plugin_dir.mkdir()

    # Create a simple test plugin
    plugin_file = plugin_dir / "test_plugin.py"
    plugin_file.write_text("""
from src.core.plugin_manager import BasePlugin, PluginInfo

class TestPlugin(BasePlugin):
    def initialize(self) -> bool:
        return True
    
    def execute(self, *args, **kwargs):
        return {"plugin": "test_plugin", "result": "success"}
    
    def get_info(self) -> PluginInfo:
        return PluginInfo(
            name="TestPlugin",
            version="1.0.0",
            description="Test plugin for testing",
            author="Test Author"
        )
""")

    return plugin_dir


@pytest.fixture
def sample_config_file(temp_dir: Path) -> Path:
    """Create a sample configuration file"""
    config_file = temp_dir / "config.toml"
    config_file.write_text("""
[exchange]
autodiscover = true
access_type = "delegate"
timeout = 300

[llm]
provider = "ollama"
base_url = "http://localhost:11434/v1"
model = "qwen2.5:latest"
temperature = 0.7

[clustering]
subject_weight = 0.3
body_weight = 0.7
min_cluster_size = 2
max_features = 1000

[storage]
base_path = "~/.mailhelper/storage"
cluster_dir = "cluster_data"
config_dir = "config"
credential_dir = "credentials"

[frontend]
theme = "monochrome"
title = "MailHelper"
port = 7860
""")
    return config_file


# Test data fixtures
@pytest.fixture
def test_mail_data() -> Dict[str, Any]:
    """Test mail data for plugin testing"""
    return {
        "subject": "Test Angebot",
        "body": "Hier ist das Angebot für Sie.",
        "sender": "sender@example.com",
        "recipient": "recipient@example.com",
        "date": "2023-01-01T10:00:00",
        "attachments": [],
    }


@pytest.fixture
def test_analysis_result() -> Dict[str, Any]:
    """Test analysis result for LLM testing"""
    return {
        "sentiment": "positive",
        "urgency": "medium",
        "category": "business",
        "keywords": ["angebot", "dienstleistung"],
        "confidence": 0.85,
    }


@pytest.fixture
def test_cluster_data() -> Dict[str, Any]:
    """Test cluster data for clustering testing"""
    return {
        "cluster_1": {
            "size": 3,
            "keywords": ["angebot", "dienstleistung", "beratung"],
            "avg_similarity": 0.8,
            "mails": [1, 2, 3],
        },
        "cluster_2": {
            "size": 2,
            "keywords": ["rechnung", "zahlung", "faktur"],
            "avg_similarity": 0.75,
            "mails": [4, 5],
        },
    }


# Performance test fixtures
@pytest.fixture
def large_mail_dataset() -> list:
    """Create a large dataset of mails for performance testing"""
    mails = []
    for i in range(1000):
        mails.append(
            Mock(
                subject=f"Test Mail {i}",
                body=f"This is test mail content {i}. " * 10,
                datetime_received=f"2023-01-{i % 30 + 1:02d}T10:00:00",
                status=Mock(value="unread" if i % 2 == 0 else "read"),
                has_attachments=Mock(return_value=i % 5 == 0),
            )
        )
    return mails


# Error test fixtures
@pytest.fixture
def error_scenarios() -> Dict[str, Exception]:
    """Common error scenarios for testing"""
    return {
        "connection_error": ConnectionError("Failed to connect to Exchange server"),
        "authentication_error": Exception("Authentication failed"),
        "timeout_error": TimeoutError("Request timed out"),
        "invalid_config_error": ValueError("Invalid configuration"),
        "file_not_found_error": FileNotFoundError("File not found"),
        "permission_error": PermissionError("Permission denied"),
    }


# Mock fixtures for external dependencies
@pytest.fixture
def mock_openai_client():
    """Mock OpenAI client"""
    with patch("openai.OpenAI") as mock:
        mock_instance = Mock()
        mock.return_value = mock_instance
        yield mock_instance


@pytest.fixture
def mock_exchangelib():
    """Mock exchangelib"""
    with patch("exchangelib.Account") as mock:
        mock_instance = Mock()
        mock.return_value = mock_instance
        yield mock_instance


@pytest.fixture
def mock_gensim():
    """Mock gensim"""
    with patch("gensim.models.LdaModel") as mock:
        mock_instance = Mock()
        mock.return_value = mock_instance
        yield mock_instance


@pytest.fixture
def mock_gradio():
    """Mock gradio"""
    with patch("gradio.Blocks") as mock:
        mock_instance = Mock()
        mock.return_value = mock_instance
        yield mock_instance


# Test configuration
def pytest_configure(config):
    """Configure pytest with custom markers"""
    config.addinivalue_line(
        "markers", "slow: marks tests as slow (deselect with '-m \"not slow\"')"
    )
    config.addinivalue_line("markers", "integration: marks tests as integration tests")
    config.addinivalue_line("markers", "unit: marks tests as unit tests")
    config.addinivalue_line("markers", "plugin: marks tests as plugin tests")
    config.addinivalue_line("markers", "performance: marks tests as performance tests")


# Custom assertions
def assert_mail_service_connected(mail_service):
    """Assert that mail service is connected"""
    assert mail_service.status.value == "connected"


def assert_mail_service_disconnected(mail_service):
    """Assert that mail service is disconnected"""
    assert mail_service.status.value == "disconnected"


def assert_plugin_loaded(plugin_manager, plugin_name):
    """Assert that a plugin is loaded"""
    assert plugin_name in plugin_manager.plugins
    assert plugin_manager.plugins[plugin_name].enabled is True


def assert_plugin_disabled(plugin_manager, plugin_name):
    """Assert that a plugin is disabled"""
    assert plugin_name in plugin_manager.plugins
    assert plugin_manager.plugins[plugin_name].enabled is False


def assert_cluster_valid(cluster):
    """Assert that a cluster is valid"""
    assert hasattr(cluster, "size")
    assert hasattr(cluster, "keywords")
    assert hasattr(cluster, "avg_similarity")
    assert cluster.size > 0
    assert isinstance(cluster.keywords, list)
    assert 0 <= cluster.avg_similarity <= 1


def assert_analysis_valid(analysis):
    """Assert that an analysis result is valid"""
    assert "sentiment" in analysis
    assert "urgency" in analysis
    assert "category" in analysis
    assert "confidence" in analysis
    assert analysis["confidence"] >= 0 and analysis["confidence"] <= 1


# Test utilities
def create_test_mail(subject: str, body: str, sender: str = "test@example.com") -> Mock:
    """Create a test mail with given parameters"""
    return Mock(
        subject=subject,
        body=body,
        sender=Mock(email=sender),
        datetime_received="2023-01-01T10:00:00",
        status=Mock(value="unread"),
        has_attachments=Mock(return_value=False),
    )


def create_test_folder(
    name: str, folder_id: str, total_count: int = 0, unread_count: int = 0
) -> Mock:
    """Create a test folder with given parameters"""
    return Mock(
        name=name,
        folder_id=folder_id,
        total_count=total_count,
        unread_count=unread_count,
    )


def create_test_plugin(name: str, plugin_dir: Path) -> None:
    """Create a test plugin file"""
    plugin_file = plugin_dir / f"{name.lower()}.py"
    plugin_file.write_text(f"""
from src.core.plugin_manager import BasePlugin, PluginInfo

class {name}(BasePlugin):
    def initialize(self) -> bool:
        return True
    
    def execute(self, *args, **kwargs):
        return {{"plugin": "{name.lower()}", "result": "success"}}
    
    def get_info(self) -> PluginInfo:
        return PluginInfo(
            name="{name}",
            version="1.0.0",
            description="Test plugin {name}",
            author="Test Author"
        )
""")


def create_test_config_file(config_path: Path, config_data: Dict[str, Any]) -> None:
    """Create a test configuration file"""
    import tomli_w

    with open(config_path, "wb") as f:
        tomli_w.dump(config_data, f)


# Performance utilities
def time_function(func, *args, **kwargs):
    """Time a function execution"""
    import time

    start_time = time.time()
    result = func(*args, **kwargs)
    end_time = time.time()
    return result, end_time - start_time


def assert_performance_within(func, max_time: float, *args, **kwargs):
    """Assert that a function executes within given time"""
    result, execution_time = time_function(func, *args, **kwargs)
    assert execution_time <= max_time, (
        f"Function took {execution_time:.2f}s, expected <= {max_time}s"
    )
    return result
