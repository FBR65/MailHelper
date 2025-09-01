"""
Tests for Exchange integration components
"""

import pytest
import tempfile
import shutil
from pathlib import Path
from datetime import datetime, timezone
from unittest.mock import Mock, patch, MagicMock, call
from dataclasses import asdict

from src.exchange.models import (
    MailStatus,
    EmailAddress,
    MailAttachment,
    MailItem,
    MailFolder,
    MailSearchCriteria,
    MailSearchResult,
)
from src.core.exceptions import (
    MailProcessingError,
    ExchangeConnectionError,
    AuthenticationError,
)


class TestMailStatus:
    """Test MailStatus enum"""

    def test_mail_status_values(self):
        """Test mail status values"""
        assert MailStatus.UNREAD.value == "unread"
        assert MailStatus.READ.value == "read"
        assert MailStatus.ARCHIVED.value == "archived"
        assert MailStatus.DELETED.value == "deleted"


class TestEmailAddress:
    """Test EmailAddress model"""

    def test_email_address_with_name(self):
        """Test email address with name"""
        email = EmailAddress(email="test@example.com", name="Test User")
        assert email.email == "test@example.com"
        assert email.name == "Test User"
        assert str(email) == "Test User <test@example.com>"

    def test_email_address_without_name(self):
        """Test email address without name"""
        email = EmailAddress(email="test@example.com")
        assert email.email == "test@example.com"
        assert email.name is None
        assert str(email) == "test@example.com"

    def test_email_address_with_display_name(self):
        """Test email address with display name"""
        email = EmailAddress(
            email="test@example.com", name="Test User", display_name="Test Display"
        )
        assert email.email == "test@example.com"
        assert email.name == "Test User"
        assert email.display_name == "Test Display"
        assert str(email) == "Test User <test@example.com>"


class TestMailAttachment:
    """Test MailAttachment model"""

    def test_mail_attachment_basic(self):
        """Test basic mail attachment"""
        attachment = MailAttachment(
            name="test.pdf",
            content_type="application/pdf",
            size=1024,
            content_id="test-id",
            attachment_id="att-id",
        )
        assert attachment.name == "test.pdf"
        assert attachment.content_type == "application/pdf"
        assert attachment.size == 1024
        assert attachment.content_id == "test-id"
        assert attachment.attachment_id == "att-id"

    def test_get_size_mb(self):
        """Test getting size in MB"""
        attachment = MailAttachment(
            name="test.pdf", content_type="application/pdf", size=1024
        )
        assert attachment.get_size_mb() == 1024 / (1024 * 1024)

    def test_get_size_mb_zero(self):
        """Test getting size in MB for zero size"""
        attachment = MailAttachment(
            name="test.pdf", content_type="application/pdf", size=0
        )
        assert attachment.get_size_mb() == 0.0


