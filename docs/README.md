# MailHelper - Dokumentation

## Übersicht

MailHelper ist eine umfassende Lösung zur Verwaltung und Automatisierung von Outlook-Postfächern mit Exchange-Server-Integration. Die Anwendung bietet eine moderne Web-Oberfläche, intelligente Mail-Clustering, KI-gestützte Antwortgenerierung, PST-Datei-Verarbeitung und ein erweiterbares Plugin-System.

## Architektur

### Kernkomponenten

#### 1. Core-Modul (`src/core/`)
Das Herzstück der Anwendung, das alle Komponenten koordiniert.

**Hauptkomponenten:**
- **[`MailHelperEngine`](src/core/engine.py:27)**: Haupt-Engine zur Koordination aller Komponenten
- **[`Config`](src/core/config.py:110)**: Konfigurationsverwaltung mit Pydantic-Validierung
- **[`MailService`](src/core/mail_service.py:73)**: Abstraktionsschicht für Mail-Operationen
- **[`PluginManager`](src/core/plugin_manager.py:77)**: Plugin-Lade- und Ausführungsmanagement
- **[`StorageManager`](src/storage/manager.py:238)**: Verwaltung von Speicheroperationen

**Funktionen:**
- Initialisierung und Lebenszyklusmanagement aller Komponenten
- Konfigurationsverwaltung mit Validierung
- Fehlerbehandlung und Logging
- Statusüberwachung des Gesamtsystems
- Sichere Speicherung von Zugangsdaten

#### 2. Exchange-Integration (`src/exchange/`)
Verantwortlich für die Kommunikation mit Exchange-Servern.

**Hauptkomponenten:**
- **[`ExchangeConnector`](src/exchange/connector.py:63)**: Verbindung zu Exchange-Servern mit Autodiscover
- **[`MailItem`](src/exchange/models.py:50)**: Datenmodell für E-Mails
- **[`MailFolder`](src/exchange/models.py:192)**: Datenmodell für Mail-Ordner
- **[`MailSearchCriteria`](src/exchange/models.py:228)**: Suchkriterien für Mail-Abfragen

**Funktionen:**
- Autodiscover-Unterstützung für automatische Server-Erkennung
- Vollständige CRUD-Operationen für E-Mails
- Erweiterte Suchmöglichkeiten mit Filtern
- Unterstützung für Anhänge und Ordner-Operationen
- Sichere Verbindung mit Credentials-Management

#### 3. LLM-Integration (`src/llm/`)
Integriert Large Language Models für intelligente Funktionen.

**Hauptkomponenten:**
- **[`LLMClient`](src/llm/client.py:45)**: OpenAI-kompatibler Client für verschiedene LLM-Provider
- **[`PromptManager`](src/llm/prompts.py:45)**: Verwaltung von Prompts für verschiedene Szenarien
- **[`LLMConfig`](src/llm/client.py:22)**: Konfiguration für LLM-Parameter
- **[`ONNXClient`](src/llm/onnx/onnx_client.py)**: Lokale LLM-Inferenz mit ONNX

**Unterstützte Provider:**
- Ollama (lokal)
- OpenAI (Cloud)
- ONNX-Modelle (lokal)
- Andere OpenAI-kompatible APIs

**Funktionen:**
- KI-gestützte Antwortgenerierung
- Mail-Analyse und Kategorisierung
- Ton-Anpassung und Dringlichkeitsbewertung
- Prompt-Vorlagen für verschiedene Szenarien
- Lokale und Cloud-basierte Inferenz

#### 4. Clustering-Engine (`src/clustering/`)
Implementiert fortschrittliche Mail-Clustering-Algorithmen.

**Hauptkomponenten:**
- **[`ClusteringEngine`](src/clustering/engine.py:45)**: Haupt-Engine für Clustering-Operationen
- **[`Preprocessor`](src/clustering/preprocessing.py:15)**: Textvorverarbeitung für Mails
- **[`ClusterConfig`](src/clustering/engine.py:28)**: Konfiguration für Clustering-Parameter

**Algorithmen:**
- LDA (Latent Dirichlet Allocation) für Topic-Modellierung
- K-Means für thematische Gruppierung
- Coherence-Score-Optimierung für optimale Cluster-Anzahl

**Funktionen:**
- Automatische Gruppierung thematisch verwandter Mails
- Schlüsselwort-Extraktion und -Analyse
- Optimale Cluster-Anzahl-Bestimmung
- Export von Cluster-Statistiken und Daten

