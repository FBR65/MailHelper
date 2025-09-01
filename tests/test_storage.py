"""
Tests for storage components
"""

import pytest
import tempfile
import shutil
import json
import pickle
from pathlib import Path
from datetime import datetime
from unittest.mock import Mock, patch, MagicMock
from dataclasses import asdict

from src.storage.credentials import CredentialManager, CredentialData
from src.storage.manager import ClusterStorage, CacheStorage, StorageManager
from src.core.exceptions import CredentialError, StorageError


class TestCredentialData:
    """Test CredentialData dataclass"""

    def test_credential_data_basic(self):
        """Test basic credential data"""
        credential = CredentialData(
            email="test@example.com", password="testpassword", domain="example.com"
        )

        assert credential.email == "test@example.com"
        assert credential.password == "testpassword"
        assert credential.domain == "example.com"
        assert credential.created_at != ""
        assert credential.updated_at != ""

    def test_credential_data_defaults(self):
        """Test credential data with defaults"""
        credential = CredentialData(email="test@example.com", password="testpassword")

        assert credential.email == "test@example.com"
        assert credential.password == "testpassword"
        assert credential.domain is None
        assert credential.created_at != ""
        assert credential.updated_at != ""

    def test_credential_data_timestamps(self):
        """Test credential data timestamps"""
        before = datetime.now()
        credential = CredentialData(email="test@example.com", password="testpassword")
        after = datetime.now()

        assert credential.created_at >= before.isoformat()
        assert credential.created_at <= after.isoformat()
        assert credential.updated_at >= before.isoformat()
        assert credential.updated_at <= after.isoformat()


