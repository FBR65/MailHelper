"""
Cluster view with highlighted keywords for MailHelper
"""

import logging
import re
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime
import json

import gradio as gr
from ..clustering.engine import Cluster, ClusterConfig
from ..llm.client import LLMClient
from ..core.exceptions import ClusteringError

logger = logging.getLogger(__name__)


@dataclass
class KeywordHighlight:
    """Keyword highlight configuration"""

    keyword: str
    color: str
    weight: float
    context_words: List[str]


class ClusterHighlighter:
    """Handles keyword highlighting in cluster views"""

    def __init__(self):
        self.highlight_colors = [
            "#FF6B6B",
            "#4ECDC4",
            "#45B7D1",
            "#96CEB4",
            "#FFEAA7",
            "#DDA0DD",
            "#98D8C8",
            "#F7DC6F",
            "#BB8FCE",
            "#85C1E9",
        ]
        self.keyword_cache: Dict[str, KeywordHighlight] = {}

    def highlight_keywords(
        self, text: str, keywords: List[str], max_highlights: int = 5
    ) -> str:
        """Highlight keywords in text"""
        if not text or not keywords:
            return text

        # Sort keywords by weight (if available) or length
        sorted_keywords = sorted(
            keywords[:max_highlights], key=lambda k: len(k.split()), reverse=True
        )

        # Create regex pattern for keywords
        keyword_pattern = re.compile(
            r"\b(" + "|".join(re.escape(k) for k in sorted_keywords) + r")\b",
            flags=re.IGNORECASE,
        )

        # Replace keywords with highlighted versions
        highlighted_text = keyword_pattern.sub(
            lambda m: self._create_highlight(m.group(1)), text
        )

        return highlighted_text

    def _create_highlight(self, keyword: str) -> str:
        """Create highlighted HTML for keyword"""
        # Get or create highlight
        if keyword not in self.keyword_cache:
            color = self.highlight_colors[
                len(self.keyword_cache) % len(self.highlight_colors)
            ]
            self.keyword_cache[keyword] = KeywordHighlight(
                keyword=keyword, color=color, weight=1.0, context_words=[]
            )

        highlight = self.keyword_cache[keyword]

        # Create highlighted HTML
        return f'<span style="background-color: {highlight.color}; padding: 2px 4px; border-radius: 3px; font-weight: bold;">{keyword}</span>'

    def clear_cache(self):
        """Clear keyword cache"""
        self.keyword_cache.clear()

    def get_keyword_stats(self, keywords: List[str]) -> Dict[str, Any]:
        """Get keyword statistics"""
        if not keywords:
            return {}

        # Count keyword frequency
        keyword_counts = {}
        for keyword in keywords:
            keyword_counts[keyword] = keyword_counts.get(keyword, 0) + 1

        # Get top keywords
        top_keywords = sorted(keyword_counts.items(), key=lambda x: x[1], reverse=True)[
            :10
        ]

        return {
            "total_keywords": len(keywords),
            "unique_keywords": len(keyword_counts),
            "top_keywords": top_keywords,
            "average_frequency": sum(keyword_counts.values()) / len(keyword_counts),
        }