#### 5. Frontend (`src/frontend/`)
Moderne Web-Oberfläche basierend auf Gradio.

**Hauptkomponenten:**
- **[`MailHelperApp`](src/frontend/app.py:49)**: Hauptanwendung mit allen UI-Komponenten
- **[`PluginInterface`](src/frontend/plugin_interface.py:18)**: Management-Oberfläche für Plugins
- **[`ResponseSuggestionEngine`](src/frontend/response_suggestions.py)**: Antwortvorschläge generieren

**Funktionen:**
- Intuitive Benutzeroberfläche mit Tabs für verschiedene Funktionen
- Echtzeit-Status-Anzeige
- Drag-and-Drop-Unterstützung für Dateien
- Responsive Design mit verschiedenen Themes
- PST-Datei-Upload und -Analyse

#### 6. Storage-System (`src/storage/`)
Verantwortlich für Datenpersistenz und Credentials-Management.

**Hauptkomponenten:**
- **[`StorageManager`](src/storage/manager.py:238)**: Verwaltung von Speicheroperationen
- **[`CredentialManager`](src/storage/credentials.py)**: Safe Storage von Zugangsdaten
- **[`ClusterStorage`](src/storage/manager.py:50)**: Speicherung von Cluster-Daten
- **[`CacheStorage`](src/storage/manager.py:176)**: Caching-System für temporäre Daten

**Funktionen:**
- Sichere Speicherung von Zugangsdaten
- Cache-Management für Mail-Daten
- Automatische Erstellung von Verzeichnisstrukturen
- Backup- und Restore-Funktionen
- Verschlüsselung und Kompression

#### 7. Plugin-System (`src/plugins/`)
Erweiterbares Plugin-Architektur für individuelle Anpassungen.

**Hauptkomponenten:**
- **[`BasePlugin`](src/core/plugin_manager.py:45)**: Basisklasse für alle Plugins
- **[`MailProcessorPlugin`](src/core/plugin_manager.py)**: Plugin-Basis für Mail-Verarbeitung
- **[`NotificationPlugin`](src/core/plugin_manager.py)**: Plugin-Basis für Benachrichtigungen

**Beispiel-Plugins:**
- **[`MailAnalyzerPlugin`](src/plugins/example_mail_analyzer.py:16)**: Analysiert Mail-Inhalt und generiert Insights
- **[`NotificationPlugin`](src/plugins/example_notification_plugin.py:18)**: Sendet Benachrichtigungen per E-Mail und Desktop

**Funktionen:**
- Hot-Loading von Plugins ohne Neustart
- Konfiguration und Validierung von Plugin-Einstellungen
- Hook-System für Ereignisbehandlung
- Plugin-Dependency-Management

#### 8. PST-Verarbeitung (`src/pst/`)
Verarbeitung von PST-Dateien für Import und Analyse.

**Hauptkomponenten:**
- **[`PSTReader`](src/pst/pst_reader.py)**: PST-Datei-Reader
- **[`PSTAnalyzer`](src/pst/pst_analyzer.py)**: PST-Daten-Analysator

**Funktionen:**
- PST-Dateien lesen und parsen
- E-Mail-Extraktion aus PST-Dateien
- Statistische Analyse von PST-Daten
- Suche und Filterung in PST-Daten
- Export von PST-Analyseergebnissen

## Konfiguration

### Hauptkonfiguration (`config/default.toml`)

```toml
# Exchange-Server-Konfiguration
[exchange]
server = "outlook.office365.com"
username = ""
password = ""
use_ssl = true
timeout = 30
autodiscover = true
access_type = "delegate"
server_url = ""

# Clustering-Parameter
[clustering]
algorithm = "kmeans"
n_clusters = 5
min_cluster_size = 3
max_cluster_size = 100
similarity_threshold = 0.7
enable_clustering = true
clustering_interval = 24
auto_clustering = true
subject_weight = 0.4
body_weight = 0.6

# LLM-Konfiguration
[llm]
provider = "ollama"
base_url = "http://localhost:11434/v1"
model = "qwen2.5:latest"
temperature = 0.5
api_key = ""
max_tokens = ""

# Speicher-Einstellungen
[storage]
storage_type = "file"
storage_path = "storage"
base_path = "storage"
backup_enabled = true
backup_interval = 24
encryption_enabled = false
compression_enabled = true
retention_days = 30

# Frontend-Einstellungen
[frontend]
theme = "monochrome"
title = "MailHelper"
port = 7860
share = false
height = 800
width = 1200

# Plugin-Einstellungen
[plugin]
plugin_dir = "plugins"
enabled_plugins = []
disabled_plugins = []
auto_load = true
plugin_timeout = 30
```

