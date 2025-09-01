"""
Example Mail Analyzer Plugin
Analyzes mail content and provides insights
"""

import logging
from typing import Dict, Any, List
from pathlib import Path
import re

from ..core.plugin_manager import MailProcessorPlugin, PluginInfo

logger = logging.getLogger(__name__)


class MailAnalyzerPlugin(MailProcessorPlugin):
    """Example plugin that analyzes mail content"""

    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config)
        self.analysis_keywords = self.config.get(
            "keywords",
            ["angebot", "rechnung", "termin", "frage", "problem", "danke", "bitte"],
        )
        self.min_confidence = self.config.get("min_confidence", 0.5)

    def initialize(self) -> bool:
        """Initialize the plugin"""
        logger.info("Initializing Mail Analyzer Plugin")
        return True

    def get_info(self) -> PluginInfo:
        """Return plugin information"""
        return PluginInfo(
            name="MailAnalyzer",
            version="1.0.0",
            description="Analyzes mail content and provides insights",
            author="MailHelper Team",
            dependencies=[],
            entry_point="src.plugins.example_mail_analyzer.MailAnalyzerPlugin",
        )

    def get_config_schema(self) -> Dict[str, Any]:
        """Return configuration schema"""
        return {
            "keywords": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Keywords to analyze for",
                "default": [
                    "angebot",
                    "rechnung",
                    "termin",
                    "frage",
                    "problem",
                    "danke",
                    "bitte",
                ],
            },
            "min_confidence": {
                "type": "number",
                "description": "Minimum confidence threshold",
                "default": 0.5,
                "minimum": 0.0,
                "maximum": 1.0,
            },
        }

    def validate_config(self, config: Dict[str, Any]) -> bool:
        """Validate plugin configuration"""
        if "keywords" in config and not isinstance(config["keywords"], list):
            return False

        if "min_confidence" in config:
            try:
                confidence = float(config["min_confidence"])
                return 0.0 <= confidence <= 1.0
            except (ValueError, TypeError):
                return False

        return True

    def process_mail(self, mail_data: Dict[str, Any]) -> Dict[str, Any]:
        """Process mail data and return analysis results"""
        try:
            # Extract mail content
            subject = mail_data.get("subject", "")
            body = mail_data.get("body", "")
            content = f"{subject} {body}".lower()

            # Analyze content
            analysis = {
                "keywords_found": [],
                "sentiment": self._analyze_sentiment(content),
                "urgency": self._analyze_urgency(content),
                "category": self._categorize_mail(content),
                "confidence": 0.0,
                "suggestions": [],
            }

            # Find keywords
            found_keywords = []
            for keyword in self.analysis_keywords:
                if keyword in content:
                    found_keywords.append(keyword)

            analysis["keywords_found"] = found_keywords

            # Calculate confidence based on keywords found
            if found_keywords:
                analysis["confidence"] = min(
                    len(found_keywords) / len(self.analysis_keywords), 1.0
                )
            else:
                analysis["confidence"] = 0.1

            # Generate suggestions
            analysis["suggestions"] = self._generate_suggestions(analysis, mail_data)

            # Add analysis to mail data
            mail_data["plugin_analysis"] = mail_data.get("plugin_analysis", {})
            mail_data["plugin_analysis"]["mail_analyzer"] = analysis

            return mail_data

        except Exception as e:
            logger.error(f"Error analyzing mail: {e}")
            return mail_data

    def _analyze_sentiment(self, content: str) -> str:
        """Simple sentiment analysis"""
        positive_words = ["gut", "super", "toll", "danke", "freundlich", "erfreut"]
        negative_words = ["schlecht", "problem", "fehler", "leider", "ärgerlich"]

        positive_count = sum(1 for word in positive_words if word in content)
        negative_count = sum(1 for word in negative_words if word in content)

        if positive_count > negative_count:
            return "positive"
        elif negative_count > positive_count:
            return "negative"
        else:
            return "neutral"

    def _analyze_urgency(self, content: str) -> str:
        """Analyze mail urgency"""
        urgent_keywords = ["sofort", "dringend", "eilt", "wichtig", "bald"]

        urgent_count = sum(1 for keyword in urgent_keywords if keyword in content)

        if urgent_count >= 2:
            return "high"
        elif urgent_count >= 1:
            return "medium"
        else:
            return "low"

    def _categorize_mail(self, content: str) -> str:
        """Categorize mail based on content"""
        content_lower = content.lower()

        categories = {
            "angebot": ["angebot", "preis", "kosten", "konditionen"],
            "rechnung": ["rechnung", "invoice", "zahlung", "betrag"],
            "termin": ["termin", "verabredung", "zeit", "datum"],
            "frage": ["frage", "anfrage", "information", "details"],
            "beschwerde": ["problem", "fehler", "beschwerde", "unzufrieden"],
            "danke": ["danke", "dank", "vielen", "bedanken"],
            "default": "allgemein",
        }

        for category, keywords in categories.items():
            if category == "default":
                continue

            if any(keyword in content_lower for keyword in keywords):
                return category

        return categories["default"]

    def _generate_suggestions(
        self, analysis: Dict[str, Any], mail_data: Dict[str, Any]
    ) -> List[str]:
        """Generate suggestions based on analysis"""
        suggestions = []

        # Keyword-based suggestions
        if "angebot" in analysis["keywords_found"]:
            suggestions.append("Überprüfen Sie die Angebotdetails und Konditionen")

        if "rechnung" in analysis["keywords_found"]:
            suggestions.append("Prüfen Sie die Rechnung auf Richtigkeit")

        if "termin" in analysis["keywords_found"]:
            suggestions.append("Überprüfen Sie Ihre Kalenderverfügbarkeit")

        if "frage" in analysis["keywords_found"]:
            suggestions.append("Bereiten Sie eine umfassende Antwort vor")

        if (
            "problem" in analysis["keywords_found"]
            or "fehler" in analysis["keywords_found"]
        ):
            suggestions.append(
                "Untersuchen Sie das Problem und suchen Sie nach Lösungen"
            )

        # Sentiment-based suggestions
        if analysis["sentiment"] == "negative":
            suggestions.append("Seien Sie besonders einfühlsam in Ihrer Antwort")

        # Urgency-based suggestions
        if analysis["urgency"] == "high":
            suggestions.append("Beantworten Sie diese E-Mail so schnell wie möglich")
        elif analysis["urgency"] == "medium":
            suggestions.append("Beantworten Sie die E-Mail innerhalb von 24 Stunden")

        return suggestions if suggestions else ["Standardantwort vorbereiten"]
