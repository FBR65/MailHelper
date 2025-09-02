"""
Tests for clustering components
"""

import unittest
import pytest
import tempfile
import shutil
import json
import logging
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

# Logging für Debugging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)
from datetime import datetime, timezone
from typing import List, Dict, Any
from src.clustering.engine import ClusteringEngine, TextPreprocessor
from src.clustering.models import Cluster, ClusterConfig, PreprocessingConfig
from src.exchange.models import MailItem, EmailAddress
from src.core.exceptions import ClusteringError


class TestClusterConfig(unittest.TestCase):
    """Test ClusterConfig"""

    def test_default_config(self):
        """Test default configuration"""
        config = ClusterConfig()
        self.assertEqual(config.subject_weight, 0.3)
        self.assertEqual(config.body_weight, 0.7)
        self.assertEqual(config.min_cluster_size, 2)
        self.assertEqual(config.max_features, 1000)

    def test_validate_weights(self):
        """Test weight validation"""
        # Valid weights
        config1 = ClusterConfig(subject_weight=0.5, body_weight=0.5)
        self.assertEqual(config1.subject_weight, 0.5)
        self.assertEqual(config1.body_weight, 0.5)

        # Invalid weights
        with pytest.raises(ValueError):
            ClusterConfig(subject_weight=1.5, body_weight=0.5)

        with pytest.raises(ValueError):
            ClusterConfig(subject_weight=0.5, body_weight=-0.1)

        # Weights don't sum to 1.0
        with pytest.raises(ValueError):
            ClusterConfig(subject_weight=0.4, body_weight=0.5)


class TestCluster(unittest.TestCase):
    """Test Cluster dataclass"""

    def setUp(self):
        """Setup test environment"""
        logger = logging.getLogger(__name__)
        logger.debug("Starting setup_method for TestCluster")

        try:
            self.test_mail = MailItem(
                item_id="test_mail_1",
                subject="Test Subject",
                sender=EmailAddress(email="test@example.com"),
                recipients=[EmailAddress(email="recipient@example.com")],
                datetime_sent=datetime(2023, 1, 1, 9, 0, 0, tzinfo=timezone.utc),
                datetime_received=datetime(2023, 1, 1, 10, 0, 0, tzinfo=timezone.utc),
                body="Test body content",
            )
            logger.debug("Test mail created successfully")
        except Exception as e:
            logger.error(f"Failed to create test mail: {e}")
            raise

    def test_cluster_basic(self):
        """Test basic cluster"""
        logger = logging.getLogger(__name__)
        logger.debug("Running test_cluster_basic")

        try:
            cluster = Cluster(
                cluster_id="test_cluster",
                mails=[self.test_mail],
                keywords=["test", "example"],
                topic_distribution={"topic_1": 0.8, "topic_2": 0.2},
                created_at="2023-01-01T10:00:00",
                updated_at="2023-01-01T10:00:00",
                size=1,
                avg_similarity=0.8,
            )
            logger.debug("Cluster created successfully")

            logger.debug(f"Cluster ID: {cluster.cluster_id}")
            logger.debug(f"Cluster mails count: {len(cluster.mails)}")
            logger.debug(f"Cluster keywords: {cluster.keywords}")

            self.assertEqual(cluster.cluster_id, "test_cluster")
            self.assertEqual(len(cluster.mails), 1)
            self.assertEqual(cluster.mails[0], self.test_mail)
            self.assertEqual(cluster.keywords, ["test", "example"])
            self.assertEqual(
                cluster.topic_distribution, {"topic_1": 0.8, "topic_2": 0.2}
            )
            self.assertEqual(cluster.created_at, "2023-01-01T10:00:00")
            self.assertEqual(cluster.updated_at, "2023-01-01T10:00:00")
            self.assertEqual(cluster.size, 1)
            self.assertEqual(cluster.avg_similarity, 0.8)
            logger.debug("test_cluster_basic passed")

        except Exception as e:
            logger.error(f"test_cluster_basic failed: {e}")
            logger.error(f"Error type: {type(e)}")
            raise
