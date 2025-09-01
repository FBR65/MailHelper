"""
Tests for LLM client and prompts
"""

import pytest
import tempfile
import json
from datetime import datetime
from unittest.mock import Mock, patch, MagicMock, call
from dataclasses import asdict

from src.llm.client import LLMConfig, ChatMessage, LLMClient
from src.llm.prompts import (
    PromptTemplate,
    PromptManager,
    MAIL_ANALYSIS_PROMPTS,
    RESPONSE_GENERATION_PROMPTS,
    CLUSTER_ANALYSIS_PROMPTS,
    MAIL_PROCESSING_PROMPTS,
)
from src.core.exceptions import LLMError, ConfigurationError


class TestLLMConfig:
    """Test LLMConfig dataclass"""

    def test_llm_config_basic(self):
        """Test basic LLM config"""
        config = LLMConfig(
            provider="openai",
            base_url="https://api.openai.com/v1",
            model="gpt-3.5-turbo",
            api_key="test-key",
            temperature=0.7,
            max_tokens=2000,
            timeout=60,
            retry_attempts=3,
            retry_delay=1.0,
        )

        assert config.provider == "openai"
        assert config.base_url == "https://api.openai.com/v1"
        assert config.model == "gpt-3.5-turbo"
        assert config.api_key == "test-key"
        assert config.temperature == 0.7
        assert config.max_tokens == 2000
        assert config.timeout == 60
        assert config.retry_attempts == 3
        assert config.retry_delay == 1.0

    def test_llm_config_defaults(self):
        """Test LLM config with defaults"""
        config = LLMConfig()

        assert config.provider == "ollama"
        assert config.base_url == "http://localhost:11434/v1"
        assert config.model == "qwen2.5:latest"
        assert config.api_key == "ollama"
        assert config.temperature == 0.7
        assert config.max_tokens == 2000
        assert config.timeout == 60
        assert config.retry_attempts == 3
        assert config.retry_delay == 1.0

    def test_llm_config_validation_temperature(self):
        """Test temperature validation"""
        # Valid temperature
        config = LLMConfig(temperature=0.5)
        assert config.temperature == 0.5

        # Valid temperature (boundary values)
        config = LLMConfig(temperature=0.0)
        assert config.temperature == 0.0

        config = LLMConfig(temperature=2.0)
        assert config.temperature == 2.0

        # Invalid temperature
        with pytest.raises(ValueError, match="Temperature must be between 0 and 2"):
            LLMConfig(temperature=-0.1)

        with pytest.raises(ValueError, match="Temperature must be between 0 and 2"):
            LLMConfig(temperature=2.1)

    def test_llm_config_validation_max_tokens(self):
        """Test max_tokens validation"""
        # Valid max_tokens
        config = LLMConfig(max_tokens=1000)
        assert config.max_tokens == 1000

        # Invalid max_tokens
        with pytest.raises(ValueError, match="Max tokens must be positive"):
            LLMConfig(max_tokens=0)

        with pytest.raises(ValueError, match="Max tokens must be positive"):
            LLMConfig(max_tokens=-1)

    def test_llm_config_validation_timeout(self):
        """Test timeout validation"""
        # Valid timeout
        config = LLMConfig(timeout=30)
        assert config.timeout == 30

        # Invalid timeout
        with pytest.raises(ValueError, match="Timeout must be positive"):
            LLMConfig(timeout=0)

        with pytest.raises(ValueError, match="Timeout must be positive"):
            LLMConfig(timeout=-1)


