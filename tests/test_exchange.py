"""
Tests for Exchange connector
"""

import unittest
import pytest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock, call
from datetime import datetime, timezone
from typing import List, Dict, Any

from src.exchange.connector import ExchangeConnector
from src.exchange.models import (
    MailItem,
    EmailAddress,
    MailStatus,
    MailAttachment,
    MailFolder,
)
from src.core.exceptions import ExchangeConnectionError, MailProcessingError


class TestExchangeConnector(unittest.TestCase):
    """Test ExchangeConnector"""

    def setUp(self):
        """Setup test environment"""
        self.temp_dir = Path(tempfile.mkdtemp())
        self.connector = ExchangeConnector()

        # Create test data
        self.sender = EmailAddress(email="sender@example.com", name="Sender Name")
        self.recipients = [
            EmailAddress(email="recipient1@example.com", name="Recipient 1"),
            EmailAddress(email="recipient2@example.com", name="Recipient 2"),
        ]
        self.cc = [EmailAddress(email="cc@example.com", name="CC Name")]
        self.bcc = [EmailAddress(email="bcc@example.com", name="BCC Name")]
        self.attachments = [
            MailAttachment(
                name="test.pdf",
                size=1024,
                content_type="application/pdf",
                content_id=None,
                attachment_id=None,
                content=b"test content",
            )
        ]

        self.datetime_sent = datetime(2023, 1, 1, 9, 0, 0, tzinfo=timezone.utc)
        self.datetime_received = datetime(2023, 1, 1, 10, 0, 0, tzinfo=timezone.utc)

    def tearDown(self):
        """Cleanup test environment"""
        shutil.rmtree(self.temp_dir)

    def test_init(self):
        """Test initialization"""
        self.assertIsNone(self.connector.service)
        self.assertFalse(self.connector.connected)

    @patch("src.exchange.connector.ExchangeService")
    def test_connect_success(self, mock_exchange_service):
        """Test successful connection"""
        mock_service_instance = Mock()
        mock_exchange_service.return_value = mock_service_instance

        result = self.connector.connect()

        self.assertTrue(result)
        self.assertTrue(self.connector.connected)
        self.assertEqual(self.connector.service, mock_service_instance)
        mock_exchange_service.assert_called_once()

    @patch("src.exchange.connector.ExchangeService")
    def test_connect_failure(self, mock_exchange_service):
        """Test connection failure"""
        mock_exchange_service.side_effect = Exception("Connection failed")

        with pytest.raises(ExchangeConnectionError):
            self.connector.connect()

        self.assertFalse(self.connector.connected)

    def test_disconnect(self):
        """Test disconnection"""
        self.connector.connected = True
        self.connector.service = Mock()

        self.connector.disconnect()

        self.assertFalse(self.connector.connected)
        self.assertIsNone(self.connector.service)

    @patch("src.exchange.connector.ExchangeService")
    def test_get_mails_basic(self, mock_exchange_service):
        """Test getting mails"""
        # Setup mock service
        mock_service_instance = Mock()
        mock_exchange_service.return_value = mock_service_instance

        # Mock mail data
        mock_mail_data = [
            {
                "item_id": "mail1",
                "subject": "Test Subject 1",
                "body": "Test body 1",
                "sender": {"email": "sender1@example.com", "name": "Sender 1"},
                "recipients": [
                    {"email": "recipient1@example.com", "name": "Recipient 1"}
                ],
                "datetime_sent": datetime(2023, 1, 1, 9, 0, 0, tzinfo=timezone.utc),
                "datetime_received": datetime(
                    2023, 1, 1, 10, 0, 0, tzinfo=timezone.utc
                ),
                "status": "unread",
            },
            {
                "item_id": "mail2",
                "subject": "Test Subject 2",
                "body": "Test body 2",
                "sender": {"email": "sender2@example.com", "name": "Sender 2"},
                "recipients": [
                    {"email": "recipient2@example.com", "name": "Recipient 2"}
                ],
                "datetime_sent": datetime(2023, 1, 1, 10, 0, 0, tzinfo=timezone.utc),
                "datetime_received": datetime(
                    2023, 1, 1, 11, 0, 0, tzinfo=timezone.utc
                ),
                "status": "read",
            },
        ]
        mock_service_instance.get_mails.return_value = mock_mail_data

        # Connect
        self.connector.connect()

        # Get mails
        mails = self.connector.get_mails()

        self.assertEqual(len(mails), 2)
        self.assertIsInstance(mails[0], MailItem)
        self.assertEqual(mails[0].item_id, "mail1")
        self.assertEqual(mails[0].subject, "Test Subject 1")
        self.assertEqual(mails[0].sender.email, "sender1@example.com")
        self.assertEqual(len(mails[0].recipients), 1)
        self.assertEqual(mails[0].recipients[0].email, "recipient1@example.com")
        self.assertEqual(
            mails[0].datetime_sent, datetime(2023, 1, 1, 9, 0, 0, tzinfo=timezone.utc)
        )
        self.assertEqual(
            mails[0].datetime_received,
            datetime(2023, 1, 1, 10, 0, 0, tzinfo=timezone.utc),
        )
        self.assertEqual(mails[0].status, MailStatus.UNREAD)

    @patch("src.exchange.connector.ExchangeService")
    def test_get_mails_with_filter(self, mock_exchange_service):
        """Test getting mails with filter"""
        # Setup mock service
        mock_service_instance = Mock()
        mock_exchange_service.return_value = mock_service_instance

        # Mock mail data
        mock_mail_data = [
            {
                "item_id": "mail1",
                "subject": "Test Subject 1",
                "body": "Test body 1",
                "sender": {"email": "sender1@example.com", "name": "Sender 1"},
                "recipients": [
                    {"email": "recipient1@example.com", "name": "Recipient 1"}
                ],
                "datetime_sent": datetime(2023, 1, 1, 9, 0, 0, tzinfo=timezone.utc),
                "datetime_received": datetime(
                    2023, 1, 1, 10, 0, 0, tzinfo=timezone.utc
                ),
                "status": "unread",
            }
        ]
        mock_service_instance.get_mails.return_value = mock_mail_data

        # Connect
        self.connector.connect()

        # Get mails with filter
        mails = self.connector.get_mails(limit=1, status="unread")

        self.assertEqual(len(mails), 1)
        mock_service_instance.get_mails.assert_called_once_with(
            limit=1, status="unread"
        )

    @patch("src.exchange.connector.ExchangeService")
    def test_get_mails_empty(self, mock_exchange_service):
        """Test getting mails when no mails exist"""
        # Setup mock service
        mock_service_instance = Mock()
        mock_exchange_service.return_value = mock_service_instance

        # Mock empty mail data
        mock_service_instance.get_mails.return_value = []

        # Connect
        self.connector.connect()

        # Get mails
        mails = self.connector.get_mails()

        self.assertEqual(len(mails), 0)

    @patch("src.exchange.connector.ExchangeService")
    def test_get_mail_by_id(self, mock_exchange_service):
        """Test getting mail by ID"""
        # Setup mock service
        mock_service_instance = Mock()
        mock_exchange_service.return_value = mock_service_instance

        # Mock mail data
        mock_mail_data = {
            "item_id": "mail1",
            "subject": "Test Subject 1",
            "body": "Test body 1",
            "sender": {"email": "sender1@example.com", "name": "Sender 1"},
            "recipients": [{"email": "recipient1@example.com", "name": "Recipient 1"}],
            "datetime_sent": datetime(2023, 1, 1, 9, 0, 0, tzinfo=timezone.utc),
            "datetime_received": datetime(2023, 1, 1, 10, 0, 0, tzinfo=timezone.utc),
            "status": "unread",
        }
        mock_service_instance.get_mail_by_id.return_value = mock_mail_data

        # Connect
        self.connector.connect()

        # Get mail by ID
        mail = self.connector.get_mail_by_id("mail1")

        self.assertIsInstance(mail, MailItem)
        self.assertEqual(mail.item_id, "mail1")
        self.assertEqual(mail.subject, "Test Subject 1")
        mock_service_instance.get_mail_by_id.assert_called_once_with("mail1")

    @patch("src.exchange.connector.ExchangeService")
    def test_get_mail_by_id_not_found(self, mock_exchange_service):
        """Test getting mail by ID when mail doesn't exist"""
        # Setup mock service
        mock_service_instance = Mock()
        mock_exchange_service.return_value = mock_service_instance

        # Mock None return value
        mock_service_instance.get_mail_by_id.return_value = None

        # Connect
        self.connector.connect()

        # Get mail by ID
        mail = self.connector.get_mail_by_id("nonexistent")

        self.assertIsNone(mail)

    @patch("src.exchange.connector.ExchangeService")
    def test_send_mail(self, mock_exchange_service):
        """Test sending mail"""
        # Setup mock service
        mock_service_instance = Mock()
        mock_exchange_service.return_value = mock_service_instance

        # Connect
        self.connector.connect()

        # Test mail data
        mail_data = {
            "subject": "Test Subject",
            "body": "Test body",
            "recipients": ["recipient@example.com"],
            "cc": ["cc@example.com"],
            "bcc": ["bcc@example.com"],
            "attachments": [],
        }

        # Send mail
        result = self.connector.send_mail(mail_data)

        self.assertTrue(result)
        mock_service_instance.send_mail.assert_called_once_with(mail_data)

    @patch("src.exchange.connector.ExchangeService")
    def test_send_mail_failure(self, mock_exchange_service):
        """Test sending mail failure"""
        # Setup mock service
        mock_service_instance = Mock()
        mock_exchange_service.return_value = mock_service_instance

        # Mock failure
        mock_service_instance.send_mail.side_effect = Exception("Send failed")

        # Connect
        self.connector.connect()

        # Test mail data
        mail_data = {
            "subject": "Test Subject",
            "body": "Test body",
            "recipients": ["recipient@example.com"],
            "cc": ["cc@example.com"],
            "bcc": ["bcc@example.com"],
            "attachments": [],
        }

        # Send mail
        with pytest.raises(MailProcessingError):
            self.connector.send_mail(mail_data)

    @patch("src.exchange.connector.ExchangeService")
    def test_update_mail_status(self, mock_exchange_service):
        """Test updating mail status"""
        # Setup mock service
        mock_service_instance = Mock()
        mock_exchange_service.return_value = mock_service_instance

        # Connect
        self.connector.connect()

        # Update mail status
        result = self.connector.update_mail_status("mail1", MailStatus.READ)

        self.assertTrue(result)
        mock_service_instance.update_mail_status.assert_called_once_with(
            "mail1", MailStatus.READ
        )

    @patch("src.exchange.connector.ExchangeService")
    def test_update_mail_status_failure(self, mock_exchange_service):
        """Test updating mail status failure"""
        # Setup mock service
        mock_service_instance = Mock()
        mock_exchange_service.return_value = mock_service_instance

        # Mock failure
        mock_service_instance.update_mail_status.side_effect = Exception(
            "Update failed"
        )

        # Connect
        self.connector.connect()

        # Update mail status
        with pytest.raises(MailProcessingError):
            self.connector.update_mail_status("mail1", MailStatus.READ)

    @patch("src.exchange.connector.ExchangeService")
    def test_get_folders(self, mock_exchange_service):
        """Test getting folders"""
        # Setup mock service
        mock_service_instance = Mock()
        mock_exchange_service.return_value = mock_service_instance

        # Mock folder data
        mock_folder_data = [
            {
                "id": "folder1",
                "name": "Inbox",
                "total_items": 10,
                "unread_items": 2,
            },
            {
                "id": "folder2",
                "name": "Sent Items",
                "total_items": 5,
                "unread_items": 0,
            },
        ]
        mock_service_instance.get_folders.return_value = mock_folder_data

        # Connect
        self.connector.connect()

        # Get folders
        folders = self.connector.get_folders()

        self.assertEqual(len(folders), 2)
        self.assertIsInstance(folders[0], MailFolder)
        self.assertEqual(folders[0].id, "folder1")
        self.assertEqual(folders[0].name, "Inbox")
        self.assertEqual(folders[0].total_items, 10)
        self.assertEqual(folders[0].unread_items, 2)

    @patch("src.exchange.connector.ExchangeService")
    def test_get_folders_empty(self, mock_exchange_service):
        """Test getting folders when no folders exist"""
        # Setup mock service
        mock_service_instance = Mock()
        mock_exchange_service.return_value = mock_service_instance

        # Mock empty folder data
        mock_service_instance.get_folders.return_value = []

        # Connect
        self.connector.connect()

        # Get folders
        folders = self.connector.get_folders()

        self.assertEqual(len(folders), 0)

    @patch("src.exchange.connector.ExchangeService")
    def test_get_folder_by_id(self, mock_exchange_service):
        """Test getting folder by ID"""
        # Setup mock service
        mock_service_instance = Mock()
        mock_exchange_service.return_value = mock_service_instance

        # Mock folder data
        mock_folder_data = {
            "id": "folder1",
            "name": "Inbox",
            "total_items": 10,
            "unread_items": 2,
        }
        mock_service_instance.get_folder_by_id.return_value = mock_folder_data

        # Connect
        self.connector.connect()

        # Get folder by ID
        folder = self.connector.get_folder_by_id("folder1")

        self.assertIsInstance(folder, MailFolder)
        self.assertEqual(folder.id, "folder1")
        self.assertEqual(folder.name, "Inbox")
        mock_service_instance.get_folder_by_id.assert_called_once_with("folder1")

    @patch("src.exchange.connector.ExchangeService")
    def test_get_folder_by_id_not_found(self, mock_exchange_service):
        """Test getting folder by ID when folder doesn't exist"""
        # Setup mock service
        mock_service_instance = Mock()
        mock_exchange_service.return_value = mock_service_instance

        # Mock None return value
        mock_service_instance.get_folder_by_id.return_value = None

        # Connect
        self.connector.connect()

        # Get folder by ID
        folder = self.connector.get_folder_by_id("nonexistent")

        self.assertIsNone(folder)

    @patch("src.exchange.connector.ExchangeService")
    def test_search_mails(self, mock_exchange_service):
        """Test searching mails"""
        # Setup mock service
        mock_service_instance = Mock()
        mock_exchange_service.return_value = mock_service_instance

        # Mock mail data
        mock_mail_data = [
            {
                "item_id": "mail1",
                "subject": "Test Subject 1",
                "body": "Test body 1",
                "sender": {"email": "sender1@example.com", "name": "Sender 1"},
                "recipients": [
                    {"email": "recipient1@example.com", "name": "Recipient 1"}
                ],
                "datetime_sent": datetime(2023, 1, 1, 9, 0, 0, tzinfo=timezone.utc),
                "datetime_received": datetime(
                    2023, 1, 1, 10, 0, 0, tzinfo=timezone.utc
                ),
                "status": "unread",
            }
        ]
        mock_service_instance.search_mails.return_value = mock_mail_data

        # Connect
        self.connector.connect()

        # Search mails
        mails = self.connector.search_mails("test")

        self.assertEqual(len(mails), 1)
        self.assertIsInstance(mails[0], MailItem)
        mock_service_instance.search_mails.assert_called_once_with("test")

    @patch("src.exchange.connector.ExchangeService")
    def test_search_mails_empty(self, mock_exchange_service):
        """Test searching mails when no mails found"""
        # Setup mock service
        mock_service_instance = Mock()
        mock_exchange_service.return_value = mock_service_instance

        # Mock empty mail data
        mock_service_instance.search_mails.return_value = []

        # Connect
        self.connector.connect()

        # Search mails
        mails = self.connector.search_mails("nonexistent")

        self.assertEqual(len(mails), 0)

    @patch("src.exchange.connector.ExchangeService")
    def test_search_mails_with_filter(self, mock_exchange_service):
        """Test searching mails with filter"""
        # Setup mock service
        mock_service_instance = Mock()
        mock_exchange_service.return_value = mock_service_instance

        # Mock mail data
        mock_mail_data = [
            {
                "item_id": "mail1",
                "subject": "Test Subject 1",
                "body": "Test body 1",
                "sender": {"email": "sender1@example.com", "name": "Sender 1"},
                "recipients": [
                    {"email": "recipient1@example.com", "name": "Recipient 1"}
                ],
                "datetime_sent": datetime(2023, 1, 1, 9, 0, 0, tzinfo=timezone.utc),
                "datetime_received": datetime(
                    2023, 1, 1, 10, 0, 0, tzinfo=timezone.utc
                ),
                "status": "unread",
            }
        ]
        mock_service_instance.search_mails.return_value = mock_mail_data

        # Connect
        self.connector.connect()

        # Search mails with filter
        mails = self.connector.search_mails("test", limit=1, status="unread")

        self.assertEqual(len(mails), 1)
        mock_service_instance.search_mails.assert_called_once_with(
            "test", limit=1, status="unread"
        )

    @patch("src.exchange.connector.ExchangeService")
    def test_get_attachment(self, mock_exchange_service):
        """Test getting attachment"""
        # Setup mock service
        mock_service_instance = Mock()
        mock_exchange_service.return_value = mock_service_instance

        # Mock attachment data
        mock_attachment_data = {
            "name": "test.pdf",
            "content": b"test content",
            "content_type": "application/pdf",
        }
        mock_service_instance.get_attachment.return_value = mock_attachment_data

        # Connect
        self.connector.connect()

        # Get attachment
        attachment = self.connector.get_attachment("mail1", "attachment1")

        self.assertIsNotNone(attachment)
        self.assertEqual(attachment["name"], "test.pdf")
        self.assertEqual(attachment["content"], b"test content")
        mock_service_instance.get_attachment.assert_called_once_with(
            "mail1", "attachment1"
        )

    @patch("src.exchange.connector.ExchangeService")
    def test_get_attachment_failure(self, mock_exchange_service):
        """Test getting attachment failure"""
        # Setup mock service
        mock_service_instance = Mock()
        mock_exchange_service.return_value = mock_service_instance

        # Mock failure
        mock_service_instance.get_attachment.side_effect = Exception(
            "Attachment not found"
        )

        # Connect
        self.connector.connect()

        # Get attachment
        with pytest.raises(MailProcessingError):
            self.connector.get_attachment("mail1", "attachment1")

    @patch("src.exchange.connector.ExchangeService")
    def test_get_attachment_not_found(self, mock_exchange_service):
        """Test getting attachment when not found"""
        # Setup mock service
        mock_service_instance = Mock()
        mock_exchange_service.return_value = mock_service_instance

        # Mock None return value
        mock_service_instance.get_attachment.return_value = None

        # Connect
        self.connector.connect()

        # Get attachment
        attachment = self.connector.get_attachment("mail1", "nonexistent")

        self.assertIsNone(attachment)

    @patch("src.exchange.connector.ExchangeService")
    def test_health_check(self, mock_exchange_service):
        """Test health check"""
        # Setup mock service
        mock_service_instance = Mock()
        mock_exchange_service.return_value = mock_service_instance

        # Mock health check
        mock_service_instance.health_check.return_value = True

        # Connect
        self.connector.connect()

        # Health check
        result = self.connector.health_check()

        self.assertTrue(result)
        mock_service_instance.health_check.assert_called_once()

    @patch("src.exchange.connector.ExchangeService")
    def test_health_check_failure(self, mock_exchange_service):
        """Test health check failure"""
        # Setup mock service
        mock_service_instance = Mock()
        mock_exchange_service.return_value = mock_service_instance

        # Mock failure
        mock_service_instance.health_check.side_effect = Exception(
            "Health check failed"
        )

        # Connect
        self.connector.connect()

        # Health check
        result = self.connector.health_check()

        self.assertFalse(result)

    def test_health_check_not_connected(self):
        """Test health check when not connected"""
        # Don't connect
        result = self.connector.health_check()

        self.assertFalse(result)

    @patch("src.exchange.connector.ExchangeService")
    def test_reconnect(self, mock_exchange_service):
        """Test reconnection"""
        # Setup mock service
        mock_service_instance = Mock()
        mock_exchange_service.return_value = mock_service_instance

        # Connect first time
        self.connector.connect()

        # Disconnect
        self.connector.disconnect()

        # Reconnect
        result = self.connector.reconnect()

        self.assertTrue(result)
        self.assertTrue(self.connector.connected)
        self.assertEqual(self.connector.service, mock_service_instance)

    @patch("src.exchange.connector.ExchangeService")
    def test_reconnect_failure(self, mock_exchange_service):
        """Test reconnection failure"""
        # Setup mock service
        mock_service_instance = Mock()
        mock_exchange_service.return_value = mock_service_instance

        # Connect first time
        self.connector.connect()

        # Disconnect
        self.connector.disconnect()

        # Mock failure on second connection
        mock_exchange_service.side_effect = Exception("Reconnection failed")

        # Reconnect
        with pytest.raises(ExchangeConnectionError):
            self.connector.reconnect()

        self.assertFalse(self.connector.connected)

    @patch("src.exchange.connector.ExchangeService")
    def test_is_connected(self, mock_exchange_service):
        """Test connection status"""
        # Setup mock service
        mock_service_instance = Mock()
        mock_exchange_service.return_value = mock_service_instance

        # Test when not connected
        self.assertFalse(self.connector.is_connected())

        # Connect
        self.connector.connect()

        # Test when connected
        self.assertTrue(self.connector.is_connected())

    @patch("src.exchange.connector.ExchangeService")
    def test_get_service_info(self, mock_exchange_service):
        """Test getting service info"""
        # Setup mock service
        mock_service_instance = Mock()
        mock_exchange_service.return_value = mock_service_instance

        # Mock service info
        mock_service_instance.get_service_info.return_value = {
            "version": "1.0.0",
            "server": "exchange.example.com",
            "api_version": "v2.0",
        }

        # Connect
        self.connector.connect()

        # Get service info
        info = self.connector.get_service_info()

        self.assertEqual(info["version"], "1.0.0")
        self.assertEqual(info["server"], "exchange.example.com")
        self.assertEqual(info["api_version"], "v2.0")
        mock_service_instance.get_service_info.assert_called_once()

    @patch("src.exchange.connector.ExchangeService")
    def test_get_service_info_not_connected(self, mock_exchange_service):
        """Test getting service info when not connected"""
        # Don't connect
        info = self.connector.get_service_info()

        self.assertEqual(info, {})

    @patch("src.exchange.connector.ExchangeService")
    def test_get_service_info_failure(self, mock_exchange_service):
        """Test getting service info failure"""
        # Setup mock service
        mock_service_instance = Mock()
        mock_exchange_service.return_value = mock_service_instance

        # Mock failure
        mock_service_instance.get_service_info.side_effect = Exception(
            "Service info not available"
        )

        # Connect
        self.connector.connect()

        # Get service info
        info = self.connector.get_service_info()

        self.assertEqual(info, {})

    @patch("src.exchange.connector.ExchangeService")
    def test_move_mail(self, mock_exchange_service):
        """Test moving mail"""
        # Setup mock service
        mock_service_instance = Mock()
        mock_exchange_service.return_value = mock_service_instance

        # Mock mail data
        mock_mail_data = {
            "item_id": "mail1",
            "subject": "Test Subject",
            "folder_path": "Inbox",
        }
        mock_service_instance.get_mail_by_id.return_value = mock_mail_data

        # Mock folder
        mock_folder = Mock()
        mock_folder.folder_path = "Archive"
        mock_service_instance.get_folder_by_id.return_value = mock_folder

        # Connect
        self.connector.connect()

        # Move mail
        result = self.connector.move_mail("mail1", "Archive")

        self.assertTrue(result)
        mock_service_instance.get_mail_by_id.assert_called_once_with("mail1")
        mock_service_instance.get_folder_by_id.assert_called_once_with("Archive")

    @patch("src.exchange.connector.ExchangeService")
    def test_move_mail_failure(self, mock_exchange_service):
        """Test moving mail failure"""
        # Setup mock service
        mock_service_instance = Mock()
        mock_exchange_service.return_value = mock_service_instance

        # Mock failure
        mock_service_instance.move_mail.side_effect = Exception("Move failed")

        # Connect
        self.connector.connect()

        # Move mail
        with pytest.raises(MailProcessingError):
            self.connector.move_mail("mail1", "Archive")

    @patch("src.exchange.connector.ExchangeService")
    def test_delete_mail(self, mock_exchange_service):
        """Test deleting mail"""
        # Setup mock service
        mock_service_instance = Mock()
        mock_exchange_service.return_value = mock_service_instance

        # Mock mail data
        mock_mail_data = {
            "item_id": "mail1",
            "subject": "Test Subject",
            "folder_path": "Inbox",
        }
        mock_service_instance.get_mail_by_id.return_value = mock_mail_data

        # Connect
        self.connector.connect()

        # Delete mail
        result = self.connector.delete_mail("mail1")

        self.assertTrue(result)
        mock_service_instance.get_mail_by_id.assert_called_once_with("mail1")

    @patch("src.exchange.connector.ExchangeService")
    def test_delete_mail_failure(self, mock_exchange_service):
        """Test deleting mail failure"""
        # Setup mock service
        mock_service_instance = Mock()
        mock_exchange_service.return_value = mock_service_instance

        # Mock failure
        mock_service_instance.delete_mail.side_effect = Exception("Delete failed")

        # Connect
        self.connector.connect()

        # Delete mail
        with pytest.raises(MailProcessingError):
            self.connector.delete_mail("mail1")

    @patch("src.exchange.connector.ExchangeService")
    def test_get_inbox(self, mock_exchange_service):
        """Test getting inbox"""
        # Setup mock service
        mock_service_instance = Mock()
        mock_exchange_service.return_value = mock_service_instance

        # Mock inbox data
        mock_inbox_data = {
            "id": "inbox",
            "name": "Inbox",
            "total_items": 10,
            "unread_items": 2,
            "folder_path": "/Inbox",
        }
        mock_service_instance.get_inbox.return_value = mock_inbox_data

        # Connect
        self.connector.connect()

        # Get inbox
        inbox = self.connector.get_inbox()

        self.assertIsInstance(inbox, MailFolder)
        self.assertEqual(inbox.id, "inbox")
        self.assertEqual(inbox.name, "Inbox")
        self.assertEqual(inbox.total_items, 10)
        self.assertEqual(inbox.unread_items, 2)
        mock_service_instance.get_inbox.assert_called_once()

    @patch("src.exchange.connector.ExchangeService")
    def test_get_inbox_failure(self, mock_exchange_service):
        """Test getting inbox failure"""
        # Setup mock service
        mock_service_instance = Mock()
        mock_exchange_service.return_value = mock_service_instance

        # Mock failure
        mock_service_instance.get_inbox.side_effect = Exception("Inbox not found")

        # Connect
        self.connector.connect()

        # Get inbox
        with pytest.raises(MailProcessingError):
            self.connector.get_inbox()

    @patch("src.exchange.connector.ExchangeService")
    def test_test_connection(self, mock_exchange_service):
        """Test connection test"""
        # Setup mock service
        mock_service_instance = Mock()
        mock_exchange_service.return_value = mock_service_instance

        # Mock connection test
        mock_service_instance.test_connection.return_value = True

        # Connect
        self.connector.connect()

        # Test connection
        result = self.connector.test_connection()

        self.assertTrue(result)
        mock_service_instance.test_connection.assert_called_once()

    @patch("src.exchange.connector.ExchangeService")
    def test_test_connection_failure(self, mock_exchange_service):
        """Test connection test failure"""
        # Setup mock service
        mock_service_instance = Mock()
        mock_exchange_service.return_value = mock_service_instance

        # Mock failure
        mock_service_instance.test_connection.side_effect = Exception(
            "Connection test failed"
        )

        # Connect
        self.connector.connect()

        # Test connection
        result = self.connector.test_connection()

        self.assertFalse(result)

    def test_test_connection_not_connected(self):
        """Test connection test when not connected"""
        # Don't connect
        result = self.connector.test_connection()

        self.assertFalse(result)

    @patch("src.exchange.connector.ExchangeService")
    def test_get_connection_info(self, mock_exchange_service):
        """Test getting connection info"""
        # Setup mock service
        mock_service_instance = Mock()
        mock_exchange_service.return_value = mock_service_instance

        # Connect
        self.connector.connect()

        # Get connection info
        info = self.connector.get_connection_info()

        self.assertTrue(info["connected"])
        self.assertEqual(info["email"], "test@example.com")
        self.assertTrue(info["autodiscover"])
        self.assertEqual(info["access_type"], "delegate")
        self.assertIsNone(info["server_url"])

    def test_get_connection_info_not_connected(self):
        """Test getting connection info when not connected"""
        # Don't connect
        info = self.connector.get_connection_info()

        self.assertFalse(info["connected"])
        self.assertEqual(info["email"], "test@example.com")
        self.assertTrue(info["autodiscover"])
        self.assertEqual(info["access_type"], "delegate")
        self.assertIsNone(info["server_url"])

    @patch("src.exchange.connector.ExchangeService")
    def test_send_mail_with_attachments(self, mock_exchange_service):
        """Test sending mail with attachments"""
        # Setup mock service
        mock_service_instance = Mock()
        mock_exchange_service.return_value = mock_service_instance

        # Connect
        self.connector.connect()

        # Test mail data with attachments
        mail_data = {
            "subject": "Test Subject",
            "body": "Test body",
            "recipients": ["recipient@example.com"],
            "attachments": ["file1.pdf", "file2.docx"],
        }

        # Send mail
        result = self.connector.send_mail(mail_data)

        self.assertTrue(result)
        mock_service_instance.send_mail.assert_called_once_with(mail_data)

    @patch("src.exchange.connector.ExchangeService")
    def test_send_mail_with_cc_bcc(self, mock_exchange_service):
        """Test sending mail with CC and BCC"""
        # Setup mock service
        mock_service_instance = Mock()
        mock_exchange_service.return_value = mock_service_instance

        # Connect
        self.connector.connect()

        # Test mail data with CC and BCC
        mail_data = {
            "subject": "Test Subject",
            "body": "Test body",
            "recipients": ["recipient@example.com"],
            "cc": ["cc@example.com"],
            "bcc": ["bcc@example.com"],
            "attachments": [],
        }

        # Send mail
        result = self.connector.send_mail(mail_data)

        self.assertTrue(result)
        mock_service_instance.send_mail.assert_called_once_with(mail_data)

    @patch("src.exchange.connector.ExchangeService")
    def test_get_mails_with_date_range(self, mock_exchange_service):
        """Test getting mails with date range"""
        # Setup mock service
        mock_service_instance = Mock()
        mock_exchange_service.return_value = mock_service_instance

        # Mock mail data
        mock_mail_data = [
            {
                "item_id": "mail1",
                "subject": "Test Subject 1",
                "body": "Test body 1",
                "sender": {"email": "sender1@example.com", "name": "Sender 1"},
                "recipients": [
                    {"email": "recipient1@example.com", "name": "Recipient 1"}
                ],
                "datetime_sent": datetime(2023, 1, 1, 9, 0, 0, tzinfo=timezone.utc),
                "datetime_received": datetime(
                    2023, 1, 1, 10, 0, 0, tzinfo=timezone.utc
                ),
                "status": "unread",
            }
        ]
        mock_service_instance.get_mails.return_value = mock_mail_data

        # Connect
        self.connector.connect()

        # Get mails with date range
        from datetime import date

        mails = self.connector.get_mails(
            date_from=date(2023, 1, 1), date_to=date(2023, 1, 2)
        )

        self.assertEqual(len(mails), 1)
        mock_service_instance.get_mails.assert_called_once_with(
            date_from=date(2023, 1, 1), date_to=date(2023, 1, 2)
        )

    @patch("src.exchange.connector.ExchangeService")
    def test_get_mails_with_importance_filter(self, mock_exchange_service):
        """Test getting mails with importance filter"""
        # Setup mock service
        mock_service_instance = Mock()
        mock_exchange_service.return_value = mock_service_instance

        # Mock mail data
        mock_mail_data = [
            {
                "item_id": "mail1",
                "subject": "Test Subject 1",
                "body": "Test body 1",
                "sender": {"email": "sender1@example.com", "name": "Sender 1"},
                "recipients": [
                    {"email": "recipient1@example.com", "name": "Recipient 1"}
                ],
                "datetime_sent": datetime(2023, 1, 1, 9, 0, 0, tzinfo=timezone.utc),
                "datetime_received": datetime(
                    2023, 1, 1, 10, 0, 0, tzinfo=timezone.utc
                ),
                "status": "unread",
                "importance": "high",
            }
        ]
        mock_service_instance.get_mails.return_value = mock_mail_data

        # Connect
        self.connector.connect()

        # Get mails with importance filter
        mails = self.connector.get_mails(importance="high")

        self.assertEqual(len(mails), 1)
        mock_service_instance.get_mails.assert_called_once_with(importance="high")

    @patch("src.exchange.connector.ExchangeService")
    def test_get_mails_with_has_attachments_filter(self, mock_exchange_service):
        """Test getting mails with has_attachments filter"""
        # Setup mock service
        mock_service_instance = Mock()
        mock_exchange_service.return_value = mock_service_instance

        # Mock mail data
        mock_mail_data = [
            {
                "item_id": "mail1",
                "subject": "Test Subject 1",
                "body": "Test body 1",
                "sender": {"email": "sender1@example.com", "name": "Sender 1"},
                "recipients": [
                    {"email": "recipient1@example.com", "name": "Recipient 1"}
                ],
                "datetime_sent": datetime(2023, 1, 1, 9, 0, 0, tzinfo=timezone.utc),
                "datetime_received": datetime(
                    2023, 1, 1, 10, 0, 0, tzinfo=timezone.utc
                ),
                "status": "unread",
                "has_attachments": True,
            }
        ]
        mock_service_instance.get_mails.return_value = mock_mail_data

        # Connect
        self.connector.connect()

        # Get mails with has_attachments filter
        mails = self.connector.get_mails(has_attachments=True)

        self.assertEqual(len(mails), 1)
        mock_service_instance.get_mails.assert_called_once_with(has_attachments=True)

    @patch("src.exchange.connector.ExchangeService")
    def test_get_mails_with_pagination(self, mock_exchange_service):
        """Test getting mails with pagination"""
        # Setup mock service
        mock_service_instance = Mock()
        mock_exchange_service.return_value = mock_service_instance

        # Mock mail data
        mock_mail_data = [
            {
                "item_id": "mail1",
                "subject": "Test Subject 1",
                "body": "Test body 1",
                "sender": {"email": "sender1@example.com", "name": "Sender 1"},
                "recipients": [
                    {"email": "recipient1@example.com", "name": "Recipient 1"}
                ],
                "datetime_sent": datetime(2023, 1, 1, 9, 0, 0, tzinfo=timezone.utc),
                "datetime_received": datetime(
                    2023, 1, 1, 10, 0, 0, tzinfo=timezone.utc
                ),
                "status": "unread",
            }
        ]
        mock_service_instance.get_mails.return_value = mock_mail_data

        # Connect
        self.connector.connect()

        # Get mails with pagination
        mails = self.connector.get_mails(limit=10, offset=5)

        self.assertEqual(len(mails), 1)
        mock_service_instance.get_mails.assert_called_once_with(limit=10, offset=5)

    @patch("src.exchange.connector.ExchangeService")
    def test_get_mails_with_sender_filter(self, mock_exchange_service):
        """Test getting mails with sender filter"""
        # Setup mock service
        mock_service_instance = Mock()
        mock_exchange_service.return_value = mock_service_instance

        # Mock mail data
        mock_mail_data = [
            {
                "item_id": "mail1",
                "subject": "Test Subject 1",
                "body": "Test body 1",
                "sender": {"email": "sender1@example.com", "name": "Sender 1"},
                "recipients": [
                    {"email": "recipient1@example.com", "name": "Recipient 1"}
                ],
                "datetime_sent": datetime(2023, 1, 1, 9, 0, 0, tzinfo=timezone.utc),
                "datetime_received": datetime(
                    2023, 1, 1, 10, 0, 0, tzinfo=timezone.utc
                ),
                "status": "unread",
            }
        ]
        mock_service_instance.get_mails.return_value = mock_mail_data

        # Connect
        self.connector.connect()

        # Get mails with sender filter
        mails = self.connector.get_mails(sender_contains="sender1")

        self.assertEqual(len(mails), 1)
        mock_service_instance.get_mails.assert_called_once_with(
            sender_contains="sender1"
        )

    @patch("src.exchange.connector.ExchangeService")
    def test_get_mails_with_subject_filter(self, mock_exchange_service):
        """Test getting mails with subject filter"""
        # Setup mock service
        mock_service_instance = Mock()
        mock_exchange_service.return_value = mock_service_instance

        # Mock mail data
        mock_mail_data = [
            {
                "item_id": "mail1",
                "subject": "Test Subject 1",
                "body": "Test body 1",
                "sender": {"email": "sender1@example.com", "name": "Sender 1"},
                "recipients": [
                    {"email": "recipient1@example.com", "name": "Recipient 1"}
                ],
                "datetime_sent": datetime(2023, 1, 1, 9, 0, 0, tzinfo=timezone.utc),
                "datetime_received": datetime(
                    2023, 1, 1, 10, 0, 0, tzinfo=timezone.utc
                ),
                "status": "unread",
            }
        ]
        mock_service_instance.get_mails.return_value = mock_mail_data

        # Connect
        self.connector.connect()

        # Get mails with subject filter
        mails = self.connector.get_mails(subject_contains="Test")

        self.assertEqual(len(mails), 1)
        mock_service_instance.get_mails.assert_called_once_with(subject_contains="Test")

    @patch("src.exchange.connector.ExchangeService")
    def test_get_mails_with_sensitivity_filter(self, mock_exchange_service):
        """Test getting mails with sensitivity filter"""
        # Setup mock service
        mock_service_instance = Mock()
        mock_exchange_service.return_value = mock_service_instance

        # Mock mail data
        mock_mail_data = [
            {
                "item_id": "mail1",
                "subject": "Test Subject 1",
                "body": "Test body 1",
                "sender": {"email": "sender1@example.com", "name": "Sender 1"},
                "recipients": [
                    {"email": "recipient1@example.com", "name": "Recipient 1"}
                ],
                "datetime_sent": datetime(2023, 1, 1, 9, 0, 0, tzinfo=timezone.utc),
                "datetime_received": datetime(
                    2023, 1, 1, 10, 0, 0, tzinfo=timezone.utc
                ),
                "status": "unread",
                "sensitivity": "private",
            }
        ]
        mock_service_instance.get_mails.return_value = mock_mail_data

        # Connect
        self.connector.connect()

        # Get mails with sensitivity filter
        mails = self.connector.get_mails(sensitivity="private")

        self.assertEqual(len(mails), 1)
        mock_service_instance.get_mails.assert_called_once_with(sensitivity="private")

    @patch("src.exchange.connector.ExchangeService")
    def test_get_mails_with_multiple_filters(self, mock_exchange_service):
        """Test getting mails with multiple filters"""
        # Setup mock service
        mock_service_instance = Mock()
        mock_exchange_service.return_value = mock_service_instance

        # Mock mail data
        mock_mail_data = [
            {
                "item_id": "mail1",
                "subject": "Test Subject 1",
                "body": "Test body 1",
                "sender": {"email": "sender1@example.com", "name": "Sender 1"},
                "recipients": [
                    {"email": "recipient1@example.com", "name": "Recipient 1"}
                ],
                "datetime_sent": datetime(2023, 1, 1, 9, 0, 0, tzinfo=timezone.utc),
                "datetime_received": datetime(
                    2023, 1, 1, 10, 0, 0, tzinfo=timezone.utc
                ),
                "status": "unread",
                "importance": "high",
                "has_attachments": True,
            }
        ]
        mock_service_instance.get_mails.return_value = mock_mail_data

        # Connect
        self.connector.connect()

        # Get mails with multiple filters
        mails = self.connector.get_mails(
            limit=10,
            offset=5,
            status="unread",
            importance="high",
            has_attachments=True,
            subject_contains="Test",
            sender_contains="sender1",
        )

        self.assertEqual(len(mails), 1)
        mock_service_instance.get_mails.assert_called_once_with(
            limit=10,
            offset=5,
            status="unread",
            importance="high",
            has_attachments=True,
            subject_contains="Test",
            sender_contains="sender1",
        )

    @patch("src.exchange.connector.ExchangeService")
    def test_get_mails_with_folder_filter(self, mock_exchange_service):
        """Test getting mails with folder filter"""
        # Setup mock service
        mock_service_instance = Mock()
        mock_exchange_service.return_value = mock_service_instance

        # Mock mail data
        mock_mail_data = [
            {
                "item_id": "mail1",
                "subject": "Test Subject 1",
                "body": "Test body 1",
                "sender": {"email": "sender1@example.com", "name": "Sender 1"},
                "recipients": [
                    {"email": "recipient1@example.com", "name": "Recipient 1"}
                ],
                "datetime_sent": datetime(2023, 1, 1, 9, 0, 0, tzinfo=timezone.utc),
                "datetime_received": datetime(
                    2023, 1, 1, 10, 0, 0, tzinfo=timezone.utc
                ),
                "status": "unread",
            }
        ]
        mock_service_instance.get_mails.return_value = mock_mail_data

        # Connect
        self.connector.connect()

        # Get mails with folder filter
        mails = self.connector.get_mails(folder_id="inbox")

        self.assertEqual(len(mails), 1)
        mock_service_instance.get_mails.assert_called_once_with(folder_id="inbox")

    @patch("src.exchange.connector.ExchangeService")
    def test_get_mails_with_order_by(self, mock_exchange_service):
        """Test getting mails with order by"""
        # Setup mock service
        mock_service_instance = Mock()
        mock_exchange_service.return_value = mock_service_instance

        # Mock mail data
        mock_mail_data = [
            {
                "item_id": "mail1",
                "subject": "Test Subject 1",
                "body": "Test body 1",
                "sender": {"email": "sender1@example.com", "name": "Sender 1"},
                "recipients": [
                    {"email": "recipient1@example.com", "name": "Recipient 1"}
                ],
                "datetime_sent": datetime(2023, 1, 1, 9, 0, 0, tzinfo=timezone.utc),
                "datetime_received": datetime(
                    2023, 1, 1, 10, 0, 0, tzinfo=timezone.utc
                ),
                "status": "unread",
            }
        ]
        mock_service_instance.get_mails.return_value = mock_mail_data

        # Connect
        self.connector.connect()

        # Get mails with order by
        mails = self.connector.get_mails(order_by="datetime_sent")

        self.assertEqual(len(mails), 1)
        mock_service_instance.get