class ClusterDetailView:
    """Detailed cluster view component"""

    def __init__(self, llm_client: Optional[LLMClient] = None):
        self.llm_client = llm_client
        self.highlighter = ClusterHighlighter()

    def create_cluster_detail_view(self, cluster: Cluster) -> Dict[str, gr.Component]:
        """Create cluster detail view components"""
        return {
            "cluster_header": gr.HTML(),
            "keywords_display": gr.HTML(),
            "mail_list": gr.Dataframe(
                headers=["Betreff", "Absender", "Datum", "Ähnlichkeit"],
                datatype=["str", "str", "str", "float"],
                interactive=False,
                label="Mails im Cluster",
                height=300,
            ),
            "mail_content": gr.HTML(),
            "cluster_summary": gr.Textbox(
                label="Cluster-Zusammenfassung", lines=5, interactive=False
            ),
            "generate_summary_btn": gr.Button("Zusammenfassung generieren"),
            "export_cluster_btn": gr.Button("Cluster exportieren"),
        }

    def display_cluster(self, cluster: Cluster) -> Dict[str, Any]:
        """Display cluster details"""
        # Create cluster header
        cluster_header = self._create_cluster_header(cluster)

        # Create keywords display
        keywords_display = self._create_keywords_display(cluster)

        # Format mail list
        mail_list = self._format_mail_list(cluster.mails)

        # Create empty mail content
        mail_content = "<div>Wählen Sie eine Mail aus, um den Inhalt anzuzeigen</div>"

        # Create cluster summary
        cluster_summary = self._create_cluster_summary(cluster)

        return {
            "cluster_header": cluster_header,
            "keywords_display": keywords_display,
            "mail_list": mail_list,
            "mail_content": mail_content,
            "cluster_summary": cluster_summary,
        }

    def _create_cluster_header(self, cluster: Cluster) -> str:
        """Create cluster header HTML"""
        return f"""
        <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 20px; border-radius: 10px; margin-bottom: 20px;">
            <h2 style="margin: 0 0 10px 0;">Cluster: {cluster.cluster_id}</h2>
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <div>
                    <span style="font-size: 18px; font-weight: bold;">{cluster.size} Mails</span>
                    <span style="margin-left: 20px;">Ähnlichkeit: {cluster.avg_similarity:.2f}</span>
                </div>
                <div>
                    <small>Erstellt: {cluster.created_at}</small>
                </div>
            </div>
        </div>
        """

    def _create_keywords_display(self, cluster: Cluster) -> str:
        """Create keywords display HTML"""
        if not cluster.keywords:
            return "<div>Keine Schlüsselwörter verfügbar</div>"

        # Get keyword statistics
        stats = self.highlighter.get_keyword_stats(cluster.keywords)

        # Create keyword pills
        keyword_pills = []
        for keyword in cluster.keywords[:15]:  # Show first 15 keywords
            color = self.highlighter.highlight_colors[
                len(keyword_pills) % len(self.highlighter.highlight_colors)
            ]
            keyword_pills.append(
                f'<span style="background-color: {color}; color: white; padding: 5px 10px; border-radius: 15px; margin: 2px; display: inline-block; font-size: 12px;">{keyword}</span>'
            )

        return f"""
        <div style="margin-bottom: 20px;">
            <h3>Schlüsselwörter ({stats["total_keywords"]})</h3>
            <div style="margin-top: 10px;">
                {" ".join(keyword_pills)}
            </div>
            <div style="margin-top: 10px; font-size: 12px; color: #666;">
                Einzigartige Schlüsselwörter: {stats["unique_keywords"]} | 
                Durchschnittliche Häufigkeit: {stats["average_frequency"]:.1f}
            </div>
        </div>
        """

    def _format_mail_list(self, mails: List[Any]) -> List[List[str]]:
        """Format mail list for display"""
        mail_list = []
        for mail in mails:
            mail_list.append(
                [
                    mail.subject,
                    mail.sender.email if hasattr(mail, "sender") else "Unbekannt",
                    mail.datetime_received.strftime("%Y-%m-%d %H:%M")
                    if hasattr(mail, "datetime_received")
                    else "Unbekannt",
                    getattr(mail, "similarity", 0.0),
                ]
            )
        return mail_list

    def _create_cluster_summary(self, cluster: Cluster) -> str:
        """Create cluster summary"""
        if not self.llm_client:
            return f"Cluster mit {cluster.size} Mails\\nThemen: {', '.join(cluster.keywords[:5])}"

        try:
            # Create context for LLM
            context = f"""
            Cluster-ID: {cluster.cluster_id}
            Anzahl Mails: {cluster.size}
            Schlüsselwörter: {", ".join(cluster.keywords)}
            Durchschnittliche Ähnlichkeit: {cluster.avg_similarity:.2f}
            
            Beispiel-Mails:
            """

            # Add first few mails as examples
            for i, mail in enumerate(cluster.mails[:3]):
                context += f"""
                Mail {i + 1}:
                Betreff: {mail.subject}
                Absender: {mail.sender.email if hasattr(mail, "sender") else "Unbekannt"}
                Inhalt: {mail.body[:200]}...
                """

            # Generate summary using LLM
            summary = self.llm_client.generate_summary(context, max_length=300)
            return summary

        except Exception as e:
            logger.error(f"Failed to generate cluster summary: {str(e)}")
            return f"Cluster mit {cluster.size} Mails\\nThemen: {', '.join(cluster.keywords[:5])}"

    def display_mail_content(self, mail: Any, cluster_keywords: List[str]) -> str:
        """Display mail content with keyword highlighting"""
        if not mail:
            return "<div>Keine Mail ausgewählt</div>"

        # Get mail body
        body = getattr(mail, "body", "")
        subject = getattr(mail, "subject", "")
        sender = (
            getattr(mail, "sender", {}).get("email", "Unbekannt")
            if hasattr(mail, "sender")
            else "Unbekannt"
        )

        # Highlight keywords in body
        highlighted_body = self.highlighter.highlight_keywords(body, cluster_keywords)

        # Highlight keywords in subject
        highlighted_subject = self.highlighter.highlight_keywords(
            subject, cluster_keywords, max_highlights=3
        )

        # Create mail content HTML
        return f"""
        <div style="border: 1px solid #ddd; border-radius: 8px; padding: 15px; margin-top: 20px;">
            <div style="margin-bottom: 15px;">
                <h3 style="margin: 0 0 10px 0; color: #333;">{highlighted_subject}</h3>
                <div style="color: #666; font-size: 14px;">
                    <strong>Absender:</strong> {sender} | 
                    <strong>Datum:</strong> {getattr(mail, "datetime_received", "Unbekannt").strftime("%Y-%m-%d %H:%M") if hasattr(mail, "datetime_received") else "Unbekannt"}
                </div>
            </div>
            <div style="line-height: 1.6; color: #333;">
                {highlighted_body}
            </div>
        </div>
        """