class TestCredentialManager:
    """Test CredentialManager"""

    def setup_method(self):
        """Setup test environment"""
        self.temp_dir = tempfile.mkdtemp()
        self.storage_path = Path(self.temp_dir)
        self.credential_manager = CredentialManager(self.storage_path)

    def teardown_method(self):
        """Cleanup test environment"""
        shutil.rmtree(self.temp_dir)

    def test_init(self):
        """Test initialization"""
        assert self.credential_manager.storage_path.exists()
        assert self.credential_manager.credentials_file.exists()
        assert self.credential_manager.key_file.exists()
        assert self.credential_manager._fernet is not None
        assert isinstance(self.credential_manager._credentials, dict)

    def test_ensure_encryption_key_new(self):
        """Test creating new encryption key"""
        # Remove key file to force creation
        self.credential_manager.key_file.unlink()

        self.credential_manager._ensure_encryption_key()

        assert self.credential_manager.key_file.exists()
        assert self.credential_manager._fernet is not None

    def test_ensure_encryption_key_existing(self):
        """Test loading existing encryption key"""
        original_key = self.credential_manager._fernet

        self.credential_manager._ensure_encryption_key()

        assert self.credential_manager._fernet is not None
        # Should be the same key
        assert self.credential_manager._fernet == original_key

    def test_load_credentials_empty(self):
        """Test loading credentials from empty file"""
        # Clear credentials file
        self.credential_manager.credentials_file.unlink()

        self.credential_manager._load_credentials()

        assert self.credential_manager._credentials == {}

    def test_load_credentials_with_data(self):
        """Test loading credentials with data"""
        # Add test credentials
        test_credential = CredentialData(
            email="test@example.com", password="testpassword", domain="example.com"
        )
        self.credential_manager._credentials["test@example.com"] = test_credential
        self.credential_manager._save_credentials()

        # Clear in-memory credentials
        self.credential_manager._credentials = {}

        # Load credentials
        self.credential_manager._load_credentials()

        assert "test@example.com" in self.credential_manager._credentials
        loaded_credential = self.credential_manager._credentials["test@example.com"]
        assert loaded_credential.email == "test@example.com"
        assert loaded_credential.password == "testpassword"
        assert loaded_credential.domain == "example.com"

    def test_save_credentials(self):
        """Test saving credentials"""
        test_credential = CredentialData(
            email="test@example.com", password="testpassword", domain="example.com"
        )
        self.credential_manager._credentials["test@example.com"] = test_credential

        self.credential_manager._save_credentials()

        # Verify file exists and contains encrypted data
        assert self.credential_manager.credentials_file.exists()
        with open(self.credential_manager.credentials_file, "rb") as f:
            encrypted_data = f.read()
        assert len(encrypted_data) > 0

    def test_add_credential(self):
        """Test adding credential"""
        self.credential_manager.add_credential(
            email="test@example.com", password="testpassword", domain="example.com"
        )

        assert "test@example.com" in self.credential_manager._credentials
        credential = self.credential_manager._credentials["test@example.com"]
        assert credential.email == "test@example.com"
        assert credential.password == "testpassword"
        assert credential.domain == "example.com"

    def test_get_credential(self):
        """Test getting credential"""
        test_credential = CredentialData(
            email="test@example.com", password="testpassword", domain="example.com"
        )
        self.credential_manager._credentials["test@example.com"] = test_credential

        credential = self.credential_manager.get_credential("test@example.com")
        assert credential == test_credential

        # Test non-existent credential
        non_existent = self.credential_manager.get_credential("nonexistent@example.com")
        assert non_existent is None

    def test_get_all_credentials(self):
        """Test getting all credentials"""
        test_credential1 = CredentialData(
            email="test1@example.com", password="password1", domain="example.com"
        )
        test_credential2 = CredentialData(
            email="test2@example.com", password="password2", domain="example.com"
        )

        self.credential_manager._credentials["test1@example.com"] = test_credential1
        self.credential_manager._credentials["test2@example.com"] = test_credential2

        all_credentials = self.credential_manager.get_all_credentials()

        assert len(all_credentials) == 2
        assert "test1@example.com" in all_credentials
        assert "test2@example.com" in all_credentials
        assert all_credentials["test1@example.com"] == test_credential1
        assert all_credentials["test2@example.com"] == test_credential2

    def test_remove_credential(self):
        """Test removing credential"""
        test_credential = CredentialData(
            email="test@example.com", password="testpassword", domain="example.com"
        )
        self.credential_manager._credentials["test@example.com"] = test_credential

        result = self.credential_manager.remove_credential("test@example.com")
        assert result is True
        assert "test@example.com" not in self.credential_manager._credentials

        # Test removing non-existent credential
        result = self.credential_manager.remove_credential("nonexistent@example.com")
        assert result is False

    def test_update_password(self):
        """Test updating password"""
        test_credential = CredentialData(
            email="test@example.com", password="oldpassword", domain="example.com"
        )
        self.credential_manager._credentials["test@example.com"] = test_credential

        result = self.credential_manager.update_password(
            "test@example.com", "newpassword"
        )
        assert result is True

        updated_credential = self.credential_manager._credentials["test@example.com"]
        assert updated_credential.password == "newpassword"
        assert updated_credential.updated_at != test_credential.updated_at

        # Test updating non-existent credential
        result = self.credential_manager.update_password(
            "nonexistent@example.com", "newpassword"
        )
        assert result is False

    def test_credential_exists(self):
        """Test checking if credential exists"""
        test_credential = CredentialData(
            email="test@example.com", password="testpassword", domain="example.com"
        )
        self.credential_manager._credentials["test@example.com"] = test_credential

        assert self.credential_manager.credential_exists("test@example.com") is True
        assert (
            self.credential_manager.credential_exists("nonexistent@example.com")
            is False
        )

    def test_get_credential_emails(self):
        """Test getting credential emails"""
        test_credential1 = CredentialData(
            email="test1@example.com", password="password1", domain="example.com"
        )
        test_credential2 = CredentialData(
            email="test2@example.com", password="password2", domain="example.com"
        )

        self.credential_manager._credentials["test1@example.com"] = test_credential1
        self.credential_manager._credentials["test2@example.com"] = test_credential2

        emails = self.credential_manager.get_credential_emails()

        assert len(emails) == 2
        assert "test1@example.com" in emails
        assert "test2@example.com" in emails

    def test_validate_credential(self):
        """Test validating credential"""
        test_credential = CredentialData(
            email="test@example.com", password="testpassword", domain="example.com"
        )
        self.credential_manager._credentials["test@example.com"] = test_credential

        # Test valid credential
        assert (
            self.credential_manager.validate_credential(
                "test@example.com", "testpassword"
            )
            is True
        )

        # Test invalid password
        assert (
            self.credential_manager.validate_credential(
                "test@example.com", "wrongpassword"
            )
            is False
        )

        # Test non-existent credential
        assert (
            self.credential_manager.validate_credential(
                "nonexistent@example.com", "testpassword"
            )
            is False
        )

    def test_clear_all_credentials(self):
        """Test clearing all credentials"""
        test_credential1 = CredentialData(
            email="test1@example.com", password="password1", domain="example.com"
        )
        test_credential2 = CredentialData(
            email="test2@example.com", password="password2", domain="example.com"
        )

        self.credential_manager._credentials["test1@example.com"] = test_credential1
        self.credential_manager._credentials["test2@example.com"] = test_credential2

        self.credential_manager.clear_all_credentials()

        assert len(self.credential_manager._credentials) == 0

    def test_get_credential_info(self):
        """Test getting credential info"""
        test_credential = CredentialData(
            email="test@example.com", password="testpassword", domain="example.com"
        )
        self.credential_manager._credentials["test@example.com"] = test_credential

        info = self.credential_manager.get_credential_info("test@example.com")

        assert info["email"] == "test@example.com"
        assert info["domain"] == "example.com"
        assert "password" not in info  # Password should be excluded

        # Test non-existent credential
        info = self.credential_manager.get_credential_info("nonexistent@example.com")
        assert info == {}

    def test_export_credentials(self):
        """Test exporting credentials"""
        test_credential = CredentialData(
            email="test@example.com", password="testpassword", domain="example.com"
        )
        self.credential_manager._credentials["test@example.com"] = test_credential

        export_path = self.storage_path / "export.json"
        self.credential_manager.export_credentials(export_path)

        assert export_path.exists()

        # Verify exported data
        with open(export_path, "r") as f:
            export_data = json.load(f)

        assert "exported_at" in export_data
        assert "credentials" in export_data
        assert "test@example.com" in export_data["credentials"]
        assert "password" not in export_data["credentials"]["test@example.com"]

    def test_import_credentials(self):
        """Test importing credentials"""
        # Create import data
        import_data = {
            "exported_at": datetime.now().isoformat(),
            "credentials": {
                "test@example.com": {
                    "email": "test@example.com",
                    "domain": "example.com",
                    "created_at": datetime.now().isoformat(),
                    "updated_at": datetime.now().isoformat(),
                }
            },
        }

        import_path = self.storage_path / "import.json"
        with open(import_path, "w") as f:
            json.dump(import_data, f)

        # Import credentials
        self.credential_manager.import_credentials(import_path)

        # Verify imported data
        assert "test@example.com" in self.credential_manager._credentials
        credential = self.credential_manager._credentials["test@example.com"]
        assert credential.email == "test@example.com"
        assert credential.domain == "example.com"
        assert credential.password == ""  # Empty password for security

    def test_import_credentials_invalid_format(self):
        """Test importing credentials with invalid format"""
        # Create invalid import data
        import_data = {"invalid": "format"}
        import_path = self.storage_path / "invalid.json"
        with open(import_path, "w") as f:
            json.dump(import_data, f)

        # Should raise exception
        with pytest.raises(CredentialError):
            self.credential_manager.import_credentials(import_path)


