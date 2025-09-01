
# MailHelper API-Referenz

## Inhaltsverzeichnis

1. [Core API](#core-api)
2. [Exchange API](#exchange-api)
3. [LLM API](#llm-api)
4. [Clustering API](#clustering-api)
5. [Storage API](#storage-api)
6. [Plugin API](#plugin-api)
7. [Frontend API](#frontend-api)

---

## Core API

### MailHelperEngine

Die Haupt-Engine zur Koordination aller Komponenten.

#### Klasse: `MailHelperEngine`

```python
class MailHelperEngine:
    def __init__(self, config_manager: Optional[ConfigManager] = None)
    def initialize_exchange_connector(self) -> None
    def initialize_clustering_engine(self) -> None
    def initialize_llm_client(self) -> None
    def initialize_storage_manager(self) -> None
    def initialize_all(self) -> None
    def get_status(self) -> SystemStatus
    def get_component_status(self) -> Dict[str, Any]
    def update_config(self, **kwargs) -> None
    def reset_config(self) -> None
    def shutdown(self) -> None
```

#### SystemStatus

```python
@dataclass
class SystemStatus:
    exchange_connected: bool = False
    llm_available: bool = False
    storage_ready: bool = False
    clusters_loaded: bool = False
    last_error: Optional[str] = None
```

#### Verwendung

```python
from src.core.engine import MailHelperEngine

# Engine initialisieren
engine = MailHelperEngine()

# Alle Komponenten initialisieren
engine.initialize_all()

# Status abfragen
status = engine.get_status()
print(f"Exchange verbunden: {status.exchange_connected}")
print(f"LLM verfügbar: {status.llm_available}")

# Komponenten-Status abfragen
component_status = engine.get_component_status()
print(f"Exchange Connector: {component_status['exchange']['connector']}")

# Konfiguration aktualisieren
engine.update_config(llm={"temperature": 0.5})

# Herunterfahren
engine.shutdown()
```

### ConfigManager

Verwaltet Konfigurationsdateien und -werte.

#### Klasse: `ConfigManager`

```python
class ConfigManager:
    def __init__(self, config_dir: Optional[Path] = None)
    def get_config_path(self) -> Path
    def load_config(self) -> Config
    def save_config(self, config: Config) -> None
    def get_config(self) -> Config
    def update_config(self, **kwargs) -> None
    def reset_config(self) -> None
```

#### Verwendung

```python
from src.core.config import ConfigManager

# ConfigManager initialisieren
config_manager = ConfigManager()

# Konfiguration laden
config = config_manager.get_config()

# Konfigurationswert abfragen
llm_provider = config.llm.provider
print(f"LLM Provider: {llm_provider}")

# Konfiguration aktualisieren
config_manager.update_config(llm={"temperature": 0.8})

# Konfiguration speichern
config_manager.save_config(config)
```

### MailService

Abstraktionsschicht für Mail-Operationen.

#### Klasse: `MailService`

```python
class MailService:
    def __init__(
        self,
        config: MailServiceConfig,
        credential_manager: Optional[CredentialManager] = None,
    )
    def connect(self) -> None
    def disconnect(self) -> None
    def get_status(self) -> MailServiceStatus
    def get_folders(self, use_cache: bool = True) -> List[MailFolder]
    def get_inbox(self, use_cache: bool = True) -> MailFolder
    def get_mails(
        self,
        folder: MailFolder,
        criteria: Optional[MailSearchCriteria] = None,
        use_cache: bool = True,
    ) -> MailSearchResult
    def search_mails(
        self, criteria: MailSearchCriteria, use_cache: bool = True
    ) -> MailSearchResult
    def get_mail_by_id(
        self, mail_id: str, use_cache: bool = True
    ) -> Optional[MailItem]
    def get_recent_mails(self, days: int = 7, limit: int = 100) -> List[MailItem]
    def get_unread_mails(self, limit: int = 50) -> List[MailItem]
    def get_mails_with_attachments(self, limit: int = 50) -> List[MailItem]
    def get_mail_stats(self) -> MailStats
    def move_mail(self, mail_id: str, target_folder_path: str) -> bool
    def delete_mail(self, mail_id: str) -> bool
    def send_mail(
        self,
        subject: str,
        body: str,
        recipients: List[str],
        cc: Optional[List[str]] = None,
        bcc: Optional[List[str]] = None,
        attachments: Optional[List[str]] = None,
    ) -> bool
    def clear_cache(self) -> None
    def get_cache_info(self) -> Dict[str, Any]
    def get_connection_info(self) -> Dict[str, Any]
```

#### Verwendung

```python
from src.core.mail_service import MailService, MailServiceConfig
from datetime import datetime, timedelta

# MailService konfigurieren
config = MailServiceConfig(
    email="user@company.com",
    password="password",
    autodiscover=True,
    cache_enabled=True,
    cache_ttl=3600
)

mail_service = MailService(config)

# Verbindung herstellen
mail_service.connect()

# Ordner abrufen
folders = mail_service.get_folders()
inbox = mail_service.get_inbox()

# Mails abrufen
mails = mail_service.get_mails(inbox)

# Mit Kriterien suchen
criteria = MailSearchCriteria(
    subject_contains="Angebot",
    date_from=datetime.now() - timedelta(days=7),
    limit=50
)
results = mail_service.search_mails(criteria)

# Statistiken abrufen
stats = mail_service.get_mail_stats()
print(f"Gesamte Mails: {stats.total_mails}")
print(f"Ungelesene Mails: {stats.unread_mails}")

# Verbindung trennen
mail_service.disconnect()
```

---

## Exchange API

### ExchangeConnector

Verbindung zu Exchange-Servern mit Autodiscover-Unterstützung.

#### Klasse: `ExchangeConnector`

```python
class ExchangeConnector:
    def __init__(self, connection_config: ConnectionConfig)
    def connect(self) -> None
    def disconnect(self) -> None
    def test_connection(self) -> bool
    def get_folders(self, folder_path: Optional[str] = None) -> List[MailFolder]
    def get_inbox(self) -> MailFolder
    def get_mails(
        self, folder: MailFolder, criteria: Optional[MailSearchCriteria] = None
    ) -> MailSearchResult
    def get_mail_by_id(self, mail_id: str) -> Optional[MailItem]
    def search_mails(self, criteria: MailSearchCriteria) -> MailSearchResult
    def move_mail(self, mail_id: str, target_folder_path: str) -> bool
    def delete_mail(self, mail_id: str) -> bool
    def send_mail(
        self,
        subject: str,
        body: str,
        recipients: List[str],
        cc: Optional[List[str]] = None,
        bcc: Optional[List[str]] = None,
        attachments: Optional[List[str]] = None,
    ) -> bool
    def get_connection_info(self) -> Dict[str, Any]
```

#### Verwendung

```python
from src.exchange.connector import ExchangeConnector, ConnectionConfig

# Verbindung konfigurieren
config = ConnectionConfig(
    email="user@company.com",
    password="password",
    autodiscover=True,
    access_type="delegate"
)

connector = ExchangeConnector(config)

# Verbindung herstellen
connector.connect()

# Verbindung testen
if connector.test_connection():
    print("Verbindung erfolgreich")

# Mails abrufen
inbox = connector.get_inbox()
mails = connector.get_mails(inbox)

# Suche durchführen
criteria = MailSearchCriteria(
    subject_contains="Rechnung",
    has_attachments=True
)
results = connector.search_mails(criteria)

# Mail senden
connector.send_mail(
    subject="Testnachricht",
    body="Dies ist eine Testnachricht",
    recipients=["empfanger@company.com"]
)

# Verbindung trennen
connector.disconnect()
```

### Mail-Modelle

#### MailItem

```python
@dataclass
class MailItem:
    item_id: str
    subject: str
    sender: EmailAddress
    recipients: List[EmailAddress]
    cc: List[EmailAddress] = field(default_factory=list)
    bcc: List[EmailAddress] = field(default_factory=list)
    body: str = ""
    body_html: Optional[str] = None
    datetime_received: datetime
    datetime_sent: datetime
    importance: str = "normal"
    sensitivity: str = "normal"
    status: MailStatus = MailStatus.UNREAD
    attachments: List[MailAttachment] = field(default_factory=list)
    folder_path: str = ""
    thread_id: Optional[str] = None
    conversation_id: Optional[str] = None
    categories: List[str] = field(default_factory=list)
    flags: Dict[str, Any] = field(default_factory=dict)
```

#### Methoden

```python
# Alle Empfänger als String
recipients_string = mail_item.get_recipients_string()

# Prüfen auf Anhänge
has_attachments = mail_item.has_attachments()
attachment_count = mail_item.get_attachment_count()
total_size_mb = mail_item.get_total_attachment_size()

# Zu Dictionary konvertieren
mail_dict = mail_item.to_dict()

# Von Dictionary erstellen
mail_item = MailItem.from_dict(mail_dict)
```

#### MailFolder

```python
@dataclass
class MailFolder:
    folder_id: str
    name: str
    display_name: str
    total_count: int
    unread_count: int
    folder_path: str
    parent_folder_id: Optional[str] = None
    child_folder_count: int = 0
    is_search_folder: bool = False
```

#### Methoden

```python
# Prozentsatz ungelesener Mails
unread_percentage = mail_folder.get_unread_percentage()

# Zu Dictionary konvertieren
folder_dict = mail_folder.to_dict()
```

#### MailSearchCriteria

```python
@dataclass
class MailSearchCriteria:
    subject_contains: Optional[str] = None
    body_contains: Optional[str] = None
    sender_contains: Optional[str] = None
    recipient_contains: Optional[str] = None
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None
    importance: Optional[str] = None
    sensitivity: Optional[str] = None
    has_attachments: Optional[bool] = None
    categories: Optional[List[str]] = None
    status: Optional[MailStatus] = None
    folder_ids: Optional[List[str]] = None
    limit: Optional[int] = None
    offset: int = 0
```

#### Methoden

```python
# Zu Dictionary konvertieren
criteria_dict = criteria.to_dict()
```

---

## LLM API

### LLMClient

OpenAI-kompatibler Client für verschiedene LLM-Provider.

#### Klasse: `LLMClient`

```python
class LLMClient:
    def __init__(self, config: LLMConfig)
    def chat_completion(self, messages: List[ChatMessage]) -> ChatCompletion
    def generate_text(self, prompt: str, **kwargs) -> str
    def analyze_text(self, text: str, analysis_type: str) -> Dict[str, Any]
    def classify_text(self, text: str, categories: List[str]) -> ClassificationResult
    def extract_entities(self, text: str) -> List[Entity]
    def translate_text(self, text: str, target_language: str) -> str
    def summarize_text(self, text: str, max_length: int = 200) -> str
    def get_model_info(self) -> Dict[str, Any]
    def test_connection(self) -> bool
```

#### Verwendung

```python
from src.llm.client import LLMClient, LLMConfig, ChatMessage

# Client konfigurieren
config = LLMConfig(
    provider="ollama",
    base_url="http://localhost:11434/v1",
    model="qwen2.5:latest",
    temperature=0.7
)

client = LLMClient(config)

# Verbindung testen
if client.test_connection():
    print("LLM-Verbindung erfolgreich")

# Chat-Completion
messages = [
    ChatMessage(role="system", content="Du bist ein hilfreicher Assistent"),
    ChatMessage(role="user", content="Analysiere diese E-Mail...")
]
response = client.chat_completion(messages)
print(response.content)

# Text generieren
prompt = "Schreibe eine professionelle Antwort auf diese Anfrage:"
generated_text = client.generate_text(prompt)

# Text analysieren
analysis = client.analyze_text(
    text="Die Rechnung wurde erfolgreich bezahlt",
    analysis_type="sentiment"
)
print(f"Sentiment: {analysis['sentiment']}")

# Text klassifizieren
categories = ["angebot", "rechnung", "frage", "beschwerde"]
classification = client.classify_text(
    text="Ich hätte gerne ein Angebot für Ihre Dienstleistungen",
    categories=categories
)
print(f"Kategorie: {classification.category}")

# Entitäten extrahieren
entities = client.extract_entities(
    text "Kontaktieren Sie bitte Herrn Müller unter mueller@firma.de"
)
for entity in entities:
    print(f"{entity.text}: {entity.label}")

# Text übersetzen
translation = client.translate_text(
    text="Hello, how are you?",
    target_language="German"
)
print(f"Übersetzung: {translation}")

# Text zusammenfassen
summary = client.summarize_text(
    text="Langer Textinhalt...",
    max_length=100
)
print(f"Zusammenfassung: {summary}")
```

### PromptManager

Verwaltung von Prompts für verschiedene Szenarien.

#### Klasse: `PromptManager`

```python
class PromptManager:
    def __init__(self)
    def add_prompt(self, category: str, name: str, template: str) -> None
    def get_prompt(self, category: str, name: str, **kwargs) -> str
    def list_prompts(self, category: Optional[str] = None) -> List[str]
    def remove_prompt(self, category: str, name: str) -> bool
    def clear_prompts(self, category: Optional[str] = None) -> None
    def save_prompts(self, file_path: Path) -> None
    def load_prompts(self, file_path: Path) -> None
```

#### Verwendung

```python
from src.llm.prompts import PromptManager

# PromptManager initialisieren
prompt_manager = PromptManager()

# Prompt hinzufügen
prompt_template = "Analysiere folgende E-Mail: {email_content}"
prompt_manager.add_prompt("analysis", "email_sentiment", prompt_template)

# Prompt abrufen
prompt = prompt_manager.get_prompt("analysis", "email_sentiment",
                                 email_content="Hallo, wie geht es Ihnen?")
print(prompt)

# Alle Prompts auflisten
analysis_prompts = prompt_manager.list_prompts("analysis")

# Prompt entfernen
prompt_manager.remove_prompt("analysis", "email_sentiment")

# Prompts speichern/laden
prompt_manager.save_prompts(Path("prompts.json"))
prompt_manager.load_prompts(Path("prompts.json"))
```

### LLM-Modelle

#### ChatMessage

```python
@dataclass
class ChatMessage:
    role: str  # "system", "user", "assistant"
    content: str
    name: Optional[str] = None
```

#### ChatCompletion

```python
@dataclass
class ChatCompletion:
    content: str
    role: str
    finish_reason: str
    usage: Dict[str, int]
    model: str
```

#### ClassificationResult

```python
@dataclass
class ClassificationResult:
    category: str
    confidence: float
    probabilities: Dict[str, float]
```

#### Entity

```python
@dataclass
class Entity:
    text: str
    label: str
    start: int
    end: int
    confidence: float
```

---

## Clustering API

### ClusteringEngine

Implementiert fortschrittliche Mail-Clustering-Algorithmen.

#### Klasse: `ClusteringEngine`

```python
class ClusteringEngine:
    def __init__(self, config: ClusterConfig)
    def cluster_mails(self, mails: List[MailItem]) -> List[Cluster]
    def get_cluster_statistics(self) -> Dict[str, Any]
    def find_optimal_clusters(self, mails: List[MailItem]) -> int
    def get_topic_keywords(self, cluster_id: int, top_n: int = 10) -> List[str]
    def export_cluster_data(self, cluster_id: int, format: str = "json") -> str
    def load_cluster_model(self, model_path: Path) -> bool
    def save_cluster_model(self, model_path: Path) -> bool
    def evaluate_clustering(self, mails: List[MailItem]) -> Dict[str, float]
```

#### Verwendung

```python
from src.clustering.engine import ClusteringEngine, ClusterConfig

# Clustering-Engine konfigurieren
config = ClusterConfig(
    num_clusters=10,
    subject_weight=0.3,
    body_weight=0.7,
    min_cluster_size=2,
    max_features=1000
)

engine = ClusteringEngine(config)

# Clustering durchführen
clusters = engine.cluster_mails(mails)

# Statistiken abrufen
stats = engine.get_cluster_statistics()
print(f"Anzahl Cluster: {stats['num_clusters']}")
print(f"Durchschnittliche Coherence: {stats['avg_coherence']}")

# Optimale Cluster-Anzahl finden
optimal_clusters = engine.find_optimal_clusters(mails)
print(f"Optimale Cluster-Anzahl: {optimal_clusters}")

# Schlüsselwörter pro Cluster abrufen
for cluster_id in range(len(clusters)):
    keywords = engine.get_topic_keywords(cluster_id, top_n=5)
    print(f"Cluster {cluster_id}: {keywords}")

# Clustering-Evaluierung
evaluation = engine.evaluate_clustering(mails)
print(f"Silhouette Score: {evaluation['silhouette_score']}")
print(f"Coherence Score: {evaluation['coherence_score']}")
```

### Cluster-Modelle

#### Cluster

```python
@dataclass
class Cluster:
    cluster_id: int
    mails: List[MailItem]
    centroid: Optional[Dict[str, float]] = None
    keywords: List[str] = field(default_factory=list)
    coherence_score: float = 0.0
    size: int = 0
```

#### ClusterConfig

```python
@dataclass
class ClusterConfig:
    num_clusters: int = 10
    subject_weight: float = 0.3
    body_weight: float = 0.7
    min_cluster_size: int = 2
    max_features: int = 1000
    algorithm: str = "lda"  # "lda", "kmeans"
    random_state: int = 42
```

---

## Storage API

### StorageManager

Verwaltung von Speicheroperationen.

#### Klasse: `StorageManager`

```python
class StorageManager:
    def __init__(self, config: StorageConfig)
    def save_mail(self, mail: MailItem) -> bool
    def load_mail(self, mail_id: str) -> Optional[MailItem]
    def save_mails(self, mails: List[MailItem]) -> bool
    def load_mails(self, criteria: Optional[Dict[str, Any]] = None) -> List[MailItem]
    def delete_mail(self, mail_id: str) -> bool
    def save_cluster_data(self, clusters: List[Cluster]) -> bool
    def load_cluster_data(self) -> Optional[List[Cluster]]
    def save_config(self, config: Dict[str, Any]) -> bool
    def load_config(self) -> Optional[Dict[str, Any]]
    def backup_data(self, backup_path: Path) -> bool
    def restore_data(self, backup_path: Path) -> bool
    def get_storage_info(self) -> Dict[str, Any]
    def cleanup_old_data(self, days: int = 30) -> int
```

#### Verwendung

```python
from src.storage.manager import StorageManager, StorageConfig

# StorageManager konfigurieren
config = StorageConfig(
    base_path=Path("/path/to/storage"),
    cluster_dir="cluster_data",
    config_dir="config",
    credential_dir="credentials"
)

storage = StorageManager(config)

# Mail speichern
success = storage.save_mail(mail)
print(f"Mail gespeichert: {success}")

# Mehrere Mails speichern
success = storage.save_mails(mails)
print(f"Mails gespeichert: {success}")

# Mails laden
loaded_mails = storage.load_mails({"date_from": "2024-01-01"})

# Cluster-Daten speichern
storage.save_cluster_data(clusters)

# Backup erstellen
backup_path = Path("/path/to/backup")
success = storage.backup_data(backup_path)
print(f"Backup erstellt: {success}")

# Daten aufräumen
deleted_count = storage.cleanup_old_data(days=30)
print(f"Gelöschte alte Einträge: {deleted_count}")
```

### CredentialManager

Sichere Speicherung von Zugangsdaten.

#### Klasse: `CredentialManager`

```python
class CredentialManager:
    def __init__(self, storage_path: Path)
    def save_credential(self, credential: CredentialData) -> bool
    def get_credential(self, email: str) -> Optional[CredentialData]
    def delete_credential(self, email: str) -> bool
    def list_credentials(self) -> List[str]
    def encrypt_credential(self, credential: CredentialData) -> str
    def decrypt_credential(self, encrypted_data: str) -> Optional[CredentialData]
    def validate_credential(self, credential: CredentialData) -> bool
```

#### Verwendung

```python
from src.storage.credentials import CredentialManager, CredentialData

# CredentialManager initialisieren
credential_manager = CredentialManager(Path("/path/to/credentials"))

# Credential speichern
credential = CredentialData(
    email="user@company.com",
    password="password",
    domain="company.com"
)
success = credential_manager.save_credential(credential)
print(f"Credential gespeichert: {success}")

# Credential abrufen
loaded_credential = credential_manager.get_credential("user@company.com")
if loaded_credential:
    print(f"Email: {loaded_credential.email}")

# Credential löschen
success = credential_manager.delete_credential("user@company.com")
print(f"Credential gelöscht: {success}")

# Alle Credentials auflisten
emails = credential_manager.list_credentials()
print(f"Verfügbare Emails: {emails}")
```

### Storage-Modelle

#### StorageConfig

```python
@dataclass
class StorageConfig:
    base_path: Path
    cluster_dir: str = "cluster_data"
    config_dir: str = "config"
    credential_dir: str = "credentials"
    cache_dir: str = "cache"
    backup_dir: str = "backups"
    encryption_key: Optional[str] = None
```

#### CredentialData

```python
@dataclass
class CredentialData:
    email: str
    password: str
    domain: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)
    last_used: Optional[datetime] = None
```

---

## Plugin API

### BasePlugin

Basisklasse für alle Plugins.

#### Klasse: `BasePlugin`

```python
class BasePlugin(ABC):
    def __init__(self, config: Optional[Dict[str, Any]] = None)
    @abstractmethod
    def initialize(self) -> bool
    @abstractmethod
    def execute(self, *args, **kwargs) -> Any
    def cleanup(self) -> None
    def get_info(self) -> PluginInfo
    def get_config_schema(self) -> Dict[str, Any]
    def validate_config(self, config: Dict[str, Any]) -> bool
```

#### Verwendung

```python
from src.core.plugin_manager import BasePlugin, PluginInfo

class MyPlugin(BasePlugin):
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        self.enabled = True
    
    def initialize(self) -> bool:
        print("Plugin initialisiert")
        return True
    
    def execute(self, *args, **kwargs) -> Any:
        # Plugin-Logik hier
        return {"result": "success"}
    
    def get_info(self) -> PluginInfo:
        return PluginInfo(
            name="MyPlugin",
            version="1.0.0",
            description="Mein Plugin",
            author="Mein Name"
        )
```

### PluginManager

Verwaltung von Plugins.

#### Klasse: `PluginManager`

```python
class PluginManager:
    def __init__(self, plugin_dir: Optional[Path] = None)
    def _load_plugins(self) -> None
    def _load_plugin_from_file(self, plugin_file: Path) -> None
    def register_hook(self, hook_name: str, callback: Callable) -> None
    def execute_hook(self, hook_name: str, *args, **kwargs) -> List[Any]
    def get_plugin(self, name: str) -> Optional[BasePlugin]
    def get_plugins(self) -> Dict[str, BasePlugin]
    def enable_plugin(self, name: str) -> bool
    def disable_plugin(self, name: str) -> bool
    def reload_plugin(self, name: str) -> bool
    def get_plugin_info(self, name: str) -> Optional[PluginInfo]
    def list_plugins(self) -> List[Dict[str, Any]]
    def cleanup(self) -> None
```

#### Verwendung

```python
from src.core.plugin_manager import PluginManager

# PluginManager initialisieren
plugin_manager = PluginManager(Path("src/plugins"))

# Plugins auflisten
plugins = plugin_manager.list_plugins()
for plugin in plugins:
    print(f"{plugin['name']}: {plugin['description']}")

# Plugin abrufen
plugin = plugin_manager.get_plugin("MailAnalyzer")
if plugin:
    result = plugin.execute(mail_data)
    print(f"Plugin-Ergebnis: {result}")

# Hook registrieren
def on_new_mail_handler(mail_data):
    print(f"Neue Mail: {mail_data['subject']}")

plugin_manager.register_hook("on_new_mail", on_new_mail_handler)

# Hook ausführen
mail_data = {"subject": "Testmail", "body": "Testinhalt"}
results = plugin_manager.execute_hook("on_new_mail", mail_data)
```

### Plugin-Modelle

#### PluginInfo

```python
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
```

#### PluginConfig

```python
@dataclass
class PluginConfig:
    enabled: bool = True
    settings: Dict[str, Any] = field(default_factory=dict)
    priority: int = 0
```

### Plugin-Typen

#### MailProcessorPlugin

```python
class MailProcessorPlugin(BasePlugin):
    @abstractmethod
    def process_mail(self, mail_data: Dict[str, Any]) -> Dict[str, Any]
```

#### NotificationPlugin

```python
class NotificationPlugin(BasePlugin):
    def get_notification_channels(self) -> List[str]
    def send_notification(self, message: str, **kwargs) -> bool
```

#### Hook-Methoden

Plugins können Hook-Methoden implementieren:

```python
class MyPlugin(BasePlugin):
    def on_new_mail(self, mail_data: Dict[str, Any]) -> None:
        # Wird aufgerufen, wenn eine neue Mail eintrifft
        pass
    
    def on_mail_processed(self, mail_data: Dict[str, Any]) -> None:
        # Wird aufgerufen, wenn eine Mail verarbeitet wurde
        pass
    
    def on_error(self, error_message: str, **kwargs) -> None:
        # Wird bei Fehlern aufgerufen
        pass
```

---

## Frontend API

### MailHelperApp

Hauptanwendung mit allen UI-Komponenten.

#### Klasse: `MailHelperApp`

```python
class MailHelperApp:
    def __init__(self, config: Optional[Config] = None)
    def launch(self, share: bool = False, server_name: str = "0.0.0.0",
               server_port: int = 7860) -> None
    def create_interface(self) -> gr.Blocks
    def update_interface(self) -> None
    def get_interface_info(self) -> Dict[str, Any]
    def shutdown(self) -> None
```

#### Verwendung

```python
from src.frontend.app import MailHelperApp

# App initialisieren
app = MailHelperApp()

# App starten
app.launch(
    share=False,
    server_name="localhost",
    server_port=7860
)
```

### PluginInterface

Management-Oberfläche für Plugins.

#### Klasse: `PluginInterface`

```python
class PluginInterface:
    def __init__(self, plugin_manager: PluginManager)
    def get_plugin_list(self) -> List[Dict[str, Any]]
    def get_plugin_details(self, plugin_name: str) -> Dict[str, Any]
    def enable_plugin(self, plugin_name: str) -> bool
    def disable_plugin(self, plugin_name: str) -> bool
    def install_plugin(self, plugin_file: str, config: str = "{}") -> Dict[str, Any]
    def uninstall_plugin(self, plugin_name: str) -> Dict[str, Any]
    def update_plugin_config(self, plugin_name: str, config: str) -> Dict[str, Any]
    def discover_plugins(self) -> List[str]
    def get_plugin_hooks(self, plugin_name: str) -> List[str]
    def execute_plugin_hook(self, hook_name: str, *args, **kwargs) -> List[Any]
```

#### Verwendung

```python
from src.frontend.plugin_interface import PluginInterface, create_plugin_interface

# PluginInterface initialisieren
plugin_interface = PluginInterface(plugin_manager)

# Plugin-Liste abrufen
plugin_list = plugin_interface.get_plugin_list()
for plugin in plugin_list:
    print(f"{plugin['name']}: {plugin['enabled']}")

# Plugin-Details abrufen
details = plugin_interface.get_plugin_details("MailAnalyzer")
print(f"Beschreibung: {details['description']}")

# Plugin konfigurieren
config_json = '{"keywords": ["angebot", "rechnung"], "min_confidence": 0.7}'
result = plugin_interface.update_plugin_config("MailAnalyzer", config_json)
print(f"Konfiguration aktualisiert: {result['success']}")
```

### ResponseSuggestionEngine

Generiert Antwortvorschläge.

#### Klasse: `ResponseSuggestionEngine`

```python
class ResponseSuggestionEngine:
    def __init__(self, llm_client: LLMClient, prompt_manager: PromptManager)
    def generate_suggestions(self, mail: MailItem, context: Dict[str, Any] = None) -> List[ResponseSuggestion]
    def get_suggestion_confidence(self, suggestion: ResponseSuggestion) -> float
    def refine_suggestion(self, suggestion: ResponseSuggestion, feedback: str) -> ResponseSuggestion
    def save_suggestion_feedback(self, suggestion_id: str, feedback: str, rating: int) -> bool
    def get_suggestion_statistics(self) -> Dict[str, Any]
```

#### Verwendung

```python
from src.frontend.response_suggestions import ResponseSuggestionEngine

# Engine initialisieren
suggestion_engine = ResponseSuggestionEngine(llm_client, prompt_manager)

# Antwortvorschläge generieren
suggestions = suggestion_engine.generate_suggestions(mail, {
    "tone": "professional",
    "urgency": "high"
})

for suggestion in suggestions:
    print(f"Vorschlag: {suggestion.text}")
    print(f"Konfidenz: {suggestion_engine.get_suggestion_confidence(suggestion):.2f}")

# Statistiken abrufen
stats = suggestion_engine.get_suggestion_statistics()
print(f"Anzahl generierter Vorschläge: {stats['total_suggestions']}")
```

### Frontend-Modelle

#### ResponseSuggestion

```python
@dataclass
class ResponseSuggestion:
    suggestion_id: str
    text: str
    confidence: float
    tone: str
    category: str
    created_at: datetime
    metadata: Dict[str, Any] = field(default_factory=dict)
```

#### InterfaceInfo

```python
@dataclass
class InterfaceInfo:
    theme: str
    title: str
    port: int
    share: bool
    components: List[str]
    features: Dict[str, bool]
```

### UI-Komponenten

Die Anwendung bietet verschiedene UI-Komponenten:

```python
import gradio as gr

# Mail-Liste
mail_list = gr.Dataframe(
    headers=["Subject", "Sender", "Date", "Status"],
    datatype=["str", "str", "str", "str"],
    interactive=False,
    height=400
)

# Suchfeld
search_input = gr.Textbox(
    label="Suche",
    placeholder="Suchbegriff eingeben...",
    max_lines=1
)

# Filter
filter_dropdown = gr.Dropdown(
    choices=["Alle", "Ungelesen", "Mit Anhängen", "Wichtig"],
    label="Filter",
    value="Alle"
)

# Plugin-Management
plugin_interface = create_plugin_interface(plugin_manager)

# Antwortvorschläge
suggestion_output = gr.Textbox(
    label="Antwortvorschläge",
    lines=5,
    interactive=False
)
```

---

## Fehlerbehandlung

### Ausnahmetypen

Die Anwendung definiert spezifische Ausnahmetypen:

```python
# Basisklasse
MailHelperException

# Konfigurationsfehler
ConfigurationError

# Authentifizierungsfehler
AuthenticationError

# Exchange-Verbindungsfehler
ExchangeConnectionError

# Mail-Verarbeitungsfehler
MailProcessingError

# Clustering-Fehler
ClusteringError

# LLM-Verarbeitungsfehler
LLMError

# Speicherfehler
StorageError

# Plugin-Fehler
PluginError
```

### Fehlerbehandlung in Code

```python
from src.core.exceptions import MailHelperException, ExchangeConnectionError

try:
    # Operation durchführen
    mails = mail_service.get_mails(inbox)
except ExchangeConnectionError as e:
    print(f"Verbindungsfehler: {e}")
    # Verbindung neu aufbauen
    mail_service.connect()
except MailHelperException as e:
    print(f"Allgemeiner Fehler: {e}")
    # Fehler protokollieren
    logger.error(f"Fehler bei Mail-Abfrage: {e}")
except Exception as e:
    print(f"Unerwarteter Fehler: {e}")
    # Allgemeine Fehlerbehandlung
```

### Logging

Strukturiertes Logging mit verschiedenen Log-Leveln:

```python
import logging
from src.core.logging_config import get_logger

logger = get_logger("my_module")

# Log-Level setzen
logging.getLogger("mailhelper").setLevel(logging.DEBUG)

# Log-Nachrichten
logger.debug("Debug-Information")
logger.info("Information")
logger.warning("Warnung")
logger.error("Fehler")
logger.critical("Kritischer Fehler")

# Mit Exception-Information
try:
    # Operation
    pass
except Exception as e:
    logger.error("Fehler bei Operation", exc_info=True)
```

---

## Performance-Optimierung

### Caching

Die Anwendung implementiert mehrstufiges Caching:

```python
# Mail-Daten-Cache
mail_service.clear_cache()
cache_info = mail_service.get_cache_info()
print(f"Cache-Einträge: {cache_info['entries']}")

# Konfigurations-Cache
config_manager.reset_config()

# LLM-Response-Cache
llm_client.clear_cache()
```

### Asynchrone Operationen

Für langlaufende Aufgaben:

```python
import asyncio
from src.core.mail_service import MailService

async def process_mails_async():
    mail_service = MailService(config)
    mail_service.connect()
    
    # Asynchrone Mail-Verarbeitung
    tasks = []
    for mail in mails:
        task = asyncio.create_task(process_single_mail(mail))
        tasks.append(task)
    
    results = await asyncio.gather(*tasks)
    return results

# Asynchrone Funktion ausführen
results = asyncio.run(process_mails_async())
```

### Batch-Verarbeitung

```python
# Batch-Verarbeitung für Mails
batch_size = 100
for i in range(0, len(mails), batch_size):
    batch = mails[i:i + batch_size]
    processed_batch = process_mail_batch(batch)
    save_to_database(processed_batch)
```

---

## Sicherheit

### Datenverschlüsselung

```python
from src.storage.credentials import CredentialManager

# CredentialManager initialisieren
credential_manager = CredentialManager(credential_path)

# Credential verschlüsseln speichern
credential = CredentialData(email="user@company.com", password="password")
encrypted_data = credential_manager.encrypt_credential(credential)
credential_manager.save_credential(credential)

# Credential entschlüsseln laden
loaded_credential = credential_manager.get_credential("user@company.com")
```

### Session-Management

```python
from src.core.security import SessionManager

# Session-Manager initialisieren
session_manager = SessionManager()

# Session erstellen
session_id = session_manager.create_session(user_id="user123")

# Session validieren
is_valid = session_manager.validate_session(session_id)

# Session löschen
session_manager.delete_session(session_id)
```

### Zugriffskontrolle

```python
from src.core.security import AccessControl

# Access-Control initialisieren
access_control = AccessControl()

# Berechtigungen prüfen
has_permission = access_control.check_permission(
    user_id="user123",
    resource="mails",
    action="read"
)

# Rolle prüfen
is_admin = access_control.is_admin(user_id="user123")
```

---

## Monitoring

### Health Checks

```python
from src.core.monitoring import HealthChecker

# Health-Checker initialisieren
health_checker = HealthChecker()

# Health-Status prüfen
health_status = health_checker.check_all_services()
print(f"Exchange: {health_status['exchange']}")
print(f"LLM: {health_status['llm']}")
print(f"Storage: {health_status['storage']}")
```

### Performance-Metriken

```python
from src.core.monitoring import MetricsCollector

# Metrics-Collector initialisieren
metrics = MetricsCollector()

# Metriken sammeln
metrics.increment_counter("mails_processed")
metrics.observe_duration("mail_processing_time", 1.5)
metrics.set_gauge("active_sessions", 10)

# Metriken abrufen
current_metrics = metrics.get_metrics()
print(f"Verarbeitete Mails: {current_metrics['mails_processed']}")
```

### Logging und Monitoring

```python
import logging
from src.core.logging_config import setup_logging

# Logging konfigurieren
setup_logging(
    log_level="INFO",
    log_file="mailhelper.log",
    max_file_size=10 * 1024 * 1024,  # 10MB
    backup_count=5
)

# Logger verwenden
logger = logging.getLogger("mailhelper")
logger.info("Anwendung gestartet")
```

---

## Beispiele und Use Cases

### 1. Mail-Verarbeitungspipeline

```python
from src.core.engine import MailHelperEngine
from src.core.mail_service import MailService, MailServiceConfig
from src.llm.client import LLMClient, LLMConfig
from src.clustering.engine import ClusteringEngine, ClusterConfig

# Komponenten initialisieren
engine = MailHelperEngine()
engine.initialize_all()

# Mails abrufen und verarbeiten
mail_service = engine.storage_manager.mail_service
llm_client = engine.llm_client
clustering_engine = engine.clustering_engine

# Ungelesene Mails abrufen
unread_mails = mail_service.get_unread_mails(limit=50)

# Mails clustern
clusters = clustering_engine.cluster_mails(unread_mails)

# Jeden Mail verarbeiten
for cluster in clusters:
    for mail in cluster.mails:
        # Mail mit LLM analysieren
        analysis = llm_client.analyze_text(mail.body, "sentiment")
        
        # Basierend auf Analysis Aktion durchführen
        if analysis["sentiment"] == "negative":
            # Automatische Antwort generieren
            response = llm_client.generate_response(
                mail.subject,
                mail.body,
                tone="empathetic"
            )
            # Antwort senden
            mail_service.send_mail(
                subject=f"Re: {mail.subject}",
                body=response,
                recipients=[mail.sender.email]
            )
```

### 2. Plugin-Entwicklung

```python
from src.core.plugin_manager import MailProcessorPlugin, PluginInfo

class AutoResponderPlugin(MailProcessorPlugin):
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config)
        self.response_templates = config.get("templates", {})
    
    def initialize(self) -> bool:
        return True
    
    def get_info(self) -> PluginInfo:
        return PluginInfo(
            name="AutoResponder",
            version="1.0.0",
            description="Automatische Antworten auf Mails",
            author="MailHelper Team"
        )
    
    def process_mail(self, mail_data: Dict[str, Any]) -> Dict[str, Any]:
        # Mail analysieren
        subject = mail_data.get("subject", "").lower()
        body = mail_data.get("body", "").lower()
        
        # Passenden Template finden
        template = None
        for key, response_template in self.response_templates.items():
            if key in subject or key in body:
                template = response_template
                break
        
        if template:
            # Antwort generieren und senden
            response = template.format(
                sender=mail_data.get("sender", ""),
                subject=mail_data.get("subject", "")
            )
            
            # Antwort zur Mail hinzufügen
            mail_data["auto_response"] = response
            mail_data["response_sent"] = True
        
        return mail_data
```

### 3. Custom LLM-Prompts

```python
from src.llm.prompts import PromptManager

# PromptManager initialisieren
prompt_manager = PromptManager()

# Custom Prompts hinzufügen
prompt_manager.add_prompt(
    "response_generation",
    "professional_email",
    """Erstelle eine professionelle Antwort auf folgende E-Mail:

Betreff: {subject}
Absender: {sender}
Inhalt: {content}

Die Antwort sollte:
- Formell und höflich sein
- Alle Fragen beantworten
- Eine klare Handlungsaufforderung enthalten
- Maximal 150 Wörter umfassen
"""
)

# Prompt verwenden
prompt = prompt_manager.get_prompt(
    "response_generation",
    "professional_email",
    subject="Angebit anfragen",
    sender="kunde@firma.de",
    content="Ich hätte gerne ein Angebot für Ihre Dienstleistungen."
)

# Mit LLM verarbeiten
response = llm_client.generate_text(prompt)
print(response)
```

### 4. Custom Clustering

```python
from src.clustering.engine import ClusteringEngine, ClusterConfig

# Custom Clustering-Konfiguration
config = ClusterConfig(
    num_clusters=15,
    subject_weight=0.5,
    body_weight=0.5,
    min_cluster_size=3,
    algorithm="kmeans",
    random_state=42
)

# Engine initialisieren
engine = ClusteringEngine(config)

# Custom Features extrahieren
def extract_custom_features(mail):
    features = {
        "subject_length": len(mail.subject),
        "body_length": len(mail.body),
        "has_attachments": mail.has_attachments(),
        "importance": mail.importance,
        "keywords": extract_keywords(mail.body)
    }
    return features

# Clustering mit Custom Features
clusters = engine.cluster_mails_with_features(mails, extract_custom_features)

# Ergebnisse analysieren
for cluster in clusters:
    print(f"Cluster {cluster.cluster_id}: {len(cluster.mails)} Mails")
    print(f"Schlüsselwörter: {cluster.keywords}")
```

---

## Fazit

Die MailHelper API bietet eine umfassende und flexible Schnittstelle für die Verwaltung und Automatisierung von Outlook-Postfächern. Mit den verschiedenen Komponenten können Entwickler:

- Mails effizient abrufen, verarbeiten und organisieren
- KI-gestützte Funktionen für Mail-Analyse und Antwortgenerierung nutzen
- Fortgeschrittene Clustering-Algorithmen zur thematischen Gruppierung einsetzen
- Ein erweiterbares Plugin-System für individuelle Anforderungen nutzen
- Sichere Speicherung und Verwaltung von Zugangsdaten gewährleisten

Die API ist modular aufgebaut, gut dokumentiert und bietet umfangreiche Fehlerbehandlung sowie Performance-Optimierungen für den produktiven Einsatz.