#!/usr/bin/env python3
"""
Debug-Analyse für die fehlgeschlagenen Tests
"""

import logging
import sys
from pathlib import Path

# Logging konfigurieren
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("debug_analysis.log"),
        logging.StreamHandler(sys.stdout),
    ],
)

logger = logging.getLogger(__name__)


def analyze_config_issues():
    """Analysiere Konfigurationsprobleme"""
    logger.info("=== Analyse der Konfigurationsprobleme ===")

    try:
        from src.core.config import Config, FrontendConfig, ClusteringConfig, LLMConfig

        # Teste Default-Werte
        config = Config()
        logger.info(f"Frontend theme default: {config.frontend.theme}")
        logger.info(
            f"Clustering subject_weight default: {config.clustering.subject_weight}"
        )
        logger.info(f"LLM provider default: {config.llm.provider}")

        # Teste ConfigManager
        from src.core.config import ConfigManager

        manager = ConfigManager()
        loaded_config = manager.get_config()
        logger.info(f"Loaded config theme: {loaded_config.frontend.theme}")
        logger.info(
            f"Loaded config subject_weight: {loaded_config.clustering.subject_weight}"
        )
        logger.info(f"Loaded config provider: {loaded_config.llm.provider}")

    except Exception as e:
        logger.error(f"Fehler bei der Konfigurationsanalyse: {e}")


def analyze_plugin_manager_issues():
    """Analysiere Plugin-Manager-Probleme"""
    logger.info("=== Analyse der Plugin-Manager-Probleme ===")

    try:
        from src.core.config import PluginConfig
        from src.core.plugin_manager import PluginManager

        config = PluginConfig()
        logger.info(f"Plugin config: {config}")

        # Teste PluginManager-Initialisierung
        try:
            manager = PluginManager(config, auto_load=False)
            logger.info(f"PluginManager erstellt erfolgreich")
            logger.info(f"Anzahl geladener Plugins: {len(manager.plugins)}")
        except Exception as e:
            logger.error(f"Fehler bei PluginManager-Erstellung: {e}")

        # Teste spezifische Methoden
        try:
            result = manager.reload_plugin("test_plugin")
            logger.info(f"reload_plugin Ergebnis: {result}")
        except Exception as e:
            logger.error(f"Fehler bei reload_plugin: {e}")

        try:
            info = manager.get_plugin_info("test_plugin")
            logger.info(f"get_plugin_info Ergebnis: {info}")
        except Exception as e:
            logger.error(f"Fehler bei get_plugin_info: {e}")

    except Exception as e:
        logger.error(f"Fehler bei der Plugin-Manager-Analyse: {e}")


def analyze_mock_issues():
    """Analysiere Mock-Probleme in Tests"""
    logger.info("=== Analyse der Mock-Probleme ===")

    try:
        # Teste pathlib.Path-Mocking
        import unittest.mock
        from pathlib import Path

        with unittest.mock.patch("pathlib.Path.mkdir") as mock_mkdir:
            with unittest.mock.patch("pathlib.Path.exists", return_value=False):
                with unittest.mock.patch("pathlib.Path.iterdir", return_value=[]):
                    logger.info("Path-Mocking erfolgreich")

        # Teste Import-Mocking
        with unittest.mock.patch("importlib.import_module") as mock_import:
            mock_import.return_value = unittest.mock.Mock()
            logger.info("Import-Mocking erfolgreich")

    except Exception as e:
        logger.error(f"Fehler bei der Mock-Analyse: {e}")


def analyze_integration_tests():
    """Analysiere Integrationstests"""
    logger.info("=== Analyse der Integrationstests ===")

    try:
        from src.core.config import Config
        from src.core.engine import MailHelperEngine
        from src.core.config import ConfigManager

        # Teste Engine-Initialisierung
        config = Config()
        config.frontend.theme = "dark"  # Erwarteter Wert im Test
        config.clustering.subject_weight = 0.4  # Erwarteter Wert im Test
        config.llm.provider = "ollama"  # Erwarteter Wert im Test

        logger.info(f"Test-Config - Theme: {config.frontend.theme}")
        logger.info(f"Test-Config - Subject Weight: {config.clustering.subject_weight}")
        logger.info(f"Test-Config - Provider: {config.llm.provider}")

        # Teste Engine-Initialisierung
        try:
            engine = MailHelperEngine(config_manager=ConfigManager())
            logger.info("Engine erstellt erfolgreich")
        except Exception as e:
            logger.error(f"Fehler bei Engine-Erstellung: {e}")

    except Exception as e:
        logger.error(f"Fehler bei der Integrationstest-Analyse: {e}")


if __name__ == "__main__":
    logger.info("Starte Debug-Analyse...")

    analyze_config_issues()
    analyze_plugin_manager_issues()
    analyze_mock_issues()
    analyze_integration_tests()

    logger.info("Debug-Analyse abgeschlossen. Siehe debug_analysis.log für Details.")
