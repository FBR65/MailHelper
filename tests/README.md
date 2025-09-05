# MailHelper Testsuite

Dieses Dokument beschreibt die Testsuite für das MailHelper-Projekt.

## Übersicht

Die Testsuite ist mit [pytest](https://pytest.org/) aufgebaut und deckt alle Kernmodule des MailHelper-Projekts ab. Die Tests sind modular aufgebaut und können einzeln oder in Gruppen ausgeführt werden.

## Teststruktur

```
tests/
├── conftest.py              # Globale Testkonfiguration und Fixtures
├── pytest.ini              # Pytest-Konfiguration
├── requirements-dev.txt     # Entwicklungabhängigkeiten
├── .coveragerc             # Code-Coverage-Konfiguration
├── .gitignore              # Git-Ignore für Testdateien
├── Makefile                # Makefile für Test-Automatisierung
├── test_core_*.py          # Tests für Core-Module
├── test_clustering_*.py    # Tests für Clustering-Module
├── test_exchange_*.py      # Tests für Exchange-Module
├── test_frontend_*.py      # Tests für Frontend-Module
├── test_llm_*.py           # Tests für LLM-Module
├── test_storage_*.py       # Tests für Storage-Module
├── test_plugin_*.py        # Tests für Plugin-System
└── test_integration.py     # Integrationstests
```

## Installation der Testabhängigkeiten

```bash
# Installiere Entwicklungabhängigkeiten
pip install -e ".[dev]"
pip install -r tests/requirements-dev.txt

# Oder verwende das Makefile
make install-dev
```

## Ausführung der Tests

### Alle Tests ausführen

```bash
# Alle Tests ausführen
pytest

# Oder mit Makefile
make test
```

### Spezifische Testkategorien

```bash
# Nur Unit-Tests
pytest -m "not integration and not slow"

# Nur Integrationstests
pytest -m integration

# Nur Langsame Tests
pytest -m slow

# Nur Smoke-Tests
pytest -m smoke
```

### Mit Coverage

```bash
# Tests mit Coverage ausführen
pytest --cov=src --cov-report=html --cov-report=term

# Oder mit Makefile
make test-coverage
```

### Paralleles Ausführen

```bash
# Tests parallel ausführen
pytest -n auto

# Oder mit Makefile
make test-parallel
```

## Testkonfiguration

### pytest.ini

Die `pytest.ini`-Datei enthält folgende Konfiguration:

```ini
[tool:pytest]
testpaths = tests
python_files = test_*.py, *_test.py
python_classes = Test*
python_functions = test_
addopts = 
    --cov=mailhelper
    --cov-report=term-missing
    --cov-report=html
    --cov-report=xml
    --strict-markers
    -v
```

### Coverage-Konfiguration

Die `.coveragerc`-Datei konfiguriert die Code-Coverage-Analyse:

```ini
[run]
source = src
omit = 
    */tests/*
    */test_*
    */__pycache__/*
    ...

[report]
exclude_lines =
    pragma: no cover
    def __repr__
    if self.debug:
    ...
```

## Testkategorien

### Unit Tests
- Testen einzelner Funktionen und Klassen isoliert
- Keine externen Abhängigkeiten
- Schnelle Ausführungszeit

### Integration Tests
- Testen der Interaktion zwischen Modulen
- Können externe Abhängigkeiten haben
- Langsamere Ausführungszeit

### Smoke Tests
- Grundlegende Funktionalitätstests
- Schnelle Überprüfung der Systemstabilität
- Werden bei CI/CD-Pipelines ausgeführt

### Slow Tests
- Tests mit langer Ausführungszeit
- Datenbankoperationen oder Netzwerkanfragen
- Können übersprungen werden mit `-m "not slow"`

### Benchmark Tests
- Performance-Tests
- Messung der Ausführungszeit
- Vergleich mit Benchmarks

## Testdaten

### Mock-Daten
Die Tests verwenden Mock-Daten für:
- E-Mails
- Exchange-Verbindungen
- Datenbanken
- Externe APIs

### Testfixtures
In `conftest.py` sind folgende Fixtures definiert:
- `tmp_path`: Temporäre Verzeichnisse für Tests
- `mock_config`: Mock-Konfiguration
- `mock_mail_service`: Mock-Mail-Service
- `mock_exchange_connector`: Mock-Exchange-Connector

## Testabdeckung

### Ziele
- Mindestens 80% Code-Coverage
- Vollständige Abdeckung kritischer Funktionen
- Integrationstests für alle Hauptkomponenten

### Berichte
- HTML-Bericht: `htmlcov/index.html`
- XML-Bericht: `xmlcov/coverage.xml`
- JSON-Bericht: `jsoncov/coverage.json`

## CI/CD Integration

### GitHub Actions
Die Tests werden in GitHub Actions automatisch ausgeführt:
- Bei jedem Push
- Bei Pull Requests
- Bei Tags

### Pipeline-Schritte
1. Linting: `make lint`
2. Typ-Prüfung: `make type-check`
3. Tests: `make test`
4. Coverage: `make test-coverage`
5. Build: `make build`

## Entwicklung von Tests

### Neue Tests schreiben
1. Erstelle eine Testdatei im `tests/`-Verzeichnis
2. Benenne die Datei mit `test_` Präfix
3. Verwende pytest-Konventionen
4. Füge Tests zu passenden Kategorien hinzu

### Best Practices
- Verwende descriptive Testnamen
- Halte Tests klein und fokussiert
- Verwende Mocks für externe Abhängigkeiten
- Schreibe sowohl positive als auch negative Tests
- Dokumentiere komplexe Testlogik

### Test-Struktur
```python
import pytest
from unittest.mock import Mock, patch
from mailhelper.core.config import Config

class TestConfig:
    def test_config_creation(self):
        """Test Konfigurationserstellung"""
        config = Config()
        assert config is not None
        
    def test_config_validation(self):
        """Test Konfigurationsvalidierung"""
        with pytest.raises(ValueError):
            Config(exchange={"access_type": "invalid"})
```

## Fehlerbehebung

### Häufige Probleme

1. **Importfehler**
   ```bash
   # Stelle sicher, dass das Paket installiert ist
   pip install -e .
   ```

2. **Coverage-Probleme**
   ```bash
   # Lösche alte Coverage-Daten
   coverage erase
   ```

3. **Mock-Probleme**
   ```bash
   # Überprüfe Mock-Konfiguration
   pytest --tb=short
   ```

### Debugging
```bash
# Detaillierte Ausgabe
pytest -v --tb=long

# Nur fehlerhafte Tests
pytest --lf

# Pause nach Fehler
pytest --pdb
```

## Performance

### Test-Optimierung
- Verwende Fixtures für gemeinsame Testdaten
- Mocke externe Abhängigkeiten
- Verwende parametrisierte Tests für ähnliche Testfälle
- Trenne langsame von schnellen Tests

### Parallelisierung
```bash
# Tests parallel ausführen
pytest -n auto

# Mit xdist
pytest -n auto --dist=worksteal
```

## Wartung

### Regelmäßige Aufgaben
- Überprüfe und aktualisiere Testabhängigkeiten
- Halte Tests mit dem Code synchron
- Überprüfe Coverage-Berichte
- Aktualisiere Dokumentation bei Änderungen

### Code-Qualität
- Führe Linting vor Tests aus
- Überprüfe Typ-Hinweise
- Halte Test-Code sauber und wartbar

## Lizenz

Diese Testsuite ist unter der gleichen Lizenz wie das MailHelper-Projekt lizenziert.