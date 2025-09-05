"""
Tests for core exceptions module
"""

import pytest

from src.core.exceptions import (
    MailHelperException,
    ConfigurationError,
    AuthenticationError,
    ExchangeConnectionError,
    MailProcessingError,
    ClusteringError,
    LLMError,
    StorageError,
    FrontendError,
    ValidationError,
    CredentialError,
    PluginError,
)


class TestMailHelperException:
    """Test MailHelperException base class"""

    def test_base_exception(self):
        """Test base exception functionality"""
        with pytest.raises(MailHelperException, match="Test message"):
            raise MailHelperException("Test message")

    def test_base_exception_inheritance(self):
        """Test that MailHelperException is a proper Exception subclass"""
        assert issubclass(MailHelperException, Exception)


class TestConfigurationError:
    """Test ConfigurationError class"""

    def test_configuration_error(self):
        """Test ConfigurationError functionality"""
        with pytest.raises(ConfigurationError, match="Configuration failed"):
            raise ConfigurationError("Configuration failed")

    def test_configuration_error_inheritance(self):
        """Test that ConfigurationError inherits from MailHelperException"""
        assert issubclass(ConfigurationError, MailHelperException)


class TestAuthenticationError:
    """Test AuthenticationError class"""

    def test_authentication_error(self):
        """Test AuthenticationError functionality"""
        with pytest.raises(AuthenticationError, match="Authentication failed"):
            raise AuthenticationError("Authentication failed")

    def test_authentication_error_inheritance(self):
        """Test that AuthenticationError inherits from MailHelperException"""
        assert issubclass(AuthenticationError, MailHelperException)


class TestExchangeConnectionError:
    """Test ExchangeConnectionError class"""

    def test_exchange_connection_error(self):
        """Test ExchangeConnectionError functionality"""
        with pytest.raises(ExchangeConnectionError, match="Connection failed"):
            raise ExchangeConnectionError("Connection failed")

    def test_exchange_connection_error_inheritance(self):
        """Test that ExchangeConnectionError inherits from MailHelperException"""
        assert issubclass(ExchangeConnectionError, MailHelperException)


class TestMailProcessingError:
    """Test MailProcessingError class"""

    def test_mail_processing_error(self):
        """Test MailProcessingError functionality"""
        with pytest.raises(MailProcessingError, match="Processing failed"):
            raise MailProcessingError("Processing failed")

    def test_mail_processing_error_inheritance(self):
        """Test that MailProcessingError inherits from MailHelperException"""
        assert issubclass(MailProcessingError, MailHelperException)


class TestClusteringError:
    """Test ClusteringError class"""

    def test_clustering_error(self):
        """Test ClusteringError functionality"""
        with pytest.raises(ClusteringError, match="Clustering failed"):
            raise ClusteringError("Clustering failed")

    def test_clustering_error_inheritance(self):
        """Test that ClusteringError inherits from MailHelperException"""
        assert issubclass(ClusteringError, MailHelperException)


class TestLLMError:
    """Test LLMError class"""

    def test_llm_error(self):
        """Test LLMError functionality"""
        with pytest.raises(LLMError, match="LLM failed"):
            raise LLMError("LLM failed")

    def test_llm_error_inheritance(self):
        """Test that LLMError inherits from MailHelperException"""
        assert issubclass(LLMError, MailHelperException)


class TestStorageError:
    """Test StorageError class"""

    def test_storage_error(self):
        """Test StorageError functionality"""
        with pytest.raises(StorageError, match="Storage failed"):
            raise StorageError("Storage failed")

    def test_storage_error_inheritance(self):
        """Test that StorageError inherits from MailHelperException"""
        assert issubclass(StorageError, MailHelperException)


class TestFrontendError:
    """Test FrontendError class"""

    def test_frontend_error(self):
        """Test FrontendError functionality"""
        with pytest.raises(FrontendError, match="Frontend failed"):
            raise FrontendError("Frontend failed")

    def test_frontend_error_inheritance(self):
        """Test that FrontendError inherits from MailHelperException"""
        assert issubclass(FrontendError, MailHelperException)


class TestValidationError:
    """Test ValidationError class"""

    def test_validation_error(self):
        """Test ValidationError functionality"""
        with pytest.raises(ValidationError, match="Validation failed"):
            raise ValidationError("Validation failed")

    def test_validation_error_inheritance(self):
        """Test that ValidationError inherits from MailHelperException"""
        assert issubclass(ValidationError, MailHelperException)


class TestCredentialError:
    """Test CredentialError class"""

    def test_credential_error(self):
        """Test CredentialError functionality"""
        with pytest.raises(CredentialError, match="Credential failed"):
            raise CredentialError("Credential failed")

    def test_credential_error_inheritance(self):
        """Test that CredentialError inherits from MailHelperException"""
        assert issubclass(CredentialError, MailHelperException)


class TestPluginError:
    """Test PluginError class"""

    def test_plugin_error(self):
        """Test PluginError functionality"""
        with pytest.raises(PluginError, match="Plugin failed"):
            raise PluginError("Plugin failed")

    def test_plugin_error_inheritance(self):
        """Test that PluginError inherits from MailHelperException"""
        assert issubclass(PluginError, MailHelperException)


class TestExceptionHierarchy:
    """Test exception hierarchy consistency"""

    def test_all_exceptions_inherit_from_mail_helper_exception(self):
        """Test that all custom exceptions inherit from MailHelperException"""
        exceptions = [
            ConfigurationError,
            AuthenticationError,
            ExchangeConnectionError,
            MailProcessingError,
            ClusteringError,
            LLMError,
            StorageError,
            FrontendError,
            ValidationError,
            CredentialError,
            PluginError,
        ]

        for exception_class in exceptions:
            assert issubclass(exception_class, MailHelperException)

    def test_all_exceptions_are_proper_exception_subclasses(self):
        """Test that all custom exceptions are proper Exception subclasses"""
        exceptions = [
            MailHelperException,
            ConfigurationError,
            AuthenticationError,
            ExchangeConnectionError,
            MailProcessingError,
            ClusteringError,
            LLMError,
            StorageError,
            FrontendError,
            ValidationError,
            CredentialError,
            PluginError,
        ]

        for exception_class in exceptions:
            assert issubclass(exception_class, Exception)

    def test_exception_can_be_raised_and_caught(self):
        """Test that exceptions can be raised and caught properly"""
        try:
            raise ConfigurationError("Test error")
        except MailHelperException as e:
            assert str(e) == "Test error"
            assert isinstance(e, ConfigurationError)
        except Exception:
            pytest.fail("Exception should be caught as MailHelperException")

    def test_exception_can_be_caught_by_base_class(self):
        """Test that specific exceptions can be caught by base class"""
        try:
            raise AuthenticationError("Auth error")
        except MailHelperException as e:
            assert str(e) == "Auth error"
        except Exception:
            pytest.fail("Exception should be caught as MailHelperException")

    def test_exception_can_be_caught_by_specific_class(self):
        """Test that exceptions can be caught by their specific class"""
        try:
            raise StorageError("Storage error")
        except StorageError as e:
            assert str(e) == "Storage error"
        except Exception:
            pytest.fail("Exception should be caught as StorageError")
