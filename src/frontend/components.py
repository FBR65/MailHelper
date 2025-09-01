"""
Reusable UI components for MailHelper frontend
"""

import gradio as gr
from typing import Dict, List, Any, Optional
from datetime import datetime
import json


class MailList:
    """Mail list component"""

    def __init__(self):
        self.headers = ["Betreff", "Absender", "Datum", "Gelesen"]
        self.datatype = ["str", "str", "str", "bool"]

    def create(self) -> gr.Dataframe:
        """Create mail list component"""
        return gr.Dataframe(
            headers=self.headers,
            datatype=self.datatype,
            interactive=False,
            label="Mails",
            height=400,
            wrap=True,
        )

    def format_mail_data(self, mails: List[Dict[str, Any]]) -> List[List[str]]:
        """Format mail data for display"""
        formatted_data = []

        for mail in mails:
            formatted_data.append(
                [
                    mail.get("subject", ""),
                    mail.get("sender", {}).get("email", ""),
                    mail.get("datetime_received", ""),
                    mail.get("status", "") == "unread",
                ]
            )

        return formatted_data


class ClusterView:
    """Cluster view component"""

    def __init__(self):
        self.headers = ["Cluster-ID", "Anzahl Mails", "Schlüsselwörter", "Ähnlichkeit"]
        self.datatype = ["str", "int", "str", "float"]

    def create(self) -> gr.Dataframe:
        """Create cluster view component"""
        return gr.Dataframe(
            headers=self.headers,
            datatype=self.datatype,
            interactive=False,
            label="Cluster",
            height=400,
            wrap=True,
        )

    def format_cluster_data(self, clusters: Dict[str, Any]) -> List[List[str]]:
        """Format cluster data for display"""
        formatted_data = []

        for cluster_id, cluster in clusters.items():
            keywords = ", ".join(cluster.get("keywords", [])[:5])
            similarity = cluster.get("avg_similarity", 0.0)

            formatted_data.append(
                [cluster_id, cluster.get("size", 0), keywords, f"{similarity:.2f}"]
            )

        return formatted_data


class MailViewer:
    """Mail viewer component"""

    def __init__(self):
        pass

    def create(self) -> Dict[str, gr.Component]:
        """Create mail viewer components"""
        return {
            "subject": gr.Text(label="Betreff", interactive=False),
            "sender": gr.Text(label="Absender", interactive=False),
            "date": gr.Text(label="Datum", interactive=False),
            "body": gr.Textbox(label="Inhalt", lines=15, interactive=False),
            "attachments": gr.Text(label="Anhänge", interactive=False),
        }

    def display_mail(self, mail: Dict[str, Any]) -> Dict[str, str]:
        """Display mail details"""
        return {
            "subject": mail.get("subject", ""),
            "sender": mail.get("sender", {}).get("email", ""),
            "date": mail.get("datetime_received", ""),
            "body": mail.get("body", ""),
            "attachments": ", ".join(mail.get("attachments", [])),
        }


class ResponseGenerator:
    """Response generator component"""

    def __init__(self):
        pass

    def create(self) -> Dict[str, gr.Component]:
        """Create response generator components"""
        return {
            "context": gr.Textbox(
                label="Mail-Kontext",
                lines=5,
                placeholder="Hier den Mail-Inhalt einfügen...",
            ),
            "tone": gr.Dropdown(
                label="Ton",
                choices=["professionell", "freundlich", "formell", "locker"],
                value="professionell",
            ),
            "generate_btn": gr.Button(
                "Antwortvorschläge generieren", variant="primary"
            ),
            "rejection": gr.Textbox(label="Ablehnung", lines=5, interactive=True),
            "acceptance": gr.Textbox(label="Zustimmung", lines=5, interactive=True),
            "generated_response": gr.Textbox(
                label="Generierte Antwort", lines=10, interactive=True
            ),
            "copy_btn": gr.Button("Antwort kopieren"),
            "send_btn": gr.Button("Antwort senden"),
        }


class SettingsPanel:
    """Settings panel component"""

    def __init__(self):
        pass

    def create(self) -> Dict[str, gr.Component]:
        """Create settings panel components"""
        return {
            "llm_provider": gr.Dropdown(
                label="LLM Provider", choices=["ollama", "openai"], value="ollama"
            ),
            "llm_model": gr.Text(label="Modell", value="qwen2.5:latest"),
            "llm_base_url": gr.Text(
                label="Base URL", value="http://localhost:11434/v1"
            ),
            "llm_temperature": gr.Slider(
                label="Temperature", minimum=0.0, maximum=2.0, value=0.7, step=0.1
            ),
            "llm_test_btn": gr.Button("LLM-Verbindung testen"),
            "llm_status": gr.Text(label="LLM-Status", interactive=False),
            "storage_path": gr.Text(
                label="Speicherpfad", value="%USERPROFILE%\\MailHelper\\storage"
            ),
            "clear_cache_btn": gr.Button("Cache leeren"),
            "cache_info": gr.Text(label="Cache-Informationen", interactive=False),
        }


