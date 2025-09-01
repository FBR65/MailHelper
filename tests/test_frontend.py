"""
Tests for frontend components and application
"""

import pytest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock, call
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


class TestMailList:
    """Test MailList component"""

    def test_init(self):
        """Test initialization"""
        mail_list = MailList()

        assert mail_list.headers == ["Betreff", "Absender", "Datum", "Gelesen"]
        assert mail_list.datatype == ["str", "str", "str", "bool"]

    def test_create(self):
        """Test creating mail list component"""
        mail_list = MailList()
        component = mail_list.create()

        assert isinstance(component, gr.Dataframe)
        assert component.headers == ["Betreff", "Absender", "Datum", "Gelesen"]
        assert component.datatype == ["str", "str", "str", "bool"]
        assert component.interactive is False
        assert component.label == "Mails"
        assert component.height == 400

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

        assert len(formatted_data) == 2
        assert formatted_data[0] == [
            "Test Mail 1",
            "sender1@example.com",
            "2023-01-01 10:00:00",
            True,
        ]
        assert formatted_data[1] == [
            "Test Mail 2",
            "sender2@example.com",
            "2023-01-01 11:00:00",
            False,
        ]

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

        assert len(formatted_data) == 1
        assert formatted_data[0] == ["Test Mail", "", "", False]


class TestClusterView:
    """Test ClusterView component"""

    def test_init(self):
        """Test initialization"""
        cluster_view = ClusterView()

        assert cluster_view.headers == [
            "Cluster-ID",
            "Anzahl Mails",
            "Schlüsselwörter",
            "Ähnlichkeit",
        ]
        assert cluster_view.datatype == ["str", "int", "str", "float"]

    def test_create(self):
        """Test creating cluster view component"""
        cluster_view = ClusterView()
        component = cluster_view.create()

        assert isinstance(component, gr.Dataframe)
        assert component.headers == [
            "Cluster-ID",
            "Anzahl Mails",
            "Schlüsselwörter",
            "Ähnlichkeit",
        ]
        assert component.datatype == ["str", "int", "str", "float"]
        assert component.interactive is False
        assert component.label == "Cluster"
        assert component.height == 400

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

        assert len(formatted_data) == 2
        assert formatted_data[0] == ["cluster_1", 5, "test, mail, example", "0.85"]
        assert formatted_data[1] == [
            "cluster_2",
            3,
            "important, urgent, business",
            "0.92",
        ]

    def test_format_cluster_data_empty_keywords(self):
        """Test formatting cluster data with empty keywords"""
        cluster_view = ClusterView()

        test_clusters = {
            "cluster_1": {"size": 2, "keywords": [], "avg_similarity": 0.75}
        }

        formatted_data = cluster_view.format_cluster_data(test_clusters)

        assert len(formatted_data) == 1
        assert formatted_data[0] == ["cluster_1", 2, "", "0.75"]


class TestMailViewer:
    """Test MailViewer component"""

    def test_init(self):
        """Test initialization"""
        mail_viewer = MailViewer()
        assert mail_viewer is not None

    def test_create(self):
        """Test creating mail viewer components"""
        mail_viewer = MailViewer()
        components = mail_viewer.create()

        assert isinstance(components, dict)
        assert "subject" in components
        assert "sender" in components
        assert "date" in components
        assert "body" in components
        assert "attachments" in components

        assert isinstance(components["subject"], gr.Text)
        assert isinstance(components["sender"], gr.Text)
        assert isinstance(components["date"], gr.Text)
        assert isinstance(components["body"], gr.Textbox)
        assert isinstance(components["attachments"], gr.Text)

        assert components["subject"].interactive is False
        assert components["sender"].interactive is False
        assert components["date"].interactive is False
        assert components["body"].interactive is False
        assert components["attachments"].interactive is False

    def test_display_mail(self):
        """Test displaying mail details"""
        mail_viewer = MailViewer()

        test_mail = {
            "subject": "Test Subject",
            "sender": {"email": "sender@example.com"},
            "datetime_received": "2023-01-01 10:00:00",
            "body": "This is the mail body content.",
            "attachments": ["file1.pdf", "file2.docx"],
        }

        display_data = mail_viewer.display_mail(test_mail)

        assert display_data["subject"] == "Test Subject"
        assert display_data["sender"] == "sender@example.com"
        assert display_data["date"] == "2023-01-01 10:00:00"
        assert display_data["body"] == "This is the mail body content."
        assert display_data["attachments"] == "file1.pdf, file2.docx"

    def test_display_mail_missing_fields(self):
        """Test displaying mail with missing fields"""
        mail_viewer = MailViewer()

        test_mail = {
            "subject": "Test Subject"
            # Missing other fields
        }

        display_data = mail_viewer.display_mail(test_mail)

        assert display_data["subject"] == "Test Subject"
        assert display_data["sender"] == ""
        assert display_data["date"] == ""
        assert display_data["body"] == ""
        assert display_data["attachments"] == ""


