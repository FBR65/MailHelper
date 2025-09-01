"""
Tests for clustering engine and preprocessing
"""

import pytest
import tempfile
import shutil
import json
import numpy as np
from pathlib import Path
from datetime import datetime
from unittest.mock import Mock, patch, MagicMock
from dataclasses import asdict

from src.clustering.engine import ClusterConfig, Cluster, ClusteringEngine
from src.clustering.preprocessing import PreprocessingConfig, TextPreprocessor
from src.exchange.models import MailItem
from src.core.exceptions import ClusteringError


class TestClusterConfig:
    """Test ClusterConfig dataclass"""

    def test_cluster_config_basic(self):
        """Test basic cluster config"""
        config = ClusterConfig(
            algorithm="lda",
            num_clusters=10,
            min_cluster_size=2,
            max_features=1000,
            subject_weight=0.3,
            body_weight=0.7,
            passes=10,
            iterations=50,
            random_state=42,
            alpha="symmetric",
            eta="symmetric",
        )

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

    def test_cluster_config_defaults(self):
        """Test cluster config with defaults"""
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

    def test_cluster_config_validation_weights(self):
        """Test weight validation"""
        # Valid weights
        config = ClusterConfig(subject_weight=0.3, body_weight=0.7)
        assert config.subject_weight == 0.3
        assert config.body_weight == 0.7

        # Valid boundary values
        config = ClusterConfig(subject_weight=0.0, body_weight=1.0)
        assert config.subject_weight == 0.0
        assert config.body_weight == 1.0

        config = ClusterConfig(subject_weight=1.0, body_weight=0.0)
        assert config.subject_weight == 1.0
        assert config.body_weight == 0.0

        # Invalid subject weight
        with pytest.raises(ValueError, match="Subject weight must be between 0 and 1"):
            ClusterConfig(subject_weight=-0.1, body_weight=0.7)

        with pytest.raises(ValueError, match="Subject weight must be between 0 and 1"):
            ClusterConfig(subject_weight=1.1, body_weight=0.7)

        # Invalid body weight
        with pytest.raises(ValueError, match="Body weight must be between 0 and 1"):
            ClusterConfig(subject_weight=0.3, body_weight=-0.1)

        with pytest.raises(ValueError, match="Body weight must be between 0 and 1"):
            ClusterConfig(subject_weight=0.3, body_weight=1.1)

        # Invalid weight sum
        with pytest.raises(
            ValueError, match="Subject weight + body weight must equal 1.0"
        ):
            ClusterConfig(subject_weight=0.3, body_weight=0.6)

        with pytest.raises(
            ValueError, match="Subject weight + body weight must equal 1.0"
        ):
            ClusterConfig(subject_weight=0.4, body_weight=0.7)


class TestCluster:
    """Test Cluster dataclass"""

    def setup_method(self):
        """Setup test environment"""
        self.test_mail = MailItem(
            item_id="test_mail_1",
            subject="Test Subject",
            body="Test body content",
            sender="test@example.com",
            recipients=["recipient@example.com"],
            datetime_received=datetime(2023, 1, 1, 10, 0, 0),
            has_attachments=False,
        )

    def test_cluster_basic(self):
        """Test basic cluster"""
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

        assert cluster.cluster_id == "test_cluster"
        assert len(cluster.mails) == 1
        assert cluster.mails[0] == self.test_mail
        assert cluster.keywords == ["test", "example"]
        assert cluster.topic_distribution == {"topic_1": 0.8, "topic_2": 0.2}
        assert cluster.created_at == "2023-01-01T10:00:00"
        assert cluster.updated_at == "2023-01-01T10:00:00"
        assert cluster.size == 1
        assert cluster.avg_similarity == 0.8

    def test_to_dict(self):
        """Test converting to dictionary"""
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

        cluster_dict = cluster.to_dict()

        assert cluster_dict["cluster_id"] == "test_cluster"
        assert len(cluster_dict["mails"]) == 1
        assert cluster_dict["keywords"] == ["test", "example"]
        assert cluster_dict["topic_distribution"] == {"topic_1": 0.8, "topic_2": 0.2}
        assert cluster_dict["created_at"] == "2023-01-01T10:00:00"
        assert cluster_dict["updated_at"] == "2023-01-01T10:00:00"
        assert cluster_dict["size"] == 1
        assert cluster_dict["avg_similarity"] == 0.8

    def test_from_dict(self):
        """Test creating from dictionary"""
        data = {
            "cluster_id": "test_cluster",
            "mails": [self.test_mail.to_dict()],
            "keywords": ["test", "example"],
            "topic_distribution": {"topic_1": 0.8, "topic_2": 0.2},
            "created_at": "2023-01-01T10:00:00",
            "updated_at": "2023-01-01T10:00:00",
            "size": 1,
            "avg_similarity": 0.8,
        }

        cluster = Cluster.from_dict(data)

        assert cluster.cluster_id == "test_cluster"
        assert len(cluster.mails) == 1
        assert cluster.mails[0].item_id == self.test_mail.item_id
        assert cluster.keywords == ["test", "example"]
        assert cluster.topic_distribution == {"topic_1": 0.8, "topic_2": 0.2}
        assert cluster.created_at == "2023-01-01T10:00:00"
        assert cluster.updated_at == "2023-01-01T10:00:00"
        assert cluster.size == 1
        assert cluster.avg_similarity == 0.8


