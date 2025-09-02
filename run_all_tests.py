#!/usr/bin/env python3
"""
MailHelper Test Runner
Eine zentrale Test-Datei, die alle Tests für das MailHelper-Projekt ausführt.
"""

import sys
import os
import unittest
import importlib.util
import time
import traceback
from pathlib import Path
from typing import List, Dict, Any, Tuple
import argparse
import json
import logging
from datetime import datetime

# Füge das src-Verzeichnis zum Python-Pfad hinzu
project_root = Path(__file__).parent
src_path = project_root / "src"
sys.path.insert(0, str(src_path))

# Logging konfigurieren
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("test_results.log"),
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger(__name__)


class TestResult:
    """Ergebnis eines Tests"""

    def __init__(self, test_name: str, status: str, duration: float, error: str = None):
        self.test_name = test_name
        self.status = status  # 'passed', 'failed', 'error'
        self.duration = duration
        self.error = error
        self.timestamp = datetime.now()


class TestSuite:
    """Test-Suite für MailHelper Tests"""

    def __init__(self):
        self.results: List[TestResult] = []
        self.test_classes: List[unittest.TestCase] = []
        self.total_tests = 0
        self.passed_tests = 0
        self.failed_tests = 0
        self.error_tests = 0
        self.start_time = None
        self.end_time = None

    def discover_tests(self) -> List[unittest.TestCase]:
        """Entdeckt alle Test-Klassen"""
        test_classes = []

        # Test-Verzeichnisse
        test_dirs = [
            "tests/test_core.py",
            "tests/test_exchange.py",
            "tests/test_storage.py",
            "tests/test_llm.py",
            "tests/test_clustering.py",
            "tests/test_frontend.py",
            "tests/test_plugins.py",
            "tests/test_integration.py",
        ]

        for test_file in test_dirs:
            test_path = project_root / test_file
            if test_path.exists():
                try:
                    # Modul dynamisch importieren
                    module_name = test_file.replace("/", ".").replace(".py", "")
                    spec = importlib.util.spec_from_file_location(
                        module_name, test_path
                    )
                    module = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(module)

                    # Test-Klassen finden
                    for name in dir(module):
                        obj = getattr(module, name)
                        if isinstance(obj, type) and issubclass(obj, unittest.TestCase):
                            test_classes.append(obj)

                except Exception as e:
                    logger.error(f"Fehler beim Importieren von {test_file}: {e}")

        return test_classes

    def run_test_class(self, test_class: unittest.TestCase) -> List[TestResult]:
        """Führt eine Test-Klasse aus"""
        class_name = test_class.__name__
        logger.info(f"Führe Test-Klasse aus: {class_name}")

        # Erstelle eine Instanz der Test-Klasse
        test_instance = test_class()

        # Finde alle Test-Methoden
        test_methods = []
        for method_name in dir(test_instance):
            if method_name.startswith("test_") and callable(
                getattr(test_instance, method_name)
            ):
                test_methods.append(method_name)

        test_results = []

        for method_name in test_methods:
            test_name = f"{class_name}.{method_name}"
            start_time = time.time()

            try:
                # Führe den Test manuell aus
                test_instance.setUp()
                getattr(test_instance, method_name)()
                test_instance.tearDown()
                status = "passed"
                error = None
            except AssertionError as e:
                status = "failed"
                error = str(e)
            except Exception as e:
                status = "error"
                error = f"{type(e).__name__}: {str(e)}"
            finally:
                duration = time.time() - start_time
                result = TestResult(test_name, status, duration, error)
                test_results.append(result)

        return test_results

    def run_all_tests(self, test_pattern: str = None) -> Dict[str, Any]:
        """Führt alle Tests aus"""
        logger.info("Starte Test-Suite für MailHelper")
        self.start_time = time.time()

        # Tests entdecken
        self.test_classes = self.discover_tests()
        logger.info(f"Gefundene Test-Klassen: {len(self.test_classes)}")

        # Tests ausführen
        for test_class in self.test_classes:
            class_name = test_class.__name__

            # Filter anwenden, wenn angegeben
            if test_pattern and test_pattern not in class_name:
                continue

            try:
                class_results = self.run_test_class(test_class)
                self.results.extend(class_results)
                self.total_tests += len(class_results)

                # Statistiken aktualisieren
                for result in class_results:
                    if result.status == "passed":
                        self.passed_tests += 1
                    elif result.status == "failed":
                        self.failed_tests += 1
                    else:
                        self.error_tests += 1

            except Exception as e:
                logger.error(f"Fehler bei der Ausführung von {class_name}: {e}")

        self.end_time = time.time()
        total_duration = self.end_time - self.start_time

        # Ergebnis zusammenstellen
        summary = {
            "total_tests": self.total_tests,
            "passed_tests": self.passed_tests,
            "failed_tests": self.failed_tests,
            "error_tests": self.error_tests,
            "success_rate": (self.passed_tests / self.total_tests * 100)
            if self.total_tests > 0
            else 0,
            "total_duration": total_duration,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "results": [
                {
                    "test_name": r.test_name,
                    "status": r.status,
                    "duration": r.duration,
                    "error": r.error,
                    "timestamp": r.timestamp.isoformat(),
                }
                for r in self.results
            ],
        }

        return summary

    def print_summary(self, summary: Dict[str, Any]):
        """Gibt eine Zusammenfassung der Test-Ergebnisse aus"""
        print("\n" + "=" * 60)
        print("MAILHELPER TEST ERGEBNISSE")
        print("=" * 60)
        print(f"Gesamtzahl der Tests: {summary['total_tests']}")
        print(f"Bestandene Tests: {summary['passed_tests']}")
        print(f"Fehlgeschlagene Tests: {summary['failed_tests']}")
        print(f"Tests mit Fehlern: {summary['error_tests']}")
        print(f"Erfolgsrate: {summary['success_rate']:.1f}%")
        print(f"Gesamtdauer: {summary['total_duration']:.2f} Sekunden")
        print("=" * 60)

        if summary["failed_tests"] > 0 or summary["error_tests"] > 0:
            print("\nFEHLERHAFTIGE TESTS:")
            print("-" * 40)
            for result in summary["results"]:
                if result["status"] in ["failed", "error"]:
                    print(f" {result['test_name']} ({result['status']})")
                    if result["error"]:
                        print(f"   Fehler: {result['error'][:100]}...")
                    print()

        print("\nBESTANDENE TESTS:")
        print("-" * 40)
        passed_count = 0
        for result in summary["results"]:
            if result["status"] == "passed":
                print(f"[PASS] {result['test_name']} ({result['duration']:.3f}s)")
                passed_count += 1
                if passed_count % 5 == 0:
                    print()

        print("\n" + "=" * 60)

        # Exit-Code setzen
        if summary["failed_tests"] > 0 or summary["error_tests"] > 0:
            sys.exit(1)
        else:
            sys.exit(0)