class StatusBar:
    """Status bar component"""

    def __init__(self):
        pass

    def create(self) -> Dict[str, gr.Component]:
        """Create status bar components"""
        return {
            "status": gr.Text(
                value="Nicht verbunden", label="Status", interactive=False
            ),
            "connection_info": gr.Text(
                value="Keine Verbindung",
                label="Verbindungsinformationen",
                interactive=False,
            ),
            "mail_count": gr.Text(
                value="0 Mails", label="Anzahl Mails", interactive=False
            ),
            "cluster_count": gr.Text(
                value="0 Cluster", label="Anzahl Cluster", interactive=False
            ),
        }


class AuthenticationPanel:
    """Authentication panel component"""

    def __init__(self):
        pass

    def create(self) -> Dict[str, gr.Component]:
        """Create authentication panel components"""
        return {
            "email": gr.Text(label="E-Mail-Adresse", placeholder="ihre.email@firma.de"),
            "password": gr.Text(
                label="Passwort", type="password", placeholder="Ihr Passwort"
            ),
            "domain": gr.Text(label="Domäne (optional)", placeholder="FIRMA"),
            "autodiscover": gr.Checkbox(label="Autodiscover verwenden", value=True),
            "connect_btn": gr.Button("Verbinden", variant="primary"),
            "disconnect_btn": gr.Button("Trennen"),
            "auth_status": gr.Text(label="Authentifizierungsstatus", interactive=False),
        }


class ClusterDetails:
    """Cluster details component"""

    def __init__(self):
        pass

    def create(self) -> Dict[str, gr.Component]:
        """Create cluster details components"""
        return {
            "cluster_info": gr.Textbox(
                label="Cluster-Informationen", lines=5, interactive=False
            ),
            "keywords": gr.Textbox(label="Schlüsselwörter", lines=3, interactive=False),
            "mail_preview": gr.Dataframe(
                headers=["Betreff", "Absender", "Datum"],
                datatype=["str", "str", "str"],
                interactive=False,
                label="Mail-Vorschau",
                height=200,
            ),
            "export_btn": gr.Button("Cluster exportieren"),
        }

    def display_cluster_details(self, cluster: Dict[str, Any]) -> Dict[str, Any]:
        """Display cluster details"""
        return {
            "cluster_info": f"Cluster-ID: {cluster.get('cluster_id', '')}\\n"
            f"Anzahl Mails: {cluster.get('size', 0)}\\n"
            f"Durchschnittliche Ähnlichkeit: {cluster.get('avg_similarity', 0.0):.2f}\\n"
            f"Erstellt: {cluster.get('created_at', '')}",
            "keywords": ", ".join(cluster.get("keywords", [])),
            "mail_preview": self._format_mail_preview(cluster.get("mails", [])),
        }

    def _format_mail_preview(self, mails: List[Dict[str, Any]]) -> List[List[str]]:
        """Format mail preview"""
        preview = []
        for mail in mails[:5]:  # Show first 5 mails
            preview.append(
                [
                    mail.get("subject", ""),
                    mail.get("sender", {}).get("email", ""),
                    mail.get("datetime_received", ""),
                ]
            )
        return preview


class ProgressIndicator:
    """Progress indicator component"""

    def __init__(self):
        pass

    def create(self) -> Dict[str, gr.Component]:
        """Create progress indicator components"""
        return {
            "progress": gr.HTML(value=""),
            "status": gr.Text(label="Status", interactive=False),
        }

    def show_progress(self, message: str, percentage: int = 0) -> str:
        """Show progress indicator"""
        if percentage > 0:
            return f"""
            <div style="width: 100%; background-color: #f0f0f0; border-radius: 4px;">
                <div style="width: {percentage}%; background-color: #4CAF50; height: 20px; border-radius: 4px; text-align: center; line-height: 20px; color: white;">
                    {message} ({percentage}%)
                </div>
            </div>
            """
        else:
            return f"<div>{message}</div>"

    def hide_progress(self) -> str:
        """Hide progress indicator"""
        return ""


