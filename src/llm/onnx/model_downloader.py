"""
ONNX model downloader for MailHelper

Handles downloading and managing ONNX models from Hugging Face Hub.
"""

import logging
import hashlib
import shutil
from pathlib import Path
from typing import Optional, List, Dict, Any
from dataclasses import dataclass
from datetime import datetime

try:
    from huggingface_hub import hf_hub_download, HfApi
    from huggingface_hub.utils import RepositoryNotFoundError

    HUGGINGFACE_AVAILABLE = True
except ImportError:
    HUGGINGFACE_AVAILABLE = False

from .config import ONNXConfig
from ..core.exceptions import LLMError, ConfigurationError

logger = logging.getLogger(__name__)


@dataclass
class ModelInfo:
    """Information about a downloaded model"""

    name: str
    filename: str
    size: int
    hash: str
    download_date: datetime
    path: Path
    quantization: Optional[str] = None
    repo_id: Optional[str] = None


class ONNXModelDownloader:
    """Manages downloading and caching of ONNX models"""

    def __init__(self, config: ONNXConfig):
        self.config = config
        self.cache_dir = config.resolved_cache_dir
        self.cache_dir.mkdir(parents=True, exist_ok=True)

        # Initialize HuggingFace API if available
        self.hf_api = HfApi() if HUGGINGFACE_AVAILABLE else None

        logger.info(
            f"Initialized ONNX model downloader with cache dir: {self.cache_dir}"
        )

    def download_model(
        self, model_name: str = None, repo_id: str = None, force_download: bool = False
    ) -> Path:
        """
        Download an ONNX model from Hugging Face Hub

        Args:
            model_name: Name of the model (e.g., "Prince-1/Gemma-3-4B-IT-Onnx")
            repo_id: Repository ID (overrides model_name if provided)
            force_download: Force re-download even if model exists

        Returns:
            Path to the downloaded model file

        Raises:
            LLMError: If download fails
            ConfigurationError: If configuration is invalid
        """
        try:
            # Use provided parameters or fall back to config
            model_name = model_name or self.config.model_name
            repo_id = repo_id or self.config.repo_id or model_name

            if not HUGGINGFACE_AVAILABLE:
                raise LLMError(
                    "Hugging Face Hub is not available. Please install huggingface-hub."
                )

            logger.info(f"Downloading model: {model_name} from repo: {repo_id}")

            # Check if model already exists
            model_path = self._get_model_path(model_name)
            if model_path.exists() and not force_download:
                logger.info(f"Model already exists at: {model_path}")
                return model_path

            # Determine filename based on quantization
            filename = self.config.get_model_filename()

            # Download the model
            downloaded_path = Path(
                hf_hub_download(
                    repo_id=repo_id,
                    filename=filename,
                    cache_dir=str(self.cache_dir.parent),
                    resume_download=True,
                    local_files_only=False,
                )
            )

            # Move to expected location if needed
            if downloaded_path != model_path:
                shutil.move(str(downloaded_path), str(model_path))

            # Verify download
            if not model_path.exists():
                raise LLMError(f"Model download failed: {model_path} does not exist")

            # Calculate hash and create model info
            model_hash = self._calculate_file_hash(model_path)
            model_info = ModelInfo(
                name=model_name,
                filename=filename,
                size=model_path.stat().st_size,
                hash=model_hash,
                download_date=datetime.now(),
                path=model_path,
                quantization=self.config.quantization,
                repo_id=repo_id,
            )

            # Save model info
            self._save_model_info(model_info)

            logger.info(f"Successfully downloaded model: {model_name} to {model_path}")
            logger.info(f"Model size: {model_size_human_readable(model_info.size)}")

            # Cleanup old models if enabled
            if self.config.cleanup_old_models:
                self._cleanup_old_models()

            return model_path

        except RepositoryNotFoundError as e:
            error_msg = f"Model repository not found: {repo_id}"
            logger.error(error_msg)
            raise LLMError(error_msg) from e
        except Exception as e:
            error_msg = f"Failed to download model {model_name}: {str(e)}"
            logger.error(error_msg)
            raise LLMError(error_msg) from e

    def get_model_path(self, model_name: str = None) -> Optional[Path]:
        """
        Get the path to a locally cached model

        Args:
            model_name: Name of the model (uses config if not provided)

        Returns:
            Path to the model file or None if not found
        """
        model_name = model_name or self.config.model_name
        model_path = self._get_model_path(model_name)

        if model_path.exists():
            return model_path

        return None

    def list_cached_models(self) -> List[ModelInfo]:
        """
        List all cached models

        Returns:
            List of ModelInfo objects for cached models
        """
        model_infos = []

        # Look for model info files
        for info_file in self.cache_dir.glob("*.json"):
            try:
                model_info = self._load_model_info(info_file)
                if model_info.path.exists():
                    model_infos.append(model_info)
                else:
                    # Remove orphaned info file
                    info_file.unlink()
            except Exception as e:
                logger.warning(f"Failed to load model info from {info_file}: {e}")

        return sorted(model_infos, key=lambda x: x.download_date, reverse=True)

    def delete_model(self, model_name: str) -> bool:
        """
        Delete a cached model

        Args:
            model_name: Name of the model to delete

        Returns:
            True if model was deleted, False if not found
        """
        model_path = self._get_model_path(model_name)
        info_file = self.cache_dir / f"{model_name.replace('/', '_')}.json"

        deleted = False

        if model_path.exists():
            model_path.unlink()
            deleted = True
            logger.info(f"Deleted model: {model_name}")

        if info_file.exists():
            info_file.unlink()
            deleted = True

        return deleted

    def cleanup_old_models(self) -> int:
        """
        Clean up old models, keeping only the most recent ones

        Returns:
            Number of models deleted
        """
        if not self.config.cleanup_old_models:
            return 0

        model_infos = self.list_cached_models()
        keep_count = self.config.keep_models_count

        if len(model_infos) <= keep_count:
            return 0

        deleted_count = 0
        for model_info in model_infos[keep_count:]:
            if self.delete_model(model_info.name):
                deleted_count += 1

        return deleted_count

    def get_model_info(self, model_name: str = None) -> Optional[ModelInfo]:
        """
        Get information about a specific model

        Args:
            model_name: Name of the model (uses config if not provided)

        Returns:
            ModelInfo object or None if not found
        """
        model_name = model_name or self.config.model_name
        info_file = self.cache_dir / f"{model_name.replace('/', '_')}.json"

        if info_file.exists():
            try:
                return self._load_model_info(info_file)
            except Exception as e:
                logger.warning(f"Failed to load model info for {model_name}: {e}")

        return None

    def verify_model_integrity(self, model_name: str = None) -> bool:
        """
        Verify the integrity of a downloaded model

        Args:
            model_name: Name of the model to verify

        Returns:
            True if model is valid, False otherwise
        """
        model_info = self.get_model_info(model_name)
        if not model_info:
            return False

        model_path = model_info.path
        if not model_path.exists():
            return False

        # Calculate current hash
        current_hash = self._calculate_file_hash(model_path)

        # Compare with stored hash
        return current_hash == model_info.hash

    def _get_model_path(self, model_name: str) -> Path:
        """Get the expected path for a model file"""
        filename = self.config.get_model_filename()
        return self.cache_dir / filename

    def _calculate_file_hash(self, file_path: Path) -> str:
        """Calculate SHA256 hash of a file"""
        sha256_hash = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                sha256_hash.update(chunk)
        return sha256_hash.hexdigest()

    def _save_model_info(self, model_info: ModelInfo) -> None:
        """Save model information to a JSON file"""
        import json

        info_file = self.cache_dir / f"{model_info.name.replace('/', '_')}.json"
        info_data = {
            "name": model_info.name,
            "filename": model_info.filename,
            "size": model_info.size,
            "hash": model_info.hash,
            "download_date": model_info.download_date.isoformat(),
            "quantization": model_info.quantization,
            "repo_id": model_info.repo_id,
        }

        with open(info_file, "w", encoding="utf-8") as f:
            json.dump(info_data, f, indent=2, ensure_ascii=False)

    def _load_model_info(self, info_file: Path) -> ModelInfo:
        """Load model information from a JSON file"""
        import json

        with open(info_file, "r", encoding="utf-8") as f:
            info_data = json.load(f)

        return ModelInfo(
            name=info_data["name"],
            filename=info_data["filename"],
            size=info_data["size"],
            hash=info_data["hash"],
            download_date=datetime.fromisoformat(info_data["download_date"]),
            path=self.cache_dir / info_data["filename"],
            quantization=info_data.get("quantization"),
            repo_id=info_data.get("repo_id"),
        )

    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        model_infos = self.list_cached_models()
        total_size = sum(info.size for info in model_infos)

        return {
            "cache_directory": str(self.cache_dir),
            "total_models": len(model_infos),
            "total_size_bytes": total_size,
            "total_size_human": model_size_human_readable(total_size),
            "models": [
                {
                    "name": info.name,
                    "size": info.size,
                    "size_human": model_size_human_readable(info.size),
                    "download_date": info.download_date.isoformat(),
                    "quantization": info.quantization,
                }
                for info in model_infos
            ],
        }


def model_size_human_readable(size_bytes: int) -> str:
    """Convert size in bytes to human readable format"""
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if size_bytes < 1024.0:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.1f} PB"