class TestResponseGenerator:
    """Test ResponseGenerator component"""

    def test_init(self):
        """Test initialization"""
        response_generator = ResponseGenerator()
        assert response_generator is not None

    def test_create(self):
        """Test creating response generator components"""
        response_generator = ResponseGenerator()
        components = response_generator.create()

        assert isinstance(components, dict)
        assert "context" in components
        assert "tone" in components
        assert "generate_btn" in components
        assert "rejection" in components
        assert "acceptance" in components
        assert "generated_response" in components
        assert "copy_btn" in components
        assert "send_btn" in components

        assert isinstance(components["context"], gr.Textbox)
        assert isinstance(components["tone"], gr.Dropdown)
        assert isinstance(components["generate_btn"], gr.Button)
        assert isinstance(components["rejection"], gr.Textbox)
        assert isinstance(components["acceptance"], gr.Textbox)
        assert isinstance(components["generated_response"], gr.Textbox)
        assert isinstance(components["copy_btn"], gr.Button)
        assert isinstance(components["send_btn"], gr.Button)

        assert components["generate_btn"].variant == "primary"


class TestSettingsPanel:
    """Test SettingsPanel component"""

    def test_init(self):
        """Test initialization"""
        settings_panel = SettingsPanel()
        assert settings_panel is not None

    def test_create(self):
        """Test creating settings panel components"""
        settings_panel = SettingsPanel()
        components = settings_panel.create()

        assert isinstance(components, dict)
        assert "llm_provider" in components
        assert "llm_model" in components
        assert "llm_base_url" in components
        assert "llm_temperature" in components
        assert "llm_test_btn" in components
        assert "llm_status" in components
        assert "storage_path" in components
        assert "clear_cache_btn" in components
        assert "cache_info" in components

        assert isinstance(components["llm_provider"], gr.Dropdown)
        assert isinstance(components["llm_model"], gr.Text)
        assert isinstance(components["llm_base_url"], gr.Text)
        assert isinstance(components["llm_temperature"], gr.Slider)
        assert isinstance(components["llm_test_btn"], gr.Button)
        assert isinstance(components["llm_status"], gr.Text)
        assert isinstance(components["storage_path"], gr.Text)
        assert isinstance(components["clear_cache_btn"], gr.Button)
        assert isinstance(components["cache_info"], gr.Text)


class TestStatusBar:
    """Test StatusBar component"""

    def test_init(self):
        """Test initialization"""
        status_bar = StatusBar()
        assert status_bar is not None

    def test_create(self):
        """Test creating status bar components"""
        status_bar = StatusBar()
        components = status_bar.create()

        assert isinstance(components, dict)
        assert "status" in components
        assert "connection_info" in components
        assert "mail_count" in components
        assert "cluster_count" in components

        assert isinstance(components["status"], gr.Text)
        assert isinstance(components["connection_info"], gr.Text)
        assert isinstance(components["mail_count"], gr.Text)
        assert isinstance(components["cluster_count"], gr.Text)

        assert components["status"].interactive is False
        assert components["connection_info"].interactive is False
        assert components["mail_count"].interactive is False
        assert components["cluster_count"].interactive is False


