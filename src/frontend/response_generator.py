"""
Response generation with context analysis for MailHelper
"""

import logging
import re
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime
import json

import gradio as gr
from ..llm.client import LLMClient, LLMConfig, ChatMessage
from ..core.exceptions import LLMError

logger = logging.getLogger(__name__)


@dataclass
class ResponseContext:
    """Response context data"""

    original_mail: Dict[str, Any]
    cluster_context: Optional[Dict[str, Any]] = None
    conversation_history: Optional[List[Dict[str, Any]]] = None
    user_preferences: Optional[Dict[str, Any]] = None


@dataclass
class ResponseTemplate:
    """Response template configuration"""

    name: str
    template: str
    variables: List[str]
    tone: str
    formality: str


class ResponseAnalyzer:
    """Analyzes mail context for response generation"""

    def __init__(self, llm_client: Optional[LLMClient] = None):
        self.llm_client = llm_client
        self.response_templates = self._load_default_templates()

    def _load_default_templates(self) -> Dict[str, ResponseTemplate]:
        """Load default response templates"""
        return {
            "professional_rejection": ResponseTemplate(
                name="Professionelle Ablehnung",
                template="Sehr geehrte/r {salutation},\\n\\nvielen Dank für Ihre Anfrage vom {date}. Nach sorgfältiger Prüfung muss ich Ihnen leider mitteilen, dass {rejection_reason}.\\n\\nIch stehe Ihnen für weitere Fragen gerne zur Verfügung.\\n\\nMit freundlichen Grüßen\\n{signature}",
                variables=["salutation", "date", "rejection_reason", "signature"],
                tone="professionell",
                formality="formell",
            ),
            "professional_acceptance": ResponseTemplate(
                name="Professionelle Zustimmung",
                template="Sehr geehrte/r {salutation},\\n\\nvielen Dank für Ihre Anfrage vom {date}. Ich freue mich Ihnen mitteilen zu können, dass {acceptance_reason}.\\n\\n{additional_information}\\n\\nMit freundlichen Grüßen\\n{signature}",
                variables=[
                    "salutation",
                    "date",
                    "acceptance_reason",
                    "additional_information",
                    "signature",
                ],
                tone="professionell",
                formality="formell",
            ),
            "friendly_rejection": ResponseTemplate(
                name="Freundliche Ablehnung",
                template="Hallo {salutation},\\n\\ndanke für deine Nachricht vom {date}. Ich habe mir alles genau angesehen und muss leider sagen, dass {rejection_reason}.\\n\\nLass uns gerne in Kontakt bleiben!\\n\\nViele Grüße\\n{signature}",
                variables=["salutation", "date", "rejection_reason", "signature"],
                tone="freundlich",
                formality="informell",
            ),
            "friendly_acceptance": ResponseTemplate(
                name="Freundliche Zustimmung",
                template="Hallo {salutation},\\n\\ndanke für deine Nachricht vom {date}. Super, dass {acceptance_reason}!\\n\\n{additional_information}\\n\\nViele Grüße\\n{signature}",
                variables=[
                    "salutation",
                    "date",
                    "acceptance_reason",
                    "additional_information",
                    "signature",
                ],
                tone="freundlich",
                formality="informell",
            ),
        }

    def analyze_context(self, context: ResponseContext) -> Dict[str, Any]:
        """Analyze mail context for response generation"""
        analysis = {
            "mail_type": self._classify_mail_type(context.original_mail),
            "urgency": self._assess_urgency(context.original_mail),
            "complexity": self._assess_complexity(context.original_mail),
            "required_actions": self._extract_required_actions(context.original_mail),
            "sentiment": self._analyze_sentiment(context.original_mail),
            "key_points": self._extract_key_points(context.original_mail),
            "response_suggestions": self._generate_response_suggestions(context),
            "template_recommendations": self._recommend_templates(context),
        }

        return analysis

    def _classify_mail_type(self, mail: Dict[str, Any]) -> str:
        """Classify mail type"""
        subject = mail.get("subject", "").lower()
        body = mail.get("body", "").lower()
        content = f"{subject} {body}"

        # Simple classification based on keywords
        if any(
            keyword in content
            for keyword in ["anfrage", "frage", "information", "details"]
        ):
            return "information_request"
        elif any(
            keyword in content for keyword in ["angebot", "preis", "kosten", "budget"]
        ):
            return "offer_request"
        elif any(
            keyword in content
            for keyword in ["termin", "verabredung", "meeting", "besprechung"]
        ):
            return "meeting_request"
        elif any(
            keyword in content
            for keyword in ["beschwerde", "problem", "fehler", "issue"]
        ):
            return "complaint"
        elif any(
            keyword in content for keyword in ["bestellung", "auftrag", "order", "kauf"]
        ):
            return "order"
        else:
            return "general"

    def _assess_urgency(self, mail: Dict[str, Any]) -> str:
        """Assess mail urgency"""
        subject = mail.get("subject", "").lower()
        body = mail.get("body", "").lower()

        # Check for urgency indicators
        urgency_indicators = [
            "dringend",
            "sofort",
            "today",
            "heute",
            "umgehend",
            "eilt",
        ]
        if any(
            indicator in subject or indicator in body
            for indicator in urgency_indicators
        ):
            return "hoch"

        # Check for deadline indicators
        deadline_indicators = ["frist", "deadline", "bis zum", "bis", "vor dem"]
        if any(indicator in body for indicator in deadline_indicators):
            return "mittel"

        return "niedrig"

    def _assess_complexity(self, mail: Dict[str, Any]) -> str:
        """Assess mail complexity"""
        body = mail.get("body", "")

        # Simple complexity assessment based on length and structure
        if len(body) < 200:
            return "einfach"
        elif len(body) < 1000:
            return "mittel"
        else:
            return "komplex"

    def _extract_required_actions(self, mail: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract required actions from mail"""
        body = mail.get("body", "")
        actions = []

        # Look for action indicators
        action_patterns = [
            r"(?:bitte|könnten sie|können sie|würden sie)\s+(.+?)(?:\s+\.|\s+,\s+|\s+und\s+|\s+oder\s+|$)",
            r"(?:ich bitte sie|ich bitte dich)\s+(.+?)(?:\s+\.|\s+,\s+|\s+und\s+|\s+oder\s+|$)",
            r"(?:muss|soll|sollte|brauche)\s+(.+?)(?:\s+\.|\s+,\s+|\s+und\s+|\s+oder\s+|$)",
        ]

        for pattern in action_patterns:
            matches = re.findall(pattern, body, re.IGNORECASE)
            for match in matches:
                actions.append({"action": match.strip(), "extracted_from": "body"})

        return actions

    def _analyze_sentiment(self, mail: Dict[str, Any]) -> Dict[str, float]:
        """Analyze mail sentiment"""
        if not self.llm_client:
            # Simple sentiment analysis
            body = mail.get("body", "").lower()
            positive_words = [
                "gut",
                "super",
                "toll",
                "danke",
                "vielen dank",
                "freundlich",
                "positiv",
            ]
            negative_words = [
                "schlecht",
                "problem",
                "fehler",
                "beschwerde",
                "negativ",
                "unglücklich",
            ]

            positive_count = sum(1 for word in positive_words if word in body)
            negative_count = sum(1 for word in negative_words if word in body)

            total_words = len(body.split())
            if total_words == 0:
                return {"positiv": 0.0, "negativ": 0.0, "neutral": 1.0}

            return {
                "positiv": positive_count / total_words,
                "negativ": negative_count / total_words,
                "neutral": 1.0 - (positive_count + negative_count) / total_words,
            }

        try:
            return self.llm_client.analyze_sentiment(mail.get("body", ""))
        except Exception as e:
            logger.error(f"Failed to analyze sentiment: {str(e)}")
            return {"positiv": 0.0, "negativ": 0.0, "neutral": 1.0}

    def _extract_key_points(self, mail: Dict[str, Any]) -> List[str]:
        """Extract key points from mail"""
        if not self.llm_client:
            # Simple key point extraction
            body = mail.get("body", "")
            sentences = re.split(r"[.!?]+", body)
            key_points = []

            for sentence in sentences:
                sentence = sentence.strip()
                if len(sentence) > 20 and any(
                    word in sentence.lower()
                    for word in ["bitte", "frage", "anfrage", "information", "angebot"]
                ):
                    key_points.append(sentence)

            return key_points[:5]  # Return top 5 key points

        try:
            return self.llm_client.extract_key_points(mail.get("body", ""), top_k=5)
        except Exception as e:
            logger.error(f"Failed to extract key points: {str(e)}")
            return []

    def _generate_response_suggestions(
        self, context: ResponseContext
    ) -> Dict[str, str]:
        """Generate response suggestions"""
        if not self.llm_client:
            return {
                "rejection": "Keine LLM-Client verfügbar. Bitte manuell Antwort erstellen.",
                "acceptance": "Keine LLM-Client verfügbar. Bitte manuell Antwort erstellen.",
            }

        try:
            # Generate rejection response
            rejection_prompt = self._create_rejection_prompt(context)
            rejection_response = self.llm_client.generate_response(
                rejection_prompt, max_length=300
            )

            # Generate acceptance response
            acceptance_prompt = self._create_acceptance_prompt(context)
            acceptance_response = self.llm_client.generate_response(
                acceptance_prompt, max_length=300
            )

            return {"rejection": rejection_response, "acceptance": acceptance_response}

        except Exception as e:
            logger.error(f"Failed to generate response suggestions: {str(e)}")
            return {
                "rejection": f"Fehler bei der Antwortgenerierung: {str(e)}",
                "acceptance": f"Fehler bei der Antwortgenerierung: {str(e)}",
            }

    def _create_rejection_prompt(self, context: ResponseContext) -> str:
        """Create prompt for rejection response"""
        mail = context.original_mail
        return f"""
        Erstelle eine professionelle, aber freundliche Ablehnung für folgende E-Mail:
        
        Betreff: {mail.get("subject", "")}
        Absender: {mail.get("sender", {}).get("email", "")}
        Datum: {mail.get("datetime_received", "")}
        
        Inhalt: {mail.get("body", "")[:500]}...
        
        Bitte erstelle eine höfliche Ablehnung, die:
        1. Dank für die Anzeige zeigt
        2. Die Ablehnung klar kommuniziert
        3. Eine alternative Lösung oder nächste Schritte vorschlägt
        4. Professionell und freundlich klingt
        
        Format: Vollständige E-Mail mit Betreff und Grußformel
        """

    def _create_acceptance_prompt(self, context: ResponseContext) -> str:
        """Create prompt for acceptance response"""
        mail = context.original_mail
        return f"""
        Erstelle eine professionelle, positive Bestätigung für folgende E-Mail:
        
        Betreff: {mail.get("subject", "")}
        Absender: {mail.get("sender", {}).get("email", "")}
        Datum: {mail.get("datetime_received", "")}
        
        Inhalt: {mail.get("body", "")[:500]}...
        
        Bitte erstelle eine Bestätigung, die:
        1. Dank für die Anzeige zeigt
        2. Die Zustimmung klar kommuniziert
        3. Nächste Schritte oder Details erläutert
        4. Professionell und positiv klingt
        
        Format: Vollständige E-Mail mit Betreff und Grußformel
        """

    def _recommend_templates(self, context: ResponseContext) -> List[str]:
        """Recommend response templates"""
        analysis = self.analyze_context(context)

        recommendations = []

        # Recommend based on sentiment
        sentiment = analysis.get("sentiment", {})
        if sentiment.get("positiv", 0) > sentiment.get("negativ", 0):
            recommendations.append("professional_acceptance")
            recommendations.append("friendly_acceptance")
        else:
            recommendations.append("professional_rejection")
            recommendations.append("friendly_rejection")

        # Recommend based on mail type
        mail_type = analysis.get("mail_type", "")
        if mail_type == "complaint":
            recommendations.insert(0, "professional_rejection")
        elif mail_type == "information_request":
            recommendations.insert(0, "professional_acceptance")

        return recommendations[:3]  # Return top 3 recommendations


class ResponseGenerator:
    """Main response generator class"""

    def __init__(self, llm_client: Optional[LLMClient] = None):
        self.llm_client = llm_client
        self.analyzer = ResponseAnalyzer(llm_client)
        self.templates = self.analyzer.response_templates

    def create_response_view(self) -> Dict[str, gr.Component]:
        """Create response generation view"""
        return {
            "mail_content": gr.Textbox(
                label="Mail-Inhalt",
                lines=10,
                placeholder="Hier den Mail-Inhalt einfügen...",
            ),
            "cluster_context": gr.Textbox(
                label="Kontext aus Cluster (optional)",
                lines=3,
                placeholder="Zusätzlicher Kontext aus ähnlichen Mails...",
            ),
            "tone_select": gr.Dropdown(
                label="Ton",
                choices=["professionell", "freundlich", "formell", "locker"],
                value="professionell",
            ),
            "formality_select": gr.Dropdown(
                label="Formalität",
                choices=["formell", "halbförmlich", "informell"],
                value="formell",
            ),
            "include_quote": gr.Checkbox(label="Original-Mail zitieren", value=True),
            "generate_btn": gr.Button(
                "Antwortvorschläge generieren", variant="primary"
            ),
            "context_analysis": gr.HTML(),
            "rejection_response": gr.Textbox(
                label="Ablehnung", lines=8, interactive=True
            ),
            "acceptance_response": gr.Textbox(
                label="Zustimmung", lines=8, interactive=True
            ),
            "template_select": gr.Dropdown(
                label="Vorlage auswählen",
                choices=list(self.templates.keys()),
                value=list(self.templates.keys())[0],
            ),
            "template_response": gr.Textbox(
                label="Vorlagen-Antwort", lines=8, interactive=True
            ),
            "use_rejection": gr.Checkbox(label="Ablehnung verwenden"),
            "use_acceptance": gr.Checkbox(label="Zustimmung verwenden"),
            "use_template": gr.Checkbox(label="Vorlage verwenden"),
            "combined_response": gr.Textbox(
                label="Kombinierte Antwort", lines=10, interactive=True
            ),
            "copy_response_btn": gr.Button("Antwort kopieren"),
            "save_response_btn": gr.Button("Antwort speichern"),
        }

    def generate_responses(
        self,
        mail_content: str,
        cluster_context: str,
        tone: str,
        formality: str,
        include_quote: bool,
    ) -> Dict[str, Any]:
        """Generate response suggestions"""
        if not mail_content:
            return {
                "context_analysis": "<div style='color: red;'>Kein Mail-Inhalt angegeben</div>",
                "rejection_response": "",
                "acceptance_response": "",
                "template_response": "",
            }

        try:
            # Create context
            context = ResponseContext(
                original_mail={
                    "subject": "Unbekannter Betreff",
                    "body": mail_content,
                    "sender": {"email": "unbekannt@example.com"},
                    "datetime_received": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                },
                cluster_context={"context": cluster_context}
                if cluster_context
                else None,
            )

            # Analyze context
            analysis = self.analyzer.analyze_context(context)

            # Generate response suggestions
            response_suggestions = self.analyzer._generate_response_suggestions(context)

            # Create context analysis display
            context_analysis = self._create_context_analysis_html(analysis)

            return {
                "context_analysis": context_analysis,
                "rejection_response": response_suggestions.get("rejection", ""),
                "acceptance_response": response_suggestions.get("acceptance", ""),
                "template_response": "",
            }

        except Exception as e:
            logger.error(f"Failed to generate responses: {str(e)}")
            return {
                "context_analysis": f"<div style='color: red;'>Fehler bei der Antwortgenerierung: {str(e)}</div>",
                "rejection_response": "",
                "acceptance_response": "",
                "template_response": "",
            }

    def apply_template(
        self, template_name: str, mail_content: str, cluster_context: str
    ) -> str:
        """Apply response template"""
        try:
            if template_name not in self.templates:
                return "Vorlage nicht gefunden"

            template = self.templates[template_name]
            context = ResponseContext(
                original_mail={
                    "subject": "Unbekannter Betreff",
                    "body": mail_content,
                    "sender": {"email": "unbekannt@example.com"},
                    "datetime_received": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                },
                cluster_context={"context": cluster_context}
                if cluster_context
                else None,
            )

            # Extract variables from context
            variables = self._extract_template_variables(template, context)

            # Apply template
            response = template.template.format(**variables)

            return response

        except Exception as e:
            logger.error(f"Failed to apply template: {str(e)}")
            return f"Fehler bei der Vorlagenanwendung: {str(e)}"

    def combine_responses(
        self,
        rejection: str,
        acceptance: str,
        template: str,
        use_rejection: bool,
        use_acceptance: bool,
        use_template: bool,
    ) -> str:
        """Combine different response options"""
        combined_parts = []

        if use_template and template:
            combined_parts.append(template)

        if use_rejection and rejection:
            combined_parts.append(f"Ablehnung:\\n{rejection}")

        if use_acceptance and acceptance:
            combined_parts.append(f"Zustimmung:\\n{acceptance}")

        if not combined_parts:
            return "Keine Antwortoptionen ausgewählt"

        return "\\n\\n".join(combined_parts)

    def _create_context_analysis_html(self, analysis: Dict[str, Any]) -> str:
        """Create HTML display for context analysis"""
        # Create sentiment display
        sentiment = analysis.get("sentiment", {})
        if sentiment:
            max_sentiment = max(sentiment.values())
            if max_sentiment == sentiment.get("positiv", 0):
                sentiment_color = "#4CAF50"
                sentiment_text = "Positiv"
            elif max_sentiment == sentiment.get("negativ", 0):
                sentiment_color = "#F44336"
                sentiment_text = "Negativ"
            else:
                sentiment_color = "#2196F3"
                sentiment_text = "Neutral"
        else:
            sentiment_color = "#666"
            sentiment_text = "Unbekannt"

        # Create urgency color
        urgency = analysis.get("urgency", "niedrig")
        urgency_colors = {"hoch": "#F44336", "mittel": "#FF9800", "niedrig": "#4CAF50"}
        urgency_color = urgency_colors.get(urgency, "#666")

        # Create complexity display
        complexity = analysis.get("complexity", "unbekannt")
        complexity_colors = {
            "einfach": "#4CAF50",
            "mittel": "#FF9800",
            "komplex": "#F44336",
        }
        complexity_color = complexity_colors.get(complexity, "#666")

        # Create key points display
        key_points = analysis.get("key_points", [])
        key_points_html = ""
        if key_points:
            key_points_html = "<ul>"
            for point in key_points[:5]:  # Show first 5 points
                key_points_html += f"<li>{point}</li>"
            key_points_html += "</ul>"

        # Create required actions display
        required_actions = analysis.get("required_actions", [])
        actions_html = ""
        if required_actions:
            actions_html = "<ul>"
            for action in required_actions[:3]:  # Show first 3 actions
                actions_html += f"<li>{action.get('action', 'Unbekannte Aktion')}</li>"
            actions_html += "</ul>"

        # Create template recommendations
        template_recommendations = analysis.get("template_recommendations", [])
        template_names = [
            self.templates.get(tid, {}).get("name", tid)
            for tid in template_recommendations[:3]
        ]

        return f"""
        <div style="border: 1px solid #ddd; border-radius: 8px; padding: 20px; margin-top: 20px; background: #f9f9f9;">
            <h3>Kontext-Analyse</h3>
            
            <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; margin-bottom: 20px;">
                <div>
                    <strong>Mail-Typ:</strong> {analysis.get("mail_type", "Unbekannt")}
                </div>
                <div>
                    <strong>Dringlichkeit:</strong> 
                    <span style="color: {urgency_color}; font-weight: bold;">{
            urgency
        }</span>
                </div>
                <div>
                    <strong>Komplexität:</strong> 
                    <span style="color: {complexity_color}; font-weight: bold;">{
            complexity
        }</span>
                </div>
                <div>
                    <strong>Stimmung:</strong> 
                    <span style="color: {sentiment_color}; font-weight: bold;">{
            sentiment_text
        }</span>
                </div>
            </div>
            
            {
            f'''
            <div style="margin-bottom: 15px;">
                <strong>Hauptpunkte:</strong>
                {key_points_html}
            </div>
            '''
            if key_points
            else ""
        }
            
            {
            f'''
            <div style="margin-bottom: 15px;">
                <strong>Benötigte Aktionen:</strong>
                {actions_html}
            </div>
            '''
            if required_actions
            else ""
        }
            
            {
            f'''
            <div style="margin-bottom: 15px;">
                <strong>Empfohlene Vorlagen:</strong>
                <div style="margin-top: 5px;">
                    {", ".join(template_names)}
                </div>
            </div>
            '''
            if template_recommendations
            else ""
        }
        </div>
        """

    def _extract_template_variables(
        self, template: ResponseTemplate, context: ResponseContext
    ) -> Dict[str, str]:
        """Extract variables for template"""
        mail = context.original_mail

        # Extract salutation
        salutation = self._extract_salutation(mail)

        # Extract date
        date = mail.get("datetime_received", datetime.now().strftime("%Y-%m-%d"))

        # Extract rejection/acceptance reason
        analysis = self.analyzer.analyze_context(context)
        mail_type = analysis.get("mail_type", "general")

        if mail_type == "information_request":
            rejection_reason = "Ihre Anfrage kann aktuell nicht bearbeitet werden"
            acceptance_reason = "Ihre Anfrage kann bearbeitet werden"
        elif mail_type == "offer_request":
            rejection_reason = "Wir können derzeit kein Angebot unterbreiten"
            acceptance_reason = "Wir können ein Angebot unterbreiten"
        else:
            rejection_reason = "Ihre Anfrage kann leider nicht erfüllt werden"
            acceptance_reason = "Ihre Anfrage kann erfüllt werden"

        # Extract additional information
        additional_info = self._extract_additional_info(mail, context)

        # Extract signature
        signature = self._extract_signature(mail)

        return {
            "salutation": salutation,
            "date": date,
            "rejection_reason": rejection_reason,
            "acceptance_reason": acceptance_reason,
            "additional_information": additional_info,
            "signature": signature,
        }

    def _extract_salutation(self, mail: Dict[str, Any]) -> str:
        """Extract salutation from mail"""
        sender = mail.get("sender", {}).get("email", "")
        if not sender:
            return "Sehr geehrte Damen und Herren"

        # Simple salutation extraction
        if "@" in sender:
            name_part = sender.split("@")[0]
            if "." in name_part:
                first_name, last_name = name_part.split(".", 1)
                return f"Sehr geehrte/r Herr/Frau {last_name.title()}"
            else:
                return f"Hallo {name_part.title()}"

        return "Sehr geehrte Damen und Herren"

    def _extract_additional_info(
        self, mail: Dict[str, Any], context: ResponseContext
    ) -> str:
        """Extract additional information for response"""
        # This could be enhanced with more sophisticated logic
        return "Weitere Informationen folgen in Kürze."

    def _extract_signature(self, mail: Dict[str, Any]) -> str:
        """Extract signature from mail"""
        # This could be enhanced to extract actual signatures
        return "Ihr Team"

    def copy_response_to_clipboard(self, response: str) -> None:
        """Copy response to clipboard"""
        try:
            # In a real implementation, you would use pyperclip or similar
            import pyperclip

            pyperclip.copy(response)
            logger.info("Response copied to clipboard")
        except Exception as e:
            logger.error(f"Failed to copy response to clipboard: {str(e)}")

    def save_response(self, response: str, filename: str = None) -> str:
        """Save response to file"""
        try:
            if not filename:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"response_{timestamp}.txt"

            # Save to user directory
            import os

            user_dir = os.path.expanduser("~")
            save_path = os.path.join(user_dir, "MailHelper", "responses")

            os.makedirs(save_path, exist_ok=True)
            file_path = os.path.join(save_path, filename)

            with open(file_path, "w", encoding="utf-8") as f:
                f.write(response)

            return f"Antwort gespeichert in: {file_path}"

        except Exception as e:
            logger.error(f"Failed to save response: {str(e)}")
            return f"Fehler beim Speichern: {str(e)}"