class TestClusterStorage:
    """Test ClusterStorage"""

    def setup_method(self):
        """Setup test environment"""
        self.temp_dir = tempfile.mkdtemp()
        self.storage_path = Path(self.temp_dir)
        self.cluster_storage = ClusterStorage(self.storage_path)

    def teardown_method(self):
        """Cleanup test environment"""
        shutil.rmtree(self.temp_dir)

    def test_init(self):
        """Test initialization"""
        assert self.cluster_storage.storage_path.exists()
        assert self.cluster_storage.clusters_file.exists()
        assert self.cluster_storage.metadata_file.exists()
        assert isinstance(self.cluster_storage.clusters, dict)
        assert isinstance(self.cluster_storage.metadata, dict)

    def test_load_data_empty(self):
        """Test loading data from empty files"""
        # Clear files
        self.cluster_storage.clusters_file.unlink()
        self.cluster_storage.metadata_file.unlink()

        self.cluster_storage._load_data()

        assert self.cluster_storage.clusters == {}
        assert self.cluster_storage.metadata == {}

    def test_load_data_with_content(self):
        """Test loading data with content"""
        # Create test data
        test_clusters = {"cluster1": {"mails": ["mail1", "mail2"]}}
        test_metadata = {"cluster1": {"mail_count": 2}}

        with open(self.cluster_storage.clusters_file, "w") as f:
            json.dump(test_clusters, f)
        with open(self.cluster_storage.metadata_file, "w") as f:
            json.dump(test_metadata, f)

        # Load data
        self.cluster_storage._load_data()

        assert self.cluster_storage.clusters == test_clusters
        assert self.cluster_storage.metadata == test_metadata

    def test_save_data(self):
        """Test saving data"""
        # Add test data
        self.cluster_storage.clusters = {"cluster1": {"mails": ["mail1", "mail2"]}}
        self.cluster_storage.metadata = {"cluster1": {"mail_count": 2}}

        self.cluster_storage._save_data()

        # Verify files were saved
        assert self.cluster_storage.clusters_file.exists()
        assert self.cluster_storage.metadata_file.exists()

        # Verify content
        with open(self.cluster_storage.clusters_file, "r") as f:
            saved_clusters = json.load(f)
        with open(self.cluster_storage.metadata_file, "r") as f:
            saved_metadata = json.load(f)

        assert saved_clusters == {"cluster1": {"mails": ["mail1", "mail2"]}}
        assert saved_metadata == {"cluster1": {"mail_count": 2}}

    def test_add_cluster(self):
        """Test adding cluster"""
        cluster_data = {"mails": ["mail1", "mail2"], "keywords": ["test", "example"]}

        self.cluster_storage.add_cluster("cluster1", cluster_data)

        assert "cluster1" in self.cluster_storage.clusters
        assert self.cluster_storage.clusters["cluster1"] == cluster_data
        assert "cluster1" in self.cluster_storage.metadata
        assert self.cluster_storage.metadata["cluster1"]["mail_count"] == 2
        assert "test" in self.cluster_storage.metadata["cluster1"]["keywords"]

    def test_get_cluster(self):
        """Test getting cluster"""
        cluster_data = {"mails": ["mail1", "mail2"]}
        self.cluster_storage.clusters["cluster1"] = cluster_data

        result = self.cluster_storage.get_cluster("cluster1")
        assert result == cluster_data

        # Test non-existent cluster
        result = self.cluster_storage.get_cluster("nonexistent")
        assert result is None

    def test_get_all_clusters(self):
        """Test getting all clusters"""
        cluster1_data = {"mails": ["mail1", "mail2"]}
        cluster2_data = {"mails": ["mail3", "mail4"]}

        self.cluster_storage.clusters["cluster1"] = cluster1_data
        self.cluster_storage.clusters["cluster2"] = cluster2_data

        all_clusters = self.cluster_storage.get_all_clusters()

        assert len(all_clusters) == 2
        assert "cluster1" in all_clusters
        assert "cluster2" in all_clusters
        assert all_clusters["cluster1"] == cluster1_data
        assert all_clusters["cluster2"] == cluster2_data

    def test_remove_cluster(self):
        """Test removing cluster"""
        cluster_data = {"mails": ["mail1", "mail2"]}
        self.cluster_storage.clusters["cluster1"] = cluster_data
        self.cluster_storage.metadata["cluster1"] = {"mail_count": 2}

        result = self.cluster_storage.remove_cluster("cluster1")
        assert result is True
        assert "cluster1" not in self.cluster_storage.clusters
        assert "cluster1" not in self.cluster_storage.metadata

        # Test removing non-existent cluster
        result = self.cluster_storage.remove_cluster("nonexistent")
        assert result is False

    def test_get_cluster_metadata(self):
        """Test getting cluster metadata"""
        metadata = {"mail_count": 2, "keywords": ["test"]}
        self.cluster_storage.metadata["cluster1"] = metadata

        result = self.cluster_storage.get_cluster_metadata("cluster1")
        assert result == metadata

        # Test non-existent cluster
        result = self.cluster_storage.get_cluster_metadata("nonexistent")
        assert result is None

    def test_get_all_metadata(self):
        """Test getting all metadata"""
        metadata1 = {"mail_count": 2, "keywords": ["test"]}
        metadata2 = {"mail_count": 3, "keywords": ["example"]}

        self.cluster_storage.metadata["cluster1"] = metadata1
        self.cluster_storage.metadata["cluster2"] = metadata2

        all_metadata = self.cluster_storage.get_all_metadata()

        assert len(all_metadata) == 2
        assert "cluster1" in all_metadata
        assert "cluster2" in all_metadata
        assert all_metadata["cluster1"] == metadata1
        assert all_metadata["cluster2"] == metadata2

    def test_get_cluster_ids(self):
        """Test getting cluster IDs"""
        self.cluster_storage.clusters["cluster1"] = {"mails": ["mail1"]}
        self.cluster_storage.clusters["cluster2"] = {"mails": ["mail2"]}

        cluster_ids = self.cluster_storage.get_cluster_ids()

        assert len(cluster_ids) == 2
        assert "cluster1" in cluster_ids
        assert "cluster2" in cluster_ids

    def test_get_cluster_stats(self):
        """Test getting cluster statistics"""
        self.cluster_storage.clusters["cluster1"] = {"mails": ["mail1", "mail2"]}
        self.cluster_storage.clusters["cluster2"] = {"mails": ["mail3"]}
        self.cluster_storage.metadata["cluster1"] = {"mail_count": 2}
        self.cluster_storage.metadata["cluster2"] = {"mail_count": 1}

        stats = self.cluster_storage.get_cluster_stats()

        assert stats["total_clusters"] == 2
        assert stats["total_mails"] == 3
        assert stats["average_mails_per_cluster"] == 1.5
        assert "last_updated" in stats

    def test_get_cluster_stats_empty(self):
        """Test getting cluster statistics with no clusters"""
        stats = self.cluster_storage.get_cluster_stats()

        assert stats["total_clusters"] == 0
        assert stats["total_mails"] == 0
        assert stats["average_mails_per_cluster"] == 0
        assert stats["last_updated"] == ""

    def test_clear_all_clusters(self):
        """Test clearing all clusters"""
        self.cluster_storage.clusters["cluster1"] = {"mails": ["mail1"]}
        self.cluster_storage.metadata["cluster1"] = {"mail_count": 1}

        self.cluster_storage.clear_all_clusters()

        assert len(self.cluster_storage.clusters) == 0
        assert len(self.cluster_storage.metadata) == 0


