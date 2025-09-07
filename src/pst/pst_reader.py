"""
PST file reader for MailHelper

Provides functionality to read and extract emails from .pst files.
"""

import logging
import os
from pathlib import Path
from typing import List, Dict, Any, Optional, Iterator, Union
from dataclasses import dataclass
from datetime import datetime
import email
from email import policy
from email.message import EmailMessage

try:
    import pypff

    PST_AVAILABLE = True
except ImportError:
    PST_AVAILABLE = False

from ..core.exceptions import ConfigurationError, LLMError
from ..core.logging_config import get_logger

logger = get_logger("pst_reader")


@dataclass
class EmailMessageData:
    """Data class for email messages"""

    subject: str
    sender: str
    recipients: List[str]
    cc: List[str]
    bcc: List[str]
    date: datetime
    body: str
    html_body: str
    attachments: List[Dict[str, Any]]
    message_id: str
    folder_path: str
    size: int
    flags: Dict[str, Any]


class PSTReader:
    """Reader for PST files"""

    def __init__(self, pst_file_path: Union[str, Path]):
        """
        Initialize PST reader

        Args:
            pst_file_path: Path to the PST file
        """
        if not PST_AVAILABLE:
            raise ConfigurationError(
                "pypff is required for PST support. Install with: pip install pypff"
            )

        self.pst_file_path = Path(pst_file_path)
        self.pst_file = None
        self.root_folder = None

        if not self.pst_file_path.exists():
            raise FileNotFoundError(f"PST file not found: {self.pst_file_path}")

        logger.info(f"Initialized PST reader for: {self.pst_file_path}")

    def open(self) -> None:
        """Open the PST file"""
        try:
            self.pst_file = pypff.file()
            self.pst_file.open(str(self.pst_file_path))
            self.root_folder = self.pst_file.get_root_folder()
            logger.info("PST file opened successfully")
        except Exception as e:
            error_msg = f"Failed to open PST file: {str(e)}"
            logger.error(error_msg)
            raise LLMError(error_msg) from e

    def close(self) -> None:
        """Close the PST file"""
        try:
            if self.pst_file:
                self.pst_file.close()
                self.pst_file = None
                self.root_folder = None
                logger.info("PST file closed")
        except Exception as e:
            logger.error(f"Error closing PST file: {str(e)}")

    def get_folders(self, folder=None) -> List[Dict[str, Any]]:
        """
        Get all folders in the PST file

        Args:
            folder: Starting folder (defaults to root)

        Returns:
            List of folder information
        """
        if not self.pst_file:
            self.open()

        folders = []
        current_folder = folder or self.root_folder

        for sub_folder in current_folder.sub_folders:
            folder_info = {
                "name": sub_folder.name,
                "path": self._get_folder_path(sub_folder),
                "folder_id": sub_folder.identifier,
                "total_items": sub_folder.get_number_of_sub_messages(),
                "total_subfolders": sub_folder.get_number_of_sub_folders(),
                "unread_count": self._get_unread_count(sub_folder),
            }
            folders.append(folder_info)

            # Recursively get subfolders
            if sub_folder.get_number_of_sub_folders() > 0:
                folder_info["subfolders"] = self.get_folders(sub_folder)

        return folders

    def get_emails(
        self, folder=None, limit: Optional[int] = None, include_attachments: bool = True
    ) -> Iterator[EmailMessageData]:
        """
        Get emails from a specific folder

        Args:
            folder: Folder to get emails from (defaults to root)
            limit: Maximum number of emails to return
            include_attachments: Whether to include attachment information

        Yields:
            EmailMessageData objects
        """
        if not self.pst_file:
            self.open()

        current_folder = folder or self.root_folder
        email_count = 0

        for message in current_folder.sub_messages:
            if limit and email_count >= limit:
                break

            try:
                email_data = self._extract_email_data(message, include_attachments)
                yield email_data
                email_count += 1

            except Exception as e:
                logger.warning(f"Failed to extract email data: {str(e)}")
                continue

    def search_emails(
        self,
        query: str,
        folder=None,
        limit: Optional[int] = None,
        search_fields: List[str] = None,
    ) -> Iterator[EmailMessageData]:
        """
        Search for emails matching a query

        Args:
            query: Search query
            folder: Folder to search in (defaults to root)
            limit: Maximum number of results
            search_fields: Fields to search in (subject, body, sender, recipients)

        Yields:
            EmailMessageData objects
        """
        if not search_fields:
            search_fields = ["subject", "body", "sender", "recipients"]

        search_query = query.lower()
        email_count = 0

        for email_data in self.get_emails(folder=folder, limit=limit):
            if limit and email_count >= limit:
                break

            # Check if query matches any of the specified fields
            match = False
            for field in search_fields:
                field_value = getattr(email_data, field, "").lower()
                if search_query in field_value:
                    match = True
                    break

            if match:
                yield email_data
                email_count += 1

    def get_email_by_id(self, message_id: str) -> Optional[EmailMessageData]:
        """
        Get a specific email by message ID

        Args:
            message_id: Message ID to search for

        Returns:
            EmailMessageData or None if not found
        """
        if not self.pst_file:
            self.open()

        # Search through all folders
        for folder in self.root_folder.sub_folders:
            for message in folder.sub_messages:
                try:
                    if str(message.identifier) == message_id:
                        return self._extract_email_data(message)
                except Exception:
                    continue

        return None

    def get_folder_statistics(self) -> Dict[str, Any]:
        """
        Get statistics about the PST file

        Returns:
            Dictionary with PST statistics
        """
        if not self.pst_file:
            self.open()

        total_emails = 0
        total_size = 0
        folder_stats = {}

        def _process_folder(folder, path=""):
            nonlocal total_emails, total_size

            folder_path = f"{path}/{folder.name}" if path else folder.name

            # Count emails in this folder
            folder_email_count = folder.get_number_of_sub_messages()
            total_emails += folder_email_count

            # Estimate folder size (rough approximation)
            folder_size = folder_email_count * 50 * 1024  # ~50KB per email
            total_size += folder_size

            folder_stats[folder_path] = {
                "email_count": folder_email_count,
                "subfolder_count": folder.get_number_of_sub_folders(),
                "estimated_size": folder_size,
            }

            # Process subfolders
            for sub_folder in folder.sub_folders:
                _process_folder(sub_folder, folder_path)

        _process_folder(self.root_folder)

        return {
            "total_emails": total_emails,
            "total_size": total_size,
            "folder_statistics": folder_stats,
            "pst_file_path": str(self.pst_file_path),
            "pst_file_size": self.pst_file_path.stat().st_size,
        }

    def _extract_email_data(
        self, message, include_attachments: bool = True
    ) -> EmailMessageData:
        """Extract email data from a PST message"""
        try:
            # Get basic message properties
            subject = message.subject or "No Subject"
            sender = message.sender_name or "Unknown Sender"
            date = message.creation_time or datetime.now()

            # Get recipients
            recipients = []
            cc = []
            bcc = []

            if message.recipients:
                for recipient in message.recipients:
                    recipient_data = {
                        "name": recipient.name or "",
                        "address": recipient.email_address or "",
                        "type": recipient.recipient_type or "to",
                    }

                    if recipient_data["type"] == "to":
                        recipients.append(recipient_data["address"])
                    elif recipient_data["type"] == "cc":
                        cc.append(recipient_data["address"])
                    elif recipient_data["type"] == "bcc":
                        bcc.append(recipient_data["address"])

            # Get message body
            body = message.plain_text_body or ""
            html_body = message.html_body or ""

            # Get attachments
            attachments = []
            if include_attachments and message.number_of_attachments > 0:
                for attachment in message.attachments:
                    attachment_info = {
                        "name": attachment.filename or "unnamed_attachment",
                        "size": attachment.size,
                        "content_type": attachment.content_type
                        or "application/octet-stream",
                        "attachment_id": attachment.identifier,
                    }
                    attachments.append(attachment_info)

            # Get message ID
            message_id = str(message.identifier)

            # Get folder path
            folder_path = self._get_folder_path(message.parent_folder)

            # Get message size
            size = message.size

            # Get flags
            flags = {
                "read": message.is_read,
                "has_attachments": message.number_of_attachments > 0,
                "is_draft": getattr(message, "is_draft", False),
                "is_sent": getattr(message, "is_sent", False),
                "is_replied": getattr(message, "is_replied", False),
                "is_forwarded": getattr(message, "is_forwarded", False),
            }

            return EmailMessageData(
                subject=subject,
                sender=sender,
                recipients=recipients,
                cc=cc,
                bcc=bcc,
                date=date,
                body=body,
                html_body=html_body,
                attachments=attachments,
                message_id=message_id,
                folder_path=folder_path,
                size=size,
                flags=flags,
            )

        except Exception as e:
            logger.error(f"Error extracting email data: {str(e)}")
            raise LLMError(f"Failed to extract email data: {str(e)}") from e

    def _get_folder_path(self, folder) -> str:
        """Get the full path of a folder"""
        path_parts = []
        current_folder = folder

        while current_folder:
            path_parts.append(current_folder.name)
            current_folder = current_folder.parent_folder

        path_parts.reverse()
        return "/".join(path_parts)

    def _get_unread_count(self, folder) -> int:
        """Get unread count for a folder"""
        try:
            return getattr(folder, "unread_count", 0)
        except Exception:
            return 0

    def __enter__(self):
        """Context manager entry"""
        self.open()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.close()
