"""
Tests for exchange connector module
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path
import tempfile
import os

from src.core.exchange_connector import ExchangeConnector
from src.core.config import ExchangeConfig
from src.core.exceptions import ExchangeError


class TestExchangeConnector:
    """Test ExchangeConnector class"""

    def test_init_default(self):
        """Test default connector initialization"""
        config = ExchangeConfig()

        with patch("src.core.exchange_connector.Account") as mock_account:
            mock_account_instance = Mock()
            mock_account.return_value = mock_account_instance

            connector = ExchangeConnector(config)

            assert connector.config is config
            assert connector.account is mock_account_instance
            mock_account.assert_called_once()

    def test_init_custom_config(self):
        """Test connector initialization with custom config"""
        config = ExchangeConfig(
            server="custom.exchange.com",
            username="test@example.com",
            password="test_password",
            use_ssl=False,
            timeout=60,
        )

        with patch("src.core.exchange_connector.Account") as mock_account:
            mock_account_instance = Mock()
            mock_account.return_value = mock_account_instance

            connector = ExchangeConnector(config)

            assert connector.config is config
            assert connector.account is mock_account_instance
            mock_account.assert_called_once()

    def test_init_connection_failure(self):
        """Test connector initialization with connection failure"""
        config = ExchangeConfig()

        with patch("src.core.exchange_connector.Account") as mock_account:
            mock_account.side_effect = Exception("Connection failed")

            with pytest.raises(
                ExchangeError, match="Failed to connect to Exchange server"
            ):
                ExchangeConnector(config)

    def test_connect_success(self):
        """Test successful connection"""
        config = ExchangeConfig()

        with patch("src.core.exchange_connector.Account") as mock_account:
            mock_account_instance = Mock()
            mock_account.return_value = mock_account_instance

            connector = ExchangeConnector(config)

            result = connector.connect()

            assert result is True
            mock_account_instance.refresh.assert_called_once()

    def test_connect_failure(self):
        """Test connection failure"""
        config = ExchangeConfig()

        with patch("src.core.exchange_connector.Account") as mock_account:
            mock_account_instance = Mock()
            mock_account_instance.refresh.side_effect = Exception("Connection failed")
            mock_account.return_value = mock_account_instance

            connector = ExchangeConnector(config)

            with pytest.raises(
                ExchangeError, match="Failed to connect to Exchange server"
            ):
                connector.connect()

    def test_disconnect_success(self):
        """Test successful disconnection"""
        config = ExchangeConfig()

        with patch("src.core.exchange_connector.Account") as mock_account:
            mock_account_instance = Mock()
            mock_account.return_value = mock_account_instance

            connector = ExchangeConnector(config)

            result = connector.disconnect()

            assert result is True
            mock_account_instance.logout.assert_called_once()

    def test_disconnect_failure(self):
        """Test disconnection failure"""
        config = ExchangeConfig()

        with patch("src.core.exchange_connector.Account") as mock_account:
            mock_account_instance = Mock()
            mock_account_instance.logout.side_effect = Exception("Logout failed")
            mock_account.return_value = mock_account_instance

            connector = ExchangeConnector(config)

            with pytest.raises(
                ExchangeError, match="Failed to disconnect from Exchange server"
            ):
                connector.disconnect()

    def test_get_emails_success(self):
        """Test successful email retrieval"""
        config = ExchangeConfig()

        with patch("src.core.exchange_connector.Account") as mock_account:
            mock_account_instance = Mock()
            mock_account.return_value = mock_account_instance

            # Mock email messages
            mock_email1 = Mock()
            mock_email1.subject = "Test Email 1"
            mock_email1.sender = "test1@example.com"
            mock_email1.body = "This is test email 1"
            mock_email1.date = "2023-01-01 10:00:00"

            mock_email2 = Mock()
            mock_email2.subject = "Test Email 2"
            mock_email2.sender = "test2@example.com"
            mock_email2.body = "This is test email 2"
            mock_email2.date = "2023-01-02 10:00:00"

            mock_account_instance.inbox.all.return_value = [mock_email1, mock_email2]

            connector = ExchangeConnector(config)

            emails = connector.get_emails(limit=10)

            assert len(emails) == 2
            assert emails[0]["subject"] == "Test Email 1"
            assert emails[0]["sender"] == "test1@example.com"
            assert emails[0]["body"] == "This is test email 1"
            assert emails[0]["date"] == "2023-01-01 10:00:00"

            assert emails[1]["subject"] == "Test Email 2"
            assert emails[1]["sender"] == "test2@example.com"
            assert emails[1]["body"] == "This is test email 2"
            assert emails[1]["date"] == "2023-01-02 10:00:00"

            mock_account_instance.inbox.all.assert_called_once()

    def test_get_emails_no_emails(self):
        """Test email retrieval when no emails found"""
        config = ExchangeConfig()

        with patch("src.core.exchange_connector.Account") as mock_account:
            mock_account_instance = Mock()
            mock_account.return_value = mock_account_instance
            mock_account_instance.inbox.all.return_value = []

            connector = ExchangeConnector(config)

            emails = connector.get_emails(limit=10)

            assert emails == []

    def test_get_emails_failure(self):
        """Test email retrieval failure"""
        config = ExchangeConfig()

        with patch("src.core.exchange_connector.Account") as mock_account:
            mock_account_instance = Mock()
            mock_account_instance.inbox.all.side_effect = Exception(
                "Failed to fetch emails"
            )
            mock_account.return_value = mock_account_instance

            connector = ExchangeConnector(config)

            with pytest.raises(ExchangeError, match="Failed to fetch emails"):
                connector.get_emails(limit=10)

    def test_send_email_success(self):
        """Test successful email sending"""
        config = ExchangeConfig()

        with patch("src.core.exchange_connector.Account") as mock_account:
            mock_account_instance = Mock()
            mock_account.return_value = mock_account_instance

            connector = ExchangeConnector(config)

            result = connector.send_email(
                to="recipient@example.com",
                subject="Test Subject",
                body="Test Body",
                cc="cc@example.com",
                bcc="bcc@example.com",
            )

            assert result is True
            mock_account_instance.send.assert_called_once()

    def test_send_email_failure(self):
        """Test email sending failure"""
        config = ExchangeConfig()

        with patch("src.core.exchange_connector.Account") as mock_account:
            mock_account_instance = Mock()
            mock_account_instance.send.side_effect = Exception("Failed to send email")
            mock_account.return_value = mock_account_instance

            connector = ExchangeConnector(config)

            with pytest.raises(ExchangeError, match="Failed to send email"):
                connector.send_email(
                    to="recipient@example.com",
                    subject="Test Subject",
                    body="Test Body",
                )

    def test_get_folders_success(self):
        """Test successful folder retrieval"""
        config = ExchangeConfig()

        with patch("src.core.exchange_connector.Account") as mock_account:
            mock_account_instance = Mock()
            mock_account.return_value = mock_account_instance

            # Mock folders
            mock_folder1 = Mock()
            mock_folder1.name = "Inbox"
            mock_folder1.total_count = 10

            mock_folder2 = Mock()
            mock_folder2.name = "Sent Items"
            mock_folder2.total_count = 5

            mock_account_instance.folders.return_value = [mock_folder1, mock_folder2]

            connector = ExchangeConnector(config)

            folders = connector.get_folders()

            assert len(folders) == 2
            assert folders[0]["name"] == "Inbox"
            assert folders[0]["count"] == 10
            assert folders[1]["name"] == "Sent Items"
            assert folders[1]["count"] == 5

            mock_account_instance.folders.assert_called_once()

    def test_get_folders_no_folders(self):
        """Test folder retrieval when no folders found"""
        config = ExchangeConfig()

        with patch("src.core.exchange_connector.Account") as mock_account:
            mock_account_instance = Mock()
            mock_account.return_value = mock_account_instance
            mock_account_instance.folders.return_value = []

            connector = ExchangeConnector(config)

            folders = connector.get_folders()

            assert folders == []

    def test_get_folders_failure(self):
        """Test folder retrieval failure"""
        config = ExchangeConfig()

        with patch("src.core.exchange_connector.Account") as mock_account:
            mock_account_instance = Mock()
            mock_account_instance.folders.side_effect = Exception(
                "Failed to fetch folders"
            )
            mock_account.return_value = mock_account_instance

            connector = ExchangeConnector(config)

            with pytest.raises(ExchangeError, match="Failed to fetch folders"):
                connector.get_folders()

    def test_get_calendar_events_success(self):
        """Test successful calendar event retrieval"""
        config = ExchangeConfig()

        with patch("src.core.exchange_connector.Account") as mock_account:
            mock_account_instance = Mock()
            mock_account.return_value = mock_account_instance

            # Mock calendar events
            mock_event1 = Mock()
            mock_event1.subject = "Test Event 1"
            mock_event1.start = "2023-01-01 10:00:00"
            mock_event1.end = "2023-01-01 11:00:00"
            mock_event1.location = "Test Location 1"
            mock_event1.required_attendees = ["attendee1@example.com"]

            mock_event2 = Mock()
            mock_event2.subject = "Test Event 2"
            mock_event2.start = "2023-01-02 10:00:00"
            mock_event2.end = "2023-01-02 11:00:00"
            mock_event2.location = "Test Location 2"
            mock_event2.required_attendees = ["attendee2@example.com"]

            mock_account_instance.calendar.view.return_value = [
                mock_event1,
                mock_event2,
            ]

            connector = ExchangeConnector(config)

            events = connector.get_calendar_events(
                start_date="2023-01-01", end_date="2023-01-02"
            )

            assert len(events) == 2
            assert events[0]["subject"] == "Test Event 1"
            assert events[0]["start"] == "2023-01-01 10:00:00"
            assert events[0]["end"] == "2023-01-01 11:00:00"
            assert events[0]["location"] == "Test Location 1"
            assert events[0]["attendees"] == ["attendee1@example.com"]

            assert events[1]["subject"] == "Test Event 2"
            assert events[1]["start"] == "2023-01-02 10:00:00"
            assert events[1]["end"] == "2023-01-02 11:00:00"
            assert events[1]["location"] == "Test Location 2"
            assert events[1]["attendees"] == ["attendee2@example.com"]

            mock_account_instance.calendar.view.assert_called_once()

    def test_get_calendar_events_no_events(self):
        """Test calendar event retrieval when no events found"""
        config = ExchangeConfig()

        with patch("src.core.exchange_connector.Account") as mock_account:
            mock_account_instance = Mock()
            mock_account.return_value = mock_account_instance
            mock_account_instance.calendar.view.return_value = []

            connector = ExchangeConnector(config)

            events = connector.get_calendar_events(
                start_date="2023-01-01", end_date="2023-01-02"
            )

            assert events == []

    def test_get_calendar_events_failure(self):
        """Test calendar event retrieval failure"""
        config = ExchangeConfig()

        with patch("src.core.exchange_connector.Account") as mock_account:
            mock_account_instance = Mock()
            mock_account_instance.calendar.view.side_effect = Exception(
                "Failed to fetch calendar events"
            )
            mock_account.return_value = mock_account_instance

            connector = ExchangeConnector(config)

            with pytest.raises(ExchangeError, match="Failed to fetch calendar events"):
                connector.get_calendar_events(
                    start_date="2023-01-01", end_date="2023-01-02"
                )

    def test_create_calendar_event_success(self):
        """Test successful calendar event creation"""
        config = ExchangeConfig()

        with patch("src.core.exchange_connector.Account") as mock_account:
            mock_account_instance = Mock()
            mock_account.return_value = mock_account_instance

            connector = ExchangeConnector(config)

            result = connector.create_calendar_event(
                subject="Test Event",
                start_date="2023-01-01 10:00:00",
                end_date="2023-01-01 11:00:00",
                location="Test Location",
                required_attendees=["attendee@example.com"],
                optional_attendees=["optional@example.com"],
            )

            assert result is True
            mock_account_instance.calendar.save.assert_called_once()

    def test_create_calendar_event_failure(self):
        """Test calendar event creation failure"""
        config = ExchangeConfig()

        with patch("src.core.exchange_connector.Account") as mock_account:
            mock_account_instance = Mock()
            mock_account_instance.calendar.save.side_effect = Exception(
                "Failed to create calendar event"
            )
            mock_account.return_value = mock_account_instance

            connector = ExchangeConnector(config)

            with pytest.raises(ExchangeError, match="Failed to create calendar event"):
                connector.create_calendar_event(
                    subject="Test Event",
                    start_date="2023-01-01 10:00:00",
                    end_date="2023-01-01 11:00:00",
                )

    def test_get_contacts_success(self):
        """Test successful contact retrieval"""
        config = ExchangeConfig()

        with patch("src.core.exchange_connector.Account") as mock_account:
            mock_account_instance = Mock()
            mock_account.return_value = mock_account_instance

            # Mock contacts
            mock_contact1 = Mock()
            mock_contact1.display_name = "Test Contact 1"
            mock_contact1.email_address = "contact1@example.com"
            mock_contact1.phone_number = "123-456-7890"

            mock_contact2 = Mock()
            mock_contact2.display_name = "Test Contact 2"
            mock_contact2.email_address = "contact2@example.com"
            mock_contact2.phone_number = "098-765-4321"

            mock_account_instance.contacts.all.return_value = [
                mock_contact1,
                mock_contact2,
            ]

            connector = ExchangeConnector(config)

            contacts = connector.get_contacts()

            assert len(contacts) == 2
            assert contacts[0]["name"] == "Test Contact 1"
            assert contacts[0]["email"] == "contact1@example.com"
            assert contacts[0]["phone"] == "123-456-7890"

            assert contacts[1]["name"] == "Test Contact 2"
            assert contacts[1]["email"] == "contact2@example.com"
            assert contacts[1]["phone"] == "098-765-4321"

            mock_account_instance.contacts.all.assert_called_once()

    def test_get_contacts_no_contacts(self):
        """Test contact retrieval when no contacts found"""
        config = ExchangeConfig()

        with patch("src.core.exchange_connector.Account") as mock_account:
            mock_account_instance = Mock()
            mock_account.return_value = mock_account_instance
            mock_account_instance.contacts.all.return_value = []

            connector = ExchangeConnector(config)

            contacts = connector.get_contacts()

            assert contacts == []

    def test_get_contacts_failure(self):
        """Test contact retrieval failure"""
        config = ExchangeConfig()

        with patch("src.core.exchange_connector.Account") as mock_account:
            mock_account_instance = Mock()
            mock_account_instance.contacts.all.side_effect = Exception(
                "Failed to fetch contacts"
            )
            mock_account.return_value = mock_account_instance

            connector = ExchangeConnector(config)

            with pytest.raises(ExchangeError, match="Failed to fetch contacts"):
                connector.get_contacts()

    def test_create_contact_success(self):
        """Test successful contact creation"""
        config = ExchangeConfig()

        with patch("src.core.exchange_connector.Account") as mock_account:
            mock_account_instance = Mock()
            mock_account.return_value = mock_account_instance

            connector = ExchangeConnector(config)

            result = connector.create_contact(
                display_name="Test Contact",
                email_address="contact@example.com",
                phone_number="123-456-7890",
                company="Test Company",
                job_title="Test Title",
            )

            assert result is True
            mock_account_instance.contacts.save.assert_called_once()

    def test_create_contact_failure(self):
        """Test contact creation failure"""
        config = ExchangeConfig()

        with patch("src.core.exchange_connector.Account") as mock_account:
            mock_account_instance = Mock()
            mock_account_instance.contacts.save.side_effect = Exception(
                "Failed to create contact"
            )
            mock_account.return_value = mock_account_instance

            connector = ExchangeConnector(config)

            with pytest.raises(ExchangeError, match="Failed to create contact"):
                connector.create_contact(
                    display_name="Test Contact",
                    email_address="contact@example.com",
                    phone_number="123-456-7890",
                )

    def test_get_status_success(self):
        """Test successful status retrieval"""
        config = ExchangeConfig()

        with patch("src.core.exchange_connector.Account") as mock_account:
            mock_account_instance = Mock()
            mock_account.return_value = mock_account_instance

            connector = ExchangeConnector(config)

            status = connector.get_status()

            expected = {
                "connected": True,
                "server": config.server,
                "username": config.username,
                "ssl_enabled": config.use_ssl,
                "timeout": config.timeout,
            }

            assert status == expected

    def test_get_status_disconnected(self):
        """Test status retrieval when disconnected"""
        config = ExchangeConfig()

        with patch("src.core.exchange_connector.Account") as mock_account:
            mock_account_instance = Mock()
            mock_account_instance.refresh.side_effect = Exception("Not connected")
            mock_account.return_value = mock_account_instance

            connector = ExchangeConnector(config)

            status = connector.get_status()

            expected = {
                "connected": False,
                "server": config.server,
                "username": config.username,
                "ssl_enabled": config.use_ssl,
                "timeout": config.timeout,
            }

            assert status == expected

    def test_context_manager(self):
        """Test connector as context manager"""
        config = ExchangeConfig()

        with patch("src.core.exchange_connector.Account") as mock_account:
            mock_account_instance = Mock()
            mock_account.return_value = mock_account_instance

            with ExchangeConnector(config) as connector:
                assert connector is not None
                assert connector.config is config
                assert connector.account is mock_account_instance

            # Should be disconnected after context exit
            mock_account_instance.logout.assert_called_once()

    def test_context_manager_exception(self):
        """Test connector context manager with exception"""
        config = ExchangeConfig()

        with patch("src.core.exchange_connector.Account") as mock_account:
            mock_account_instance = Mock()
            mock_account.return_value = mock_account_instance

            with pytest.raises(ValueError):
                with ExchangeConnector(config) as connector:
                    assert connector.config is config
                    assert connector.account is mock_account_instance
                    raise ValueError("Test exception")

            # Should be disconnected even after exception
            mock_account_instance.logout.assert_called_once()
