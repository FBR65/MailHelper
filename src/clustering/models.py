"""
Clustering models for MailHelper
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional, Dict, Any
from enum import Enum


class ClusterAlgorithm(Enum):
    """Clustering algorithm enumeration"""

    KMEANS = "kmeans"
    DBSCAN = "dbscan"
    HIERARCHICAL = "hierarchical"
    TOPIC = "topic"


@dataclass
class ClusterConfig:
    """Clustering configuration"""

    algorithm: ClusterAlgorithm = ClusterAlgorithm.KMEANS
    subject_weight: float = 0.3
    body_weight: float = 0.7
    min_cluster_size: int = 2
    max_features: int = 1000
    n_clusters: Optional[int] = None
    random_state: Optional[int] = None
    use_tfidf: bool = True
    stop_words: Optional[List[str]] = None

    def __post_init__(self):
        """Validate configuration"""
        if self.subject_weight < 0 or self.subject_weight > 1:
            raise ValueError("subject_weight must be between 0 and 1")
        if self.body_weight < 0 or self.body_weight > 1:
            raise ValueError("body_weight must be between 0 and 1")
        if abs(self.subject_weight + self.body_weight - 1.0) > 0.001:
            raise ValueError("subject_weight + body_weight must equal 1.0")
        if self.min_cluster_size < 1:
            raise ValueError("min_cluster_size must be at least 1")
        if self.max_features < 1:
            raise ValueError("max_features must be at least 1")


@dataclass
class PreprocessingConfig:
    """Text preprocessing configuration"""

    lowercase: bool = True
    remove_punctuation: bool = True
    remove_stopwords: bool = True
    remove_numbers: bool = False
    remove_emails: bool = False
    remove_urls: bool = False
    min_word_length: int = 2
    max_word_length: int = 50
    language: str = "german"
    custom_stopwords: Optional[List[str]] = None


@dataclass
class Cluster:
    """Cluster dataclass"""

    cluster_id: str
    mails: List[Any]
    keywords: List[str]
    topic_distribution: Dict[str, float]
    created_at: str
    updated_at: str
    size: int
    avg_similarity: float
    centroid: Optional[Dict[str, Any]] = None
    silhouette_score: Optional[float] = None

    def __post_init__(self):
        """Validate cluster data"""
        if not self.cluster_id:
            raise ValueError("cluster_id cannot be empty")
        if self.size != len(self.mails):
            raise ValueError("size must match number of mails")
        if self.avg_similarity < 0 or self.avg_similarity > 1:
            raise ValueError("avg_similarity must be between 0 and 1")

    def add_mail(self, mail: Any):
        """Add mail to cluster"""
        self.mails.append(mail)
        self.size = len(self.mails)
        self.updated_at = datetime.now().isoformat()

    def remove_mail(self, mail: Any):
        """Remove mail from cluster"""
        if mail in self.mails:
            self.mails.remove(mail)
            self.size = len(self.mails)
            self.updated_at = datetime.now().isoformat()

    def get_keywords_text(self) -> str:
        """Get keywords as comma-separated text"""
        return ", ".join(self.keywords)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "cluster_id": self.cluster_id,
            "mail_count": self.size,
            "keywords": self.keywords,
            "topic_distribution": self.topic_distribution,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "avg_similarity": self.avg_similarity,
            "centroid": self.centroid,
            "silhouette_score": self.silhouette_score,
        }


@dataclass
class ClusteringResult:
    """Clustering result dataclass"""

    clusters: List[Cluster]
    algorithm: ClusterAlgorithm
    timestamp: str
    total_mails: int
    parameters: Dict[str, Any]
    silhouette_score: Optional[float] = None

    def __post_init__(self):
        """Validate clustering result"""
        if self.total_mails != sum(cluster.size for cluster in self.clusters):
            raise ValueError("total_mails must match sum of cluster sizes")

    def get_cluster_by_id(self, cluster_id: str) -> Optional[Cluster]:
        """Get cluster by ID"""
        for cluster in self.clusters:
            if cluster.cluster_id == cluster_id:
                return cluster
        return None

    def get_largest_cluster(self) -> Optional[Cluster]:
        """Get largest cluster"""
        if not self.clusters:
            return None
        return max(self.clusters, key=lambda c: c.size)

    def get_smallest_cluster(self) -> Optional[Cluster]:
        """Get smallest cluster"""
        if not self.clusters:
            return None
        return min(self.clusters, key=lambda c: c.size)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "clusters": [cluster.to_dict() for cluster in self.clusters],
            "algorithm": self.algorithm.value,
            "timestamp": self.timestamp,
            "total_mails": self.total_mails,
            "parameters": self.parameters,
            "silhouette_score": self.silhouette_score,
        }
