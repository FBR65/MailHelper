"""
Tests for clustering engine module
"""

import pytest
import re
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

from src.clustering.engine import (
    ClusterConfig,
    Cluster,
    ClusteringEngine,
)
from src.clustering.preprocessing import TextPreprocessor, PreprocessingConfig
from src.core.exceptions import ClusteringError
from src.exchange.models import MailItem, MailSearchResult


class TestClusterConfig:
    """Test ClusterConfig class"""

    def test_default_values(self):
        """Test default configuration values"""
        config = ClusterConfig()

        assert config.algorithm == "lda"
        assert config.num_clusters == 10
        assert config.min_cluster_size == 2
        assert config.max_features == 1000
        assert config.subject_weight == 0.3
        assert config.body_weight == 0.7
        assert config.passes == 10
        assert config.iterations == 50
        assert config.random_state == 42
        assert config.alpha == "symmetric"
        assert config.eta == "symmetric"

    def test_custom_values(self):
        """Test custom configuration values"""
        config = ClusterConfig(
            algorithm="kmeans",
            num_clusters=5,
            min_cluster_size=3,
            max_features=500,
            subject_weight=0.4,
            body_weight=0.6,
            passes=20,
            iterations=100,
            random_state=123,
            alpha="asymmetric",
            eta="auto",
        )

        assert config.algorithm == "kmeans"
        assert config.num_clusters == 5
        assert config.min_cluster_size == 3
        assert config.max_features == 500
        assert config.subject_weight == 0.4
        assert config.body_weight == 0.6
        assert config.passes == 20
        assert config.iterations == 100
        assert config.random_state == 123
        assert config.alpha == "asymmetric"
        assert config.eta == "auto"

    def test_post_init_valid_weights(self):
        """Test post initialization with valid weights"""
        config = ClusterConfig(subject_weight=0.4, body_weight=0.6)

        assert config.subject_weight == 0.4
        assert config.body_weight == 0.6

    def test_post_init_invalid_subject_weight(self):
        """Test post initialization with invalid subject weight"""
        with pytest.raises(ValueError, match="Subject weight must be between 0 and 1"):
            ClusterConfig(subject_weight=1.5)

    def test_post_init_invalid_body_weight(self):
        """Test post initialization with invalid body weight"""
        with pytest.raises(ValueError, match="Body weight must be between 0 and 1"):
            ClusterConfig(body_weight=-0.1)

    def test_post_init_invalid_weight_sum(self):
        """Test post initialization with invalid weight sum"""
        with pytest.raises(
            ValueError, match=re.escape("Subject weight + body weight must equal 1.0")
        ):
            ClusterConfig(subject_weight=0.4, body_weight=0.5)


