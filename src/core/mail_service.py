"""
Mail service abstraction layer
"""

import logging
from typing import List, Optional, Dict, Any, Set
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum

from ..exchange.models import MailItem, MailFolder, MailSearchCriteria, MailSearchResult
from ..exchange.connector import ExchangeConnector, ConnectionConfig
from ..storage.credentials import CredentialManager, CredentialData
from ..core.exceptions import MailProcessingError, AuthenticationError
from ..core.config import Config
from .logging_config import get_logger

logger = get_logger("mail")


class MailServiceStatus(Enum):
    """Mail service status"""

    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    ERROR = "error"


@dataclass
class MailServiceConfig:
    """Mail service configuration"""

    email: str
    password: str
    domain: Optional[str] = None
    autodiscover: bool = True
    access_type: str = "delegate"
    timeout: int = 300
    server_url: Optional[str] = None
    cache_enabled: bool = True
    cache_ttl: int = 3600  # 1 hour


@dataclass
class MailStats:
    """Mail statistics"""

    total_mails: int = 0
    unread_mails: int = 0
    mails_with_attachments: int = 0
    average_mails_per_day: float = 0.0
    date_range: Dict[str, datetime] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "total_mails": self.total_mails,
            "unread_mails": self.unread_mails,
            "mails_with_attachments": self.mails_with_attachments,
            "average_mails_per_day": self.average_mails_per_day,
            "date_range": {
                "start": self.date_range.get("start").isoformat()
                if self.date_range.get("start")
                else None,
                "end": self.date_range.get("end").isoformat()
                if self.date_range.get("end")
                else None,
            },
        }


