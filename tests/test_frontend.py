"""
Tests for frontend components and application
"""

import unittest
import pytest
import tempfile
import shutil
import logging
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime
import gradio as gr
from gradio.themes import Monochrome

from src.frontend.app import MailHelperApp
from src.frontend.components import (
    MailList,
    ClusterView,
    MailViewer,
    ResponseGenerator,
    SettingsPanel,
    StatusBar,
    AuthenticationPanel,
    ClusterDetails,
    ProgressIndicator,
    NotificationPanel,
    FileDownloader,
    SearchBox,
    FilterPanel,
    ActionButtons,
    TabManager,
)
from src.core.config import Config
from src.core.mail_service import MailService, MailServiceConfig, MailServiceStatus
from src.clustering.engine import ClusteringEngine, ClusterConfig
from src.llm.client import LLMClient, LLMConfig
from src.storage.credentials import CredentialManager
from src.exchange.models import MailItem, EmailAddress


class TestMailList(unittest.TestCase):
    """Test MailList component"""

    def test_init(self):
        """Test initialization"""
        mail_list = MailList()
        self.assertIsNotNone(mail_list)
        self.assertEqual(mail_list.headers, ["Betreff", "Absender", "Datum", "Gelesen"])
        self.assertEqual(mail_list.datatype, ["str", "str", "str", "bool"])

    def test_create(self):
        """Test creating mail list component"""
        mail_list = MailList()
        component = mail_list.create()

        self.assertIsInstance(component, gr.Dataframe)
        self.assertEqual(component.headers, ["Betreff", "Absender", "Datum", "Gelesen"])
        self.assertEqual(component.datatype, ["str", "str", "str", "bool"])
        self.assertFalse(component.interactive)
        self.assertEqual(component.label, "Mails")

    def test_format_mail_data(self):
        """Test formatting mail data"""
        mail_list = MailList()

        test_mails = [
            {
                "subject": "Test Mail 1",
                "sender": {"email": "sender1@example.com"},
                "datetime_received": "2023-01-01 10:00:00",
                "status": "unread",
            },
            {
                "subject": "Test Mail 2",
                "sender": {"email": "sender2@example.com"},
                "datetime_received": "2023-01-01 11:00:00",
                "status": "read",
            },
        ]

        formatted_data = mail_list.format_mail_data(test_mails)

        self.assertEqual(len(formatted_data), 2)
        self.assertEqual(
            formatted_data[0],
            [
                "Test Mail 1",
                "sender1@example.com",
                "2023-01-01 10:00:00",
                True,
            ],
        )
        self.assertEqual(
            formatted_data[1],
            [
                "Test Mail 2",
                "sender2@example.com",
                "2023-01-01 11:00:00",
                False,
            ],
        )

    def test_format_mail_data_missing_fields(self):
        """Test formatting mail data with missing fields"""
        mail_list = MailList()

        test_mails = [
            {
                "subject": "Test Mail",
                # Missing sender, datetime_received, status
            }
        ]

        formatted_data = mail_list.format_mail_data(test_mails)

        self.assertEqual(len(formatted_data), 1)
        self.assertEqual(formatted_data[0], ["Test Mail", "", "", False])


class TestClusterView(unittest.TestCase):
    """Test ClusterView component"""

    def test_init(self):
        """Test initialization"""
        cluster_view = ClusterView()
        self.assertIsNotNone(cluster_view)
        self.assertEqual(
            cluster_view.headers,
            [
                "Cluster-ID",
                "Anzahl Mails",
                "Schlüsselwörter",
                "Ähnlichkeit",
            ],
        )
        self.assertEqual(cluster_view.datatype, ["str", "int", "str", "float"])

    def test_create(self):
        """Test creating cluster view component"""
        cluster_view = ClusterView()
        component = cluster_view.create()

        self.assertIsInstance(component, gr.Dataframe)
        self.assertEqual(
            component.headers,
            [
                "Cluster-ID",
                "Anzahl Mails",
                "Schlüsselwörter",
                "Ähnlichkeit",
            ],
        )
        self.assertEqual(component.datatype, ["str", "int", "str", "float"])
        self.assertFalse(component.interactive)
        self.assertEqual(component.label, "Cluster")

    def test_format_cluster_data(self):
        """Test formatting cluster data"""
        cluster_view = ClusterView()

        test_clusters = {
            "cluster_1": {
                "size": 5,
                "keywords": ["test", "mail", "example"],
                "avg_similarity": 0.85,
            },
            "cluster_2": {
                "size": 3,
                "keywords": ["important", "urgent", "business"],
                "avg_similarity": 0.92,
            },
        }

        formatted_data = cluster_view.format_cluster_data(test_clusters)

        self.assertEqual(len(formatted_data), 2)
        self.assertEqual(
            formatted_data[0], ["cluster_1", 5, "test, mail, example", "0.85"]
        )
        self.assertEqual(
            formatted_data[1],
            [
                "cluster_2",
                3,
                "important, urgent, business",
                "0.92",
            ],
        )

    def test_format_cluster_data_empty_keywords(self):
        """Test formatting cluster data with empty keywords"""
        cluster_view = ClusterView()

        test_clusters = {
            "cluster_1": {"size": 2, "keywords": [], "avg_similarity": 0.75}
        }

        formatted_data = cluster_view.format_cluster_data(test_clusters)

        self.assertEqual(len(formatted_data), 1)
        self.assertEqual(formatted_data[0], ["cluster_1", 2, "", "0.75"])