class ClusterComparisonView:
    """Cluster comparison view"""

    def __init__(self):
        self.highlighter = ClusterHighlighter()

    def create_comparison_view(
        self, clusters: Dict[str, Cluster]
    ) -> Dict[str, gr.Component]:
        """Create cluster comparison view"""
        return {
            "cluster_comparison": gr.Dataframe(
                headers=[
                    "Cluster-ID",
                    "Anzahl Mails",
                    "Durchschnittliche Ähnlichkeit",
                    "Top-Keywords",
                ],
                datatype=["str", "int", "float", "str"],
                interactive=False,
                label="Cluster-Vergleich",
                height=300,
            ),
            "comparison_details": gr.HTML(),
            "common_keywords": gr.HTML(),
            "unique_keywords": gr.HTML(),
        }

    def display_comparison(self, clusters: Dict[str, Cluster]) -> Dict[str, Any]:
        """Display cluster comparison"""
        if not clusters:
            return {
                "cluster_comparison": [],
                "comparison_details": "<div>Keine Cluster zum Vergleich</div>",
                "common_keywords": "<div>Keine gemeinsamen Schlüsselwörter</div>",
                "unique_keywords": "<div>Keine einzigartigen Schlüsselwörter</div>",
            }

        # Format comparison data
        comparison_data = []
        all_keywords = []

        for cluster_id, cluster in clusters.items():
            top_keywords = ", ".join(cluster.keywords[:5])
            comparison_data.append(
                [cluster_id, cluster.size, cluster.avg_similarity, top_keywords]
            )

            all_keywords.extend(cluster.keywords)

        # Find common and unique keywords
        keyword_sets = {
            cluster_id: set(cluster.keywords)
            for cluster_id, cluster in clusters.items()
        }
        common_keywords = (
            set.intersection(*keyword_sets.values()) if len(keyword_sets) > 1 else set()
        )

        unique_keywords_per_cluster = {}
        for cluster_id, keywords in keyword_sets.items():
            unique_keywords = keywords - common_keywords
            unique_keywords_per_cluster[cluster_id] = unique_keywords

        # Create comparison details
        comparison_details = self._create_comparison_details(clusters)

        # Create keywords display
        common_keywords_display = self._create_keywords_display(
            "Gemeinsame Schlüsselwörter", list(common_keywords)
        )

        unique_keywords_display = self._create_unique_keywords_display(
            unique_keywords_per_cluster
        )

        return {
            "cluster_comparison": comparison_data,
            "comparison_details": comparison_details,
            "common_keywords": common_keywords_display,
            "unique_keywords": unique_keywords_display,
        }

    def _create_comparison_details(self, clusters: Dict[str, Cluster]) -> str:
        """Create comparison details HTML"""
        if len(clusters) < 2:
            return "<div>Mehrere Cluster benötigt für Vergleich</div>"

        # Find largest and smallest clusters
        largest_cluster = max(clusters.values(), key=lambda c: c.size)
        smallest_cluster = min(clusters.values(), key=lambda c: c.size)
        most_similar_cluster = max(clusters.values(), key=lambda c: c.avg_similarity)
        least_similar_cluster = min(clusters.values(), key=lambda c: c.avg_similarity)

        return f"""
        <div style="background: #f8f9fa; padding: 15px; border-radius: 8px; margin-top: 20px;">
            <h3>Cluster-Statistiken</h3>
            <div style="display: grid; grid-template-columns: repeat(2, 1fr); gap: 15px; margin-top: 10px;">
                <div>
                    <strong>Größter Cluster:</strong> {largest_cluster.cluster_id} ({largest_cluster.size} Mails)
                </div>
                <div>
                    <strong>Kleinster Cluster:</strong> {smallest_cluster.cluster_id} ({smallest_cluster.size} Mails)
                </div>
                <div>
                    <strong>Höchste Ähnlichkeit:</strong> {most_similar_cluster.cluster_id} ({most_similar_cluster.avg_similarity:.2f})
                </div>
                <div>
                    <strong>Niedrigste Ähnlichkeit:</strong> {least_similar_cluster.cluster_id} ({least_similar_cluster.avg_similarity:.2f})
                </div>
            </div>
        </div>
        """

    def _create_keywords_display(self, title: str, keywords: List[str]) -> str:
        """Create keywords display HTML"""
        if not keywords:
            return f"<div>Keine {title.lower()}</div>"

        keyword_pills = []
        for keyword in keywords:
            color = self.highlighter.highlight_colors[
                len(keyword_pills) % len(self.highlighter.highlight_colors)
            ]
            keyword_pills.append(
                f'<span style="background-color: {color}; color: white; padding: 3px 8px; border-radius: 12px; margin: 1px; display: inline-block; font-size: 11px;">{keyword}</span>'
            )

        return f"""
        <div style="margin-top: 15px;">
            <h4>{title} ({len(keywords)})</h4>
            <div style="margin-top: 8px;">
                {" ".join(keyword_pills)}
            </div>
        </div>
        """

    def _create_unique_keywords_display(self, unique_keywords: Dict[str, set]) -> str:
        """Create unique keywords display HTML"""
        if not unique_keywords:
            return "<div>Keine einzigartigen Schlüsselwörter</div>"

        html = "<div style='margin-top: 15px;'>"
        html += "<h4>Einzugartige Schlüsselwörter pro Cluster</h4>"

        for cluster_id, keywords in unique_keywords.items():
            if keywords:
                color = self.highlighter.highlight_colors[
                    hash(cluster_id) % len(self.highlighter.highlight_colors)
                ]

                keyword_pills = []
                for keyword in keywords:
                    keyword_pills.append(
                        f'<span style="background-color: {color}; color: white; padding: 3px 8px; border-radius: 12px; margin: 1px; display: inline-block; font-size: 11px;">{keyword}</span>'
                    )

                html += f"""
                <div style="margin-top: 10px; padding: 10px; background: #f8f9fa; border-radius: 6px;">
                    <strong>{cluster_id}:</strong><br>
                    {" ".join(keyword_pills)}
                </div>
                """

        html += "</div>"
        return html


