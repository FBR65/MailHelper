"""
Mail summarization and download functionality for MailHelper
"""

import logging
import json
import csv
import tempfile
import os
from pathlib import Path
from typing import Dict, List, Any, Optional, Union
from datetime import datetime
from dataclasses import dataclass, asdict
import zipfile

import gradio as gr
from ..llm.client import LLMClient
from ..clustering.engine import Cluster
from ..core.exceptions import MailProcessingError

logger = logging.getLogger(__name__)


@dataclass
class ExportFormat:
    """Export format configuration"""

    name: str
    extension: str
    mime_type: str
    description: str


@dataclass
class MailSummary:
    """Mail summary data"""

    subject: str
    sender: str
    date: str
    summary: str
    keywords: List[str]
    sentiment: Dict[str, float]
    category: str
    priority: str
    action_items: List[Dict[str, Any]]
    estimated_response_time: str


class MailSummarizer:
    """Handles mail summarization"""

    def __init__(self, llm_client: Optional[LLMClient] = None):
        self.llm_client = llm_client

    def create_summarization_view(self) -> Dict[str, gr.Component]:
        """Create summarization view components"""
        return {
            "mail_content": gr.Textbox(
                label="Mail-Inhalt",
                lines=10,
                placeholder="Hier den Mail-Inhalt einfügen...",
            ),
            "summary_length": gr.Slider(
                label="Zusammenfassungslänge",
                minimum=100,
                maximum=1000,
                value=300,
                step=50,
            ),
            "include_keywords": gr.Checkbox(
                label="Schlüsselwörter extrahieren", value=True
            ),
            "include_sentiment": gr.Checkbox(label="Stimmungsanalyse", value=True),
            "include_category": gr.Checkbox(label="Klassifizierung", value=True),
            "generate_summary_btn": gr.Button(
                "Zusammenfassung generieren", variant="primary"
            ),
            "summary_result": gr.HTML(),
            "export_summary_btn": gr.Button("Zusammenfassung exportieren"),
        }

    def generate_summary(
        self,
        mail_content: str,
        summary_length: int,
        include_keywords: bool,
        include_sentiment: bool,
        include_category: bool,
    ) -> Dict[str, Any]:
        """Generate mail summary"""
        if not mail_content:
            return {
                "summary_result": "<div style='color: red;'>Kein Mail-Inhalt angegeben</div>",
                "summary_data": None,
            }

        try:
            summary_data = {
                "subject": "",
                "sender": "",
                "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "summary": "",
                "keywords": [],
                "sentiment": {},
                "category": "",
                "priority": "",
                "action_items": [],
                "estimated_response_time": "",
            }

            # Generate summary
            if self.llm_client:
                summary_data["summary"] = self.llm_client.generate_summary(
                    mail_content, max_length=summary_length
                )
            else:
                summary_data["summary"] = (
                    mail_content[:summary_length] + "..."
                    if len(mail_content) > summary_length
                    else mail_content
                )

            # Extract keywords
            if include_keywords and self.llm_client:
                summary_data["keywords"] = self.llm_client.extract_keywords(
                    mail_content, top_k=10
                )

            # Analyze sentiment
            if include_sentiment and self.llm_client:
                summary_data["sentiment"] = self.llm_client.analyze_sentiment(
                    mail_content
                )

            # Classify email
            if include_category and self.llm_client:
                # Extract subject from content if not available
                subject = self._extract_subject(mail_content)
                summary_data["category"] = self.llm_client.classify_email(
                    subject, mail_content
                )

            # Create summary display
            summary_html = self._create_summary_html(summary_data)

            return {"summary_result": summary_html, "summary_data": summary_data}

        except Exception as e:
            logger.error(f"Failed to generate summary: {str(e)}")
            return {
                "summary_result": f"<div style='color: red;'>Fehler bei der Zusammenfassung: {str(e)}</div>",
                "summary_data": None,
            }

    def _extract_subject(self, content: str) -> str:
        """Extract subject from mail content"""
        lines = content.split("\n")
        for line in lines:
            if line.strip().lower().startswith("subject:"):
                return line.replace("Subject:", "").strip()
        return "Unbekannter Betreff"

    def _create_summary_html(self, summary_data: Dict[str, Any]) -> str:
        """Create HTML display for summary"""
        # Create sentiment color
        sentiment = summary_data.get("sentiment", {})
        if sentiment:
            max_sentiment = max(sentiment.values())
            if max_sentiment == sentiment.get("positiv", 0):
                sentiment_color = "#4CAF50"  # Green
            elif max_sentiment == sentiment.get("negativ", 0):
                sentiment_color = "#F44336"  # Red
            else:
                sentiment_color = "#2196F3"  # Blue
        else:
            sentiment_color = "#666"

        # Create keywords display
        keywords = summary_data.get("keywords", [])
        keyword_pills = []
        for i, keyword in enumerate(keywords[:10]):
            color = f"hsl({i * 36}, 70%, 60%)"
            keyword_pills.append(
                f'<span style="background-color: {color}; color: white; padding: 3px 8px; border-radius: 12px; margin: 2px; display: inline-block; font-size: 11px;">{keyword}</span>'
            )

        return f"""
        <div style="border: 1px solid #ddd; border-radius: 8px; padding: 20px; margin-top: 20px; background: #f9f9f9;">
            <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; margin-bottom: 20px;">
                <div>
                    <strong>Betreff:</strong> {summary_data.get("subject", "Unbekannt")}
                </div>
                <div>
                    <strong>Absender:</strong> {summary_data.get("sender", "Unbekannt")}
                </div>
                <div>
                    <strong>Datum:</strong> {summary_data.get("date", "Unbekannt")}
                </div>
                <div>
                    <strong>Kategorie:</strong> {
            summary_data.get("category", "Unbekannt")
        }
                </div>
                <div>
                    <strong>Priorität:</strong> {summary_data.get("priority", "Mittel")}
                </div>
                <div>
                    <strong>Antwortzeit:</strong> {
            summary_data.get("estimated_response_time", "Unbekannt")
        }
                </div>
            </div>
            
            {
            f'''
            <div style="margin-bottom: 15px;">
                <strong>Stimmungsanalyse:</strong>
                <div style="display: flex; align-items: center; margin-top: 5px;">
                    <div style="width: 20px; height: 20px; background-color: {sentiment_color}; border-radius: 50%; margin-right: 10px;"></div>
                    <span>Positiv: {sentiment.get("positiv", 0):.1%} | Negativ: {sentiment.get("negativ", 0):.1%} | Neutral: {sentiment.get("neutral", 0):.1%}</span>
                </div>
            </div>
            '''
            if sentiment
            else ""
        }
            
            {
            f'''
            <div style="margin-bottom: 15px;">
                <strong>Schlüsselwörter:</strong>
                <div style="margin-top: 5px;">
                    {" ".join(keyword_pills)}
                </div>
            </div>
            '''
            if keywords
            else ""
        }
            
            <div>
                <strong>Zusammenfassung:</strong>
                <div style="margin-top: 10px; padding: 15px; background: white; border-radius: 6px; border-left: 4px solid #2196F3;">
                    {summary_data.get("summary", "Keine Zusammenfassung verfügbar")}
                </div>
            </div>
            
            {
            f'''
            <div style="margin-top: 15px;">
                <strong>Handlungsaufträge:</strong>
                <div style="margin-top: 5px;">
                    {self._format_action_items(summary_data.get("action_items", []))}
                </div>
            </div>
            '''
            if summary_data.get("action_items")
            else ""
        }
        </div>
        """

    def _format_action_items(self, action_items: List[Dict[str, Any]]) -> str:
        """Format action items for display"""
        if not action_items:
            return "Keine Handlungsaufträge"

        html = "<ul>"
        for item in action_items:
            html += f"""
            <li style="margin-bottom: 8px; padding: 8px; background: #f0f0f0; border-radius: 4px;">
                <strong>{item.get("task", "Unbekannte Aufgabe")}</strong>
                {f"<br><small>Frist: {item.get('deadline', 'Unbekannt')}</small>" if item.get("deadline") else ""}
                {f"<br><small>Verantwortlich: {item.get('responsible', 'Unbekannt')}</small>" if item.get("responsible") else ""}
                {f"<br><small>Priorität: {item.get('priority', 'Mittel')}</small>" if item.get("priority") else ""}
            </li>
            """
        html += "</ul>"
        return html


