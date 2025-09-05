"""
Custom exceptions for MailHelper
"""


class MailHelperException(Exception):
    """Base exception for MailHelper"""

    pass


class ConfigurationError(MailHelperException):
    """Raised when there's a configuration error"""

    pass


class AuthenticationError(MailHelperException):
    """Raised when authentication fails"""

    pass


class ExchangeConnectionError(MailHelperException):
    """Raised when Exchange connection fails"""

    pass


class ExchangeError(MailHelperException):
    """Raised when Exchange operations fail"""

    pass


class MailProcessingError(MailHelperException):
    """Raised when mail processing fails"""

    pass


class ClusteringError(MailHelperException):
    """Raised when clustering fails"""

    pass


class LLMError(MailHelperException):
    """Raised when LLM processing fails"""

    pass


class StorageError(MailHelperException):
    """Raised when storage operations fail"""

    pass


class FrontendError(MailHelperException):
    """Raised when frontend operations fail"""

    pass


class ValidationError(MailHelperException):
    """Raised when validation fails"""

    pass


class CredentialError(MailHelperException):
    """Raised when credential operations fail"""

    pass


class PluginError(MailHelperException):
    """Raised when plugin operations fail"""

    pass