### Umgebungsvariablen

- `OPENAI_API_KEY`: API-Schlüssel für OpenAI (falls verwendet)
- `MAILHELPER_CONFIG_PATH`: Pfad zur Konfigurationsdatei
- `MAILHELPER_LOG_LEVEL`: Log-Level (DEBUG, INFO, WARNING, ERROR)

## Installation und Setup

### Voraussetzungen

- Python 3.11 oder höher
- Exchange-Server-Zugangsdaten
- Optional: Ollama für lokale LLM-Nutzung
- Optional: ONNX-Modelle für lokale Inferenz

### Installation

1. Klonen des Repositories:
```bash
git clone https://github.com/mailhelper/mailhelper.git
cd mailhelper
```

2. Abhängigkeiten installieren:
```bash
pip install -e .
```

3. Konfiguration anpassen:
```bash
cp config/default.toml config/custom.toml
# config/custom.toml bearbeiten
```

4. Anwendung starten:
```bash
python main.py
```

## Verwendung

### Grundlegende Funktionen

1. **Authentifizierung**: E-Mail-Adresse und Passwort für Exchange-Server eingeben
2. **Mail-Durchsuchen**: Mails in verschiedenen Ordnern anzeigen und filtern
3. **Clustering**: Automatische Gruppierung thematisch verwandter Mails
4. **Antwortgenerierung**: KI-gestützte Antwortvorschläge generieren
5. **PST-Verarbeitung**: PST-Dateien hochladen und analysieren

### Erweiterte Funktionen

#### Plugin-Management
- Plugins über die Weboberfläche installieren und konfigurieren
- Plugin-Status überwachen und bei Bedarf aktivieren/deaktivieren
- Custom Plugins im `src/plugins/` Verzeichnis hinzufügen

#### Mail-Analyse
- Automatische Kategorisierung von Mails
- Sentiment-Analyse
- Dringlichkeitsbewertung
- Schlüsselwort-Extraktion

#### Antwortgenerierung
- Anpassung des Tons (professionell, freundlich, formell, etc.)
- Berücksichtigung von Kontext und Dringlichkeit
- Mehrere Antwortvorschläge mit Konfidenz-Scores

#### PST-Datei-Verarbeitung
- PST-Dateien hochladen und parsen
- E-Mails aus PST-Dateien extrahieren
- Statistische Analyse von PST-Daten
- Suche und Filterung in PST-Daten

## API-Referenz

### Core-Komponenten

#### MailHelperEngine

```python
from src.core.engine import MailHelperEngine

# Engine initialisieren
engine = MailHelperEngine()

# Alle Komponenten initialisieren
engine.initialize_all()

# Status abfragen
status = engine.get_status()
component_status = engine.get_component_status()

# Konfiguration aktualisieren
engine.update_config(llm={"temperature": 0.5})

# Herunterfahren
engine.shutdown()
```

#### MailService

```python
from src.core.mail_service import MailService, MailServiceConfig

# Mail-Service konfigurieren
config = MailServiceConfig(
    email="user@company.com",
    password="password",
    autodiscover=True
)

mail_service = MailService(config)
mail_service.connect()

# Mails abrufen
inbox = mail_service.get_inbox()
mails = mail_service.get_mails(inbox)

# Mails suchen
criteria = MailSearchCriteria(
    subject_contains="Angebot",
    date_from=datetime.now() - timedelta(days=7)
)
results = mail_service.search_mails(criteria)
```

#### LLMClient

```python
from src.llm.client import LLMClient, LLMConfig

# LLM-Client konfigurieren
config = LLMConfig(
    provider="ollama",
    model="qwen2.5:latest",
    temperature=0.7
)

client = LLMClient(config)

# Chat-Nachrichten senden
response = client.chat_completion([
    {"role": "user", "content": "Analysiere diese E-Mail..."}
])
```

#### ClusteringEngine

```python
from src.clustering.engine import ClusteringEngine, ClusterConfig

# Clustering-Engine konfigurieren
config = ClusterConfig(
    num_clusters=10,
    subject_weight=0.3,
    body_weight=0.7
)

engine = ClusteringEngine(config)

# Clustering durchführen
clusters = engine.cluster_mails(mails)

# Statistiken abrufen
stats = engine.get_cluster_statistics()
```

#### StorageManager

