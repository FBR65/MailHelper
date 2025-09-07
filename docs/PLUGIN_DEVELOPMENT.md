
# MailHelper - Plugin-Entwicklung

## Inhaltsverzeichnis

- [Übersicht](#übersicht)
- [Plugin-Architektur](#plugin-architektur)
- [Plugin-Typen](#plugin-typen)
- [Plugin-Erstellung](#plugin-erstellung)
- [Plugin-Konfiguration](#plugin-konfiguration)
- [Plugin-Deployment](#plugin-deployment)
- [Best Practices](#best-practices)
- [Debugging](#debugging)
- [Beispiele](#beispiele)

## Übersicht

MailHelper bietet ein flexibles und erweiterbares Plugin-System, das es Entwicklern ermöglicht, die Funktionalität der Anwendung zu erweitern und an individuelle Anforderungen anzupassen. Plugins können verschiedene Aspekte der Mail-Verarbeitung, Benachrichtigungen, Integrationen und Automatisierung abdecken.

## Plugin-Architektur

### Plugin-Manager

Der [`PluginManager`](src/core/plugin_manager.py:77) ist zentral für das Plugin-System verantwortlich:

```python
from src.core.plugin_manager import PluginManager

# Plugin-Manager initialisieren
plugin_manager = PluginManager()

# Plugins laden
plugin_manager.load_plugins()

# Plugin ausführen
result = plugin_manager.execute_plugin("plugin_name", *args, **kwargs)
```

### Plugin-Lifecycle

Plugins durchlaufen einen definierten Lebenszyklus:

1. **Discovery**: Plugins werden im Plugin-Verzeichnis gefunden
2. **Loading**: Plugins werden geladen und instanziiert
3. **Initialization**: Plugins werden initialisiert (`initialize()`)
4. **Execution**: Plugins werden ausgeführt (`execute()`)
5. **Cleanup**: Plugins werden bereinigt (`cleanup()`)
6. **Unloading**: Plugins werden entladen

### Plugin-Verzeichnis

Standardmäßig befindet sich das Plugin-Verzeichnis im `plugins/`-Ordner:

```
mailhelper/
├── plugins/
│   ├── __init__.py
│   ├── example_plugin.py
│   ├── mail_analyzer.py
│   └── notification_plugin.py
├── src/
│   └── core/
│       └── plugin_manager.py
└── config/
    └── default.toml
```

## Plugin-Typen

### BasePlugin

Die Basisklasse für alle Plugins:

```python
from src.core.plugin_manager import BasePlugin, PluginInfo

class MyPlugin(BasePlugin):
    def initialize(self) -> bool:
        """Initialisiert das Plugin"""
        return True
    
    def execute(self, *args, **kwargs) -> Any:
        """Führt die Hauptlogik des Plugins aus"""
        return {"result": "success"}
    
    def cleanup(self) -> None:
        """Räumt Ressourcen auf"""
        pass
    
    def get_info(self) -> PluginInfo:
        """Gibt Plugin-Informationen zurück"""
        return PluginInfo(
            name="MyPlugin",
            version="1.0.0",
            description="Mein Plugin",
            author="Mein Name",
            dependencies=[]
        )
```

### MailProcessorPlugin

Plugins zur Verarbeitung von Mails:

```python
from src.core.plugin_manager import MailProcessorPlugin

class MailAnalyzerPlugin(MailProcessorPlugin):
    def process_mail(self, mail_data: Dict[str, Any]) -> Dict[str, Any]:
        """Verarbeitet eine einzelne Mail"""
        # Mail-Analyse durchführen
        analysis = self.analyze_mail(mail_data)
        
        # Analyse-Ergebnisse hinzufügen
        mail_data["analysis"] = analysis
        
        return mail_data
    
    def process_mails(self, mails: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Verarbeitet eine Liste von Mails"""
        processed_mails = []
        
        for mail in mails:
            processed_mail = self.process_mail(mail)
            processed_mails.append(processed_mail)
        
        return processed_mails
```

### NotificationPlugin

Plugins zur Benachrichtigung:

```python
from src.core.plugin_manager import NotificationPlugin

class EmailNotificationPlugin(NotificationPlugin):
    def send_notification(self, message: str, **kwargs) -> bool:
        """Sendet eine Benachrichtigung per E-Mail"""
        try:
            # E-Mail-Logik
            self.send_email(message, **kwargs)
            return True
        except Exception as e:
            self.logger.error(f"Failed to send notification: {e}")
            return False
    
    def send_bulk_notification(self, messages: List[str], **kwargs) -> List[bool]:
        """Sendet mehrere Benachrichtigungen"""
        results = []
        
        for message in messages:
            result = self.send_notification(message, **kwargs)
            results.append(result)
        
        return results
```

### HookPlugin

Plugins, die auf Systemereignisse reagieren:

```python
from src.core.plugin_manager import HookPlugin

class LoggingHookPlugin(HookPlugin):
    def on_mail_received(self, mail_data: Dict[str, Any]) -> None:
        """Wird aufgerufen, wenn eine Mail empfangen wird"""
        self.logger.info(f"Mail received: {mail_data['subject']}")
    
    def on_mail_processed(self, mail_data: Dict[str, Any]) -> None:
        """Wird aufgerufen, wenn eine Mail verarbeitet wurde"""
        self.logger.info(f"Mail processed: {mail_data['subject']}")
    
    def on_clustering_completed(self, clusters: Dict[str, Any]) -> None:
        """Wird aufgerufen, wenn Clustering abgeschlossen ist"""
        self.logger.info(f"Clustering completed: {len(clusters)} clusters")
```

### IntegrationPlugin

Plugins zur Integration externer Dienste:

```python
from src.core.plugin_manager import IntegrationPlugin

class SlackIntegrationPlugin(IntegrationPlugin):
    def connect(self) -> bool:
        """Stellt Verbindung zu Slack her"""
        try:
            self.slack_client = WebClient(token=self.config.get("slack_token"))
            return True
        except Exception as e:
            self.logger.error(f"Failed to connect to Slack: {e}")
            return False
    
    def send_message(self, channel: str, message: str) -> bool:
        """Sendet eine Nachricht an Slack"""
        try:
            self.slack_client.chat_postMessage(channel=channel, text=message)
            return True
        except Exception as e:
            self.logger.error(f"Failed to send message: {e}")
            return False
```

## Plugin-Erstellung

### Schritt-für-Schritt-Anleitung

#### 1. Plugin-Struktur erstellen

```python
# my_plugin.py
from typing import Dict, Any, List
from src.core.plugin_manager import BasePlugin, PluginInfo

class MyPlugin(BasePlugin):
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config)
        self.logger = self.get_logger("my_plugin")
    
    def initialize(self) -> bool:
        """Initialisiert das Plugin"""
        try:
            # Plugin-spezifische Initialisierung
            self.setup_resources()
            return True
        except Exception as e:
            self.logger.error(f"Failed to initialize plugin: {e}")
            return False
    
    def execute(self, *args, **kwargs) -> Any:
        """Führt die Hauptlogik des Plugins aus"""
        try:
            # Plugin-spezifische Logik
            result = self.do_execute(*args, **kwargs)
            return result
        except Exception as e:
            self.logger.error(f"Failed to execute plugin: {e}")
            raise
    
    def cleanup(self) -> None:
        """Räumt Ressourcen auf"""
        try:
            # Plugin-spezifische Cleanup-Logik
            self.cleanup_resources()
        except Exception as e:
            self.logger.error(f"Failed to cleanup plugin: {e}")
    
    def get_info(self) -> PluginInfo:
        """Gibt Plugin-Informationen zurück"""
        return PluginInfo(
            name="MyPlugin",
            version="1.0.0",
            description="Mein Plugin zur Verarbeitung von Mails",
            author="Mein Name",
            dependencies=[]
        )
    
    def setup_resources(self) -> None:
        """Richtet Ressourcen ein"""
        pass
    
    def cleanup_resources(self) -> None:
        """Räumt Ressourcen auf"""
        pass
    
    def do_execute(self, *args, **kwargs) -> Any:
        """Führt die Hauptlogik aus"""
        return {"result": "success"}
```

#### 2. Plugin registrieren

```python
# plugins/__init__.py
from .my_plugin import MyPlugin

__all__ = ["MyPlugin"]
```

#### 3. Plugin konfigurieren

```toml
# config/default.toml
[plugin]
plugin_dir = "plugins"
enabled_plugins = ["MyPlugin"]
disabled_plugins = []
auto_load = true
plugin_timeout = 30

# Plugin-spezifische Konfiguration
[plugin.MyPlugin]
setting1 = "value1"
setting2 = 42
setting3 = true
```

### Plugin-Konfiguration

#### Konfigurationszugriff

Plugins können auf ihre Konfiguration zugreifen:

```python
class MyPlugin(BasePlugin):
    def initialize(self) -> bool:
        # Konfigurationswerte abrufen
        setting1 = self.config.get("setting1", "default_value")
        setting2 = self.config.get("setting2", 0)
        setting3 = self.config.get("setting3", False)
        
        # Konfigurationsvalidierung
        if not self.validate_config():
            return False
        
        return True
    
    def validate_config(self) -> bool:
        """Validiert die Plugin-Konfiguration"""
        required_settings = ["setting1", "setting2"]
        
        for setting in required_settings:
            if setting not in self.config:
                self.logger.error(f"Missing required setting: {setting}")
                return False
        
        return True
```

#### Umgebungsvariablen

Plugins können Umgebungsvariablen verwenden:

```python
import os

class MyPlugin(BasePlugin):
    def initialize(self) -> bool:
        # Umgebungsvariablen abrufen
        api_key = os.getenv("MY_PLUGIN_API_KEY")
        if not api_key:
            self.logger.error("API key not found in environment variables")
            return False
        
        # Konfiguration mit Umgebungsvariablen überschreiben
        self.config["api_key"] = api_key
        
        return True
```

### Plugin-Abhängigkeiten

Plugins können Abhängigkeiten zu anderen Plugins haben:

```python
class MyPlugin(BasePlugin):
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config)
        self.dependent_plugin = None
    
    def initialize(self) -> bool:
        # Abhängigkeiten prüfen
        if not self.check_dependencies():
            return False
        
        # Abhängige Plugins initialisieren
        self.dependent_plugin = self.plugin_manager.get_plugin("DependentPlugin")
        if not self.dependent_plugin:
            self.logger.error("Failed to load dependent plugin")
            return False
        
        return True
    
    def check_dependencies(self) -> bool:
        """Prüft, ob alle Abhängigkeiten erfüllt sind"""
        required_plugins = ["DependentPlugin"]
        
        for plugin_name in required_plugins:
            if not self.plugin_manager.is_plugin_loaded(plugin_name):
                self.logger.error(f"Required plugin not loaded: {plugin_name}")
                return False
        
        return True
```

## Plugin-Konfiguration

### Plugin-Konfigurationsdatei

Plugins können ihre eigene Konfigurationsdatei haben:

```python
import toml
from pathlib import Path

class MyPlugin(BasePlugin):
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config)
        self.plugin_config = {}
    
    def initialize(self) -> bool:
        # Plugin-Konfigurationsdatei laden
        config_path = Path("config/plugins/my_plugin.toml")
        
        if config_path.exists():
            try:
                with open(config_path, "r", encoding="utf-8") as f:
                    self.plugin_config = toml.load(f)
            except Exception as e:
                self.logger.error(f"Failed to load plugin config: {e}")
                return False
        
        return True
```

### Konfigurationsvalidierung

Plugins können ihre Konfiguration validieren:

```python
from pydantic import BaseModel, Field

class PluginConfig(BaseModel):
    api_key: str = Field(..., description="API key for external service")
    timeout: int = Field(30, ge=1, le=300, description="Request timeout in seconds")
    max_retries: int = Field(3, ge=0, le=10, description="Maximum retry attempts")

class MyPlugin(BasePlugin):
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config)
        self.plugin_config = None
    
    def initialize(self) -> bool:
        try:
            # Konfiguration mit Pydantic validieren
            self.plugin_config = PluginConfig(**self.config)
            return True
        except Exception as e:
            self.logger.error(f"Invalid plugin configuration: {e}")
            return False
```

## Plugin-Deployment

### Plugin-Paket erstellen

Plugins können als Python-Paket verteilt werden:

```
my_mailhelper_plugin/
├── setup.py
├── pyproject.toml
├── my_plugin/
│   ├── __init__.py
│   ├── main.py
│   └── config.py
└── README.md
```

#### setup.py

```python
from setuptools import setup, find_packages

setup(
    name="my-mailhelper-plugin",
    version="1.0.0",
    description="My MailHelper Plugin",
    author="My Name",
    author_email="my.email@example.com",
    packages=find_packages(),
    install_requires=[
        "mailhelper>=0.1.0",
        "requests>=2.25.0",
    ],
    entry_points={
        "mailhelper.plugins": [
            "my_plugin = my_plugin.main:MyPlugin",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
    ],
)
```

#### pyproject.toml

```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "my-mailhelper-plugin"
version = "1.0.0"
description = "My MailHelper Plugin"
readme = "README.md"
requires-python = ">=3.11"
dependencies = [
    "mailhelper>=0.1.0",
    "requests>=2.25.0",
]

[project.entry-points."mailhelper.plugins"]
my_plugin = "my_plugin.main:MyPlugin"
```

### Plugin-Installation

#### Lokale Installation

```bash
# Plugin im Plugin-Verzeichnis installieren
cd mailhelper/plugins
git clone https://github.com/username/my-mailhelper-plugin.git
cd my-mailhelper-plugin
pip install -e .
```

#### Globale Installation

```bash
# Plugin global installieren
pip install my-mailhelper-plugin

# Plugin in MailHelper aktivieren
# config/default.toml
[plugin]
enabled_plugins = ["MyPlugin"]
```

### Plugin-Updates

```bash
# Plugin aktualisieren
pip install --upgrade my-mailhelper-plugin

# Oder aus Git aktualisieren
cd mailhelper/plugins/my-mailhelper-plugin
git pull
pip install -e .
```

## Best Practices

### Plugin-Struktur

1. **Modularität**: Plugins sollten lose gekoppelt und leicht austauschbar sein
2. **Wiederverwendbarkeit**: Plugins sollten wiederverwendbar und konfigurierbar sein
3. **Fehlerbehandlung**: Plugins sollten robuste Fehlerbehandlung implementieren
4. **Logging**: Plugins sollten strukturiertes Logging verwenden
5. **Konfiguration**: Plugins sollten klare Konfigurationsmöglichkeiten bieten

### Code-Qualität

```python
# Gutes Beispiel
class GoodPlugin(BasePlugin):
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config)
        self.logger = self.get_logger("good_plugin")
        self.client = None
    
    def initialize(self) -> bool:
        try:
            self.client = self.create_client()
            return True
        except Exception as e:
            self.logger.error(f"Initialization failed: {e}")
            return False
    
    def execute(self, *args, **kwargs) -> Any:
        try:
            if not self.client:
                raise RuntimeError("Plugin not initialized")
            
            result = self.client.execute(*args, **kwargs)
            return result
        except Exception as e:
            self.logger.error(f"Execution failed: {e}")
            raise
    
    def create_client(self):
        """Erstellt einen Client für die externe API"""
        return ExternalAPIClient(self.config)
```

### Performance-Optimierung

1. **Lazy Loading**: Plugins sollten nur bei Bedarf initialisiert werden
2. **Caching**: Plugins sollten Ergebnisse cachen, um API-Aufrufe zu reduzieren
3. **Asynchrone Verarbeitung**: Plugins sollten asynchrone Operationen unterstützen
4. **Ressourcenmanagement**: Plugins sollten Ressourcen freigeben, wenn sie nicht mehr benötigt werden

```python
import asyncio
from functools import lru_cache

class OptimizedPlugin(BasePlugin):
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config)
        self.cache = {}
    
    @lru_cache(maxsize=128)
    def expensive_operation(self, data: str) -> str:
        """Speicherte expensive Operationen"""
        return self._do_expensive_operation(data)
    
    async def async_execute(self, *args, **kwargs) -> Any:
        """Asynchrone Ausführung"""
        try:
            # Asynchrone Operationen
            result = await self.async_operation(*args, **kwargs)
            return result
        except Exception as e:
            self.logger.error(f"Async execution failed: {e}")
            raise
    
    def cleanup(self) -> None:
        """Räumt Ressourcen auf"""
        self.cache.clear()
        super().cleanup()
```

### Sicherheit

1. **Eingabevalidierung**: Plugins sollten alle Eingaben validieren
2. **Sichere Speicherung**: Plugins sollten sensible Daten sicher speichern
3. **Berechtigungen**: Plugins sollten nur benötigte Berechtigungen anfordern
4. **Sandboxing**: Plugins sollten in einer Sandbox ausgeführt werden

```python
import re
from cryptography.fernet import Fernet

class SecurePlugin(BasePlugin):
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config)
        self.cipher = None
    
    def initialize(self) -> bool:
        try:
            # Verschlüsselung initialisieren
            key = self.config.get("encryption_key")
            if key:
                self.cipher = Fernet(key.encode())
            return True
        except Exception as e:
            self.logger.error(f"Failed to initialize encryption: {e}")
            return False
    
    def validate_input(self, data: str) -> bool:
        """Validiert Eingabedaten"""
        if not isinstance(data, str):
            return False
        
        # SQL-Injection-Prävention
        if re.search(r"['\";\\]", data):
            return False
        
        # XSS-Prävention
        if re.search(r"<script|javascript:", data, re.IGNORECASE):
            return False
        
        return True
    
    def encrypt_data(self, data: str) -> str:
        """Verschlüsselt sensible Daten"""
        if not self.cipher:
            raise RuntimeError("Encryption not initialized")
        
        return self.cipher.encrypt(data.encode()).decode()
    
    def decrypt_data(self, encrypted_data: str) -> str:
        """Entschlüsselt sensible Daten"""
        if not self.cipher:
            raise RuntimeError("Encryption not initialized")
        
        return self.cipher.decrypt(encrypted_data.encode()).decode()
```

## Debugging

### Debug-Modus aktivieren

```python
import logging

class DebugPlugin(BasePlugin):
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config)
        self.debug_mode = config.get("debug", False)
        self.logger = self.get_logger("debug_plugin")
        
        if self.debug_mode:
            logging.basicConfig(level=logging.DEBUG)
    
    def execute(self, *args, **kwargs) -> Any:
        if self.debug_mode:
            self.logger.debug(f"Executing with args={args}, kwargs={kwargs}")
        
        try:
            result = self.do_execute(*args, **kwargs)
            
            if self.debug_mode:
                self.logger.debug(f"Execution result: {result}")
            
            return result
        except Exception as e:
            self.logger.error(f"Execution failed: {e}")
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
            "initialization_time": None,
            "execution_times": [],
            "call_count": 0,
            "errors": []
        }
    
    def initialize(self) -> bool:
        import time
        start_time = time.time()
        
        result = super().initialize()
        
        self.debug_info["initialization_time"] = time.time() - start_time
        return result
    
    def execute(self, *args, **kwargs) -> Any:
        import time
        start_time = time.time()
        self.debug_info["call_count"] += 1
        
        try:
            result = super().execute(*args, **kwargs)
            execution_time = time.time() - start_time
            self.debug_info["execution_times"].append(execution_time)
            return result
        except Exception as e:
            self.debug_info["errors"].append(str(e))
            raise
    
    def get_debug_info(self) -> Dict[str, Any]:
        """Gibt Debug-Informationen zurück"""
        return self.debug_info.copy()
```

### Logging für Debugging

```python
import logging

class LoggingPlugin(BasePlugin):
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config)
        self.logger = logging.getLogger(f"plugins.{self.name}")
        
        # Logging-Konfiguration
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        handler.setFormatter(formatter)
        self.logger.addHandler(handler)
        self.logger.setLevel(logging.DEBUG)
    
    def execute(self, *args, **kwargs) -> Any:
        self.logger.info(f"Starting execution of {self.name}")
        
        try:
            result = self.do_execute(*args, **kwargs)
            self.logger.info(f"Successfully executed {self.name}")
            return result
        except Exception as e:
            self.logger.error(f"Failed to execute {self.name}: {e}")
            raise
```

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
        """Initialisiert den Mail-Analyzer"""
        try:
            self.stop_words = self.load_stop_words()
            self.sentiment_words = self.load_sentiment_words()
            return True
        except Exception as e:
            self.logger.error(f"Failed to initialize mail analyzer: {e}")
            return False
    
    def process_mail(self, mail_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analysiert eine Mail und extrahiert Informationen"""
        
        # Text vorbereiten
        text = f"{mail_data.get('subject', '')} {mail_data.get('body', '')}"
        
        # Analysen durchführen
        analysis = {
            'sentiment': self.analyze_sentiment(text),
            'keywords': self.extract_keywords(text),
            'urgency': self.calculate_urgency(mail_data),
            'categories': self.categorize_mail(mail_data),
            'word_count': len(text.split()),
            'reading_time': self.calculate_reading_time(text),
            'language': self.detect_language(text),
            'spam_score': self.calculate_spam_score(mail_data)
        }
        
        # Analyse-Ergebnisse hinzufügen
        mail_data['analysis'] = analysis
        
        return mail_data
    
    def analyze_sentiment(self, text: str) -> str:
        """Analysiert das Sentiment des Textes"""
        text_lower = text.lower()
        
        positive_count = sum(1 for word in self.sentiment_words['positive'] if word in text_lower)
        negative_count = sum(1 for word in self.sentiment_words['negative'] if word in text_lower)
        
        if positive_count > negative_count:
            return 'positive'
        elif negative_count > positive_count:
            return 'negative'
        else:
            return 'neutral'
    
    def extract_keywords(self, text: str, max_keywords: int = 10) -> List[str]:
        """Extrahiert Schlüsselwörter aus dem Text"""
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
        """Berechnet die Dringlichkeit einer Mail"""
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
        """Kategorisiert eine Mail"""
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
        """Berechnet die geschätzte Lesezeit in Minuten"""
        words_per_minute = 200
        word_count = len(text.split())
        return max(1, round(word_count / words_per_minute))
    
    def detect_language(self, text: str) -> str:
        """Erkennet die Sprache des Textes"""
        # Einfache Spracherkennung basierend auf häufigen Wörtern
        german_words = ['der', 'die', 'das', 'und', 'oder', 'mit', 'ohne']
        english_words = ['the', 'and', 'or', 'with', 'without', 'this', 'that']
        
        text_lower = text.lower()
        
        german_count = sum(1 for word in german_words if word in text_lower)
        english_count = sum(1 for word in english_words if word in text_lower)
        
        if german_count > english_count:
            return 'de'
        elif english_count > german_count:
            return 'en'
        else:
            return 'unknown'
    
    def calculate_spam_score(self, mail_data: Dict[str, Any]) -> float:
        """Berechnet einen Spam-Score"""
        subject = mail_data.get('subject', '').lower()
        body = mail_data.get('body', '').lower()
        
        # Spam-Indikatoren
        spam_indicators = [
            'viagra', 'cialis', 'casino', 'lottery', 'winner',
            'urgent', 'act now', 'limited time', 'free money',
            'click here', 'congratulations', 'you have been selected'
        ]
        
        spam_score = 0.0
        
        for indicator in spam_indicators:
            if indicator in subject or indicator in body:
                spam_score += 0.1
        
        return min(spam_score, 1.0)
    
    def load_stop_words(self) -> set:
        """Lädt Stop-Wörter"""
        return {
            'der', 'die', 'das', 'und', 'oder', 'aber', 'mit', 'ohne', 'bei',
            'aus', 'zu', 'für', 'an', 'auf', 'in', 'im', 'am', 'von', 'bis'
        }
    
    def load_sentiment_words(self) -> Dict[str, List[str]]:
        """Lädt Sentiment-Wörter"""
        return {
            'positive': ['gut', 'super', 'toll', 'fantastisch', 'ausgezeichnet', 'positiv'],
            'negative': ['schlecht', 'schlimm', 'furchtbar', 'enttäuschend', 'problem', 'negativ']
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
from datetime import datetime, timedelta

class AutoResponderPlugin(MailProcessorPlugin):
    def initialize(self) -> bool:
        """Initialisiert den Auto-Responder"""
        try:
            self.response_templates = self.load_response_templates()
            self.whitelist = self.config.get("whitelist", [])
            self.blacklist = self.config.get("blacklist", [])
            self.smtp_config = self.config.get("smtp", {})
            return True
        except Exception as e:
            self.logger.error(f"Failed to initialize auto responder: {e}")
            return False
    
    def process_mail(self, mail_data: Dict[str, Any]) -> Dict[str, Any]:
        """Verarbeitet eine Mail und sendet automatische Antworten"""
        
        # Prüfen, ob automatische Antwort gesendet werden soll
        if self.should_respond(mail_data):
            response = self.generate_response(mail_data)
            
            # Antwort senden
            success = self.send_response(mail_data, response)
            
            if success:
                # Markiere, dass Antwort gesendet wurde
                mail_data['auto_response_sent'] = True
                mail_data['auto_response_content'] = response
                mail_data['auto_response_timestamp'] = datetime.now().isoformat()
        
        return mail_data
    
    def should_respond(self, mail_data: Dict[str, Any]) -> bool:
        """Entscheidet, ob eine automatische Antwort gesendet werden soll"""
        # Prüfen, ob bereits geantwortet wurde
        if mail_data.get('auto_response_sent'):
            return False
        
        # Prüfen, ob es sich um eine eingehende Mail handelt
        if not mail_data.get('incoming', True):
            return False
        
        # Prüfen, ob der Absender in der Blacklist ist
        sender_email = mail_data.get('sender', {}).get('email', '')
        if sender_email in self.blacklist:
            return False
        
        # Prüfen, ob der Absender in der Whitelist ist
        if self.whitelist and sender_email not in self.whitelist:
            return False
        
        # Prüfen, ob der Betreff bestimmte Schlüsselwörter enthält
        subject = mail_data.get('subject', '').lower()
        response_triggers = [
            'anfrage', 'frage', 'angebot', 'termin', 'verfügbarkeit',
            'kontakt', 'information', 'beratung'
        ]
        
        return any(trigger in subject for trigger in response_triggers)
    
    def generate_response(self, mail_data: Dict[str, Any]) -> str:
        """Generiert eine automatische Antwort"""
        subject = mail_data.get('subject', '').lower()
        body = mail_data.get('body', '').lower()
        
        # Bestimme die passende Antwortvorlage
        template = self.select_template(subject, body)
        
        # Ersetze Platzhalter
        response = template.format(
            sender_name=mail_data.get('sender', {}).get('name', ''),
            sender_email=mail_data.get('sender', {}).get('email', ''),
            subject=mail_data.get('subject', ''),
            date=mail_data.get('date', ''),
            company_name=self.config.get('company_name', 'unseres Unternehmens')
        )
        
        return response
    
    def select_template(self, subject: str, body: str) -> str:
        """Wählt die passende Antwortvorlage aus"""
        # Vorlagen basierend auf Schlüsselwörtern
        template_keywords = {
            'anfrage': self.response_templates['anfrage'],
            'frage': self.response_templates['frage'],
            'angebot': self.response_templates['angebot'],
            'termin': self.response_templates['termin'],
            'kontakt': self.response_templates['kontakt'],
            'information': self.response_templates['information']
        }
        
        for keyword, template in template_keywords.items():
            if keyword in subject or keyword in body:
                return template
        
        # Standardvorlage
        return self.response_templates['default']
    
    def send_response(self, mail_data: Dict[str, Any], response: str) -> bool:
        """Sendet die automatische Antwort"""
        try:
            # E-Mail-Setup
            msg = MIMEMultipart()
            msg['From'] = self.smtp_config.get('from_email')
            msg['To'] = mail_data.get('sender', {}).get('email', '')
            msg['Subject'] = f"Re: {mail_data.get('subject', '')}"
            msg['Reply-To'] = self.smtp_config.get('reply_to', self.smtp_config.get('from_email'))
            msg['Date'] = datetime.now().strftime('%a, %d %b %Y %H:%M:%S %z')
            
            # Antwortinhalt hinzufügen
            msg.attach(MIMEText(response, 'plain', 'utf-8'))
            
            # E-Mail senden
            with smtplib.SMTP(
                self.smtp_config.get('host'),
                self.smtp_config.get('port', 587)
            ) as server:
                server.starttls()
                server.login(
                    self.smtp_config.get('username'),
                    self.smtp_config.get('password')
                )
                server.send_message(msg)
            
            self.logger.info(f"Auto response sent to {mail_data.get('sender', {}).get('email', '')}")
            return True
        
        except Exception as e:
            self.logger.error(f"Failed to send auto response: {e}")
            return False
    
    def load_response_templates(self) -> Dict[str, str]:
        """Lädt die Antwortvorlagen"""
        return {
            'anfrage': """
Sehr geehrte/r {sender_name},

vielen Dank für Ihre Anfrage vom {date}. Wir haben Ihre Anfrage erhalten und werden uns in Kürze bei Ihnen melden.

Mit freundlichen Grüßen
Ihr {company_name}-Team
""",
            'frage': """
Hallo {sender_name},

vielen Dank für Ihre Frage. Wir prüfen Ihre Anfrage und melden uns umgehend bei Ihnen.

Für weitere Fragen stehen wir Ihnen gerne zur Verfügung.

Mit freundlichen Grüßen
Ihr {company_name}-Team
""",
            'angebot': """
Sehr geehrte/r {sender_name},

vielen Dank für Ihr Interesse an unseren Angeboten. Wir erstellen Ihnen gerne ein individuelles Angebot.

Bitte haben Sie etwas Geduld, wir bearbeiten Ihre Anfrage schnellstmöglich.

Mit freundlichen Grüßen
Ihr {company_name}-Team
""",
            'termin': """
Guten Tag {sender_name},

vielen Dank für Ihre Anfrage bezüglich eines Termins. Wir prüfen die Verfügbarkeit und melden uns umgehend bei Ihnen.

Für Terminabsprufen können Sie uns auch telefonisch erreichen.

Mit freundlichen Grüßen
Ihr {company_name}-Team
""",
            'kontakt': """
Sehr geehrte/r {sender_name},

vielen Dank für Ihre Nachricht. Wir haben Ihre Kontaktanfrage erhalten und werden uns in Kürze bei Ihnen melden.

Für dringende Anfragen können Sie uns auch telefonisch erreichen.

Mit freundlichen Grüßen
Ihr {company_name}-Team
""",
            'information': """
Sehr geehrte/r {sender_name},

vielen Dank für Ihre Informationsanfrage. Wir haben Ihre Anfrage erhalten und werden Ihnen die gewünschten Informationen umgehend zukommen lassen.

Mit freundlichen Grüßen
Ihr {company_name}-Team
""",
            'default': """
Sehr geehrte/r {sender_name},

vielen Dank für Ihre Nachricht. Wir haben Ihre E-Mail erhalten und werden uns in Kürze bei Ihnen melden.

Für dringende Anfragen können Sie uns auch telefonisch erreichen.

Mit freundlichen Grüßen
Ihr {company_name}-Team
"""
        }
    
    def get_info(self) -> PluginInfo:
        return PluginInfo(
            name="AutoResponder",
            version="1.0.0",
            description="Sendet automatische Antworten auf eingehende Mails",
            author="MailHelper Team",
            dependencies=[]
        )
```

### Beispiel 3: Slack-Integration Plugin

```python
# slack_integration_plugin.py
from typing import Dict, Any, List
from src.core.plugin_manager import BasePlugin, PluginInfo
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError

class SlackIntegrationPlugin(BasePlugin):
    def initialize(self) -> bool:
        """Initialisiert die Slack-Integration"""
        try:
            self.slack_client = WebClient(
                token=self.config.get('slack_token'),
                timeout=self.config.get('timeout', 30)
            )
            
            # Test-Verbindung herstellen
            self.slack_client.auth_test()
            return True
        except SlackApiError as e:
            self.logger.error(f"Slack-Verbindung fehlgeschlagen: {e}")
            return False
        except Exception as e:
            self.logger.error(f"Failed to initialize Slack integration: {e}")
            return False
    
    def execute(self, *args, **kwargs) -> Any:
        """Führt die Slack-Integration aus"""
        action = kwargs.get('action')
        
        if action == 'send_message':
            return self.send_message(**kwargs)
        elif action == 'send_notification':
            return self.send_notification(**kwargs)
        elif action == 'create_channel':
            return self.create_channel(**kwargs)
        elif action == 'get_channel_info':
            return self.get_channel_info(**kwargs)
        elif action == 'upload_file':
            return self.upload_file(**kwargs)
        else:
            raise ValueError(f"Unbekannte Aktion: {action}")
    
    def send_message(self, channel: str, text: str, **kwargs) -> Dict[str, Any]:
        """Sendet eine Nachricht an einen Slack-Kanal"""
        try:
            result = self.slack_client.chat_postMessage(
                channel=channel,
                text=text,
                **kwargs
            )
            return {
                'success': True,
                'message_ts': result['ts'],
                'channel': channel
            }
        except SlackApiError as e:
            return {
                'success': False,
                'error': str(e),
                'channel': channel
            }
    
    def send_notification(self, message: str, channel: str = '#general', 
                         username: str = 'MailHelper', **kwargs) -> Dict[str, Any]:
        """Sendet eine Benachrichtigung an Slack"""
        # Nachricht formatieren
        formatted_message = f":email: *MailHelper-Benachrichtigung*\n{message}"
        
        return self.send_message(
            channel=channel,
            text=formatted_message,
            username=username,
            **kwargs
        )
    
    def create_channel(self, name: str, **kwargs) -> Dict[str, Any]:
        """Erstellt einen neuen Slack-Kanal"""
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
            return {
                'success': False,
                'error': str(e)
            }
    
    def get_channel_info(self, channel_id: str) -> Dict[str, Any]:
        """Ruft Informationen über einen Kanal ab"""
        try:
            result = self.slack_client.conversations_info(channel=channel_id)
            return {
                'success': True,
                'channel': result['channel']
            }
        except SlackApiError as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def upload_file(self, file_path: str, channels: str, **kwargs) -> Dict[str, Any]:
        """Lädt eine Datei in Slack hoch"""
        try:
            with open(file_path, 'rb') as file:
                result = self.slack_client.files_upload(
                    file=file,
                    channels=channels,
                    **kwargs
                )
            return {
                'success': True,
                'file_id': result['file']['id'],
                'file_name': result['file']['name']
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def get_info(self) -> PluginInfo:
        return PluginInfo(
            name="SlackIntegration",
            version="1.0.0",
            description="Integriert Slack für Benachrichtigungen und Nachrichten",
            author="MailHelper Team",
            dependencies=["slack-sdk>=3.0.0"]
        )
```

## Fazit

Das Plugin-System von MailHelper bietet eine leistungsstarke Möglichkeit, die Anwendung zu erweitern und an individuelle Anforderungen anzupassen. Mit den bereitgestellten Werkzeugen und Best Practices können Entwickler robuste, wartbare und effiziente Plugins erstellen.

### Wichtige Punkte

- **Modularität**: Plugins sollten lose gek