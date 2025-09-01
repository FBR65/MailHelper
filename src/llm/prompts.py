"""
Prompt templates for LLM interactions
"""

from typing import Dict, List, Any, Optional
from dataclasses import dataclass


@dataclass
class PromptTemplate:
    """Prompt template structure"""

    name: str
    template: str
    variables: List[str]
    description: str

    def format(self, **kwargs) -> str:
        """Format template with variables"""
        missing_vars = set(self.variables) - set(kwargs.keys())
        if missing_vars:
            raise ValueError(f"Missing required variables: {missing_vars}")

        return self.template.format(**kwargs)

    def get_variables(self) -> List[str]:
        """Get required variables"""
        return self.variables.copy()


# Mail Analysis Prompts
MAIL_ANALYSIS_PROMPTS = {
    "summary": PromptTemplate(
        name="summary",
        template="""
        Bitte fasse den folgenden E-Mail-Text prägnant zusammen (maximal {max_length} Zeichen):
        
        {text}
        
        Zusammenfassung:
        """,
        variables=["text", "max_length"],
        description="Generates a concise summary of email text",
    ),
    "keywords": PromptTemplate(
        name="keywords",
        template="""
        Extrahiere die {top_k} wichtigsten Schlüsselwörter aus dem folgenden Text:
        
        {text}
        
        Gib die Schlüsselwörter durch Komma getrennt aus:
        """,
        variables=["text", "top_k"],
        description="Extracts key keywords from text",
    ),
    "sentiment": PromptTemplate(
        name="sentiment",
        template="""
        Analysiere die Stimmung des folgenden Textes und gib die Wahrscheinlichkeiten für die folgenden Kategorien an (0-1):
        
        Text: {text}
        
        Kategorien:
        - positiv
        - negativ
        - neutral
        
        Gib die Antwort im folgenden JSON-Format aus:
        {{
            "positiv": 0.0,
            "negativ": 0.0,
            "neutral": 0.0
        }}
        """,
        variables=["text"],
        description="Analyzes sentiment of text",
    ),
    "classification": PromptTemplate(
        name="classification",
        template="""
        Klassifiziere die folgende E-Mail basierend auf Betreff und Inhalt:
        
        Betreff: {subject}
        Inhalt: {body}
        
        Gib die Klassifikation im folgenden JSON-Format aus:
        {{
            "category": "Kategorie",
            "priority": "hoch|mittel|niedrig",
            "action_required": true/false,
            "estimated_response_time": "Zeitraum"
        }}
        """,
        variables=["subject", "body"],
        description="Classifies email content",
    ),
}


# Response Generation Prompts
RESPONSE_GENERATION_PROMPTS = {
    "rejection_acceptance": PromptTemplate(
        name="rejection_acceptance",
        template="""
        Basierend auf dem folgenden Kontext generiere zwei Antwortvorschläge:
        1. Eine sachlich professionelle Ablehnung
        2. Eine sachlich professionelle Zustimmung
        
        Kontext: {context}
        Ton: {tone}
        
        Gib die Antworten im folgenden JSON-Format aus:
        {{
            "rejection": "Ablehnungstext",
            "acceptance": "Zustimmungstext"
        }}
        """,
        variables=["context", "tone"],
        description="Generates rejection and acceptance response suggestions",
    ),
    "professional_response": PromptTemplate(
        name="professional_response",
        template="""
        Generiere eine professionelle Antwort auf die folgende E-Mail:
        
        Original-E-Mail:
        Betreff: {subject}
        Inhalt: {body}
        
        Anforderungen:
        - Sei höflich und professionell
        - Beziehe dich auf den Inhalt der Original-E-Mail
        - Gib eine klare und präzise Antwort
        - Verwende einen angemessenen Ton ({tone})
        
        Antwort:
        """,
        variables=["subject", "body", "tone"],
        description="Generates professional email responses",
    ),
    "follow_up": PromptTemplate(
        name="follow_up",
        template="""
        Generiere eine höfliche Nachfrage für die folgende E-Mail:
        
        Original-E-Mail:
        Betreff: {subject}
        Inhalt: {body}
        
        Anforderungen:
        - Sei höflich und nicht aufdringlich
        - Beziehe dich auf den ursprünglichen Kontext
        - Frage höflich nach dem aktuellen Stand
        - Gib eine angemessene Frist an ({deadline})
        
        Nachfrage:
        """,
        variables=["subject", "body", "deadline"],
        description="Generates follow-up email messages",
    ),
}