class TestPreprocessingConfig:
    """Test PreprocessingConfig dataclass"""

    def test_preprocessing_config_basic(self):
        """Test basic preprocessing config"""
        config = PreprocessingConfig(
            lowercase=True,
            remove_punctuation=True,
            remove_numbers=False,
            remove_stopwords=True,
            remove_emails=True,
            remove_urls=True,
            remove_html=True,
            min_word_length=2,
            max_word_length=50,
            language="german",
            custom_stopwords={"custom", "words"},
            stemming=False,
            lemmatization=False,
        )

        assert config.lowercase is True
        assert config.remove_punctuation is True
        assert config.remove_numbers is False
        assert config.remove_stopwords is True
        assert config.remove_emails is True
        assert config.remove_urls is True
        assert config.remove_html is True
        assert config.min_word_length == 2
        assert config.max_word_length == 50
        assert config.language == "german"
        assert config.custom_stopwords == {"custom", "words"}
        assert config.stemming is False
        assert config.lemmatization is False

    def test_preprocessing_config_defaults(self):
        """Test preprocessing config with defaults"""
        config = PreprocessingConfig()

        assert config.lowercase is True
        assert config.remove_punctuation is True
        assert config.remove_numbers is False
        assert config.remove_stopwords is True
        assert config.remove_emails is True
        assert config.remove_urls is True
        assert config.remove_html is True
        assert config.min_word_length == 2
        assert config.max_word_length == 50
        assert config.language == "german"
        assert config.custom_stopwords is None
        assert config.stemming is False
        assert config.lemmatization is False


