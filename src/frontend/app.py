"""
Gradio frontend application for MailHelper
"""

import logging
import json
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
import tempfile
import os

try:
    import gradio as gr
    import gradio.themes as gt

    GRADIO_AVAILABLE = True
except ImportError:
    gr = None
    gt = None
    GRADIO_AVAILABLE = False

try:
    from openai import OpenAI

    OPENAI_AVAILABLE = True
except ImportError:
    OpenAI = None
    OPENAI_AVAILABLE = False

from ..core.mail_service import MailService, MailServiceConfig, MailServiceStatus
from ..core.exceptions import MailProcessingError, AuthenticationError
from ..clustering.engine import ClusteringEngine, ClusterConfig
from ..llm.client import LLMClient, LLMConfig, ChatMessage
from ..storage.credentials import CredentialManager
from ..core.config import Config, AppConfig as CoreAppConfig, AppConfig, PluginConfig
from ..core.plugin_manager import PluginManager
from ..frontend.plugin_interface import create_plugin_interface
from ..frontend.response_suggestions import ResponseSuggestionEngine, SuggestionConfig
from ..core.logging_config import setup_logging, get_logger, get_log_info
from ..pst.pst_reader import PSTReader
from ..pst.pst_analyzer import PSTAnalyzer

# Setup logging
setup_logging()
logger = get_logger("app")


