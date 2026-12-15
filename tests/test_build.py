"""Protección de los datos guardados junto a un ejecutable local."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import build


class BuildTests(unittest.TestCase):
    # Revisa las medidas que protegen los datos al volver a compilar la aplicación.

    def testBuildStopsBeforeReplacingLocalInventory(self) -> None:
        # Comprueba que la compilación detecte una base o un respaldo en la carpeta de
        # salida y conserve su contenido.
        with tempfile.TemporaryDirectory() as folder, patch.object(build, "ROOT", Path(folder)):
            for target in ("ALBIOSTOCK/data.db", "ALBIOSTOCK.app/Contents/MacOS/backups/copia.db"):
                path = Path(folder) / "dist" / target
                path.parent.mkdir(parents=True)
                path.write_bytes(b"datos")
                self.assertTrue(any("Hay datos" in msg for msg in build._checkEnvironment()))
                self.assertEqual(path.read_bytes(), b"datos")
                path.unlink()
            self.assertFalse(any("Hay datos" in msg for msg in build._checkEnvironment()))