class TestTextPreprocessor:
    """Test TextPreprocessor"""

    def setup_method(self):
        """Setup test environment"""
        self.config = PreprocessingConfig()
        self.preprocessor = TextPreprocessor(self.config)

    def test_init(self):
        """Test initialization"""
        assert self.preprocessor.config == self.config
        assert isinstance(self.preprocessor.stopwords, set)
        assert len(self.preprocessor.stopwords) > 0

    def test_init_with_custom_stopwords(self):
        """Test initialization with custom stopwords"""
        config = PreprocessingConfig(custom_stopwords={"custom", "stopwords"})
        preprocessor = TextPreprocessor(config)

        assert "custom" in preprocessor.stopwords
        assert "stopwords" in preprocessor.stopwords

    def test_load_stopwords_german(self):
        """Test loading German stopwords"""
        config = PreprocessingConfig(language="german")
        preprocessor = TextPreprocessor(config)

        assert "und" in preprocessor.stopwords
        assert "oder" in preprocessor.stopwords
        assert "aber" in preprocessor.stopwords
        assert "der" in preprocessor.stopwords
        assert "die" in preprocessor.stopwords

    def test_load_stopwords_english(self):
        """Test loading English stopwords"""
        config = PreprocessingConfig(language="english")
        preprocessor = TextPreprocessor(config)

        assert "and" in preprocessor.stopwords
        assert "or" in preprocessor.stopwords
        assert "but" in preprocessor.stopwords
        assert "the" in preprocessor.stopwords
        assert "a" in preprocessor.stopwords

    def test_preprocess_text_basic(self):
        """Test basic text preprocessing"""
        text = "Das ist ein Test-Text mit Umlauten: ä, ö, ü und ß."
        tokens = self.preprocessor.preprocess_text(text)

        assert isinstance(tokens, list)
        assert len(tokens) > 0
        assert "test" in tokens
        assert "text" in tokens
        assert "umlauten" in tokens

    def test_preprocess_text_with_html(self):
        """Test text preprocessing with HTML"""
        config = PreprocessingConfig(remove_html=True)
        preprocessor = TextPreprocessor(config)

        text = "<p>Dies ist ein <b>Test</b> mit HTML-Tags.</p>"
        tokens = preprocessor.preprocess_text(text)

        assert "dies" in tokens
        assert "test" in tokens
        assert "html" in tokens
        assert "<p>" not in tokens
        assert "<b>" not in tokens

    def test_preprocess_text_with_emails(self):
        """Test text preprocessing with emails"""
        config = PreprocessingConfig(remove_emails=True)
        preprocessor = TextPreprocessor(config)

        text = "Kontaktieren Sie bitte test@example.com oder support@company.de"
        tokens = preprocessor.preprocess_text(text)

        assert "kontaktieren" in tokens
        assert "bitte" in tokens
        assert "test@example.com" not in tokens
        assert "support@company.de" not in tokens

    def test_preprocess_text_with_urls(self):
        """Test text preprocessing with URLs"""
        config = PreprocessingConfig(remove_urls=True)
        preprocessor = TextPreprocessor(config)

        text = "Besuchen Sie https://www.example.com oder http://test.org"
        tokens = preprocessor.preprocess_text(text)

        assert "besuchen" in tokens
        assert "sie" in tokens
        assert "https://www.example.com" not in tokens
        assert "http://test.org" not in tokens

    def test_preprocess_text_with_numbers(self):
        """Test text preprocessing with numbers"""
        config = PreprocessingConfig(remove_numbers=True)
        preprocessor = TextPreprocessor(config)

        text = "Die Nummer 12345 und 98765 sind Testnummern."
        tokens = preprocessor.preprocess_text(text)

        assert "nummer" in tokens
        assert "testnummern" in tokens
        assert "12345" not in tokens
        assert "98765" not in tokens

    def test_preprocess_text_with_punctuation(self):
        """Test text preprocessing with punctuation"""
        config = PreprocessingConfig(remove_punctuation=True)
        preprocessor = TextPreprocessor(config)

        text = "Das ist ein Test! Mit viel: Satzzeichen...?"
        tokens = preprocessor.preprocess_text(text)

        assert "das" in tokens
        assert "test" in tokens
        assert "satzzeichen" in tokens
        assert "!" not in tokens
        assert ":" not in tokens
        assert "." not in tokens
        assert "?" not in tokens

    def test_preprocess_text_case_sensitivity(self):
        """Test text preprocessing case sensitivity"""
        config = PreprocessingConfig(lowercase=True)
        preprocessor = TextPreprocessor(config)

        text = "Das ist ein TEST mit Groß- und Kleinschreibung."
        tokens = preprocessor.preprocess_text(text)

        assert "das" in tokens
        assert "ist" in tokens
        assert "ein" in tokens
        assert "test" in tokens  # Should be lowercase
        assert "kleinschreibung" in tokens

    def test_preprocess_text_token_filtering(self):
        """Test text preprocessing token filtering"""
        config = PreprocessingConfig(min_word_length=3, max_word_length=10)
        preprocessor = TextPreprocessor(config)

        text = "a bc defghijkl mn opqrstuvwxyz"
        tokens = preprocessor.preprocess_text(text)

        assert "bc" not in tokens  # Too short
        assert "defghijkl" not in tokens  # Too long
        assert "mn" in tokens
        assert "opqrstuvwxyz" not in tokens  # Too long

    def test_preprocess_text_stopwords(self):
        """Test text preprocessing with stopwords"""
        config = PreprocessingConfig(remove_stopwords=True)
        preprocessor = TextPreprocessor(config)

        text = "Das ist ein Test mit vielen Stopwords."
        tokens = preprocessor.preprocess_text(text)

        assert "test" in tokens
        assert "vielen" in tokens
        assert "stopwords" in tokens
        assert "das" not in tokens  # Stopword
        assert "ist" not in tokens  # Stopword
        assert "ein" not in tokens  # Stopword

    def test_preprocess_mail(self):
        """Test mail preprocessing"""
        mail = MailItem(
            item_id="test_mail",
            subject="Wichtiger Betreff",
            body="Das ist der Body der E-Mail mit wichtigen Informationen.",
            sender="sender@example.com",
            recipients=["recipient@example.com"],
            datetime_received=datetime(2023, 1, 1, 10, 0, 0),
            has_attachments=False,
        )

        tokens = self.preprocessor.preprocess_mail(
            mail, subject_weight=0.3, body_weight=0.7
        )

        assert isinstance(tokens, list)
        assert len(tokens) > 0
        assert "wichtig" in tokens  # From subject
        assert "betreff" in tokens  # From subject
        assert "body" in tokens  # From body
        assert "email" in tokens  # From body
        assert "informationen" in tokens  # From body

    def test_preprocess_mails(self):
        """Test multiple mail preprocessing"""
        mail1 = MailItem(
            item_id="mail1",
            subject="Erster Betreff",
            body="Erster Body Text",
            sender="sender1@example.com",
            recipients=["recipient1@example.com"],
            datetime_received=datetime(2023, 1, 1, 10, 0, 0),
            has_attachments=False,
        )

        mail2 = MailItem(
            item_id="mail2",
            subject="Zweiter Betreff",
            body="Zweiter Body Text",
            sender="sender2@example.com",
            recipients=["recipient2@example.com"],
            datetime_received=datetime(2023, 1, 1, 11, 0, 0),
            has_attachments=False,
        )

        processed_mails = self.preprocessor.preprocess_mails([mail1, mail2])

        assert isinstance(processed_mails, list)
        assert len(processed_mails) == 2
        assert isinstance(processed_mails[0], list)
        assert isinstance(processed_mails[1], list)
        assert len(processed_mails[0]) > 0
        assert len(processed_mails[1]) > 0

    def test_extract_keywords(self):
        """Test keyword extraction"""
        tokens = ["test", "example", "test", "keyword", "example", "test", "mail"]

        keywords = self.preprocessor.extract_keywords(tokens, top_k=3)

        assert isinstance(keywords, list)
        assert len(keywords) <= 3
        assert "test" in keywords  # Most frequent
        assert "example" in keywords  # Second most frequent
        assert "keyword" in keywords or "mail" in keywords  # Third most frequent

    def test_get_vocabulary(self):
        """Test vocabulary creation"""
        processed_mails = [
            ["test", "example", "mail"],
            ["example", "keyword", "test"],
            ["mail", "content", "text"],
        ]

        vocabulary = self.preprocessor.get_vocabulary(processed_mails)

        assert isinstance(vocabulary, dict)
        assert "test" in vocabulary
        assert "example" in vocabulary
        assert "mail" in vocabulary
        assert "keyword" in vocabulary
        assert "content" in vocabulary
        assert "text" in vocabulary
        assert len(vocabulary) == 6  # Unique tokens

    def test_get_statistics(self):
        """Test statistics calculation"""
        processed_mails = [
            ["test", "example", "mail"],
            ["example", "keyword", "test"],
            ["mail", "content", "text"],
        ]

        stats = self.preprocessor.get_statistics(processed_mails)

        assert isinstance(stats, dict)
        assert stats["total_mails"] == 3
        assert stats["total_tokens"] == 9
        assert stats["avg_tokens_per_mail"] == 3.0
        assert stats["vocabulary_size"] == 6
        assert stats["avg_unique_tokens_per_mail"] > 0

    def test_remove_html_tags(self):
        """Test HTML tag removal"""
        text = "<p>Dies ist ein <b>Test</b> mit <a href='test'>Links</a>.</p>"
        result = self.preprocessor._remove_html_tags(text)

        assert result == "Dies ist ein Test mit Links."

    def test_remove_emails(self):
        """Test email removal"""
        text = "Kontaktieren Sie test@example.com oder support@company.de"
        result = self.preprocessor._remove_emails(text)

        assert result == "Kontaktieren Sie  oder "

    def test_remove_urls(self):
        """Test URL removal"""
        text = "Besuchen Sie https://www.example.com oder http://test.org"
        result = self.preprocessor._remove_urls(text)

        assert result == "Besuchen Sie  oder "

    def test_remove_numbers(self):
        """Test number removal"""
        text = "Die Nummer 12345 und 98765 sind Testnummern."
        result = self.preprocessor._remove_numbers(text)

        assert result == "Die Nummer  und  sind Testnummern."

    def test_remove_punctuation(self):
        """Test punctuation removal"""
        text = "Das ist ein Test! Mit viel: Satzzeichen...?"
        result = self.preprocessor._remove_punctuation(text)

        assert result == "Das ist ein Test Mit viel Satzzeichen"

    def test_tokenize(self):
        """Test tokenization"""
        text = "Das ist ein Test mit mehreren Wörtern"
        tokens = self.preprocessor._tokenize(text)

        assert isinstance(tokens, list)
        assert "das" in tokens
        assert "ist" in tokens
        assert "ein" in tokens
        assert "test" in tokens
        assert "mehreren" in tokens
        assert "wörtern" in tokens

    def test_filter_tokens(self):
        """Test token filtering"""
        tokens = ["a", "bc", "defgh", "ijklmn", "opqrstuvwxyz"]
        config = PreprocessingConfig(min_word_length=2, max_word_length=6)
        preprocessor = TextPreprocessor(config)

        filtered = preprocessor._filter_tokens(tokens)

        assert "a" not in filtered  # Too short
        assert "bc" in filtered  # Valid length
        assert "defgh" in filtered  # Valid length
        assert "ijklmn" not in filtered  # Too long
        assert "opqrstuvwxyz" not in filtered  # Too long

    def test_remove_stopwords(self):
        """Test stopword removal"""
        tokens = ["das", "ist", "ein", "test", "mit", "stopwords"]
        filtered = self.preprocessor._remove_stopwords(tokens)

        assert "das" not in filtered  # Stopword
        assert "ist" not in filtered  # Stopword
        assert "ein" not in filtered  # Stopword
        assert "test" in filtered  # Not a stopword
        assert "mit" not in filtered  # Stopword
        assert "stopwords" in filtered  # Not a stopword

    def test_apply_stemming(self):
        """Test stemming"""
        tokens = ["arbeiten", "gearbeitet", "läuft", "gelaufen"]
        stemmed = self.preprocessor._apply_stemming(tokens)

        assert isinstance(stemmed, list)
        assert len(stemmed) == 4
        # Simple stemming should work for basic cases
        assert "arbeit" in stemmed or "gearbeitet" in stemmed
        assert "lauf" in stemmed or "gelaufen" in stemmed

    def test_apply_lemmatization(self):
        """Test lemmatization"""
        tokens = ["arbeiten", "gearbeitet", "läuft", "gelaufen"]
        lemmatized = self.preprocessor._apply_lemmatization(tokens)

        assert isinstance(lemmatized, list)
        assert len(lemmatized) == 4
        # For now, should return the same tokens
        assert "arbeiten" in lemmatized
        assert "gearbeitet" in lemmatized
        assert "läuft" in lemmatized
        assert "gelaufen" in lemmatized