class TestMailViewer(unittest.TestCase):
    """Test MailViewer component"""

    def test_init(self):
        """Test initialization"""
        mail_viewer = MailViewer()
        self.assertIsNotNone(mail_viewer)

    def test_create(self):
        """Test creating mail viewer components"""
        mail_viewer = MailViewer()
        components = mail_viewer.create()

        self.assertIsInstance(components, dict)
        self.assertIn("subject", components)
        self.assertIn("sender", components)
        self.assertIn("date", components)
        self.assertIn("body", components)
        self.assertIn("attachments", components)

        self.assertIsInstance(components["subject"], gr.Text)
        self.assertIsInstance(components["sender"], gr.Text)
        self.assertIsInstance(components["date"], gr.Text)
        self.assertIsInstance(components["body"], gr.Textbox)
        self.assertIsInstance(components["attachments"], gr.Text)

        self.assertFalse(components["subject"].interactive)
        self.assertFalse(components["sender"].interactive)
        self.assertFalse(components["date"].interactive)
        self.assertFalse(components["body"].interactive)
        self.assertFalse(components["attachments"].interactive)

    def test_display_mail(self):
        """Test displaying mail details"""
        mail_viewer = MailViewer()

        test_mail = {
            "subject": "Test Subject",
            "sender": {"email": "sender@example.com"},
            "body": "This is the mail body content.",
            "datetime_received": "2023-01-01 10:00:00",
            "attachments": ["file1.pdf", "file2.docx"],
        }

        display_data = mail_viewer.display_mail(test_mail)

        self.assertEqual(display_data["subject"], "Test Subject")
        self.assertEqual(display_data["sender"], "sender@example.com")
        self.assertEqual(display_data["date"], "2023-01-01 10:00:00")
        self.assertEqual(display_data["body"], "This is the mail body content.")
        self.assertEqual(display_data["attachments"], "file1.pdf, file2.docx")

    def test_display_mail_missing_fields(self):
        """Test displaying mail with missing fields"""
        mail_viewer = MailViewer()

        test_mail = {
            "subject": "Test Subject"
            # Missing other fields
        }

        display_data = mail_viewer.display_mail(test_mail)

        self.assertEqual(display_data["subject"], "Test Subject")
        self.assertEqual(display_data["sender"], "")
        self.assertEqual(display_data["date"], "")
        self.assertEqual(display_data["body"], "")
        self.assertEqual(display_data["attachments"], "")


class TestResponseGenerator(unittest.TestCase):
    """Test ResponseGenerator component"""

    def test_init(self):
        """Test initialization"""
        response_generator = ResponseGenerator()
        self.assertIsNotNone(response_generator)

    def test_create(self):
        """Test creating response generator components"""
        response_generator = ResponseGenerator()
        components = response_generator.create()

        self.assertIsInstance(components, dict)
        self.assertIn("context", components)
        self.assertIn("tone", components)
        self.assertIn("generate_btn", components)
        self.assertIn("rejection", components)
        self.assertIn("acceptance", components)
        self.assertIn("generated_response", components)
        self.assertIn("copy_btn", components)
        self.assertIn("send_btn", components)

        self.assertIsInstance(components["context"], gr.Textbox)
        self.assertIsInstance(components["tone"], gr.Dropdown)
        self.assertIsInstance(components["generate_btn"], gr.Button)
        self.assertIsInstance(components["rejection"], gr.Textbox)
        self.assertIsInstance(components["acceptance"], gr.Textbox)
        self.assertIsInstance(components["generated_response"], gr.Textbox)
        self.assertIsInstance(components["copy_btn"], gr.Button)
        self.assertIsInstance(components["send_btn"], gr.Button)

        self.assertEqual(components["generate_btn"].variant, "primary")