class TestChatMessage:
    """Test ChatMessage dataclass"""

    def test_chat_message_basic(self):
        """Test basic chat message"""
        message = ChatMessage(
            role="user",
            content="Hello, how are you?",
            timestamp=datetime(2023, 1, 1, 10, 0, 0),
        )

        assert message.role == "user"
        assert message.content == "Hello, how are you?"
        assert message.timestamp == datetime(2023, 1, 1, 10, 0, 0)

    def test_chat_message_defaults(self):
        """Test chat message with defaults"""
        message = ChatMessage(role="user", content="Hello")

        assert message.role == "user"
        assert message.content == "Hello"
        assert isinstance(message.timestamp, datetime)

    def test_to_dict(self):
        """Test converting to dictionary"""
        timestamp = datetime(2023, 1, 1, 10, 0, 0)
        message = ChatMessage(role="user", content="Hello", timestamp=timestamp)

        message_dict = message.to_dict()

        assert message_dict["role"] == "user"
        assert message_dict["content"] == "Hello"
        assert message_dict["timestamp"] == timestamp.isoformat()

    def test_from_dict(self):
        """Test creating from dictionary"""
        timestamp = datetime(2023, 1, 1, 10, 0, 0)
        data = {"role": "user", "content": "Hello", "timestamp": timestamp.isoformat()}

        message = ChatMessage.from_dict(data)

        assert message.role == "user"
        assert message.content == "Hello"
        assert message.timestamp == timestamp

    def test_from_dict_no_timestamp(self):
        """Test creating from dictionary without timestamp"""
        data = {"role": "user", "content": "Hello"}

        message = ChatMessage.from_dict(data)

        assert message.role == "user"
        assert message.content == "Hello"
        assert isinstance(message.timestamp, datetime)


class TestLLMClient:
    """Test LLMClient"""

    def setup_method(self):
        """Setup test environment"""
        self.config = LLMConfig(
            provider="ollama",
            base_url="http://localhost:11434/v1",
            model="test-model",
            api_key="test-key",
        )

    @patch("src.llm.client.OpenAI")
    def test_init_ollama(self, mock_openai):
        """Test initialization with Ollama"""
        mock_client = Mock()
        mock_openai.return_value = mock_client

        client = LLMClient(self.config)

        mock_openai.assert_called_once_with(
            base_url="http://localhost:11434/v1", api_key="test-key"
        )
        assert client.client == mock_client

    @patch("src.llm.client.OpenAI")
    def test_init_openai(self, mock_openai):
        """Test initialization with OpenAI"""
        config = LLMConfig(
            provider="openai",
            base_url="https://api.openai.com/v1",
            model="gpt-3.5-turbo",
            api_key="test-key",
        )

        mock_client = Mock()
        mock_openai.return_value = mock_client

        client = LLMClient(config)

        mock_openai.assert_called_once_with(
            api_key="test-key", base_url="https://api.openai.com/v1"
        )
        assert client.client == mock_client

    def test_init_unsupported_provider(self):
        """Test initialization with unsupported provider"""
        config = LLMConfig(provider="unsupported")

        with pytest.raises(
            ConfigurationError, match="Unsupported provider: unsupported"
        ):
            LLMClient(config)

    @patch("src.llm.client.OpenAI")
    def test_chat(self, mock_openai):
        """Test chat method"""
        mock_client = Mock()
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = "Hello! How can I help you?"
        mock_client.chat.completions.create.return_value = mock_response
        mock_openai.return_value = mock_client

        client = LLMClient(self.config)

        messages = [
            ChatMessage(role="user", content="Hello"),
            ChatMessage(role="assistant", content="Hi there!"),
        ]

        response = client.chat(messages)

        assert response == "Hello! How can I help you?"
        mock_client.chat.completions.create.assert_called_once_with(
            model="test-model",
            messages=[
                {"role": "user", "content": "Hello"},
                {"role": "assistant", "content": "Hi there!"},
            ],
            temperature=0.7,
            max_tokens=2000,
        )

    @patch("src.llm.client.OpenAI")
    def test_chat_with_kwargs(self, mock_openai):
        """Test chat method with additional parameters"""
        mock_client = Mock()
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = "Hello! How can I help you?"
        mock_client.chat.completions.create.return_value = mock_response
        mock_openai.return_value = mock_client

        client = LLMClient(self.config)

        messages = [ChatMessage(role="user", content="Hello")]

        response = client.chat(
            messages,
            temperature=0.5,
            max_tokens=1000,
            top_p=0.9,
            frequency_penalty=0.1,
            presence_penalty=0.1,
        )

        assert response == "Hello! How can I help you?"
        mock_client.chat.completions.create.assert_called_once_with(
            model="test-model",
            messages=[{"role": "user", "content": "Hello"}],
            temperature=0.5,
            max_tokens=1000,
            top_p=0.9,
            frequency_penalty=0.1,
            presence_penalty=0.1,
        )

    @patch("src.llm.client.OpenAI")
    def test_chat_error(self, mock_openai):
        """Test chat method with error"""
        mock_client = Mock()
        mock_client.chat.completions.create.side_effect = Exception("API Error")
        mock_openai.return_value = mock_client

        client = LLMClient(self.config)

        messages = [ChatMessage(role="user", content="Hello")]

        with pytest.raises(LLMError, match="Chat request failed: API Error"):
            client.chat(messages)

    @patch("src.llm.client.OpenAI")
    def test_test_model_success(self, mock_openai):
        """Test model test success"""
        mock_client = Mock()
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = "Hello!"
        mock_client.chat.completions.create.return_value = mock_response
        mock_openai.return_value = mock_client

        client = LLMClient(self.config)

        result = client.test_model()

        assert result is True

    @patch("src.llm.client.OpenAI")
    def test_test_model_empty_response(self, mock_openai):
        """Test model test with empty response"""
        mock_client = Mock()
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = ""
        mock_client.chat.completions.create.return_value = mock_response
        mock_openai.return_value = mock_client

        client = LLMClient(self.config)

        result = client.test_model()

        assert result is False

    @patch("src.llm.client.OpenAI")
    def test_test_model_error(self, mock_openai):
        """Test model test with error"""
        mock_client = Mock()
        mock_client.chat.completions.create.side_effect = Exception("API Error")
        mock_openai.return_value = mock_client

        client = LLMClient(self.config)

        result = client.test_model()

        assert result is False

    @patch("src.llm.client.OpenAI")
    def test_get_model_info(self, mock_openai):
        """Test getting model info"""
        mock_client = Mock()
        mock_openai.return_value = mock_client

        client = LLMClient(self.config)

        info = client.get_model_info()

        expected_info = {
            "provider": "ollama",
            "model": "test-model",
            "base_url": "http://localhost:11434/v1",
            "max_tokens": 2000,
            "temperature": 0.7,
        }

        assert info == expected_info

    @patch("src.llm.client.OpenAI")
    def test_close(self, mock_openai):
        """Test closing client"""
        mock_client = Mock()
        mock_openai.return_value = mock_client

        client = LLMClient(self.config)

        client.close()

        assert client.client is None