class TestCacheStorage:
    """Test CacheStorage"""

    def setup_method(self):
        """Setup test environment"""
        self.temp_dir = tempfile.mkdtemp()
        self.storage_path = Path(self.temp_dir)
        self.cache_storage = CacheStorage(self.storage_path)

    def teardown_method(self):
        """Cleanup test environment"""
        shutil.rmtree(self.temp_dir)

    def test_init(self):
        """Test initialization"""
        assert self.cache_storage.storage_path.exists()

    def test_save_cache(self):
        """Test saving cache"""
        test_data = {"test": "data", "number": 42}

        self.cache_storage.save_cache("test_key", test_data, ttl=3600)

        # Verify file was created
        cache_file = self.storage_path / "test_key.cache"
        assert cache_file.exists()

        # Verify content
        with open(cache_file, "rb") as f:
            cache_data = pickle.load(f)

        assert cache_data["data"] == test_data
        assert cache_data["ttl"] == 3600
        assert "created_at" in cache_data

    def test_load_cache(self):
        """Test loading cache"""
        test_data = {"test": "data"}

        # Save cache
        self.cache_storage.save_cache("test_key", test_data)

        # Load cache
        loaded_data = self.cache_storage.load_cache("test_key")

        assert loaded_data == test_data

    def test_load_cache_nonexistent(self):
        """Test loading non-existent cache"""
        result = self.cache_storage.load_cache("nonexistent_key")
        assert result is None

    def test_load_cache_expired(self):
        """Test loading expired cache"""
        test_data = {"test": "data"}

        # Save cache with very short TTL
        self.cache_storage.save_cache("test_key", test_data, ttl=0.001)

        # Wait for expiration
        import time

        time.sleep(0.01)

        # Try to load - should return None
        result = self.cache_storage.load_cache("test_key")
        assert result is None

    def test_clear_cache_specific(self):
        """Test clearing specific cache"""
        # Save multiple cache entries
        self.cache_storage.save_cache("key1", {"data": "value1"})
        self.cache_storage.save_cache("key2", {"data": "value2"})

        # Clear specific cache
        self.cache_storage.clear_cache("key1")

        # Verify only key1 was cleared
        assert self.cache_storage.load_cache("key1") is None
        assert self.cache_storage.load_cache("key2") == {"data": "value2"}

    def test_clear_cache_all(self):
        """Test clearing all cache"""
        # Save multiple cache entries
        self.cache_storage.save_cache("key1", {"data": "value1"})
        self.cache_storage.save_cache("key2", {"data": "value2"})

        # Clear all cache
        self.cache_storage.clear_cache()

        # Verify all cache was cleared
        assert self.cache_storage.load_cache("key1") is None
        assert self.cache_storage.load_cache("key2") is None