class TestSettingsPanel(unittest.TestCase):
    """Test SettingsPanel component"""

    def test_init(self):
        """Test initialization"""
        settings_panel = SettingsPanel()
        self.assertIsNotNone(settings_panel)

    def test_create(self):
        """Test creating settings panel components"""
        settings_panel = SettingsPanel()
        components = settings_panel.create()

        self.assertIsInstance(components, dict)
        self.assertIn("llm_provider", components)
        self.assertIn("llm_model", components)
        self.assertIn("llm_base_url", components)
        self.assertIn("llm_temperature", components)
        self.assertIn("llm_test_btn", components)
        self.assertIn("llm_status", components)
        self.assertIn("storage_path", components)
        self.assertIn("clear_cache_btn", components)
        self.assertIn("cache_info", components)

        self.assertIsInstance(components["llm_provider"], gr.Dropdown)
        self.assertIsInstance(components["llm_model"], gr.Text)
        self.assertIsInstance(components["llm_base_url"], gr.Text)
        self.assertIsInstance(components["llm_temperature"], gr.Slider)
        self.assertIsInstance(components["llm_test_btn"], gr.Button)
        self.assertIsInstance(components["llm_status"], gr.Text)
        self.assertIsInstance(components["storage_path"], gr.Text)
        self.assertIsInstance(components["clear_cache_btn"], gr.Button)
        self.assertIsInstance(components["cache_info"], gr.Text)


class TestStatusBar(unittest.TestCase):
    """Test StatusBar component"""

    def test_init(self):
        """Test initialization"""
        status_bar = StatusBar()
        self.assertIsNotNone(status_bar)

    def test_create(self):
        """Test creating status bar components"""
        status_bar = StatusBar()
        components = status_bar.create()

        self.assertIsInstance(components, dict)
        self.assertIn("status", components)
        self.assertIn("connection_info", components)
        self.assertIn("mail_count", components)
        self.assertIn("cluster_count", components)

        self.assertIsInstance(components["status"], gr.Text)
        self.assertIsInstance(components["connection_info"], gr.Text)
        self.assertIsInstance(components["mail_count"], gr.Text)
        self.assertIsInstance(components["cluster_count"], gr.Text)

        self.assertFalse(components["status"].interactive)
        self.assertFalse(components["connection_info"].interactive)
        self.assertFalse(components["mail_count"].interactive)
        self.assertFalse(components["cluster_count"].interactive)


class TestAuthenticationPanel(unittest.TestCase):
    """Test AuthenticationPanel component"""

    def test_init(self):
        """Test initialization"""
        auth_panel = AuthenticationPanel()
        self.assertIsNotNone(auth_panel)

    def test_create(self):
        """Test creating authentication panel components"""
        auth_panel = AuthenticationPanel()
        components = auth_panel.create()

        self.assertIsInstance(components, dict)
        self.assertIn("email", components)
        self.assertIn("password", components)
        self.assertIn("domain", components)
        self.assertIn("autodiscover", components)
        self.assertIn("connect_btn", components)
        self.assertIn("disconnect_btn", components)
        self.assertIn("auth_status", components)

        self.assertIsInstance(components["email"], gr.Text)
        self.assertIsInstance(components["password"], gr.Text)
        self.assertIsInstance(components["domain"], gr.Text)
        self.assertIsInstance(components["autodiscover"], gr.Checkbox)
        self.assertIsInstance(components["connect_btn"], gr.Button)
        self.assertIsInstance(components["disconnect_btn"], gr.Button)
        self.assertIsInstance(components["auth_status"], gr.Text)

        self.assertEqual(components["connect_btn"].variant, "primary")
        self.assertEqual(components["password"].type, "password")


