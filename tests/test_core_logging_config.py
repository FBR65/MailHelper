"""
Tests for core logging configuration module
"""

import pytest
import logging
import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock

from src.core.logging_config import get_logger, setup_logging


class TestGetLogger:
    """Test get_logger function"""

    @patch("src.core.logging_config.logging.getLogger")
    def test_get_logger_basic(self, mock_get_logger):
        """Test basic logger functionality"""
        mock_logger = MagicMock()
        mock_get_logger.return_value = mock_logger

        logger = get_logger("test_logger")

        mock_get_logger.assert_called_once_with("test_logger")
        assert logger is mock_logger

    @patch("src.core.logging_config.logging.getLogger")
    def test_get_logger_with_module(self, mock_get_logger):
        """Test logger with module name"""
        mock_logger = MagicMock()
        mock_get_logger.return_value = mock_logger

        logger = get_logger("test_module.test_logger")

        mock_get_logger.assert_called_once_with("test_module.test_logger")
        assert logger is mock_logger

    @patch("src.core.logging_config.logging.getLogger")
    def test_get_logger_empty_name(self, mock_get_logger):
        """Test logger with empty name"""
        mock_logger = MagicMock()
        mock_get_logger.return_value = mock_logger

        logger = get_logger("")

        mock_get_logger.assert_called_once_with("")
        assert logger is mock_logger


class TestSetupLogging:
    """Test setup_logging function"""

    def test_setup_logging_basic(self):
        """Test basic logging setup"""
        with tempfile.TemporaryDirectory() as temp_dir:
            log_file = Path(temp_dir) / "test.log"

            # Setup logging
            setup_logging(log_file=log_file)

            # Verify logging was configured
            assert log_file.exists()

            # Clean up handlers to avoid file lock issues
            root_logger = logging.getLogger()
            for handler in root_logger.handlers[:]:
                handler.close()
                root_logger.removeHandler(handler)

    def test_setup_logging_with_level(self):
        """Test logging setup with custom level"""
        with tempfile.TemporaryDirectory() as temp_dir:
            log_file = Path(temp_dir) / "test.log"

            # Setup logging
            setup_logging(log_file=log_file, level="DEBUG")

            # Verify logging was configured
            assert log_file.exists()

            # Clean up handlers to avoid file lock issues
            root_logger = logging.getLogger()
            for handler in root_logger.handlers[:]:
                handler.close()
                root_logger.removeHandler(handler)

    def test_setup_logging_no_file(self):
        """Test logging setup without file"""
        # This should not raise an exception
        setup_logging()

        # Verify basic logging is still configured
        logger = logging.getLogger("test")
        logger.info("Test message")

        # Clean up handlers
        root_logger = logging.getLogger()
        for handler in root_logger.handlers[:]:
            handler.close()
            root_logger.removeHandler(handler)

    def test_setup_logging_with_format(self):
        """Test logging setup with custom format"""
        with tempfile.TemporaryDirectory() as temp_dir:
            log_file = Path(temp_dir) / "test.log"
            custom_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

            # Setup logging
            setup_logging(log_file=log_file, format=custom_format)

            # Verify logging was configured
            assert log_file.exists()

            # Clean up handlers to avoid file lock issues
            root_logger = logging.getLogger()
            for handler in root_logger.handlers[:]:
                handler.close()
                root_logger.removeHandler(handler)

    def test_setup_logging_with_datefmt(self):
        """Test logging setup with custom date format"""
        with tempfile.TemporaryDirectory() as temp_dir:
            log_file = Path(temp_dir) / "test.log"
            custom_datefmt = "%Y-%m-%d %H:%M:%S"

            # Setup logging
            setup_logging(log_file=log_file, datefmt=custom_datefmt)

            # Verify logging was configured
            assert log_file.exists()

            # Clean up handlers to avoid file lock issues
            root_logger = logging.getLogger()
            for handler in root_logger.handlers[:]:
                handler.close()
                root_logger.removeHandler(handler)

    def test_setup_logging_with_multiple_handlers(self):
        """Test logging setup with multiple handlers"""
        with tempfile.TemporaryDirectory() as temp_dir:
            log_file = Path(temp_dir) / "test.log"

            # Setup logging
            setup_logging(
                log_file=log_file,
                level="INFO",
                enable_console=True,
                enable_file=True,
            )

            # Verify logging was configured
            assert log_file.exists()

            # Clean up handlers to avoid file lock issues
            root_logger = logging.getLogger()
            for handler in root_logger.handlers[:]:
                handler.close()
                root_logger.removeHandler(handler)

    def test_setup_logging_console_only(self):
        """Test logging setup with console only"""
        # This should not raise an exception
        setup_logging(enable_console=True, enable_file=False)

        # Verify basic logging is still configured
        logger = logging.getLogger("test")
        logger.info("Test message")

        # Clean up handlers
        root_logger = logging.getLogger()
        for handler in root_logger.handlers[:]:
            handler.close()
            root_logger.removeHandler(handler)

    def test_setup_logging_file_only(self):
        """Test logging setup with file only"""
        with tempfile.TemporaryDirectory() as temp_dir:
            log_file = Path(temp_dir) / "test.log"

            # Setup logging
            setup_logging(log_file=log_file, enable_console=False, enable_file=True)

            # Verify logging was configured
            assert log_file.exists()

            # Clean up handlers to avoid file lock issues
            root_logger = logging.getLogger()
            for handler in root_logger.handlers[:]:
                handler.close()
                root_logger.removeHandler(handler)

    def test_setup_logging_invalid_level(self):
        """Test logging setup with invalid level"""
        with tempfile.TemporaryDirectory() as temp_dir:
            log_file = Path(temp_dir) / "test.log"

            # Should not raise an exception for invalid level
            setup_logging(log_file=log_file, level="invalid_level")

            # Verify logging was configured
            assert log_file.exists()

            # Clean up handlers to avoid file lock issues
            root_logger = logging.getLogger()
            for handler in root_logger.handlers[:]:
                handler.close()
                root_logger.removeHandler(handler)

    def test_setup_logging_with_existing_file(self):
        """Test logging setup with existing log file"""
        with tempfile.TemporaryDirectory() as temp_dir:
            log_file = Path(temp_dir) / "test.log"
            log_file.write_text("Existing log content\n")

            # Setup logging
            setup_logging(log_file=log_file)

            # Verify logging was configured and file exists
            assert log_file.exists()
            # File should still exist (content may be overwritten or appended)

            # Clean up handlers to avoid file lock issues
            root_logger = logging.getLogger()
            for handler in root_logger.handlers[:]:
                handler.close()
                root_logger.removeHandler(handler)