class TestAuthenticationPanel:
    """Test AuthenticationPanel component"""

    def test_init(self):
        """Test initialization"""
        auth_panel = AuthenticationPanel()
        assert auth_panel is not None

    def test_create(self):
        """Test creating authentication panel components"""
        auth_panel = AuthenticationPanel()
        components = auth_panel.create()

        assert isinstance(components, dict)
        assert "email" in components
        assert "password" in components
        assert "domain" in components
        assert "autodiscover" in components
        assert "connect_btn" in components
        assert "disconnect_btn" in components
        assert "auth_status" in components

        assert isinstance(components["email"], gr.Text)
        assert isinstance(components["password"], gr.Text)
        assert isinstance(components["domain"], gr.Text)
        assert isinstance(components["autodiscover"], gr.Checkbox)
        assert isinstance(components["connect_btn"], gr.Button)
        assert isinstance(components["disconnect_btn"], gr.Button)
        assert isinstance(components["auth_status"], gr.Text)

        assert components["connect_btn"].variant == "primary"
        assert components["password"].type == "password"


class TestClusterDetails:
    """Test ClusterDetails component"""

    def test_init(self):
        """Test initialization"""
        cluster_details = ClusterDetails()
        assert cluster_details is not None

    def test_create(self):
        """Test creating cluster details components"""
        cluster_details = ClusterDetails()
        components = cluster_details.create()

        assert isinstance(components, dict)
        assert "cluster_info" in components
        assert "keywords" in components
        assert "mail_preview" in components
        assert "export_btn" in components

        assert isinstance(components["cluster_info"], gr.Textbox)
        assert isinstance(components["keywords"], gr.Textbox)
        assert isinstance(components["mail_preview"], gr.Dataframe)
        assert isinstance(components["export_btn"], gr.Button)

        assert components["cluster_info"].interactive is False
        assert components["keywords"].interactive is False
        assert components["mail_preview"].interactive is False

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

        assert "cluster_info" in display_data
        assert "keywords" in display_data
        assert "mail_preview" in display_data

        assert "test_cluster" in display_data["cluster_info"]
        assert "5" in display_data["cluster_info"]
        assert "0.85" in display_data["cluster_info"]
        assert "test, mail, example" in display_data["keywords"]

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

        assert len(preview) == 3  # Should show all 3 mails (less than 5)
        assert preview[0] == ["Mail 1", "sender1@example.com", "2023-01-01 10:00:00"]
        assert preview[1] == ["Mail 2", "sender2@example.com", "2023-01-01 11:00:00"]
        assert preview[2] == ["Mail 3", "sender3@example.com", "2023-01-01 12:00:00"]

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

        assert len(preview) == 5  # Should limit to first 5 mails


class TestProgressIndicator:
    """Test ProgressIndicator component"""

    def test_init(self):
        """Test initialization"""
        progress_indicator = ProgressIndicator()
        assert progress_indicator is not None

    def test_create(self):
        """Test creating progress indicator components"""
        progress_indicator = ProgressIndicator()
        components = progress_indicator.create()

        assert isinstance(components, dict)
        assert "progress" in components
        assert "status" in components

        assert isinstance(components["progress"], gr.HTML)
        assert isinstance(components["status"], gr.Text)

        assert components["status"].interactive is False

    def test_show_progress_with_percentage(self):
        """Test showing progress with percentage"""
        progress_indicator = ProgressIndicator()

        html = progress_indicator.show_progress("Processing", 50)

        assert "Processing (50%)" in html
        assert "width: 50%;" in html
        assert "background-color: #4CAF50;" in html

    def test_show_progress_without_percentage(self):
        """Test showing progress without percentage"""
        progress_indicator = ProgressIndicator()

        html = progress_indicator.show_progress("Processing")

        assert "<div>Processing</div>" in html

    def test_hide_progress(self):
        """Test hiding progress"""
        progress_indicator = ProgressIndicator()

        html = progress_indicator.hide_progress()

        assert html == ""


