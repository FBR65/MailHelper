"""
Storage manager for MailHelper
"""

import json
import pickle
from pathlib import Path
from typing import Dict, List, Optional, Any, Union
from datetime import datetime
import logging

from .credentials import CredentialManager
from ..core.exceptions import StorageError

logger = logging.getLogger(__name__)


class ClusterStorage:
    """Storage for clustered mail data"""

    def __init__(self, storage_path: Path):
        self.storage_path = storage_path / "clusters"
        self.storage_path.mkdir(parents=True, exist_ok=True)
        self.clusters_file = self.storage_path / "clusters.json"
        self.metadata_file = self.storage_path / "metadata.json"

        self.clusters: Dict[str, Any] = {}
        self.metadata: Dict[str, Any] = {}

        self._load_data()

    def _load_data(self) -> None:
        """Load cluster data from files"""
        try:
            # Load clusters
            if self.clusters_file.exists():
                with open(self.clusters_file, "r", encoding="utf-8") as f:
                    self.clusters = json.load(f)

            # Load metadata
            if self.metadata_file.exists():
                with open(self.metadata_file, "r", encoding="utf-8") as f:
                    self.metadata = json.load(f)

        except Exception as e:
            raise StorageError(f"Failed to load cluster data: {str(e)}")

    def _save_data(self) -> None:
        """Save cluster data to files"""
        try:
            # Save clusters
            with open(self.clusters_file, "w", encoding="utf-8") as f:
                json.dump(self.clusters, f, indent=2, ensure_ascii=False)

            # Save metadata
            with open(self.metadata_file, "w", encoding="utf-8") as f:
                json.dump(self.metadata, f, indent=2, ensure_ascii=False)

        except Exception as e:
            raise StorageError(f"Failed to save cluster data: {str(e)}")

    def add_cluster(self, cluster_id: str, cluster_data: Dict[str, Any]) -> None:
        """Add or update cluster"""
        try:
            self.clusters[cluster_id] = cluster_data
            self.metadata[cluster_id] = {
                "created_at": datetime.now().isoformat(),
                "updated_at": datetime.now().isoformat(),
                "mail_count": len(cluster_data.get("mails", [])),
                "keywords": cluster_data.get("keywords", []),
            }
            self._save_data()

        except Exception as e:
            raise StorageError(f"Failed to add cluster: {str(e)}")

    def get_cluster(self, cluster_id: str) -> Optional[Dict[str, Any]]:
        """Get cluster by ID"""
        return self.clusters.get(cluster_id)

    def get_all_clusters(self) -> Dict[str, Dict[str, Any]]:
        """Get all clusters"""
        return self.clusters.copy()

    def remove_cluster(self, cluster_id: str) -> bool:
        """Remove cluster by ID"""
        try:
            if cluster_id in self.clusters:
                del self.clusters[cluster_id]
                if cluster_id in self.metadata:
                    del self.metadata[cluster_id]
                self._save_data()
                return True
            return False

        except Exception as e:
            raise StorageError(f"Failed to remove cluster: {str(e)}")

    def get_cluster_metadata(self, cluster_id: str) -> Optional[Dict[str, Any]]:
        """Get cluster metadata"""
        return self.metadata.get(cluster_id)

    def get_all_metadata(self) -> Dict[str, Dict[str, Any]]:
        """Get all cluster metadata"""
        return self.metadata.copy()

    def get_cluster_ids(self) -> List[str]:
        """Get all cluster IDs"""
        return list(self.clusters.keys())

    def get_cluster_stats(self) -> Dict[str, Any]:
        """Get cluster statistics"""
        try:
            total_clusters = len(self.clusters)
            total_mails = sum(
                meta.get("mail_count", 0) for meta in self.metadata.values()
            )

            return {
                "total_clusters": total_clusters,
                "total_mails": total_mails,
                "average_mails_per_cluster": total_mails / total_clusters
                if total_clusters > 0
                else 0,
                "last_updated": max(
                    (meta.get("updated_at", "") for meta in self.metadata.values()),
                    default="",
                ),
            }

        except Exception as e:
            raise StorageError(f"Failed to get cluster stats: {str(e)}")

    def clear_all_clusters(self) -> None:
        """Clear all clusters"""
        try:
            self.clusters.clear()
            self.metadata.clear()
            self._save_data()
        except Exception as e:
            raise StorageError(f"Failed to clear clusters: {str(e)}")


