"""
Exchange server connector with Autodiscover support
"""

import logging
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from dataclasses import dataclass

from exchangelib import (
    Account,
    Credentials,
    Configuration,
    DELEGATE,
    Message,
    Folder,
    items,
    attachments,
    Q,
    EWSTimeZone,
)
from exchangelib.errors import (
    UnauthorizedError,
    TransportError,
    AutoDiscoverError,
    ErrorInvalidOperation,
    ErrorItemNotFound,
    ErrorAccessDenied,
)

from .models import (
    MailItem,
    MailFolder,
    MailSearchCriteria,
    MailSearchResult,
    EmailAddress,
    MailAttachment,
    MailStatus,
)
from ..core.exceptions import (
    ExchangeConnectionError,
    AuthenticationError as CoreAuthenticationError,
    MailProcessingError,
)
from ..storage.credentials import CredentialData

logger = logging.getLogger(__name__)


@dataclass
class ConnectionConfig:
    """Connection configuration"""

    email: str
    password: str
    domain: Optional[str] = None
    autodiscover: bool = True
    access_type: str = "delegate"
    timeout: int = 300
    server_url: Optional[str] = None


class ExchangeConnector:
    """Exchange server connector with Autodiscover support"""

    def __init__(self, connection_config: ConnectionConfig):
        self.connection_config = connection_config
        self.account: Optional[Account] = None
        self.timezone = EWSTimeZone.localzone()
        self.connected = False

        logger.info(f"Initializing Exchange connector for {connection_config.email}")

    def connect(self) -> None:
        """Connect to Exchange server"""
        try:
            logger.info("Connecting to Exchange server...")

            # Create credentials
            credentials = Credentials(
                username=self.connection_config.email,
                password=self.connection_config.password,
            )

            # Configure connection
            if (
                self.connection_config.server_url
                and not self.connection_config.autodiscover
            ):
                # Manual configuration
                config = Configuration(
                    server=self.connection_config.server_url, credentials=credentials
                )
                autodiscover = False
            else:
                # Autodiscover
                config = None
                autodiscover = True

            # Create account
            self.account = Account(
                primary_smtp_address=self.connection_config.email,
                credentials=credentials,
                config=config,
                autodiscover=autodiscover,
                access_type=DELEGATE,
                locale="de_DE",
            )

            self.connected = True
            logger.info(
                f"Successfully connected to Exchange server for {self.connection_config.email}"
            )

        except UnauthorizedError as e:
            error_msg = f"Authentication failed: {str(e)}"
            logger.error(error_msg)
            raise CoreAuthenticationError(error_msg)
        except AutoDiscoverError as e:
            error_msg = f"Autodiscover failed: {str(e)}"
            logger.error(error_msg)
            raise ExchangeConnectionError(error_msg)
        except TransportError as e:
            error_msg = f"Transport error: {str(e)}"
            logger.error(error_msg)
            raise ExchangeConnectionError(error_msg)
        except Exception as e:
            error_msg = f"Failed to connect to Exchange server: {str(e)}"
            logger.error(error_msg)
            raise ExchangeConnectionError(error_msg)

    def disconnect(self) -> None:
        """Disconnect from Exchange server"""
        try:
            if self.account:
                # Clean up resources
                self.account = None
            self.connected = False
            logger.info("Disconnected from Exchange server")
        except Exception as e:
            logger.error(f"Error during disconnect: {str(e)}")

    def test_connection(self) -> bool:
        """Test connection to Exchange server"""
        try:
            if not self.connected:
                self.connect()

            # Try to access inbox
            inbox = self.account.inbox
            _ = inbox.total_count
            return True

        except Exception as e:
            logger.error(f"Connection test failed: {str(e)}")
            return False

    def get_folders(self, folder_path: Optional[str] = None) -> List[MailFolder]:
        """Get mail folders"""
        try:
            if not self.connected:
                self.connect()

            folders = []

            if folder_path:
                # Get specific folder
                folder = self.account.root / folder_path
                folders = [self._convert_folder(folder)]
            else:
                # Get all folders
                for folder in self.account.root.walk():
                    if not folder.is_distinguished:
                        continue

                    mail_folder = self._convert_folder(folder)
                    folders.append(mail_folder)

            return folders

        except Exception as e:
            logger.error(f"Failed to get folders: {str(e)}")
            raise MailProcessingError(f"Failed to get folders: {str(e)}")

    def get_inbox(self) -> MailFolder:
        """Get inbox folder"""
        try:
            if not self.connected:
                self.connect()

            inbox = self.account.inbox
            return self._convert_folder(inbox)

        except Exception as e:
            logger.error(f"Failed to get inbox: {str(e)}")
            raise MailProcessingError(f"Failed to get inbox: {str(e)}")

    def get_mails(
        self, folder: MailFolder, criteria: Optional[MailSearchCriteria] = None
    ) -> MailSearchResult:
        """Get mails from folder"""
        try:
            if not self.connected:
                self.connect()

            # Get folder
            exchange_folder = self.account.root / folder.folder_path

            # Build query
            query = Q()

            if criteria:
                if criteria.subject_contains:
                    query &= Q(subject__contains=criteria.subject_contains)
                if criteria.sender_contains:
                    query &= Q(sender__contains=criteria.sender_contains)
                if criteria.date_from:
                    query &= Q(datetime_received__gte=criteria.date_from)
                if criteria.date_to:
                    query &= Q(datetime_received__lte=criteria.date_to)
                if criteria.importance:
                    query &= Q(importance=criteria.importance)
                if criteria.sensitivity:
                    query &= Q(sensitivity=criteria.sensitivity)
                if criteria.has_attachments is not None:
                    if criteria.has_attachments:
                        query &= Q(has_attachments=True)
                    else:
                        query &= Q(has_attachments=False)

            # Execute query
            if query:
                items = exchange_folder.filter(query).order_by("-datetime_received")
            else:
                items = exchange_folder.all().order_by("-datetime_received")

            # Apply pagination
            if criteria and criteria.limit:
                offset = criteria.offset or 0
                items = items[offset : offset + criteria.limit]

            # Convert to MailItem objects
            mails = []
            for item in items:
                mail_item = self._convert_mail_item(item)
                mails.append(mail_item)

            # Get total count
            total_count = (
                len(exchange_folder.filter(query))
                if query
                else exchange_folder.total_count
            )

            return MailSearchResult(
                mails=mails,
                total_count=total_count,
                folder_id=folder.folder_id,
                search_criteria=criteria,
            )

        except Exception as e:
            logger.error(f"Failed to get mails: {str(e)}")
            raise MailProcessingError(f"Failed to get mails: {str(e)}")

    def get_mail_by_id(self, mail_id: str) -> Optional[MailItem]:
        """Get mail by ID"""
        try:
            if not self.connected:
                self.connect()

            # Search for mail across all folders
            for folder in self.account.root.walk():
                try:
                    item = folder.get(item_id=mail_id)
                    if item:
                        return self._convert_mail_item(item)
                except (ErrorItemNotFound, ErrorInvalidOperation):
                    continue

            return None

        except Exception as e:
            logger.error(f"Failed to get mail by ID: {str(e)}")
            raise MailProcessingError(f"Failed to get mail by ID: {str(e)}")

    def search_mails(self, criteria: MailSearchCriteria) -> MailSearchResult:
        """Search mails across all folders"""
        try:
            if not self.connected:
                self.connect()

            # Get all folders to search
            folders = self.get_folders()

            all_mails = []
            total_count = 0

            # Search in each folder
            for folder in folders:
                if criteria.folder_ids and folder.folder_id not in criteria.folder_ids:
                    continue

                result = self.get_mails(folder, criteria)
                all_mails.extend(result.mails)
                total_count += result.total_count

            # Sort by received date
            all_mails.sort(key=lambda x: x.datetime_received, reverse=True)

            # Apply pagination
            if criteria.limit:
                offset = criteria.offset or 0
                all_mails = all_mails[offset : offset + criteria.limit]

            return MailSearchResult(
                mails=all_mails, total_count=total_count, search_criteria=criteria
            )

        except Exception as e:
            logger.error(f"Failed to search mails: {str(e)}")
            raise MailProcessingError(f"Failed to search mails: {str(e)}")

    def move_mail(self, mail_id: str, target_folder_path: str) -> bool:
        """Move mail to target folder"""
        try:
            if not self.connected:
                self.connect()

            # Find mail
            mail = self.get_mail_by_id(mail_id)
            if not mail:
                return False

            # Get target folder
            target_folder = self.account.root / target_folder_path

            # Move mail
            exchange_mail = self.account.root / mail.folder_path / mail_id
            exchange_mail.move(target_folder)

            logger.info(f"Moved mail {mail_id} to {target_folder_path}")
            return True

        except Exception as e:
            logger.error(f"Failed to move mail: {str(e)}")
            raise MailProcessingError(f"Failed to move mail: {str(e)}")

    def delete_mail(self, mail_id: str) -> bool:
        """Delete mail"""
        try:
            if not self.connected:
                self.connect()

            # Find mail
            mail = self.get_mail_by_id(mail_id)
            if not mail:
                return False

            # Delete mail
            exchange_mail = self.account.root / mail.folder_path / mail_id
            exchange_mail.delete()

            logger.info(f"Deleted mail {mail_id}")
            return True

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
            if not self.connected:
                self.connect()

            # Create message
            message = Message(
                account=self.account,
                subject=subject,
                body=body,
                to_recipients=recipients,
                cc_recipients=cc or [],
                bcc_recipients=bcc or [],
            )

            # Add attachments if provided
            if attachments:
                for attachment_path in attachments:
                    message.attach(attachments.FileAttachment(name=attachment_path))

            # Send message
            message.send()

            logger.info(f"Sent mail: {subject}")
            return True

        except Exception as e:
            logger.error(f"Failed to send mail: {str(e)}")
            raise MailProcessingError(f"Failed to send mail: {str(e)}")

    def _convert_folder(self, folder: Folder) -> MailFolder:
        """Convert Exchange folder to MailFolder"""
        return MailFolder(
            folder_id=folder.id,
            name=folder.name,
            display_name=folder.display_name,
            total_count=folder.total_count,
            unread_count=folder.unread_count,
            folder_path=folder.folder_path,
            parent_folder_id=folder.parent_folder_id
            if hasattr(folder, "parent_folder_id")
            else None,
            child_folder_count=len(list(folder.children))
            if hasattr(folder, "children")
            else 0,
            is_search_folder=folder.is_search_folder
            if hasattr(folder, "is_search_folder")
            else False,
        )

    def _convert_mail_item(self, item: items.Item) -> MailItem:
        """Convert Exchange item to MailItem"""
        # Parse sender
        sender = EmailAddress(email=item.sender.email_address, name=item.sender.name)

        # Parse recipients
        recipients = []
        for recipient in item.to_recipients:
            recipients.append(
                EmailAddress(email=recipient.email_address, name=recipient.name)
            )

        # Parse CC recipients
        cc = []
        if hasattr(item, "cc_recipients"):
            for cc_recipient in item.cc_recipients:
                cc.append(
                    EmailAddress(
                        email=cc_recipient.email_address, name=cc_recipient.name
                    )
                )

        # Parse attachments
        attachments = []
        if hasattr(item, "attachments"):
            for attachment in item.attachments:
                attachments.append(
                    MailAttachment(
                        name=attachment.name,
                        content_type=attachment.content_type,
                        size=attachment.size,
                        content_id=attachment.content_id,
                        attachment_id=attachment.attachment_id,
                    )
                )

        # Determine status
        status = MailStatus.READ if item.is_read else MailStatus.UNREAD

        return MailItem(
            item_id=item.id,
            subject=item.subject,
            sender=sender,
            recipients=recipients,
            cc=cc,
            body=item.text_body or "",
            body_html=item.body or None,
            datetime_received=item.datetime_received,
            datetime_sent=item.datetime_sent,
            importance=item.importance or "normal",
            sensitivity=item.sensitivity or "normal",
            status=status,
            attachments=attachments,
            folder_path=item.folder.folder_path,
            thread_id=item.conversation_id
            if hasattr(item, "conversation_id")
            else None,
            conversation_id=item.conversation_id
            if hasattr(item, "conversation_id")
            else None,
            categories=item.categories if hasattr(item, "categories") else [],
            flags={},
        )

    def get_connection_info(self) -> Dict[str, Any]:
        """Get connection information"""
        return {
            "connected": self.connected,
            "email": self.connection_config.email,
            "autodiscover": self.connection_config.autodiscover,
            "access_type": self.connection_config.access_type,
            "server_url": self.connection_config.server_url,
        }