class NotificationPanel:
    """Notification panel component"""

    def __init__(self):
        self.notifications = []

    def create(self) -> Dict[str, gr.Component]:
        """Create notification panel components"""
        return {
            "notifications": gr.HTML(value=""),
            "clear_btn": gr.Button("Benachrichtigungen leeren"),
        }

    def add_notification(self, message: str, level: str = "info") -> None:
        """Add notification"""
        notification = {
            "message": message,
            "level": level,
            "timestamp": datetime.now().strftime("%H:%M:%S"),
        }
        self.notifications.append(notification)

        # Keep only last 10 notifications
        if len(self.notifications) > 10:
            self.notifications = self.notifications[-10:]

    def get_notifications_html(self) -> str:
        """Get notifications as HTML"""
        if not self.notifications:
            return "<div>Keine Benachrichtigungen</div>"

        html = "<div style='max-height: 200px; overflow-y: auto;'>"
        for notification in self.notifications:
            color = self._get_notification_color(notification["level"])
            html += f"""
            <div style='margin: 5px 0; padding: 10px; border-left: 4px solid {color}; background-color: #f9f9f9;'>
                <div style='font-weight: bold;'>{notification["timestamp"]}</div>
                <div>{notification["message"]}</div>
            </div>
            """
        html += "</div>"
        return html

    def _get_notification_color(self, level: str) -> str:
        """Get notification color by level"""
        colors = {
            "info": "#2196F3",
            "success": "#4CAF50",
            "warning": "#FF9800",
            "error": "#F44336",
        }
        return colors.get(level, "#2196F3")

    def clear_notifications(self) -> None:
        """Clear all notifications"""
        self.notifications = []


class FileDownloader:
    """File downloader component"""

    def __init__(self):
        pass

    def create(self) -> Dict[str, gr.Component]:
        """Create file downloader components"""
        return {
            "download_btn": gr.Button("Datei herunterladen"),
            "file_content": gr.Textbox(visible=False),
            "filename": gr.Textbox(visible=False),
        }

    def create_download_file(
        self, content: str, filename: str, content_type: str = "text/plain"
    ) -> str:
        """Create downloadable file"""
        import tempfile
        import base64

        # Create temporary file
        with tempfile.NamedTemporaryFile(
            delete=False, suffix=f".{filename.split('.')[-1]}"
        ) as tmp_file:
            tmp_file.write(content.encode("utf-8"))
            tmp_file_path = tmp_file.name

        # Create download link
        download_link = f"""
        <a href="file://{tmp_file_path}" download="{filename}" style="display: inline-block; padding: 10px 20px; background-color: #4CAF50; color: white; text-decoration: none; border-radius: 4px;">
            {filename} herunterladen
        </a>
        """

        return download_link


class SearchBox:
    """Search box component"""

    def __init__(self):
        pass

    def create(self) -> Dict[str, gr.Component]:
        """Create search box components"""
        return {
            "search_input": gr.Text(
                label="Suche", placeholder="Suchbegriff eingeben..."
            ),
            "search_btn": gr.Button("Suchen"),
            "search_results": gr.Dataframe(
                headers=["Betreff", "Absender", "Datum", "Relevanz"],
                datatype=["str", "str", "str", "float"],
                interactive=False,
                label="Suchergebnisse",
                height=300,
            ),
        }


class FilterPanel:
    """Filter panel component"""

    def __init__(self):
        pass

    def create(self) -> Dict[str, gr.Component]:
        """Create filter panel components"""
        return {
            "date_from": gr.Text(label="Datum von", placeholder="YYYY-MM-DD"),
            "date_to": gr.Text(label="Datum bis", placeholder="YYYY-MM-DD"),
            "sender_filter": gr.Text(
                label="Absender filtern", placeholder="E-Mail-Adresse"
            ),
            "subject_filter": gr.Text(
                label="Betreff filtern", placeholder="Suchbegriff"
            ),
            "has_attachments": gr.Checkbox(label="Mit Anhängen"),
            "unreadOnly": gr.Checkbox(label="Nur ungelesene"),
            "apply_filter_btn": gr.Button("Filter anwenden"),
            "clear_filter_btn": gr.Button("Filter zurücksetzen"),
        }


class ActionButtons:
    """Action buttons component"""

    def __init__(self):
        pass

    def create(self) -> Dict[str, gr.Component]:
        """Create action buttons components"""
        return {
            "refresh_btn": gr.Button("Aktualisieren", variant="secondary"),
            "cluster_btn": gr.Button("Clustering starten", variant="primary"),
            "summarize_btn": gr.Button("Zusammenfassung", variant="secondary"),
            "reply_btn": gr.Button("Antworten", variant="secondary"),
            "move_btn": gr.Button("Verschieben", variant="secondary"),
            "delete_btn": gr.Button("Löschen", variant="secondary"),
        }


class TabManager:
    """Tab manager component"""

    def __init__(self):
        pass

    def create(self) -> Dict[str, gr.Component]:
        """Create tab manager components"""
        return {"tabs": gr.Tabs(), "active_tab": gr.Text(visible=False)}

    def create_tab(self, tab_name: str, tab_content: gr.Component) -> gr.Tab:
        """Create a tab"""
        return gr.Tab(tab_name, tab_content)

    def get_active_tab(self) -> str:
        """Get active tab name"""
        # This would need to be implemented with JavaScript
        return "mail_browsing"