class TestPromptTemplate:
    """Test PromptTemplate"""

    def test_prompt_template_basic(self):
        """Test basic prompt template"""
        template = PromptTemplate(
            name="test",
            template="Hello {name}, today is {day}",
            variables=["name", "day"],
            description="Test template",
        )

        formatted = template.format(name="Alice", day="Monday")
        assert formatted == "Hello Alice, today is Monday"

    def test_prompt_template_missing_variables(self):
        """Test prompt template with missing variables"""
        template = PromptTemplate(
            name="test",
            template="Hello {name}",
            variables=["name"],
            description="Test template",
        )

        with pytest.raises(ValueError, match="Missing required variables: {'day'}"):
            template.format(name="Alice", day="Monday")

    def test_get_variables(self):
        """Test getting variables"""
        template = PromptTemplate(
            name="test",
            template="Hello {name}",
            variables=["name"],
            description="Test template",
        )

        variables = template.get_variables()
        assert variables == ["name"]

        # Should return a copy, not the original list
        variables.append("day")
        assert template.variables == ["name"]


class TestPromptManager:
    """Test PromptManager"""

    def setup_method(self):
        """Setup test environment"""
        self.prompt_manager = PromptManager()

    def test_get_prompt(self):
        """Test getting prompt"""
        prompt = self.prompt_manager.get_prompt(
            "mail_analysis", "summary", text="Test email content", max_length=100
        )

        assert "Test email content" in prompt
        assert "Zusammenfassung:" in prompt

    def test_get_prompt_unknown_category(self):
        """Test getting prompt with unknown category"""
        with pytest.raises(ValueError, match="Unknown category: unknown"):
            self.prompt_manager.get_prompt("unknown", "summary")

    def test_get_prompt_unknown_name(self):
        """Test getting prompt with unknown name"""
        with pytest.raises(
            ValueError, match="Unknown prompt name: unknown in category: mail_analysis"
        ):
            self.prompt_manager.get_prompt("mail_analysis", "unknown")

    def test_get_prompt_info(self):
        """Test getting prompt info"""
        info = self.prompt_manager.get_prompt_info("mail_analysis", "summary")

        assert info["name"] == "summary"
        assert info["description"] == "Generates a concise summary of email text"
        assert info["variables"] == ["text", "max_length"]
        assert info["category"] == "mail_analysis"

    def test_get_prompt_info_unknown_category(self):
        """Test getting prompt info with unknown category"""
        with pytest.raises(ValueError, match="Unknown category: unknown"):
            self.prompt_manager.get_prompt_info("unknown", "summary")

    def test_get_prompt_info_unknown_name(self):
        """Test getting prompt info with unknown name"""
        with pytest.raises(
            ValueError, match="Unknown prompt name: unknown in category: mail_analysis"
        ):
            self.prompt_manager.get_prompt_info("mail_analysis", "unknown")

    def test_list_prompts_all(self):
        """Test listing all prompts"""
        prompts = self.prompt_manager.list_prompts()

        expected_categories = [
            "mail_analysis",
            "response_generation",
            "cluster_analysis",
            "mail_processing",
        ]
        for category in expected_categories:
            assert category in prompts
            assert isinstance(prompts[category], list)
            assert len(prompts[category]) > 0

    def test_list_prompts_specific_category(self):
        """Test listing prompts for specific category"""
        prompts = self.prompt_manager.list_prompts("mail_analysis")

        assert "mail_analysis" in prompts
        assert "summary" in prompts["mail_analysis"]
        assert "keywords" in prompts["mail_analysis"]
        assert "sentiment" in prompts["mail_analysis"]
        assert "classification" in prompts["mail_analysis"]

    def test_list_prompts_unknown_category(self):
        """Test listing prompts with unknown category"""
        with pytest.raises(ValueError, match="Unknown category: unknown"):
            self.prompt_manager.list_prompts("unknown")

    def test_add_custom_prompt(self):
        """Test adding custom prompt"""
        self.prompt_manager.add_custom_prompt(
            category="custom",
            name="test_prompt",
            template="This is a test: {content}",
            variables=["content"],
            description="Test custom prompt",
        )

        prompt = self.prompt_manager.get_prompt(
            "custom", "test_prompt", content="Hello"
        )
        assert prompt == "This is a test: Hello"

        info = self.prompt_manager.get_prompt_info("custom", "test_prompt")
        assert info["description"] == "Test custom prompt"

    def test_add_custom_prompt_existing_category(self):
        """Test adding custom prompt to existing category"""
        original_count = len(self.prompt_manager.prompts["mail_analysis"])

        self.prompt_manager.add_custom_prompt(
            category="mail_analysis",
            name="custom_test",
            template="Custom: {content}",
            variables=["content"],
            description="Custom test prompt",
        )

        assert len(self.prompt_manager.prompts["mail_analysis"]) == original_count + 1

    def test_remove_custom_prompt(self):
        """Test removing custom prompt"""
        # Add custom prompt first
        self.prompt_manager.add_custom_prompt(
            category="custom",
            name="test_prompt",
            template="This is a test: {content}",
            variables=["content"],
            description="Test custom prompt",
        )

        # Remove it
        self.prompt_manager.remove_custom_prompt("custom", "test_prompt")

        # Should be removed
        with pytest.raises(
            ValueError, match="Unknown prompt name: test_prompt in category: custom"
        ):
            self.prompt_manager.get_prompt("custom", "test_prompt")

    def test_remove_custom_prompt_built_in(self):
        """Test removing built-in prompt (should fail)"""
        with pytest.raises(ValueError, match="Cannot remove built-in prompts"):
            self.prompt_manager.remove_custom_prompt("mail_analysis", "summary")

    def test_remove_custom_prompt_unknown_category(self):
        """Test removing prompt with unknown category"""
        with pytest.raises(ValueError, match="Unknown category: unknown"):
            self.prompt_manager.remove_custom_prompt("unknown", "test")

    def test_remove_custom_prompt_unknown_name(self):
        """Test removing prompt with unknown name"""
        with pytest.raises(
            ValueError, match="Unknown prompt name: unknown in category: custom"
        ):
            self.prompt_manager.remove_custom_prompt("custom", "unknown")


