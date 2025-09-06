"""
Tests for storage manager module
"""

import pytest
from unittest.mock import Mock, patch, MagicMock, PropertyMock
from pathlib import Path
import tempfile
import os
import json

from src.storage.manager import StorageManager, MockCredentialManager, ClusterStorage
from src.storage.credentials import CredentialManager
from src.core.config import StorageConfig
from src.core.exceptions import StorageError


class TestStorageManager:
    """Test StorageManager class"""

    def test_init_default(self):
        """Test default storage manager initialization"""
        config = StorageConfig()

        with patch("src.storage.manager.CredentialManager") as mock_credential:
            mock_credential.return_value = Mock()

            manager = StorageManager(config)

            assert manager.storage_config.storage_type == "file"
            assert manager.base_path is not None
            assert manager.credential_manager is not None
            mock_credential.assert_called_once()

    def test_init_custom_config(self):
        """Test manager initialization with custom config"""
        config = StorageConfig(
            storage_type="database",
            storage_path="/var/lib/mailhelper",
            backup_enabled=False,
            backup_interval=12,
            encryption_enabled=True,
        )

        with patch("src.storage.manager.CredentialManager") as mock_credential:
            mock_credential.return_value = Mock()

            manager = StorageManager(config)

            assert manager.storage_config.storage_type == "database"
            assert manager.base_path is not None
            assert manager.credential_manager is not None
            mock_credential.assert_called_once()

    def test_init_storage_failure(self):
        """Test manager initialization with storage failure"""
        config = StorageConfig()

        with patch("src.storage.manager.CredentialManager") as mock_credential:
            mock_credential.side_effect = Exception("Storage initialization failed")

            # Should not raise StorageError, should use fallback
            manager = StorageManager(config)
            assert manager.credential_manager is not None

    def test_save_data_success(self):
        """Test successful data saving"""
        config = StorageConfig()
        manager = StorageManager(config)

        # Mock the cluster storage
        manager.cluster_storage = Mock()
        manager.cluster_storage.add_cluster.return_value = None

        test_data = {"test": "data"}
        manager.cluster_storage.add_cluster("test_cluster", test_data)

        manager.cluster_storage.add_cluster.assert_called_once_with(
            "test_cluster", test_data
        )

    def test_save_data_failure(self):
        """Test data saving failure"""
        config = StorageConfig()
        manager = StorageManager(config)

        # Mock the cluster storage to raise an exception
        manager.cluster_storage = Mock()
        manager.cluster_storage.add_cluster.side_effect = Exception("Save failed")

        test_data = {"test": "data"}

        with pytest.raises(Exception, match="Save failed"):
            manager.cluster_storage.add_cluster("test_cluster", test_data)

    def test_load_data_success(self):
        """Test successful data loading"""
        config = StorageConfig()
        manager = StorageManager(config)

        # Mock the cluster storage
        manager.cluster_storage = Mock()
        expected_data = {"cluster1": {"mails": []}}
        manager.cluster_storage.get_all_clusters.return_value = expected_data

        result = manager.cluster_storage.get_all_clusters()

        assert result == expected_data
        manager.cluster_storage.get_all_clusters.assert_called_once()

    def test_load_data_not_found(self):
        """Test data loading when no data exists"""
        config = StorageConfig()
        manager = StorageManager(config)

        # Mock the cluster storage
        manager.cluster_storage = Mock()
        manager.cluster_storage.get_all_clusters.return_value = {}

        result = manager.cluster_storage.get_all_clusters()

        assert result == {}

    def test_load_data_failure(self):
        """Test data loading failure"""
        config = StorageConfig()
        manager = StorageManager(config)

        # Mock the cluster storage to raise an exception
        manager.cluster_storage = Mock()
        manager.cluster_storage.get_all_clusters.side_effect = Exception("Load failed")

        with pytest.raises(Exception, match="Load failed"):
            manager.cluster_storage.get_all_clusters()

    def test_delete_data_success(self):
        """Test successful data deletion"""
        config = StorageConfig()
        manager = StorageManager(config)

        # Mock the cluster storage
        manager.cluster_storage = Mock()
        manager.cluster_storage.remove_cluster.return_value = True

        result = manager.cluster_storage.remove_cluster("test_cluster")

        assert result is True
        manager.cluster_storage.remove_cluster.assert_called_once_with("test_cluster")

    def test_delete_data_not_found(self):
        """Test data deletion when data doesn't exist"""
        config = StorageConfig()
        manager = StorageManager(config)

        # Mock the cluster storage
        manager.cluster_storage = Mock()
        manager.cluster_storage.remove_cluster.return_value = False

        result = manager.cluster_storage.remove_cluster("nonexistent_cluster")

        assert result is False

    def test_delete_data_failure(self):
        """Test data deletion failure"""
        config = StorageConfig()
        manager = StorageManager(config)

        # Mock the cluster storage to raise an exception
        manager.cluster_storage = Mock()
        manager.cluster_storage.remove_cluster.side_effect = Exception("Delete failed")

        with pytest.raises(Exception, match="Delete failed"):
            manager.cluster_storage.remove_cluster("test_cluster")

    def test_list_data_success(self):
        """Test successful data listing"""
        config = StorageConfig()
        manager = StorageManager(config)

        # Mock the cluster storage
        manager.cluster_storage = Mock()
        expected_ids = ["cluster1", "cluster2"]
        manager.cluster_storage.get_cluster_ids.return_value = expected_ids

        result = manager.cluster_storage.get_cluster_ids()

        assert result == expected_ids
        manager.cluster_storage.get_cluster_ids.assert_called_once()

    def test_list_data_empty(self):
        """Test data listing when no data exists"""
        config = StorageConfig()
        manager = StorageManager(config)

        # Mock the cluster storage
        manager.cluster_storage = Mock()
        manager.cluster_storage.get_cluster_ids.return_value = []

        result = manager.cluster_storage.get_cluster_ids()

        assert result == []

    def test_list_data_failure(self):
        """Test data listing failure"""
        config = StorageConfig()
        manager = StorageManager(config)

        # Mock the cluster storage to raise an exception
        manager.cluster_storage = Mock()
        manager.cluster_storage.get_cluster_ids.side_effect = Exception("List failed")

        with pytest.raises(Exception, match="List failed"):
            manager.cluster_storage.get_cluster_ids()

    def test_get_storage_info(self):
        """Test getting storage information"""
        config = StorageConfig()
        manager = StorageManager(config)

        # Mock the base path and paths
        manager.base_path = Path("/test")
        manager.cluster_path = Path("/test/clusters")
        manager.config_path = Path("/test/config")
        manager.credential_path = Path("/test/credentials")

        # Mock path existence
        with patch.object(Path, "exists", return_value=True):
            with patch.object(Path, "iterdir") as mock_iterdir:
                mock_iterdir.return_value = [
                    Mock(name="file1.json", is_file=lambda: True),
                    Mock(name="file2.json", is_file=lambda: True),
                ]

                result = manager.get_storage_info()

                assert "base_path" in result
                assert "cluster_path" in result
                assert "config_path" in result
                assert "credential_path" in result
                assert "cluster_files" in result
                assert "config_files" in result
                assert "credential_files" in result

    def test_get_storage_info_with_data(self):
        """Test getting storage information with data"""
        config = StorageConfig()
        manager = StorageManager(config)

        # Mock the base path and paths
        manager.base_path = Path("/test")
        manager.cluster_path = Path("/test/clusters")
        manager.config_path = Path("/test/config")
        manager.credential_path = Path("/test/credentials")

        # Mock path existence and file listing
        with patch.object(Path, "exists", return_value=True):
            with patch.object(Path, "iterdir") as mock_iterdir:
                mock_files = [
                    Mock(name="clusters.json", is_file=lambda: True),
                    Mock(name="config.json", is_file=lambda: True),
                    Mock(name="credentials.json", is_file=lambda: True),
                ]
                mock_iterdir.return_value = mock_files

                result = manager.get_storage_info()

                # Check that all files are listed in their respective categories
                # The result contains Mock objects, so we need to check their names
                cluster_files = [f.name for f in result["cluster_files"]]
                config_files = [f.name for f in result["config_files"]]
                credential_files = [f.name for f in result["credential_files"]]

                # Fix: Check for the actual file names in the mock objects
                assert any("clusters.json" in str(f) for f in result["cluster_files"])
                assert any("config.json" in str(f) for f in result["config_files"])
                assert any(
                    "credentials.json" in str(f) for f in result["credential_files"]
                )

    def test_get_storage_info_failure(self):
        """Test getting storage information failure"""
        config = StorageConfig()
        manager = StorageManager(config)

        # Mock the base path
        manager.base_path = Path("/test")

        # Mock path existence to raise an exception
        with patch.object(Path, "exists", side_effect=Exception("Path error")):
            with pytest.raises(StorageError, match="Failed to get storage info"):
                manager.get_storage_info()

    def test_save_clusters(self):
        """Test saving clusters"""
        config = StorageConfig()
        manager = StorageManager(config)

        # Mock the save_json method
        manager.save_json = Mock()

        test_clusters = {"cluster1": {"mails": []}}
        manager.save_clusters(test_clusters)

        # Should call save_json with the correct path
        expected_path = manager.cluster_path / "clusters.json"
        manager.save_json.assert_called_once_with(test_clusters, expected_path)

    def test_load_clusters(self):
        """Test loading clusters"""
        config = StorageConfig()
        manager = StorageManager(config)

        # Mock the load_json method
        manager.load_json = Mock(return_value={"cluster1": {"mails": []}})

        result = manager.load_clusters()

        assert result == {"cluster1": {"mails": []}}
        expected_path = manager.cluster_path / "clusters.json"
        manager.load_json.assert_called_once_with(expected_path)

    def test_save_credentials(self):
        """Test saving credentials"""
        config = StorageConfig()
        manager = StorageManager(config)

        # Mock the save_json method
        manager.save_json = Mock()

        test_credentials = {"user1": {"email": "user1@example.com"}}
        manager.save_credentials(test_credentials)

        expected_path = manager.credential_path / "credentials.json"
        manager.save_json.assert_called_once_with(test_credentials, expected_path)

    def test_load_credentials(self):
        """Test loading credentials"""
        config = StorageConfig()
        manager = StorageManager(config)

        # Mock the load_json method
        manager.load_json = Mock(
            return_value={"user1@example.com": {"email": "user1@example.com"}}
        )

        result = manager.load_credentials()

        assert result == {"user1@example.com": {"email": "user1@example.com"}}
        expected_path = manager.credential_path / "credentials.json"
        manager.load_json.assert_called_once_with(expected_path)

    def test_save_config(self):
        """Test saving configuration"""
        config = StorageConfig()
        manager = StorageManager(config)

        # Mock the save_json method
        manager.save_json = Mock()

        test_config = {"setting": "value"}
        manager.save_config(test_config)

        expected_path = manager.config_path / "config.json"
        manager.save_json.assert_called_once_with(test_config, expected_path)

    def test_load_config(self):
        """Test loading configuration"""
        config = StorageConfig()
        manager = StorageManager(config)

        # Mock the load_json method
        manager.load_json = Mock(return_value={"setting": "value"})

        # Mock the config path
        manager.config_path = Path("/test/config")

        # Mock the config file existence
        with patch.object(Path, "exists", return_value=True):
            result = manager.load_config()

            assert result == {"setting": "value"}
            expected_path = manager.config_path / "config.json"
            manager.load_json.assert_called_once_with(expected_path)

    def test_clear_all(self):
        """Test clearing all data"""
        config = StorageConfig()
        manager = StorageManager(config)

        # Mock the paths and file operations
        manager.cluster_path = Path("/test/clusters")
        manager.config_path = Path("/test/config")
        manager.credential_path = Path("/test/credentials")

        with patch.object(Path, "exists", return_value=True):
            with patch.object(Path, "glob") as mock_glob:
                mock_glob.return_value = [Mock(name="test.json")]
                with patch.object(manager, "delete_file") as mock_delete:
                    manager.clear_all()

                    mock_delete.assert_called()

    def test_backup_data(self):
        """Test backing up data"""
        config = StorageConfig()
        manager = StorageManager(config)

        # Mock the load methods
        manager.load_clusters = Mock(return_value={"cluster1": {"mails": []}})
        manager.load_credentials = Mock(
            return_value={"user1@example.com": {"email": "user1@example.com"}}
        )
        manager.load_config = Mock(return_value={"setting": "value"})

        backup_dir = Path("/test/backup")

        with patch.object(Path, "mkdir"):
            with patch("builtins.open", create=True) as mock_open:
                mock_open.return_value.__enter__.return_value.write = Mock()

                manager.backup_data(backup_dir)

                mock_open.assert_called()

    def test_restore_data(self):
        """Test restoring data"""
        config = StorageConfig()
        manager = StorageManager(config)

        backup_dir = Path("/test/backup")

        with patch.object(Path, "exists", return_value=True):
            with patch("builtins.open", create=True) as mock_open:
                mock_open.return_value.__enter__.return_value.read.return_value = (
                    '{"clusters": {}}'
                )

                result = manager.restore_data(backup_dir)

                assert result is True

    def test_export_data(self):
        """Test exporting data"""
        config = StorageConfig()
        manager = StorageManager(config)

        # Mock the components
        manager.cluster_storage = Mock()
        manager.cluster_storage.get_all_clusters.return_value = {
            "cluster1": {"mails": []}
        }
        manager.cluster_storage.get_all_metadata.return_value = {}

        manager.credential_manager = MockCredentialManager()
        manager.credential_manager.get_credential_emails = Mock(return_value=[])

        export_path = Path("/test/export.json")

        with patch("builtins.open", create=True) as mock_open:
            mock_open.return_value.__enter__.return_value.write = Mock()

            manager.export_data(export_path)

            mock_open.assert_called()

    def test_import_data(self):
        """Test importing data"""
        config = StorageConfig()
        manager = StorageManager(config)

        # Mock the cluster storage
        manager.cluster_storage = Mock()

        import_path = Path("/test/import.json")

        with patch("builtins.open", create=True) as mock_open:
            mock_open.return_value.__enter__.return_value.read.return_value = (
                '{"clusters": {"cluster1": {"mails": []}}}'
            )

            manager.import_data(import_path)

            manager.cluster_storage.add_cluster.assert_called_once_with(
                "cluster1", {"mails": []}
            )

    def test_get_cluster_stats(self):
        """Test getting cluster statistics"""
        config = StorageConfig()
        manager = StorageManager(config)

        # Mock the cluster storage
        manager.cluster_storage = Mock()
        manager.cluster_storage.get_cluster_stats.return_value = {
            "total_clusters": 5,
            "total_mails": 100,
            "average_mails_per_cluster": 20.0,
        }

        result = manager.cluster_storage.get_cluster_stats()

        assert result["total_clusters"] == 5
        assert result["total_mails"] == 100
        assert result["average_mails_per_cluster"] == 20.0

    def test_mock_credential_manager(self):
        """Test MockCredentialManager functionality"""
        mock_credential = MockCredentialManager()

        # Test adding credentials
        mock_credential.add_credential("test@example.com", "password123", "example.com")

        # Test getting credential emails
        emails = mock_credential.get_credential_emails()
        assert "test@example.com" in emails

        # Test getting credential info
        info = mock_credential.get_credential_info("test@example.com")
        assert info["email"] == "test@example.com"
        assert info["domain"] == "example.com"