```python
from src.storage.manager import StorageManager, StorageConfig

# Storage-Manager konfigurieren
config = StorageConfig(
    storage_path="storage",
    storage_type="file"
)

storage = StorageManager(config)

# Daten speichern und laden
storage.save_json(data, Path("data.json"))
loaded_data = storage.load_json(Path("data.json"))
```

### PST-Verarbeitung

#### PSTReader

```python
from src.pst.pst_reader import PSTReader

# PST-Reader initialisieren
pst_reader = PSTReader("path/to/file.pst")
pst_reader.open()

# E-Mails laden
emails = pst_reader.get_emails()

# PST-Reader schließen
pst_reader.close()
```

#### PSTAnalyzer

```python
from src.pst.pst_analyzer import PSTAnalyzer

# PST-Analyzer initialisieren
analyzer = PSTAnalyzer(pst_reader)

# E-Mails laden
analyzer.load_emails()

# Statistiken abrufen
stats = analyzer.get_email_statistics()
sentiment = analyzer.get_sentiment_analysis()
patterns = analyzer.get_email_patterns()
```

## Plugin-Entwicklung

### Plugin-Basisklasse

```python
from src.core.plugin_manager import BasePlugin, PluginInfo

class MyPlugin(BasePlugin):
    def initialize(self) -> bool:
        # Plugin-Initialisierung
        return True
    
    def execute(self, *args, **kwargs) -> Any:
        # Hauptlogik des Plugins
        return result
    
    def get_info(self) -> PluginInfo:
        return PluginInfo(
            name="MyPlugin",
            version="1.0.0",
            description="Meine Plugin-Beschreibung",
            author="Mein Name"
        )
```

### Mail-Processor Plugin

```python
from src.core.plugin_manager import MailProcessorPlugin

class MailAnalyzerPlugin(MailProcessorPlugin):
    def process_mail(self, mail_data: Dict[str, Any]) -> Dict[str, Any]:
        # Mail-Daten verarbeiten
        mail_data["analysis"] = self.analyze(mail_data)
        return mail_data
```

### Notification Plugin

```python
from src.core.plugin_manager import NotificationPlugin

class EmailNotificationPlugin(NotificationPlugin):
    def send_notification(self, message: str, **kwargs) -> bool:
        # Benachrichtigung senden
        return self.send_email(message, **kwargs)
```

## Fehlerbehandlung

### Ausnahmetypen

Die Anwendung definiert spezifische Ausnahmetypen für verschiedene Fehlerfälle:

- **[`MailHelperException`](src/core/exceptions.py:6)**: Basisklasse für alle Anwendungsausnahmen
- **[`ConfigurationError`](src/core/exceptions.py:12)**: Konfigurationsfehler
- **[`AuthenticationError`](src/core/exceptions.py:18)**: Authentifizierungsfehler
- **[`ExchangeConnectionError`](src/core/exceptions.py:24)**: Exchange-Verbindungsfehler
- **[`MailProcessingError`](src/core/exceptions.py:30)**: Mail-Verarbeitungsfehler
- **[`ClusteringError`](src/core/exceptions.py:36)**: Clustering-Fehler
- **[`LLMError`](src/core/exceptions.py:42)**: LLM-Verarbeitungsfehler
- **[`StorageError`](src/core/exceptions.py:48)**: Speicherfehler
- **[`PluginError`](src/core/exceptions.py)**: Plugin-Fehler
- **[`PSTError`](src/pst/pst_analyzer.py)**: PST-Verarbeitungsfehler

### Logging

Die Anwendung verwendet strukturiertes Logging mit verschiedenen Log-Leveln:

```python
import logging
from src.core.logging_config import setup_logging, get_logger

# Logging einrichten
setup_logging()

# Logger erhalten
logger = get_logger("my_module")

# Log-Nachrichten
logger.debug("Debug-Information")
logger.info("Information")
logger.warning("Warnung")
logger.error("Fehler")
logger.critical("Kritischer Fehler")
```

## Sicherheit

### Datenverschlüsselung

Die Anwendung verwendet die `cryptography`-Bibliothek für die Verschlüsselung sensibler Daten:

```python
from cryptography.fernet import Fernet

# Schlüssel generieren
key = Fernet.generate_key()

# Verschlüsselung
cipher = Fernet(key)
encrypted_data = cipher.encrypt(b"Sensitive Daten")

# Entschlüsselung
decrypted_data = cipher.decrypt(encrypted_data)
```

### Credentials-Management