class TestStorageManager:
    """Test StorageManager"""

    def setup_method(self):
        """Setup test environment"""
        self.temp_dir = tempfile.mkdtemp()
        self.storage_path = Path(self.temp_dir)

        # Create mock storage config
        self.mock_storage_config = Mock()
        self.mock_storage_config.get_resolved_base_path.return_value = self.storage_path
        self.mock_storage_config.get_cluster_path.return_value = (
            self.storage_path / "clusters"
        )
        self.mock_storage_config.get_credential_path.return_value = (
            self.storage_path / "credentials"
        )

        self.storage_manager = StorageManager(self.mock_storage_config)

    def teardown_method(self):
        """Cleanup test environment"""
        shutil.rmtree(self.temp_dir)

    def test_init(self):
        """Test initialization"""
        assert self.storage_manager.storage_config == self.mock_storage_config
        assert self.storage_manager.base_path == self.storage_path
        assert self.storage_manager.credential_manager is not None
        assert self.storage_manager.cluster_storage is not None
        assert self.storage_manager.cache_storage is not None

    def test_get_managers(self):
        """Test getting manager instances"""
        credential_manager = self.storage_manager.get_credential_manager()
        cluster_storage = self.storage_manager.get_cluster_storage()
        cache_storage = self.storage_manager.get_cache_storage()

        assert credential_manager == self.storage_manager.credential_manager
        assert cluster_storage == self.storage_manager.cluster_storage
        assert cache_storage == self.storage_manager.cache_storage

    def test_save_all(self):
        """Test saving all data"""
        # Should not raise exception
        self.storage_manager.save_all()

    def test_cleanup(self):
        """Test cleanup"""
        # Save some cache data
        self.storage_manager.cache_storage.save_cache("test", {"data": "value"})

        # Cleanup should clear cache
        self.storage_manager.cleanup()

        # Verify cache was cleared
        assert self.storage_manager.cache_storage.load_cache("test") is None

    def test_get_storage_stats(self):
        """Test getting storage statistics"""
        # Add test data
        self.storage_manager.cluster_storage.add_cluster(
            "cluster1", {"mails": ["mail1", "mail2"]}
        )
        self.storage_manager.credential_manager.add_credential(
            "test@example.com", "password"
        )

        stats = self.storage_manager.get_storage_stats()

        assert "cluster_stats" in stats
        assert "base_path" in stats
        assert "credential_count" in stats
        assert stats["base_path"] == str(self.storage_path)
        assert stats["credential_count"] == 1

    def test_export_data(self):
        """Test exporting data"""
        # Add test data
        self.storage_manager.cluster_storage.add_cluster(
            "cluster1", {"mails": ["mail1", "mail2"]}
        )
        self.storage_manager.credential_manager.add_credential(
            "test@example.com", "password"
        )

        export_path = self.storage_path / "export.json"
        self.storage_manager.export_data(export_path)

        assert export_path.exists()

        # Verify exported data
        with open(export_path, "r") as f:
            export_data = json.load(f)

        assert "exported_at" in export_data
        assert "clusters" in export_data
        assert "metadata" in export_data
        assert "credentials_info" in export_data
        assert "cluster1" in export_data["clusters"]
        assert "test@example.com" in export_data["credentials_info"]

    def test_import_data(self):
        """Test importing data"""
        # Create import data
        import_data = {
            "exported_at": datetime.now().isoformat(),
            "clusters": {
                "cluster1": {"mails": ["mail1", "mail2"], "keywords": ["test"]}
            },
            "metadata": {"cluster1": {"mail_count": 2, "keywords": ["test"]}},
        }

        import_path = self.storage_path / "import.json"
        with open(import_path, "w") as f:
            json.dump(import_data, f)

        # Import data
        self.storage_manager.import_data(import_path)

        # Verify imported data
        assert "cluster1" in self.storage_manager.cluster_storage.get_all_clusters()
        cluster_data = self.storage_manager.cluster_storage.get_cluster("cluster1")
        assert cluster_data["mails"] == ["mail1", "mail2"]
        assert cluster_data["keywords"] == ["test"]
