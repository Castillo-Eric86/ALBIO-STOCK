# Pruebas de traducciones, formatos y temas.

from __future__ import annotations

import re
import unittest

from inventory_app.i18n import TRANSLATIONS, Translator
from inventory_app.themes import DEFAULT_THEME, THEMES, availableThemes, blendColors, getTheme


class TranslationTests(unittest.TestCase):
    # Pruebas de traducciones y formatos.
    def testBothLanguagesShareKeys(self) -> None:
        # Verifica: both languages share keys.
        self.assertEqual(set(TRANSLATIONS["es"]), set(TRANSLATIONS["en"]))

    def testFallbackForUnknownKey(self) -> None:
        # Verifica: fallback for unknown key.
        translator = Translator("es")
        self.assertEqual(translator.translate("clave.inexistente"), "clave.inexistente")

    def testInterpolation(self) -> None:
        # Verifica: interpolation.
        translator = Translator("es")
        self.assertIn("3", translator.translate("common.page", page=3, pages=5))

    def testMoneyFormat(self) -> None:
        # Verifica: money format.
        self.assertEqual(Translator("es").formatMoney(1234.5), "$ 1.234,50")
        self.assertEqual(Translator("en").formatMoney(1234.5), "$1,234.50")

    def testNumberFormat(self) -> None:
        # Verifica: number format.
        self.assertEqual(Translator("es").formatNumber(12345), "12.345")
        self.assertEqual(Translator("en").formatNumber(12345), "12,345")


class ThemeTests(unittest.TestCase):
    # Pruebas de las paletas de temas.
    def testExpectedThemes(self) -> None:
        # Verifica: expected themes.
        self.assertGreaterEqual(len(THEMES), 7)
        keys = [theme.key for theme in availableThemes()]
        self.assertEqual(len(keys), len(set(keys)))

    def testHexColorsAreValid(self) -> None:
        # Verifica: hex colors are valid.
        hex_color = re.compile(r"^#[0-9A-Fa-f]{6}$")
        for theme in availableThemes():
            for field, value in theme.__dict__.items():
                if isinstance(value, str) and value.startswith("#"):
                    self.assertRegex(value, hex_color, f"{theme.key}.{field}")

    def testUnknownThemeFallsBack(self) -> None:
        # Verifica: unknown theme falls back.
        self.assertEqual(getTheme("nope").key, DEFAULT_THEME)

    def testBlend(self) -> None:
        # Verifica: blend.
        self.assertEqual(blendColors("#000000", "#FFFFFF", 0.5), "#808080")
        self.assertEqual(blendColors("#FFFFFF", "#000000", 0.0), "#FFFFFF")
        self.assertEqual(blendColors("#FFFFFF", "#000000", 1.0), "#000000")


if __name__ == "__main__":
    unittest.main()
