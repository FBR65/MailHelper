"""
Response suggestions system for MailHelper
"""

import logging
import json
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime
import re

import gradio as gr
from ..llm.client import LLMClient
from ..core.exceptions import LLMError
from ..core.logging_config import get_logger

logger = get_logger("response_suggestions")


@dataclass
class ResponseSuggestion:
    """Response suggestion data"""

    id: str
    type: str  # "rejection", "acceptance", "neutral", "custom"
    title: str
    content: str
    confidence: float
    context_keywords: List[str] = field(default_factory=list)
    template_used: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)
    usage_count: int = 0
    effectiveness_rating: Optional[float] = None


@dataclass
class SuggestionConfig:
    """Suggestion configuration"""

    max_suggestions: int = 5
    min_confidence: float = 0.3
    include_templates: bool = True
    include_custom: bool = True
    learning_enabled: bool = True
    auto_improve: bool = True


class ResponseSuggestionEngine:
    """Engine for generating and managing response suggestions using LLM"""

    def __init__(
        self,
        llm_client: Optional[LLMClient] = None,
        config: Optional[SuggestionConfig] = None,
    ):
        self.llm_client = llm_client
        self.config = config or SuggestionConfig()
        self.suggestions: Dict[str, ResponseSuggestion] = {}
        self.user_feedback: Dict[str, List[Dict[str, Any]]] = {}
        self.learning_data: List[Dict[str, Any]] = []

        # Load default suggestions
        self._load_default_suggestions()

    def _load_default_suggestions(self):
        """Load default response suggestions"""
        default_suggestions = [
            ResponseSuggestion(
                id="default_rejection_1",
                type="rejection",
                title="Standardablehnung",
                content="vielen Dank für Ihre Anfrage. Nach sorgfältiger Prüfung muss ich Ihnen leider mitteilen, dass ich Ihre Anfrage derzeit nicht bearbeiten kann. Ich stehe Ihnen für weitere Fragen gerne zur Verfügung.",
                confidence=0.8,
                context_keywords=["anfrage", "frage", "information"],
                template_used="professional_rejection",
            ),
            ResponseSuggestion(
                id="default_acceptance_1",
                type="acceptance",
                title="Standardbestätigung",
                content="vielen dank für ihre anfrage. ich freue mich ihnen mitteilen zu können, dass ich ihre anfrage bearbeiten werde. weitere details folgen in kürze.",
                confidence=0.8,
                context_keywords=["anfrage", "frage", "auftrag"],
                template_used="professional_acceptance",
            ),
            ResponseSuggestion(
                id="default_neutral_1",
                type="neutral",
                title="Standardantwort",
                content="vielen dank für ihre nachricht. ich habe ihre anfrage erhalten und werde mich in kürze bei ihnen melden.",
                confidence=0.9,
                context_keywords=["nachricht", "kontakt", "mitteilung"],
                template_used="professional_neutral",
            ),
        ]

        for suggestion in default_suggestions:
            self.suggestions[suggestion.id] = suggestion

    def generate_suggestions(
        self, mail_content: str, context: Optional[Dict[str, Any]] = None
    ) -> List[ResponseSuggestion]:
        """Generate response suggestions for mail content using LLM"""
        if not self.llm_client:
            logger.warning(
                "LLM client not available, falling back to basic suggestions"
            )
            return self._generate_basic_suggestions(mail_content, context)

        try:
            # Use LLM to generate intelligent suggestions
            suggestions = self._generate_llm_suggestions(mail_content, context)

            # Filter and rank suggestions
            suggestions = self._filter_and_rank_suggestions(suggestions, context or {})

            # Limit to max suggestions
            return suggestions[: self.config.max_suggestions]

        except LLMError as e:
            logger.error(f"LLM error generating suggestions: {e}")
            # Fall back to basic suggestions
            return self._generate_basic_suggestions(mail_content, context)

    def _generate_llm_suggestions(
        self, mail_content: str, context: Optional[Dict[str, Any]] = None
    ) -> List[ResponseSuggestion]:
        """Generate suggestions using LLM"""
        # Create prompt for LLM
        prompt = self._create_suggestion_prompt(mail_content, context)

        # Get response from LLM
        response = self.llm_client.generate_response(
            prompt=prompt,
            system_message="Du bist ein professioneller Assistent für E-Mail-Antworten. Analysiere die empfangene E-Mail und generiere passende Antwortvorschläge.",
            max_tokens=1000,
            temperature=0.7,
        )

        # Parse LLM response
        suggestions = self._parse_llm_response(response, mail_content)

        return suggestions

    def _create_suggestion_prompt(
        self, mail_content: str, context: Optional[Dict[str, Any]] = None
    ) -> str:
        """Create prompt for LLM suggestion generation"""
        context_info = ""
        if context:
            context_info = f"\n\nZusätzlicher Kontext:\n"
            if context.get("sender"):
                context_info += f"Absender: {context['sender']}\n"
            if context.get("subject"):
                context_info += f"Betreff: {context['subject']}\n"
            if context.get("date"):
                context_info += f"Datum: {context['date']}\n"

        prompt = f"""
Analysiere die folgende E-Mail und generiere {self.config.max_suggestions} passende Antwortvorschläge:

{mail_content}{context_info}

Bitte generiere die Vorschläge im folgenden JSON-Format:
{{
    "suggestions": [
        {{
            "type": "acceptance|rejection|neutral|custom",
            "title": "Kurzer Titel",
            "content": "Vollständige Antwort",
            "confidence": 0.0-1.0,
            "context_keywords": ["keyword1", "keyword2"]
        }}
    ]
}}

Hinweise:
- Erstelle verschiedene Antworttypen (Annahme, Ablehnung, neutral, benutzerdefiniert)
- Passe den Tonfall professionell an
- Berücksichtige den Kontext und die Dringlichkeit
- Gib eine Vertrauenswahrscheinlichkeit an (0.0-1.0)
- Extrahiere relevante Keywords aus dem Kontext
"""

        return prompt

    def _parse_llm_response(
        self, response: str, mail_content: str
    ) -> List[ResponseSuggestion]:
        """Parse LLM response and extract suggestions"""
        suggestions = []

        try:
            # Try to parse JSON from response
            data = json.loads(response)

            if "suggestions" in data:
                for i, suggestion_data in enumerate(data["suggestions"]):
                    suggestion = ResponseSuggestion(
                        id=f"llm_suggestion_{datetime.now().timestamp()}_{i}",
                        type=suggestion_data.get("type", "neutral"),
                        title=suggestion_data.get("title", "Vorschlag"),
                        content=suggestion_data.get("content", ""),
                        confidence=float(suggestion_data.get("confidence", 0.5)),
                        context_keywords=suggestion_data.get("context_keywords", []),
                        template_used="llm_generated",
                    )
                    suggestions.append(suggestion)

        except json.JSONDecodeError:
            logger.warning(
                "Could not parse LLM response as JSON, falling back to text parsing"
            )
            # Fallback: extract suggestions from text
            suggestions = self._extract_suggestions_from_text(response, mail_content)

        return suggestions

    def _extract_suggestions_from_text(
        self, response: str, mail_content: str
    ) -> List[ResponseSuggestion]:
        """Extract suggestions from text response when JSON parsing fails"""
        suggestions = []

        # Simple text parsing - look for numbered or bulleted suggestions
        lines = response.split("\n")
        current_suggestion = None
        content_lines = []

        for line in lines:
            line = line.strip()
            if line and (
                line.startswith(("1.", "2.", "3.", "4.", "5.", "-", "•", "*"))
                or "antwort" in line.lower()
                or "vorschlag" in line.lower()
            ):
                # Save previous suggestion if exists
                if current_suggestion and content_lines:
                    current_suggestion.content = "\n".join(content_lines)
                    suggestions.append(current_suggestion)

                # Start new suggestion
                current_suggestion = ResponseSuggestion(
                    id=f"text_suggestion_{datetime.now().timestamp()}_{len(suggestions)}",
                    type="neutral",
                    title=line[:50] + "..." if len(line) > 50 else line,
                    content="",
                    confidence=0.5,
                    context_keywords=[],
                    template_used="text_extracted",
                )
                content_lines = []
            elif current_suggestion:
                content_lines.append(line)

        # Add last suggestion
        if current_suggestion and content_lines:
            current_suggestion.content = "\n".join(content_lines)
            suggestions.append(current_suggestion)

        return suggestions

    def _generate_basic_suggestions(
        self, mail_content: str, context: Optional[Dict[str, Any]] = None
    ) -> List[ResponseSuggestion]:
        """Generate basic suggestions without LLM"""
        analysis = self._analyze_mail_context(mail_content, context)

        suggestions = []

        # Generate suggestions based on analysis
        if self.config.include_templates:
            template_suggestions = self._generate_template_suggestions(analysis)
            suggestions.extend(template_suggestions)

        if self.config.include_custom:
            custom_suggestions = self._generate_custom_suggestions(analysis)
            suggestions.extend(custom_suggestions)

        # Filter and rank suggestions
        suggestions = self._filter_and_rank_suggestions(suggestions, analysis)

        # Limit to max suggestions
        return suggestions[: self.config.max_suggestions]

    def _analyze_mail_context(
        self, mail_content: str, context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Analyze mail context for suggestion generation"""
        analysis = {
            "content_length": len(mail_content),
            "keywords": self._extract_keywords(mail_content),
            "sentiment": self._analyze_sentiment(mail_content),
            "urgency": self._assess_urgency(mail_content),
            "mail_type": self._classify_mail_type(mail_content),
            "required_actions": self._extract_required_actions(mail_content),
        }

        if context:
            analysis.update(context)

        return analysis

    def _extract_keywords(self, content: str) -> List[str]:
        """Extract keywords from content"""
        if not self.llm_client:
            # Simple keyword extraction
            words = re.findall(r"\b\w+\b", content.lower())
            # Filter common words and short words
            common_words = {
                "der",
                "die",
                "das",
                "und",
                "oder",
                "aber",
                "mit",
                "ohne",
                "für",
                "gegen",
                "zu",
                "von",
                "an",
                "auf",
                "in",
                "aus",
                "bei",
                "nach",
                "seit",
                "vor",
                "zu",
                "zum",
                "zur",
                "durch",
                "um",
                "bis",
                "als",
                "auch",
                "nicht",
                "ist",
                "es",
                "im",
                "dem",
                "den",
                "des",
                "ein",
                "eine",
                "einer",
                "einen",
                "einem",
                "eines",
                "noch",
                "schon",
                "hier",
                "dort",
                "dann",
                "nun",
                "nur",
                "mehr",
                "dies",
                "diese",
                "diesen",
                "diesem",
                "dieses",
                "jener",
                "jene",
                "jenen",
                "jenem",
                "jenes",
                "mancher",
                "manche",
                "manchen",
                "manchem",
                "manches",
                "welcher",
                "welche",
                "welchen",
                "welchem",
                "welches",
                "jeder",
                "jede",
                "jeden",
                "jedem",
                "jedes",
                "alle",
                "allen",
                "aller",
                "allem",
                "alles",
                "kein",
                "keine",
                "keinen",
                "keinem",
                "keines",
                "mein",
                "meine",
                "meinen",
                "meinem",
                "meines",
                "dein",
                "deine",
                "deinen",
                "deinem",
                "deines",
                "sein",
                "seine",
                "seinen",
                "seinem",
                "seines",
                "ihr",
                "ihre",
                "ihren",
                "ihrem",
                "ihres",
                "unser",
                "unsere",
                "unseren",
                "unserem",
                "unseres",
                "euer",
                "eure",
                "euren",
                "eurem",
                "eures",
                "dir",
                "dich",
                "mir",
                "mich",
                "ihm",
                "ihn",
                "ihr",
                "sie",
                "uns",
                "euch",
            }

            # Filter common words and short words
            filtered_words = [
                word for word in words if len(word) > 3 and word not in common_words
            ]

            # Count frequency and return top keywords
            word_freq = {}
            for word in filtered_words:
                word_freq[word] = word_freq.get(word, 0) + 1

            # Return top 10 keywords
            return sorted(word_freq.items(), key=lambda x: x[1], reverse=True)[:10]

        return []

    def _analyze_sentiment(self, content: str) -> str:
        """Analyze sentiment of content"""
        # Simple sentiment analysis
        positive_words = {
            "gut",
            "super",
            "toll",
            "fantastisch",
            "ausgezeichnet",
            "perfekt",
            "erfreut",
            "freue",
            "dank",
            "danke",
            "vielen",
            "bitte",
            "gerne",
            "freundlich",
            "hilfreich",
            "erfolgreich",
            "gelingen",
            "erfolg",
            "gelingt",
        }
        negative_words = {
            "schlecht",
            "schlimm",
            "problem",
            "fehler",
            "falsch",
            "nicht",
            "leider",
            "bedauerlich",
            "ärgerlich",
            "frustrierend",
            "schwer",
            "schwierig",
            "kompliziert",
            "verzögert",
            "spät",
            "zu spät",
            "nicht möglich",
        }

        content_lower = content.lower()
        positive_count = sum(1 for word in positive_words if word in content_lower)
        negative_count = sum(1 for word in negative_words if word in content_lower)

        if positive_count > negative_count:
            return "positive"
        elif negative_count > positive_count:
            return "negative"
        else:
            return "neutral"

    def _assess_urgency(self, content: str) -> str:
        """Assess urgency of content"""
        urgency_words = {
            "sofort",
            "dringend",
            "eilt",
            "wichtig",
            "bald",
            "heute",
            "morgen",
        }

        content_lower = content.lower()
        urgency_count = sum(1 for word in urgency_words if word in content_lower)

        if urgency_count >= 2:
            return "high"
        elif urgency_count >= 1:
            return "medium"
        else:
            return "low"

    def _classify_mail_type(self, content: str) -> str:
        """Classify mail type"""
        content_lower = content.lower()

        if any(
            keyword in content_lower
            for keyword in ["termin", "verabredung", "zeitpunkt"]
        ):
            return "appointment"
        elif any(
            keyword in content_lower for keyword in ["frage", "anfrage", "information"]
        ):
            return "inquiry"
        elif any(
            keyword in content_lower for keyword in ["problem", "fehler", "issue"]
        ):
            return "complaint"
        elif any(
            keyword in content_lower for keyword in ["angebot", "preis", "kosten"]
        ):
            return "offer"
        else:
            return "general"

    def _extract_required_actions(self, content: str) -> List[str]:
        """Extract required actions from content"""
        actions = []
        content_lower = content.lower()

        if "antworten" in content_lower or "zurückmelden" in content_lower:
            actions.append("reply")
        if "termin" in content_lower:
            actions.append("schedule")
        if "information" in content_lower or "daten" in content_lower:
            actions.append("provide_info")
        if "bestätigen" in content_lower or "akzeptieren" in content_lower:
            actions.append("confirm")

        return actions

    def _generate_template_suggestions(
        self, analysis: Dict[str, Any]
    ) -> List[ResponseSuggestion]:
        """Generate template-based suggestions"""
        suggestions = []

        # Generate based on sentiment
        if analysis["sentiment"] == "positive":
            suggestions.append(
                ResponseSuggestion(
                    id=f"template_positive_{datetime.now().timestamp()}",
                    type="acceptance",
                    title="Positive Bestätigung",
                    content="vielen dank für ihre positive nachricht. ich freue mich über ihre anfrage und werde mich umgehend darum kümmern.",
                    confidence=0.8,
                    context_keywords=["danke", "freundlich", "positiv"],
                    template_used="positive_response",
                )
            )
        elif analysis["sentiment"] == "negative":
            suggestions.append(
                ResponseSuggestion(
                    id=f"template_negative_{datetime.now().timestamp()}",
                    type="rejection",
                    title="Verständnisvolle Antwort",
                    content="vielen dank für ihre mitteilung. ich verstehe ihre situation und werde mein bestes tun, um das problem zu lösen.",
                    confidence=0.7,
                    context_keywords=["problem", "leider", "bedauerlich"],
                    template_used="empathetic_response",
                )
            )

        # Generate based on urgency
        if analysis["urgency"] == "high":
            suggestions.append(
                ResponseSuggestion(
                    id=f"template_urgent_{datetime.now().timestamp()}",
                    type="neutral",
                    title="Schnelle Bestätigung",
                    content="vielen dank für ihre dringende anfrage. ich bestätige erhalt und werde mich umgehend mit ihnen in verbindung setzen.",
                    confidence=0.9,
                    context_keywords=["dringend", "sofort", "eilt"],
                    template_used="urgent_response",
                )
            )

        # Generate based on mail type
        if analysis["mail_type"] == "appointment":
            suggestions.append(
                ResponseSuggestion(
                    id=f"template_appointment_{datetime.now().timestamp()}",
                    type="custom",
                    title="Terminbestätigung",
                    content="vielen dank für ihre terminanfrage. bitte teilen sie mir ihre bevorzugten zeiträume mit, damit ich einen passenden termin finden kann.",
                    confidence=0.8,
                    context_keywords=["termin", "verabredung", "zeit"],
                    template_used="appointment_response",
                )
            )

        return suggestions

    def _generate_custom_suggestions(
        self, analysis: Dict[str, Any]
    ) -> List[ResponseSuggestion]:
        """Generate custom suggestions based on analysis"""
        suggestions = []

        # Custom suggestion based on required actions
        if "reply" in analysis["required_actions"]:
            suggestions.append(
                ResponseSuggestion(
                    id=f"custom_reply_{datetime.now().timestamp()}",
                    type="neutral",
                    title="Standardantwort",
                    content="vielen dank für ihre nachricht. ich habe ihre anfrage erhalten und werde mich in kürze bei ihnen melden.",
                    confidence=0.9,
                    context_keywords=["antwort", "rückmeldung", "kontakt"],
                    template_used="custom_reply",
                )
            )

        if "provide_info" in analysis["required_actions"]:
            suggestions.append(
                ResponseSuggestion(
                    id=f"custom_info_{datetime.now().timestamp()}",
                    type="neutral",
                    title="Informationsanfrage",
                    content="vielen dank für ihre anfrage. benötige ich zusätzliche informationen von ihnen, um ihre anfrage bearbeiten zu können?",
                    confidence=0.8,
                    context_keywords=["information", "daten", "details"],
                    template_used="custom_info",
                )
            )

        return suggestions

    def _filter_and_rank_suggestions(
        self, suggestions: List[ResponseSuggestion], context: Dict[str, Any]
    ) -> List[ResponseSuggestion]:
        """Filter and rank suggestions based on confidence and context"""
        # Filter by minimum confidence
        filtered = [
            s for s in suggestions if s.confidence >= self.config.min_confidence
        ]

        # Sort by confidence (descending)
        filtered.sort(key=lambda x: x.confidence, reverse=True)

        return filtered

    def add_feedback(
        self, suggestion_id: str, rating: float, comment: Optional[str] = None
    ):
        """Add user feedback for a suggestion"""
        if suggestion_id not in self.user_feedback:
            self.user_feedback[suggestion_id] = []

        feedback = {
            "rating": rating,
            "comment": comment,
            "timestamp": datetime.now().isoformat(),
        }

        self.user_feedback[suggestion_id].append(feedback)

        # Update suggestion effectiveness
        if suggestion_id in self.suggestions:
            suggestion = self.suggestions[suggestion_id]
            suggestion.usage_count += 1

            # Calculate average rating
            ratings = [f["rating"] for f in self.user_feedback[suggestion_id]]
            suggestion.effectiveness_rating = sum(ratings) / len(ratings)

    def improve_suggestions(self):
        """Improve suggestions based on user feedback"""
        if not self.config.learning_enabled:
            return

        # Analyze feedback patterns and improve suggestions
        for suggestion_id, feedback_list in self.user_feedback.items():
            if suggestion_id in self.suggestions:
                suggestion = self.suggestions[suggestion_id]

                # If average rating is low, consider regenerating
                avg_rating = sum(f["rating"] for f in feedback_list) / len(
                    feedback_list
                )
                if avg_rating < 0.5 and self.config.auto_improve:
                    logger.info(
                        f"Regenerating suggestion {suggestion_id} due to low rating"
                    )
                    # Mark for regeneration (would need LLM client to regenerate)
                    suggestion.confidence *= 0.9  # Reduce confidence


def create_response_suggestion_interface(
    engine: ResponseSuggestionEngine,
) -> gr.Interface:
    """Create Gradio interface for response suggestions"""

    def generate_suggestions_interface(
        mail_content: str, context: str = ""
    ) -> List[str]:
        """Generate suggestions for Gradio interface"""
        context_dict = {}
        if context:
            # Simple context parsing
            for line in context.split("\n"):
                if ":" in line:
                    key, value = line.split(":", 1)
                    context_dict[key.strip()] = value.strip()

        suggestions = engine.generate_suggestions(mail_content, context_dict)

        # Format suggestions for display
        formatted = []
        for i, suggestion in enumerate(suggestions, 1):
            formatted.append(
                f"**{i}. {suggestion.title}** ({suggestion.type}, {suggestion.confidence:.2f})"
            )
            formatted.append(suggestion.content)
            formatted.append("")

        return formatted if formatted else ["Keine Vorschläge generiert."]

    with gr.Blocks(theme=gr.themes.Monochrome()) as interface:
        gr.Markdown("## Antwortvorschläge generieren")

        with gr.Row():
            mail_input = gr.Textbox(
                label="E-Mail-Inhalt",
                placeholder="Fügen Sie hier den E-Mail-Inhalt ein...",
                lines=10,
            )

            context_input = gr.Textbox(
                label="Zusätzlicher Kontext (optional)",
                placeholder="Absender: ...\nBetreff: ...\nDatum: ...",
                lines=3,
            )

        generate_btn = gr.Button("Vorschläge generieren", variant="primary")

        suggestions_output = gr.Textbox(
            label="Generierte Vorschläge", lines=15, max_lines=20
        )

        generate_btn.click(
            fn=generate_suggestions_interface,
            inputs=[mail_input, context_input],
            outputs=suggestions_output,
        )

    return interface