class TestPromptTemplates:
    """Test predefined prompt templates"""

    def test_mail_analysis_prompts(self):
        """Test mail analysis prompts"""
        assert "summary" in MAIL_ANALYSIS_PROMPTS
        assert "keywords" in MAIL_ANALYSIS_PROMPTS
        assert "sentiment" in MAIL_ANALYSIS_PROMPTS
        assert "classification" in MAIL_ANALYSIS_PROMPTS

        # Test summary prompt
        summary_prompt = MAIL_ANALYSIS_PROMPTS["summary"]
        formatted = summary_prompt.format(text="Test email content", max_length=100)
        assert "Test email content" in formatted
        assert "Zusammenfassung:" in formatted

        # Test keywords prompt
        keywords_prompt = MAIL_ANALYSIS_PROMPTS["keywords"]
        formatted = keywords_prompt.format(text="Test email content", top_k=5)
        assert "Test email content" in formatted
        assert "Schlüsselwörter" in formatted

        # Test sentiment prompt
        sentiment_prompt = MAIL_ANALYSIS_PROMPTS["sentiment"]
        formatted = sentiment_prompt.format(text="Test email content")
        assert "Test email content" in formatted
        assert "positiv" in formatted
        assert "negativ" in formatted
        assert "neutral" in formatted

        # Test classification prompt
        classification_prompt = MAIL_ANALYSIS_PROMPTS["classification"]
        formatted = classification_prompt.format(
            subject="Test Subject", body="Test body content"
        )
        assert "Test Subject" in formatted
        assert "Test body content" in formatted

    def test_response_generation_prompts(self):
        """Test response generation prompts"""
        assert "rejection_acceptance" in RESPONSE_GENERATION_PROMPTS
        assert "professional_response" in RESPONSE_GENERATION_PROMPTS
        assert "follow_up" in RESPONSE_GENERATION_PROMPTS

        # Test rejection_acceptance prompt
        prompt = RESPONSE_GENERATION_PROMPTS["rejection_acceptance"]
        formatted = prompt.format(context="Test context", tone="formal")
        assert "Test context" in formatted
        assert "Ablehnungstext" in formatted
        assert "Zustimmungstext" in formatted

        # Test professional_response prompt
        prompt = RESPONSE_GENERATION_PROMPTS["professional_response"]
        formatted = prompt.format(
            subject="Test Subject", body="Test body", tone="formal"
        )
        assert "Test Subject" in formatted
        assert "Test body" in formatted

        # Test follow_up prompt
        prompt = RESPONSE_GENERATION_PROMPTS["follow_up"]
        formatted = prompt.format(
            subject="Test Subject", body="Test body", deadline="2023-12-31"
        )
        assert "Test Subject" in formatted
        assert "Test body" in formatted

    def test_cluster_analysis_prompts(self):
        """Test cluster analysis prompts"""
        assert "cluster_summary" in CLUSTER_ANALYSIS_PROMPTS
        assert "cluster_trends" in CLUSTER_ANALYSIS_PROMPTS

        # Test cluster_summary prompt
        prompt = CLUSTER_ANALYSIS_PROMPTS["cluster_summary"]
        formatted = prompt.format(
            mail_count=10,
            keywords=["test", "example"],
            similarity=0.8,
            example_mails="Test email examples",
        )
        assert "10" in formatted
        assert "test" in formatted
        assert "example" in formatted

        # Test cluster_trends prompt
        prompt = CLUSTER_ANALYSIS_PROMPTS["cluster_trends"]
        formatted = prompt.format(mails="Test emails")
        assert "Test emails" in formatted
        assert "Häufige Themen" in formatted

    def test_mail_processing_prompts(self):
        """Test mail processing prompts"""
        assert "extract_action_items" in MAIL_PROCESSING_PROMPTS
        assert "categorize_urgency" in MAIL_PROCESSING_PROMPTS

        # Test extract_action_items prompt
        prompt = MAIL_PROCESSING_PROMPTS["extract_action_items"]
        formatted = prompt.format(text="Test email content")
        assert "Test email content" in formatted
        assert "Handlungsaufträge" in formatted

        # Test categorize_urgency prompt
        prompt = MAIL_PROCESSING_PROMPTS["categorize_urgency"]
        formatted = prompt.format(subject="Test Subject", body="Test body")
        assert "Test Subject" in formatted
        assert "Test body" in formatted
        assert "sofort|hoch|mittel|niedrig" in formatted
