# Pruebas de la configuración persistente.

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from inventory_app.config import AppSettings, SettingsManager


class SettingsTests(unittest.TestCase):
    # Pruebas de los ajustes persistentes.
    def setUp(self) -> None:
        # Prepara el entorno de cada prueba.
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "settings.json"

    def tearDown(self) -> None:
        # Limpia el entorno después de cada prueba.
        self.tmp.cleanup()

    def testDefaultsWhenFileMissing(self) -> None:
        # Verifica: defaults when file missing.
        manager = SettingsManager(str(self.path))
        self.assertEqual(manager.settings, AppSettings())

    def testSaveAndReload(self) -> None:
        # Verifica: save and reload.
        manager = SettingsManager(str(self.path))
        manager.settings.theme = "dark"
        manager.settings.language = "en"
        manager.settings.rows_per_page = 50
        manager.saveSettings()

        reloaded = SettingsManager(str(self.path))
        self.assertEqual(reloaded.settings.theme, "dark")
        self.assertEqual(reloaded.settings.language, "en")
        self.assertEqual(reloaded.settings.rows_per_page, 50)

    def testInvalidValuesFallBack(self) -> None:
        # Verifica: invalid values fall back.
        self.path.write_text(
            json.dumps(
                {
                    "theme": "inexistente",
                    "language": "fr",
                    "rows_per_page": 9999,
                    "low_stock_threshold": -3,
                }
            ),
            encoding="utf-8",
        )
        settings = SettingsManager(str(self.path)).settings
        self.assertEqual(settings.theme, AppSettings().theme)
        self.assertEqual(settings.language, "es")
        self.assertEqual(settings.rows_per_page, 200)
        self.assertEqual(settings.low_stock_threshold, 0)

    def testCorruptFileUsesDefaults(self) -> None:
        # Verifica: corrupt file uses defaults.
        self.path.write_text("{esto no es json", encoding="utf-8")
        settings = SettingsManager(str(self.path)).settings
        self.assertEqual(settings, AppSettings())

    def testReset(self) -> None:
        # Verifica: reset.
        manager = SettingsManager(str(self.path))
        manager.settings.theme = "high_contrast"
        manager.saveSettings()
        manager.resetSettings()
        self.assertEqual(manager.settings.theme, AppSettings().theme)
        self.assertEqual(manager.settings, AppSettings())


if __name__ == "__main__":
    unittest.main()
