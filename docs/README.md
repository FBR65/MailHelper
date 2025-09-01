# MailHelper - Dokumentation

## Übersicht

MailHelper ist eine umfassende Lösung zur Verwaltung und Automatisierung von Outlook-Postfächern mit Exchange-Server-Integration. Die Anwendung bietet eine moderne Web-Oberfläche, intelligente Mail-Clustering, KI-gestützte Antwortgenerierung und ein erweiterbares Plugin-System.

## Architektur

### Kernkomponenten

#### 1. Core-Modul (`src/core/`)
Das Herzstück der Anwendung, das alle Komponenten koordiniert.

**Hauptkomponenten:**
- **[`MailHelperEngine`](src/core/engine.py:27)**: Haupt-Engine zur Koordination aller Komponenten
- **[`Config`](src/core/config.py:110)**: Konfigurationsverwaltung mit Pydantic-Validierung
- **[`MailService`](src/core/mail_service.py:73)**: Abstraktionsschicht für Mail-Operationen
- **[`PluginManager`](src/core/plugin_manager.py:77)**: Plugin-Lade- und Ausführungsmanagement

**Funktionen:**
- Initialisierung und Lebenszyklusmanagement aller Komponenten
- Konfigurationsverwaltung mit Validierung
- Fehlerbehandlung und Logging
- Statusüberwachung des Gesamtsystems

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

**Unterstützte Provider:**
- Ollama (lokal)
- OpenAI (Cloud)
- Andere OpenAI-kompatible APIs

**Funktionen:**
- KI-gestützte Antwortgenerierung
- Mail-Analyse und Kategorisierung
- Ton-Anpassung und Dringlichkeitsbewertung
- Prompt-Vorlagen für verschiedene Szenarien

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
- **[`MailHelperApp`](src/frontend/app.py:33)**: Hauptanwendung mit allen UI-Komponenten
- **[`PluginInterface`](src/frontend/plugin_interface.py:18)**: Management-Oberfläche für Plugins
- **[`ResponseSuggestionEngine`](src/frontend/response_suggestions.py)**: Antwortvorschläge generieren

**Funktionen:**
- Intuitive Benutzeroberfläche mit Tabs für verschiedene Funktionen
- Echtzeit-Status-Anzeige
- Drag-and-Drop-Unterstützung für Dateien
- Responsive Design mit verschiedenen Themes

#### 6. Storage-System (`src/storage/`)
Verantwortlich für Datenpersistenz und Credentials-Management.

**Hauptkomponenten:**
- **[`StorageManager`](src/storage/manager.py)**: Verwaltung von Speicheroperationen
- **[`CredentialManager`](src/storage/credentials.py)**: Safe Storage von Zugangsdaten
- **[`StorageConfig`](src/core/config.py:14)**: Konfiguration für Speicherpfade

**Funktionen:**
- Sichere Speicherung von Zugangsdaten
- Cache-Management für Mail-Daten
- Automatische Erstellung von Verzeichnisstrukturen
- Backup- und Restore-Funktionen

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

## Konfiguration

### Hauptkonfiguration (`config/default.toml`)

```toml
# Exchange-Server-Konfiguration
[exchange]
autodiscover = true
access_type = "delegate"
timeout = 300

# Clustering-Parameter
[clustering]
subject_weight = 0.3
body_weight = 0.7
min_cluster_size = 2
max_features = 1000

# LLM-Konfiguration
[llm]
provider = "ollama"
base_url = "http://localhost:11434/v1"
model = "qwen2.5:latest"
temperature = 0.7

# Speicher-Einstellungen
[storage]
base_path = "%USERPROFILE%\\MailHelper\\storage"
cluster_dir = "cluster_data"
config_dir = "config"
credential_dir = "credentials"

# Frontend-Einstellungen
[frontend]
theme = "monochrome"
title = "MailHelper"
port = 7860
share = false
height = 800
width = 1200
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

### Plugin-Entwicklung

#### Plugin-Basisklasse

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

#### Mail-Processor Plugin

```python
from src.core.plugin_manager import MailProcessorPlugin

class MailAnalyzerPlugin(MailProcessorPlugin):
    def process_mail(self, mail_data: Dict[str, Any]) -> Dict[str, Any]:
        # Mail-Daten verarbeiten
        mail_data["analysis"] = self.analyze(mail_data)
        return mail_data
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

### Logging

Die Anwendung verwendet strukturiertes Logging mit verschiedenen Log-Leveln:

```python
import logging
from src.core.logging_config import get_logger

logger = get_logger("my_module")

logger.info("Information message")
logger.error("Error message", exc_info=True)
```

## Performance

### Caching

Die Anwendung implementiert mehrstufiges Caching:

- **Mail-Daten-Cache**: Zwischenspeicher für abgerufene Mails
- **Konfigurations-Cache**: Zwischenspeicher für Konfigurationsdaten
- **LLM-Response-Cache**: Zwischenspeicher für KI-Antworten

### Optimierungen

- Lazy Loading von Komponenten
- Asynchrone Operationen für langlaufende Aufgaben
- Datenbank-Indexierung für schnelle Suchen
- Batch-Verarbeitung für Massenoperationen

## Sicherheit

### Datenverschlüsselung

- **Credentials**: Sichere Speicherung mit Verschlüsselung
- **Session-Management**: Sichere Sitzungsverwaltung
- **API-Schlüssel**: Umgebungsvariablen für sensible Daten

### Zugriffskontrolle

- Rollenbasierte Zugriffskontrolle (RBAC)
- IP-Whitelisting für Admin-Funktionen
- Rate Limiting für API-Endpunkte

## Wartung

### Backup und Restore

```bash
# Backup erstellen
python -m mailhelper backup

# Backup wiederherstellen
python -m mailhelper restore --backup-path /path/to/backup
```

### Monitoring

- Health Checks für alle Komponenten
- Performance-Metriken
- Fehler-Raten und Ausfallzeiten
- Ressourcennutzung (CPU, Speicher, Netzwerk)

### Updates

```bash
# Anwendung aktualisieren
pip install --upgrade mailhelper

# Plugins aktualisieren
python -m mailhelper update-plugins
```

## Troubleshooting

### Häufige Probleme

1. **Verbindungsprobleme**:
   - Überprüfen Sie die Exchange-Server-Zugangsdaten
   - Netzwerkverbindung prüfen
   - Firewall-Einstellungen überprüfen

2. **LLM-Fehler**:
   - LLM-Server-Verbindung prüfen
   - API-Schlüssel validieren
   - Modell-Verfügbarkeit überprüfen

3. **Clustering-Probleme**:
   - Ausreichend Mails für Clustering vorhanden
   - Speicherplatz prüfen
   - Parameter optimieren

### Debug-Modus

```bash
MAILHELPER_LOG_LEVEL=DEBUG python main.py
```

## Lizenz

Dieses Projekt ist unter der AGPLv3-Lizenz lizenziert. Siehe die LICENSE-Datei für weitere Informationen.