class TestNotificationPanel:
    """Test NotificationPanel component"""

    def test_init(self):
        """Test initialization"""
        notification_panel = NotificationPanel()
        assert notification_panel is not None
        assert notification_panel.notifications == []

    def test_create(self):
        """Test creating notification panel components"""
        notification_panel = NotificationPanel()
        components = notification_panel.create()

        assert isinstance(components, dict)
        assert "notifications" in components
        assert "clear_btn" in components

        assert isinstance(components["notifications"], gr.HTML)
        assert isinstance(components["clear_btn"], gr.Button)

    def test_add_notification(self):
        """Test adding notification"""
        notification_panel = NotificationPanel()

        notification_panel.add_notification("Test message", "info")

        assert len(notification_panel.notifications) == 1
        assert notification_panel.notifications[0]["message"] == "Test message"
        assert notification_panel.notifications[0]["level"] == "info"
        assert "timestamp" in notification_panel.notifications[0]

    def test_add_notification_limit(self):
        """Test notification limit"""
        notification_panel = NotificationPanel()

        # Add 15 notifications
        for i in range(15):
            notification_panel.add_notification(f"Message {i}")

        # Should keep only last 10
        assert len(notification_panel.notifications) == 10
        assert notification_panel.notifications[0]["message"] == "Message 5"
        assert notification_panel.notifications[-1]["message"] == "Message 14"

    def test_get_notifications_html_empty(self):
        """Test getting notifications HTML when empty"""
        notification_panel = NotificationPanel()

        html = notification_panel.get_notifications_html()

        assert "<div>Keine Benachrichtigungen</div>" in html

    def test_get_notifications_html_with_notifications(self):
        """Test getting notifications HTML with notifications"""
        notification_panel = NotificationPanel()

        notification_panel.add_notification("Test message", "info")
        notification_panel.add_notification("Error message", "error")

        html = notification_panel.get_notifications_html()

        assert "Test message" in html
        assert "Error message" in html
        assert "#2196F3" in html  # info color
        assert "#F44336" in html  # error color

    def test_get_notification_color(self):
        """Test getting notification color"""
        notification_panel = NotificationPanel()

        assert notification_panel._get_notification_color("info") == "#2196F3"
        assert notification_panel._get_notification_color("success") == "#4CAF50"
        assert notification_panel._get_notification_color("warning") == "#FF9800"
        assert notification_panel._get_notification_color("error") == "#F44336"
        assert (
            notification_panel._get_notification_color("unknown") == "#2196F3"
        )  # default

    def test_clear_notifications(self):
        """Test clearing notifications"""
        notification_panel = NotificationPanel()

        notification_panel.add_notification("Test message")
        notification_panel.clear_notifications()

        assert len(notification_panel.notifications) == 0


class TestFileDownloader:
    """Test FileDownloader component"""

    def test_init(self):
        """Test initialization"""
        file_downloader = FileDownloader()
        assert file_downloader is not None

    def test_create(self):
        """Test creating file downloader components"""
        file_downloader = FileDownloader()
        components = file_downloader.create()

        assert isinstance(components, dict)
        assert "download_btn" in components
        assert "file_content" in components
        assert "filename" in components

        assert isinstance(components["download_btn"], gr.Button)
        assert isinstance(components["file_content"], gr.Textbox)
        assert isinstance(components["filename"], gr.Textbox)

        assert components["file_content"].visible is False
        assert components["filename"].visible is False

    @patch("tempfile.NamedTemporaryFile")
    def test_create_download_file(self, mock_tempfile):
        """Test creating download file"""
        file_downloader = FileDownloader()

        # Mock temporary file
        mock_file = Mock()
        mock_file.name = "/tmp/test_file.txt"
        mock_tempfile.return_value.__enter__.return_value = mock_file

        html = file_downloader.create_download_file("Test content", "test_file.txt")

        assert "test_file.txt herunterladen" in html
        assert "file:///tmp/test_file.txt" in html
        assert 'download="test_file.txt"' in html


class TestSearchBox:
    """Test SearchBox component"""

    def test_init(self):
        """Test initialization"""
        search_box = SearchBox()
        assert search_box is not None

    def test_create(self):
        """Test creating search box components"""
        search_box = SearchBox()
        components = search_box.create()

        assert isinstance(components, dict)
        assert "search_input" in components
        assert "search_btn" in components
        assert "search_results" in components

        assert isinstance(components["search_input"], gr.Text)
        assert isinstance(components["search_btn"], gr.Button)
        assert isinstance(components["search_results"], gr.Dataframe)

        assert components["search_results"].headers == [
            "Betreff",
            "Absender",
            "Datum",
            "Relevanz",
        ]
        assert components["search_results"].datatype == ["str", "str", "str", "float"]