def create_mock_test_files():
    """Erstellt Mock-Test-Dateien, falls sie nicht existieren"""
    test_files = [
        "tests/test_core.py",
        "tests/test_exchange.py",
        "tests/test_storage.py",
        "tests/test_llm.py",
        "tests/test_clustering.py",
        "tests/test_frontend.py",
        "tests/test_plugins.py",
        "tests/test_integration.py",
    ]

    for test_file in test_files:
        test_path = project_root / test_file
        if not test_path.exists():
            # Erstelle eine einfache Test-Datei
            test_content = f'''"""
Test-Datei für {test_file}
"""

import unittest
import sys
from pathlib import Path

# Füge das src-Verzeichnis zum Python-Pfad hinzu
project_root = Path(__file__).parent.parent
src_path = project_root / "src"
sys.path.insert(0, str(src_path))

class Test{test_file.replace("/", "_").replace(".py", "").replace("tests_", "").title()}(unittest.TestCase):
    """Test-Klasse für {test_file}"""
    
    def test_example(self):
        """Beispiel-Test"""
        self.assertEqual(1 + 1, 2)
        
    def test_import(self):
        """Testet den Import der entsprechenden Module"""
        try:
            if "core" in test_file:
                from src.core.engine import MailHelperEngine
            elif "exchange" in test_file:
                from src.exchange.connector import ExchangeConnector
            elif "storage" in test_file:
                from src.storage.manager import StorageManager
            elif "llm" in test_file:
                from src.llm.client import LLMClient
            elif "clustering" in test_file:
                from src.clustering.engine import ClusteringEngine
            elif "frontend" in test_file:
                from src.frontend.app import create_app
            elif "plugins" in test_file:
                from src.core.plugin_manager import PluginManager
            elif "integration" in test_file:
                from src.core.engine import MailHelperEngine
            # Wenn der Import erfolgreich ist, ist der Test bestanden
            self.assertTrue(True)
        except ImportError as e:
            self.fail(f"Import fehlgeschlagen: {{e}}")

if __name__ == '__main__':
    unittest.main()
'''
            test_path.parent.mkdir(parents=True, exist_ok=True)
            with open(test_path, "w", encoding="utf-8") as f:
                f.write(test_content)
            logger.info(f"Erstellt: {test_file}")


def main():
    """Hauptfunktion"""
    parser = argparse.ArgumentParser(description="MailHelper Test Runner")
    parser.add_argument("--pattern", "-p", help="Test-Muster zum Filtern")
    parser.add_argument(
        "--verbose", "-v", action="store_true", help="Ausführliche Ausgabe"
    )
    parser.add_argument("--output", "-o", help="Ausgabedatei für die Ergebnisse")
    parser.add_argument(
        "--create-mocks", action="store_true", help="Erstellt Mock-Test-Dateien"
    )

    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    # Mock-Test-Dateien erstellen, wenn gewünscht
    if args.create_mocks:
        create_mock_test_files()
        logger.info("Mock-Test-Dateien wurden erstellt")

    # Test-Suite ausführen
    suite = TestSuite()
    summary = suite.run_all_tests(args.pattern)

    # Zusammenfassung ausgeben
    suite.print_summary(summary)

    # Ergebnisse speichern
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2, ensure_ascii=False)
        logger.info(f"Ergebnisse gespeichert in: {args.output}")


if __name__ == "__main__":
    main()
