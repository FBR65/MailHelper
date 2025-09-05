"""
Tests for storage manager module
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path
import tempfile
import os
import json

from src.storage.manager import StorageManager
from src.storage.credentials import CredentialManager
from src.core.config import StorageConfig
from src.core.exceptions import StorageError


class TestStorageManager:
    """Test StorageManager class"""

    def test_init_default(self):
        """Test default manager initialization"""
        config = StorageConfig()

        with patch("src.storage.manager.StorageManager._init_storage") as mock_init:
            mock_init.return_value = True

            manager = StorageManager(config)

            assert manager.config is config
            assert manager.storage_type == config.storage_type
            assert manager.storage_path == config.storage_path
            assert manager.credentials is not None
            mock_init.assert_called_once()

    def test_init_custom_config(self):
        """Test manager initialization with custom config"""
        config = StorageConfig(
            storage_type="database",
            storage_path="/var/lib/mailhelper",
            backup_enabled=False,
            backup_interval=12,
            encryption_enabled=True,
        )

        with patch("src.storage.manager.StorageManager._init_storage") as mock_init:
            mock_init.return_value = True

            manager = StorageManager(config)

            assert manager.config is config
            assert manager.storage_type == config.storage_type
            assert manager.storage_path == config.storage_path
            assert manager.credentials is not None
            mock_init.assert_called_once()

    def test_init_storage_failure(self):
        """Test manager initialization with storage failure"""
        config = StorageConfig()

        with patch("src.storage.manager.StorageManager._init_storage") as mock_init:
            mock_init.return_value = False

            with pytest.raises(StorageError, match="Failed to initialize storage"):
                StorageManager(config)

    def test_init_file_storage_success(self):
        """Test successful file storage initialization"""
        config = StorageConfig(storage_type="file")

        with patch(
            "src.storage.manager.StorageManager._init_file_storage"
        ) as mock_init:
            mock_init.return_value = True

            manager = StorageManager(config)

            assert manager.storage_type == "file"
            assert manager.storage_path == config.storage_path
            mock_init.assert_called_once()

    def test_init_file_storage_failure(self):
        """Test file storage initialization failure"""
        config = StorageConfig(storage_type="file")

        with patch(
            "src.storage.manager.StorageManager._init_file_storage"
        ) as mock_init:
            mock_init.return_value = False

            with pytest.raises(StorageError, match="Failed to initialize file storage"):
                StorageManager(config)

    def test_init_database_storage_success(self):
        """Test successful database storage initialization"""
        config = StorageConfig(storage_type="database")

        with patch(
            "src.storage.manager.StorageManager._init_database_storage"
        ) as mock_init:
            mock_init.return_value = True

            manager = StorageManager(config)

            assert manager.storage_type == "database"
            assert manager.storage_path == config.storage_path
            mock_init.assert_called_once()

    def test_init_database_storage_failure(self):
        """Test database storage initialization failure"""
        config = StorageConfig(storage_type="database")

        with patch(
            "src.storage.manager.StorageManager._init_database_storage"
        ) as mock_init:
            mock_init.return_value = False

            with pytest.raises(
                StorageError, match="Failed to initialize database storage"
            ):
                StorageManager(config)

    def test_init_memory_storage_success(self):
        """Test successful memory storage initialization"""
        config = StorageConfig(storage_type="memory")

        with patch(
            "src.storage.manager.StorageManager._init_memory_storage"
        ) as mock_init:
            mock_init.return_value = True

            manager = StorageManager(config)

            assert manager.storage_type == "memory"
            assert manager.storage_path == config.storage_path
            mock_init.assert_called_once()

    def test_init_memory_storage_failure(self):
        """Test memory storage initialization failure"""
        config = StorageConfig(storage_type="memory")

        with patch(
            "src.storage.manager.StorageManager._init_memory_storage"
        ) as mock_init:
            mock_init.return_value = False

            with pytest.raises(
                StorageError, match="Failed to initialize memory storage"
            ):
                StorageManager(config)

    def test_save_data_success(self):
        """Test successful data saving"""
        config = StorageConfig(storage_type="file")

        with patch(
            "src.storage.manager.StorageManager._init_file_storage"
        ) as mock_init:
            mock_init.return_value = True

            manager = StorageManager(config)

            test_data = {"key": "value", "number": 42}

            result = manager.save_data("test_key", test_data)

            assert result is True

    def test_save_data_failure(self):
        """Test data saving failure"""
        config = StorageConfig(storage_type="file")

        with patch(
            "src.storage.manager.StorageManager._init_file_storage"
        ) as mock_init:
            mock_init.return_value = True

            manager = StorageManager(config)

            test_data = {"key": "value", "number": 42}

            with patch("builtins.open", side_effect=Exception("Failed to save data")):
                with pytest.raises(StorageError, match="Failed to save data"):
                    manager.save_data("test_key", test_data)

    def test_load_data_success(self):
        """Test successful data loading"""
        config = StorageConfig(storage_type="file")

        with patch(
            "src.storage.manager.StorageManager._init_file_storage"
        ) as mock_init:
            mock_init.return_value = True

            manager = StorageManager(config)

            test_data = {"key": "value", "number": 42}

            with patch("builtins.open", create=True) as mock_open:
                mock_open.return_value.__enter__.return_value.read.return_value = (
                    json.dumps(test_data)
                )

                result = manager.load_data("test_key")

                assert result == test_data

    def test_load_data_not_found(self):
        """Test data loading when data not found"""
        config = StorageConfig(storage_type="file")

        with patch(
            "src.storage.manager.StorageManager._init_file_storage"
        ) as mock_init:
            mock_init.return_value = True

            manager = StorageManager(config)

            result = manager.load_data("nonexistent_key")

            assert result is None

    def test_load_data_failure(self):
        """Test data loading failure"""
        config = StorageConfig(storage_type="file")

        with patch(
            "src.storage.manager.StorageManager._init_file_storage"
        ) as mock_init:
            mock_init.return_value = True

            manager = StorageManager(config)

            with patch("builtins.open", side_effect=Exception("Failed to load data")):
                with pytest.raises(StorageError, match="Failed to load data"):
                    manager.load_data("test_key")

    def test_delete_data_success(self):
        """Test successful data deletion"""
        config = StorageConfig(storage_type="file")

        with patch(
            "src.storage.manager.StorageManager._init_file_storage"
        ) as mock_init:
            mock_init.return_value = True

            manager = StorageManager(config)

            result = manager.delete_data("test_key")

            assert result is True

    def test_delete_data_not_found(self):
        """Test data deletion when data not found"""
        config = StorageConfig(storage_type="file")

        with patch(
            "src.storage.manager.StorageManager._init_file_storage"
        ) as mock_init:
            mock_init.return_value = True

            manager = StorageManager(config)

            result = manager.delete_data("nonexistent_key")

            assert result is False

    def test_delete_data_failure(self):
        """Test data deletion failure"""
        config = StorageConfig(storage_type="file")

        with patch(
            "src.storage.manager.StorageManager._init_file_storage"
        ) as mock_init:
            mock_init.return_value = True

            manager = StorageManager(config)

            with patch("os.remove", side_effect=Exception("Failed to delete data")):
                with pytest.raises(StorageError, match="Failed to delete data"):
                    manager.delete_data("test_key")

    def test_list_data_success(self):
        """Test successful data listing"""
        config = StorageConfig(storage_type="file")

        with patch(
            "src.storage.manager.StorageManager._init_file_storage"
        ) as mock_init:
            mock_init.return_value = True

            manager = StorageManager(config)

            with patch("os.listdir", return_value=["test_key1.json", "test_key2.json"]):
                result = manager.list_data()

                assert len(result) == 2
                assert "test_key1" in result
                assert "test_key2" in result

    def test_list_data_empty(self):
        """Test data listing when no data found"""
        config = StorageConfig(storage_type="file")

        with patch(
            "src.storage.manager.StorageManager._init_file_storage"
        ) as mock_init:
            mock_init.return_value = True

            manager = StorageManager(config)

            with patch("os.listdir", return_value=[]):
                result = manager.list_data()

                assert result == []

    def test_list_data_failure(self):
        """Test data listing failure"""
        config = StorageConfig(storage_type="file")

        with patch(
            "src.storage.manager.StorageManager._init_file_storage"
        ) as mock_init:
            mock_init.return_value = True

            manager = StorageManager(config)

            with patch("os.listdir", side_effect=Exception("Failed to list data")):
                with pytest.raises(StorageError, match="Failed to list data"):
                    manager.list_data()

    def test_backup_data_success(self):
        """Test successful data backup"""
        config = StorageConfig(storage_type="file", backup_enabled=True)

        with patch(
            "src.storage.manager.StorageManager._init_file_storage"
        ) as mock_init:
            mock_init.return_value = True

            manager = StorageManager(config)

            test_data = {"key": "value", "number": 42}

            with patch("shutil.copy2") as mock_copy:
                result = manager.backup_data("test_key", test_data)

                assert result is True
                mock_copy.assert_called_once()

    def test_backup_data_failure(self):
        """Test data backup failure"""
        config = StorageConfig(storage_type="file", backup_enabled=True)

        with patch(
            "src.storage.manager.StorageManager._init_file_storage"
        ) as mock_init:
            mock_init.return_value = True

            manager = StorageManager(config)

            test_data = {"key": "value", "number": 42}

            with patch("shutil.copy2", side_effect=Exception("Failed to backup data")):
                with pytest.raises(StorageError, match="Failed to backup data"):
                    manager.backup_data("test_key", test_data)

    def test_restore_data_success(self):
        """Test successful data restoration"""
        config = StorageConfig(storage_type="file", backup_enabled=True)

        with patch(
            "src.storage.manager.StorageManager._init_file_storage"
        ) as mock_init:
            mock_init.return_value = True

            manager = StorageManager(config)

            test_data = {"key": "value", "number": 42}

            with patch("shutil.copy2") as mock_copy:
                result = manager.restore_data("test_key", test_data)

                assert result is True
                mock_copy.assert_called_once()

    def test_restore_data_failure(self):
        """Test data restoration failure"""
        config = StorageConfig(storage_type="file", backup_enabled=True)

        with patch(
            "src.storage.manager.StorageManager._init_file_storage"
        ) as mock_init:
            mock_init.return_value = True

            manager = StorageManager(config)

            test_data = {"key": "value", "number": 42}

            with patch("shutil.copy2", side_effect=Exception("Failed to restore data")):
                with pytest.raises(StorageError, match="Failed to restore data"):
                    manager.restore_data("test_key", test_data)

    def test_encrypt_data_success(self):
        """Test successful data encryption"""
        config = StorageConfig(storage_type="file", encryption_enabled=True)

        with patch(
            "src.storage.manager.StorageManager._init_file_storage"
        ) as mock_init:
            mock_init.return_value = True

            manager = StorageManager(config)

            test_data = {"key": "value", "number": 42}

            with patch("src.storage.manager.Fernet") as mock_fernet:
                mock_fernet_instance = Mock()
                mock_fernet_instance.encrypt.return_value = b"encrypted_data"
                mock_fernet.return_value = mock_fernet_instance

                result = manager.encrypt_data(test_data)

                assert result == b"encrypted_data"
                mock_fernet_instance.encrypt.assert_called_once()

    def test_encrypt_data_failure(self):
        """Test data encryption failure"""
        config = StorageConfig(storage_type="file", encryption_enabled=True)

        with patch(
            "src.storage.manager.StorageManager._init_file_storage"
        ) as mock_init:
            mock_init.return_value = True

            manager = StorageManager(config)

            test_data = {"key": "value", "number": 42}

            with patch("src.storage.manager.Fernet") as mock_fernet:
                mock_fernet_instance = Mock()
                mock_fernet_instance.encrypt.side_effect = Exception(
                    "Failed to encrypt data"
                )
                mock_fernet.return_value = mock_fernet_instance

                with pytest.raises(StorageError, match="Failed to encrypt data"):
                    manager.encrypt_data(test_data)

    def test_decrypt_data_success(self):
        """Test successful data decryption"""
        config = StorageConfig(storage_type="file", encryption_enabled=True)

        with patch(
            "src.storage.manager.StorageManager._init_file_storage"
        ) as mock_init:
            mock_init.return_value = True

            manager = StorageManager(config)

            encrypted_data = b"encrypted_data"

            with patch("src.storage.manager.Fernet") as mock_fernet:
                mock_fernet_instance = Mock()
                mock_fernet_instance.decrypt.return_value = (
                    b'{"key": "value", "number": 42}'
                )
                mock_fernet.return_value = mock_fernet_instance

                result = manager.decrypt_data(encrypted_data)

                assert result == b'{"key": "value", "number": 42}'
                mock_fernet_instance.decrypt.assert_called_once()

    def test_decrypt_data_failure(self):
        """Test data decryption failure"""
        config = StorageConfig(storage_type="file", encryption_enabled=True)

        with patch(
            "src.storage.manager.StorageManager._init_file_storage"
        ) as mock_init:
            mock_init.return_value = True

            manager = StorageManager(config)

            encrypted_data = b"encrypted_data"

            with patch("src.storage.manager.Fernet") as mock_fernet:
                mock_fernet_instance = Mock()
                mock_fernet_instance.decrypt.side_effect = Exception(
                    "Failed to decrypt data"
                )
                mock_fernet.return_value = mock_fernet_instance

                with pytest.raises(StorageError, match="Failed to decrypt data"):
                    manager.decrypt_data(encrypted_data)

    def test_get_storage_info(self):
        """Test getting storage information"""
        config = StorageConfig(storage_type="file")

        with patch(
            "src.storage.manager.StorageManager._init_file_storage"
        ) as mock_init:
            mock_init.return_value = True

            manager = StorageManager(config)

            info = manager.get_storage_info()

            expected = {
                "storage_type": "file",
                "storage_path": config.storage_path,
                "backup_enabled": config.backup_enabled,
                "backup_interval": config.backup_interval,
                "encryption_enabled": config.encryption_enabled,
                "total_items": 0,
                "total_size": 0,
            }

            assert info == expected

    def test_get_storage_info_with_data(self):
        """Test getting storage information with data"""
        config = StorageConfig(storage_type="file")

        with patch(
            "src.storage.manager.StorageManager._init_file_storage"
        ) as mock_init:
            mock_init.return_value = True

            manager = StorageManager(config)

            with patch("os.listdir", return_value=["test_key1.json", "test_key2.json"]):
                with patch("os.path.getsize", side_effect=[100, 200]):
                    info = manager.get_storage_info()

                    expected = {
                        "storage_type": "file",
                        "storage_path": config.storage_path,
                        "backup_enabled": config.backup_enabled,
                        "backup_interval": config.backup_interval,
                        "encryption_enabled": config.encryption_enabled,
                        "total_items": 2,
                        "total_size": 300,
                    }

                    assert info == expected

    def test_get_storage_info_failure(self):
        """Test getting storage information failure"""
        config = StorageConfig(storage_type="file")

        with patch(
            "src.storage.manager.StorageManager._init_file_storage"
        ) as mock_init:
            mock_init.return_value = True

            manager = StorageManager(config)

            with patch(
                "os.listdir", side_effect=Exception("Failed to get storage info")
            ):
                with pytest.raises(StorageError, match="Failed to get storage info"):
                    manager.get_storage_info()

    def test_cleanup_storage_success(self):
        """Test successful storage cleanup"""
        config = StorageConfig(storage_type="file")

        with patch(
            "src.storage.manager.StorageManager._init_file_storage"
        ) as mock_init:
            mock_init.return_value = True

            manager = StorageManager(config)

            with patch("os.listdir", return_value=["test_key1.json", "test_key2.json"]):
                with patch("os.remove") as mock_remove:
                    result = manager.cleanup_storage()

                    assert result is True
                    assert mock_remove.call_count == 2

    def test_cleanup_storage_failure(self):
        """Test storage cleanup failure"""
        config = StorageConfig(storage_type="file")

        with patch(
            "src.storage.manager.StorageManager._init_file_storage"
        ) as mock_init:
            mock_init.return_value = True

            manager = StorageManager(config)

            with patch("os.listdir", return_value=["test_key1.json", "test_key2.json"]):
                with patch(
                    "os.remove", side_effect=Exception("Failed to cleanup storage")
                ):
                    with pytest.raises(StorageError, match="Failed to cleanup storage"):
                        manager.cleanup_storage()

    def test_context_manager(self):
        """Test manager as context manager"""
        config = StorageConfig(storage_type="file")

        with patch(
            "src.storage.manager.StorageManager._init_file_storage"
        ) as mock_init:
            mock_init.return_value = True

            with StorageManager(config) as manager:
                assert manager is not None
                assert manager.config is config
                assert manager.storage_type == "file"

    def test_context_manager_exception(self):
        """Test manager context manager with exception"""
        config = StorageConfig(storage_type="file")

        with patch(
            "src.storage.manager.StorageManager._init_file_storage"
        ) as mock_init:
            mock_init.return_value = True

            with pytest.raises(ValueError):
                with StorageManager(config) as manager:
                    assert manager.config is config
                    assert manager.storage_type == "file"
                    raise ValueError("Test exception")

    def test_validate_storage_success(self):
        """Test successful storage validation"""
        config = StorageConfig(storage_type="file")

        with patch(
            "src.storage.manager.StorageManager._init_file_storage"
        ) as mock_init:
            mock_init.return_value = True

            manager = StorageManager(config)

            result = manager.validate_storage()

            assert result is True

    def test_validate_storage_failure(self):
        """Test storage validation failure"""
        config = StorageConfig(storage_type="file")

        with patch(
            "src.storage.manager.StorageManager._init_file_storage"
        ) as mock_init:
            mock_init.return_value = False

            with pytest.raises(StorageError, match="Failed to validate storage"):
                StorageManager(config)

    def test_get_storage_stats(self):
        """Test getting storage statistics"""
        config = StorageConfig(storage_type="file")

        with patch(
            "src.storage.manager.StorageManager._init_file_storage"
        ) as mock_init:
            mock_init.return_value = True

            manager = StorageManager(config)

            with patch("os.listdir", return_value=["test_key1.json", "test_key2.json"]):
                with patch("os.path.getsize", side_effect=[100, 200]):
                    stats = manager.get_storage_stats()

                    expected = {
                        "total_items": 2,
                        "total_size": 300,
                        "average_size": 150,
                        "largest_item": "test_key2.json",
                        "smallest_item": "test_key1.json",
                    }

                    assert stats == expected

    def test_get_storage_stats_empty(self):
        """Test getting storage statistics when empty"""
        config = StorageConfig(storage_type="file")

        with patch(
            "src.storage.manager.StorageManager._init_file_storage"
        ) as mock_init:
            mock_init.return_value = True

            manager = StorageManager(config)

            with patch("os.listdir", return_value=[]):
                stats = manager.get_storage_stats()

                expected = {
                    "total_items": 0,
                    "total_size": 0,
                    "average_size": 0,
                    "largest_item": None,
                    "smallest_item": None,
                }

                assert stats == expected

    def test_get_storage_stats_failure(self):
        """Test getting storage statistics failure"""
        config = StorageConfig(storage_type="file")

        with patch(
            "src.storage.manager.StorageManager._init_file_storage"
        ) as mock_init:
            mock_init.return_value = True

            manager = StorageManager(config)

            with patch(
                "os.listdir", side_effect=Exception("Failed to get storage stats")
            ):
                with pytest.raises(StorageError, match="Failed to get storage stats"):
                    manager.get_storage_stats()

    def test_export_data_success(self):
        """Test successful data export"""
        config = StorageConfig(storage_type="file")

        with patch(
            "src.storage.manager.StorageManager._init_file_storage"
        ) as mock_init:
            mock_init.return_value = True

            manager = StorageManager(config)

            test_data = {"key": "value", "number": 42}

            with patch("builtins.open", create=True) as mock_open:
                mock_open.return_value.__enter__.return_value.write.return_value = None

                result = manager.export_data("test_key", test_data)

                assert result is True
                mock_open.assert_called_once()

    def test_export_data_failure(self):
        """Test data export failure"""
        config = StorageConfig(storage_type="file")

        with patch(
            "src.storage.manager.StorageManager._init_file_storage"
        ) as mock_init:
            mock_init.return_value = True

            manager = StorageManager(config)

            test_data = {"key": "value", "number": 42}

            with patch("builtins.open", side_effect=Exception("Failed to export data")):
                with pytest.raises(StorageError, match="Failed to export data"):
                    manager.export_data("test_key", test_data)

    def test_import_data_success(self):
        """Test successful data import"""
        config = StorageConfig(storage_type="file")

        with patch(
            "src.storage.manager.StorageManager._init_file_storage"
        ) as mock_init:
            mock_init.return_value = True

            manager = StorageManager(config)

            test_data = {"key": "value", "number": 42}

            with patch("builtins.open", create=True) as mock_open:
                mock_open.return_value.__enter__.return_value.read.return_value = (
                    json.dumps(test_data)
                )

                result = manager.import_data("test_key", test_data)

                assert result is True
                mock_open.assert_called_once()

    def test_import_data_failure(self):
        """Test data import failure"""
        config = StorageConfig(storage_type="file")

        with patch(
            "src.storage.manager.StorageManager._init_file_storage"
        ) as mock_init:
            mock_init.return_value = True

            manager = StorageManager(config)

            test_data = {"key": "value", "number": 42}

            with patch("builtins.open", side_effect=Exception("Failed to import data")):
                with pytest.raises(StorageError, match="Failed to import data"):
                    manager.import_data("test_key", test_data)

    def test_migrate_data_success(self):
        """Test successful data migration"""
        config = StorageConfig(storage_type="file")

        with patch(
            "src.storage.manager.StorageManager._init_file_storage"
        ) as mock_init:
            mock_init.return_value = True

            manager = StorageManager(config)

            test_data = {"key": "value", "number": 42}

            with patch("shutil.copy2") as mock_copy:
                result = manager.migrate_data("test_key", test_data)

                assert result is True
                mock_copy.assert_called_once()

    def test_migrate_data_failure(self):
        """Test data migration failure"""
        config = StorageConfig(storage_type="file")

        with patch(
            "src.storage.manager.StorageManager._init_file_storage"
        ) as mock_init:
            mock_init.return_value = True

            manager = StorageManager(config)

            test_data = {"key": "value", "number": 42}

            with patch("shutil.copy2", side_effect=Exception("Failed to migrate data")):
                with pytest.raises(StorageError, match="Failed to migrate data"):
                    manager.migrate_data("test_key", test_data)

    def test_optimize_storage_success(self):
        """Test successful storage optimization"""
        config = StorageConfig(storage_type="file")

        with patch(
            "src.storage.manager.StorageManager._init_file_storage"
        ) as mock_init:
            mock_init.return_value = True

            manager = StorageManager(config)

            with patch("os.listdir", return_value=["test_key1.json", "test_key2.json"]):
                with patch("os.remove") as mock_remove:
                    result = manager.optimize_storage()

                    assert result is True
                    assert mock_remove.call_count == 2

    def test_optimize_storage_failure(self):
        """Test storage optimization failure"""
        config = StorageConfig(storage_type="file")

        with patch(
            "src.storage.manager.StorageManager._init_file_storage"
        ) as mock_init:
            mock_init.return_value = True

            manager = StorageManager(config)

            with patch("os.listdir", return_value=["test_key1.json", "test_key2.json"]):
                with patch(
                    "os.remove", side_effect=Exception("Failed to optimize storage")
                ):
                    with pytest.raises(
                        StorageError, match="Failed to optimize storage"
                    ):
                        manager.optimize_storage()

    def test_get_storage_health(self):
        """Test getting storage health"""
        config = StorageConfig(storage_type="file")

        with patch(
            "src.storage.manager.StorageManager._init_file_storage"
        ) as mock_init:
            mock_init.return_value = True

            manager = StorageManager(config)

            health = manager.get_storage_health()

            expected = {
                "healthy": True,
                "storage_type": "file",
                "storage_path": config.storage_path,
                "backup_enabled": config.backup_enabled,
                "encryption_enabled": config.encryption_enabled,
                "total_items": 0,
                "total_size": 0,
                "last_backup": None,
                "last_optimization": None,
            }

            assert health == expected

    def test_get_storage_health_with_data(self):
        """Test getting storage health with data"""
        config = StorageConfig(storage_type="file")

        with patch(
            "src.storage.manager.StorageManager._init_file_storage"
        ) as mock_init:
            mock_init.return_value = True

            manager = StorageManager(config)

            with patch("os.listdir", return_value=["test_key1.json", "test_key2.json"]):
                with patch("os.path.getsize", side_effect=[100, 200]):
                    health = manager.get_storage_health()

                    expected = {
                        "healthy": True,
                        "storage_type": "file",
                        "storage_path": config.storage_path,
                        "backup_enabled": config.backup_enabled,
                        "encryption_enabled": config.encryption_enabled,
                        "total_items": 2,
                        "total_size": 300,
                        "last_backup": None,
                        "last_optimization": None,
                    }

                    assert health == expected

    def test_get_storage_health_failure(self):
        """Test getting storage health failure"""
        config = StorageConfig(storage_type="file")

        with patch(
            "src.storage.manager.StorageManager._init_file_storage"
        ) as mock_init:
            mock_init.return_value = False

            with pytest.raises(StorageError, match="Failed to get storage health"):
                StorageManager(config)