class TestFilterPanel:
    """Test FilterPanel component"""

    def test_init(self):
        """Test initialization"""
        filter_panel = FilterPanel()
        assert filter_panel is not None

    def test_create(self):
        """Test creating filter panel components"""
        filter_panel = FilterPanel()
        components = filter_panel.create()

        assert isinstance(components, dict)
        assert "date_from" in components
        assert "date_to" in components
        assert "sender_filter" in components
        assert "subject_filter" in components
        assert "has_attachments" in components
        assert "unreadOnly" in components
        assert "apply_filter_btn" in components
        assert "clear_filter_btn" in components

        assert isinstance(components["date_from"], gr.Text)
        assert isinstance(components["date_to"], gr.Text)
        assert isinstance(components["sender_filter"], gr.Text)
        assert isinstance(components["subject_filter"], gr.Text)
        assert isinstance(components["has_attachments"], gr.Checkbox)
        assert isinstance(components["unreadOnly"], gr.Checkbox)
        assert isinstance(components["apply_filter_btn"], gr.Button)
        assert isinstance(components["clear_filter_btn"], gr.Button)


class TestActionButtons:
    """Test ActionButtons component"""

    def test_init(self):
        """Test initialization"""
        action_buttons = ActionButtons()
        assert action_buttons is not None

    def test_create(self):
        """Test creating action buttons components"""
        action_buttons = ActionButtons()
        components = action_buttons.create()

        assert isinstance(components, dict)
        assert "refresh_btn" in components
        assert "cluster_btn" in components
        assert "summarize_btn" in components
        assert "reply_btn" in components
        assert "move_btn" in components
        assert "delete_btn" in components

        assert isinstance(components["refresh_btn"], gr.Button)
        assert isinstance(components["cluster_btn"], gr.Button)
        assert isinstance(components["summarize_btn"], gr.Button)
        assert isinstance(components["reply_btn"], gr.Button)
        assert isinstance(components["move_btn"], gr.Button)
        assert isinstance(components["delete_btn"], gr.Button)

        assert components["cluster_btn"].variant == "primary"
        assert components["refresh_btn"].variant == "secondary"
        assert components["summarize_btn"].variant == "secondary"
        assert components["reply_btn"].variant == "secondary"
        assert components["move_btn"].variant == "secondary"
        assert components["delete_btn"].variant == "secondary"


class TestTabManager:
    """Test TabManager component"""

    def test_init(self):
        """Test initialization"""
        tab_manager = TabManager()
        assert tab_manager is not None

    def test_create(self):
        """Test creating tab manager components"""
        tab_manager = TabManager()
        components = tab_manager.create()

        assert isinstance(components, dict)
        assert "tabs" in components
        assert "active_tab" in components

        assert isinstance(components["tabs"], gr.Tabs)
        assert isinstance(components["active_tab"], gr.Text)

        assert components["active_tab"].visible is False

    def test_create_tab(self):
        """Test creating a tab"""
        tab_manager = TabManager()

        mock_content = Mock()
        tab = tab_manager.create_tab("Test Tab", mock_content)

        assert isinstance(tab, gr.Tab)
        assert tab.label == "Test Tab"

    def test_get_active_tab(self):
        """Test getting active tab"""
        tab_manager = TabManager()

        active_tab = tab_manager.get_active_tab()

        assert active_tab == "mail_browsing"