class TestClusterDetails(unittest.TestCase):
    """Test ClusterDetails component"""

    def test_init(self):
        """Test initialization"""
        cluster_details = ClusterDetails()
        self.assertIsNotNone(cluster_details)

    def test_create(self):
        """Test creating cluster details components"""
        cluster_details = ClusterDetails()
        components = cluster_details.create()

        self.assertIsInstance(components, dict)
        self.assertIn("cluster_info", components)
        self.assertIn("keywords", components)
        self.assertIn("mail_preview", components)
        self.assertIn("export_btn", components)

        self.assertIsInstance(components["cluster_info"], gr.Textbox)
        self.assertIsInstance(components["keywords"], gr.Textbox)
        self.assertIsInstance(components["mail_preview"], gr.Textbox)
        self.assertIsInstance(components["export_btn"], gr.Button)

        self.assertFalse(components["cluster_info"].interactive)
        self.assertFalse(components["keywords"].interactive)
        self.assertFalse(components["mail_preview"].interactive)

    def test_display_cluster_details(self):
        """Test displaying cluster details"""
        cluster_details = ClusterDetails()

        test_cluster = {
            "cluster_id": "test_cluster",
            "size": 5,
            "avg_similarity": 0.85,
            "created_at": "2023-01-01T10:00:00",
            "keywords": ["test", "mail", "example"],
            "mails": [
                {
                    "subject": "Mail 1",
                    "sender": {"email": "sender1@example.com"},
                    "datetime_received": "2023-01-01 10:00:00",
                },
                {
                    "subject": "Mail 2",
                    "sender": {"email": "sender2@example.com"},
                    "datetime_received": "2023-01-01 11:00:00",
                },
            ],
        }

        display_data = cluster_details.display_cluster_details(test_cluster)

        self.assertIn("cluster_info", display_data)
        self.assertIn("keywords", display_data)
        self.assertIn("mail_preview", display_data)

        self.assertIn("test_cluster", display_data["cluster_info"])
        self.assertIn("5", display_data["cluster_info"])
        self.assertIn("0.85", display_data["cluster_info"])
        self.assertIn("test, mail, example", display_data["keywords"])

    def test_format_mail_preview(self):
        """Test formatting mail preview"""
        cluster_details = ClusterDetails()

        test_mails = [
            {
                "subject": "Mail 1",
                "sender": {"email": "sender1@example.com"},
                "datetime_received": "2023-01-01 10:00:00",
            },
            {
                "subject": "Mail 2",
                "sender": {"email": "sender2@example.com"},
                "datetime_received": "2023-01-01 11:00:00",
            },
            {
                "subject": "Mail 3",
                "sender": {"email": "sender3@example.com"},
                "datetime_received": "2023-01-01 12:00:00",
            },
        ]

        preview = cluster_details._format_mail_preview(test_mails)

        self.assertEqual(len(preview), 3)  # Should show all 3 mails (less than 5)
        self.assertEqual(
            preview[0], ["Mail 1", "sender1@example.com", "2023-01-01 10:00:00"]
        )
        self.assertEqual(
            preview[1], ["Mail 2", "sender2@example.com", "2023-01-01 11:00:00"]
        )
        self.assertEqual(
            preview[2], ["Mail 3", "sender3@example.com", "2023-01-01 12:00:00"]
        )

    def test_format_mail_preview_limit(self):
        """Test mail preview limit"""
        cluster_details = ClusterDetails()

        test_mails = [
            {
                "subject": f"Mail {i}",
                "sender": {"email": f"sender{i}@example.com"},
                "datetime_received": "2023-01-01 10:00:00",
            }
            for i in range(10)
        ]

        preview = cluster_details._format_mail_preview(test_mails)

        self.assertEqual(len(preview), 5)  # Should limit to first 5 mails


class TestProgressIndicator(unittest.TestCase):
    """Test ProgressIndicator component"""

    def test_init(self):
        """Test initialization"""
        progress_indicator = ProgressIndicator()
        self.assertIsNotNone(progress_indicator)

    def test_create(self):
        """Test creating progress indicator components"""
        progress_indicator = ProgressIndicator()
        components = progress_indicator.create()

        self.assertIsInstance(components, dict)
        self.assertIn("progress", components)
        self.assertIn("status", components)

        self.assertIsInstance(components["progress"], gr.HTML)
        self.assertIsInstance(components["status"], gr.Text)

        self.assertFalse(components["status"].interactive)

    def test_show_progress_with_percentage(self):
        """Test showing progress with percentage"""
        progress_indicator = ProgressIndicator()

        html = progress_indicator.show_progress("Processing", 50)

        self.assertIn("Processing (50%)", html)
        self.assertIn("width: 50%;", html)
        self.assertIn("background-color: #4CAF50;", html)

    def test_show_progress_without_percentage(self):
        """Test showing progress without percentage"""
        progress_indicator = ProgressIndicator()

        html = progress_indicator.show_progress("Processing")

        self.assertIn("<div>Processing</div>", html)

    def test_hide_progress(self):
        """Test hiding progress"""
        progress_indicator = ProgressIndicator()

        html = progress_indicator.hide_progress()

        self.assertEqual(html, "")


