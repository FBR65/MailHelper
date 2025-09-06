"""
Logging configuration for MailHelper
"""

import logging
import logging.handlers
import sys
from pathlib import Path
from typing import Optional
from datetime import datetime


class MailHelperLogger:
    """Centralized logging configuration for MailHelper"""

    def __init__(
        self,
        log_dir: Optional[Path] = None,
        log_level: str = "INFO",
        log_file: Optional[str] = None,
    ):
        self.log_dir = log_dir or Path.home() / "MailHelper" / "logs"
        self.log_level = getattr(logging, log_level.upper(), logging.INFO)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.log_file = log_file

        # Configure logging
        self._setup_logging()

    def _setup_logging(self):
        """Setup logging configuration"""
        # Create formatters
        detailed_formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s"
        )

        simple_formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        )

        # Setup root logger
        root_logger = logging.getLogger()
        root_logger.setLevel(self.log_level)

        # Clear existing handlers
        root_logger.handlers.clear()

        # Console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(self.log_level)
        console_handler.setFormatter(simple_formatter)
        root_logger.addHandler(console_handler)

        # File handlers
        # General log file
        if self.log_file:
            general_log_file = Path(self.log_file)
        else:
            general_log_file = (
                self.log_dir / f"mailhelper_{datetime.now().strftime('%Y%m%d')}.log"
            )
        file_handler = logging.handlers.RotatingFileHandler(
            general_log_file,
            maxBytes=10 * 1024 * 1024,  # 10MB
            backupCount=5,
        )
        file_handler.setLevel(self.log_level)
        file_handler.setFormatter(detailed_formatter)
        root_logger.addHandler(file_handler)

        # Error log file
        error_log_file = (
            self.log_dir / f"mailhelper_errors_{datetime.now().strftime('%Y%m%d')}.log"
        )
        error_handler = logging.handlers.RotatingFileHandler(
            error_log_file,
            maxBytes=5 * 1024 * 1024,  # 5MB
            backupCount=3,
        )
        error_handler.setLevel(logging.ERROR)
        error_handler.setFormatter(detailed_formatter)
        root_logger.addHandler(error_handler)

        # Mail-specific log file
        mail_log_file = (
            self.log_dir / f"mailhelper_mail_{datetime.now().strftime('%Y%m%d')}.log"
        )
        mail_handler = logging.handlers.RotatingFileHandler(
            mail_log_file,
            maxBytes=10 * 1024 * 1024,  # 10MB
            backupCount=5,
        )
        mail_handler.setLevel(logging.INFO)
        mail_handler.setFormatter(detailed_formatter)

        # Create mail logger
        mail_logger = logging.getLogger("mailhelper.mail")
        mail_logger.setLevel(logging.INFO)
        mail_logger.addHandler(mail_handler)

        # Plugin-specific log file
        plugin_log_file = (
            self.log_dir / f"mailhelper_plugins_{datetime.now().strftime('%Y%m%d')}.log"
        )
        plugin_handler = logging.handlers.RotatingFileHandler(
            plugin_log_file,
            maxBytes=10 * 1024 * 1024,  # 10MB
            backupCount=5,
        )
        plugin_handler.setLevel(logging.INFO)
        plugin_handler.setFormatter(detailed_formatter)

        # Create plugin logger
        plugin_logger = logging.getLogger("mailhelper.plugins")
        plugin_logger.setLevel(logging.INFO)
        plugin_logger.addHandler(plugin_handler)

        # LLM-specific log file
        llm_log_file = (
            self.log_dir / f"mailhelper_llm_{datetime.now().strftime('%Y%m%d')}.log"
        )
        llm_handler = logging.handlers.RotatingFileHandler(
            llm_log_file,
            maxBytes=10 * 1024 * 1024,  # 10MB
            backupCount=5,
        )
        llm_handler.setLevel(logging.INFO)
        llm_handler.setFormatter(detailed_formatter)

        # Create LLM logger
        llm_logger = logging.getLogger("mailhelper.llm")
        llm_logger.setLevel(logging.INFO)
        llm_logger.addHandler(llm_handler)

        # Set up exception logging
        def handle_exception(exc_type, exc_value, exc_traceback):
            if issubclass(exc_type, KeyboardInterrupt):
                sys.__excepthook__(exc_type, exc_value, exc_traceback)
                return

            logger = logging.getLogger("mailhelper.exceptions")
            logger.error(
                "Uncaught exception", exc_info=(exc_type, exc_value, exc_traceback)
            )

        sys.excepthook = handle_exception

    def get_logger(self, name: str) -> logging.Logger:
        """Get a logger instance"""
        return logging.getLogger(f"mailhelper.{name}")

    def set_level(self, level: str):
        """Set logging level"""
        log_level = getattr(logging, level.upper(), logging.INFO)
        logging.getLogger().setLevel(log_level)

    def get_log_info(self) -> dict:
        """Get logging information"""
        return {
            "log_dir": str(self.log_dir),
            "log_level": logging.getLevelName(self.log_level),
            "handlers": [
                str(handler.getFilename()) for handler in logging.getLogger().handlers
            ],
        }


# Global logger instance
_logger_instance: Optional[MailHelperLogger] = None


def setup_logging(
    log_dir: Optional[Path] = None,
    log_level: str = "INFO",
    log_file: Optional[str] = None,
    log_format: Optional[str] = None,
    enable_console: bool = True,
    enable_file: bool = False,
    enable_rotating: bool = True,
    max_file_size: int = 10485760,
    backup_count: int = 5,
    datefmt: Optional[str] = None,
    level: Optional[str] = None,
    format: Optional[str] = None,
) -> MailHelperLogger:
    """Setup logging for MailHelper"""
    global _logger_instance
    _logger_instance = MailHelperLogger(log_dir, log_level, log_file)
    return _logger_instance


def get_logger(name: str) -> logging.Logger:
    """Get a logger instance"""
    if _logger_instance is None:
        setup_logging()
    return logging.getLogger(name)


def get_log_info() -> dict:
    """Get logging information"""
    if _logger_instance is None:
        setup_logging()
    return _logger_instance.get_log_info()
