# MailHelper - Installations- und Konfigurationsanleitung

## Inhaltsverzeichnis

1. [Voraussetzungen](#voraussetzungen)
2. [Installation](#installation)
3. [Konfiguration](#konfiguration)
4. [Erste Schritte](#erste-schritte)
5. [Troubleshooting](#troubleshooting)
6. [Fortgeschrittene Konfiguration](#fortgeschrittene-konfiguration)

---

## Voraussetzungen

### Systemanforderungen

- **Betriebssystem**: Windows 10/11, macOS 10.14+, Linux (Ubuntu 18.04+)
- **Python**: Version 3.11 oder höher
- **RAM**: Mindestens 4 GB, empfohlen 8 GB+
- **Speicherplatz**: Mindestens 500 MB für die Anwendung, plus Platz für Mails und Daten
- **Netzwerk**: Internetverbindung für LLM-Zugriff (falls nicht lokal)

### Python-Abhängigkeiten

Die Anwendung benötigt folgende Python-Pakete:

```toml
# Hauptabhängigkeiten
exchangelib>=4.8.0      # Exchange-Server-Integration
gensim>=4.3.0           # Clustering-Algorithmen
openai>=1.0.0           # LLM-Integration
gradio>=4.40.0          # Web-Oberfläche
cryptography>=41.0.0    # Verschlüsselung
pydantic>=2.0.0         # Datenvalidierung
tomli>=2.0.0            # TOML-Konfiguration
rich>=13.0.0            # Rich-Text-Ausgabe
click>=8.0.0            # CLI-Interface
python-dotenv>=1.0.0    # Umgebungsvariablen
pathlib>=1.0.0          # Dateipfade
typing-extensions>=4.0.0 # Typ-Annotationen

# Entwicklungsumgebung (optional)
pytest>=7.0.0           # Tests
pytest-cov>=4.0.0       # Test-Coverage
black>=23.0.0           # Code-Formatierung
isort>=5.0.0            # Import-Organisation
flake8>=6.0.0           # Code-Linting
mypy>=1.0.0             # Typ-Prüfung
pre-commit>=3.0.0       # Pre-Commit-Hooks
```

### Exchange-Server-Zugangsdaten

Für die Exchange-Integration benötigen Sie:

- **E-Mail-Adresse**: Ihre geschäftliche E-Mail-Adresse
- **Passwort**: Ihr Exchange-Passwort
- **Domain**: Ihre Firmen-Domain (falls erforderlich)
- **Zugriffstyp**: Delegate-Zugriff (empfohlen) oder Primary-Account

### LLM-Provider-Optionen

Die Anwendung unterstützt verschiedene LLM-Provider:

#### Option 1: Ollama (Lokal)
- **Vorteile**: Kostenlos, datenschutzfreundlich, offline nutzbar
- **Nachteile**: Höhere Hardware-Anforderungen, langsamere Antworten
- **Installation**: 
  ```bash
  # Ollama installieren (https://ollama.com/)
  ollama pull qwen2.5:latest
  ```

#### Option 2: OpenAI (Cloud)
- **Vorteile**: Schnelle Antworten, hohe Qualität
- **Nachteile**: Kostenpflichtig, Internetverbindung erforderlich
- **API-Key**: Erforderlich von OpenAI

#### Option 3: Andere OpenAI-kompatible APIs
- **Vorteile**: Flexibilität bei Anbieterwahl
- **Nachteile**: Konfigurationsaufwand
- **Beispiele**: LocalAI, OpenRouter, etc.

---

## Installation

### Schritt 1: Repository klonen

```bash
# Repository klonen
git clone https://github.com/mailhelper/mailhelper.git
cd mailhelper

# Oder als ZIP herunterladen und entpacken
```

### Schritt 2: Python-Umgebung einrichten

#### Methode 1: Virtual Environment (Empfohlen)

```bash
# Virtuelle Umgebung erstellen
python -m venv venv

# Umgebung aktivieren
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Python-Version prüfen
python --version  # Sollte 3.11+ anzeigen
```

#### Methode 2: Conda Environment

```bash
# Conda-Umgebung erstellen
conda create -n mailhelper python=3.11

# Umgebung aktivieren
conda activate mailhelper
```

### Schritt 3: Abhängigkeiten installieren

```bash
# Entwicklungsversion installieren
pip install -e .

# Oder für Produktionsnutzung
pip install mailhelper

# Optional: Entwicklungsumgebung einrichten
pip install -e ".[dev]"
```

### Schritt 4: Konfiguration einrichten

```bash
# Konfigurationsverzeichnis erstellen
mkdir -p ~/.mailhelper

# Beispielkonfiguration kopieren
cp config/default.toml ~/.mailhelper/config.toml

# Oder für Windows
mkdir %USERPROFILE%\.mailhelper
copy config\default.toml %USERPROFILE%\.mailhelper\config.toml
```

### Schritt 5: LLM-Provider konfigurieren

#### Für Ollama (Standard)

```bash
# Ollama starten (falls nicht bereits läuft)
ollama serve

# Modell herunterladen (falls noch nicht vorhanden)
ollama pull qwen2.5:latest
```

#### Für OpenAI

```bash
# API-Key als Umgebungsvariable setzen
export OPENAI_API_KEY="your-api-key-here"

# Oder in Konfigurationsdatei
# config.toml anpassen:
[llm]
provider = "openai"
api_key = "your-api-key-here"
```

### Schritt 6: Anwendung testen

```bash
# Anwendung starten
python main.py

# Oder mit CLI
mailhelper --help
```

---

## Konfiguration

### Hauptkonfigurationsdatei

Die Hauptkonfigurationsdatei befindet sich standardmäßig unter:
- **Windows**: `%USERPROFILE%\.mailhelper\config.toml`
- **macOS/Linux**: `~/.mailhelper/config.toml`

### Konfigurationsstruktur

```toml
# MailHelper Configuration

# Exchange-Server-Einstellungen
[exchange]
autodiscover = true          # Autodiscover nutzen
access_type = "delegate"     # Zugriffstyp: "delegate" oder "primary"
timeout = 300                # Timeout in Sekunden
# server_url = "https://outlook.office365.com/EWS/Exchange.asmx"  # Manuelle URL

# Clustering-Parameter
[clustering]
subject_weight = 0.3         # Gewichtung des Betreffs
body_weight = 0.7            # Gewichtung des Mail-Texts
min_cluster_size = 2         # Minimale Cluster-Größe
max_features = 1000          # Maximale Features für Clustering

# LLM-Konfiguration
[llm]
provider = "ollama"          # "ollama", "openai", "anthropic"
base_url = "http://localhost:11434/v1"  # LLM-Server-URL
model = "qwen2.5:latest"     # Modell-Name
temperature = 0.7            # Kreativität (0.0-1.0)
max_tokens = 2000            # Maximale Token-Ausgabe
timeout = 60                 # Timeout in Sekunden
retry_attempts = 3           # Wiederholungsversuche
retry_delay = 1.0            # Verzögerung zwischen Versuchen
# api_key = "your-api-key-here"  # API-Key für Cloud-Provider

# Speicher-Einstellungen
[storage]
base_path = "%USERPROFILE%\\MailHelper\\storage"  # Basis-Pfad
cluster_dir = "cluster_data"                      # Cluster-Daten
config_dir = "config"                             # Konfiguration
credential_dir = "credentials"                    # Zugangsdaten
cache_dir = "cache"                              # Cache
backup_dir = "backups"                           # Backups
encryption_key = ""                              # Verschlüsselungsschlüssel

# Frontend-Einstellungen
[frontend]
theme = "monochrome"         # Gradio-Theme
title = "MailHelper"         # Anwendungstitel
port = 7860                  # Port
share = false                # Öffentlich teilen
height = 800                 # Fensterhöhe
width = 1200                 # Fensterbreite
server_name = "0.0.0.0"      # Server-Name
server_port = 7860           # Server-Port

# Logging-Einstellungen
[logging]
level = "INFO"               # Log-Level: DEBUG, INFO, WARNING, ERROR
file = "mailhelper.log"      # Log-Datei
max_file_size = 10485760     # Max. Dateigröße (10MB)
backup_count = 5             # Anzahl Backup-Dateien

# Sicherheitseinstellungen
[security]
session_timeout = 3600       # Session-Timeout in Sekunden
max_login_attempts = 5       # Maximale Login-Versuche
lockout_duration = 300       # Sperre in Sekunden
enable_encryption = true     # Verschlüsselung aktivieren

# Performance-Einstellungen
[performance]
cache_enabled = true         # Caching aktivieren
cache_ttl = 3600             # Cache-TTL in Sekunden
batch_size = 100             # Batch-Größe
max_workers = 4              # Maximale Worker
```

### Umgebungsvariablen

Sie können Konfigurationen auch über Umgebungsvariablen setzen:

```bash
# LLM-Konfiguration
export MAILHELPER_LLM_PROVIDER="openai"
export MAILHELPER_LLM_API_KEY="your-api-key"

# Exchange-Konfiguration
export MAILHELPER_EXCHANGE_EMAIL="user@company.com"
export MAILHELPER_EXCHANGE_PASSWORD="password"

# Logging
export MAILHELPER_LOG_LEVEL="DEBUG"
export MAILHELPER_LOG_FILE="/var/log/mailhelper.log"

# Speicher
export MAILHELPER_STORAGE_PATH="/opt/mailhelper/storage"
```

### Konfigurationsdatei erstellen

```bash
# Interaktive Konfiguration
mailhelper config init

# Oder manuell erstellen
cat > ~/.mailhelper/config.toml << EOF
[exchange]
autodiscover = true
access_type = "delegate"
timeout = 300

[llm]
provider = "ollama"
base_url = "http://localhost:11434/v1"
model = "qwen2.5:latest"
temperature = 0.7

[storage]
base_path = "~/.mailhelper/storage"
EOF
```

---

## Erste Schritte

### Schritt 1: Anwendung starten

```bash
# Anwendung starten
python main.py

# Oder mit CLI
mailhelper serve
```

Die Anwendung sollte nun unter `http://localhost:7860` erreichbar sein.

### Schritt 2: Exchange-Verbindung herstellen

1. Öffnen Sie die Weboberfläche
2. Gehen Sie zum Tab "Verbindung"
3. Geben Sie Ihre Zugangsdaten ein:
   - E-Mail-Adresse
   - Passwort
   - Domain (falls erforderlich)
4. Klicken Sie auf "Verbindung testen"
5. Bei Erfolg: "Verbindung erfolgreich" anzeigen

### Schritt 3: Mails synchronisieren

1. Nach erfolgreicher Verbindung werden automatisch Mails geladen
2. Warten Sie, bis die Synchronisierung abgeschlossen ist
3. Überprüfen Sie die Mail-Anzahl im Dashboard

### Schritt 4: Clustering durchführen

1. Gehen Sie zum Tab "Clustering"
2. Klicken Sie auf "Clustering starten"
3. Warten Sie, bis der Prozess abgeschlossen ist
4. Überprüfen Sie die Cluster-Ergebnisse

### Schritt 5: LLM-Funktionen testen

1. Wählen Sie eine Mail aus
2. Klicken Sie auf "Antwort generieren"
3. Passen Sie die Einstellungen an (Tonalität, Dringlichkeit)
4. Klicken Sie auf "Generieren"
5. Überprüfen Sie die generierte Antwort

### Schritt 6: Plugins installieren

1. Gehen Sie zum Tab "Plugins"
2. Laden Sie ein Plugin-File hoch
3. Konfigurieren Sie das Plugin
4. Aktivieren Sie das Plugin
5. Testen Sie die Funktionalität

---

## Troubleshooting

### Häufige Probleme

#### 1. Verbindung zu Exchange-Server schlägt fehl

**Symptome:**
- Fehlermeldung "Verbindung fehlgeschlagen"
- Timeout-Fehler
- Authentifizierungsfehler

**Lösungen:**
```bash
# 1. Netzwerkverbindung prüfen
ping outlook.office365.com

# 2. Firewall-Einstellungen überprüfen
#   - Port 443 (HTTPS) muss offen sein
#   - Port 587 (SMTP) muss offen sein

# 3. Zugangsdaten überprüfen
#   - E-Mail-Adresse korrekt?
#   - Passwort korrekt?
#   - Domain korrekt?

# 4. Autodiscover deaktivieren und manuell konfigurieren
# In config.toml:
[exchange]
autodiscover = false
server_url = "https://outlook.office365.com/EWS/Exchange.asmx"
```

#### 2. LLM-Verbindung funktioniert nicht

**Symptome:**
- Fehlermeldung "LLM nicht verfügbar"
- Timeout bei LLM-Anfragen
- Leere Antworten

**Lösungen:**
```bash
# 1. Ollama prüfen
ollama list

# 2. Ollama neu starten
ollama serve

# 3. Modell neu laden
ollama pull qwen2.5:latest

# 4. OpenAI API-Key prüfen
echo $OPENAI_API_KEY

# 5. Netzwerkverbindung prüfen
curl -I http://localhost:11434/v1
```

#### 3. Clustering funktioniert nicht

**Symptome:**
- Fehlermeldung "Clustering fehlgeschlagen"
- Keine Cluster erstellt
- Langsame Verarbeitung

**Lösungen:**
```bash
# 1. Genügend Mails vorhanden?
#   Mindestens 10-20 Mails für sinnvolles Clustering

# 2. Speicherplatz prüfen
df -h

# 3. Clustering-Parameter anpassen
[clustering]
num_clusters = 5      # Weniger Cluster
min_cluster_size = 1  # Kleinere Cluster
```

#### 4. Anwendung startet nicht

**Symptome:**
- Fehlermeldung bei Start
- Port bereits in Verwendung
- Fehlende Abhängigkeiten

**Lösungen:**
```bash
# 1. Python-Version prüfen
python --version

# 2. Abhängigkeiten installieren
pip install -e .

# 3. Port ändern
# In config.toml:
[frontend]
port = 7861

# 4. Logs prüfen
tail -f mailhelper.log
```

### Debug-Modus

Aktivieren Sie den Debug-Modus für detaillierte Fehlerinformationen:

```bash
# Über Umgebungsvariable
export MAILHELPER_LOG_LEVEL=DEBUG
python main.py

# Oder in Konfiguration
[logging]
level = "DEBUG"
```

### Log-Analyse

```bash
# Logs anzeigen
tail -f ~/.mailhelper/mailhelper.log

# Nach Fehlern suchen
grep -i error ~/.mailhelper/mailhelper.log

# Nach bestimmten Ereignissen suchen
grep -i "exchange" ~/.mailhelper/mailhelper.log
```

---

## Fortgeschrittene Konfiguration

### Custom LLM-Modelle

```toml
# Custom LLM-Konfiguration
[llm]
provider = "custom"
base_url = "http://custom-llm-server:8000/v1"
model = "my-custom-model"
temperature = 0.7
max_tokens = 2000
timeout = 120
api_key = "custom-api-key"
```

### Custom Clustering-Algorithmen

```toml
# Advanced Clustering-Konfiguration
[clustering]
algorithm = "lda"           # "lda", "kmeans", "hierarchical"
num_clusters = 20
subject_weight = 0.4
body_weight = 0.6
min_cluster_size = 3
max_features = 2000
random_state = 42
```

### Custom Storage-Pfade

```toml
# Custom Storage-Konfiguration
[storage]
base_path = "/opt/mailhelper/storage"
cluster_dir = "cluster_data"
config_dir = "config"
credential_dir = "credentials"
cache_dir = "cache"
backup_dir = "backups"
encryption_key = "your-encryption-key-here"
```

### Custom Logging

```toml
# Advanced Logging-Konfiguration
[logging]
level = "DEBUG"
file = "/var/log/mailhelper/mailhelper.log"
max_file_size = 52428800    # 50MB
backup_count = 10
format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
```

### Custom Frontend-Einstellungen

```toml
# Advanced Frontend-Konfiguration
[frontend]
theme = "soft"
title = "MailHelper Pro"
port = 7860
share = false
height = 900
width = 1400
server_name = "0.0.0.0"
server_port = 7860
favicon_path = "assets/favicon.ico"
```

### Plugin-Entwicklung

```python
# Beispiel-Plugin
from src.core.plugin_manager import BasePlugin, PluginInfo

class MyCustomPlugin(BasePlugin):
    def initialize(self) -> bool:
        # Plugin-Initialisierung
        return True
    
    def execute(self, *args, **kwargs) -> Any:
        # Plugin-Logik
        return {"result": "success"}
    
    def get_info(self) -> PluginInfo:
        return PluginInfo(
            name="MyCustomPlugin",
            version="1.0.0",
            description="Mein Custom Plugin",
            author="Mein Name"
        )
```

### Performance-Optimierung

```toml
# Performance-Optimierung
[performance]
cache_enabled = true
cache_ttl = 7200            # 2 Stunden
batch_size = 200
max_workers = 8
async_processing = true
memory_limit = "4GB"
```

### Sicherheitseinstellungen

```toml
# Erweiterte Sicherheitseinstellungen
[security]
session_timeout = 7200      # 2 Stunden
max_login_attempts = 3
lockout_duration = 600      # 10 Minuten
enable_encryption = true
encryption_key = "strong-encryption-key"
allowed_ips = ["192.168.1.0/24", "10.0.0.0/8"]
enable_2fa = false
```

### Backup und Restore

```bash
# Backup erstellen
mailhelper backup --output /path/to/backup.tar.gz

# Backup wiederherstellen
mailhelper restore --input /path/to/backup.tar.gz

# Automatisches Backup einrichten
# Cron-Job (Linux):
0 2 * * * /usr/local/bin/mailhelper backup --output /backups/mailhelper-$(date +\%Y\%m\%d).tar.gz

# Task Scheduler (Windows):
# Täglich um 2:00 Uhr ausführen
```

### Monitoring und Wartung

```bash
# Systemstatus prüfen
mailhelper status

# Logs rotieren
mailhelper logrotate

# Cache leeren
mailhelper cache clear

# Datenbank optimieren
mailhelper optimize

# Version prüfen
mailhelper version
```

---

## Fazit

Mit dieser Installations- und Konfigurationsanleitung sollten Sie MailHelper erfolgreich installieren und konfigurieren können. Bei Problemen konsultieren Sie bitte das [Troubleshooting](#troubleshooting)-Abschnitt oder die [API-Dokumentation](API.md).

Für weitere Informationen und Updates besuchen Sie:
- GitHub Repository: https://github.com/mailhelper/mailhelper
- Dokumentation: https://mailhelper.readthedocs.io
- Community: https://discord.gg/mailhelper