class TestMailItem:
    """Test MailItem model"""

    def setup_method(self):
        """Setup test data"""
        self.sender = EmailAddress(email="sender@example.com", name="Sender")
        self.recipients = [
            EmailAddress(email="recipient1@example.com", name="Recipient 1"),
            EmailAddress(email="recipient2@example.com", name="Recipient 2"),
        ]
        self.cc = [EmailAddress(email="cc@example.com", name="CC")]
        self.bcc = [EmailAddress(email="bcc@example.com", name="BCC")]

        self.attachments = [
            MailAttachment(name="test1.pdf", content_type="application/pdf", size=1024),
            MailAttachment(name="test2.jpg", content_type="image/jpeg", size=2048),
        ]

        self.datetime_received = datetime(2023, 1, 1, 10, 0, 0, tzinfo=timezone.utc)
        self.datetime_sent = datetime(2023, 1, 1, 9, 0, 0, tzinfo=timezone.utc)

    def test_mail_item_basic(self):
        """Test basic mail item"""
        mail = MailItem(
            item_id="test-id",
            subject="Test Subject",
            sender=self.sender,
            recipients=self.recipients,
            cc=self.cc,
            bcc=self.bcc,
            body="Test body",
            body_html="<p>Test body</p>",
            datetime_received=self.datetime_received,
            datetime_sent=self.datetime_sent,
            importance="high",
            sensitivity="private",
            status=MailStatus.READ,
            attachments=self.attachments,
            folder_path="Inbox",
            thread_id="thread-123",
            conversation_id="conv-456",
            categories=["work", "important"],
            flags={"flagged": True, "starred": False},
        )

        assert mail.item_id == "test-id"
        assert mail.subject == "Test Subject"
        assert mail.sender == self.sender
        assert mail.recipients == self.recipients
        assert mail.cc == self.cc
        assert mail.bcc == self.bcc
        assert mail.body == "Test body"
        assert mail.body_html == "<p>Test body</p>"
        assert mail.datetime_received == self.datetime_received
        assert mail.datetime_sent == self.datetime_sent
        assert mail.importance == "high"
        assert mail.sensitivity == "private"
        assert mail.status == MailStatus.READ
        assert mail.attachments == self.attachments
        assert mail.folder_path == "Inbox"
        assert mail.thread_id == "thread-123"
        assert mail.conversation_id == "conv-456"
        assert mail.categories == ["work", "important"]
        assert mail.flags == {"flagged": True, "starred": False}

    def test_mail_item_defaults(self):
        """Test mail item with default values"""
        mail = MailItem(
            item_id="test-id",
            subject="Test Subject",
            sender=self.sender,
            recipients=self.recipients,
            datetime_received=self.datetime_received,
            datetime_sent=self.datetime_sent,
        )

        assert mail.cc == []
        assert mail.bcc == []
        assert mail.body == ""
        assert mail.body_html is None
        assert mail.importance == "normal"
        assert mail.sensitivity == "normal"
        assert mail.status == MailStatus.UNREAD
        assert mail.attachments == []
        assert mail.folder_path == ""
        assert mail.thread_id is None
        assert mail.conversation_id is None
        assert mail.categories == []
        assert mail.flags == {}

    def test_timezone_aware_datetime(self):
        """Test that datetime objects are timezone-aware"""
        mail = MailItem(
            item_id="test-id",
            subject="Test Subject",
            sender=self.sender,
            recipients=self.recipients,
            datetime_received=datetime(2023, 1, 1, 10, 0, 0),  # Naive datetime
            datetime_sent=datetime(2023, 1, 1, 9, 0, 0),  # Naive datetime
        )

        # Should be timezone-aware after __post_init__
        assert mail.datetime_received.tzinfo is not None
        assert mail.datetime_sent.tzinfo is not None

    def test_get_recipients_string(self):
        """Test getting recipients as string"""
        mail = MailItem(
            item_id="test-id",
            subject="Test Subject",
            sender=self.sender,
            recipients=self.recipients,
            cc=self.cc,
            bcc=self.bcc,
            datetime_received=self.datetime_received,
            datetime_sent=self.datetime_sent,
        )

        recipients_str = mail.get_recipients_string()
        expected = "Recipient 1 <recipient1@example.com>, Recipient 2 <recipient2@example.com>, CC <cc@example.com>, BCC <bcc@example.com>"
        assert recipients_str == expected

    def test_has_attachments(self):
        """Test checking for attachments"""
        # Mail with attachments
        mail_with_attachments = MailItem(
            item_id="test-id",
            subject="Test Subject",
            sender=self.sender,
            recipients=self.recipients,
            attachments=self.attachments,
            datetime_received=self.datetime_received,
            datetime_sent=self.datetime_sent,
        )
        assert mail_with_attachments.has_attachments() is True

        # Mail without attachments
        mail_without_attachments = MailItem(
            item_id="test-id",
            subject="Test Subject",
            sender=self.sender,
            recipients=self.recipients,
            datetime_received=self.datetime_received,
            datetime_sent=self.datetime_sent,
        )
        assert mail_without_attachments.has_attachments() is False

    def test_get_attachment_count(self):
        """Test getting attachment count"""
        mail = MailItem(
            item_id="test-id",
            subject="Test Subject",
            sender=self.sender,
            recipients=self.recipients,
            attachments=self.attachments,
            datetime_received=self.datetime_received,
            datetime_sent=self.datetime_sent,
        )
        assert mail.get_attachment_count() == 2

    def test_get_total_attachment_size(self):
        """Test getting total attachment size"""
        mail = MailItem(
            item_id="test-id",
            subject="Test Subject",
            sender=self.sender,
            recipients=self.recipients,
            attachments=self.attachments,
            datetime_received=self.datetime_received,
            datetime_sent=self.datetime_sent,
        )
        expected_size = (1024 + 2048) / (1024 * 1024)  # 3MB
        assert mail.get_total_attachment_size() == expected_size

    def test_to_dict(self):
        """Test converting to dictionary"""
        mail = MailItem(
            item_id="test-id",
            subject="Test Subject",
            sender=self.sender,
            recipients=self.recipients,
            cc=self.cc,
            bcc=self.bcc,
            body="Test body",
            body_html="<p>Test body</p>",
            datetime_received=self.datetime_received,
            datetime_sent=self.datetime_sent,
            importance="high",
            sensitivity="private",
            status=MailStatus.READ,
            attachments=self.attachments,
            folder_path="Inbox",
            thread_id="thread-123",
            conversation_id="conv-456",
            categories=["work", "important"],
            flags={"flagged": True, "starred": False},
        )

        mail_dict = mail.to_dict()

        assert mail_dict["item_id"] == "test-id"
        assert mail_dict["subject"] == "Test Subject"
        assert mail_dict["sender"] == "Sender <sender@example.com>"
        assert len(mail_dict["recipients"]) == 2
        assert mail_dict["body"] == "Test body"
        assert mail_dict["body_html"] == "<p>Test body</p>"
        assert mail_dict["datetime_received"] == self.datetime_received.isoformat()
        assert mail_dict["datetime_sent"] == self.datetime_sent.isoformat()
        assert mail_dict["importance"] == "high"
        assert mail_dict["sensitivity"] == "private"
        assert mail_dict["status"] == "read"
        assert len(mail_dict["attachments"]) == 2
        assert mail_dict["folder_path"] == "Inbox"
        assert mail_dict["thread_id"] == "thread-123"
        assert mail_dict["conversation_id"] == "conv-456"
        assert mail_dict["categories"] == ["work", "important"]
        assert mail_dict["flags"] == {"flagged": True, "starred": False}

    def test_from_dict(self):
        """Test creating from dictionary"""
        mail_dict = {
            "item_id": "test-id",
            "subject": "Test Subject",
            "sender": {"email": "sender@example.com", "name": "Sender"},
            "recipients": [
                {"email": "recipient1@example.com", "name": "Recipient 1"},
                {"email": "recipient2@example.com", "name": "Recipient 2"},
            ],
            "cc": [{"email": "cc@example.com", "name": "CC"}],
            "bcc": [{"email": "bcc@example.com", "name": "BCC"}],
            "body": "Test body",
            "body_html": "<p>Test body</p>",
            "datetime_received": self.datetime_received.isoformat(),
            "datetime_sent": self.datetime_sent.isoformat(),
            "importance": "high",
            "sensitivity": "private",
            "status": "read",
            "attachments": [
                {"name": "test1.pdf", "content_type": "application/pdf", "size": 1024},
                {"name": "test2.jpg", "content_type": "image/jpeg", "size": 2048},
            ],
            "folder_path": "Inbox",
            "thread_id": "thread-123",
            "conversation_id": "conv-456",
            "categories": ["work", "important"],
            "flags": {"flagged": True, "starred": False},
        }

        mail = MailItem.from_dict(mail_dict)

        assert mail.item_id == "test-id"
        assert mail.subject == "Test Subject"
        assert mail.sender.email == "sender@example.com"
        assert mail.sender.name == "Sender"
        assert len(mail.recipients) == 2
        assert mail.body == "Test body"
        assert mail.body_html == "<p>Test body</p>"
        assert mail.datetime_received == self.datetime_received
        assert mail.datetime_sent == self.datetime_sent
        assert mail.importance == "high"
        assert mail.sensitivity == "private"
        assert mail.status == MailStatus.READ
        assert len(mail.attachments) == 2
        assert mail.folder_path == "Inbox"
        assert mail.thread_id == "thread-123"
        assert mail.conversation_id == "conv-456"
        assert mail.categories == ["work", "important"]
        assert mail.flags == {"flagged": True, "starred": False}

    def test_from_dict_string_email_addresses(self):
        """Test creating from dictionary with string email addresses"""
        mail_dict = {
            "item_id": "test-id",
            "subject": "Test Subject",
            "sender": "sender@example.com",
            "recipients": ["recipient1@example.com", "recipient2@example.com"],
            "cc": ["cc@example.com"],
            "bcc": ["bcc@example.com"],
            "datetime_received": self.datetime_received.isoformat(),
            "datetime_sent": self.datetime_sent.isoformat(),
        }

        mail = MailItem.from_dict(mail_dict)

        assert mail.sender.email == "sender@example.com"
        assert mail.sender.name is None
        assert len(mail.recipients) == 2
        assert len(mail.cc) == 1
        assert len(mail.bcc) == 1


