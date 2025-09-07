"""
PST analyzer for MailHelper

Provides functionality to analyze PST files and extract insights.
"""

import logging
from typing import List, Dict, Any, Optional, Iterator
from datetime import datetime, timedelta
from collections import Counter
import re

from .pst_reader import PSTReader, EmailMessageData
from ..core.logging_config import get_logger

logger = get_logger("pst_analyzer")


class PSTAnalyzer:
    """Analyzer for PST files"""

    def __init__(self, pst_reader: PSTReader):
        """
        Initialize PST analyzer

        Args:
            pst_reader: PSTReader instance
        """
        self.reader = pst_reader
        self.emails = []
        self.statistics = {}

    def load_emails(self, folder=None, limit: Optional[int] = None) -> None:
        """
        Load emails from PST file

        Args:
            folder: Folder to load emails from (defaults to all)
            limit: Maximum number of emails to load
        """
        try:
            self.emails = list(self.reader.get_emails(folder=folder, limit=limit))
            logger.info(f"Loaded {len(self.emails)} emails from PST file")
        except Exception as e:
            logger.error(f"Failed to load emails: {str(e)}")
            raise

    def get_email_statistics(self) -> Dict[str, Any]:
        """
        Get comprehensive statistics about the emails

        Returns:
            Dictionary with email statistics
        """
        if not self.emails:
            self.load_emails()

        stats = {
            "total_emails": len(self.emails),
            "total_size": sum(email.size for email in self.emails),
            "date_range": self._get_date_range(),
            "senders": self._get_sender_statistics(),
            "recipients": self._get_recipient_statistics(),
            "subjects": self._get_subject_statistics(),
            "folders": self._get_folder_statistics(),
            "attachments": self._get_attachment_statistics(),
            "email_types": self._get_email_type_statistics(),
            "time_analysis": self._get_time_analysis(),
        }

        self.statistics = stats
        return stats

    def search_emails_by_content(
        self, query: str, max_results: int = 50
    ) -> List[Dict[str, Any]]:
        """
        Search emails by content

        Args:
            query: Search query
            max_results: Maximum number of results

        Returns:
            List of matching emails with context
        """
        if not self.emails:
            self.load_emails()

        results = []
        query_lower = query.lower()

        for email in self.emails:
            # Search in subject
            if query_lower in email.subject.lower():
                results.append(
                    {"email": email, "match_type": "subject", "relevance_score": 1.0}
                )
                continue

            # Search in body
            if query_lower in email.body.lower():
                results.append(
                    {"email": email, "match_type": "body", "relevance_score": 0.8}
                )
                continue

            # Search in sender
            if query_lower in email.sender.lower():
                results.append(
                    {"email": email, "match_type": "sender", "relevance_score": 0.6}
                )

        # Sort by relevance and limit results
        results.sort(key=lambda x: x["relevance_score"], reverse=True)
        return results[:max_results]

    def get_email_threads(self, min_thread_size: int = 3) -> List[Dict[str, Any]]:
        """
        Identify email threads

        Args:
            min_thread_size: Minimum number of emails in a thread

        Returns:
            List of email threads
        """
        if not self.emails:
            self.load_emails()

        # Group by subject (simple thread detection)
        subject_groups = {}
        for email in self.emails:
            # Clean subject for thread detection
            clean_subject = self._clean_subject_for_threading(email.subject)
            if clean_subject not in subject_groups:
                subject_groups[clean_subject] = []
            subject_groups[clean_subject].append(email)

        # Filter by minimum thread size
        threads = []
        for subject, emails in subject_groups.items():
            if len(emails) >= min_thread_size:
                # Sort by date
                emails.sort(key=lambda x: x.date)

                threads.append(
                    {
                        "subject": subject,
                        "emails": emails,
                        "participant_count": len(set(email.sender for email in emails)),
                        "email_count": len(emails),
                        "date_range": {"start": emails[0].date, "end": emails[-1].date},
                    }
                )

        # Sort by email count
        threads.sort(key=lambda x: x["email_count"], reverse=True)
        return threads

    def get_sentiment_analysis(self) -> Dict[str, Any]:
        """
        Basic sentiment analysis of emails

        Returns:
            Dictionary with sentiment analysis results
        """
        if not self.emails:
            self.load_emails()

        # Simple keyword-based sentiment analysis
        positive_words = [
            "good",
            "great",
            "excellent",
            "wonderful",
            "amazing",
            "fantastic",
            "love",
            "like",
            "happy",
            "pleased",
            "satisfied",
            "thank",
            "thanks",
            "appreciate",
            "awesome",
            "perfect",
            "best",
            "brilliant",
        ]

        negative_words = [
            "bad",
            "terrible",
            "awful",
            "horrible",
            "hate",
            "dislike",
            "angry",
            "disappointed",
            "frustrated",
            "annoyed",
            "problem",
            "issue",
            "error",
            "wrong",
            "fail",
            "broken",
            "worse",
            "worst",
        ]

        sentiment_counts = {"positive": 0, "negative": 0, "neutral": 0}

        for email in self.emails:
            text = f"{email.subject} {email.body}".lower()

            positive_count = sum(1 for word in positive_words if word in text)
            negative_count = sum(1 for word in negative_words if word in text)

            if positive_count > negative_count:
                sentiment_counts["positive"] += 1
            elif negative_count > positive_count:
                sentiment_counts["negative"] += 1
            else:
                sentiment_counts["neutral"] += 1

        total = len(self.emails)
        return {
            "counts": sentiment_counts,
            "percentages": {
                key: (count / total * 100) if total > 0 else 0
                for key, count in sentiment_counts.items()
            },
        }

    def get_email_patterns(self) -> Dict[str, Any]:
        """
        Analyze email patterns

        Returns:
            Dictionary with email patterns
        """
        if not self.emails:
            self.load_emails()

        # Time-based patterns
        hourly_distribution = Counter(email.date.hour for email in self.emails)
        daily_distribution = Counter(email.date.strftime("%A") for email in self.emails)
        monthly_distribution = Counter(
            email.date.strftime("%Y-%m") for email in self.emails
        )

        # Email length patterns
        body_lengths = [len(email.body) for email in self.emails]
        subject_lengths = [len(email.subject) for email in self.emails]

        # Attachment patterns
        emails_with_attachments = sum(1 for email in self.emails if email.attachments)
        total_attachments = sum(len(email.attachments) for email in self.emails)

        return {
            "time_patterns": {
                "hourly_distribution": dict(hourly_distribution),
                "daily_distribution": dict(daily_distribution),
                "monthly_distribution": dict(monthly_distribution),
            },
            "length_patterns": {
                "average_body_length": sum(body_lengths) / len(body_lengths)
                if body_lengths
                else 0,
                "average_subject_length": sum(subject_lengths) / len(subject_lengths)
                if subject_lengths
                else 0,
                "max_body_length": max(body_lengths) if body_lengths else 0,
                "min_body_length": min(body_lengths) if body_lengths else 0,
            },
            "attachment_patterns": {
                "emails_with_attachments": emails_with_attachments,
                "total_attachments": total_attachments,
                "attachments_per_email": total_attachments / len(self.emails)
                if self.emails
                else 0,
            },
        }

    def _get_date_range(self) -> Dict[str, Any]:
        """Get date range of emails"""
        if not self.emails:
            return {}

        dates = [email.date for email in self.emails]
        return {
            "earliest": min(dates),
            "latest": max(dates),
            "span_days": (max(dates) - min(dates)).days if dates else 0,
        }

    def _get_sender_statistics(self) -> Dict[str, Any]:
        """Get sender statistics"""
        sender_counts = Counter(email.sender for email in self.emails)
        total = len(self.emails)

        return {
            "top_senders": [
                {"sender": sender, "count": count, "percentage": (count / total * 100)}
                for sender, count in sender_counts.most_common(10)
            ],
            "unique_senders": len(sender_counts),
            "total_emails": total,
        }

    def _get_recipient_statistics(self) -> Dict[str, Any]:
        """Get recipient statistics"""
        all_recipients = []
        for email in self.emails:
            all_recipients.extend(email.recipients)
            all_recipients.extend(email.cc)
            all_recipients.extend(email.bcc)

        recipient_counts = Counter(all_recipients)
        total = len(all_recipients)

        return {
            "top_recipients": [
                {
                    "recipient": recipient,
                    "count": count,
                    "percentage": (count / total * 100),
                }
                for recipient, count in recipient_counts.most_common(10)
            ],
            "unique_recipients": len(recipient_counts),
            "total_recipients": total,
        }

    def _get_subject_statistics(self) -> Dict[str, Any]:
        """Get subject statistics"""
        subject_counts = Counter(email.subject for email in self.emails)

        return {
            "top_subjects": [
                {"subject": subject, "count": count}
                for subject, count in subject_counts.most_common(10)
            ],
            "unique_subjects": len(subject_counts),
        }

    def _get_folder_statistics(self) -> Dict[str, Any]:
        """Get folder statistics"""
        folder_counts = Counter(email.folder_path for email in self.emails)

        return {
            "folder_distribution": [
                {"folder": folder, "count": count}
                for folder, count in folder_counts.most_common()
            ]
        }

    def _get_attachment_statistics(self) -> Dict[str, Any]:
        """Get attachment statistics"""
        emails_with_attachments = sum(1 for email in self.emails if email.attachments)
        total_attachments = sum(len(email.attachments) for email in self.emails)

        # Get most common attachment types
        attachment_types = []
        for email in self.emails:
            for attachment in email.attachments:
                content_type = attachment.get("content_type", "").split("/")[0]
                attachment_types.append(content_type)

        type_counts = Counter(attachment_types)

        return {
            "emails_with_attachments": emails_with_attachments,
            "total_attachments": total_attachments,
            "attachments_per_email": total_attachments / len(self.emails)
            if self.emails
            else 0,
            "attachment_types": dict(type_counts),
        }

    def _get_email_type_statistics(self) -> Dict[str, Any]:
        """Get email type statistics"""
        email_types = {"read": 0, "unread": 0, "draft": 0, "sent": 0}

        for email in self.emails:
            if email.flags.get("read", False):
                email_types["read"] += 1
            else:
                email_types["unread"] += 1

            if email.flags.get("is_draft", False):
                email_types["draft"] += 1

            if email.flags.get("is_sent", False):
                email_types["sent"] += 1

        return email_types

    def _get_time_analysis(self) -> Dict[str, Any]:
        """Get time-based analysis"""
        if not self.emails:
            return {}

        # Hourly distribution
        hourly_counts = Counter(email.date.hour for email in self.emails)

        # Daily distribution
        daily_counts = Counter(email.date.strftime("%A") for email in self.emails)

        # Monthly distribution
        monthly_counts = Counter(email.date.strftime("%Y-%m") for email in self.emails)

        return {
            "hourly_distribution": dict(hourly_counts),
            "daily_distribution": dict(daily_counts),
            "monthly_distribution": dict(monthly_counts),
        }

    def _clean_subject_for_threading(self, subject: str) -> str:
        """Clean subject for thread detection"""
        # Remove common reply prefixes
        subject = re.sub(
            r"^(Re|Fwd|AW|Antwort|Weiterleitung):\s*", "", subject, flags=re.IGNORECASE
        )

        # Remove common email patterns
        subject = re.sub(r"\[.*?\]", "", subject)  # Remove brackets
        subject = re.sub(r"\{.*?\}", "", subject)  # Remove braces

        return subject.strip()