class MailService:
    """Mail service abstraction layer"""

    def __init__(
        self,
        config: MailServiceConfig,
        credential_manager: Optional[CredentialManager] = None,
    ):
        self.config = config
        self.credential_manager = credential_manager
        self.connector: Optional[ExchangeConnector] = None
        self.status = MailServiceStatus.DISCONNECTED
        self._cache: Dict[str, Any] = {}
        self._cache_timestamps: Dict[str, datetime] = {}

        logger.info(f"Initializing mail service for {config.email}")

    def connect(self) -> None:
        """Connect to mail service"""
        try:
            self.status = MailServiceStatus.CONNECTING

            # Get credentials
            if self.credential_manager:
                credential = self.credential_manager.get_credential(self.config.email)
                if not credential:
                    raise AuthenticationError(
                        f"No credentials found for {self.config.email}"
                    )

                # Update config with stored credentials
                self.config.password = credential.password
                self.config.domain = credential.domain

            # Create connection config
            connection_config = ConnectionConfig(
                email=self.config.email,
                password=self.config.password,
                domain=self.config.domain,
                autodiscover=self.config.autodiscover,
                access_type=self.config.access_type,
                timeout=self.config.timeout,
                server_url=self.config.server_url,
            )

            # Create connector
            self.connector = ExchangeConnector(connection_config)
            self.connector.connect()

            self.status = MailServiceStatus.CONNECTED
            logger.info(
                f"Successfully connected to mail service for {self.config.email}"
            )

        except Exception as e:
            self.status = MailServiceStatus.ERROR
            logger.error(f"Failed to connect to mail service: {str(e)}")
            raise

    def disconnect(self) -> None:
        """Disconnect from mail service"""
        try:
            if self.connector:
                self.connector.disconnect()
            self.status = MailServiceStatus.DISCONNECTED
            logger.info("Disconnected from mail service")
        except Exception as e:
            logger.error(f"Error during disconnect: {str(e)}")

    def get_status(self) -> MailServiceStatus:
        """Get current status"""
        return self.status

    def get_folders(self, use_cache: bool = True) -> List[MailFolder]:
        """Get mail folders"""
        try:
            if not self._ensure_connected():
                return []

            cache_key = "folders"
            if use_cache and self._is_cache_valid(cache_key):
                return self._cache[cache_key]

            folders = self.connector.get_folders()

            if use_cache:
                self._cache[cache_key] = folders
                self._cache_timestamps[cache_key] = datetime.now()

            return folders

        except Exception as e:
            logger.error(f"Failed to get folders: {str(e)}")
            raise MailProcessingError(f"Failed to get folders: {str(e)}")

    def get_inbox(self, use_cache: bool = True) -> MailFolder:
        """Get inbox folder"""
        try:
            if not self._ensure_connected():
                raise MailProcessingError("Not connected to mail service")

            cache_key = "inbox"
            if use_cache and self._is_cache_valid(cache_key):
                return self._cache[cache_key]

            inbox = self.connector.get_inbox()

            if use_cache:
                self._cache[cache_key] = inbox
                self._cache_timestamps[cache_key] = datetime.now()

            return inbox

        except Exception as e:
            logger.error(f"Failed to get inbox: {str(e)}")
            raise MailProcessingError(f"Failed to get inbox: {str(e)}")

    def get_mails(
        self,
        folder: MailFolder,
        criteria: Optional[MailSearchCriteria] = None,
        use_cache: bool = True,
    ) -> MailSearchResult:
        """Get mails from folder"""
        try:
            if not self._ensure_connected():
                return MailSearchResult(mails=[], total_count=0)

            # Create cache key
            cache_key = f"mails_{folder.folder_id}"
            if criteria:
                import hashlib

                criteria_str = str(criteria.to_dict())
                cache_key += f"_{hashlib.md5(criteria_str.encode()).hexdigest()}"

            if use_cache and self._is_cache_valid(cache_key):
                return self._cache[cache_key]

            result = self.connector.get_mails(folder, criteria)

            if use_cache:
                self._cache[cache_key] = result
                self._cache_timestamps[cache_key] = datetime.now()

            return result

        except Exception as e:
            logger.error(f"Failed to get mails: {str(e)}")
            raise MailProcessingError(f"Failed to get mails: {str(e)}")

    def search_mails(
        self, criteria: MailSearchCriteria, use_cache: bool = True
    ) -> MailSearchResult:
        """Search mails across all folders"""
        try:
            if not self._ensure_connected():
                return MailSearchResult(mails=[], total_count=0)

            # Create cache key
            import hashlib

            criteria_str = str(criteria.to_dict())
            cache_key = f"search_{hashlib.md5(criteria_str.encode()).hexdigest()}"

            if use_cache and self._is_cache_valid(cache_key):
                return self._cache[cache_key]

            result = self.connector.search_mails(criteria)

            if use_cache:
                self._cache[cache_key] = result
                self._cache_timestamps[cache_key] = datetime.now()

            return result

        except Exception as e:
            logger.error(f"Failed to search mails: {str(e)}")
            raise MailProcessingError(f"Failed to search mails: {str(e)}")

    def get_mail_by_id(
        self, mail_id: str, use_cache: bool = True
    ) -> Optional[MailItem]:
        """Get mail by ID"""
        try:
            if not self._ensure_connected():
                return None

            cache_key = f"mail_{mail_id}"

            if use_cache and self._is_cache_valid(cache_key):
                return self._cache[cache_key]

            mail = self.connector.get_mail_by_id(mail_id)

            if use_cache and mail:
                self._cache[cache_key] = mail
                self._cache_timestamps[cache_key] = datetime.now()

            return mail

        except Exception as e:
            logger.error(f"Failed to get mail by ID: {str(e)}")
            raise MailProcessingError(f"Failed to get mail by ID: {str(e)}")

    def get_recent_mails(self, days: int = 7, limit: int = 100) -> List[MailItem]:
        """Get recent mails from the last N days"""
        try:
            if not self._ensure_connected():
                return []

            # Calculate date range
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days)

            # Create search criteria
            criteria = MailSearchCriteria(
                date_from=start_date, date_to=end_date, limit=limit
            )

            # Search in inbox
            inbox = self.get_inbox()
            result = self.get_mails(inbox, criteria)

            return result.mails

        except Exception as e:
            logger.error(f"Failed to get recent mails: {str(e)}")
            raise MailProcessingError(f"Failed to get recent mails: {str(e)}")

    def get_unread_mails(self, limit: int = 50) -> List[MailItem]:
        """Get unread mails"""
        try:
            if not self._ensure_connected():
                return []

            # Create search criteria for unread mails
            criteria = MailSearchCriteria(limit=limit)

            # Search in inbox
            inbox = self.get_inbox()
            result = self.get_mails(inbox, criteria)

            # Filter unread mails
            unread_mails = [
                mail for mail in result.mails if mail.status.value == "unread"
            ]

            return unread_mails[:limit]

        except Exception as e:
            logger.error(f"Failed to get unread mails: {str(e)}")
            raise MailProcessingError(f"Failed to get unread mails: {str(e)}")

    def get_mails_with_attachments(self, limit: int = 50) -> List[MailItem]:
        """Get mails with attachments"""
        try:
            if not self._ensure_connected():
                return []

            # Create search criteria for mails with attachments
            criteria = MailSearchCriteria(has_attachments=True, limit=limit)

            # Search in inbox
            inbox = self.get_inbox()
            result = self.get_mails(inbox, criteria)

            return result.mails

        except Exception as e:
            logger.error(f"Failed to get mails with attachments: {str(e)}")
            raise MailProcessingError(f"Failed to get mails with attachments: {str(e)}")

    def get_mail_stats(self) -> MailStats:
        """Get mail statistics"""
        try:
            if not self._ensure_connected():
                return MailStats()

            # Get inbox stats
            inbox = self.get_inbox()

            # Get recent mails for date range
            recent_mails = self.get_recent_mails(days=30)

            # Calculate statistics
            total_mails = inbox.total_count
            unread_mails = inbox.unread_count
            mails_with_attachments = len(
                [mail for mail in recent_mails if mail.has_attachments()]
            )

            # Calculate date range
            if recent_mails:
                dates = [mail.datetime_received for mail in recent_mails]
                date_range = {"start": min(dates), "end": max(dates)}

                # Calculate average mails per day
                days_diff = (date_range["end"] - date_range["start"]).days + 1
                average_mails_per_day = (
                    len(recent_mails) / days_diff if days_diff > 0 else 0
                )
            else:
                date_range = {}
                average_mails_per_day = 0.0

            return MailStats(
                total_mails=total_mails,
                unread_mails=unread_mails,
                mails_with_attachments=mails_with_attachments,
                average_mails_per_day=average_mails_per_day,
                date_range=date_range,
            )

        except Exception as e:
            logger.error(f"Failed to get mail stats: {str(e)}")
            raise MailProcessingError(f"Failed to get mail stats: {str(e)}")

    def move_mail(self, mail_id: str, target_folder_path: str) -> bool:
        """Move mail to target folder"""
        try:
            if not self._ensure_connected():
                return False

            return self.connector.move_mail(mail_id, target_folder_path)

        except Exception as e:
            logger.error(f"Failed to move mail: {str(e)}")
            raise MailProcessingError(f"Failed to move mail: {str(e)}")

    def delete_mail(self, mail_id: str) -> bool:
        """Delete mail"""
        try:
            if not self._ensure_connected():
                return False

            return self.connector.delete_mail(mail_id)

        except Exception as e:
            logger.error(f"Failed to delete mail: {str(e)}")
            raise MailProcessingError(f"Failed to delete mail: {str(e)}")

    def send_mail(
        self,
        subject: str,
        body: str,
        recipients: List[str],
        cc: Optional[List[str]] = None,
        bcc: Optional[List[str]] = None,
        attachments: Optional[List[str]] = None,
    ) -> bool:
        """Send mail"""
        try:
            if not self._ensure_connected():
                return False

            return self.connector.send_mail(
                subject, body, recipients, cc, bcc, attachments
            )

        except Exception as e:
            logger.error(f"Failed to send mail: {str(e)}")
            raise MailProcessingError(f"Failed to send mail: {str(e)}")

    def _ensure_connected(self) -> bool:
        """Ensure connection is established"""
        if self.status == MailServiceStatus.CONNECTED:
            return True

        if self.status == MailServiceStatus.DISCONNECTED:
            self.connect()
            return self.status == MailServiceStatus.CONNECTED

        return False

    def _is_cache_valid(self, cache_key: str) -> bool:
        """Check if cache entry is valid"""
        if not self.config.cache_enabled:
            return False

        if cache_key not in self._cache_timestamps:
            return False

        cache_age = (datetime.now() - self._cache_timestamps[cache_key]).total_seconds()
        return cache_age < self.config.cache_ttl

    def clear_cache(self) -> None:
        """Clear all cache entries"""
        self._cache.clear()
        self._cache_timestamps.clear()
        logger.info("Cache cleared")

    def get_cache_info(self) -> Dict[str, Any]:
        """Get cache information"""
        return {
            "enabled": self.config.cache_enabled,
            "ttl": self.config.cache_ttl,
            "entries": len(self._cache),
            "timestamped_entries": len(self._cache_timestamps),
        }

    def get_connection_info(self) -> Dict[str, Any]:
        """Get connection information"""
        if self.connector:
            return self.connector.get_connection_info()
        return {"status": self.status.value, "email": self.config.email}