class TestMailFolder:
    """Test MailFolder model"""

    def test_mail_folder_basic(self):
        """Test basic mail folder"""
        folder = MailFolder(
            folder_id="folder-123",
            name="Inbox",
            display_name="Inbox",
            total_count=100,
            unread_count=25,
            folder_path="Inbox",
            parent_folder_id="root",
            child_folder_count=5,
            is_search_folder=False,
        )

        assert folder.folder_id == "folder-123"
        assert folder.name == "Inbox"
        assert folder.display_name == "Inbox"
        assert folder.total_count == 100
        assert folder.unread_count == 25
        assert folder.folder_path == "Inbox"
        assert folder.parent_folder_id == "root"
        assert folder.child_folder_count == 5
        assert folder.is_search_folder is False

    def test_get_unread_percentage(self):
        """Test getting unread percentage"""
        # Normal case
        folder = MailFolder(
            folder_id="folder-123",
            name="Inbox",
            display_name="Inbox",
            total_count=100,
            unread_count=25,
            folder_path="Inbox",
        )
        assert folder.get_unread_percentage() == 25.0

        # Zero total count
        folder_zero = MailFolder(
            folder_id="folder-123",
            name="Empty",
            display_name="Empty",
            total_count=0,
            unread_count=0,
            folder_path="Empty",
        )
        assert folder_zero.get_unread_percentage() == 0.0

        # Zero unread count
        folder_no_unread = MailFolder(
            folder_id="folder-123",
            name="AllRead",
            display_name="AllRead",
            total_count=50,
            unread_count=0,
            folder_path="AllRead",
        )
        assert folder_no_unread.get_unread_percentage() == 0.0

    def test_to_dict(self):
        """Test converting to dictionary"""
        folder = MailFolder(
            folder_id="folder-123",
            name="Inbox",
            display_name="Inbox",
            total_count=100,
            unread_count=25,
            folder_path="Inbox",
            parent_folder_id="root",
            child_folder_count=5,
            is_search_folder=False,
        )

        folder_dict = folder.to_dict()

        assert folder_dict["folder_id"] == "folder-123"
        assert folder_dict["name"] == "Inbox"
        assert folder_dict["display_name"] == "Inbox"
        assert folder_dict["total_count"] == 100
        assert folder_dict["unread_count"] == 25
        assert folder_dict["folder_path"] == "Inbox"
        assert folder_dict["parent_folder_id"] == "root"
        assert folder_dict["child_folder_count"] == 5
        assert folder_dict["is_search_folder"] is False
        assert folder_dict["unread_percentage"] == 25.0