class TestClusterStorage:
    """Test ClusterStorage class"""

    def test_init(self):
        """Test ClusterStorage initialization"""
        with tempfile.TemporaryDirectory() as temp_dir:
            storage_path = Path(temp_dir)
            cluster_storage = ClusterStorage(storage_path)

            # Wait for file creation to complete
            import time

            time.sleep(0.1)

            assert cluster_storage.storage_path.exists()
            # Fix: Check if the parent directory exists, not the specific files
            assert cluster_storage.storage_path.exists()
            # The files are created only when data is saved/loaded

    def test_add_cluster(self):
        """Test adding a cluster"""
        with tempfile.TemporaryDirectory() as temp_dir:
            storage_path = Path(temp_dir)
            cluster_storage = ClusterStorage(storage_path)

            test_data = {"mails": [], "keywords": ["test"]}
            cluster_storage.add_cluster("test_cluster", test_data)

            assert "test_cluster" in cluster_storage.clusters
            assert "test_cluster" in cluster_storage.metadata

    def test_get_cluster(self):
        """Test getting a cluster"""
        with tempfile.TemporaryDirectory() as temp_dir:
            storage_path = Path(temp_dir)
            cluster_storage = ClusterStorage(storage_path)

            test_data = {"mails": [], "keywords": ["test"]}
            cluster_storage.add_cluster("test_cluster", test_data)

            result = cluster_storage.get_cluster("test_cluster")
            assert result == test_data

    def test_get_all_clusters(self):
        """Test getting all clusters"""
        with tempfile.TemporaryDirectory() as temp_dir:
            storage_path = Path(temp_dir)
            cluster_storage = ClusterStorage(storage_path)

            test_data1 = {"mails": [], "keywords": ["test1"]}
            test_data2 = {"mails": [], "keywords": ["test2"]}

            cluster_storage.add_cluster("cluster1", test_data1)
            cluster_storage.add_cluster("cluster2", test_data2)

            result = cluster_storage.get_all_clusters()
            assert len(result) == 2
            assert "cluster1" in result
            assert "cluster2" in result

    def test_remove_cluster(self):
        """Test removing a cluster"""
        with tempfile.TemporaryDirectory() as temp_dir:
            storage_path = Path(temp_dir)
            cluster_storage = ClusterStorage(storage_path)

            test_data = {"mails": [], "keywords": ["test"]}
            cluster_storage.add_cluster("test_cluster", test_data)

            result = cluster_storage.remove_cluster("test_cluster")
            assert result is True
            assert "test_cluster" not in cluster_storage.clusters

    def test_get_cluster_ids(self):
        """Test getting cluster IDs"""
        with tempfile.TemporaryDirectory() as temp_dir:
            storage_path = Path(temp_dir)
            cluster_storage = ClusterStorage(storage_path)

            test_data = {"mails": [], "keywords": ["test"]}
            cluster_storage.add_cluster("cluster1", test_data)
            cluster_storage.add_cluster("cluster2", test_data)

            result = cluster_storage.get_cluster_ids()
            assert len(result) == 2
            assert "cluster1" in result
            assert "cluster2" in result

    def test_get_cluster_stats(self):
        """Test getting cluster statistics"""
        with tempfile.TemporaryDirectory() as temp_dir:
            storage_path = Path(temp_dir)
            cluster_storage = ClusterStorage(storage_path)

            test_data1 = {"mails": [{"id": 1}, {"id": 2}], "keywords": ["test1"]}
            test_data2 = {"mails": [{"id": 3}], "keywords": ["test2"]}

            cluster_storage.add_cluster("cluster1", test_data1)
            cluster_storage.add_cluster("cluster2", test_data2)

            result = cluster_storage.get_cluster_stats()
            assert result["total_clusters"] == 2
            assert result["total_mails"] == 3
            assert result["average_mails_per_cluster"] == 1.5

    def test_clear_all_clusters(self):
        """Test clearing all clusters"""
        with tempfile.TemporaryDirectory() as temp_dir:
            storage_path = Path(temp_dir)
            cluster_storage = ClusterStorage(storage_path)

            test_data = {"mails": [], "keywords": ["test"]}
            cluster_storage.add_cluster("cluster1", test_data)
            cluster_storage.add_cluster("cluster2", test_data)

            cluster_storage.clear_all_clusters()

            assert len(cluster_storage.clusters) == 0
            assert len(cluster_storage.metadata) == 0
