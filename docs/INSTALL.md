
# MailHelper - Installationsanleitung

## Inhaltsverzeichnis

- [Voraussetzungen](#voraussetzungen)
- [Installation](#installation)
- [Konfiguration](#konfiguration)
- [Erste Schritte](#erste-schritte)
- [Troubleshooting](#troubleshooting)
- [Docker-Installation](#docker-installation)
- [Production-Setup](#production-setup)

## Voraussetzungen

### Systemanforderungen

- **Betriebssystem**: Windows 10/11, macOS 10.14+, Linux (Ubuntu 18.04+, CentOS 7+)
- **Python**: 3.11 oder höher
- **RAM**: Mindestens 4 GB, empfohlen 8 GB oder mehr
- **Speicherplatz**: Mindestens 1 GB freier Speicherplatz
- **Netzwerk**: Internetverbindung für Paketinstallation und optionale Cloud-Dienste

### Python-Abhängigkeiten

Die Hauptabhängigkeiten werden automatisch installiert:

```toml
# Hauptabhängigkeiten
exchangelib>=4.8.0      # Exchange-Server-Integration
gensim>=4.3.0           # Clustering-Algorithmen
openai>=1.0.0           # LLM-Integration
gradio>=4.40.0          # Web-Oberfläche
cryptography>=41.0.0    # Verschlüsselung
pydantic>=2.0.0         # Datenvalidierung
tomli>=2.0.0            # TOML-Konfiguration
transformers>=4.35.0     # NLP-Modelle
onnxruntime>=1.16.0     # ONNX-Inferenz
libpff-python>=20231205 # PST-Datei-Verarbeitung
```

### Optionale Abhängigkeiten

Für bestimmte Funktionen werden zusätzliche Abhängigkeiten benötigt:

```toml
# LLM-Provider
ollama>=0.1.0           # Lokale LLM-Nutzung
openai>=1.0.0           # OpenAI API

# Entwicklung
pytest>=7.0.0           # Tests
black>=23.0.0           # Code-Formatierung
isort>=5.0.0            # Import-Organisation
mypy>=1.0.0             # Typ-Prüfung
pre-commit>=3.0.0       # Pre-commit-Hooks

# Datenbank (optional)
sqlite3                 # SQLite-Datenbank
psycopg2-binary>=2.9.0  # PostgreSQL
pymysql>=1.0.0          # MySQL
```

## Installation

### Methode 1: Installation aus dem Git-Repository

#### 1. Repository klonen

```bash
# Repository klonen
git clone https://github.com/mailhelper/mailhelper.git
cd mailhelper

# Branch auswählen (optional)
git checkout main
```

#### 2. Virtuelle Umgebung erstellen

```bash
# Virtuelle Umgebung erstellen
python -m venv venv

# Virtuelle Umgebung aktivieren
# Linux/macOS:
source venv/bin/activate
# Windows:
venv\Scripts\activate
```

#### 3. Abhängigkeiten installieren

```bash
# Entwicklungsumgebung (optional)
pip install -e ".[dev]"

# Produktionsumgebung
pip install -e .
```

#### 4. Konfiguration einrichten

```bash
# Konfigurationsverzeichnis erstellen
mkdir -p ~/.mailhelper

# Standardkonfiguration kopieren
cp config/default.toml ~/.mailhelper/config.toml

# Konfiguration bearbeiten
nano ~/.mailhelper/config.toml
```

### Methode 2: Installation mit pip

```bash
# Paket von PyPI installieren (wenn verfügbar)
pip install mailhelper

# Konfiguration einrichten
mkdir -p ~/.mailhelper
cp /usr/local/lib/python3.11/site-packages/mailhelper/config/default.toml ~/.mailhelper/config.toml
```

### Methode 3: Installation mit Docker

Siehe [Docker-Installation](#docker-installation).

## Konfiguration

### Hauptkonfiguration

Die Konfiguration erfolgt über die Datei `~/.mailhelper/config.toml`:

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

# LLM-Konfiguration
[llm]
provider = "ollama"
base_url = "http://localhost:11434/v1"
model = "qwen2.5:latest"
temperature = 0.5
api_key = ""
max_tokens = ""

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

Sie können Umgebungsvariablen verwenden, um die Konfiguration zu überschreiben:

```bash
# Linux/macOS
export OPENAI_API_KEY="your-api-key"
export MAILHELPER_CONFIG_PATH="/path/to/config.toml"
export MAILHELPER_LOG_LEVEL="DEBUG"

# Windows
set OPENAI_API_KEY=your-api-key
set MAILHELPER_CONFIG_PATH=/path