class TestNotificationPanel(unittest.TestCase):
    """Test NotificationPanel component"""

    def test_init(self):
        """Test initialization"""
        notification_panel = NotificationPanel()
        assert notification_panel is not None
        self.assertEqual(notification_panel.notifications, [])

    def test_create(self):
        """Test creating notification panel components"""
        notification_panel = NotificationPanel()
        components = notification_panel.create()

        self.assertIsInstance(components, dict)
        self.assertIn("notifications", components)
        self.assertIn("clear_btn", components)

        self.assertIsInstance(components["notifications"], gr.HTML)
        self.assertIsInstance(components["clear_btn"], gr.Button)

    def test_add_notification(self):
        """Test adding notification"""
        notification_panel = NotificationPanel()

        notification_panel.add_notification("Test message", "info")

        self.assertEqual(len(notification_panel.notifications), 1)
        self.assertEqual(notification_panel.notifications[0]["message"], "Test message")
        self.assertEqual(notification_panel.notifications[0]["level"], "info")
        self.assertIn("timestamp", notification_panel.notifications[0])

    def test_add_notification_limit(self):
        """Test notification limit"""
        notification_panel = NotificationPanel()

        # Add 15 notifications
        for i in range(15):
            notification_panel.add_notification(f"Message {i}")

        # Should keep only last 10
        self.assertEqual(len(notification_panel.notifications), 10)
        self.assertEqual(notification_panel.notifications[0]["message"], "Message 5")
        self.assertEqual(notification_panel.notifications[-1]["message"], "Message 14")

    def test_get_notifications_html_empty(self):
        """Test getting notifications HTML when empty"""
        notification_panel = NotificationPanel()

        html = notification_panel.get_notifications_html()

        self.assertIn("<div>Keine Benachrichtigungen</div>", html)

    def test_get_notifications_html_with_notifications(self):
        """Test getting notifications HTML with notifications"""
        notification_panel = NotificationPanel()

        notification_panel.add_notification("Test message", "info")
        notification_panel.add_notification("Error message", "error")

        html = notification_panel.get_notifications_html()

        self.assertIn("Test message", html)
        self.assertIn("Error message", html)
        self.assertIn("#2196F3", html)  # info color
        self.assertIn("#F44336", html)  # error color

    def test_get_notification_color(self):
        """Test getting notification color"""
        notification_panel = NotificationPanel()

        self.assertEqual(notification_panel._get_notification_color("info"), "#2196F3")
        self.assertEqual(
            notification_panel._get_notification_color("success"), "#4CAF50"
        )
        self.assertEqual(
            notification_panel._get_notification_color("warning"), "#FF9800"
        )
        self.assertEqual(notification_panel._get_notification_color("error"), "#F44336")
        self.assertEqual(
            notification_panel._get_notification_color("unknown"), "#2196F3"
        )  # default

    def test_clear_notifications(self):
        """Test clearing notifications"""
        notification_panel = NotificationPanel()

        notification_panel.add_notification("Test message")
        notification_panel.clear_notifications()

        self.assertEqual(len(notification_panel.notifications), 0)


class TestFileDownloader(unittest.TestCase):
    """Test FileDownloader component"""

    def test_init(self):
        """Test initialization"""
        file_downloader = FileDownloader()
        self.assertIsNotNone(file_downloader)

    def test_create(self):
        """Test creating file downloader components"""
        file_downloader = FileDownloader()
        components = file_downloader.create()

        self.assertIsInstance(components, dict)
        self.assertIn("download_btn", components)
        self.assertIn("file_content", components)
        self.assertIn("filename", components)

        self.assertIsInstance(components["download_btn"], gr.Button)
        self.assertIsInstance(components["file_content"], gr.Textbox)
        self.assertIsInstance(components["filename"], gr.Textbox)

        self.assertFalse(components["file_content"].visible)
        self.assertFalse(components["filename"].visible)

    @patch("tempfile.NamedTemporaryFile")
    def test_create_download_file(self, mock_tempfile):
        """Test creating download file"""
        file_downloader = FileDownloader()

        # Mock temporary file
        mock_file = Mock()
        mock_file.name = "/tmp/test_file.txt"
        mock_tempfile.return_value.__enter__.return_value = mock_file

        html = file_downloader.create_download_file("Test content", "test_file.txt")

        self.assertIn("test_file.txt herunterladen", html)
        self.assertIn("file:///tmp/test_file.txt", html)
        self.assertIn('download="test_file.txt"', html)


class TestSearchBox(unittest.TestCase):
    """Test SearchBox component"""

    def test_init(self):
        """Test initialization"""
        search_box = SearchBox()
        self.assertIsNotNone(search_box)

    def test_create(self):
        """Test creating search box components"""
        search_box = SearchBox()
        components = search_box.create()

        self.assertIsInstance(components, dict)
        self.assertIn("search_input", components)
        self.assertIn("search_btn", components)
        self.assertIn("search_results", components)

        self.assertIsInstance(components["search_input"], gr.Text)
        self.assertIsInstance(components["search_btn"], gr.Button)
        self.assertIsInstance(components["search_results"], gr.Dataframe)

        self.assertEqual(
            components["search_results"].headers,
            [
                "Betreff",
                "Absender",
                "Datum",
                "Relevanz",
            ],
        )
        self.assertEqual(
            components["search_results"].datatype, ["str", "str", "str", "float"]
        )


