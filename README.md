# MailHelper

Eine umfassende Lösung zur Verwaltung und Automatisierung von Outlook-Postfächern mit Exchange-Server-Integration, KI-gestützter Mail-Analyse und erweiterbarem Plugin-System.

## Übersicht

MailHelper ist eine moderne Anwendung zur Verwaltung von E-Mails mit folgenden Kernfunktionen:

- **Exchange-Server-Integration**: Vollständige Integration mit Microsoft Exchange über Autodiscover
- **Intelligente Mail-Analyse**: KI-gestützte Analyse von Mail-Inhalten mit Sentiment-Analyse
- **Automatisches Clustering**: Thematische Gruppierung von Mails mit fortschrittlichen Algorithmen
- **Erweiterbares Plugin-System**: Flexible Erweiterbarkeit durch Plugins für individuelle Anforderungen
- **Moderne Web-Oberfläche**: Intuitive Benutzeroberfläche mit Gradio
- **Sichere Speicherung**: Verschlüsselte Speicherung von Zugangsdaten und Mail-Daten

## Features

### Kernfunktionen

- **Mail-Management**: Abrufen, Suchen, Organisieren und Verwalten von E-Mails
- **Automatische Antworten**: KI-gestützte Generierung von professionellen Antworten
- **Mail-Clustering**: Intelligente Gruppierung von thematisch ähnlichen Mails
- **Benachrichtigungen**: Automatische Benachrichtigungen bei wichtigen Mails
- **Plugin-Architektur**: Erweiterbar durch individuelle Plugins

### Technische Highlights

- **Modulare Architektur**: Trennung von Kernfunktionalität und Erweiterungen
- **Multi-LLM-Unterstützung**: Unterstützung für verschiedene LLM-Provider (Ollama, OpenAI, etc.)
- **Asynchrone Verarbeitung**: Effiziente Verarbeitung großer Mail-Mengen
- **Caching-System**: Intelligentes Caching für verbesserte Performance
- **Sicherheit**: Verschlüsselung und sichere Speicherung von Daten

## Installation

### Voraussetzungen

- Python 3.11 oder höher
- Exchange-Server-Zugangsdaten
- Optional: LLM-Provider (Ollama, OpenAI, etc.)

### Schnellinstallation

```bash
# Repository klonen
git clone https://github.com/mailhelper/mailhelper.git
cd mailhelper

# Virtuelle Umgebung erstellen
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Abhängigkeiten installieren
pip install -e .

# Konfiguration einrichten
cp config/default.toml ~/.mailhelper/config.toml

# Anwendung starten
python main.py
```

### Detaillierte Anleitung

Für eine detaillierte Installations- und Konfigurationsanleitung siehe [INSTALL.md](docs/INSTALL.md).

## Erste Schritte

1. **Anwendung starten**:
   ```bash
   python main.py
   ```

2. **Web-Oberfläche öffnen**: `http://localhost:7860`

3. **Exchange-Verbindung einrichten**:
   - E-Mail-Adresse und Passwort eingeben
   - Verbindung testen
   - Bei Erfolg: Mails werden automatisch geladen

4. **Clustering durchführen**:
   - Zum Tab "Clustering" wechseln
   - "Clustering starten" klicken
   - Ergebnisse im Dashboard anzeigen

5. **LLM-Funktionen testen**:
   - Mail auswählen
   - "Antwort generieren" klicken
   - Einstellungen anpassen
   - Generierte Antwort prüfen

## Projektstruktur

```
mailhelper/
├── src/                    # Quellcode
│   ├── core/              # Kernkomponenten
│   │   ├── engine.py       # Haupt-Engine
│   │   ├── plugin_manager.py # Plugin-Management
│   │   ├── mail_service.py # Mail-Dienst
│   │   └── config.py      # Konfigurationsverwaltung
│   ├── llm/               # LLM-Integration
│   │   ├── client.py      # LLM-Client
│   │   └── prompts.py     # Prompt-Management
│   ├── exchange/          # Exchange-Integration
│   │   ├── connector.py   # Exchange-Connector
│   │   └── models.py      # Mail-Modelle
│   ├── clustering/        # Mail-Clustering
│   │   ├── engine.py      # Clustering-Engine
│   │   └── preprocessing.py # Daten-Präprocessing
│   ├── storage/           # Speicherverwaltung
│   │   ├── manager.py     # Storage-Manager
│   │   └── credentials.py # Zugangsdaten
│   ├── frontend/          # Web-Oberfläche
│   │   ├── app.py         # Hauptanwendung
│   │   ├── components.py  # UI-Komponenten
│   │   └── plugin_interface.py # Plugin-Interface
│   └── plugins/           # Plugin-Verzeichnis
├── config/                # Konfigurationsdateien
│   └── default.toml      # Standardkonfiguration
├── docs/                 # Dokumentation
│   ├── README.md         # Hauptdokumentation
│   ├── API.md            # API-Referenz
│   ├── INSTALL.md        # Installationsanleitung
│   └── PLUGIN_DEVELOPMENT.md # Plugin-Entwicklung
├── tests/                # Tests
├── main.py              # Hauptstartdatei
└── pyproject.toml       # Projektmetadaten
```

## Konfiguration

Die Anwendung wird über TOML-Konfigurationsdateien gesteuert:

```toml
# Exchange-Server-Einstellungen
[exchange]
autodiscover = true
access_type = "delegate"
timeout = 300

# LLM-Konfiguration
[llm]
provider = "ollama"
base_url = "http://localhost:11434/v1"
model = "qwen2.5:latest"
temperature = 0.7

# Clustering-Parameter
[clustering]
subject_weight = 0.3
body_weight = 0.7
min_cluster_size = 2

# Speicher-Einstellungen
[storage]
base_path = "~/.mailhelper/storage"
cluster_dir = "cluster_data"
config_dir = "config"

# Frontend-Einstellungen
[frontend]
theme = "monochrome"
title = "MailHelper"
port = 7860
```

## Plugin-Entwicklung

MailHelper bietet ein flexibles Plugin-System zur Erweiterung der Funktionalität:

### Plugin-Typen

- **MailProcessorPlugin**: Verarbeitet Mails basierend auf Kriterien
- **NotificationPlugin**: Sendet Benachrichtigungen
- **Hook-Plugin**: Reagiert auf Systemereignisse
- **IntegrationPlugin**: Integriert externe Dienste

### Plugin-Beispiel

```python
from src.core.plugin_manager import BasePlugin, PluginInfo

class MyPlugin(BasePlugin):
    def initialize(self) -> bool:
        return True
    
    def execute(self, *args, **kwargs) -> Any:
        # Plugin-Logik
        return {"result": "success"}
    
    def get_info(self) -> PluginInfo:
        return PluginInfo(
            name="MyPlugin",
            version="1.0.0",
            description="Mein Plugin",
            author="Mein Name"
        )
```

Für eine detaillierte Anleitung zur Plugin-Entwicklung siehe [docs/PLUGIN_DEVELOPMENT.md](docs/PLUGIN_DEVELOPMENT.md).

## API-Dokumentation

Die Anwendung bietet eine umfassende API für die Integration in andere Systeme:

- **Core API**: Hauptkomponenten und Engine
- **Exchange API**: Mail-Operationen und Exchange-Integration
- **LLM API**: KI-Funktionen und Textverarbeitung
- **Clustering API**: Mail-Clustering und Analyse
- **Storage API**: Speicherverwaltung und Datenpersistenz
- **Plugin API**: Plugin-Management und Erweiterungen

Die vollständige API-Referenz finden Sie in [docs/API.md](docs/API.md).

## Beispiele

### 1. Mail-Verarbeitungspipeline

```python
from src.core.engine import MailHelperEngine

# Engine initialisieren
engine = MailHelperEngine()
engine.initialize_all()

# Mails abrufen und verarbeiten
mail_service = engine.storage_manager.mail_service
llm_client = engine.llm_client

# Ungelesene Mails abrufen
unread_mails = mail_service.get_unread_mails(limit=50)

# Jeden Mail mit LLM analysieren
for mail in unread_mails:
    analysis = llm_client.analyze_text(mail.body, "sentiment")
    print(f"Mail: {mail.subject}, Sentiment: {analysis['sentiment']}")
```

### 2. Plugin-Nutzung

```python
from src.core.plugin_manager import PluginManager

# Plugin-Manager initialisieren
plugin_manager = PluginManager()

# Plugin abrufen und ausführen
plugin = plugin_manager.get_plugin("MailAnalyzer")
if plugin:
    result = plugin.execute(mail_data)
    print(f"Analyse-Ergebnis: {result}")
```

### 3. Custom LLM-Prompts

```python
from src.llm.prompts import PromptManager

# PromptManager initialisieren
prompt_manager = PromptManager()

# Custom Prompt hinzufügen
prompt_manager.add_prompt(
    "response_generation",
    "professional_email",
    "Erstelle eine professionelle Antwort auf: {content}"
)

# Prompt verwenden
prompt = prompt_manager.get_prompt(
    "response_generation",
    "professional_email",
    content="Ich hätte gerne ein Angebot..."
)
```

## Abhängigkeiten

### Hauptabhängigkeiten

- **exchangelib>=4.8.0**: Exchange-Server-Integration
- **gensim>=4.3.0**: Clustering-Algorithmen
- **openai>=1.0.0**: LLM-Integration
- **gradio>=4.40.0**: Web-Oberfläche
- **cryptography>=41.0.0**: Verschlüsselung
- **pydantic>=2.0.0**: Datenvalidierung
- **tomli>=2.0.0**: TOML-Konfiguration

### Entwicklungsumgebung

- **pytest>=7.0.0**: Tests
- **black>=23.0.0**: Code-Formatierung
- **isort>=5.0.0**: Import-Organisation
- **mypy>=1.0.0**: Typ-Prüfung

## Lizenz

Dieses Projekt ist unter der AGPLv3-Lizenz lizenziert. Siehe die [LICENSE](LICENSE)-Datei für weitere Informationen.

## Support

### Dokumentation

- **Hauptdokumentation**: [docs/README.md](docs/README.md)
- **API-Referenz**: [docs/API.md](docs/API.md)
- **Installationsanleitung**: [docs/INSTALL.md](docs/INSTALL.md)
- **Plugin-Entwicklung**: [docs/PLUGIN_DEVELOPMENT.md](docs/PLUGIN_DEVELOPMENT.md)


### Open-Source-Bibliotheken

MailHelper basiert auf folgenden großartigen Open-Source-Bibliotheken:

- [exchangelib](https://github.com/ecederstrand/exchangelib) - Exchange-Server-Integration
- [gensim](https://radimrehurek.com/gensim/) - Natural Language Processing
- [gradio](https://github.com/gradio-app/gradio) - Web-Interface
- [openai-python](https://github.com/openai/openai-python) - LLM-Integration

