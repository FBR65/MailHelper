"""
Mail clustering engine using gensim
"""

import logging
import json
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime
import pickle

import numpy as np
from gensim import corpora, models, similarities
from gensim.models import LdaModel, TfidfModel
from gensim.matutils import corpus2dense
import pandas as pd

from ..exchange.models import MailItem, MailSearchResult
from ..core.exceptions import ClusteringError
from .preprocessing import TextPreprocessor, PreprocessingConfig
from ..core.logging_config import get_logger

logger = get_logger("clustering")


@dataclass
class ClusterConfig:
    """Clustering configuration"""

    algorithm: str = "lda"  # "lda", "kmeans", "hierarchical"
    num_clusters: int = 10
    min_cluster_size: int = 2
    max_features: int = 1000
    subject_weight: float = 0.3
    body_weight: float = 0.7
    passes: int = 10
    iterations: int = 50
    random_state: int = 42
    alpha: str = "symmetric"  # "symmetric", "asymmetric", "auto"
    eta: str = "symmetric"  # "symmetric", "asymmetric", "auto"

    def __post_init__(self):
        # Validate weights
        if not 0 <= self.subject_weight <= 1:
            raise ValueError("Subject weight must be between 0 and 1")
        if not 0 <= self.body_weight <= 1:
            raise ValueError("Body weight must be between 0 and 1")
        if abs(self.subject_weight + self.body_weight - 1.0) > 0.001:
            raise ValueError("Subject weight + body weight must equal 1.0")


@dataclass
class Cluster:
    """Cluster data structure"""

    cluster_id: str
    mails: List[MailItem]
    keywords: List[str]
    topic_distribution: Dict[str, float]
    created_at: str
    updated_at: str
    size: int
    avg_similarity: float

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "cluster_id": self.cluster_id,
            "mails": [mail.to_dict() for mail in self.mails],
            "keywords": self.keywords,
            "topic_distribution": self.topic_distribution,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "size": self.size,
            "avg_similarity": self.avg_similarity,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Cluster":
        """Create from dictionary"""
        # Convert mail dictionaries back to MailItem objects
        mails = [MailItem.from_dict(mail_data) for mail_data in data["mails"]]

        return cls(
            cluster_id=data["cluster_id"],
            mails=mails,
            keywords=data["keywords"],
            topic_distribution=data["topic_distribution"],
            created_at=data["created_at"],
            updated_at=data["updated_at"],
            size=data["size"],
            avg_similarity=data["avg_similarity"],
        )