class TestClusteringEngine:
    """Test ClusteringEngine"""

    def setup_method(self):
        """Setup test environment"""
        self.config = ClusterConfig()
        self.engine = ClusteringEngine(self.config)

        # Create test mails
        self.test_mails = [
            MailItem(
                item_id=f"mail_{i}",
                subject=f"Test Betreff {i}",
                body=f"Das ist der Body der E-Mail Nummer {i}. Enthält wichtige Informationen.",
                sender=f"sender{i}@example.com",
                recipients=[f"recipient{i}@example.com"],
                datetime_received=datetime(2023, 1, 1, 10 + i, 0, 0),
                has_attachments=False,
            )
            for i in range(5)
        ]

    @patch("src.clustering.engine.TextPreprocessor")
    @patch("src.clustering.engine.corpora")
    @patch("src.clustering.engine.models")
    @patch("src.clustering.engine.similarities")
    def test_cluster_mails_basic(
        self, mock_similarities, mock_models, mock_corpora, mock_preprocessor
    ):
        """Test basic mail clustering"""
        # Mock preprocessor
        mock_preprocessor_instance = Mock()
        mock_preprocessor_instance.preprocess_mails.return_value = [
            ["test", "betreff", "body", "email", "nummer", "information"],
            ["test", "betreff", "body", "email", "nummer", "information"],
            ["test", "betreff", "body", "email", "nummer", "information"],
            ["test", "betreff", "body", "email", "nummer", "information"],
            ["test", "betreff", "body", "email", "nummer", "information"],
        ]
        mock_preprocessor.return_value = mock_preprocessor_instance

        # Mock dictionary and corpus
        mock_dictionary = Mock()
        mock_dictionary.filter_extremes.return_value = None
        mock_dictionary.doc2bow.return_value = [(0, 1), (1, 1), (2, 1)]
        mock_corpora.Dictionary.return_value = mock_dictionary

        mock_corpus = [[(0, 1), (1, 1), (2, 1)] for _ in range(5)]

        # Mock LDA model
        mock_model = Mock()
        mock_model.get_topic_terms.return_value = [(0, 0.5), (1, 0.3), (2, 0.2)]
        mock_models.LdaModel.return_value = mock_model

        # Mock similarity index
        mock_index = Mock()
        mock_index.__getitem__.return_value = [0.8, 0.6, 0.4, 0.2, 0.1]
        mock_similarities.MatrixSimilarity.return_value = mock_index

        # Mock numpy
        with (
            patch("src.clustering.engine.np.argmax", return_value=0),
            patch("src.clustering.engine.np.mean", return_value=0.5),
            patch("src.clustering.engine.np.std", return_value=0.1),
        ):
            clusters = self.engine.cluster_mails(self.test_mails)

            assert isinstance(clusters, dict)
            assert len(clusters) > 0
            assert all(isinstance(cluster_id, str) for cluster_id in clusters.keys())
            assert all(isinstance(cluster, Cluster) for cluster in clusters.values())

    @patch("src.clustering.engine.TextPreprocessor")
    def test_cluster_mails_force_recluster(self, mock_preprocessor):
        """Test mail clustering with force recluster"""
        # Mock preprocessor
        mock_preprocessor_instance = Mock()
        mock_preprocessor_instance.preprocess_mails.return_value = [[]]
        mock_preprocessor.return_value = mock_preprocessor_instance

        # Add some existing clusters
        existing_cluster = Cluster(
            cluster_id="existing_cluster",
            mails=[self.test_mails[0]],
            keywords=["test"],
            topic_distribution={"topic_1": 0.8},
            created_at="2023-01-01T10:00:00",
            updated_at="2023-01-01T10:00:00",
            size=1,
            avg_similarity=0.8,
        )
        self.engine.clusters = {"existing_cluster": existing_cluster}

        # Test clustering with force_recluster=True
        clusters = self.engine.cluster_mails(self.test_mails, force_recluster=True)

        # Should create new clusters despite existing ones
        assert isinstance(clusters, dict)
        assert len(clusters) > 0
        assert "existing_cluster" not in clusters  # Should be replaced

    def test_cluster_mails_empty_list(self):
        """Test clustering with empty mail list"""
        clusters = self.engine.cluster_mails([])

        assert isinstance(clusters, dict)
        assert len(clusters) == 0

    def test_find_similar_mails(self):
        """Test finding similar mails"""
        # This test would require a trained model, so we'll mock it
        with (
            patch.object(self.engine, "model"),
            patch.object(self.engine, "index"),
            patch.object(self.engine, "clusters", {"cluster_1": Mock()}),
        ):
            # Mock the model and index
            self.engine.model = Mock()
            self.engine.index = Mock()

            # Mock preprocessing
            with patch.object(
                self.engine.preprocessor,
                "preprocess_mail",
                return_value=["test", "mail"],
            ):
                # Mock dictionary
                with patch.object(self.engine, "dictionary") as mock_dict:
                    mock_dict.doc2bow.return_value = [(0, 1), (1, 1)]

                    # Mock model response
                    self.engine.model.__getitem__.return_value = [
                        (0, 0.5),
                        (1, 0.3),
                        (2, 0.2),
                    ]

                    # Mock index response
                    self.engine.index.__getitem__.return_value = [
                        0.8,
                        0.6,
                        0.4,
                        0.2,
                        0.1,
                    ]

                    # Mock numpy
                    with patch(
                        "src.clustering.engine.np.argsort", return_value=[0, 1, 2, 3, 4]
                    ):
                        similar_mails = self.engine.find_similar_mails(
                            self.test_mails[0], top_n=3
                        )

                        assert isinstance(similar_mails, list)
                        assert len(similar_mails) <= 3

    def test_get_cluster_keywords(self):
        """Test getting cluster keywords"""
        # Create a test cluster
        test_cluster = Cluster(
            cluster_id="test_cluster",
            mails=[self.test_mails[0]],
            keywords=["test", "example", "keyword"],
            topic_distribution={"topic_1": 0.8},
            created_at="2023-01-01T10:00:00",
            updated_at="2023-01-01T10:00:00",
            size=1,
            avg_similarity=0.8,
        )
        self.engine.clusters = {"test_cluster": test_cluster}

        keywords = self.engine.get_cluster_keywords("test_cluster", top_k=2)

        assert isinstance(keywords, list)
        assert len(keywords) <= 2
        assert "test" in keywords or "example" in keywords or "keyword" in keywords

    def test_get_cluster_keywords_not_found(self):
        """Test getting keywords for non-existent cluster"""
        with pytest.raises(ClusteringError, match="Cluster unknown_cluster not found"):
            self.engine.get_cluster_keywords("unknown_cluster")

    def test_get_cluster_statistics(self):
        """Test getting cluster statistics"""
        # Create test clusters
        cluster1 = Cluster(
            cluster_id="cluster1",
            mails=self.test_mails[:2],
            keywords=["test", "example"],
            topic_distribution={"topic_1": 0.8},
            created_at="2023-01-01T10:00:00",
            updated_at="2023-01-01T10:00:00",
            size=2,
            avg_similarity=0.8,
        )

        cluster2 = Cluster(
            cluster_id="cluster2",
            mails=self.test_mails[2:4],
            keywords=["keyword", "mail"],
            topic_distribution={"topic_2": 0.7},
            created_at="2023-01-01T10:00:00",
            updated_at="2023-01-01T10:00:00",
            size=2,
            avg_similarity=0.6,
        )

        self.engine.clusters = {"cluster1": cluster1, "cluster2": cluster2}
        self.engine.dictionary = Mock()
        self.engine.corpus = [[(0, 1), (1, 1)] for _ in range(4)]

        stats = self.engine.get_cluster_statistics()

        assert isinstance(stats, dict)
        assert stats["total_clusters"] == 2
        assert stats["total_mails"] == 4
        assert stats["avg_cluster_size"] == 2.0
        assert "cluster_size_distribution" in stats
        assert "similarity_stats" in stats
        assert "global_keywords" in stats
        assert "model_info" in stats

    def test_get_cluster_statistics_empty(self):
        """Test getting cluster statistics with no clusters"""
        stats = self.engine.get_cluster_statistics()

        assert isinstance(stats, dict)
        assert len(stats) == 0

    def test_save_and_load_model(self):
        """Test saving and loading clustering model"""
        with tempfile.TemporaryDirectory() as temp_dir:
            model_path = Path(temp_dir) / "test_model"

            # Create some test data
            self.engine.clusters = {
                "cluster1": Cluster(
                    cluster_id="cluster1",
                    mails=[self.test_mails[0]],
                    keywords=["test"],
                    topic_distribution={"topic_1": 0.8},
                    created_at="2023-01-01T10:00:00",
                    updated_at="2023-01-01T10:00:00",
                    size=1,
                    avg_similarity=0.8,
                )
            }

            # Mock model components
            self.engine.dictionary = Mock()
            self.engine.corpus = [[(0, 1), (1, 1)]]
            self.engine.model = Mock()
            self.engine.index = Mock()
            self.engine.vocabulary = {"test": 0, "mail": 1}

            # Save model
            self.engine.save_model(model_path)

            # Verify model file was created
            assert (model_path / "clustering_model.pkl").exists()

            # Create new engine and load model
            new_engine = ClusteringEngine(self.config)
            new_engine.load_model(model_path)

            # Verify model was loaded
            assert new_engine.clusters["cluster1"].cluster_id == "cluster1"
            assert len(new_engine.clusters["cluster1"].mails) == 1

    def test_load_model_not_found(self):
        """Test loading model that doesn't exist"""
        with tempfile.TemporaryDirectory() as temp_dir:
            model_path = Path(temp_dir) / "nonexistent_model"

            with pytest.raises(ClusteringError, match="Model file not found"):
                self.engine.load_model(model_path)

    def test_export_cluster_data(self):
        """Test exporting cluster data"""
        with tempfile.TemporaryDirectory() as temp_dir:
            export_path = Path(temp_dir) / "cluster_data.json"

            # Create test clusters
            cluster = Cluster(
                cluster_id="test_cluster",
                mails=[self.test_mails[0]],
                keywords=["test", "example"],
                topic_distribution={"topic_1": 0.8},
                created_at="2023-01-01T10:00:00",
                updated_at="2023-01-01T10:00:00",
                size=1,
                avg_similarity=0.8,
            )
            self.engine.clusters = {"test_cluster": cluster}

            # Export data
            self.engine.export_cluster_data(export_path)

            # Verify file was created
            assert export_path.exists()

            # Verify content
            with open(export_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            assert "exported_at" in data
            assert "config" in data
            assert "clusters" in data
            assert "statistics" in data
            assert data["clusters"]["test_cluster"]["cluster_id"] == "test_cluster"

    def test_get_topic_words(self):
        """Test getting topic words"""
        # Mock model
        self.engine.model = Mock()
        self.engine.model.get_topic_terms.return_value = [
            ("test", 0.5),
            ("example", 0.3),
            ("mail", 0.2),
        ]

        topic_words = self.engine.get_topic_words(0, top_n=2)

        assert isinstance(topic_words, list)
        assert len(topic_words) == 2
        assert topic_words[0] == ("test", 0.5)
        assert topic_words[1] == ("example", 0.3)

    def test_get_topic_words_no_model(self):
        """Test getting topic words with no model"""
        self.engine.model = None

        with pytest.raises(ClusteringError, match="Model not trained"):
            self.engine.get_topic_words(0)

    def test_optimize_cluster_count(self):
        """Test optimizing cluster count"""
        with (
            patch("src.clustering.engine.LdaModel") as mock_lda,
            patch("src.clustering.engine.CoherenceModel") as mock_coherence,
        ):
            # Mock coherence model to return high score for 5 clusters
            mock_coherence_instance = Mock()
            mock_coherence_instance.get_coherence.return_value = 0.8
            mock_coherence.return_value = mock_coherence_instance

            mock_lda.return_value = Mock()

            optimal_clusters = self.engine.optimize_cluster_count(
                self.test_mails, max_clusters=10
            )

            assert isinstance(optimal_clusters, int)
            assert optimal_clusters > 0

    def test_optimize_cluster_count_few_mails(self):
        """Test optimizing cluster count with too few mails"""
        # Test with less than 10 mails
        few_mails = self.test_mails[:3]
        optimal_clusters = self.engine.optimize_cluster_count(
            few_mails, max_clusters=10
        )

        assert isinstance(optimal_clusters, int)
        assert optimal_clusters <= 5  # Should be limited

    def test_calculate_coherence(self):
        """Test coherence calculation"""
        with patch("src.clustering.engine.CoherenceModel") as mock_coherence:
            mock_coherence_instance = Mock()
            mock_coherence_instance.get_coherence.return_value = 0.75
            mock_coherence.return_value = mock_coherence_instance

            coherence = self.engine._calculate_coherence(Mock(), [], Mock())

            assert coherence == 0.75

    def test_calculate_coherence_exception(self):
        """Test coherence calculation with exception"""
        with patch(
            "src.clustering.engine.CoherenceModel", side_effect=Exception("Test error")
        ):
            coherence = self.engine._calculate_coherence(Mock(), [], Mock())

            assert coherence == 0.0