class CacheStorage:
    """Storage for temporary data and cache"""

    def __init__(self, storage_path: Path):
        self.storage_path = storage_path / "cache"
        self.storage_path.mkdir(parents=True, exist_ok=True)

    def save_cache(self, key: str, data: Any, ttl: Optional[int] = None) -> None:
        """Save data to cache"""
        try:
            cache_file = self.storage_path / f"{key}.cache"

            cache_data = {
                "data": data,
                "created_at": datetime.now().isoformat(),
                "ttl": ttl,
            }

            with open(cache_file, "wb") as f:
                pickle.dump(cache_data, f)

        except Exception as e:
            raise StorageError(f"Failed to save cache: {str(e)}")

    def load_cache(self, key: str) -> Optional[Any]:
        """Load data from cache"""
        try:
            cache_file = self.storage_path / f"{key}.cache"

            if not cache_file.exists():
                return None

            with open(cache_file, "rb") as f:
                cache_data = pickle.load(f)

            # Check TTL
            if cache_data.get("ttl"):
                created_at = datetime.fromisoformat(cache_data["created_at"])
                if (datetime.now() - created_at).total_seconds() > cache_data["ttl"]:
                    cache_file.unlink()
                    return None

            return cache_data["data"]

        except Exception as e:
            raise StorageError(f"Failed to load cache: {str(e)}")

    def clear_cache(self, key: Optional[str] = None) -> None:
        """Clear cache"""
        try:
            if key:
                cache_file = self.storage_path / f"{key}.cache"
                if cache_file.exists():
                    cache_file.unlink()
            else:
                for cache_file in self.storage_path.glob("*.cache"):
                    cache_file.unlink()

        except Exception as e:
            raise StorageError(f"Failed to clear cache: {str(e)}")


class StorageManager:
    """Main storage manager"""

    def __init__(self, storage_config):
        self.storage_config = storage_config
        self.base_path = storage_config.get_resolved_base_path()

        # Initialize storage components
        self.credential_manager = CredentialManager(
            storage_config.get_credential_path()
        )
        self.cluster_storage = ClusterStorage(storage_config.get_cluster_path())
        self.cache_storage = CacheStorage(storage_config.get_cluster_path())

        logger.info("Storage manager initialized")

    def get_credential_manager(self) -> CredentialManager:
        """Get credential manager"""
        return self.credential_manager

    def get_cluster_storage(self) -> ClusterStorage:
        """Get cluster storage"""
        return self.cluster_storage

    def get_cache_storage(self) -> CacheStorage:
        """Get cache storage"""
        return self.cache_storage

    def save_all(self) -> None:
        """Save all data"""
        try:
            # Data is automatically saved when modified
            logger.info("All data saved")
        except Exception as e:
            raise StorageError(f"Failed to save all data: {str(e)}")

    def cleanup(self) -> None:
        """Cleanup old data and cache"""
        try:
            # Clear expired cache
            self.cache_storage.clear_cache()

            logger.info("Cleanup completed")
        except Exception as e:
            raise StorageError(f"Failed to cleanup: {str(e)}")

    def get_storage_stats(self) -> Dict[str, Any]:
        """Get storage statistics"""
        try:
            cluster_stats = self.cluster_storage.get_cluster_stats()

            return {
                "cluster_stats": cluster_stats,
                "base_path": str(self.base_path),
                "credential_count": len(
                    self.credential_manager.get_credential_emails()
                ),
            }

        except Exception as e:
            raise StorageError(f"Failed to get storage stats: {str(e)}")

    def export_data(self, export_path: Path) -> None:
        """Export all data"""
        try:
            export_data = {
                "exported_at": datetime.now().isoformat(),
                "clusters": self.cluster_storage.get_all_clusters(),
                "metadata": self.cluster_storage.get_all_metadata(),
                "credentials_info": {
                    email: self.credential_manager.get_credential_info(email)
                    for email in self.credential_manager.get_credential_emails()
                },
            }

            with open(export_path, "w", encoding="utf-8") as f:
                json.dump(export_data, f, indent=2, ensure_ascii=False)

        except Exception as e:
            raise StorageError(f"Failed to export data: {str(e)}")

    def import_data(self, import_path: Path) -> None:
        """Import data"""
        try:
            with open(import_path, "r", encoding="utf-8") as f:
                import_data = json.load(f)

            # Import clusters
            if "clusters" in import_data:
                for cluster_id, cluster_data in import_data["clusters"].items():
                    self.cluster_storage.add_cluster(cluster_id, cluster_data)

            # Import credentials info (read-only)
            # Note: Actual credential data cannot be imported due to encryption

            logger.info("Data imported successfully")

        except Exception as e:
            raise StorageError(f"Failed to import data: {str(e)}")
