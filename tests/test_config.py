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
        # Prepara una carpeta temporal para probar los ajustes sin tocar los del
        # usuario.
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "settings.json"

    def tearDown(self) -> None:
        # Elimina la carpeta temporal y los ajustes de la prueba.
        self.tmp.cleanup()

    def testDefaultsWhenFileMissing(self) -> None:
        # Comprueba que se usen los valores iniciales cuando falta el archivo de
        # ajustes.
        manager = SettingsManager(str(self.path))
        self.assertEqual(manager.settings, AppSettings())

    def testSaveAndReload(self) -> None:
        # Verifica que el tema, el idioma y las filas por página se conserven al volver
        # a cargar los ajustes.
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
        # Comprueba que se reemplacen las opciones desconocidas y se ajusten los números
        # fuera de rango.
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
        # Verifica que se recuperen los valores iniciales si el archivo JSON está
        # dañado.
        self.path.write_text("{esto no es json", encoding="utf-8")
        settings = SettingsManager(str(self.path)).settings
        self.assertEqual(settings, AppSettings())

    def testInvalidTypesDoNotPreventStartup(self) -> None:
        # Comprueba que los datos de tipo incorrecto no impidan cargar la configuración.
        self.path.write_text(
            '{"theme": [], "confirm_exit": "false", "backup_on_exit": null, "rows_per_page": 1e999}',
            encoding="utf-8",
        )
        self.assertEqual(SettingsManager(str(self.path)).settings, AppSettings())

    def testReset(self) -> None:
        # Verifica que se restablezcan todos los ajustes predeterminados.
        manager = SettingsManager(str(self.path))
        manager.settings.theme = "high_contrast"
        manager.saveSettings()
        manager.resetSettings()
        self.assertEqual(manager.settings.theme, AppSettings().theme)
        self.assertEqual(manager.settings, AppSettings())


if __name__ == "__main__":
    unittest.main()