class TestMailHelperApp:
    """Test MailHelperApp"""

    def setup_method(self):
        """Setup test environment"""
        self.app = MailHelperApp()

    def test_init(self):
        """Test initialization"""
        assert isinstance(self.app.config, Config)
        assert isinstance(self.app.credential_manager, CredentialManager)
        assert self.app.mail_service is None
        assert self.app.clustering_engine is None
        assert self.app.llm_client is not None
        assert self.app.clusters == {}
        assert self.app.selected_mail is None
        assert isinstance(
            self.app.plugin_manager, Mock
        )  # Would be actual PluginManager
        assert isinstance(
            self.app.response_suggestion_engine, Mock
        )  # Would be actual engine
        assert isinstance(self.app.theme, Monochrome)

    @patch("src.frontend.app.gr.Blocks")
    def test_create_interface(self, mock_blocks):
        """Test creating interface"""
        mock_interface = Mock()
        mock_blocks.return_value.__enter__.return_value = mock_interface

        interface = self.app.create_interface()

        assert interface == mock_interface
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

        assert result[0] == "Verbunden als test@example.com"
        assert result[1] == "connected"
        assert "test@example.com" in result[2]

    @patch("src.frontend.app.MailService")
    def test_connect_to_exchange_missing_credentials(self, mock_mail_service):
        """Test connection with missing credentials"""
        result = self.app._connect_to_exchange("", "", None, True)

        assert "Bitte E-Mail und Passwort angeben" in result[0]
        assert result[1] == "Fehler"
        assert result[2] == "Fehler"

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

        assert "Authentifizierungsfehler" in result[0]
        assert result[1] == "Fehler"
        assert result[2] == "Fehler"

    def test_disconnect_from_exchange(self):
        """Test disconnecting from Exchange"""
        # Mock mail service
        self.app.mail_service = Mock()

        result = self.app._disconnect_from_exchange()

        assert result[0] == "Getrennt"
        assert result[1] == "Getrennt"
        assert result[2] == "Keine Verbindung"
        assert self.app.mail_service is None

    def test_refresh_mail_list_no_service(self):
        """Test refreshing mail list with no service"""
        self.app.mail_service = None

        result = self.app._refresh_mail_list("Posteingang")

        assert result == []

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
                    datetime_received=datetime(2023, 1, 1, 10, 0, 0),
                    status=Mock(value="unread"),
                )
            ]
        )
        mock_mail_service.return_value = mock_service_instance

        result = self.app._refresh_mail_list("Posteingang")

        assert len(result) == 1
        assert result[0] == [
            "Test Mail",
            "sender@example.com",
            "2023-01-01 10:00",
            True,
        ]

    def test_select_mail_no_data(self):
        """Test selecting mail with no data"""
        result = self.app._select_mail([], {})

        assert result == ("", "", "", "", None)

    def test_select_mail_success(self):
        """Test successful mail selection"""
        mail_data = [["Test Subject", "sender@example.com", "2023-01-01 10:00", True]]
        selection = {"row": 0}

        result = self.app._select_mail(mail_data, selection)

        assert result[0] == "Test Subject"
        assert result[1] == "sender@example.com"
        assert result[2] == "2023-01-01 10:00"
        assert result[3] == "Mail-Inhalt würde hier angezeigt werden..."
        assert result[4]["subject"] == "Test Subject"
        assert result[4]["sender"] == "sender@example.com"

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

        assert len(result[0]) == 1
        assert result[0][0] == ["cluster_1", 2, "test, mail", "0.80"]
        assert "Anzahl Cluster: 1" in result[1]

    def test_perform_clustering_no_service(self):
        """Test clustering with no mail service"""
        self.app.mail_service = None

        result = self.app._perform_clustering(5, 2, 0.3, 0.7)

        assert result[0] == []
        assert "Keine Verbindung zum Exchange-Server" in result[1]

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

        assert result == 8

    def test_optimize_cluster_count_no_service(self):
        """Test optimizing cluster count with no service"""
        self.app.mail_service = None
        self.app.clustering_engine = None

        result = self.app._optimize_cluster_count()

        assert result == 10

    def test_generate_response_suggestions_no_llm(self):
        """Test generating response suggestions with no LLM client"""
        self.app.llm_client = None

        result = self.app._generate_response_suggestions(
            "Test context", "professionell"
        )

        assert "LLM-Client nicht verfügbar" in result[0]
        assert "LLM-Client nicht verfügbar" in result[1]

    def test_analyze_mail_content_no_engine(self):
        """Test analyzing mail content with no engine"""
        self.app.response_suggestion_engine = None

        result = self.app._analyze_mail_content("Test context")

        assert result == ("professionell", "mittel", "allgemein")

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

        assert result == "LLM-Client nicht verfügbar"

    @patch("src.frontend.app.LLMClient")
    def test_test_llm_connection_success(self, mock_llm_client):
        """Test successful LLM connection test"""
        mock_client_instance = Mock()
        mock_client_instance.test_model.return_value = True
        mock_llm_client.return_value = mock_client_instance

        result = self.app._test_llm_connection()

        assert result == "LLM-Verbindung erfolgreich"

    def test_clear_cache_no_service(self):
        """Test clearing cache with no service"""
        self.app.mail_service = None

        result = self.app._clear_cache()

        assert result == "Kein Mail-Service verfügbar"

    def test_clear_cache_success(self):
        """Test successful cache clearing"""
        mock_service_instance = Mock()
        mock_service_instance.clear_cache.return_value = None
        self.app.mail_service = mock_service_instance

        result = self.app._clear_cache()

        assert result == "Cache geleert"
        mock_service_instance.clear_cache.assert_called_once()