class ClusteringEngine:
    """Mail clustering engine using gensim"""

    def __init__(self, config: ClusterConfig):
        self.config = config
        self.preprocessor = TextPreprocessor(PreprocessingConfig())
        self.dictionary: Optional[corpora.Dictionary] = None
        self.corpus: Optional[List[List[Tuple[int, float]]]] = None
        self.model: Optional[models.LdaModel] = None
        self.index: Optional[similarities.MatrixSimilarity] = None
        self.clusters: Dict[str, Cluster] = {}
        self.vocabulary: Dict[str, int] = {}

        logger.info(f"Initialized clustering engine with config: {config}")

    def cluster_mails(
        self, mails: List[MailItem], force_recluster: bool = False
    ) -> Dict[str, Cluster]:
        """Cluster mails using LDA"""
        try:
            logger.info(f"Clustering {len(mails)} mails...")

            if not force_recluster and self.clusters:
                logger.info("Using existing clusters")
                return self.clusters

            # Preprocess mails
            processed_mails = self.preprocessor.preprocess_mails(
                mails, self.config.subject_weight, self.config.body_weight
            )

            # Create dictionary and corpus
            self.dictionary = corpora.Dictionary(processed_mails)
            self.dictionary.filter_extremes(
                no_below=2, no_above=0.8, keep_n=self.config.max_features
            )

            self.corpus = [
                self.dictionary.doc2bow(mail_tokens) for mail_tokens in processed_mails
            ]

            # Create LDA model
            self.model = LdaModel(
                corpus=self.corpus,
                id2word=self.dictionary,
                num_topics=self.config.num_clusters,
                passes=self.config.passes,
                iterations=self.config.iterations,
                alpha=self.config.alpha,
                eta=self.config.eta,
                random_state=self.config.random_state,
            )

            # Create similarity index
            self.index = similarities.MatrixSimilarity(self.model[self.corpus])

            # Assign mails to clusters
            self.clusters = self._assign_mails_to_clusters(mails, processed_mails)

            logger.info(f"Clustering completed. Created {len(self.clusters)} clusters")
            return self.clusters

        except Exception as e:
            logger.error(f"Clustering failed: {str(e)}")
            raise ClusteringError(f"Clustering failed: {str(e)}")

    def _assign_mails_to_clusters(
        self, mails: List[MailItem], processed_mails: List[List[str]]
    ) -> Dict[str, Cluster]:
        """Assign mails to clusters based on topic distribution"""
        try:
            clusters = {}

            # Get topic distributions for all mails
            topic_distributions = self.model[self.corpus]

            # Group mails by dominant topic
            topic_groups = {}
            for i, (mail, topic_dist) in enumerate(zip(mails, topic_distributions)):
                dominant_topic = np.argmax(topic_dist)
                if dominant_topic not in topic_groups:
                    topic_groups[dominant_topic] = []
                topic_groups[dominant_topic].append((i, mail, topic_dist))

            # Create cluster objects
            for topic_id, mail_group in topic_groups.items():
                if len(mail_group) < self.config.min_cluster_size:
                    continue

                # Extract mails and their data
                cluster_mails = [mail for _, mail, _ in mail_group]
                topic_distributions = [topic_dist for _, _, topic_dist in mail_group]

                # Calculate average similarity within cluster
                avg_similarity = self._calculate_cluster_similarity(topic_distributions)

                # Extract keywords
                all_tokens = []
                for _, _, topic_dist in mail_group:
                    # Get top words for this topic
                    topic_words = self.model.get_topic_terms(topic_id, topn=10)
                    for word_id, weight in topic_words:
                        word = self.dictionary[word_id]
                        all_tokens.extend([word] * int(weight * 100))

                keywords = self.preprocessor.extract_keywords(all_tokens, top_k=10)

                # Create cluster
                cluster = Cluster(
                    cluster_id=f"cluster_{topic_id}",
                    mails=cluster_mails,
                    keywords=keywords,
                    topic_distribution=dict(
                        topic_distributions[0]
                    ),  # Use first mail as representative
                    created_at=datetime.now().isoformat(),
                    updated_at=datetime.now().isoformat(),
                    size=len(cluster_mails),
                    avg_similarity=avg_similarity,
                )

                clusters[cluster.cluster_id] = cluster

            return clusters

        except Exception as e:
            logger.error(f"Failed to assign mails to clusters: {str(e)}")
            raise ClusteringError(f"Failed to assign mails to clusters: {str(e)}")

    def _calculate_cluster_similarity(
        self, topic_distributions: List[np.ndarray]
    ) -> float:
        """Calculate average similarity within cluster"""
        try:
            if len(topic_distributions) < 2:
                return 1.0

            similarities = []
            for i in range(len(topic_distributions)):
                for j in range(i + 1, len(topic_distributions)):
                    # Calculate cosine similarity
                    sim = np.dot(topic_distributions[i], topic_distributions[j]) / (
                        np.linalg.norm(topic_distributions[i])
                        * np.linalg.norm(topic_distributions[j])
                    )
                    similarities.append(sim)

            return np.mean(similarities) if similarities else 0.0

        except Exception as e:
            logger.error(f"Failed to calculate cluster similarity: {str(e)}")
            return 0.0

    def find_similar_mails(
        self, mail: MailItem, top_n: int = 5
    ) -> List[Tuple[MailItem, float]]:
        """Find similar mails to a given mail"""
        try:
            if not self.model or not self.index:
                raise ClusteringError("Model not trained. Run cluster_mails() first.")

            # Preprocess the mail
            processed_mail = self.preprocessor.preprocess_mail(
                mail, self.config.subject_weight, self.config.body_weight
            )

            # Convert to bag of words
            bow = self.dictionary.doc2bow(processed_mail)

            # Get topic distribution
            topic_dist = self.model[bow]

            # Query similarity index
            similarities = self.index[topic_dist]

            # Get top similar mails
            similar_indices = np.argsort(similarities)[::-1][:top_n]

            similar_mails = []
            for idx in similar_indices:
                if idx < len(self.corpus):
                    # Find the original mail
                    for cluster in self.clusters.values():
                        for cluster_mail in cluster.mails:
                            if cluster_mail.item_id == mail.item_id:
                                continue
                                # This is a simplified approach - in production, you'd want to track original indices
                                similar_mails.append(
                                    (cluster_mail, float(similarities[idx]))
                                )
                                break

            return similar_mails[:top_n]

        except Exception as e:
            logger.error(f"Failed to find similar mails: {str(e)}")
            raise ClusteringError(f"Failed to find similar mails: {str(e)}")

    def get_cluster_keywords(self, cluster_id: str, top_n: int = 10) -> List[str]:
        """Get keywords for a specific cluster"""
        try:
            if cluster_id not in self.clusters:
                raise ClusteringError(f"Cluster {cluster_id} not found")

            cluster = self.clusters[cluster_id]
            return cluster.keywords[:top_n]

        except Exception as e:
            logger.error(f"Failed to get cluster keywords: {str(e)}")
            raise ClusteringError(f"Failed to get cluster keywords: {str(e)}")

    def get_cluster_statistics(self) -> Dict[str, Any]:
        """Get clustering statistics"""
        try:
            if not self.clusters:
                return {}

            total_mails = sum(cluster.size for cluster in self.clusters.values())
            avg_cluster_size = total_mails / len(self.clusters)

            # Calculate cluster size distribution
            cluster_sizes = [cluster.size for cluster in self.clusters.values()]
            size_distribution = {
                "min": min(cluster_sizes),
                "max": max(cluster_sizes),
                "avg": avg_cluster_size,
                "std": np.std(cluster_sizes),
            }

            # Calculate average similarity
            avg_similarities = [
                cluster.avg_similarity for cluster in self.clusters.values()
            ]
            similarity_stats = {
                "min": min(avg_similarities),
                "max": max(avg_similarities),
                "avg": np.mean(avg_similarities),
                "std": np.std(avg_similarities),
            }

            # Get top keywords across all clusters
            all_keywords = []
            for cluster in self.clusters.values():
                all_keywords.extend(cluster.keywords)

            global_keywords = self.preprocessor.extract_keywords(all_keywords, top_k=20)

            return {
                "total_clusters": len(self.clusters),
                "total_mails": total_mails,
                "avg_cluster_size": avg_cluster_size,
                "cluster_size_distribution": size_distribution,
                "similarity_stats": similarity_stats,
                "global_keywords": global_keywords,
                "model_info": {
                    "algorithm": self.config.algorithm,
                    "num_topics": self.config.num_clusters,
                    "dictionary_size": len(self.dictionary) if self.dictionary else 0,
                    "corpus_size": len(self.corpus) if self.corpus else 0,
                },
            }

        except Exception as e:
            logger.error(f"Failed to get cluster statistics: {str(e)}")
            return {}

    def save_model(self, model_path: Path) -> None:
        """Save clustering model"""
        try:
            model_path.mkdir(parents=True, exist_ok=True)

            # Save model components
            model_data = {
                "config": asdict(self.config),
                "dictionary": self.dictionary,
                "corpus": self.corpus,
                "model": self.model,
                "index": self.index,
                "clusters": {
                    cid: cluster.to_dict() for cid, cluster in self.clusters.items()
                },
                "vocabulary": self.vocabulary,
            }

            with open(model_path / "clustering_model.pkl", "wb") as f:
                pickle.dump(model_data, f)

            logger.info(f"Clustering model saved to {model_path}")

        except Exception as e:
            logger.error(f"Failed to save model: {str(e)}")
            raise ClusteringError(f"Failed to save model: {str(e)}")

    def load_model(self, model_path: Path) -> None:
        """Load clustering model"""
        try:
            if not model_path.exists():
                raise ClusteringError(f"Model file not found: {model_path}")

            with open(model_path / "clustering_model.pkl", "rb") as f:
                model_data = pickle.load(f)

            # Restore model components
            self.config = ClusterConfig(**model_data["config"])
            self.dictionary = model_data["dictionary"]
            self.corpus = model_data["corpus"]
            self.model = model_data["model"]
            self.index = model_data["index"]
            self.clusters = {
                cid: Cluster.from_dict(data)
                for cid, data in model_data["clusters"].items()
            }
            self.vocabulary = model_data["vocabulary"]

            logger.info(f"Clustering model loaded from {model_path}")

        except Exception as e:
            logger.error(f"Failed to load model: {str(e)}")
            raise ClusteringError(f"Failed to load model: {str(e)}")

    def export_cluster_data(self, export_path: Path) -> None:
        """Export cluster data to JSON"""
        try:
            export_data = {
                "exported_at": datetime.now().isoformat(),
                "config": asdict(self.config),
                "clusters": {
                    cid: cluster.to_dict() for cid, cluster in self.clusters.items()
                },
                "statistics": self.get_cluster_statistics(),
            }

            with open(export_path, "w", encoding="utf-8") as f:
                json.dump(export_data, f, indent=2, ensure_ascii=False)

            logger.info(f"Cluster data exported to {export_path}")

        except Exception as e:
            logger.error(f"Failed to export cluster data: {str(e)}")
            raise ClusteringError(f"Failed to export cluster data: {str(e)}")

    def get_topic_words(
        self, topic_id: int, top_n: int = 10
    ) -> List[Tuple[str, float]]:
        """Get words for a specific topic"""
        try:
            if not self.model:
                raise ClusteringError("Model not trained")

            return self.model.show_topic(topic_id, topn=top_n)

        except Exception as e:
            logger.error(f"Failed to get topic words: {str(e)}")
            raise ClusteringError(f"Failed to get topic words: {str(e)}")

    def optimize_cluster_count(
        self, mails: List[MailItem], max_clusters: int = 20
    ) -> int:
        """Optimize number of clusters using coherence score"""
        try:
            if len(mails) < 10:
                return min(5, len(mails))

            # Preprocess mails
            processed_mails = self.preprocessor.preprocess_mails(
                mails, self.config.subject_weight, self.config.body_weight
            )

            # Create dictionary
            dictionary = corpora.Dictionary(processed_mails)
            dictionary.filter_extremes(
                no_below=2, no_above=0.8, keep_n=self.config.max_features
            )

            # Create corpus
            corpus = [
                dictionary.doc2bow(mail_tokens) for mail_tokens in processed_mails
            ]

            # Test different cluster counts
            coherence_scores = []
            cluster_counts = list(range(2, min(max_clusters, len(mails) // 2)))

            for num_clusters in cluster_counts:
                # Train LDA model
                model = LdaModel(
                    corpus=corpus,
                    id2word=dictionary,
                    num_topics=num_clusters,
                    passes=5,
                    iterations=20,
                    random_state=self.config.random_state,
                )

                # Calculate coherence score
                coherence = self._calculate_coherence(
                    model, processed_mails, dictionary
                )
                coherence_scores.append(coherence)

            # Find optimal cluster count
            optimal_clusters = cluster_counts[np.argmax(coherence_scores)]

            logger.info(
                f"Optimal cluster count: {optimal_clusters} (coherence: {max(coherence_scores):.4f})"
            )
            return optimal_clusters

        except Exception as e:
            logger.error(f"Failed to optimize cluster count: {str(e)}")
            return self.config.num_clusters

    def _calculate_coherence(
        self,
        model: LdaModel,
        processed_mails: List[List[str]],
        dictionary: corpora.Dictionary,
    ) -> float:
        """Calculate coherence score for LDA model"""
        try:
            from gensim.models import CoherenceModel

            coherence_model = CoherenceModel(
                model=model,
                texts=processed_mails,
                dictionary=dictionary,
                coherence="c_v",
            )
            return coherence_model.get_coherence()
        except Exception:
            return 0.0