# Cluster Analysis Prompts
CLUSTER_ANALYSIS_PROMPTS = {
    "cluster_summary": PromptTemplate(
        name="cluster_summary",
        template="""
        Analysiere den folgenden Cluster von E-Mails und erstelle eine Zusammenfassung:
        
        Cluster-Informationen:
        - Anzahl E-Mails: {mail_count}
        - Wichtigste Schlüsselwörter: {keywords}
        - Durchschnittliche Ähnlichkeit: {similarity}
        
        Beispiel-E-Mails:
        {example_mails}
        
        Erstelle eine prägnante Zusammenfassung des Themas und des Inhalts dieses Clusters:
        """,
        variables=["mail_count", "keywords", "similarity", "example_mails"],
        description="Summarizes email clusters",
    ),
    "cluster_trends": PromptTemplate(
        name="cluster_trends",
        template="""
        Analysiere die folgenden E-Mails und identifiziere Trends und Muster:
        
        E-Mails:
        {mails}
        
        Analysiere:
        1. Häufige Themen
        2. Wiederkehrende Anfragen
        3. Zeitliche Muster
        4. Wichtige Akteure
        5. Dringlichkeitslevel
        
        Gib die Analyse im folgenden JSON-Format aus:
        {{
            "themes": ["Thema 1", "Thema 2"],
            "requests": ["Anfrage 1", "Anfrage 2"],
            "patterns": ["Muster 1", "Muster 2"],
            "urgency_level": "hoch|mittel|niedrig",
            "recommendations": ["Empfehlung 1", "Empfehlung 2"]
        }}
        """,
        variables=["mails"],
        description="Analyzes trends in email clusters",
    ),
}


# Mail Processing Prompts
MAIL_PROCESSING_PROMPTS = {
    "extract_action_items": PromptTemplate(
        name="extract_action_items",
        template="""
        Extrahiere die Handlungsaufträge aus der folgenden E-Mail:
        
        E-Mail:
        {text}
        
        Identifiziere:
        1. Zu erledigende Aufgaben
        2. Fristen
        3. Verantwortliche
        4. Benötigte Informationen
        
        Gib die Ergebnisse im folgenden JSON-Format aus:
        {{
            "action_items": [
                {{
                    "task": "Aufgabenbeschreibung",
                    "deadline": "Frist",
                    "responsible": "Verantwortlicher",
                    "priority": "hoch|mittel|niedrig"
                }}
            ],
            "information_needed": ["Info 1", "Info 2"],
            "deadlines": ["Frist 1", "Frist 2"]
        }}
        """,
        variables=["text"],
        description="Extracts action items from emails",
    ),
    "categorize_urgency": PromptTemplate(
        name="categorize_urgency",
        template="""
        Kategorisiere die Dringlichkeit der folgenden E-Mail:
        
        Betreff: {subject}
        Inhalt: {body}
        
        Kriterien:
        - Sofortige Handlung erforderlich: Sofort
        - Innerhalb von 24 Stunden: Hoch
        - Innerhalb von 3 Tagen: Mittel
        - Innerhalb von einer Woche: Niedrig
        
        Gib die Kategorisierung im folgenden JSON-Format aus:
        {{
            "urgency": "sofort|hoch|mittel|niedrig",
            "reason": "Begründung",
            "suggested_action": "Vorgeschlagene Maßnahme"
        }}
        """,
        variables=["subject", "body"],
        description="Categorizes email urgency",
    ),
}


class PromptManager:
    """Manages prompt templates"""

    def __init__(self):
        self.prompts = {
            "mail_analysis": MAIL_ANALYSIS_PROMPTS,
            "response_generation": RESPONSE_GENERATION_PROMPTS,
            "cluster_analysis": CLUSTER_ANALYSIS_PROMPTS,
            "mail_processing": MAIL_PROCESSING_PROMPTS,
        }

    def get_prompt(self, category: str, name: str, **kwargs) -> str:
        """Get and format a prompt template"""
        if category not in self.prompts:
            raise ValueError(f"Unknown category: {category}")

        if name not in self.prompts[category]:
            raise ValueError(f"Unknown prompt name: {name} in category: {category}")

        template = self.prompts[category][name]
        return template.format(**kwargs)

    def get_prompt_info(self, category: str, name: str) -> Dict[str, Any]:
        """Get information about a prompt template"""
        if category not in self.prompts:
            raise ValueError(f"Unknown category: {category}")

        if name not in self.prompts[category]:
            raise ValueError(f"Unknown prompt name: {name} in category: {category}")

        template = self.prompts[category][name]
        return {
            "name": template.name,
            "description": template.description,
            "variables": template.variables,
            "category": category,
        }

    def list_prompts(self, category: Optional[str] = None) -> Dict[str, List[str]]:
        """List available prompts"""
        if category:
            if category not in self.prompts:
                raise ValueError(f"Unknown category: {category}")
            return {category: list(self.prompts[category].keys())}

        return {cat: list(prompts.keys()) for cat, prompts in self.prompts.items()}

    def add_custom_prompt(
        self,
        category: str,
        name: str,
        template: str,
        variables: List[str],
        description: str,
    ) -> None:
        """Add a custom prompt template"""
        if category not in self.prompts:
            self.prompts[category] = {}

        self.prompts[category][name] = PromptTemplate(
            name=name, template=template, variables=variables, description=description
        )

    def remove_custom_prompt(self, category: str, name: str) -> None:
        """Remove a custom prompt template"""
        if category not in self.prompts:
            raise ValueError(f"Unknown category: {category}")

        if name not in self.prompts[category]:
            raise ValueError(f"Unknown prompt name: {name} in category: {category}")

        # Don't remove built-in prompts
        if category in [
            "mail_analysis",
            "response_generation",
            "cluster_analysis",
            "mail_processing",
        ]:
            raise ValueError("Cannot remove built-in prompts")

        del self.prompts[category][name]


# Global prompt manager instance
prompt_manager = PromptManager()