class TestMailSearchCriteria:
    """Test MailSearchCriteria model"""

    def test_mail_search_criteria_basic(self):
        """Test basic mail search criteria"""
        criteria = MailSearchCriteria(
            subject_contains="test",
            body_contains="hello world",
            sender_contains="sender@example.com",
            recipient_contains="recipient@example.com",
            date_from=datetime(2023, 1, 1),
            date_to=datetime(2023, 12, 31),
            importance="high",
            sensitivity="private",
            has_attachments=True,
            categories=["work", "important"],
            status=MailStatus.READ,
            folder_ids=["folder1", "folder2"],
            limit=50,
            offset=10,
        )

        assert criteria.subject_contains == "test"
        assert criteria.body_contains == "hello world"
        assert criteria.sender_contains == "sender@example.com"
        assert criteria.recipient_contains == "recipient@example.com"
        assert criteria.date_from == datetime(2023, 1, 1)
        assert criteria.date_to == datetime(2023, 12, 31)
        assert criteria.importance == "high"
        assert criteria.sensitivity == "private"
        assert criteria.has_attachments is True
        assert criteria.categories == ["work", "important"]
        assert criteria.status == MailStatus.READ
        assert criteria.folder_ids == ["folder1", "folder2"]
        assert criteria.limit == 50
        assert criteria.offset == 10

    def test_mail_search_criteria_defaults(self):
        """Test mail search criteria with default values"""
        criteria = MailSearchCriteria()
        assert criteria.subject_contains is None
        assert criteria.body_contains is None
        assert criteria.sender_contains is None
        assert criteria.recipient_contains is None
        assert criteria.date_from is None
        assert criteria.date_to is None
        assert criteria.importance is None
        assert criteria.sensitivity is None
        assert criteria.has_attachments is None
        assert criteria.categories is None
        assert criteria.status is None
        assert criteria.folder_ids is None
        assert criteria.limit is None
        assert criteria.offset == 0

    def test_to_dict(self):
        """Test converting to dictionary"""
        criteria = MailSearchCriteria(
            subject_contains="test",
            sender_contains="sender@example.com",
            date_from=datetime(2023, 1, 1),
            date_to=datetime(2023, 12, 31),
            importance="high",
            has_attachments=True,
            status=MailStatus.READ,
            limit=50,
            offset=10,
        )

        criteria_dict = criteria.to_dict()

        assert criteria_dict["subject_contains"] == "test"
        assert criteria_dict["sender_contains"] == "sender@example.com"
        assert criteria_dict["date_from"] == datetime(2023, 1, 1).isoformat()
        assert criteria_dict["date_to"] == datetime(2023, 12, 31).isoformat()
        assert criteria_dict["importance"] == "high"
        assert criteria_dict["has_attachments"] is True
        assert criteria_dict["status"] == "read"
        assert criteria_dict["limit"] == 50
        assert criteria_dict["offset"] == 10

    def test_to_dict_empty(self):
        """Test converting empty criteria to dictionary"""
        criteria = MailSearchCriteria()
        criteria_dict = criteria.to_dict()
        assert criteria_dict["offset"] == 0
        assert len(criteria_dict) == 1  # Only offset should be present