class TestFilterPanel(unittest.TestCase):
    """Test FilterPanel component"""

    def test_init(self):
        """Test initialization"""
        filter_panel = FilterPanel()
        self.assertIsNotNone(filter_panel)

    def test_create(self):
        """Test creating filter panel components"""
        filter_panel = FilterPanel()
        components = filter_panel.create()

        self.assertIsInstance(components, dict)
        self.assertIn("date_from", components)
        self.assertIn("date_to", components)
        self.assertIn("sender_filter", components)
        self.assertIn("subject_filter", components)
        self.assertIn("has_attachments", components)
        self.assertIn("unreadOnly", components)
        self.assertIn("apply_filter_btn", components)
        self.assertIn("clear_filter_btn", components)

        self.assertIsInstance(components["date_from"], gr.Text)
        self.assertIsInstance(components["date_to"], gr.Text)
        self.assertIsInstance(components["sender_filter"], gr.Text)
        self.assertIsInstance(components["subject_filter"], gr.Text)
        self.assertIsInstance(components["has_attachments"], gr.Checkbox)
        self.assertIsInstance(components["unreadOnly"], gr.Checkbox)
        self.assertIsInstance(components["apply_filter_btn"], gr.Button)
        self.assertIsInstance(components["clear_filter_btn"], gr.Button)


class TestActionButtons(unittest.TestCase):
    """Test ActionButtons component"""

    def test_init(self):
        """Test initialization"""
        action_buttons = ActionButtons()
        self.assertIsNotNone(action_buttons)

    def test_create(self):
        """Test creating action buttons components"""
        action_buttons = ActionButtons()
        components = action_buttons.create()

        self.assertIsInstance(components, dict)
        self.assertIn("refresh_btn", components)
        self.assertIn("cluster_btn", components)
        self.assertIn("summarize_btn", components)
        self.assertIn("reply_btn", components)
        self.assertIn("move_btn", components)
        self.assertIn("delete_btn", components)

        self.assertIsInstance(components["refresh_btn"], gr.Button)
        self.assertIsInstance(components["cluster_btn"], gr.Button)
        self.assertIsInstance(components["summarize_btn"], gr.Button)
        self.assertIsInstance(components["reply_btn"], gr.Button)
        self.assertIsInstance(components["move_btn"], gr.Button)
        self.assertIsInstance(components["delete_btn"], gr.Button)

        self.assertEqual(components["cluster_btn"].variant, "primary")
        self.assertEqual(components["refresh_btn"].variant, "secondary")
        self.assertEqual(components["summarize_btn"].variant, "secondary")
        self.assertEqual(components["reply_btn"].variant, "secondary")
        self.assertEqual(components["move_btn"].variant, "secondary")
        self.assertEqual(components["delete_btn"].variant, "secondary")


class TestTabManager(unittest.TestCase):
    """Test TabManager component"""

    def test_init(self):
        """Test initialization"""
        tab_manager = TabManager()
        self.assertIsNotNone(tab_manager)

    def test_create(self):
        """Test creating tab manager components"""
        tab_manager = TabManager()
        components = tab_manager.create()

        self.assertIsInstance(components, dict)
        self.assertIn("tabs", components)
        self.assertIn("active_tab", components)

        self.assertIsInstance(components["tabs"], gr.Tabs)
        self.assertIsInstance(components["active_tab"], gr.Text)

        self.assertFalse(components["active_tab"].visible)

    def test_create_tab(self):
        """Test creating a tab"""
        tab_manager = TabManager()

        mock_content = Mock()
        tab = tab_manager.create_tab("Test Tab", mock_content)

        self.assertIsInstance(tab, gr.Tab)
        self.assertEqual(tab.label, "Test Tab")

    def test_get_active_tab(self):
        """Test getting active tab"""
        tab_manager = TabManager()

        active_tab = tab_manager.get_active_tab()

        self.assertEqual(active_tab, "mail_browsing")


