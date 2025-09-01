# MailHelper Plugin-Entwicklungsanleitung

## Inhaltsverzeichnis

1. [Übersicht](#übersicht)
2. [Plugin-Architektur](#plugin-architektur)
3. [Plugin-Typen](#plugin-typen)
4. [Plugin-Erstellung](#plugin-erstellung)
5. [Plugin-Konfiguration](#plugin-konfiguration)
6. [Plugin-Deployment](#plugin-deployment)
7. [Best Practices](#best-practices)
8. [Debugging](#debugging)
9. [Beispiele](#beispiele)

---

## Übersicht

MailHelper bietet ein flexibles Plugin-System, das es Entwicklern ermöglicht, die Funktionalität der Anwendung zu erweitern. Plugins können verschiedene Aspekte der Mail-Verarbeitung, Benachrichtigungen, Integrationen und mehr abdecken.

### Plugin-Vorteile

- **Modularität**: Funktionen können unabhängig voneinander entwickelt und gewartet werden
- **Erweiterbarkeit**: Neue Funktionen können ohne Kern-Code-Änderungen hinzugefügt werden
- **Wiederverwendbarkeit**: Plugins können zwischen verschiedenen Installationen geteilt werden
- **Isolation**: Fehler in einem Plugin beeinflussen nicht die gesamte Anwendung
- **Lifecycle-Management**: Plugins können dynamisch geladen, gestartet und gestoppt werden

---

## Plugin-Architektur

### Plugin-Basisklasse

Alle Plugins erben von der abstrakten Basisklasse `BasePlugin`:

```python
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field
from pathlib import Path

@dataclass
class PluginInfo:
    name: str
    version: str
    description: str
    author: str
    dependencies: List[str] = field(default_factory=list)
    entry_point: Optional[str] = None
    config_schema: Optional[Dict[str, Any]] = None
    enabled: bool = True
    priority: int = 0

class BasePlugin(ABC):
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        self.name = self.__class__.__name__
        self.enabled = True
        self.plugin_dir = Path(__file__).parent
    
    @abstractmethod
    def initialize(self) -> bool:
        """Initialisiert das Plugin. Gibt True bei Erfolg zurück."""
        pass
    
    @abstractmethod
    def execute(self, *args, **kwargs) -> Any:
        """Führt die Hauptlogik des Plugins aus."""
        pass
    
    def cleanup(self) -> None:
        """Räumt Ressourcen auf, wenn das Plugin deaktiviert wird."""
        pass
    
    def get_info(self) -> PluginInfo:
        """Gibt Informationen über das Plugin zurück."""
        return PluginInfo(
            name=self.name,
            version="1.0.0",
            description="Base plugin",
            author="Unknown",
        )
```

### Plugin-Manager

Der `PluginManager` verwaltet den Lebenszyklus aller Plugins:

```python
class PluginManager:
    def __init__(self, plugin_dir: Optional[Path] = None):
        self.plugin_dir = plugin_dir or Path(__file__).parent.parent / "plugins"
        self.plugins: Dict[str, BasePlugin] = {}
        self.plugin_configs: Dict[str, PluginConfig] = {}
        self.plugin_info: Dict[str, PluginInfo] = {}
        self.hooks: Dict[str, List[Callable]] = {}
    
    def _load_plugins(self) -> None:
        """Lädt alle Plugins aus dem Plugin-Verzeichnis."""
        # Implementierung des Plugin-Ladevorgangs
    
    def register_hook(self, hook_name: str, callback: Callable) -> None:
        """Registriert eine Callback-Funktion für einen Hook."""
    
    def execute_hook(self, hook_name: str, *args, **kwargs) -> List[Any]:
        """Führt alle Callbacks für einen Hook aus."""
```

---

## Plugin-Typen

### 1. MailProcessorPlugin

Verarbeitet Mails basierend auf verschiedenen Kriterien.

```python
from src.core.plugin_manager import MailProcessorPlugin

class MailAnalyzerPlugin(MailProcessorPlugin):
    def initialize(self) -> bool:
        # Initialisierung des Analyzers
        self.analyzer = SentimentAnalyzer()
        return True
    
    def process_mail(self, mail_data: Dict[str, Any]) -> Dict[str, Any]:
        # Mail analysieren
        sentiment = self.analyzer.analyze(mail_data['body'])
        
        # Ergebnisse hinzufügen
        mail_data['analysis'] = {
            'sentiment': sentiment,
            'keywords': self.extract_keywords(mail_data['body']),
            'urgency': self.calculate_urgency(mail_data)
        }
        
        return mail_data
```

### 2. NotificationPlugin

Sendet Benachrichtigungen bei verschiedenen Ereignissen.

```python
from src.core.plugin_manager import NotificationPlugin

class EmailNotificationPlugin(NotificationPlugin):
    def initialize(self) -> bool:
        # E-Mail-Client initialisieren
        self.email_client = SMTPClient(
            host=self.config.get('smtp_host'),
            port=self.config.get('smtp_port', 587)
        )
        return True
    
    def get_notification_channels(self) -> List[str]:
        return ['email', 'desktop']
    
    def send_notification(self, message: str, channel: str = 'email', **kwargs) -> bool:
        if channel == 'email':
            return self.send_email_notification(message, **kwargs)
        elif channel == 'desktop':
            return self.send_desktop_notification(message)
        return False
```

### 3. Hook-Plugin

Reagiert auf bestimmte Ereignisse im System.

```python
from src.core.plugin_manager import BasePlugin

class AutoArchivePlugin(BasePlugin):
    def initialize(self) -> bool:
        # Hook für neue Mails registrieren
        self.plugin_manager.register_hook('on_new_mail', self.handle_new_mail)
        return True
    
    def handle_new_mail(self, mail_data: Dict[str, Any]) -> None:
        # Automatisches Archivieren
        if self.should_archive(mail_data):
            self.archive_mail(mail_data)
    
    def should_archive(self, mail_data: Dict[str, Any]) -> bool:
        # Logik zur Entscheidung, ob Mail archiviert werden soll
        return (
            'archiv' in mail_data['subject'].lower() or
            'archiv' in mail_data['body'].lower()
        )
```

### 4. IntegrationPlugin

Integriert externe Dienste und APIs.

```python
from src.core.plugin_manager import BasePlugin

class SlackIntegrationPlugin(BasePlugin):
    def initialize(self) -> bool:
        # Slack-Client initialisieren
        self.slack_client = WebClient(token=self.config.get('slack_token'))
        return True
    
    def execute(self, *args, **kwargs) -> Any:
        # Slack-Nachricht senden
        message = kwargs.get('message', '')
        channel = kwargs.get('channel', '#general')
        
        return self.slack_client.chat_postMessage(
            channel=channel,
            text=message
        )
```

---

## Plugin-Erstellung

### Schritt 1: Plugin-Struktur erstellen

```
my_plugin/
├── __init__.py
├── plugin.py          # Haupt-Plugin-Datei
├── config.py          # Plugin-Konfiguration
├── utils.py           # Hilfsfunktionen
└── requirements.txt   # Plugin-spezifische Abhängigkeiten
```

### Schritt 2: Plugin-Klasse erstellen

```python
# my_plugin/plugin.py
from typing import Dict, Any, List
from src.core.plugin_manager import BasePlugin, PluginInfo

class MyPlugin(BasePlugin):
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config)
        self.initialized = False
    
    def initialize(self) -> bool:
        """Initialisiert das Plugin."""
        try:
            # Plugin-spezifische Initialisierung
            self.setup_database()
            self.load_config()
            self.initialized = True
            return True
        except Exception as e:
            print(f"Plugin-Initialisierung fehlgeschlagen: {e}")
            return False
    
    def execute(self, *args, **kwargs) -> Any:
        """Führt die Hauptlogik aus."""
        if not self.initialized:
            raise RuntimeError("Plugin nicht initialisiert")
        
        # Plugin-spezifische Logik
        action = kwargs.get('action')
        
        if action == 'analyze':
            return self.analyze_data(args[0])
        elif action == 'process':
            return self.process_data(args[0])
        else:
            raise ValueError(f"Unbekannte Aktion: {action}")
    
    def get_info(self) -> PluginInfo:
        """Gibt Plugin-Informationen zurück."""
        return PluginInfo(
            name="MyPlugin",
            version="1.0.0",
            description="Ein Beispiel-Plugin für MailHelper",
            author="Ihr Name",
            dependencies=[],
            config_schema=self.get_config_schema()
        )
    
    def get_config_schema(self) -> Dict[str, Any]:
        """Definiert das Schema für die Plugin-Konfiguration."""
        return {
            "type": "object",
            "properties": {
                "api_key": {
                    "type": "string",
                    "description": "API-Schlüssel für den externen Dienst"
                },
                "timeout": {
                    "type": "number",
                    "default": 30,
                    "description": "Timeout in Sekunden"
                },
                "enabled_features": {
                    "type": "array",
                    "items": {"type": "string"},
                    "default": ["feature1", "feature2"]
                }
            },
            "required": ["api_key"]
        }
    
    def validate_config(self, config: Dict[str, Any]) -> bool:
        """Validiert die Plugin-Konfiguration."""
        schema = self.get_config_schema()
        
        # Einfache Validierung
        if "api_key" not in config:
            return False
        
        if "timeout" in config and not isinstance(config["timeout"], (int, float)):
            return False
        
        return True
    
    def setup_database(self) -> None:
        """Richtet die Datenbankverbindung ein."""
        # Datenbank-Initialisierung
        pass
    
    def load_config(self) -> None:
        """Lädt die Plugin-Konfiguration."""
        # Konfigurationslade-Logik
        pass
    
    def analyze_data(self, data: Any) -> Dict[str, Any]:
        """Analysiert die übergebenen Daten."""
        # Analyse-Logik
        return {"result": "analysis_complete"}
    
    def process_data(self, data: Any) -> Dict[str, Any]:
        """Verarbeitet die übergebenen Daten."""
        # Verarbeitungs-Logik
        return {"result": "processing_complete"}
```

### Schritt 3: Plugin-Konfiguration

```python
# my_plugin/config.py
from typing import Dict, Any
import json

class PluginConfig:
    def __init__(self, config_file: str = "config.json"):
        self.config_file = config_file
        self.config = self.load_config()
    
    def load_config(self) -> Dict[str, Any]:
        """Lädt die Konfiguration aus der Datei."""
        try:
            with open(self.config_file, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            return self.get_default_config()
    
    def save_config(self) -> None:
        """Speichert die Konfiguration in der Datei."""
        with open(self.config_file, 'w') as f:
            json.dump(self.config, f, indent=2)
    
    def get_default_config(self) -> Dict[str, Any]:
        """Gibt die Standardkonfiguration zurück."""
        return {
            "api_key": "",
            "timeout": 30,
            "enabled_features": ["feature1", "feature2"]
        }
    
    def get(self, key: str, default: Any = None) -> Any:
        """Gibt einen Konfigurationswert zurück."""
        return self.config.get(key, default)
    
    def set(self, key: str, value: Any) -> None:
        """Setzt einen Konfigurationswert."""
        self.config[key] = value
        self.save_config()
```

### Schritt 4: Hilfsfunktionen

```python
# my_plugin/utils.py
import re
from typing import List, Dict, Any
from datetime import datetime

def extract_keywords(text: str, max_keywords: int = 10) -> List[str]:
    """Extrahiert Schlüsselwörter aus Text."""
    # Einfache Schlüsselwort-Extraktion
    words = re.findall(r'\b\w+\b', text.lower())
    word_freq = {}
    
    for word in words:
        if len(word) > 3:  # Nur Wörter mit mehr als 3 Buchstaben
            word_freq[word] = word_freq.get(word, 0) + 1
    
    # Sortieren und Top-Schlüsselwörter zurückgeben
    sorted_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)
    return [word for word, freq in sorted_words[:max_keywords]]

def format_date(date: datetime) -> str:
    """Formatiert ein Datum als String."""
    return date.strftime("%Y-%m-%d %H:%M:%S")

def validate_email(email: str) -> bool:
    """Validiert eine E-Mail-Adresse."""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None
```

### Schritt 5: Plugin-Registrierung

```python
# my_plugin/__init__.py
from .plugin import MyPlugin

__all__ = ['MyPlugin']

# Plugin-Instanz erstellen
plugin_instance = MyPlugin()
```

---

## Plugin-Konfiguration

### Konfigurationsdatei

Plugins können ihre eigene Konfigurationsdatei haben:

```json
{
  "api_key": "your-api-key-here",
  "timeout": 30,
  "enabled_features": ["feature1", "feature2"],
  "settings": {
    "auto_save": true,
    "max_results": 100
  }
}
```

### Konfigurations-Management

```python
class ConfigurablePlugin(BasePlugin):
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config)
        self.plugin_config = self.load_plugin_config()
    
    def load_plugin_config(self) -> Dict[str, Any]:
        """Lädt die Plugin-spezifische Konfiguration."""
        config_path = self.plugin_dir / "config.json"
        
        try:
            with open(config_path, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            return self.get_default_config()
    
    def save_plugin_config(self) -> None:
        """Speichert die Plugin-Konfiguration."""
        config_path = self.plugin_dir / "config.json"
        
        with open(config_path, 'w') as f:
            json.dump(self.plugin_config, f, indent=2)
    
    def get_default_config(self) -> Dict[str, Any]:
        """Gibt die Standardkonfiguration zurück."""
        return {
            "enabled": True,
            "settings": {
                "auto_save": True,
                "max_results": 100
            }
        }
```

### Konfigurations-Validierung

```python
from pydantic import BaseModel, validator

class PluginSettings(BaseModel):
    api_key: str
    timeout: int = 30
    max_results: int = 100
    enabled_features: List[str] = []
    
    @validator('timeout')
    def validate_timeout(cls, v):
        if v <= 0:
            raise ValueError('Timeout muss größer als 0 sein')
        return v
    
    @validator('max_results')
    def validate_max_results(cls, v):
        if v <= 0 or v > 1000:
            raise ValueError('max_results muss zwischen 1 und 1000 liegen')
        return v

class ValidatedPlugin(BasePlugin):
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config)
        self.settings = self.validate_and_load_config()
    
    def validate_and_load_config(self) -> PluginSettings:
        """Validiert und lädt die Konfiguration."""
        try:
            return PluginSettings(**self.config)
        except Exception as e:
            print(f"Konfigurationsfehler: {e}")
            return PluginSettings()
```

---

## Plugin-Deployment

### Plugin-Installation

#### Methode 1: Manuelle Installation

```bash
# Plugin-Verzeichnis erstellen
mkdir -p ~/.mailhelper/plugins

# Plugin kopieren
cp -r my_plugin ~/.mailhelper/plugins/

# Plugin aktivieren in config.toml
[plugins]
my_plugin = { enabled = true, priority = 10 }
```

#### Methode 2: Über die Weboberfläche

1. Öffnen Sie die MailHelper-Oberfläche
2. Gehen Sie zum Tab "Plugins"
3. Klicken Sie auf "Plugin installieren"
4. Wählen Sie die Plugin-Datei aus
5. Konfigurieren Sie das Plugin
6. Aktivieren Sie das Plugin

#### Methode 3: Über die CLI

```bash
# Plugin installieren
mailhelper plugin install my_plugin.zip

# Plugin aktivieren
mailhelper plugin enable my_plugin

# Plugin deaktivieren
mailhelper plugin disable my_plugin

# Plugin deinstallieren
mailhelper plugin uninstall my_plugin
```

### Plugin-Abhängigkeiten

```python
# requirements.txt
requests>=2.25.0
pandas>=1.3.0
numpy>=1.21.0

# setup.py
from setuptools import setup, find_packages

setup(
    name="my_plugin",
    version="1.0.0",
    packages=find_packages(),
    install_requires=[
        "requests>=2.25.0",
        "pandas>=1.3.0",
        "numpy>=1.21.0"
    ],
    entry_points={
        "mailhelper.plugins": [
            "my_plugin = my_plugin:MyPlugin"
        ]
    }
)
```

### Plugin-Paketierung

```bash
# Plugin als Wheel packen
python setup.py bdist_wheel

# Plugin als Tarball packen
python setup.py sdist

# Installation des Pakets
pip install dist/my_plugin-1.0.0-py3-none-any.whl
```

---

## Best Practices

### 1. Plugin-Struktur

```
mein_plugin/
├── __init__.py          # Plugin-Export
├── plugin.py            # Haupt-Plugin-Logik
├── models.py            # Datenmodelle
├── services.py          # Dienste und APIs
├── utils.py             # Hilfsfunktionen
├── config.py            # Konfigurationsmanagement
├── requirements.txt     # Abhängigkeiten
├── setup.py             # Paketkonfiguration
├── README.md            # Plugin-Dokumentation
└── tests/               # Tests
    ├── __init__.py
    ├── test_plugin.py
    └── test_utils.py
```

### 2. Fehlerbehandlung

```python
class RobustPlugin(BasePlugin):
    def execute(self, *args, **kwargs) -> Any:
        try:
            # Hauptlogik
            return self.safe_execute(*args, **kwargs)
        except Exception as e:
            # Fehler protokollieren
            self.logger.error(f"Plugin-Fehler: {e}")
            
            # Fehler an Hook weiterleiten
            self.plugin_manager.execute_hook('on_plugin_error', {
                'plugin': self.name,
                'error': str(e),
                'args': args,
                'kwargs': kwargs
            })
            
            raise
    
    def safe_execute(self, *args, **kwargs) -> Any:
        """Sichere Ausführung der Plugin-Logik."""
        # Implementierung
        pass
```

### 3. Logging

```python
import logging
from src.core.logging_config import get_logger

class LoggingPlugin(BasePlugin):
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config)
        self.logger = get_logger(f"plugins.{self.name}")
    
    def execute(self, *args, **kwargs) -> Any:
        self.logger.info(f"Plugin {self.name} wird ausgeführt")
        
        try:
            result = self.do_execute(*args, **kwargs)
            self.logger.info(f"Plugin {self.name} erfolgreich abgeschlossen")
            return result
        except Exception as e:
            self.logger.error(f"Plugin {self.name} fehlgeschlagen: {e}")
            raise
    
    def do_execute(self, *args, **kwargs) -> Any:
        """Tatsächliche Ausführungslogik."""
        pass
```

### 4. Performance-Optimierung

```python
class PerformancePlugin(BasePlugin):
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config)
        self.cache = {}
        self.cache_ttl = config.get('cache_ttl', 3600)
    
    def execute(self, *args, **kwargs) -> Any:
        # Cache-Check
        cache_key = self.get_cache_key(*args, **kwargs)
        
        if cache_key in self.cache:
            cached_result, timestamp = self.cache[cache_key]
            
            # Prüfen, ob Cache noch gültig ist
            if time.time() - timestamp < self.cache_ttl:
                self.logger.debug("Cache-Treffer")
                return cached_result
        
        # Neue Berechnung
        result = self.compute_result(*args, **kwargs)
        
        # Im Cache speichern
        self.cache[cache_key] = (result, time.time())
        
        return result
    
    def get_cache_key(self, *args, **kwargs) -> str:
        """Erstellt einen eindeutigen Cache-Key."""
        import hashlib
        key_str = f"{args}-{kwargs}"
        return hashlib.md5(key_str.encode()).hexdigest()
```

### 5. Testing

```python
import unittest
from unittest.mock import Mock, patch
from my_plugin import MyPlugin

class TestMyPlugin(unittest.TestCase):
    def setUp(self):
        self.plugin = MyPlugin()
    
    def test_initialization(self):
        """Testet die Plugin-Initialisierung."""
        result = self.plugin.initialize()
        self.assertTrue(result)
    
    def test_execution(self):
        """Testet die Plugin-Ausführung."""
        test_data = {"test": "data"}
        result = self.plugin.execute("analyze", data=test_data)
        self.assertIn("result", result)
    
    def test_config_validation(self):
        """Testet die Konfigurationsvalidierung."""
        valid_config = {"api_key": "test-key"}
        invalid_config = {"api_key": ""}
        
        self.assertTrue(self.plugin.validate_config(valid_config))
        self.assertFalse(self.plugin.validate_config(invalid_config))
    
    @patch('my_plugin.external_api.call')
    def test_external_api_call(self, mock_call):
        """Testet externe API-Aufrufe."""
        mock_call.return_value = {"success": True}
        
        result = self.plugin.execute("external_call", endpoint="test")
        
        mock_call.assert_called_once_with("test")
        self.assertEqual(result, {"success": True})

if __name__ == '__main__':
    unittest.main()
```

### 6. Versionierung

```python
# Versionierung im Plugin
__version__ = "1.0.0"

class VersionedPlugin(BasePlugin):
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config)
        self.version = __version__
    
    def get_info(self) -> PluginInfo:
        info = super().get_info()
        info.version = self.version
        return info
    
    def check_compatibility(self, app_version: str) -> bool:
        """Prüft die Kompatibilität mit der App-Version."""
        # Einfache Versionskompatibilitätsprüfung
        return self.is_compatible_version(app_version)
    
    def is_compatible_version(self, app_version: str) -> bool:
        """Prüft, ob die Version kompatibel ist."""
        # Implementierung der Versionsprüfung
        return True
```

---

## Debugging

### Debug-Modus aktivieren

```python
class DebugPlugin(BasePlugin):
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config)
        self.debug_mode = config.get('debug', False)
        self.logger = get_logger(f"plugins.{self.name}")
    
    def execute(self, *args, **kwargs) -> Any:
        if self.debug_mode:
            self.logger.debug(f"Plugin-Aufruf mit args={args}, kwargs={kwargs}")
        
        try:
            result = self.do_execute(*args, **kwargs)
            
            if self.debug_mode:
                self.logger.debug(f"Plugin-Ergebnis: {result}")
            
            return result
        except Exception as e:
            self.logger.error(f"Plugin-Fehler: {e}")
            if self.debug_mode:
                import traceback
                self.logger.debug(traceback.format_exc())
            raise
```

### Debug-Informationen sammeln

```python
class DebugInfoPlugin(BasePlugin):
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config)
        self.debug_info = {
            'initialization_time': None,
            'execution_times': [],
            'call_count': 0,
            'errors': []
        }
    
    def initialize(self) -> bool:
        import time
        start_time = time.time()
        
        result = super().initialize()
        
        self.debug_info['initialization_time'] = time.time() - start_time
        return result
    
    def execute(self, *args, **kwargs) -> Any:
        import time
        start_time = time.time()
        self.debug_info['call_count'] += 1
        
        try:
            result = super().execute(*args, **kwargs)
            execution_time = time.time() - start_time
            self.debug_info['execution_times'].append(execution_time)
            return result
        except Exception as e:
            self.debug_info['errors'].append(str(e))
            raise
    
    def get_debug_info(self) -> Dict[str, Any]:
        """Gibt Debug-Informationen zurück."""
        return self.debug_info.copy()
```

### Logging für Debugging

```python
import logging

# Logging-Konfiguration für Plugins
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('plugin_debug.log'),
        logging.StreamHandler()
    ]
)

class LoggingPlugin(BasePlugin):
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config)
        self.logger = logging.getLogger(f"plugins.{self.name}")
    
    def execute(self, *args, **kwargs) -> Any:
        self.logger.info(f"Starte Plugin {self.name}")
        
        try:
            result = self.do_execute(*args, **kwargs)
            self.logger.info(f"Plugin {self.name} erfolgreich")
            return result
        except Exception as e:
            self.logger.error(f"Plugin {self.name} fehlgeschlagen: {e}")
            raise
```

---

## Beispiele

### Beispiel 1: Mail-Analyzer Plugin

```python
# mail_analyzer_plugin.py
from typing import Dict, Any, List
from src.core.plugin_manager import MailProcessorPlugin, PluginInfo
import re
from collections import Counter

class MailAnalyzerPlugin(MailProcessorPlugin):
    def initialize(self) -> bool:
        # Initialisiere den Analyzer
        self.stop_words = self.load_stop_words()
        return True
    
    def process_mail(self, mail_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analysiert eine Mail und extrahiert Informationen."""
        
        # Text vorbereiten
        text = f"{mail_data.get('subject', '')} {mail_data.get('body', '')}"
        
        # Sentiment-Analyse
        sentiment = self.analyze_sentiment(text)
        
        # Schlüsselwörter extrahieren
        keywords = self.extract_keywords(text)
        
        # Dringlichkeit berechnen
        urgency = self.calculate_urgency(mail_data)
        
        # Kategorien zuweisen
        categories = self.categorize_mail(mail_data)
        
        # Ergebnisse hinzufügen
        mail_data['analysis'] = {
            'sentiment': sentiment,
            'keywords': keywords,
            'urgency': urgency,
            'categories': categories,
            'word_count': len(text.split()),
            'reading_time': self.calculate_reading_time(text)
        }
        
        return mail_data
    
    def analyze_sentiment(self, text: str) -> str:
        """Analysiert das Sentiment des Textes."""
        # Einfache Sentiment-Analyse
        positive_words = ['gut', 'super', 'toll', 'fantastisch', 'ausgezeichnet']
        negative_words = ['schlecht', 'schlimm', 'furchtbar', 'enttäuschend', 'problem']
        
        text_lower = text.lower()
        positive_count = sum(1 for word in positive_words if word in text_lower)
        negative_count = sum(1 for word in negative_words if word in text_lower)
        
        if positive_count > negative_count:
            return 'positive'
        elif negative_count > positive_count:
            return 'negative'
        else:
            return 'neutral'
    
    def extract_keywords(self, text: str, max_keywords: int = 10) -> List[str]:
        """Extrahiert Schlüsselwörter aus dem Text."""
        # Text bereinigen
        text = re.sub(r'[^\w\s]', '', text.lower())
        words = text.split()
        
        # Stop-Wörter entfernen
        words = [word for word in words if word not in self.stop_words and len(word) > 3]
        
        # Häufigkeit zählen
        word_freq = Counter(words)
        
        # Top-Schlüsselwörter zurückgeben
        return [word for word, freq in word_freq.most_common(max_keywords)]
    
    def calculate_urgency(self, mail_data: Dict[str, Any]) -> str:
        """Berechnet die Dringlichkeit einer Mail."""
        subject = mail_data.get('subject', '').lower()
        body = mail_data.get('body', '').lower()
        
        # Dringlichkeitssignale
        urgent_keywords = ['sofort', 'dringend', 'eilt', 'umgehend', 'heute']
        high_priority_keywords = ['wichtig', 'entscheidung', 'angebot', 'rechnung']
        
        has_urgent_keywords = any(keyword in subject or keyword in body 
                                for keyword in urgent_keywords)
        has_high_priority = any(keyword in subject or keyword in body 
                              for keyword in high_priority_keywords)
        
        if has_urgent_keywords:
            return 'sehr_dringend'
        elif has_high_priority:
            return 'dringend'
        else:
            return 'normal'
    
    def categorize_mail(self, mail_data: Dict[str, Any]) -> List[str]:
        """Kategorisiert eine Mail."""
        subject = mail_data.get('subject', '').lower()
        body = mail_data.get('body', '').lower()
        
        categories = []
        
        # Kategorien basierend auf Schlüsselwörtern
        category_keywords = {
            'angebot': ['angebot', 'preis', 'kosten', 'konditionen'],
            'rechnung': ['rechnung', 'invoice', 'zahlung', 'betrag'],
            'frage': ['frage', 'anfrage', 'information', 'details'],
            'beschwerde': ['beschwerde', 'problem', 'fehler', 'mangel'],
            'termin': ['termin', 'verabredung', 'meeting', 'datum'],
            'vertrag': ['vertrag', 'vereinbarung', 'unterzeichnen', 'dokument']
        }
        
        for category, keywords in category_keywords.items():
            if any(keyword in subject or keyword in body for keyword in keywords):
                categories.append(category)
        
        return categories if categories else ['sonstiges']
    
    def calculate_reading_time(self, text: str) -> int:
        """Berechnet die geschätzte Lesezeit in Minuten."""
        words_per_minute = 200
        word_count = len(text.split())
        return max(1, round(word_count / words_per_minute))
    
    def load_stop_words(self) -> set:
        """Lädt Stop-Wörter."""
        return {
            'der', 'die', 'das', 'und', 'oder', 'aber', 'mit', 'ohne', 'bei',
            'aus', 'zu', 'für', 'an', 'auf', 'in', 'im', 'am', 'von', 'bis'
        }
    
    def get_info(self) -> PluginInfo:
        return PluginInfo(
            name="MailAnalyzer",
            version="1.0.0",
            description="Analysiert Mails und extrahiert Sentiment, Schlüsselwörter und Kategorien",
            author="MailHelper Team",
            dependencies=[]
        )
```

### Beispiel 2: Auto-Responder Plugin

```python
# auto_responder_plugin.py
from typing import Dict, Any, List
from src.core.plugin_manager import MailProcessorPlugin, PluginInfo
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

class AutoResponderPlugin(MailProcessorPlugin):
    def initialize(self) -> bool:
        # Lade Antwortvorlagen
        self.response_templates = self.load_response_templates()
        return True
    
    def process_mail(self, mail_data: Dict[str, Any]) -> Dict[str, Any]:
        """Verarbeitet eine Mail und sendet automatische Antworten."""
        
        # Prüfen, ob automatische Antwort gesendet werden soll
        if self.should_respond(mail_data):
            response = self.generate_response(mail_data)
            
            # Antwort senden
            self.send_response(mail_data, response)
            
            # Markiere, dass Antwort gesendet wurde
            mail_data['auto_response_sent'] = True
            mail_data['auto_response_content'] = response
        
        return mail_data
    
    def should_respond(self, mail_data: Dict[str, Any]) -> bool:
        """Entscheidet, ob eine automatische Antwort gesendet werden soll."""
        # Prüfen, ob bereits geantwortet wurde
        if mail_data.get('auto_response_sent'):
            return False
        
        # Prüfen, ob es sich um eine eingehende Mail handelt
        if not mail_data.get('incoming', True):
            return False
        
        # Prüfen, ob der Absender in der Whitelist ist
        sender = mail_data.get('sender', {}).get('email', '')
        if not self.is_sender_whitelisted(sender):
            return False
        
        # Prüfen, ob der Betreff bestimmte Schlüsselwörter enthält
        subject = mail_data.get('subject', '').lower()
        response_triggers = [
            'anfrage', 'frage', 'angebot', 'termin', 'verfügbarkeit'
        ]
        
        return any(trigger in subject for trigger in response_triggers)
    
    def generate_response(self, mail_data: Dict[str, Any]) -> str:
        """Generiert eine automatische Antwort."""
        subject = mail_data.get('subject', '').lower()
        body = mail_data.get('body', '').lower()
        
        # Bestimme die passende Antwortvorlage
        template = self.select_template(subject, body)
        
        # Ersetze Platzhalter
        response = template.format(
            sender_name=mail_data.get('sender', {}).get('name', ''),
            sender_email=mail_data.get('sender', {}).get('email', ''),
            subject=mail_data.get('subject', ''),
            date=mail_data.get('date', '')
        )
        
        return response
    
    def select_template(self, subject: str, body: str) -> str:
        """Wählt die passende Antwortvorlage aus."""
        # Vorlagen basierend auf Schlüsselwörtern
        template_keywords = {
            'anfrage': self.response_templates['anfrage'],
            'frage': self.response_templates['frage'],
            'angebot': self.response_templates['angebot'],
            'termin': self.response_templates['termin']
        }
        
        for keyword, template in template_keywords.items():
            if keyword in subject or keyword in body:
                return template
        
        # Standardvorlage
        return self.response_templates['default']
    
    def send_response(self, mail_data: Dict[str, Any], response: str) -> bool:
        """Sendet die automatische Antwort."""
        try:
            # E-Mail-Setup
            msg = MIMEMultipart()
            msg['From'] = self.config.get('from_email')
            msg['To'] = mail_data.get('sender', {}).get('email', '')
            msg['Subject'] = f"Re: {mail_data.get('subject', '')}"
            msg['Reply-To'] = self.config.get('reply_to', self.config.get('from_email'))
            
            # Antwortinhalt hinzufügen
            msg.attach(MIMEText(response, 'plain', 'utf-8'))
            
            # E-Mail senden
            with smtplib.SMTP(
                self.config.get('smtp_host'),
                self.config.get('smtp_port', 587)
            ) as server:
                server.starttls()
                server.login(
                    self.config.get('smtp_username'),
                    self.config.get('smtp_password')
                )
                server.send_message(msg)
            
            return True
        
        except Exception as e:
            print(f"Fehler beim Senden der Antwort: {e}")
            return False
    
    def load_response_templates(self) -> Dict[str, str]:
        """Lädt die Antwortvorlagen."""
        return {
            'anfrage': """
Sehr geehrte/r {sender_name},

vielen Dank für Ihre Anfrage vom {date}. Wir haben Ihre Anfrage erhalten und werden uns in Kürze bei Ihnen melden.

Mit freundlichen Grüßen
Ihr MailHelper-Team
""",
            'frage': """
Hallo {sender_name},

vielen Dank für Ihre Frage. Wir prüfen Ihre Anfrage und melden uns umgehend bei Ihnen.

Für weitere Fragen stehen wir Ihnen gerne zur Verfügung.

Mit freundlichen Grüßen
Ihr MailHelper-Team
""",
            'angebot': """
Sehr geehrte/r {sender_name},

vielen Dank für Ihr Interesse an unseren Angeboten. Wir erstellen Ihnen gerne ein individuelles Angebot.

Bitte haben Sie etwas Geduld, wir bearbeiten Ihre Anfrage schnellstmöglich.

Mit freundlichen Grüßen
Ihr MailHelper-Team
""",
            'termin': """
Guten Tag {sender_name},

vielen Dank für Ihre Anfrage bezüglich eines Termins. Wir prüfen die Verfügbarkeit und melden uns umgehend bei Ihnen.

Für Terminabsprufen können Sie uns auch telefonisch erreichen.

Mit freundlichen Grüßen
Ihr MailHelper-Team
""",
            'default': """
Sehr geehrte/r {sender_name},

vielen Dank für Ihre Nachricht. Wir haben Ihre E-Mail erhalten und werden uns in Kürze bei Ihnen melden.

Für dringende Anfragen können Sie uns auch telefonisch erreichen.

Mit freundlichen Grüßen
Ihr MailHelper-Team
"""
        }
    
    def is_sender_whitelisted(self, sender_email: str) -> bool:
        """Prüft, ob der Absender in der Whitelist ist."""
        whitelist = self.config.get('whitelist', [])
        return sender_email in whitelist
    
    def get_info(self) -> PluginInfo:
        return PluginInfo(
            name="AutoResponder",
            version="1.0.0",
            description="Sendet automatische Antworten auf eingehende Mails",
            author="MailHelper Team",
            dependencies=[]
        )
```

### Beispiel 3: Integration Plugin für Slack

```python
# slack_integration_plugin.py
from typing import Dict, Any, List
from src.core.plugin_manager import BasePlugin, PluginInfo
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError

class SlackIntegrationPlugin(BasePlugin):
    def initialize(self) -> bool:
        # Slack-Client initialisieren
        self.slack_client = WebClient(
            token=self.config.get('slack_token'),
            timeout=self.config.get('timeout', 30)
        )
        
        # Test-Verbindung herstellen
        try:
            self.slack_client.auth_test()
            return True
        except SlackApiError as e:
            print(f"Slack-Verbindung fehlgeschlagen: {e}")
            return False
    
    def execute(self, *args, **kwargs) -> Any:
        """Führt die Slack-Integration aus."""
        action = kwargs.get('action')
        
        if action == 'send_message':
            return self.send_message(**kwargs)
        elif action == 'send_notification':
            return self.send_notification(**kwargs)
        elif action == 'create_channel':
            return self.create_channel(**kwargs)
        elif action == 'get_channel_info':
            return self.get_channel_info(**kwargs)
        else:
            raise ValueError(f"Unbekannte Aktion: {action}")
    
    def send_message(self, channel: str, text: str, **kwargs) -> Dict[str, Any]:
        """Sendet eine Nachricht an einen Slack-Kanal."""
        try:
            result = self.slack_client.chat_postMessage(
                channel=channel,
                text=text,
                **kwargs
            )
            return {'success': True, 'message_ts': result['ts']}
        except SlackApiError as e:
            return {'success': False, 'error': str(e)}
    
    def send_notification(self, message: str, channel: str = '#general', 
                         username: str = 'MailHelper', **kwargs) -> Dict[str, Any]:
        """Sendet eine Benachrichtigung an Slack."""
        # Nachricht formatieren
        formatted_message = f":email: *MailHelper-Benachrichtigung*\n{message}"
        
        return self.send_message(
            channel=channel,
            text=formatted_message,
            username=username,
            **kwargs
        )
    
    def create_channel(self, name: str, **kwargs) -> Dict[str, Any]:
        """Erstellt einen neuen Slack-Kanal."""
        try:
            result = self.slack_client.conversations_create(
                name=name,
                **kwargs
            )
            return {
                'success': True,
                'channel_id': result['channel']['id'],
                'channel_name': result['channel']['name']
            }
        except SlackApiError as e:
            return {'success': False, 'error': str(e)}
    
    def get_channel_info(self, channel_id: str) -> Dict[str, Any]:
        """Ruft Informationen über einen Kanal ab."""
        try:
            result = self.slack_client.conversations_info(channel=channel_id)
            return {
                'success': True,
                'channel': result['channel']
            }
        except SlackApiError as e:
            return {'success': False, 'error': str(e)}
    
    def get_info(self) -> PluginInfo:
        return PluginInfo(
            name="SlackIntegration",
            version="1.0.0",
            description="Integriert Slack für Benachrichtigungen und Nachrichten",
            author="MailHelper Team",
            dependencies=["slack-sdk>=3.0.0"]
        )
```

---

## Fazit

Das Plugin-System von MailHelper bietet eine leistungsstarke Möglichkeit, die Anwendung zu erweitern und an individuelle Anforderungen anzupassen. Mit den bereitgestellten Werkzeugen und Best Practices können Entwickler robuste, wartbare und effiziente Plugins erstellen.

### Wichtige Punkte

- **Modularität**: Plugins sollten lose gekoppelt und leicht austauschbar sein
- **Fehlerbehandlung**: Ausnahmen sollten ordnungsgemäß behandelt werden
- **Logging**: Ausführliches Logging erleichtert das Debugging
- **Testing**: Plugins sollten gründlich getestet werden
- **Dokumentation**: Klare Dokumentation ist essenziell für die Wartung

### Weiterführende Ressourcen

- [MailHelper API-Dokumentation](API.md)
- [MailHelper Installationsanleitung](INSTALL.md)
- [MailHelper GitHub Repository](https://github.com/mailhelper/mailhelper)
- [Slack SDK Dokumentation](https://slack.dev/python-slack-sdk/)
- [Python Plugin Development Guide](https://packaging.python.org/guides/creating-and-discovering-plugins/)

Bei Fragen oder Problemen wenden Sie sich bitte an die MailHelper-Community oder erstellen Sie ein Issue im GitHub-Repository.