class TestMailSearchResult:
    """Test MailSearchResult model"""

    def setup_method(self):
        """Setup test data"""
        self.mail1 = MailItem(
            item_id="mail1",
            subject="Test Subject 1",
            sender=EmailAddress(email="sender@example.com", name="Sender"),
            recipients=[EmailAddress(email="recipient@example.com", name="Recipient")],
            datetime_received=datetime(2023, 1, 1, 10, 0, 0, tzinfo=timezone.utc),
            datetime_sent=datetime(2023, 1, 1, 9, 0, 0, tzinfo=timezone.utc),
        )

        self.mail2 = MailItem(
            item_id="mail2",
            subject="Test Subject 2",
            sender=EmailAddress(email="sender2@example.com", name="Sender 2"),
            recipients=[
                EmailAddress(email="recipient2@example.com", name="Recipient 2")
            ],
            datetime_received=datetime(2023, 1, 2, 10, 0, 0, tzinfo=timezone.utc),
            datetime_sent=datetime(2023, 1, 2, 9, 0, 0, tzinfo=timezone.utc),
        )

        self.criteria = MailSearchCriteria(subject_contains="test")

    def test_mail_search_result_basic(self):
        """Test basic mail search result"""
        result = MailSearchResult(
            mails=[self.mail1, self.mail2],
            total_count=2,
            folder_id="folder-123",
            search_criteria=self.criteria,
        )

        assert result.mails == [self.mail1, self.mail2]
        assert result.total_count == 2
        assert result.folder_id == "folder-123"
        assert result.search_criteria == self.criteria

    def test_mail_search_result_defaults(self):
        """Test mail search result with default values"""
        result = MailSearchResult(mails=[self.mail1, self.mail2], total_count=2)
        assert result.mails == [self.mail1, self.mail2]
        assert result.total_count == 2
        assert result.folder_id is None
        assert result.search_criteria is None

    def test_to_dict(self):
        """Test converting to dictionary"""
        result = MailSearchResult(
            mails=[self.mail1, self.mail2],
            total_count=2,
            folder_id="folder-123",
            search_criteria=self.criteria,
        )

        result_dict = result.to_dict()

        assert len(result_dict["mails"]) == 2
        assert result_dict["total_count"] == 2
        assert result_dict["folder_id"] == "folder-123"
        assert result_dict["search_criteria"]["subject_contains"] == "test"

    def test_to_dict_no_criteria(self):
        """Test converting to dictionary without criteria"""
        result = MailSearchResult(mails=[self.mail1, self.mail2], total_count=2)
        result_dict = result.to_dict()
        assert result_dict["search_criteria"] is None