class TestMailHelperApp(unittest.TestCase):
    """Test MailHelperApp"""

    def setUp(self):
        """Setup test environment"""
        import tempfile
        from pathlib import Path

        # Create temp directory for config
        self.temp_dir = Path(tempfile.mkdtemp())
        self.config_path = self.temp_dir / "config.toml"

        # Create config directory
        self.config_path.parent.mkdir(parents=True, exist_ok=True)

        # Create test config file
        config_content = """
[storage]
path = "{storage_path}"

[exchange]
email = "test@example.com"
password = "test_password"

[llm]
provider = "openai"
model = "gpt-3.5-turbo"
temperature = 0.7

[clustering]
max_clusters = 10
similarity_threshold = 0.5
""".format(storage_path=self.temp_dir)

        with open(self.config_path, "w", encoding="utf-8") as f:
            f.write(config_content)

        # Create app with config
        from src.core.config import Config

        config = Config(self.config_path)
        self.app = MailHelperApp(config)

    def test_init(self):
        """Test initialization"""
        self.assertIsInstance(self.app.config, Config)
        self.assertIsInstance(self.app.credential_manager, CredentialManager)
        self.assertIsNone(self.app.mail_service)
        self.assertIsNone(self.app.clustering_engine)
        self.assertIsNotNone(self.app.llm_client)
        self.assertEqual(self.app.clusters, {})
        self.assertIsNone(self.app.selected_mail)
        self.assertIsInstance(
            self.app.plugin_manager, Mock
        )  # Would be actual PluginManager
        self.assertIsInstance(
            self.app.response_suggestion_engine, Mock
        )  # Would be actual engine
        self.assertIsInstance(self.app.theme, Monochrome)

    @patch("src.frontend.app.gr.Blocks")
    def test_create_interface(self, mock_blocks):
        """Test creating interface"""
        mock_interface = Mock()
        mock_blocks.return_value.__enter__.return_value = mock_interface

        interface = self.app.create_interface()

        self.assertEqual(interface, mock_interface)
        mock_blocks.assert_called_once()

    @patch("src.frontend.app.gr.Blocks")
    def test_create_interface_exception(self, mock_blocks):
        """Test creating interface with exception"""
        mock_blocks.side_effect = Exception("Test error")

        with pytest.raises(Exception, match="Test error"):
            self.app.create_interface()

    @patch("src.frontend.app.MailService")
    def test_connect_to_exchange_success(self, mock_mail_service):
        """Test successful connection to Exchange"""
        # Mock mail service
        mock_service_instance = Mock()
        mock_service_instance.get_status.return_value = Mock(value="connected")
        mock_service_instance.get_connection_info.return_value = {
            "email": "test@example.com"
        }
        mock_mail_service.return_value = mock_service_instance

        result = self.app._connect_to_exchange(
            "test@example.com", "password", None, True
        )

        self.assertEqual(result[0], "Verbunden als test@example.com")
        self.assertEqual(result[1], "connected")
        self.assertIn("test@example.com", result[2])

    @patch("src.frontend.app.MailService")
    def test_connect_to_exchange_missing_credentials(self, mock_mail_service):
        """Test connection with missing credentials"""
        result = self.app._connect_to_exchange("", "", None, True)

        self.assertIn("Bitte E-Mail und Passwort angeben", result[0])
        self.assertEqual(result[1], "Fehler")
        self.assertEqual(result[2], "Fehler")

    @patch("src.frontend.app.MailService")
    def test_connect_to_exchange_auth_error(self, mock_mail_service):
        """Test connection with authentication error"""
        from src.core.exceptions import AuthenticationError

        mock_service_instance = Mock()
        mock_service_instance.connect.side_effect = AuthenticationError(
            "Invalid credentials"
        )
        mock_mail_service.return_value = mock_service_instance

        result = self.app._connect_to_exchange(
            "test@example.com", "password", None, True
        )

        self.assertIn("Authentifizierungsfehler", result[0])
        self.assertEqual(result[1], "Fehler")
        self.assertEqual(result[2], "Fehler")

    def test_disconnect_from_exchange(self):
        """Test disconnecting from Exchange"""
        # Mock mail service
        self.app.mail_service = Mock()

        result = self.app._disconnect_from_exchange()

        self.assertEqual(result[0], "Getrennt")
        self.assertEqual(result[1], "Getrennt")
        self.assertEqual(result[2], "Keine Verbindung")
        self.assertIsNone(self.app.mail_service)

    def test_refresh_mail_list_no_service(self):
        """Test refreshing mail list with no service"""
        self.app.mail_service = None

        result = self.app._refresh_mail_list("Posteingang")

        self.assertEqual(result, [])

    @patch("src.frontend.app.MailService")
    def test_refresh_mail_list_success(self, mock_mail_service):
        """Test successful mail list refresh"""
        # Mock mail service
        mock_service_instance = Mock()
        mock_service_instance.get_folders.return_value = [
            Mock(name="Posteingang", folder_id="1")
        ]
        mock_service_instance.get_mails.return_value = Mock(
            mails=[
                Mock(
                    subject="Test Mail",
                    sender=Mock(email="sender@example.com"),
                    datetime_sent=datetime(2023, 1, 1, 9, 0, 0),
                    datetime_received=datetime(2023, 1, 1, 10, 0, 0),
                    status=Mock(value="unread"),
                )
            ]
        )
        mock_mail_service.return_value = mock_service_instance

        result = self.app._refresh_mail_list("Posteingang")

        self.assertEqual(len(result), 1)
        self.assertEqual(
            result[0],
            [
                "Test Mail",
                "sender@example.com",
                "2023-01-01 10:00",
                True,
            ],
        )

    def test_select_mail_no_data(self):
        """Test selecting mail with no data"""
        result = self.app._select_mail([], {})

        self.assertEqual(result, ("", "", "", "", None))

    def test_select_mail_success(self):
        """Test successful mail selection"""
        mail_data = [["Test Subject", "sender@example.com", "2023-01-01 10:00", True]]
        selection = {"row": 0}

        result = self.app._select_mail(mail_data, selection)

        self.assertEqual(result[0], "Test Subject")
        self.assertEqual(result[1], "sender@example.com")
        self.assertEqual(result[2], "2023-01-01 10:00")
        self.assertEqual(result[3], "Mail-Inhalt würde hier angezeigt werden...")
        self.assertEqual(result[4]["subject"], "Test Subject")
        self.assertEqual(result[4]["sender"], "sender@example.com")

    @patch("src.frontend.app.ClusteringEngine")
    def test_perform_clustering_success(self, mock_clustering_engine):
        """Test successful clustering"""
        # Mock mail service
        mock_service_instance = Mock()
        mock_service_instance.get_recent_mails.return_value = [
            Mock(subject="Test Mail 1", body="Content 1"),
            Mock(subject="Test Mail 2", body="Content 2"),
        ]
        self.app.mail_service = mock_service_instance

        # Mock clustering engine
        mock_engine_instance = Mock()
        mock_engine_instance.cluster_mails.return_value = {
            "cluster_1": Mock(size=2, keywords=["test", "mail"], avg_similarity=0.8)
        }
        mock_engine_instance.get_cluster_statistics.return_value = {
            "total_clusters": 1,
            "total_mails": 2,
            "avg_cluster_size": 2.0,
        }
        mock_clustering_engine.return_value = mock_engine_instance

        result = self.app._perform_clustering(5, 2, 0.3, 0.7)

        self.assertEqual(len(result[0]), 1)
        self.assertEqual(result[0][0], ["cluster_1", 2, "test, mail", "0.80"])
        self.assertIn("Anzahl Cluster: 1", result[1])

    def test_perform_clustering_no_service(self):
        """Test clustering with no mail service"""
        self.app.mail_service = None

        result = self.app._perform_clustering(5, 2, 0.3, 0.7)

        self.assertEqual(result[0], [])
        self.assertIn("Keine Verbindung zum Exchange-Server", result[1])

    @patch("src.frontend.app.ClusteringEngine")
    def test_optimize_cluster_count(self, mock_clustering_engine):
        """Test optimizing cluster count"""
        # Mock mail service
        mock_service_instance = Mock()
        mock_service_instance.get_recent_mails.return_value = [
            Mock(subject="Test Mail 1", body="Content 1"),
            Mock(subject="Test Mail 2", body="Content 2"),
        ]
        self.app.mail_service = mock_service_instance

        # Mock clustering engine
        mock_engine_instance = Mock()
        mock_engine_instance.optimize_cluster_count.return_value = 8
        mock_clustering_engine.return_value = mock_engine_instance

        result = self.app._optimize_cluster_count()

        self.assertEqual(result, 8)

    def test_optimize_cluster_count_no_service(self):
        """Test optimizing cluster count with no service"""
        self.app.mail_service = None
        self.app.clustering_engine = None

        result = self.app._optimize_cluster_count()

        self.assertEqual(result, 10)

    def test_generate_response_suggestions_no_llm(self):
        """Test generating response suggestions with no LLM client"""
        self.app.llm_client = None

        result = self.app._generate_response_suggestions(
            "Test context", "professionell"
        )

        self.assertIn("LLM-Client nicht verfügbar", result[0])
        self.assertIn("LLM-Client nicht verfügbar", result[1])

    def test_analyze_mail_content_no_engine(self):
        """Test analyzing mail content with no engine"""
        self.app.response_suggestion_engine = None

        result = self.app._analyze_mail_content("Test context")

        self.assertEqual(result, ("professionell", "mittel", "allgemein"))

    def test_copy_response(self):
        """Test copying response"""
        with patch("builtins.print") as mock_print:
            self.app._copy_response("Test response")

            mock_print.assert_called_once_with(
                "Response copied to clipboard: Test response"
            )

    def test_test_llm_connection_no_client(self):
        """Test testing LLM connection with no client"""
        self.app.llm_client = None

        result = self.app._test_llm_connection()

        self.assertEqual(result, "LLM-Client nicht verfügbar")

    @patch("src.frontend.app.LLMClient")
    def test_test_llm_connection_success(self, mock_llm_client):
        """Test successful LLM connection test"""
        mock_client_instance = Mock()
        mock_client_instance.test_model.return_value = True
        mock_llm_client.return_value = mock_client_instance

        result = self.app._test_llm_connection()

        self.assertEqual(result, "LLM-Verbindung erfolgreich")

    def test_clear_cache_no_service(self):
        """Test clearing cache with no service"""
        self.app.mail_service = None

        result = self.app._clear_cache()

        self.assertEqual(result, "Kein Mail-Service verfügbar")

    def test_clear_cache_success(self):
        """Test successful cache clearing"""
        mock_service_instance = Mock()
        mock_service_instance.clear_cache.return_value = None
        self.app.mail_service = mock_service_instance

        result = self.app._clear_cache()

        self.assertEqual(result, "Cache geleert")
        mock_service_instance.clear_cache.assert_called_once()