class MailExporter:
    """Handles mail export functionality"""

    def __init__(self):
        self.export_formats = {
            "json": ExportFormat(
                "JSON", ".json", "application/json", "JavaScript Object Notation"
            ),
            "csv": ExportFormat("CSV", ".csv", "text/csv", "Comma-Separated Values"),
            "txt": ExportFormat("Text", ".txt", "text/plain", "Plain Text"),
            "html": ExportFormat(
                "HTML", ".html", "text/html", "HyperText Markup Language"
            ),
            "md": ExportFormat("Markdown", ".md", "text/markdown", "Markdown Format"),
        }

    def create_export_view(self) -> Dict[str, gr.Component]:
        """Create export view components"""
        return {
            "export_format": gr.Dropdown(
                label="Exportformat",
                choices=list(self.export_formats.keys()),
                value="json",
            ),
            "export_filename": gr.Text(label="Dateiname", value="mail_export"),
            "include_metadata": gr.Checkbox(label="Metadaten einschließen", value=True),
            "include_attachments": gr.Checkbox(
                label="Anhänge-Informationen", value=True
            ),
            "export_single_btn": gr.Button("Einzelne Mail exportieren"),
            "export_multiple_btn": gr.Button("Mehrere Mails exportieren"),
            "export_cluster_btn": gr.Button("Cluster exportieren"),
            "export_result": gr.HTML(),
        }

    def export_single_mail(
        self,
        mail: Dict[str, Any],
        export_format: str,
        filename: str,
        include_metadata: bool,
        include_attachments: bool,
    ) -> str:
        """Export single mail"""
        try:
            if not mail:
                return "<div style='color: red;'>Keine Mail zum Export ausgewählt</div>"

            # Prepare export data
            export_data = self._prepare_export_data(
                mail, include_metadata, include_attachments
            )

            # Export based on format
            if export_format == "json":
                content = json.dumps(export_data, indent=2, ensure_ascii=False)
                mime_type = "application/json"
            elif export_format == "csv":
                content = self._export_to_csv([export_data])
                mime_type = "text/csv"
            elif export_format == "txt":
                content = self._export_to_text(export_data)
                mime_type = "text/plain"
            elif export_format == "html":
                content = self._export_to_html(export_data)
                mime_type = "text/html"
            elif export_format == "md":
                content = self._export_to_markdown(export_data)
                mime_type = "text/markdown"
            else:
                return "<div style='color: red;'>Nicht unterstütztes Exportformat</div>"

            # Create download link
            download_link = self._create_download_link(
                content, filename, export_format, mime_type
            )

            return f"""
            <div style="color: green; margin: 10px 0;">
                Export erfolgreich! {export_data.get("subject", "Mail")} wurde exportiert.
            </div>
            {download_link}
            """

        except Exception as e:
            logger.error(f"Failed to export mail: {str(e)}")
            return f"<div style='color: red;'>Export fehlgeschlagen: {str(e)}</div>"

    def export_multiple_mails(
        self,
        mails: List[Dict[str, Any]],
        export_format: str,
        filename: str,
        include_metadata: bool,
        include_attachments: bool,
    ) -> str:
        """Export multiple mails"""
        try:
            if not mails:
                return (
                    "<div style='color: red;'>Keine Mails zum Export ausgewählt</div>"
                )

            # Prepare export data
            export_data = []
            for mail in mails:
                export_data.append(
                    self._prepare_export_data(
                        mail, include_metadata, include_attachments
                    )
                )

            # Export based on format
            if export_format == "json":
                content = json.dumps(export_data, indent=2, ensure_ascii=False)
                mime_type = "application/json"
            elif export_format == "csv":
                content = self._export_to_csv(export_data)
                mime_type = "text/csv"
            elif export_format == "txt":
                content = self._export_to_text_multiple(export_data)
                mime_type = "text/plain"
            elif export_format == "html":
                content = self._export_to_html_multiple(export_data)
                mime_type = "text/html"
            elif export_format == "md":
                content = self._export_to_markdown_multiple(export_data)
                mime_type = "text/markdown"
            else:
                return "<div style='color: red;'>Nicht unterstütztes Exportformat</div>"

            # Create download link
            download_link = self._create_download_link(
                content, filename, export_format, mime_type
            )

            return f"""
            <div style="color: green; margin: 10px 0;">
                Export erfolgreich! {len(mails)} Mails wurden exportiert.
            </div>
            {download_link}
            """

        except Exception as e:
            logger.error(f"Failed to export mails: {str(e)}")
            return f"<div style='color: red;'>Export fehlgeschlagen: {str(e)}</div>"

    def export_cluster(
        self,
        cluster: Dict[str, Any],
        export_format: str,
        filename: str,
        include_metadata: bool,
        include_attachments: bool,
    ) -> str:
        """Export cluster"""
        try:
            if not cluster:
                return (
                    "<div style='color: red;'>Kein Cluster zum Export ausgewählt</div>"
                )

            # Prepare cluster data
            cluster_data = {
                "cluster_info": {
                    "cluster_id": cluster.get("cluster_id", ""),
                    "size": cluster.get("size", 0),
                    "avg_similarity": cluster.get("avg_similarity", 0.0),
                    "keywords": cluster.get("keywords", []),
                    "created_at": cluster.get("created_at", ""),
                },
                "mails": [],
            }

            # Add mails to cluster data
            for mail in cluster.get("mails", []):
                cluster_data["mails"].append(
                    self._prepare_export_data(
                        mail, include_metadata, include_attachments
                    )
                )

            # Export based on format
            if export_format == "json":
                content = json.dumps(cluster_data, indent=2, ensure_ascii=False)
                mime_type = "application/json"
            elif export_format == "csv":
                content = self._export_to_csv(cluster_data["mails"])
                mime_type = "text/csv"
            elif export_format == "txt":
                content = self._export_cluster_to_text(cluster_data)
                mime_type = "text/plain"
            elif export_format == "html":
                content = self._export_cluster_to_html(cluster_data)
                mime_type = "text/html"
            elif export_format == "md":
                content = self._export_cluster_to_markdown(cluster_data)
                mime_type = "text/markdown"
            else:
                return "<div style='color: red;'>Nicht unterstütztes Exportformat</div>"

            # Create download link
            download_link = self._create_download_link(
                content, filename, export_format, mime_type
            )

            return f"""
            <div style="color: green; margin: 10px 0;">
                Export erfolgreich! Cluster {cluster.get("cluster_id", "")} mit {len(cluster_data["mails"])} Mails wurde exportiert.
            </div>
            {download_link}
            """

        except Exception as e:
            logger.error(f"Failed to export cluster: {str(e)}")
            return f"<div style='color: red;'>Export fehlgeschlagen: {str(e)}</div>"

    def _prepare_export_data(
        self, mail: Dict[str, Any], include_metadata: bool, include_attachments: bool
    ) -> Dict[str, Any]:
        """Prepare mail data for export"""
        export_data = {
            "subject": mail.get("subject", ""),
            "body": mail.get("body", ""),
            "sender": mail.get("sender", {}).get("email", "")
            if mail.get("sender")
            else "",
            "date": mail.get("datetime_received", ""),
            "summary": mail.get("summary", ""),
            "keywords": mail.get("keywords", []),
            "sentiment": mail.get("sentiment", {}),
            "category": mail.get("category", ""),
            "priority": mail.get("priority", ""),
            "action_items": mail.get("action_items", []),
            "estimated_response_time": mail.get("estimated_response_time", ""),
        }

        if include_metadata:
            export_data.update(
                {
                    "message_id": mail.get("message_id", ""),
                    "conversation_id": mail.get("conversation_id", ""),
                    "folder": mail.get("folder", ""),
                    "status": mail.get("status", ""),
                    "importance": mail.get("importance", ""),
                    "sensitivity": mail.get("sensitivity", ""),
                }
            )

        if include_attachments:
            export_data["attachments"] = mail.get("attachments", [])

        return export_data

    def _export_to_csv(self, data: List[Dict[str, Any]]) -> str:
        """Export data to CSV"""
        if not data:
            return ""

        # Get all possible headers
        headers = set()
        for item in data:
            headers.update(item.keys())

        # Convert to list and sort
        headers = sorted(list(headers))

        # Create CSV content
        import io

        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=headers)

        # Write header
        writer.writeheader()

        # Write data
        for item in data:
            # Flatten nested dictionaries
            flattened_item = {}
            for key, value in item.items():
                if isinstance(value, dict):
                    flattened_item.update({f"{key}.{k}": v for k, v in value.items()})
                elif isinstance(value, list):
                    flattened_item[key] = "; ".join(str(v) for v in value)
                else:
                    flattened_item[key] = value

            writer.writerow(flattened_item)

        return output.getvalue()

    def _export_to_text(self, data: Dict[str, Any]) -> str:
        """Export data to text"""
        text = f"Betreff: {data.get('subject', '')}\n"
        text += f"Absender: {data.get('sender', '')}\n"
        text += f"Datum: {data.get('date', '')}\n"
        text += f"Kategorie: {data.get('category', '')}\n"
        text += f"Priorität: {data.get('priority', '')}\n"
        text += f"Erwartete Antwortzeit: {data.get('estimated_response_time', '')}\n"
        text += "-" * 50 + "\n"
        text += f"Zusammenfassung:\n{data.get('summary', '')}\n"
        text += "-" * 50 + "\n"
        text += f"Vollständiger Inhalt:\n{data.get('body', '')}\n"

        if data.get("keywords"):
            text += "-" * 50 + "\n"
            text += f"Schlüsselwörter: {', '.join(data['keywords'])}\n"

        if data.get("action_items"):
            text += "-" * 50 + "\n"
            text += "Handlungsaufträge:\n"
            for item in data["action_items"]:
                text += f"- {item.get('task', '')}\n"
                if item.get("deadline"):
                    text += f"  Frist: {item['deadline']}\n"
                if item.get("responsible"):
                    text += f"  Verantwortlich: {item['responsible']}\n"

        return text

    def _export_to_text_multiple(self, data: List[Dict[str, Any]]) -> str:
        """Export multiple mails to text"""
        text = f"Export von {len(data)} Mails\n"
        text += "=" * 50 + "\n\n"

        for i, mail_data in enumerate(data):
            text += f"Mail {i + 1}:\n"
            text += self._export_to_text(mail_data)
            text += "\n" + "=" * 50 + "\n\n"

        return text

    def _export_to_html(self, data: Dict[str, Any]) -> str:
        """Export data to HTML"""
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>{data.get("subject", "Mail Export")}</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                .header {{ background: #f0f0f0; padding: 15px; border-radius: 5px; margin-bottom: 20px; }}
                .section {{ margin-bottom: 20px; }}
                .section h3 {{ color: #333; border-bottom: 2px solid #ddd; padding-bottom: 5px; }}
                .metadata {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 10px; }}
                .metadata div {{ margin-bottom: 5px; }}
                .body {{ background: #f9f9f9; padding: 15px; border-radius: 5px; white-space: pre-wrap; }}
                .keywords {{ background: #e8f4f8; padding: 10px; border-radius: 5px; }}
                .action-items {{ background: #fff3cd; padding: 10px; border-radius: 5px; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h1>{data.get("subject", "Unbekannter Betreff")}</h1>
                <div class="metadata">
                    <div><strong>Absender:</strong> {data.get("sender", "")}</div>
                    <div><strong>Datum:</strong> {data.get("date", "")}</div>
                    <div><strong>Kategorie:</strong> {data.get("category", "")}</div>
                    <div><strong>Priorität:</strong> {data.get("priority", "")}</div>
                    <div><strong>Antwortzeit:</strong> {
            data.get("estimated_response_time", "")
        }</div>
                </div>
            </div>
            
            <div class="section">
                <h3>Zusammenfassung</h3>
                <div class="body">{data.get("summary", "")}</div>
            </div>
            
            <div class="section">
                <h3>Vollständiger Inhalt</h3>
                <div class="body">{data.get("body", "")}</div>
            </div>
            
            {
            f'''
            <div class="section">
                <h3>Schlüsselwörter</h3>
                <div class="keywords">
                    {", ".join(data.get("keywords", []))}
                </div>
            </div>
            '''
            if data.get("keywords")
            else ""
        }
            
            {
            f'''
            <div class="section">
                <h3>Handlungsaufträge</h3>
                <div class="action-items">
                    {self._format_action_items_html(data.get("action_items", []))}
                </div>
            </div>
            '''
            if data.get("action_items")
            else ""
        }
        </body>
        </html>
        """
        return html

    def _export_to_html_multiple(self, data: List[Dict[str, Any]]) -> str:
        """Export multiple mails to HTML"""
        html_parts = []
        html_parts.append(
            """
        <!DOCTYPE html>
        <html>
        <head>
            <title>Mail Export - Multiple Mails</title>
            <style>
                body { font-family: Arial, sans-serif; margin: 20px; }
                .mail { border: 1px solid #ddd; margin-bottom: 30px; border-radius: 5px; }
                .mail-header { background: #f0f0f0; padding: 15px; border-radius: 5px 5px 0 0; }
                .mail-body { padding: 15px; }
                .metadata { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 10px; margin-bottom: 15px; }
                .metadata div { margin-bottom: 5px; }
                .section { margin-bottom: 15px; }
                .section h3 { color: #333; border-bottom: 1px solid #ddd; padding-bottom: 5px; }
                .body { background: #f9f9f9; padding: 10px; border-radius: 3px; white-space: pre-wrap; }
                .keywords { background: #e8f4f8; padding: 8px; border-radius: 3px; }
                .action-items { background: #fff3cd; padding: 8px; border-radius: 3px; }
            </style>
        </head>
        <body>
            <h1>Export von {count} Mails</h1>
        """.format(count=len(data))
        )

        for i, mail_data in enumerate(data):
            html_parts.append(f"""
            <div class="mail">
                <div class="mail-header">
                    <h2>{mail_data.get("subject", f"Mail {i + 1}")}</h2>
                    <div class="metadata">
                        <div><strong>Absender:</strong> {mail_data.get("sender", "")}</div>
                        <div><strong>Datum:</strong> {mail_data.get("date", "")}</div>
                        <div><strong>Kategorie:</strong> {mail_data.get("category", "")}</div>
                        <div><strong>Priorität:</strong> {mail_data.get("priority", "")}</div>
                    </div>
                </div>
                <div class="mail-body">
                    <div class="section">
                        <h3>Zusammenfassung</h3>
                        <div class="body">{mail_data.get("summary", "")}</div>
                    </div>
                    <div class="section">
                        <h3>Vollständiger Inhalt</h3>
                        <div class="body">{mail_data.get("body", "")}</div>
                    </div>
                </div>
            </div>
            """)

        html_parts.append("""
        </body>
        </html>
        """)

        return "".join(html_parts)

    def _export_to_markdown(self, data: Dict[str, Any]) -> str:
        """Export data to Markdown"""
        md = f"# {data.get('subject', 'Unbekannter Betreff')}\n\n"
        md += f"**Absender:** {data.get('sender', '')}\n"
        md += f"**Datum:** {data.get('date', '')}\n"
        md += f"**Kategorie:** {data.get('category', '')}\n"
        md += f"**Priorität:** {data.get('priority', '')}\n"
        md += f"**Antwortzeit:** {data.get('estimated_response_time', '')}\n\n"

        md += "## Zusammenfassung\n\n"
        md += f"{data.get('summary', '')}\n\n"

        md += "## Vollständiger Inhalt\n\n"
        md += f"```\n{data.get('body', '')}\n```\n\n"

        if data.get("keywords"):
            md += "## Schlüsselwörter\n\n"
            md += f"{', '.join(data['keywords'])}\n\n"

        if data.get("action_items"):
            md += "## Handlungsaufträge\n\n"
            for item in data["action_items"]:
                md += f"- {item.get('task', '')}\n"
                if item.get("deadline"):
                    md += f"  - Frist: {item['deadline']}\n"
                if item.get("responsible"):
                    md += f"  - Verantwortlich: {item['responsible']}\n"

        return md

    def _export_to_markdown_multiple(self, data: List[Dict[str, Any]]) -> str:
        """Export multiple mails to Markdown"""
        md = f"# Export von {len(data)} Mails\n\n"

        for i, mail_data in enumerate(data):
            md += f"## Mail {i + 1}\n\n"
            md += self._export_to_markdown(mail_data)
            md += "\n---\n\n"

        return md

    def _export_cluster_to_text(self, cluster_data: Dict[str, Any]) -> str:
        """Export cluster to text"""
        text = f"Cluster-Export\n"
        text += f"Cluster-ID: {cluster_data['cluster_info']['cluster_id']}\n"
        text += f"Anzahl Mails: {cluster_data['cluster_info']['size']}\n"
        text += f"Durchschnittliche Ähnlichkeit: {cluster_data['cluster_info']['avg_similarity']:.2f}\n"
        text += (
            f"Schlüsselwörter: {', '.join(cluster_data['cluster_info']['keywords'])}\n"
        )
        text += f"Erstellt: {cluster_data['cluster_info']['created_at']}\n"
        text += "=" * 50 + "\n\n"

        for i, mail_data in enumerate(cluster_data["mails"]):
            text += f"Mail {i + 1}:\n"
            text += self._export_to_text(mail_data)
            text += "\n" + "-" * 30 + "\n\n"

        return text

    def _export_cluster_to_html(self, cluster_data: Dict[str, Any]) -> str:
        """Export cluster to HTML"""
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Cluster Export - {cluster_data["cluster_info"]["cluster_id"]}</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                .cluster-header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 20px; border-radius: 10px; margin-bottom: 30px; }}
                .cluster-info {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; margin-top: 15px; }}
                .mail {{ border: 1px solid #ddd; margin-bottom: 30px; border-radius: 5px; }}
                .mail-header {{ background: #f0f0f0; padding: 15px; border-radius: 5px 5px 0 0; }}
                .mail-body {{ padding: 15px; }}
                .metadata {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 10px; margin-bottom: 15px; }}
                .metadata div {{ margin-bottom: 5px; }}
                .section {{ margin-bottom: 15px; }}
                .section h3 {{ color: #333; border-bottom: 1px solid #ddd; padding-bottom: 5px; }}
                .body {{ background: #f9f9f9; padding: 10px; border-radius: 3px; white-space: pre-wrap; }}
                .keywords {{ background: #e8f4f8; padding: 8px; border-radius: 3px; }}
                .action-items {{ background: #fff3cd; padding: 8px; border-radius: 3px; }}
            </style>
        </head>
        <body>
            <div class="cluster-header">
                <h1>Cluster Export: {cluster_data["cluster_info"]["cluster_id"]}</h1>
                <div class="cluster-info">
                    <div><strong>Anzahl Mails:</strong> {cluster_data["cluster_info"]["size"]}</div>
                    <div><strong>Durchschnittliche Ähnlichkeit:</strong> {cluster_data["cluster_info"]["avg_similarity"]:.2f}</div>
                    <div><strong>Erstellt:</strong> {cluster_data["cluster_info"]["created_at"]}</div>
                </div>
                <div style="margin-top: 15px;">
                    <strong>Schlüsselwörter:</strong> {", ".join(cluster_data["cluster_info"]["keywords"])}
                </div>
            </div>
        """

        for i, mail_data in enumerate(cluster_data["mails"]):
            html += f"""
            <div class="mail">
                <div class="mail-header">
                    <h2>{mail_data.get("subject", f"Mail {i + 1}")}</h2>
                    <div class="metadata">
                        <div><strong>Absender:</strong> {mail_data.get("sender", "")}</div>
                        <div><strong>Datum:</strong> {mail_data.get("date", "")}</div>
                        <div><strong>Kategorie:</strong> {mail_data.get("category", "")}</div>
                        <div><strong>Priorität:</strong> {mail_data.get("priority", "")}</div>
                    </div>
                </div>
                <div class="mail-body">
                    <div class="section">
                        <h3>Zusammenfassung</h3>
                        <div class="body">{mail_data.get("summary", "")}</div>
                    </div>
                    <div class="section">
                        <h3>Vollständiger Inhalt</h3>
                        <div class="body">{mail_data.get("body", "")}</div>
                    </div>
                </div>
            </div>
            """

        html += """
        </body>
        </html>
        """

        return html

    def _export_cluster_to_markdown(self, cluster_data: Dict[str, Any]) -> str:
        """Export cluster to Markdown"""
        md = f"# Cluster-Export: {cluster_data['cluster_info']['cluster_id']}\n\n"
        md += f"**Anzahl Mails:** {cluster_data['cluster_info']['size']}\n"
        md += f"**Durchschnittliche Ähnlichkeit:** {cluster_data['cluster_info']['avg_similarity']:.2f}\n"
        md += f"**Erstellt:** {cluster_data['cluster_info']['created_at']}\n"
        md += f"**Schlüsselwörter:** {', '.join(cluster_data['cluster_info']['keywords'])}\n\n"

        for i, mail_data in enumerate(cluster_data["mails"]):
            md += f"## Mail {i + 1}\n\n"
            md += self._export_to_markdown(mail_data)
            md += "\n---\n\n"

        return md

    def _create_download_link(
        self, content: str, filename: str, format_type: str, mime_type: str
    ) -> str:
        """Create download link"""
        import base64

        # Encode content
        encoded_content = base64.b64encode(content.encode("utf-8")).decode()

        # Create download link
        download_url = f"data:{mime_type};base64,{encoded_content}"

        return f'<a href="{download_url}" download="{filename}.{self.export_formats[format_type].extension}" style="display: inline-block; padding: 10px 20px; background-color: #4CAF50; color: white; text-decoration: none; border-radius: 4px; margin-top: 10px;">Download {filename}.{self.export_formats[format_type].extension}</a>'

    def _format_action_items_html(self, action_items: List[Dict[str, Any]]) -> str:
        """Format action items for HTML"""
        if not action_items:
            return "Keine Handlungsaufträge"

        html = "<ul>"
        for item in action_items:
            html += f"""
            <li style="margin-bottom: 8px; padding: 8px; background: #f0f0f0; border-radius: 4px;">
                <strong>{item.get("task", "Unbekannte Aufgabe")}</strong>
                {f"<br><small>Frist: {item.get('deadline', 'Unbekannt')}</small>" if item.get("deadline") else ""}
                {f"<br><small>Verantwortlich: {item.get('responsible', 'Unbekannt')}</small>" if item.get("responsible") else ""}
                {f"<br><small>Priorität: {item.get('priority', 'Mittel')}</small>" if item.get("priority") else ""}
            </li>
            """
        html += "</ul>"
        return html