class MailHelperApp:
    """Main application class for MailHelper frontend"""

    def __init__(self, config: CoreAppConfig = None, interface=None):
        """Initialize the MailHelper application

        Args:
            config: Application configuration. If None, default config is used.
            interface: Custom Gradio interface. If None, default interface is created.
        """
        self.config = config or CoreAppConfig()
        self.interface = interface
        self.gradio = None

        # Initialize components
        self.mail_service = None
        self.credential_manager = None
        self.clustering_engine = None
        self.llm_client = None
        self.response_suggestion_engine = None
        self.plugin_manager = None
        self.selected_mail = None
        self.pst_reader = None
        self.pst_analyzer = None

    def launch(self, **kwargs):
        """Launch the Gradio interface"""
        if self.interface is None:
            raise RuntimeError("Interface not initialized")
        return self.interface.launch(**kwargs)

    def stop(self):
        """Stop the Gradio interface"""
        if self.gradio:
            self.gradio.close()

    def get_interface(self):
        """Get the current interface"""
        return self.interface

    def set_interface(self, interface):
        """Set a new interface"""
        self.interface = interface

    def update_config(self, **kwargs):
        """Update configuration"""
        for key, value in kwargs.items():
            if hasattr(self.config, key):
                setattr(self.config, key, value)

    def get_config(self):
        """Get current configuration"""
        return self.config

    def get_status(self):
        """Get application status"""
        return {
            "initialized": self.interface is not None,
            "launched": self.gradio is not None,
            "config": {
                "theme": getattr(self.config, "theme", "monochrome"),
                "title": getattr(self.config, "title", "MailHelper"),
                "port": getattr(self.config, "port", 7860),
                "share": getattr(self.config, "share", False),
                "height": getattr(self.config, "height", 800),
                "width": getattr(self.config, "width", 1200),
            },
        }

    def _initialize_components(self):
        """Initialize application components"""
        try:
            # Initialize LLM client
            llm_config = LLMConfig(
                provider=self.config.get("llm.provider", "ollama"),
                base_url=self.config.get("llm.base_url", "http://localhost:11434/v1"),
                model=self.config.get("llm.model", "qwen2.5:latest"),
                temperature=self.config.get("llm.temperature", 0.7),
            )
            self.llm_client = LLMClient(llm_config)

            # Initialize response suggestion engine
            suggestion_config = SuggestionConfig()
            self.response_suggestion_engine = ResponseSuggestionEngine(
                suggestion_config
            )

            # Initialize plugin manager
            plugin_config = PluginConfig(
                plugin_dir="plugins",
                enabled_plugins=[],
                disabled_plugins=[],
                auto_load=True,
                plugin_timeout=30,
            )
            self.plugin_manager = PluginManager(plugin_config)

            # Initialize credential manager
            self.credential_manager = CredentialManager(
                storage_path=Path("storage/credentials")
            )

            logger.info("Application components initialized")

        except Exception as e:
            logger.error(f"Failed to initialize components: {str(e)}")
            raise

    def create_interface(self):
        """Create the main Gradio interface"""
        if not GRADIO_AVAILABLE:
            raise RuntimeError(
                "Gradio is not available. Please install gradio to use the frontend."
            )

        try:
            # Initialize components first
            self._initialize_components()

            with gr.Blocks(
                theme=getattr(self.config, "theme", "monochrome"), title="MailHelper"
            ) as interface:
                # Header
                gr.Markdown("# 📧 MailHelper")
                gr.Markdown("Outlook-Postfach-Verwaltung und Automatisierung")

                # Status bar
                with gr.Row():
                    self.status_display = gr.Text(
                        value="Nicht verbunden", label="Status", interactive=False
                    )
                    self.connection_info = gr.Text(
                        value="Keine Verbindung",
                        label="Verbindungsinformationen",
                        interactive=False,
                    )

                # Authentication tab
                with gr.Tab("🔐 Authentifizierung"):
                    self._create_authentication_tab()

                # Mail browsing tab
                with gr.Tab("📂 Mail-Durchsuchen"):
                    self._create_mail_browsing_tab()

                # PST file tab
                with gr.Tab("📁 PST-Datei"):
                    self._create_pst_tab()

                # Clustering tab
                with gr.Tab("🔗 Mail-Clustering"):
                    self._create_clustering_tab()

                # Response generation tab
                with gr.Tab("✉️ Antwortgenerierung"):
                    self._create_response_generation_tab()

                # Plugin management tab
                with gr.Tab("🔌 Plugin-Management"):
                    self._create_plugin_management_tab()

                # Settings tab
                with gr.Tab("⚙️ Einstellungen"):
                    self._create_settings_tab()

                # Footer
                gr.Markdown("---")
                gr.Markdown(
                    "MailHelper - Outlook-Postfach-Verwaltung und Automatisierung"
                )

            return interface

        except Exception as e:
            logger.error(f"Failed to create interface: {str(e)}")
            raise

    def _create_authentication_tab(self):
        """Create authentication tab"""
        with gr.Column():
            gr.Markdown("### Exchange-Server-Verbindung")

            with gr.Row():
                email_input = gr.Text(
                    label="E-Mail-Adresse", placeholder="ihre.email@firma.de"
                )
                password_input = gr.Text(
                    label="Passwort", type="password", placeholder="Ihr Passwort"
                )

            with gr.Row():
                domain_input = gr.Text(label="Domäne (optional)", placeholder="FIRMA")
                autodiscover_checkbox = gr.Checkbox(
                    label="Autodiscover verwenden", value=True
                )

            with gr.Row():
                connect_button = gr.Button("Verbinden", variant="primary")
                disconnect_button = gr.Button("Trennen")

            # Status messages
            auth_status = gr.Text(label="Authentifizierungsstatus", interactive=False)

            # Event handlers
            connect_button.click(
                fn=self._connect_to_exchange,
                inputs=[
                    email_input,
                    password_input,
                    domain_input,
                    autodiscover_checkbox,
                ],
                outputs=[auth_status, self.status_display, self.connection_info],
            )

            disconnect_button.click(
                fn=self._disconnect_from_exchange,
                outputs=[auth_status, self.status_display, self.connection_info],
            )

    def _create_mail_browsing_tab(self):
        """Create mail browsing tab"""
        with gr.Column():
            gr.Markdown("### Mail-Durchsuchen")

            # Mail selection
            with gr.Row():
                folder_select = gr.Dropdown(
                    label="Ordner", choices=["Posteingang"], value="Posteingang"
                )
                refresh_button = gr.Button("Aktualisieren")

            # Mail list
            mail_list = gr.Dataframe(
                headers=["Betreff", "Absender", "Datum", "Gelesen"],
                datatype=["str", "str", "str", "bool"],
                interactive=False,
                label="Mails",
            )

            # Mail details
            with gr.Row():
                mail_subject = gr.Text(label="Betreff", interactive=False)
                mail_sender = gr.Text(label="Absender", interactive=False)
                mail_date = gr.Text(label="Datum", interactive=False)

            mail_body = gr.Textbox(label="Inhalt", lines=10, interactive=False)

            # Mail actions
            with gr.Row():
                move_button = gr.Button("Verschieben")
                delete_button = gr.Button("Löschen")
                reply_button = gr.Button("Antworten")

            # Event handlers
            refresh_button.click(
                fn=self._refresh_mail_list, inputs=[folder_select], outputs=[mail_list]
            )

            mail_list.select(
                fn=self._select_mail,
                inputs=[mail_list],
                outputs=[
                    mail_subject,
                    mail_sender,
                    mail_date,
                    mail_body,
                    self.selected_mail,
                ],
            )

    def _create_clustering_tab(self):
        """Create clustering tab"""
        with gr.Column():
            gr.Markdown("### Mail-Clustering")

            # Clustering configuration
            with gr.Row():
                num_clusters = gr.Slider(
                    label="Anzahl Cluster", minimum=2, maximum=20, value=10, step=1
                )
                min_cluster_size = gr.Slider(
                    label="Minimale Cluster-Größe",
                    minimum=2,
                    maximum=10,
                    value=2,
                    step=1,
                )

            with gr.Row():
                subject_weight = gr.Slider(
                    label="Betreff-Gewichtung",
                    minimum=0.0,
                    maximum=1.0,
                    value=0.3,
                    step=0.1,
                )
                body_weight = gr.Slider(
                    label="Inhalt-Gewichtung",
                    minimum=0.0,
                    maximum=1.0,
                    value=0.7,
                    step=0.1,
                )

            # Clustering actions
            with gr.Row():
                cluster_button = gr.Button("Clustering starten", variant="primary")
                optimize_button = gr.Button("Cluster-Anzahl optimieren")

            # Cluster results
            cluster_list = gr.Dataframe(
                headers=[
                    "Cluster-ID",
                    "Anzahl Mails",
                    "Schlüsselwörter",
                    "Ähnlichkeit",
                ],
                datatype=["str", "int", "str", "float"],
                interactive=False,
                label="Cluster",
            )

            # Cluster details
            cluster_details = gr.Textbox(
                label="Cluster-Details", lines=5, interactive=False
            )

            # Event handlers
            cluster_button.click(
                fn=self._perform_clustering,
                inputs=[num_clusters, min_cluster_size, subject_weight, body_weight],
                outputs=[cluster_list, cluster_details],
            )

            optimize_button.click(
                fn=self._optimize_cluster_count, outputs=[num_clusters]
            )

    def _create_response_generation_tab(self):
        """Create response generation tab with enhanced features"""
        with gr.Column():
            gr.Markdown("### Intelligente Antwortgenerierung")

            # Mail context
            with gr.Row():
                context_input = gr.Textbox(
                    label="Mail-Kontext",
                    lines=8,
                    placeholder="Hier den Mail-Inhalt einfügen oder eine Mail auswählen...",
                )
                tone_select = gr.Dropdown(
                    label="Ton",
                    choices=[
                        "professionell",
                        "freundlich",
                        "formell",
                        "locker",
                        "mitfühlend",
                    ],
                    value="professionell",
                )

            # Additional context
            with gr.Row():
                urgency_select = gr.Dropdown(
                    label="Dringlichkeit",
                    choices=["niedrig", "mittel", "hoch"],
                    value="mittel",
                )
                category_select = gr.Dropdown(
                    label="Kategorie",
                    choices=[
                        "allgemein",
                        "termin",
                        "angebot",
                        "rechnung",
                        "frage",
                        "beschwerde",
                    ],
                    value="allgemein",
                )

            # Response generation
            with gr.Row():
                generate_button = gr.Button(
                    "Antwortvorschläge generieren", variant="primary"
                )
                analyze_button = gr.Button("Mail analysieren")

            # Response suggestions
            with gr.Row():
                with gr.Column():
                    rejection_text = gr.Textbox(
                        label="Ablehnungsvorschlag", lines=8, interactive=True
                    )
                    rejection_confidence = gr.Textbox(
                        label="Konfidenz", interactive=False
                    )
                with gr.Column():
                    acceptance_text = gr.Textbox(
                        label="Zustimmungsvorschlag", lines=8, interactive=True
                    )
                    acceptance_confidence = gr.Textbox(
                        label="Konfidenz", interactive=False
                    )

            # Additional suggestions
            with gr.Row():
                custom_text = gr.Textbox(
                    label="Benutzerdefinierter Vorschlag", lines=5, interactive=True
                )
                neutral_text = gr.Textbox(
                    label="Neutraler Vorschlag", lines=5, interactive=True
                )

            # Generated response
            generated_response = gr.Textbox(
                label="Generierte Antwort", lines=12, interactive=True
            )

            # Action buttons
            with gr.Row():
                copy_response = gr.Button("Antwort kopieren")
                send_response = gr.Button("Antwort senden")
                save_template = gr.Button("Als Template speichern")

            # Event handlers
            generate_button.click(
                fn=self._generate_response_suggestions,
                inputs=[context_input, tone_select],
                outputs=[rejection_text, acceptance_text],
            )

            analyze_button.click(
                fn=self._analyze_mail_content,
                inputs=[context_input],
                outputs=[tone_select, urgency_select, category_select],
            )

            copy_response.click(
                fn=self._copy_response, inputs=[generated_response], outputs=[]
            )

    def _create_plugin_management_tab(self):
        """Create plugin management tab"""
        # Create plugin interface
        plugin_interface = create_plugin_interface(self.plugin_manager)
        return plugin_interface

    def get_interface_info(self):
        """Get interface information"""
        return {
            "interface": self.interface,
            "gradio": self.gradio,
            "components": {
                "mail_service": self.mail_service is not None,
                "credential_manager": self.credential_manager is not None,
                "clustering_engine": self.clustering_engine is not None,
                "llm_client": self.llm_client is not None,
                "response_suggestion_engine": self.response_suggestion_engine
                is not None,
                "plugin_manager": self.plugin_manager is not None,
                "pst_reader": self.pst_reader is not None,
                "pst_analyzer": self.pst_analyzer is not None,
            },
        }

    def get_app_info(self):
        """Get application information"""
        return {
            "name": "MailHelper",
            "version": "0.1.0",
            "status": self.get_status(),
            "interface": self.get_interface_info(),
            "config": self.get_config(),
        }

    def set_theme(self, theme: str):
        """Set the application theme"""
        if hasattr(self.config, "theme"):
            self.config.theme = theme
            return True
        return False

    def set_title(self, title: str):
        """Set the application title"""
        if hasattr(self.config, "title"):
            self.config.title = title
            return True
        return False

    def set_port(self, port: int):
        """Set the application port"""
        if hasattr(self.config, "port"):
            self.config.port = port
            return True
        return False

    def set_share(self, share: bool):
        """Set whether to share the application"""
        if hasattr(self.config, "share"):
            self.config.share = share
            return True
        return False

    def set_dimensions(self, height: int, width: int):
        """Set the application dimensions"""
        if hasattr(self.config, "height") and hasattr(self.config, "width"):
            self.config.height = height
            self.config.width = width
            return True
        return False

    def validate_config(self):
        """Validate the application configuration"""
        try:
            required_attrs = ["theme", "title", "port", "share", "height", "width"]
            for attr in required_attrs:
                if not hasattr(self.config, attr):
                    return False
            return True
        except Exception:
            return False

    def export_config(self):
        """Export configuration to dictionary"""
        return {
            "theme": getattr(self.config, "theme", "monochrome"),
            "title": getattr(self.config, "title", "MailHelper"),
            "port": getattr(self.config, "port", 7860),
            "share": getattr(self.config, "share", False),
            "height": getattr(self.config, "height", 800),
            "width": getattr(self.config, "width", 1200),
        }

    def import_config(self, config_dict: Dict[str, Any]):
        """Import configuration from dictionary"""
        for key, value in config_dict.items():
            if hasattr(self.config, key):
                setattr(self.config, key, value)
        return self.validate_config()

    def reset_config(self):
        """Reset configuration to defaults"""
        self.config = CoreAppConfig()
        return True

    def _create_settings_tab(self):
        """Create settings tab"""
        with gr.Column():
            gr.Markdown("### Einstellungen")

            # LLM settings
            with gr.Accordion("LLM-Einstellungen", open=True):
                with gr.Row():
                    provider_select = gr.Dropdown(
                        label="Provider", choices=["ollama", "openai"], value="ollama"
                    )
                    model_input = gr.Text(label="Modell", value="qwen2.5:latest")

                with gr.Row():
                    base_url_input = gr.Text(
                        label="Base URL", value="http://localhost:11434/v1"
                    )
                    temperature_slider = gr.Slider(
                        label="Temperature",
                        minimum=0.0,
                        maximum=2.0,
                        value=0.7,
                        step=0.1,
                    )

                llm_test_button = gr.Button("LLM-Verbindung testen")
                llm_status = gr.Text(label="LLM-Status", interactive=False)

            # Storage settings
            with gr.Accordion("Speichereinstellungen"):
                storage_path = gr.Text(
                    label="Speicherpfad", value="%USERPROFILE%\\MailHelper\\storage"
                )
                clear_cache_button = gr.Button("Cache leeren")
                cache_info = gr.Text(label="Cache-Informationen", interactive=False)

            # Event handlers
            llm_test_button.click(fn=self._test_llm_connection, outputs=[llm_status])

            clear_cache_button.click(fn=self._clear_cache, outputs=[cache_info])

    # Event handlers
    def _connect_to_exchange(
        self, email: str, password: str, domain: str, autodiscover: bool
    ):
        """Connect to Exchange server"""
        try:
            if not email or not password:
                return "Bitte E-Mail und Passwort angeben", "Fehler", "Fehler"

            # Create mail service config
            mail_config = MailServiceConfig(
                email=email,
                password=password,
                domain=domain if domain else None,
                autodiscover=autodiscover,
            )

            # Create mail service
            self.mail_service = MailService(mail_config, self.credential_manager)

            # Connect
            self.mail_service.connect()

            # Update status
            status = self.mail_service.get_status()
            connection_info = self.mail_service.get_connection_info()

            return f"Verbunden als {email}", status.value, str(connection_info)

        except AuthenticationError as e:
            return f"Authentifizierungsfehler: {str(e)}", "Fehler", "Fehler"
        except Exception as e:
            return f"Verbindungsfehler: {str(e)}", "Fehler", "Fehler"

    def _disconnect_from_exchange(self):
        """Disconnect from Exchange server"""
        try:
            if self.mail_service:
                self.mail_service.disconnect()
                self.mail_service = None

            return "Getrennt", "Getrennt", "Keine Verbindung"

        except Exception as e:
            return f"Trennungsfehler: {str(e)}", "Fehler", "Fehler"

    def _refresh_mail_list(self, folder: str):
        """Refresh mail list"""
        try:
            if not self.mail_service:
                return []

            # Get mails from folder
            folders = self.mail_service.get_folders()
            target_folder = next((f for f in folders if f.name == folder), None)

            if not target_folder:
                return []

            mails = self.mail_service.get_mails(target_folder)

            # Format for display
            mail_data = []
            for mail in mails.mails[:50]:  # Limit to first 50 mails
                mail_data.append(
                    [
                        mail.subject,
                        mail.sender.email,
                        mail.datetime_received.strftime("%Y-%m-%d %H:%M"),
                        mail.status.value == "unread",
                    ]
                )

            return mail_data

        except Exception as e:
            logger.error(f"Failed to refresh mail list: {str(e)}")
            return []

    def _select_mail(self, mail_data: List[List[str]], selection: Dict):
        """Select mail and display details"""
        try:
            if not mail_data or not selection:
                return "", "", "", "", None

            # Get selected mail (simplified for demo)
            row = selection.get("row", 0)
            if row >= len(mail_data):
                return "", "", "", "", None

            selected_row = mail_data[row]

            # In a real implementation, you would fetch the actual mail details
            return (
                selected_row[0],  # subject
                selected_row[1],  # sender
                selected_row[2],  # date
                "Mail-Inhalt würde hier angezeigt werden...",  # body
                {
                    "subject": selected_row[0],
                    "sender": selected_row[1],
                },  # selected_mail
            )

        except Exception as e:
            logger.error(f"Failed to select mail: {str(e)}")
            return "", "", "", "", None

    def _perform_clustering(
        self,
        num_clusters: int,
        min_cluster_size: int,
        subject_weight: float,
        body_weight: float,
    ):
        """Perform mail clustering"""
        try:
            if not self.mail_service:
                return [], "Keine Verbindung zum Exchange-Server"

            # Get recent mails for clustering
            mails = self.mail_service.get_recent_mails(days=7, limit=100)

            if not mails:
                return [], "Keine Mails zum Clustering gefunden"

            # Create clustering config
            cluster_config = ClusterConfig(
                num_clusters=num_clusters,
                min_cluster_size=min_cluster_size,
                subject_weight=subject_weight,
                body_weight=body_weight,
            )

            # Create clustering engine
            self.clustering_engine = ClusteringEngine(cluster_config)

            # Perform clustering
            self.clusters = self.clustering_engine.cluster_mails(mails)

            # Format cluster data for display
            cluster_data = []
            for cluster_id, cluster in self.clusters.items():
                cluster_data.append(
                    [
                        cluster_id,
                        cluster.size,
                        ", ".join(cluster.keywords[:5]),
                        f"{cluster.avg_similarity:.2f}",
                    ]
                )

            # Get cluster statistics
            stats = self.clustering_engine.get_cluster_statistics()
            stats_text = f"Anzahl Cluster: {stats.get('total_clusters', 0)}\n"
            stats_text += f"Anzahl Mails: {stats.get('total_mails', 0)}\n"
            stats_text += f"Durchschnittliche Cluster-Größe: {stats.get('avg_cluster_size', 0):.1f}"

            return cluster_data, stats_text

        except Exception as e:
            logger.error(f"Failed to perform clustering: {str(e)}")
            return [], f"Clustering fehlgeschlagen: {str(e)}"

    def _optimize_cluster_count(self):
        """Optimize cluster count"""
        try:
            if not self.mail_service or not self.clustering_engine:
                return 10

            # Get recent mails
            mails = self.mail_service.get_recent_mails(days=7, limit=100)

            if not mails:
                return 10

            # Optimize cluster count
            optimal_count = self.clustering_engine.optimize_cluster_count(mails)

            return optimal_count

        except Exception as e:
            logger.error(f"Failed to optimize cluster count: {str(e)}")
            return 10

    def _generate_response_suggestions(self, context: str, tone: str):
        """Generate enhanced response suggestions"""
        try:
            if not self.llm_client:
                return "LLM-Client nicht verfügbar", "LLM-Client nicht verfügbar"

            # Use enhanced response suggestion engine
            suggestions = self.response_suggestion_engine.generate_suggestions(
                context=context, tone=tone, urgency="mittel", category="allgemein"
            )

            return (suggestions.get("rejection", ""), suggestions.get("acceptance", ""))

        except Exception as e:
            logger.error(f"Failed to generate response suggestions: {str(e)}")
            return f"Fehler: {str(e)}", f"Fehler: {str(e)}"

    def _analyze_mail_content(self, context: str):
        """Analyze mail content and extract metadata"""
        try:
            if not self.response_suggestion_engine:
                return "professionell", "mittel", "allgemein"

            # Analyze mail content
            analysis = self.response_suggestion_engine.analyze_mail(context)

            return (
                analysis.get("tone", "professionell"),
                analysis.get("urgency", "mittel"),
                analysis.get("category", "allgemein"),
            )

        except Exception as e:
            logger.error(f"Failed to analyze mail content: {str(e)}")
            return "professionell", "mittel", "allgemein"

    def _copy_response(self, response: str):
        """Copy response to clipboard"""
        try:
            # In a real implementation, you would use pyperclip or similar
            print(f"Response copied to clipboard: {response}")
            return

        except Exception as e:
            logger.error(f"Failed to copy response: {str(e)}")

    def _test_llm_connection(self):
        """Test LLM connection"""
        try:
            if not self.llm_client:
                return "LLM-Client nicht verfügbar"

            # Test connection
            if self.llm_client.test_model():
                return "LLM-Verbindung erfolgreich"
            else:
                return "LLM-Verbindung fehlgeschlagen"

        except Exception as e:
            logger.error(f"Failed to test LLM connection: {str(e)}")
            return f"Test fehlgeschlagen: {str(e)}"

    def _clear_cache(self):
        """Clear cache"""
        try:
            if self.mail_service:
                self.mail_service.clear_cache()
                return "Cache geleert"
            else:
                return "Kein Mail-Service verfügbar"

        except Exception as e:
            logger.error(f"Failed to clear cache: {str(e)}")
            return f"Fehler beim Leeren des Cache: {str(e)}"

    def _create_pst_tab(self):
        """Create PST file management tab"""
        with gr.Column():
            gr.Markdown("### PST-Datei-Verarbeitung")

            # PST file upload
            with gr.Row():
                pst_file_upload = gr.File(
                    label="PST-Datei hochladen", file_types=[".pst"], file_count=1
                )
                load_pst_button = gr.Button("PST-Datei laden", variant="primary")

            # PST file info
            pst_info = gr.Textbox(label="PST-Informationen", lines=3, interactive=False)

            # PST file actions
            with gr.Row():
                analyze_pst_button = gr.Button("PST analysieren")
                search_pst_button = gr.Button("In PST suchen")

            # PST search
            with gr.Row():
                pst_search_input = gr.Textbox(
                    label="Suchbegriff", placeholder="Suchbegriff eingeben..."
                )
                pst_search_button = gr.Button("Suchen")

            # PST results
            pst_results = gr.Dataframe(
                headers=["Betreff", "Absender", "Datum", "Ordner"],
                datatype=["str", "str", "str", "str"],
                interactive=False,
                label="Suchergebnisse",
            )

            # PST analysis results
            pst_analysis = gr.Textbox(
                label="Analyse-Ergebnisse", lines=10, interactive=False
            )

            # Event handlers
            load_pst_button.click(
                fn=self._load_pst_file, inputs=[pst_file_upload], outputs=[pst_info]
            )

            analyze_pst_button.click(
                fn=self._analyze_pst_file, inputs=[], outputs=[pst_analysis]
            )

            search_pst_button.click(
                fn=self._search_pst_file,
                inputs=[pst_search_input],
                outputs=[pst_results],
            )

            pst_search_button.click(
                fn=self._search_pst_file,
                inputs=[pst_search_input],
                outputs=[pst_results],
            )

    def _load_pst_file(self, pst_file):
        """Load PST file"""
        try:
            if not pst_file:
                return "Bitte wählen Sie eine PST-Datei aus"

            # Initialize PST reader
            self.pst_reader = PSTReader(pst_file.name)
            self.pst_reader.open()

            # Get PST statistics
            stats = self.pst_reader.get_folder_statistics()

            info_text = f"PST-Datei geladen: {stats['pst_file_path']}\n"
            info_text += (
                f"Dateigröße: {stats['pst_file_size'] / (1024 * 1024):.2f} MB\n"
            )
            info_text += f"Anzahl Mails: {stats['total_emails']}\n"
            info_text += f"Gesamtgröße: {stats['total_size'] / (1024 * 1024):.2f} MB"

            return info_text

        except Exception as e:
            logger.error(f"Failed to load PST file: {str(e)}")
            return f"Fehler beim Laden der PST-Datei: {str(e)}"

    def _analyze_pst_file(self):
        """Analyze PST file"""
        try:
            if not self.pst_reader:
                return "Bitte laden Sie zuerst eine PST-Datei"

            # Initialize PST analyzer
            self.pst_analyzer = PSTAnalyzer(self.pst_reader)

            # Load emails
            self.pst_analyzer.load_emails()

            # Get statistics
            stats = self.pst_analyzer.get_email_statistics()

            # Get sentiment analysis
            sentiment = self.pst_analyzer.get_sentiment_analysis()

            # Get email patterns
            patterns = self.pst_analyzer.get_email_patterns()

            analysis_text = f"### PST-Analyse\n\n"
            analysis_text += f"**Statistik:**\n"
            analysis_text += f"- Gesamtzahl der Mails: {stats['total_emails']}\n"
            analysis_text += (
                f"- Gesamtgröße: {stats['total_size'] / (1024 * 1024):.2f} MB\n"
            )
            analysis_text += (
                f"- Einzigartige Absender: {stats['senders']['unique_senders']}\n"
            )
            analysis_text += f"- Einzigartige Empfänger: {stats['recipients']['unique_recipients']}\n\n"

            analysis_text += f"**Sentiment-Analyse:**\n"
            analysis_text += f"- Positiv: {sentiment['percentages']['positive']:.1f}%\n"
            analysis_text += f"- Negativ: {sentiment['percentages']['negative']:.1f}%\n"
            analysis_text += (
                f"- Neutral: {sentiment['percentages']['neutral']:.1f}%\n\n"
            )

            analysis_text += f"**E-Mail-Muster:**\n"
            analysis_text += f"- Durchschnittliche Länge: {patterns['length_patterns']['average_body_length']:.0f} Zeichen\n"
            analysis_text += f"- Mails mit Anhängen: {patterns['attachment_patterns']['emails_with_attachments']}\n"
            analysis_text += f"- Anhänge pro Mail: {patterns['attachment_patterns']['attachments_per_email']:.1f}\n\n"

            # Top senders
            analysis_text += f"**Top Absender:**\n"
            for sender_info in stats["senders"]["top_senders"][:5]:
                analysis_text += f"- {sender_info['sender']}: {sender_info['count']} Mails ({sender_info['percentage']:.1f}%)\n"

            return analysis_text

        except Exception as e:
            logger.error(f"Failed to analyze PST file: {str(e)}")
            return f"Fehler bei der PST-Analyse: {str(e)}"

    def _search_pst_file(self, query):
        """Search in PST file"""
        try:
            if not self.pst_reader:
                return []

            if not query:
                return []

            # Search emails
            results = list(self.pst_reader.search_emails(query, limit=50))

            # Format results for display
            result_data = []
            for email in results:
                result_data.append(
                    [
                        email.subject,
                        email.sender,
                        email.date.strftime("%Y-%m-%d %H:%M"),
                        email.folder_path,
                    ]
                )

            return result_data

        except Exception as e:
            logger.error(f"Failed to search PST file: {str(e)}")
            return []


def main():
    """Main function to run the application"""
    try:
        # Log startup information
        logger.info("Starting MailHelper application")
        logger.info(f"Log configuration: {get_log_info()}")

        # Create app instance
        app = MailHelperApp()

        # Create interface
        interface = app.create_interface()

        # Launch interface
        logger.info("Launching Gradio interface")
        interface.launch(
            server_name="0.0.0.0", server_port=7860, share=False, show_api=False
        )

    except Exception as e:
        logger.error(f"Failed to launch application: {str(e)}")
        raise


if __name__ == "__main__":
    main()
