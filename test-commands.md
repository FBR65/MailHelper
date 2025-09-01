
# MailHelper Test Commands

This document provides a comprehensive guide to running tests for the MailHelper application.

## Quick Start

### Run All Tests
```bash
# Using pytest
pytest

```

### Run Specific Test Categories
```bash
# Unit tests only
pytest -m unit

# Integration tests only
pytest -m integration

# Slow tests only
pytest -m slow

# Plugin tests only
pytest -m plugin

# Performance tests only
pytest -m performance

# Frontend tests only
pytest -m frontend

# Backend tests only
pytest -m backend
```

## Detailed Test Commands

### Using pytest directly

#### Basic Test Execution
```bash
# Run all tests
pytest

# Run with verbose output
pytest -v

# Run with very verbose output
pytest -vv

# Run with progress bar
pytest --progress-bar

# Run with stop on first failure
pytest --maxfail=1

# Run with exit code 0 even if tests fail
pytest --tb=short --no-header
```

#### Test Selection
```bash
# Run specific test file
pytest tests/test_core.py

# Run specific test class
pytest tests/test_core.py::TestMailHelperEngine

# Run specific test method
pytest tests/test_core.py::TestMailHelperEngine::test_engine_initialization

# Run tests matching a pattern
pytest -k "test_mail"

# Run tests not matching a pattern
pytest -k "not integration"

# Run tests with multiple patterns
pytest -k "test_mail and not slow"
```

#### Output Options
```bash
# Show test results in real-time
pytest --live

# Show local variables in tracebacks
pytest --tb=long

# Show captured output
pytest -s

# Don't show captured output
pytest -p no:capture

# Show test duration
pytest --durations=10

# Show test duration in seconds
pytest --durations-min=1.0
```

#### Coverage Options
```bash
# Run with coverage
pytest --cov=src

# Run with coverage and show missing lines
pytest --cov=src --cov-report=term-missing

# Generate HTML coverage report
pytest --cov=src --cov-report=html

# Generate XML coverage report
pytest --cov=src --cov-report=xml

# Set minimum coverage threshold
pytest --cov=src --cov-fail-under=80

# Combine coverage reports
pytest --cov=src --cov-report=term-missing --cov-report=html --cov-report=xml
```

#### Parallel Execution
```bash
# Run tests in parallel
pytest -n auto

# Run tests with specific number of workers
pytest -n 4

# Run tests with work stealing distribution
pytest -n auto --dist=worksteal

# Run tests with load balancing
pytest -n auto --dist=loadscope
```

#### Randomization
```bash
# Run tests in random order
pytest --random-order

# Run tests with fixed random seed
pytest --random-order-bucket=module --random-order-seed=42

# Run tests with specific randomization
pytest --random-order-bucket=module
pytest --random-order-bucket=package
pytest --random-order-bucket=global
```

#### Retry and Rerun
```bash
# Retry failed tests
pytest --reruns=3

# Retry failed tests with delay
pytest --reruns=3 --rerun-delay=1

# Rerun tests on failure
pytest --testmon

# Rerun tests with specific marker
pytest --testmon -m integration
```