Die Anwendung speichert Zugangsdaten sicher verschlüsselt:

```python
from src.storage.credentials import CredentialManager

# Credential-Manager initialisieren
cred_manager = CredentialManager(storage_path="credentials")

# Credential hinzufügen
cred_manager.add_credential(
    email="user@company.com",
    password="secure_password",
    domain="company"
)

# Credential abrufen
cred_info = cred_manager.get_credential_info("user@company.com")
```

## Performance-Optimierung

### Caching

Die Anwendung verwendet ein Caching-System für häufig genutzte Daten:

```python
from src.storage.manager import CacheStorage

# Cache-Storage initialisieren
cache = CacheStorage(storage_path="cache")

# Daten im Cache speichern
cache.save_cache("mails", mails_data, ttl=3600)  # 1 Stunde

# Daten aus dem Cache laden
cached_mails = cache.load_cache("mails")

# Cache leeren
cache.clear_cache()
```

### Asynchrone Verarbeitung

Die Anwendung unterstützt asynchrone Verarbeitung für bessere Performance:

```python
import asyncio
from src.core.mail_service import MailService

async def process_mails_async():
    mail_service = MailService(config)
    
    # Asynchron Mails abrufen
    mails = await mail_service.get_mails_async(inbox)
    
    # Asynchron Mails verarbeiten
    processed_mails = await mail_service.process_mails_async(mails)
    
    return processed_mails
```

## Testing

### Tests ausführen

```bash
# Alle Tests ausführen
pytest

# Tests mit Coverage
pytest --cov=src

# Bestimmte Test-Datei
pytest tests/test_core_engine.py

# Tests mit Verbose-Modus
pytest -v
```

### Test-Konfiguration

Die Anwendung verwendet `pytest` für das Testing:

```python
# tests/test_core_engine.py
import pytest
from src.core.engine import MailHelperEngine

def test_engine_initialization():
    engine = MailHelperEngine()
    assert engine is not None
    assert engine.get_status() == "initialized"
```

## Deployment

### Docker-Deployment

```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
EXPOSE 7860

CMD ["python", "main.py"]
```

### Production-Setup

1. **Abhängigkeiten installieren**:
```bash
pip install -r requirements.txt
```

2. **Konfiguration anpassen**:
```bash
cp config/default.toml config/production.toml
# config/production.toml anpassen
```

3. **SSL-Zertifikat einrichten**:
```bash
# SSL-Zertifikat konfigurieren
```

4. **Reverse-Proxy einrichten**:
```nginx
# nginx-Konfiguration
server {
    listen 80;
    server_name mailhelper.example.com;
    return 301 https://$server_name$request_uri;
}
```

5. **Dienst als Systemd-Service einrichten**:
```ini
# /etc/systemd/system/mailhelper.service
[Unit]
Description=MailHelper Service
After=network.target

[Service]
Type=simple
User=mailhelper
WorkingDirectory=/opt/mailhelper
ExecStart=/opt/mailhelper/venv/bin/python main.py
Restart=always

[Install]
WantedBy=multi-user.target
```

## Troubleshooting

### Häufige Probleme

1. **Exchange-Verbindung fehlschlägt**:
   - Überprüfen Sie die Zugangsdaten
   - Stellen Sie sicher, dass der Exchange-Server erreichbar ist
   - Überprüfen Sie die Netzwerkverbindung

2. **LLM-Verbindung fehlschlägt**:
   - Überprüfen Sie die LLM-Konfiguration
   - Stellen Sie sicher, dass der LLM-Server erreichbar ist
   - Überprüfen Sie die API-Schlüssel

3. **Clustering funktioniert nicht**:
   - Überprüfen Sie die Anzahl der verfügbaren Mails
   - Passen Sie die Clustering-Parameter an
   - Überprüfen Sie die Speicherplatzverfügbarkeit

4. **Plugin-Laden fehlschlägt**:
   - Überprüfen Sie die Plugin-Syntax
   - Stellen Sie sicher, dass alle Plugin-Abhängigkeiten installiert sind
   - Überprüfen Sie die Plugin-Konfiguration

### Debug-Modus

Aktivieren Sie den Debug-Modus für detaillierte Logging-Informationen:

```python
import logging
logging.basicConfig(level=logging.DEBUG)

# Oder in der Konfiguration
[logging]
level = "DEBUG"
```

## Lizenz

Dieses Projekt ist unter der AGPLv3-Lizenz lizenziert. Siehe die [LICENSE](../LICENSE)-Datei für weitere Informationen.

