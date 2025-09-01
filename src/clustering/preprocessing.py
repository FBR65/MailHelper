"""
Text preprocessing for mail clustering
"""

import re
import logging
from typing import List, Dict, Any, Set, Optional
from dataclasses import dataclass
from collections import Counter
import unicodedata

from ..exchange.models import MailItem

logger = logging.getLogger(__name__)


@dataclass
class PreprocessingConfig:
    """Text preprocessing configuration"""

    lowercase: bool = True
    remove_punctuation: bool = True
    remove_numbers: bool = False
    remove_stopwords: bool = True
    remove_emails: bool = True
    remove_urls: bool = True
    remove_html: bool = True
    min_word_length: int = 2
    max_word_length: int = 50
    language: str = "german"
    custom_stopwords: Optional[Set[str]] = None
    stemming: bool = False
    lemmatization: bool = False


class TextPreprocessor:
    """Text preprocessing for mail clustering"""

    def __init__(self, config: PreprocessingConfig):
        self.config = config
        self.stopwords = self._load_stopwords()

        if config.custom_stopwords:
            self.stopwords.update(config.custom_stopwords)

        logger.info(f"Initialized text preprocessor with config: {config}")

    def _load_stopwords(self) -> Set[str]:
        """Load stopwords for the specified language"""
        # Basic German stopwords
        german_stopwords = {
            "aber",
            "als",
            "am",
            "an",
            "auch",
            "auf",
            "aus",
            "bei",
            "bin",
            "bis",
            "bist",
            "da",
            "dadurch",
            "daher",
            "darum",
            "das",
            "daß",
            "dass",
            "dein",
            "deine",
            "dem",
            "den",
            "der",
            "des",
            "dies",
            "dieser",
            "dieses",
            "doch",
            "dort",
            "du",
            "durch",
            "ein",
            "eine",
            "einem",
            "einen",
            "einer",
            "eines",
            "er",
            "es",
            "euer",
            "eure",
            "für",
            "hatte",
            "hatten",
            "hattest",
            "hattet",
            "hier",
            "hinter",
            "ich",
            "ihr",
            "ihre",
            "im",
            "in",
            "ist",
            "ja",
            "jede",
            "jedem",
            "jeden",
            "jeder",
            "jedes",
            "jener",
            "jenes",
            "jetzt",
            "kann",
            "kannst",
            "können",
            "könnt",
            "machen",
            "mein",
            "meine",
            "mit",
            "muß",
            "musst",
            "müssen",
            "müßt",
            "nach",
            "nachdem",
            "nein",
            "nicht",
            "nun",
            "oder",
            "seid",
            "sein",
            "seine",
            "sich",
            "sie",
            "sind",
            "so",
            "soll",
            "sollen",
            "sollst",
            "sollt",
            "sonst",
            "soweit",
            "sowie",
            "und",
            "unser",
            "unsere",
            "unter",
            "vom",
            "von",
            "vor",
            "wann",
            "warum",
            "was",
            "weiter",
            "weitere",
            "wenn",
            "wer",
            "werde",
            "werden",
            "werdet",
            "weshalb",
            "wie",
            "wieder",
            "wieso",
            "wir",
            "wird",
            "wirst",
            "wo",
            "woher",
            "wohin",
            "zu",
            "zum",
            "zur",
            "über",
        }

        # Basic English stopwords
        english_stopwords = {
            "a",
            "about",
            "above",
            "after",
            "again",
            "against",
            "all",
            "am",
            "an",
            "and",
            "any",
            "are",
            "as",
            "at",
            "be",
            "because",
            "been",
            "before",
            "being",
            "below",
            "between",
            "both",
            "but",
            "by",
            "can",
            "did",
            "do",
            "does",
            "doing",
            "don",
            "down",
            "during",
            "each",
            "few",
            "for",
            "from",
            "further",
            "had",
            "has",
            "have",
            "having",
            "he",
            "her",
            "here",
            "hers",
            "herself",
            "him",
            "himself",
            "his",
            "how",
            "i",
            "if",
            "in",
            "into",
            "is",
            "it",
            "its",
            "itself",
            "just",
            "me",
            "more",
            "most",
            "my",
            "myself",
            "no",
            "nor",
            "not",
            "now",
            "of",
            "off",
            "on",
            "once",
            "only",
            "or",
            "other",
            "our",
            "ours",
            "ourselves",
            "out",
            "over",
            "own",
            "s",
            "same",
            "she",
            "should",
            "so",
            "some",
            "such",
            "t",
            "than",
            "that",
            "the",
            "their",
            "theirs",
            "them",
            "themselves",
            "then",
            "there",
            "these",
            "they",
            "this",
            "those",
            "through",
            "to",
            "too",
            "under",
            "until",
            "up",
            "very",
            "was",
            "we",
            "were",
            "what",
            "when",
            "where",
            "which",
            "while",
            "who",
            "whom",
            "why",
            "will",
            "with",
            "you",
            "your",
            "yours",
            "yourself",
            "yourselves",
        }

        if self.config.language.lower() == "german":
            return german_stopwords
        else:
            return english_stopwords

    def preprocess_text(self, text: str) -> List[str]:
        """Preprocess text and return tokens"""
        try:
            # Remove HTML tags
            if self.config.remove_html:
                text = self._remove_html_tags(text)

            # Normalize text
            text = unicodedata.normalize("NFKD", text)

            # Convert to lowercase
            if self.config.lowercase:
                text = text.lower()

            # Remove emails
            if self.config.remove_emails:
                text = self._remove_emails(text)

            # Remove URLs
            if self.config.remove_urls:
                text = self._remove_urls(text)

            # Remove numbers
            if self.config.remove_numbers:
                text = self._remove_numbers(text)

            # Remove punctuation
            if self.config.remove_punctuation:
                text = self._remove_punctuation(text)

            # Tokenize
            tokens = self._tokenize(text)

            # Filter tokens
            tokens = self._filter_tokens(tokens)

            # Remove stopwords
            if self.config.remove_stopwords:
                tokens = self._remove_stopwords(tokens)

            # Apply stemming or lemmatization
            if self.config.stemming:
                tokens = self._apply_stemming(tokens)
            elif self.config.lemmatization:
                tokens = self._apply_lemmatization(tokens)

            return tokens

        except Exception as e:
            logger.error(f"Error preprocessing text: {str(e)}")
            return []

    def preprocess_mail(
        self, mail: MailItem, subject_weight: float = 0.3, body_weight: float = 0.7
    ) -> List[str]:
        """Preprocess mail and return combined tokens"""
        try:
            # Preprocess subject
            subject_tokens = self.preprocess_text(mail.subject)

            # Preprocess body
            body_tokens = self.preprocess_text(mail.body)

            # Combine tokens with weights
            combined_tokens = []

            # Add subject tokens with weight
            weighted_subject_tokens = subject_tokens * int(subject_weight * 10)
            combined_tokens.extend(weighted_subject_tokens)

            # Add body tokens with weight
            weighted_body_tokens = body_tokens * int(body_weight * 10)
            combined_tokens.extend(weighted_body_tokens)

            return combined_tokens

        except Exception as e:
            logger.error(f"Error preprocessing mail: {str(e)}")
            return []

    def preprocess_mails(
        self,
        mails: List[MailItem],
        subject_weight: float = 0.3,
        body_weight: float = 0.7,
    ) -> List[List[str]]:
        """Preprocess multiple mails"""
        try:
            processed_mails = []
            for mail in mails:
                tokens = self.preprocess_mail(mail, subject_weight, body_weight)
                processed_mails.append(tokens)

            return processed_mails

        except Exception as e:
            logger.error(f"Error preprocessing mails: {str(e)}")
            return []

    def extract_keywords(self, tokens: List[str], top_k: int = 10) -> List[str]:
        """Extract keywords from tokens"""
        try:
            # Count token frequencies
            token_counts = Counter(tokens)

            # Get top keywords
            keywords = [token for token, count in token_counts.most_common(top_k)]

            return keywords

        except Exception as e:
            logger.error(f"Error extracting keywords: {str(e)}")
            return []

    def _remove_html_tags(self, text: str) -> str:
        """Remove HTML tags from text"""
        clean = re.compile("<.*?>")
        return re.sub(clean, "", text)

    def _remove_emails(self, text: str) -> str:
        """Remove email addresses from text"""
        email_pattern = r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b"
        return re.sub(email_pattern, "", text)

    def _remove_urls(self, text: str) -> str:
        """Remove URLs from text"""
        url_pattern = r"http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+"
        return re.sub(url_pattern, "", text)

    def _remove_numbers(self, text: str) -> str:
        """Remove numbers from text"""
        return re.sub(r"\d+", "", text)

    def _remove_punctuation(self, text: str) -> str:
        """Remove punctuation from text"""
        # Keep German umlauts and other special characters
        return re.sub(r"[^\w\säöüßÄÖÜ]", "", text)

    def _tokenize(self, text: str) -> List[str]:
        """Tokenize text into words"""
        # Split by whitespace and remove empty tokens
        tokens = text.split()
        return [token.strip() for token in tokens if token.strip()]

    def _filter_tokens(self, tokens: List[str]) -> List[str]:
        """Filter tokens by length"""
        filtered_tokens = []
        for token in tokens:
            if self.config.min_word_length <= len(token) <= self.config.max_word_length:
                filtered_tokens.append(token)
        return filtered_tokens

    def _remove_stopwords(self, tokens: List[str]) -> List[str]:
        """Remove stopwords from tokens"""
        return [token for token in tokens if token not in self.stopwords]

    def _apply_stemming(self, tokens: List[str]) -> List[str]:
        """Apply stemming to tokens"""
        # Simple stemming for demonstration
        # In production, use proper stemmer like nltk's SnowballStemmer
        stemmed_tokens = []
        for token in tokens:
            if token.endswith("en"):
                stemmed_tokens.append(token[:-2])
            elif token.endswith("e"):
                stemmed_tokens.append(token[:-1])
            else:
                stemmed_tokens.append(token)
        return stemmed_tokens

    def _apply_lemmatization(self, tokens: List[str]) -> List[str]:
        """Apply lemmatization to tokens"""
        # Simple lemmatization for demonstration
        # In production, use proper lemmatizer like nltk's WordNetLemmatizer
        return tokens  # Return as-is for now

    def get_vocabulary(self, processed_mails: List[List[str]]) -> Dict[str, int]:
        """Get vocabulary from processed mails"""
        vocabulary = {}
        index = 0

        for mail_tokens in processed_mails:
            for token in mail_tokens:
                if token not in vocabulary:
                    vocabulary[token] = index
                    index += 1

        return vocabulary

    def get_statistics(self, processed_mails: List[List[str]]) -> Dict[str, Any]:
        """Get preprocessing statistics"""
        try:
            total_mails = len(processed_mails)
            total_tokens = sum(len(mail_tokens) for mail_tokens in processed_mails)
            avg_tokens_per_mail = total_tokens / total_mails if total_mails > 0 else 0

            # Get vocabulary size
            vocabulary = self.get_vocabulary(processed_mails)
            vocabulary_size = len(vocabulary)

            # Get average tokens per mail after filtering
            avg_unique_tokens = (
                sum(len(set(mail_tokens)) for mail_tokens in processed_mails)
                / total_mails
                if total_mails > 0
                else 0
            )

            return {
                "total_mails": total_mails,
                "total_tokens": total_tokens,
                "avg_tokens_per_mail": avg_tokens_per_mail,
                "vocabulary_size": vocabulary_size,
                "avg_unique_tokens_per_mail": avg_unique_tokens,
            }

        except Exception as e:
            logger.error(f"Error getting statistics: {str(e)}")
            return {}
