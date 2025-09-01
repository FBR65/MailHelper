"""
MailHelper Test Suite

This package contains comprehensive tests for the MailHelper application.
Tests are organized by component and include unit tests, integration tests,
and performance tests.

Test Structure:
- test_core.py: Tests for core components (engine, config, exceptions)
- test_exchange.py: Tests for Exchange integration
- test_storage.py: Tests for storage components
- test_llm.py: Tests for LLM client
- test_clustering.py: Tests for clustering engine
- test_frontend.py: Tests for frontend components
- test_plugins.py: Tests for plugin system
- test_integration.py: Integration tests
- conftest.py: Pytest configuration and fixtures

Usage:
    pytest                    # Run all tests
    pytest -v                 # Run all tests with verbose output
    pytest tests/test_core.py  # Run only core tests
    pytest -m unit            # Run only unit tests
    pytest -m integration     # Run only integration tests
    pytest -m slow            # Run only slow tests
    pytest --cov=src          # Run with coverage report
    pytest --cov-report=html  # Generate HTML coverage report
"""

__version__ = "1.0.0"
__author__ = "MailHelper Team"
__email__ = "team@mailhelper.dev"