class ClusterTrendAnalyzer:
    """Analyzes trends in clusters over time"""

    def __init__(self, llm_client: Optional[LLMClient] = None):
        self.llm_client = llm_client

    def create_trend_view(self) -> Dict[str, gr.Component]:
        """Create trend analysis view"""
        return {
            "trend_chart": gr.HTML(),
            "trend_analysis": gr.Textbox(
                label="Trend-Analyse", lines=8, interactive=False
            ),
            "generate_trend_btn": gr.Button("Trend-Analyse generieren"),
        }

    def analyze_trends(self, clusters: Dict[str, Cluster]) -> Dict[str, Any]:
        """Analyze trends in clusters"""
        if not clusters:
            return {
                "trend_chart": "<div>Keine Cluster für Trend-Analyse</div>",
                "trend_analysis": "Keine Daten verfügbar",
            }

        # Create trend chart
        trend_chart = self._create_trend_chart(clusters)

        # Create trend analysis
        trend_analysis = self._create_trend_analysis(clusters)

        return {"trend_chart": trend_chart, "trend_analysis": trend_analysis}

    def _create_trend_chart(self, clusters: Dict[str, Cluster]) -> str:
        """Create trend chart HTML"""
        # Create a simple bar chart using HTML/CSS
        chart_html = """
        <div style="margin-top: 20px;">
            <h3>Cluster-Größenverteilung</h3>
            <div style="display: flex; align-items: end; height: 200px; gap: 10px; margin-top: 20px; border: 1px solid #ddd; padding: 10px; border-radius: 6px;">
        """

        # Sort clusters by size
        sorted_clusters = sorted(clusters.values(), key=lambda c: c.size, reverse=True)

        max_size = (
            max(cluster.size for cluster in sorted_clusters) if sorted_clusters else 1
        )

        for cluster in sorted_clusters:
            height = (cluster.size / max_size) * 150  # Max height of 150px
            color = f"hsl({hash(cluster.cluster_id) % 360}, 70%, 60%)"

            chart_html += f"""
                <div style="flex: 1; display: flex; flex-direction: column; align-items: center;">
                    <div style="width: 100%; background: {color}; height: {height}px; border-radius: 4px 4px 0 0; position: relative;">
                        <div style="position: absolute; top: -20px; left: 50%; transform: translateX(-50%); font-size: 12px; font-weight: bold;">{cluster.size}</div>
                    </div>
                    <div style="margin-top: 5px; font-size: 10px; text-align: center; max-width: 60px; overflow: hidden; text-overflow: ellipsis;">{cluster.cluster_id}</div>
                </div>
            """

        chart_html += """
            </div>
        </div>
        """

        return chart_html

    def _create_trend_analysis(self, clusters: Dict[str, Cluster]) -> str:
        """Create trend analysis text"""
        if not self.llm_client:
            # Simple analysis without LLM
            total_mails = sum(cluster.size for cluster in clusters.values())
            avg_cluster_size = total_mails / len(clusters) if clusters else 0
            avg_similarity = (
                sum(cluster.avg_similarity for cluster in clusters.values())
                / len(clusters)
                if clusters
                else 0
            )

            analysis = f"""
            Trend-Analyse:
            
            Gesamtstatistiken:
            - Anzahl Cluster: {len(clusters)}
            - Gesamtzahl Mails: {total_mails}
            - Durchschnittliche Cluster-Größe: {avg_cluster_size:.1f}
            - Durchschnittliche Ähnlichkeit: {avg_similarity:.2f}
            
            Cluster-Verteilung:
            """

            # Add size distribution
            size_ranges = {"klein (1-5)": 0, "mittel (6-15)": 0, "groß (16+)": 0}
            for cluster in clusters.values():
                if cluster.size <= 5:
                    size_ranges["klein (1-5)"] += 1
                elif cluster.size <= 15:
                    size_ranges["mittel (6-15)"] += 1
                else:
                    size_ranges["groß (16+)"] += 1

            for size_range, count in size_ranges.items():
                analysis += f"- {size_range}: {count} Cluster\\n"

            return analysis

        try:
            # Create context for LLM
            context = f"""
            Cluster-Analyse für Trend-Bestimmung:
            
            Cluster-Informationen:
            """

            for cluster_id, cluster in clusters.items():
                context += f"""
                {cluster_id}:
                - Anzahl Mails: {cluster.size}
                - Ähnlichkeit: {cluster.avg_similarity:.2f}
                - Schlüsselwörter: {", ".join(cluster.keywords[:10])}
                """

            # Generate analysis using LLM
            analysis = self.llm_client.generate_summary(context, max_length=500)

            return analysis

        except Exception as e:
            logger.error(f"Failed to generate trend analysis: {str(e)}")
            return f"Trend-Analyse fehlgeschlagen: {str(e)}"