class TestCluster:
    """Test Cluster class"""

    def test_default_values(self):
        """Test default cluster values"""
        cluster = Cluster(
            cluster_id="test_cluster",
            mails=[],
            keywords=[],
            topic_distribution={},
            created_at="2023-01-01T00:00:00",
            updated_at="2023-01-01T00:00:00",
            size=0,
            avg_similarity=0.0,
        )

        assert cluster.cluster_id == "test_cluster"
        assert cluster.mails == []
        assert cluster.keywords == []
        assert cluster.topic_distribution == {}
        assert cluster.created_at == "2023-01-01T00:00:00"
        assert cluster.updated_at == "2023-01-01T00:00:00"
        assert cluster.size == 0
        assert cluster.avg_similarity == 0.0

    def test_to_dict_empty(self):
        """Test converting empty cluster to dictionary"""
        cluster = Cluster(
            cluster_id="test_cluster",
            mails=[],
            keywords=[],
            topic_distribution={},
            created_at="2023-01-01T00:00:00",
            updated_at="2023-01-01T00:00:00",
            size=0,
            avg_similarity=0.0,
        )

        result = cluster.to_dict()

        expected = {
            "cluster_id": "test_cluster",
            "mails": [],
            "keywords": [],
            "topic_distribution": {},
            "created_at": "2023-01-01T00:00:00",
            "updated_at": "2023-01-01T00:00:00",
            "size": 0,
            "avg_similarity": 0.0,
        }

        assert result == expected

    def test_to_dict_with_data(self):
        """Test converting cluster with data to dictionary"""
        # Mock mail items
        mock_mail1 = Mock()
        mock_mail1.to_dict.return_value = {"id": "mail1", "subject": "Test 1"}
        mock_mail2 = Mock()
        mock_mail2.to_dict.return_value = {"id": "mail2", "subject": "Test 2"}

        cluster = Cluster(
            cluster_id="test_cluster",
            mails=[mock_mail1, mock_mail2],
            keywords=["test", "example"],
            topic_distribution={"test": 0.5, "example": 0.5},
            created_at="2023-01-01T00:00:00",
            updated_at="2023-01-01T00:00:00",
            size=2,
            avg_similarity=0.8,
        )

        result = cluster.to_dict()

        expected = {
            "cluster_id": "test_cluster",
            "mails": [
                {"id": "mail1", "subject": "Test 1"},
                {"id": "mail2", "subject": "Test 2"},
            ],
            "keywords": ["test", "example"],
            "topic_distribution": {"test": 0.5, "example": 0.5},
            "created_at": "2023-01-01T00:00:00",
            "updated_at": "2023-01-01T00:00:00",
            "size": 2,
            "avg_similarity": 0.8,
        }

        assert result == expected

    def test_from_dict_empty(self):
        """Test creating cluster from empty dictionary"""
        data = {
            "cluster_id": "test_cluster",
            "mails": [],
            "keywords": [],
            "topic_distribution": {},
            "created_at": "2023-01-01T00:00:00",
            "updated_at": "2023-01-01T00:00:00",
            "size": 0,
            "avg_similarity": 0.0,
        }

        cluster = Cluster.from_dict(data)

        assert cluster.cluster_id == "test_cluster"
        assert cluster.mails == []
        assert cluster.keywords == []
        assert cluster.topic_distribution == {}
        assert cluster.created_at == "2023-01-01T00:00:00"
        assert cluster.updated_at == "2023-01-01T00:00:00"
        assert cluster.size == 0
        assert cluster.avg_similarity == 0.0

    def test_from_dict_with_data(self):
        """Test creating cluster from dictionary with data"""
        from datetime import datetime

        # Create proper MailItem data with required fields
        mail1_data = {
            "item_id": "mail1",
            "subject": "Test 1",
            "sender": "sender@example.com",
            "recipients": ["recipient@example.com"],
            "datetime_sent": "2023-01-01T00:00:00",
            "datetime_received": "2023-01-01T00:00:00",
            "body": "Test body 1",
        }

        mail2_data = {
            "item_id": "mail2",
            "subject": "Test 2",
            "sender": "sender@example.com",
            "recipients": ["recipient@example.com"],
            "datetime_sent": "2023-01-01T00:00:00",
            "datetime_received": "2023-01-01T00:00:00",
            "body": "Test body 2",
        }

        data = {
            "cluster_id": "test_cluster",
            "mails": [mail1_data, mail2_data],
            "keywords": ["test", "example"],
            "topic_distribution": {"test": 0.5, "example": 0.5},
            "created_at": "2023-01-01T00:00:00",
            "updated_at": "2023-01-01T00:00:00",
            "size": 2,
            "avg_similarity": 0.8,
        }

        cluster = Cluster.from_dict(data)

        assert cluster.cluster_id == "test_cluster"
        assert len(cluster.mails) == 2
        assert cluster.keywords == ["test", "example"]
        assert cluster.topic_distribution == {"test": 0.5, "example": 0.5}
        assert cluster.created_at == "2023-01-01T00:00:00"
        assert cluster.updated_at == "2023-01-01T00:00:00"
        assert cluster.size == 2
        assert cluster.avg_similarity == 0.8


class TestClusteringEngine:
    """Test ClusteringEngine class"""

    def test_init(self):
        """Test clustering engine initialization"""
        config = ClusterConfig()
        engine = ClusteringEngine(config)

        assert engine.config == config
        assert engine.preprocessor is not None
        assert engine.clusters == {}
        assert engine.dictionary is None
        assert engine.corpus is None
        assert engine.model is None
        assert engine.index is None
        assert engine.vocabulary == {}

    def test_init_with_custom_preprocessing_config(self):
        """Test clustering engine initialization with custom preprocessing config"""
        config = ClusterConfig()
        preprocessing_config = PreprocessingConfig(language="english")

        # The ClusteringEngine constructor only takes config, not preprocessing_config
        # We need to test this differently by mocking the internal preprocessor creation
        with patch("src.clustering.engine.TextPreprocessor") as mock_preprocessor_class:
            mock_preprocessor = Mock()
            mock_preprocessor.config = preprocessing_config
            mock_preprocessor_class.return_value = mock_preprocessor

            engine = ClusteringEngine(config)

            assert engine.config == config
            assert engine.preprocessor.config == preprocessing_config
            assert engine.clusters == {}
            assert engine.dictionary is None
            assert engine.corpus is None
            assert engine.model is None
            assert engine.index is None
            assert engine.vocabulary == {}

    def test_build_dictionary_success(self):
        """Test successful dictionary building"""
        config = ClusterConfig()
        engine = ClusteringEngine(config)

        # Mock mails
        mock_mail1 = Mock()
        mock_mail1.subject = "Test subject 1"
        mock_mail1.body = "Test body 1"
        mock_mail1.attachments = []

        mock_mail2 = Mock()
        mock_mail2.subject = "Test subject 2"
        mock_mail2.body = "Test body 2"
        mock_mail2.attachments = []

        mails = [mock_mail1, mock_mail2]

        # Mock preprocessor
        engine.preprocessor.preprocess_mails = Mock(
            return_value=[["test", "subject", "body"], ["test", "subject", "body"]]
        )

        with patch("src.clustering.engine.corpora.Dictionary") as mock_dictionary:
            mock_dict_instance = Mock()
            mock_dict_instance.id2token = {0: "test", 1: "subject", 2: "body"}
            mock_dictionary.return_value = mock_dict_instance

            # Test clustering to trigger dictionary creation
